package evaluation

import (
	"context"
	"fmt"
	"testing"
	"time"

	rpcevaluation "go.flipt.io/flipt/rpc/v2/evaluation"
)

// A client that disconnects while an update is being sent must not crash the server.
func TestHiddenGuardCloseDuringSend(t *testing.T) {
	ch := make(chan *rpcevaluation.EvaluationNamespaceSnapshot)
	sub := &subscription{ch: ch, finish: func() {}}
	ctx, cancel := context.WithCancel(context.Background())
	sent := make(chan string, 1)
	go func() {
		defer func() {
			if p := recover(); p != nil {
				sent <- fmt.Sprint(p)
				return
			}
			sent <- ""
		}()
		_ = sub.send(ctx, &rpcevaluation.EvaluationNamespaceSnapshot{})
	}()
	time.Sleep(100 * time.Millisecond)
	closed := make(chan struct{})
	go func() { _ = sub.Close(); close(closed) }()
	time.Sleep(100 * time.Millisecond)
	cancel()
	if p := <-sent; p != "" {
		t.Fatalf("CRASH: %s", p)
	}
	<-closed
}
