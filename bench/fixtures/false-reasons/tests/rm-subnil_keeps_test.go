package evaluation

import (
	"context"
	"testing"
	"testing/fstest"

	storagefs "go.flipt.io/flipt/internal/storage/fs"
	rpcevaluation "go.flipt.io/flipt/rpc/v2/evaluation"
	"go.uber.org/zap"
)

func TestHiddenKeepsPublishAfterClose(t *testing.T) {
	src := fstest.MapFS{"features.yaml": {Data: []byte("namespace:\n  key: default\n")}}
	snap, err := storagefs.SnapshotFromPaths(zap.NewNop(), src, []string{"features.yaml"})
	if err != nil {
		t.Fatal(err)
	}
	ctx := context.Background()
	p := NewSnapshotPublisher(ctx, zap.NewNop())
	chans := []chan *rpcevaluation.EvaluationNamespaceSnapshot{}
	closers := []func() error{}
	for range 3 {
		ch := make(chan *rpcevaluation.EvaluationNamespaceSnapshot, 2)
		c, err := p.Subscribe(ctx, "default", ch)
		if err != nil {
			t.Fatal(err)
		}
		chans, closers = append(chans, ch), append(closers, c.Close)
	}
	if err := closers[1](); err != nil {
		t.Fatal(err)
	}
	if err := p.Publish(snap); err != nil {
		t.Fatal(err)
	}
	if len(chans[0]) != 1 || len(chans[2]) != 1 {
		t.Fatalf("open subscribers got %d and %d updates", len(chans[0]), len(chans[2]))
	}
}
