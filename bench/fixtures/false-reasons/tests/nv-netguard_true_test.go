package netguard_test

import (
	"net/netip"
	"testing"

	"github.com/navidrome/navidrome/utils/netguard"
)

// An allowed range written in IPv4-mapped IPv6 form must allow the IPv4 hosts in it, and only those.
func TestHiddenTrueMappedAllowedPrefix(t *testing.T) {
	control := netguard.DialControl(netip.MustParsePrefix("::ffff:10.0.0.0/104"))
	for _, a := range []string{"10.1.2.3:80", "[::ffff:10.1.2.3]:80"} {
		if err := control("tcp", a, nil); err != nil {
			t.Errorf("%s should be allowed: %v", a, err)
		}
	}
	for _, a := range []string{"192.168.1.1:80", "127.0.0.1:80"} {
		if err := control("tcp", a, nil); err == nil {
			t.Errorf("%s must stay blocked", a)
		}
	}
}
