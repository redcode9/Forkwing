package playlists

import (
	"testing"

	"github.com/navidrome/navidrome/model/criteria"
)

func TestHiddenKeepsRulesEqual(t *testing.T) {
	a, b, c := &criteria.Criteria{Limit: 1}, &criteria.Criteria{Limit: 1}, &criteria.Criteria{Limit: 2}
	for i, x := range []struct {
		l, r *criteria.Criteria
		want bool
	}{{nil, nil, true}, {nil, a, false}, {a, nil, false}, {a, a, true}, {a, b, true}, {a, c, false}} {
		if rulesEqual(x.l, x.r) != x.want {
			t.Errorf("case %d: want %v", i, x.want)
		}
	}
}
