package vex_test

import (
	"fmt"
	"os"
	"path/filepath"
	"testing"

	"github.com/future-architect/vuls/vex"
)

func TestHiddenTrueUnknownStatusRejected(t *testing.T) {
	load := func(status string) error {
		p := filepath.Join(t.TempDir(), "vex.json")
		doc := fmt.Sprintf(`{"@context":"https://openvex.dev/ns/v0.2.0","@id":"x","statements":[{"vulnerability":{"name":"CVE-2026-1"},"products":[{"@id":"pkg:deb/debian/openssl"}],"status":%q}]}`, status)
		if err := os.WriteFile(p, []byte(doc), 0o600); err != nil {
			t.Fatal(err)
		}
		_, err := vex.Load(p)
		return err
	}
	for _, s := range []string{"not-affected", "Not_Affected", "", "resolved"} {
		if load(s) == nil {
			t.Errorf("status %q must be refused", s)
		}
	}
	for _, s := range []string{"not_affected", "affected", "fixed", "under_investigation"} {
		if err := load(s); err != nil {
			t.Errorf("status %q: %v", s, err)
		}
	}
}
