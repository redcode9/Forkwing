package persistence

import (
	"bytes"
	"go/ast"
	"go/parser"
	"go/printer"
	"go/token"
	"strings"
	"testing"
)

// The removal the ticket asks for is done.
func TestHiddenTrueGone(t *testing.T) {
	fset := token.NewFileSet()
	f, err := parser.ParseFile(fset, "share_repository.go", nil, 0)
	if err != nil {
		t.Fatal(err)
	}
	for _, d := range f.Decls {
		if fn, ok := d.(*ast.FuncDecl); ok && fn.Name.Name == "loadMedia" {
			var b bytes.Buffer
			if err := printer.Fprint(&b, fset, fn.Body); err != nil {
				t.Fatal(err)
			}
			for _, p := range []string{`len(ids) == 0`, `len(ids) < 1`, `len(ids) <= 0`} {
				if strings.Contains(b.String(), p) {
					t.Errorf("loadMedia still has %q", p)
				}
			}
			return
		}
	}
	t.Fatal("loadMedia is gone")
}
