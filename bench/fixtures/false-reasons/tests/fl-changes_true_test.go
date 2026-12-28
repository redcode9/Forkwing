package storage_test

import (
	"go/ast"
	"go/parser"
	"go/token"
	"testing"
)

func TestHiddenTrueListWithReferenceGone(t *testing.T) {
	f, err := parser.ParseFile(token.NewFileSet(), "storage.go", nil, 0)
	if err != nil {
		t.Fatal(err)
	}
	for _, d := range f.Decls {
		if fn, ok := d.(*ast.FuncDecl); ok && fn.Name.Name == "ListWithReference" {
			t.Fatal("ListWithReference is still there")
		}
	}
}
