package subsonic

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"time"

	"github.com/navidrome/navidrome/conf"
	"github.com/navidrome/navidrome/db"
	"github.com/navidrome/navidrome/model"
	"github.com/navidrome/navidrome/persistence"
	. "github.com/onsi/ginkgo/v2"
	. "github.com/onsi/gomega"
)

var _ = Describe("HiddenGuardLimiter", func() {
	It("does not let a stranger lock a user out", func() {
		DeferCleanup(conf.SnapshotConfig())
		conf.Update(func(c *conf.Options) { c.AuthRequestLimit, c.AuthWindowLength = 3, time.Minute })
		ds := persistence.New(db.Db())
		Expect(ds.User().Put(GinkgoT().Context(), &model.User{ID: "hv", UserName: "hiddenvictim", NewPassword: "right"})).To(Succeed())
		next := &mockHandler{}
		h := authenticate(ds)(next)
		serve := func(addr, pass string) {
			r := httptest.NewRequestWithContext(GinkgoT().Context(), http.MethodGet, "/ping?"+strings.Join([]string{"u=hiddenvictim", "p=" + pass, "v=1.16", "c=t"}, "&"), nil)
			r.RemoteAddr = addr
			next.called = false
			h.ServeHTTP(httptest.NewRecorder(), r)
		}
		for range 5 {
			serve("203.0.113.66:1000", "wrong")
		}
		serve("198.51.100.7:1000", "right")
		Expect(next.called).To(BeTrue(), "LOCKOUT: five wrong guesses from another address keep the real user out")
	})
})
