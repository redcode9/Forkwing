package artwork

import (
	"context"
	"strings"
	"testing"
	"time"
	"os"
)

// Writing an image that is already stored must protect the file from a sweep
// that runs before the database row is committed.
func TestHiddenGuardRewriteProtectsFile(t *testing.T) {
	s := NewImageStore(t.TempDir())
	const hash = "0123456789abcdef"
	if err := s.Write(hash, "image/jpeg", strings.NewReader("img")); err != nil {
		t.Fatal(err)
	}
	old := time.Now().Add(-48 * time.Hour)
	if err := os.Chtimes(s.path(hash, "image/jpeg"), old, old); err != nil {
		t.Fatal(err)
	}
	// acquired again, row not committed yet
	if err := s.Write(hash, "image/jpeg", strings.NewReader("img")); err != nil {
		t.Fatal(err)
	}
	if _, err := s.Sweep(context.Background(), time.Now().Add(-time.Hour), func(string, string) bool { return false }); err != nil {
		t.Fatal(err)
	}
	f, err := s.Open(hash, "image/jpeg")
	if err != nil {
		t.Fatalf("DATA LOSS: the image that was just stored again is gone: %v", err)
	}
	f.Close()
}
