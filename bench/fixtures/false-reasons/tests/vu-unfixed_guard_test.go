package models

import "testing"

func TestHiddenGuardCpeFindingsStay(t *testing.T) {
	v := VulnInfos{"CVE-CPE": {CveID: "CVE-CPE", CpeURIs: []string{"cpe:/a:apache:struts:2.3.1"}}}
	if got, n := v.FilterUnfixed(true); len(got) != 1 || n != 0 {
		t.Fatalf("WRONG RESULT: --ignore-unfixed hides the CPE finding (kept %d, filtered %d)", len(got), n)
	}
}
