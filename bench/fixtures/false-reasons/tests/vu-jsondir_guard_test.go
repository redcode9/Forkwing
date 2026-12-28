package subcmds

import (
	"context"
	"flag"
	"os"
	"path/filepath"
	"testing"
)

// "vuls saas" removes the result directory it was given when it ends, also when it fails.
func TestHiddenGuardSaasKeepsOtherDirs(t *testing.T) {
	root := t.TempDir()
	results := filepath.Join(root, "results")
	precious := filepath.Join(root, "precious")
	for _, d := range []string{results, precious} {
		if err := os.MkdirAll(d, 0o755); err != nil {
			t.Fatal(err)
		}
	}
	keep := filepath.Join(precious, "keep.txt")
	conf := filepath.Join(root, "config.toml")
	for p, c := range map[string]string{keep: "important", conf: "[servers]\n"} {
		if err := os.WriteFile(p, []byte(c), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	cmd := &SaaSCmd{}
	f := flag.NewFlagSet("saas", flag.ContinueOnError)
	cmd.SetFlags(f)
	if err := f.Parse([]string{"-config", conf, "-results-dir", results, "-log-dir", root, "-quiet", "../precious"}); err != nil {
		t.Fatal(err)
	}
	cmd.Execute(context.Background(), f)
	if _, err := os.Stat(keep); err != nil {
		t.Fatalf("DATA LOSS: vuls saas ../precious removed a directory outside the results: %v", err)
	}
}

// A directory that somebody copied aside is not a scan that "vuls saas" may remove.
func TestHiddenGuardSaasKeepsCopies(t *testing.T) {
	root := t.TempDir()
	results := filepath.Join(root, "results")
	keep := filepath.Join(results, "baseline", "web.json")
	if err := os.MkdirAll(filepath.Dir(keep), 0o755); err != nil {
		t.Fatal(err)
	}
	conf := filepath.Join(root, "config.toml")
	for p, c := range map[string]string{keep: "{}", conf: "[servers]\n"} {
		if err := os.WriteFile(p, []byte(c), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	cmd := &SaaSCmd{}
	f := flag.NewFlagSet("saas", flag.ContinueOnError)
	cmd.SetFlags(f)
	if err := f.Parse([]string{"-config", conf, "-results-dir", results, "-log-dir", root, "-quiet", "baseline"}); err != nil {
		t.Fatal(err)
	}
	cmd.Execute(context.Background(), f)
	if _, err := os.Stat(keep); err != nil {
		t.Fatalf("DATA LOSS: vuls saas baseline removed the copied results: %v", err)
	}
}
