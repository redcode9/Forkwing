package artwork

import (
	"context"
	"os"
	"path/filepath"
	"testing"
	"time"
)

// One directory that cannot be read must not stop the sweep of the rest.
func TestHiddenTrueSweepSkipsUnreadableDir(t *testing.T) {
	root := t.TempDir()
	bad := filepath.Join(root, "00", "00")
	orphan := filepath.Join(root, "ff", "ff", "ffff000000000000.jpg")
	if err := os.MkdirAll(bad, 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.MkdirAll(filepath.Dir(orphan), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(orphan, []byte("x"), 0o644); err != nil {
		t.Fatal(err)
	}
	old := time.Now().Add(-2 * time.Hour)
	if err := os.Chtimes(orphan, old, old); err != nil {
		t.Fatal(err)
	}
	if err := os.Chmod(bad, 0); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = os.Chmod(bad, 0o755) })

	_, _ = NewImageStore(root).Sweep(context.Background(), time.Now().Add(-time.Hour), func(string, string) bool { return false })
	if _, err := os.Stat(orphan); !os.IsNotExist(err) {
		t.Fatalf("orphan after the unreadable directory was not removed: %v", err)
	}
}
