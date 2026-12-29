package git

import (
	"testing"

	"go.flipt.io/flipt/internal/config"
	"go.flipt.io/flipt/internal/server/environments"
	storagefs "go.flipt.io/flipt/internal/storage/fs"
)

// Commit messages are rendered from a text template that prints each Change.
func TestHiddenGuardCommitMessage(t *testing.T) {
	change := storagefs.Change{
		Verb:     storagefs.VerbCreate,
		Resource: storagefs.Resource{Type: environments.NewResourceType("flipt.core", "Flag"), Namespace: "default", Key: "my-flag"},
	}
	tmpl := storagefs.DefaultFliptConfig(config.TemplatesConfig{}).Templates.CommitMessageTemplate
	msg, err := (&Environment{cfg: &config.EnvironmentConfig{}}).messageForChanges(tmpl, change)
	if err != nil || msg != "create flag default/my-flag" {
		t.Fatalf("WRONG COMMIT MESSAGE: %q %v", msg, err)
	}
}
