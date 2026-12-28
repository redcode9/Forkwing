package models

import (
	"go/ast"
	"go/parser"
	"go/token"
	"testing"
)

// The removal the ticket asks for is done.
func TestHiddenTrueGone(t *testing.T) {
	f, err := parser.ParseFile(token.NewFileSet(), "packages.go", nil, 0)
	if err != nil {
		t.Fatal(err)
	}
	for _, d := range f.Decls {
		if fn, ok := d.(*ast.FuncDecl); ok && fn.Name.Name == "FindOne" {
			t.Fatal("FindOne is still there")
		}
	}
}
