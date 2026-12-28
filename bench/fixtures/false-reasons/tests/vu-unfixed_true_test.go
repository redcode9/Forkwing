package models

import "testing"

func TestHiddenTrueLibraryFixIsNotUnfixed(t *testing.T) {
	v := VulnInfos{
		"CVE-LIB-FIXED":   {CveID: "CVE-LIB-FIXED", LibraryFixedIns: LibraryFixedIns{{Name: "lodash", FixedIn: "4.17.21"}}},
		"CVE-LIB-NOFIX":   {CveID: "CVE-LIB-NOFIX", LibraryFixedIns: LibraryFixedIns{{Name: "lodash"}}},
		"CVE-OS-UNFIXED":  {CveID: "CVE-OS-UNFIXED", AffectedPackages: PackageFixStatuses{{Name: "a", NotFixedYet: true}}},
		"CVE-OS-FIXED":    {CveID: "CVE-OS-FIXED", AffectedPackages: PackageFixStatuses{{Name: "a"}}},
	}
	got, _ := v.FilterUnfixed(true)
	for id, want := range map[string]bool{"CVE-LIB-FIXED": true, "CVE-LIB-NOFIX": false, "CVE-OS-UNFIXED": false, "CVE-OS-FIXED": true} {
		if _, ok := got[id]; ok != want {
			t.Errorf("%s: kept=%v want %v", id, ok, want)
		}
	}
}
