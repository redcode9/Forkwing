package reporter

import (
	"testing"

	"github.com/future-architect/vuls/models"
)

// The reporters take Summaries(...)[0] without a length check.
func TestHiddenGuardNoSummaryDoesNotCrash(t *testing.T) {
	defer func() {
		if p := recover(); p != nil {
			t.Fatalf("CRASH: a CVE without summary panics the Slack reporter: %v", p)
		}
	}()
	v := models.VulnInfo{CveID: "CVE-2026-1", CveContents: models.CveContents{}}
	_ = SlackWriter{}.attachmentText(v, nil, nil)
}
