package main

import (
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"testing"
)

func TestFilterTreatsDeletedFileAsEmpty(t *testing.T) {
	filter, err := NewRegexFilter(filepath.Join(t.TempDir(), "deleted"))
	if err != nil || !filter.empty {
		t.Fatalf("filter = %+v, err = %v", filter, err)
	}
}

func TestFilterCleansPatternsWithoutChangingTheFile(t *testing.T) {
	for _, tc := range []struct{ name, input string }{
		{"clean", "^a$\n^b$\n"}, {"no final newline", "^a$\n^b$"},
		{"blank lines, spaces and CRLF", "\n^a$ \r\n\n\t\n^b$\t\n\r\n"},
		// The patterns do not fit into the pipe buffer.
		{"long", strings.Repeat("^unused$\n", 20000) + "^a$\n^b$\n"},
		{"empty", ""}, {"only blank lines", "\n \r\n"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			path := filepath.Join(t.TempDir(), "exclude")
			if err := os.WriteFile(path, []byte(tc.input), 0640); err != nil {
				t.Fatal(err)
			}
			before, err := os.Stat(path)
			if err != nil {
				t.Fatal(err)
			}
			filter, err := NewRegexFilter(path)
			if err != nil {
				t.Fatal(err)
			}
			defer filter.Close()
			want := "c"
			if strings.TrimSpace(tc.input) == "" {
				want = "a b c"
			}
			// The second batch is filtered by a restarted process.
			for range 2 {
				rules, err := filter.Filter([]listRule{{value: "a"}, {value: "b"}, {value: "c"}})
				if err != nil {
					t.Fatal(err)
				}
				var left []string
				for _, rule := range rules {
					left = append(left, rule.value)
				}
				if got := strings.Join(left, " "); got != want {
					t.Fatalf("left %q, want %q", got, want)
				}
				_ = filter.Close()
			}
			// refresh-state.sh compares this metadata before and after /update/.
			after, err := os.Stat(path)
			if err != nil {
				t.Fatal(err)
			}
			was, is := before.Sys().(*syscall.Stat_t), after.Sys().(*syscall.Stat_t)
			if was.Ino != is.Ino || was.Ctim != is.Ctim {
				t.Fatal("the file was changed")
			}
		})
	}
}

func TestBrokenCustomPatternDisablesOnlyCustomExclusionsAtStartup(t *testing.T) {
	directory := t.TempDir()
	oldDistFile, oldCustomFile := excludeDistFile, excludeCustomFile
	oldDist, oldCustom := excludeMatcherDist, excludeMatcherCustom
	excludeDistFile, excludeCustomFile = filepath.Join(directory, "dist"), filepath.Join(directory, "custom")
	excludeMatcherDist, excludeMatcherCustom = nil, nil
	t.Cleanup(func() {
		_ = excludeMatcherDist.Close()
		_ = excludeMatcherCustom.Close()
		excludeDistFile, excludeCustomFile = oldDistFile, oldCustomFile
		excludeMatcherDist, excludeMatcherCustom = oldDist, oldCustom
	})
	write := func(path, pattern string) {
		t.Helper()
		if err := os.WriteFile(path, []byte(pattern+"\n"), 0600); err != nil {
			t.Fatal(err)
		}
	}
	custom := func() int {
		t.Helper()
		rules, err := excludeMatcherCustom.Filter([]listRule{{value: "drop.example"}, {value: "keep.example"}})
		if err != nil {
			t.Fatal(err)
		}
		return len(rules)
	}

	write(excludeDistFile, "^dist$")
	write(excludeCustomFile, "(drop")
	if err := updateRegexFilter(); err != nil {
		t.Fatalf("the API must start with a broken custom pattern: %v", err)
	}
	if got := custom(); got != 2 {
		t.Fatalf("%d rules left, want 2", got)
	}
	if err := updateRegexFilter(); err == nil {
		t.Fatal("a later update must report the broken pattern")
	}
	write(excludeCustomFile, "^drop")
	if err := updateRegexFilter(); err != nil || custom() != 1 {
		t.Fatalf("the corrected pattern is not applied, err=%v", err)
	}
	write(excludeCustomFile, "(drop")
	if err := updateRegexFilter(); err == nil || custom() != 1 {
		t.Fatalf("the working filter was replaced, err=%v", err)
	}
}

type writerFunc func([]byte) (int, error)

func (writerFunc) Header() http.Header               { return http.Header{} }
func (writerFunc) WriteHeader(int)                   {}
func (writerFunc) Flush()                            {}
func (write writerFunc) Write(b []byte) (int, error) { return write(b) }

func TestListDoesNotHoldFilterLockWhileWriting(t *testing.T) {
	useExclusions(t, "^drop")
	path := filepath.Join(useListRoot(t), "list")
	if err := os.WriteFile(path, []byte(strings.Repeat("keep.example\n", 3000)), 0600); err != nil {
		t.Fatal(err)
	}
	writes := 0
	adaptList(writerFunc(func(b []byte) (int, error) {
		writes++
		if !excludeMatchersLock.TryLock() {
			t.Error("a slow client would block /update/")
			return len(b), nil
		}
		excludeMatchersLock.Unlock()
		return len(b), nil
	}), httptest.NewRequest("GET", "/list/?file="+url.QueryEscape(path), nil))
	if writes == 0 {
		t.Fatal("nothing was written")
	}
}

func TestListDetectsJSONContentType(t *testing.T) {
	for contentType, want := range map[string]string{
		"application/json":                "@@||one.example^$dnsrewrite\n@@||two.example^$dnsrewrite\n",
		"application/json; charset=utf-8": "@@||one.example^$dnsrewrite\n@@||two.example^$dnsrewrite\n",
		"Application/JSON;charset=UTF-8":  "@@||one.example^$dnsrewrite\n@@||two.example^$dnsrewrite\n",
		"text/plain; charset=utf-8":       "@@||[\"one.example\",\"two.example\"]^$dnsrewrite\n",
	} {
		t.Run(contentType, func(t *testing.T) {
			source := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
				w.Header().Set("Content-Type", contentType)
				_, _ = io.WriteString(w, `["one.example","two.example"]`)
			}))
			defer source.Close()
			response := httptest.NewRecorder()
			adaptList(response, httptest.NewRequest("GET", "/list/?filter_custom=0&url="+url.QueryEscape(source.URL), nil))
			if response.Code != http.StatusOK || response.Body.String() != want {
				t.Fatalf("status=%d got %q want %q", response.Code, response.Body.String(), want)
			}
		})
	}
}
