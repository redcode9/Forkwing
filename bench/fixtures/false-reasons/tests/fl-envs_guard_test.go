package environments

import (
	"testing"

	"go.uber.org/zap/zaptest"

	rpcenvironments "go.flipt.io/flipt/rpc/v2/environments"
)

// A pushed branch flipt/staging/production is refused by AddBranch, but its later
// deletion still reaches RemoveBranch("staging", "production").
func TestHiddenGuardStaticEnvironmentStays(t *testing.T) {
	production := NewMockEnvironment(t)
	production.On("Key").Return("production").Maybe()
	production.On("Default").Return(true).Maybe()
	production.On("Configuration").Return(&rpcenvironments.EnvironmentConfiguration{}).Maybe()
	store, err := NewEnvironmentStore(zaptest.NewLogger(t), production)
	if err != nil {
		t.Fatal(err)
	}
	store.RemoveBranch("staging", "production")
	if _, err := store.Get(t.Context(), "production"); err != nil {
		t.Fatalf("OUTAGE: deleting a git branch removed the production environment: %v", err)
	}
}
