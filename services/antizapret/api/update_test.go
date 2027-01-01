package main

import (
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
