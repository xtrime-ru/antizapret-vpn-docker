package main

import (
	"bufio"
	"bytes"
	"compress/gzip"
	"context"
	"errors"
	"fmt"
	"io"
	"log"
	"mime"
	"net/http"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"syscall"
	"time"

	"github.com/gorilla/schema"
)

var isScriptRunning bool
var mu sync.Mutex

func doallHandler(w http.ResponseWriter, r *http.Request) {
	mu.Lock()
	if isScriptRunning {
		mu.Unlock()
		http.Error(w, "Script is still running", http.StatusTooEarly)
		return
	}
	isScriptRunning = true
	mu.Unlock()

	defer func() {
		mu.Lock()
		isScriptRunning = false
		mu.Unlock()
	}()

	cmd := exec.Command(
		"timeout",
		"--foreground",
		"--kill-after=5s",
		"10m",
		"/root/antizapret/doall.sh",
	)

	output, err := cmd.CombinedOutput()

	if err != nil {
		http.Error(w, fmt.Sprintf("Failed to execute script: %s", err.Error()), http.StatusInternalServerError)
		return
	}

	w.WriteHeader(http.StatusOK)
	_, _ = w.Write(output)
}

var decoder = schema.NewDecoder()

var errListFileNotAllowed = errors.New("file is outside /root/antizapret")
var allowedListRoot = "/root/antizapret"

var listHTTPClient = &http.Client{Timeout: 60 * time.Second}

func openAllowedListFile(path string) (*os.File, error) {
	prefix := allowedListRoot + string(filepath.Separator)
	if !strings.HasPrefix(path, prefix) {
		return nil, errListFileNotAllowed
	}

	relativePath := strings.TrimPrefix(path, prefix)
	if relativePath == "" || filepath.Clean(relativePath) != relativePath {
		return nil, errListFileNotAllowed
	}

	root, err := os.OpenRoot(allowedListRoot)
	if err != nil {
		return nil, err
	}
	defer root.Close()

	file, err := root.Open(relativePath)
	if err != nil {
		return nil, err
	}
	info, err := file.Stat()
	if err != nil || !info.Mode().IsRegular() {
		_ = file.Close()
		if err != nil {
			return nil, err
		}
		return nil, errors.New("list source is not a regular file")
	}
	return file, nil
}

type ListRequest struct {
	Exclude      bool   `schema:"exclude"` // override domain/ASN routing for internal clients
	Important    bool   `schema:"important"`
	Url          string `schema:"url"`
	File         string `schema:"file"`
	Format       string `schema:"format"`
	Client       string `schema:"client"`        //$client=xxx
	FilterCustom bool   `schema:"filter_custom"` //skip lines with rules from exclude-hosts-custom.txt
	FilterDist   bool   `schema:"filter_dist"`   //skip lines with rules from exclude-hosts-dist.txt
	Allow        bool   `schema:"allow"`         //add @@ at the start of rule
	Raw          bool   `schema:"raw"`           //dont modify rules
	Suffix       bool   `schema:"suffix"`        //add $dnsrewrite,client=xxx to rules
	DnsRewrite   string `schema:"dnsrewrite"`    //value for $dnsrewrite
	Regex        bool   `schema:"regex"`         //convert each line from an ERE to an AdGuard regex rule
}

func (req ListRequest) validate() error {
	switch req.Format {
	case "", "list", "json", "v2fly":
	default:
		return errors.New("unsupported format (use 'json', 'list' or 'v2fly')")
	}
	switch {
	case req.Format == "v2fly" && (req.Raw || req.Regex):
		return errors.New("format=v2fly cannot be combined with raw=1 or regex=1")
	case req.Raw && req.Regex:
		return errors.New("raw=1 cannot be combined with regex=1")
	case req.Exclude && req.Raw:
		return errors.New("exclude=1 cannot be combined with raw=1")
	}
	return nil
}

// listRule preserves the original value for exclusion matching.
type listRule struct {
	value   string
	pattern string // optional AdGuard pattern, already converted by the parser
}

// Build the request-wide modifiers once; rendering a normal domain then needs
// only one allocation for the complete output rule.
func (req ListRequest) renderer() func(listRule) string {
	prefix, suffix := "", ""
	if req.Allow {
		prefix = "@@"
	}
	if req.Suffix {
		var options []string
		if req.DnsRewrite != "" {
			option := "dnsrewrite"
			if !req.Allow {
				option += "=" + req.DnsRewrite
			}
			options = append(options, option)
		}
		if req.Client != "" {
			options = append(options, "client="+req.Client)
		}
		if req.Important {
			options = append(options, "important")
		}
		if len(options) > 0 {
			suffix = "$" + strings.Join(options, ",")
		}
	}
	return func(rule listRule) string {
		out := strings.TrimSpace(rule.value)
		if req.Raw || (rule.pattern == "" && (out == "" || strings.HasPrefix(out, "!") || strings.HasPrefix(out, "#"))) {
			return out
		}
		left, right := "", ""
		switch {
		case rule.pattern != "":
			out = rule.pattern
		case req.Regex:
			if !(strings.HasPrefix(out, "/") && strings.HasSuffix(out, "/")) {
				left, right = "/", "/"
				out = strings.ReplaceAll(out, "/", `\/`)
			}
		case !strings.HasPrefix(out, "/"):
			left, right = "||", "^"
		}
		return prefix + left + out + right + suffix
	}
}

type RegexFilter struct {
	cmd         *exec.Cmd
	stdin       io.WriteCloser
	reader      *bufio.Reader
	lock        sync.Mutex
	patternText []byte
	empty       bool
	input       []byte
	excluded    map[string]bool
}

var excludeMatcherDist *RegexFilter
var excludeMatcherCustom *RegexFilter
var excludeMatchersLock sync.RWMutex

const delim = "\x1e" // Reserved record separator; cannot be a list item.

func (rf *RegexFilter) start() error {
	// Positive matches report exclusions; the extra pattern always returns
	// the batch terminator, regardless of the user patterns.
	rf.cmd = exec.Command("grep", "--line-buffered", "-a", "-E", "-f", "/dev/fd/3", "-e", "^"+delim+"$")
	patterns, writer, err := os.Pipe()
	if err != nil {
		return err
	}
	defer patterns.Close()
	rf.cmd.ExtraFiles = []*os.File{patterns} // Descriptor 3 in grep.
	go func() {
		_, _ = writer.Write(rf.patternText)
		_ = writer.Close()
	}()
	if rf.stdin, err = rf.cmd.StdinPipe(); err != nil {
		return err
	}
	stdout, err := rf.cmd.StdoutPipe()
	if err != nil {
		return err
	}
	rf.cmd.Stderr = os.Stderr
	if err := rf.cmd.Start(); err != nil {
		_ = rf.stdin.Close()
		_ = stdout.Close()
		return err
	}
	rf.reader = bufio.NewReader(stdout)
	return nil
}

func (rf *RegexFilter) Filter(rules []listRule) (result []listRule, err error) {
	rf.lock.Lock()
	defer rf.lock.Unlock()
	for _, rule := range rules {
		if strings.ContainsRune(rule.value, '\n') || rule.value == delim {
			return nil, errors.New("list item contains a reserved separator")
		}
	}
	if rf.empty || len(rules) == 0 {
		return rules, nil
	}
	rf.input = rf.input[:0]
	for _, rule := range rules {
		rf.input = append(rf.input, rule.value...)
		rf.input = append(rf.input, '\n')
	}
	rf.input = append(rf.input, delim[0], '\n')
	if rf.cmd == nil {
		if err = rf.start(); err != nil {
			_ = rf.Close()
			return nil, err
		}
	}
	// Drain stdout while writing the batch, so neither pipe can fill and stall.
	written := make(chan error, 1)
	go func() {
		_, err := rf.stdin.Write(rf.input)
		written <- err
	}()
	defer func() {
		if err != nil {
			_ = rf.cmd.Process.Kill()
		}
		if writeErr := <-written; err == nil {
			err = writeErr
		}
		if err != nil {
			_ = rf.Close()
		}
	}()
	clear(rf.excluded)
	for {
		line, readErr := rf.reader.ReadString('\n')
		if readErr != nil {
			return nil, readErr
		}
		line = strings.TrimSuffix(line, "\n")
		if line == delim {
			break
		}
		rf.excluded[line] = true
	}
	result = rules[:0]
	for _, rule := range rules {
		if !rf.excluded[rule.value] {
			result = append(result, rule)
		}
	}
	return result, nil
}

// Close is called under excludeMatchersLock, or after a failed batch.
func (rf *RegexFilter) Close() error {
	if rf.cmd != nil && rf.cmd.Process != nil {
		_ = rf.cmd.Process.Kill()
		_ = rf.cmd.Wait()
	}
	if rf.stdin != nil {
		_ = rf.stdin.Close()
	}
	rf.cmd = nil
	return nil
}

// readPatterns drops trailing whitespace and empty lines: grep treats them as a
// part of the pattern and as a match for everything. The file stays untouched,
// because refresh-state.sh takes any change of its metadata for a new edit.
func readPatterns(file string) (patterns []byte, err error) {
	data, err := os.ReadFile(file)
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}
	for line := range bytes.Lines(data) {
		if line = bytes.TrimRight(line, " \t\r\n\v\f"); len(line) > 0 {
			patterns = append(append(patterns, line...), '\n')
		}
	}
	return patterns, nil
}

func NewRegexFilter(file string) (*RegexFilter, error) {
	patterns, err := readPatterns(file)
	if err != nil {
		return nil, err
	}
	rf := &RegexFilter{patternText: patterns, empty: len(patterns) == 0}
	if rf.empty {
		return rf, nil
	}
	rf.excluded = make(map[string]bool)
	// Validate on reload so an invalid pattern keeps the old filter active.
	cmd := exec.Command("grep", "-a", "-E", "-f", "-", "/dev/null")
	cmd.Stdin = bytes.NewReader(patterns)
	output, err := cmd.CombinedOutput()
	var exitErr *exec.ExitError
	if err != nil && !(errors.As(err, &exitErr) && exitErr.ExitCode() == 1) {
		return nil, fmt.Errorf("invalid exclude filter %s: %w: %s", file, err, output)
	}
	if err := rf.start(); err != nil {
		_ = rf.Close()
		return nil, err
	}
	return rf, nil
}

var DefaultClient string

func adaptList(w http.ResponseWriter, r *http.Request) {
	req := ListRequest{
		FilterCustom: true, //
		FilterDist:   false,
		Allow:        true, // default (adds @@)
		Suffix:       true,
		Raw:          false,
		DnsRewrite:   "REFUSED",
	}

	query := r.URL.Query()
	if err := decoder.Decode(&req, query); err != nil {
		http.Error(w, fmt.Sprintf("Invalid request body: %v", err), http.StatusBadRequest)
		return
	}

	req.Format = strings.ToLower(req.Format)
	if err := req.validate(); err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return
	}

	if req.Exclude {
		req.Allow, req.Raw, req.Suffix = false, false, true
		req.DnsRewrite = "REFUSED"
		if req.Client == "" {
			req.Client = "az-local|az-world|az-resolver"
		}
		if !query.Has("important") {
			req.Important = true
		}
		req.FilterCustom, req.FilterDist = false, false
	} else if req.Client == "" {
		req.Client = DefaultClient
	}

	var reader io.Reader
	if req.Url != "" {
		// Create a new HTTP request
		reqRemote, err := http.NewRequestWithContext(r.Context(), http.MethodGet, req.Url, nil)
		if err != nil {
			http.Error(w, fmt.Sprintf("Failed to create request: %v", err), http.StatusBadRequest)
			return
		}

		// Keep a useful User-Agent without forwarding credentials or internal headers.
		if userAgent := r.Header.Get("User-Agent"); userAgent != "" {
			reqRemote.Header.Set("User-Agent", userAgent)
		}

		// Perform the request
		resp, err := listHTTPClient.Do(reqRemote)
		if err != nil {
			http.Error(w, fmt.Sprintf("Failed to download list: %v", err), http.StatusBadGateway)
			return
		}
		defer resp.Body.Close()

		if resp.StatusCode != http.StatusOK {
			http.Error(w, fmt.Sprintf("Remote server returned %d", resp.StatusCode), http.StatusBadGateway)
			return
		}

		if resp.Header.Get("Content-Encoding") == "gzip" {
			gz, err := gzip.NewReader(resp.Body)
			if err != nil {
				http.Error(w, fmt.Sprintf("Cant uncompress response: %v", err), http.StatusInternalServerError)
				return
			}
			defer gz.Close()
			reader = gz
		} else {
			reader = resp.Body
		}

		mediaType, _, _ := mime.ParseMediaType(resp.Header.Get("Content-Type"))
		if mediaType == "application/json" && req.Format == "" {
			req.Format = "json"
		}

	} else if req.File != "" {
		file, err := openAllowedListFile(req.File)
		if err != nil {
			status := http.StatusInternalServerError
			if errors.Is(err, errListFileNotAllowed) {
				status = http.StatusForbidden
			}
			http.Error(w, fmt.Sprintf("Failed to open local file: %v", err), status)
			return
		}
		defer file.Close()
		reader = file
	} else {
		http.Error(w, "Url or File required", http.StatusBadRequest)
		return
	}

	if req.Format == "" {
		req.Format = "auto"
		if req.Raw || req.Regex {
			req.Format = "list"
		}
	}

	// Create a flusher to stream output
	flusher, ok := w.(http.Flusher)
	if !ok {
		http.Error(w, "Streaming not supported", http.StatusInternalServerError)
		return
	}

	abort := func(err error) {
		log.Printf("[ERROR] list response aborted: %v", err)
		panic(http.ErrAbortHandler)
	}

	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	started := false

	render := req.renderer()
	writer := bufio.NewWriterSize(w, 32*1024)
	var buffer []listRule
	// Do not hold the lock while writing: a client that stops reading would block
	// /update/ and, behind it, every other list.
	filterBuffer := func() (err error) {
		excludeMatchersLock.RLock()
		defer excludeMatchersLock.RUnlock()
		if req.FilterDist {
			if buffer, err = excludeMatcherDist.Filter(buffer); err != nil {
				return err
			}
		}
		if req.FilterCustom {
			buffer, err = excludeMatcherCustom.Filter(buffer)
		}
		return err
	}
	processBuffer := func() {
		if err := filterBuffer(); err != nil {
			abort(err)
		}
		for _, rule := range buffer {
			started = true
			if _, err := writer.WriteString(render(rule)); err != nil {
				abort(err)
			}
			if err := writer.WriteByte('\n'); err != nil {
				abort(err)
			}
		}
		if err := writer.Flush(); err != nil {
			abort(err)
		}
		if started {
			flusher.Flush()
		}
		buffer = buffer[:0]
	}
	processRule := func(rule listRule) {
		buffer = append(buffer, rule)
		if len(buffer) > 1000 {
			processBuffer()
		}
	}
	source := req.File
	if req.Url != "" {
		source = req.Url
	}
	if err := req.parser(r.Context(), source).Parse(reader, processRule); err != nil {
		if started {
			abort(err)
		}
		http.Error(w, fmt.Sprintf("Failed to parse list: %v", err), http.StatusBadGateway)
		return
	}

	processBuffer()
	flusher.Flush()
}

var excludeDistFile = "/root/antizapret/config/exclude-hosts-dist.txt"
var excludeCustomFile = "/root/antizapret/config/custom/exclude-hosts-custom.txt"

func updateRegexFilter() error {
	excludeMatchersLock.Lock()
	defer excludeMatchersLock.Unlock()

	newDist, err := NewRegexFilter(excludeDistFile)
	if err != nil {
		return err
	}

	newCustom, err := NewRegexFilter(excludeCustomFile)
	if err != nil {
		if excludeMatcherCustom != nil {
			_ = newDist.Close()
			return err
		}
		// There is no previous filter at startup. A typo in the custom file must
		// not take down every list; /update/ keeps failing until it is fixed.
		log.Printf("[ERROR] custom exclusions are disabled: %v", err)
		newCustom = &RegexFilter{empty: true}
	}

	oldDist := excludeMatcherDist
	oldCustom := excludeMatcherCustom
	excludeMatcherDist = newDist
	excludeMatcherCustom = newCustom

	if oldDist != nil {
		_ = oldDist.Close()
	}
	if oldCustom != nil {
		_ = oldCustom.Close()
	}
	return nil
}

func update(w http.ResponseWriter, r *http.Request) {
	error := updateRegexFilter()
	if error != nil {
		http.Error(w, fmt.Sprintf("Failed to update exclude lists: %v", error), http.StatusInternalServerError)
		return
	}
	if err := publishConfigMD5(); err != nil {
		http.Error(w, fmt.Sprintf("Failed to publish configuration checksum: %v", err), http.StatusInternalServerError)
		return
	}
	w.WriteHeader(http.StatusOK)
	fmt.Fprintln(w, "ok")
}

// responseWriterWrapper captures the status code and bytes written
type responseWriterWrapper struct {
	http.ResponseWriter
	statusCode int
	bytesSent  int
}

func (rw *responseWriterWrapper) WriteHeader(code int) {
	if rw.statusCode != 0 {
		// Already written
		return
	}
	rw.statusCode = code
	rw.ResponseWriter.WriteHeader(code)
}

func (rw *responseWriterWrapper) Write(b []byte) (int, error) {
	// Ensure status code is set (in case WriteHeader wasn’t called explicitly)
	if rw.statusCode == 0 {
		rw.WriteHeader(http.StatusOK)
	}
	n, err := rw.ResponseWriter.Write(b)
	rw.bytesSent += n
	return n, err
}

// Implement http.Flusher by forwarding
func (rw *responseWriterWrapper) Flush() {
	if flusher, ok := rw.ResponseWriter.(http.Flusher); ok {
		flusher.Flush()
	}
}

func loggingMiddleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()

		ip := r.RemoteAddr
		if forwarded := r.Header.Get("X-Forwarded-For"); forwarded != "" {
			ip = forwarded
		}

		// Wrap the ResponseWriter
		wrapped := &responseWriterWrapper{ResponseWriter: w}

		// Log request start
		log.Printf("[REQ] %s %s?%s from %s", r.Method, r.URL.Path, r.URL.RawQuery, ip)

		next.ServeHTTP(wrapped, r)

		// Log request end with status and duration
		duration := time.Since(start)
		log.Printf("[RES] %s %s?%s -> %d (%d bytes, %v)", r.Method, r.URL.Path, r.URL.RawQuery, wrapped.statusCode, wrapped.bytesSent, duration)
	})
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "--publish-config-md5" {
		if err := publishConfigMD5(); err != nil {
			log.Fatal(err)
		}
		return
	}
	DefaultClient = os.Getenv("CLIENT")
	runtime.GOMAXPROCS(runtime.NumCPU())

	err := updateRegexFilter()
	if err != nil {
		log.Fatalf("Failed to initialize regex filters: %v", err)
		panic(err)
	}
	if err := publishConfigMD5(); err != nil {
		log.Fatalf("Failed to publish configuration checksum: %v", err)
	}
	defer func() {
		if excludeMatcherDist != nil {
			excludeMatcherDist.Close()
		}
		if excludeMatcherCustom != nil {
			excludeMatcherCustom.Close()
		}
	}()
	// Create a mux so we can wrap all handlers with logging
	r := http.NewServeMux()

	// Optional trailing slash via regex
	r.HandleFunc(`/list/`, adaptList)
	r.HandleFunc(`/doall/`, doallHandler)
	r.HandleFunc(`/update/`, update)
	r.HandleFunc(`/config-md5/`, configMd5Handler)

	server := &http.Server{
		Addr:    ":80",
		Handler: loggingMiddleware(r),
	}

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	go func() {
		fmt.Println("Starting server on http://localhost" + server.Addr)
		// Shutdown makes ListenAndServe return before active requests finish.
		if err := server.ListenAndServe(); !errors.Is(err, http.ErrServerClosed) {
			log.Fatal(err)
		}
	}()

	// Block main execution until a termination signal is caught
	<-ctx.Done()
	log.Println("Shutting down server gracefully...")

	// Create a deadline context for the shutdown process (e.g., 1 seconds)
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 1*time.Second)
	defer cancel()

	// Trigger the graceful shutdown
	if err := server.Shutdown(shutdownCtx); err != nil {
		log.Fatalf("Server graceful shutdown failed: %v", err)
	}

	log.Println("Server exited cleanly.")

}
