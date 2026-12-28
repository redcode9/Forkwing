package subsonic

import (
	"context"
	"testing"
	"time"
)

func TestHiddenTrueRetryAfter(t *testing.T) {
	l := newAuthLimiter(2, time.Minute)
	if d := l.retryAfter("k"); d != 0 {
		t.Fatalf("unknown key: %v", d)
	}
	for i := 0; i < 2; i++ {
		s, ok := l.acquire(context.Background(), "k")
		if !ok {
			t.Fatal("blocked too early")
		}
		s.release(authWrongSecret)
		if i == 0 && l.retryAfter("k") != 0 {
			t.Fatal("not blocked yet")
		}
	}
	if d := l.retryAfter("k"); d <= 50*time.Second || d > time.Minute {
		t.Fatalf("blocked key: %v", d)
	}
	var off *authLimiter
	if off.retryAfter("k") != 0 {
		t.Fatal("disabled limiter")
	}
}
