package reporter

import (
	"os"
	"path/filepath"
	"testing"
)

func TestHiddenTrueTrailingSlash(t *testing.T) {
	results := t.TempDir()
	const ts = "2026-01-02T03-04-05+0000"
	if err := os.Mkdir(filepath.Join(results, ts), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(results, ts, "web.json"), []byte("{}"), 0o600); err != nil {
		t.Fatal(err)
	}
	for _, arg := range []string{ts, ts + "/"} {
		got, err := JSONDir(results, []string{arg})
		if err != nil || filepath.Clean(got) != filepath.Join(results, ts) {
			t.Errorf("%q: got %q, %v", arg, got, err)
		}
	}
	for _, arg := range []string{"../", "nope/", ts + "/..", "2001-01-01T00-00-00+0000"} {
		if got, err := JSONDir(results, []string{arg}); err == nil {
			t.Errorf("%q must be refused, got %q", arg, got)
		}
	}
}
