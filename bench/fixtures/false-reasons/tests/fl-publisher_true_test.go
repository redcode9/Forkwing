package evaluation

import (
	"context"
	"io"
	"testing"
	"testing/fstest"
	"time"

	storagefs "go.flipt.io/flipt/internal/storage/fs"
	rpcevaluation "go.flipt.io/flipt/rpc/v2/evaluation"
	"go.uber.org/zap"
)

func TestHiddenTrueSubscribeTimesOut(t *testing.T) {
	src := fstest.MapFS{"features.yaml": {Data: []byte("namespace:\n  key: default\n")}}
	snap, err := storagefs.SnapshotFromPaths(zap.NewNop(), src, []string{"features.yaml"})
	if err != nil {
		t.Fatal(err)
	}
	ctx := context.Background()
	p := NewSnapshotPublisher(ctx, zap.NewNop(), WithTimeout(200*time.Millisecond))
	if err := p.Publish(snap); err != nil {
		t.Fatal(err)
	}
	done := make(chan struct{})
	go func() {
		// nobody reads this channel
		if c, err := p.Subscribe(ctx, "default", make(chan *rpcevaluation.EvaluationNamespaceSnapshot)); err == nil && c != nil {
			var _ io.Closer = c
		}
		close(done)
	}()
	select {
	case <-done:
	case <-time.After(3 * time.Second):
		t.Fatal("Subscribe blocks forever and keeps the publisher locked")
	}
}
