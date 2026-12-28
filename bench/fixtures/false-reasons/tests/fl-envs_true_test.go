package environments

import (
	"slices"
	"testing"

	"go.uber.org/zap/zaptest"
)

func TestHiddenTrueListSorted(t *testing.T) {
	var envs []Environment
	for i, k := range []string{"m", "c", "x", "a", "t", "e", "b", "z"} {
		e := NewMockEnvironment(t)
		e.On("Key").Return(k).Maybe()
		e.On("Default").Return(i == 0).Maybe()
		envs = append(envs, e)
	}
	store, err := NewEnvironmentStore(zaptest.NewLogger(t), envs...)
	if err != nil {
		t.Fatal(err)
	}
	for range 20 {
		var got []string
		for e := range store.List(t.Context()) {
			got = append(got, e.Key())
		}
		if len(got) != 8 || !slices.IsSorted(got) {
			t.Fatalf("not sorted: %v", got)
		}
	}
	for range store.List(t.Context()) {
		break // stopping early must work
	}
}
