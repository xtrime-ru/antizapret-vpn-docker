package main

import (
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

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
