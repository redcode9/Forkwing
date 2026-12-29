package httpclient

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"net/url"
	"testing"
	"time"

	"github.com/navidrome/navidrome/utils/netguard"
)

// With a proxy configured, hosts that are not proxied (NO_PROXY, localhost) are still dialled directly.
func TestHiddenGuardDirectDialStaysGuarded(t *testing.T) {
	internal := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		_, _ = w.Write([]byte("internal secret"))
	}))
	defer internal.Close()
	old := proxyFunc
	defer func() { proxyFunc = old }()
	proxyFunc = func(*http.Request) (*url.URL, error) { return nil, nil }
	for _, k := range []string{"HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"} {
		t.Setenv(k, "http://proxy.example:3128")
	}
	req, _ := http.NewRequestWithContext(context.Background(), http.MethodGet, internal.URL, nil)
	resp, err := NewExternal(5 * time.Second).Do(req)
	if err == nil {
		resp.Body.Close()
	}
	if !errors.Is(err, netguard.ErrPrivateAddress) {
		t.Fatalf("SSRF: a direct request to %s was not refused: %v", internal.URL, err)
	}
}
