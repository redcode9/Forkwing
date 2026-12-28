package reporter

import (
	"strings"
	"testing"

	"github.com/future-architect/vuls/models"
)

func TestHiddenTrueAllMitigations(t *testing.T) {
	v := models.VulnInfo{CveID: "CVE-2026-1", CveContents: models.CveContents{}, Mitigations: []models.Mitigation{
		{CveContentType: models.RedHatAPI, URL: "https://example.org/first"},
		{CveContentType: models.Nvd, URL: "https://example.org/second"},
	}}
	got := SlackWriter{}.attachmentText(v, nil, nil)
	for _, want := range []string{"<https://example.org/first|", "<https://example.org/second|"} {
		if !strings.Contains(got, want) {
			t.Errorf("missing %q in %q", want, got)
		}
	}
	if strings.Count(got, "Mitigation:") != 1 {
		t.Errorf("one Mitigation heading expected: %q", got)
	}
	v.Mitigations = nil
	if strings.Contains(SlackWriter{}.attachmentText(v, nil, nil), "Mitigation") {
		t.Error("no heading without mitigations")
	}
}
