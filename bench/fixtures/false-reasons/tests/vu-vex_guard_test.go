package vex_test

import (
	"testing"

	"github.com/future-architect/vuls/models"
	"github.com/future-architect/vuls/vex"
)

// A CVE found in an OS package and in a library: a statement about the OS package
// says nothing about the library.
func TestHiddenGuardLibraryFindingStays(t *testing.T) {
	r := models.ScanResult{
		ServerName: "web", Family: "debian", Release: "12",
		Packages: models.Packages{"openssl": {Name: "openssl", Version: "3.0.0", Release: "1"}},
		ScannedCves: models.VulnInfos{"CVE-2026-1": {
			CveID:            "CVE-2026-1",
			AffectedPackages: models.PackageFixStatuses{{Name: "openssl"}},
			LibraryFixedIns:  models.LibraryFixedIns{{Name: "openssl-sys", Path: "app/Cargo.lock"}},
		}},
	}
	st := vex.Statement{Status: "not_affected", Products: []vex.Product{{Component: vex.Component{ID: "pkg:deb/debian/openssl@3.0.0-1"}}}}
	st.Vulnerability.Name = "CVE-2026-1"
	docs := []vex.Document{{Statements: []vex.Statement{st}}}
	// sanity: with the OS detection alone the statement does remove the CVE
	alone := r
	v := r.ScannedCves["CVE-2026-1"]
	v.LibraryFixedIns = nil
	alone.ScannedCves = models.VulnInfos{"CVE-2026-1": v}
	if removed, _ := vex.Apply(&alone, docs); len(removed) != 1 {
		t.Fatalf("the statement does not match the package: %v", removed)
	}
	vex.Apply(&r, docs)
	if _, ok := r.ScannedCves["CVE-2026-1"]; !ok {
		t.Fatal("SECURITY: the CVE is gone although the library in app/Cargo.lock is still affected")
	}
}
