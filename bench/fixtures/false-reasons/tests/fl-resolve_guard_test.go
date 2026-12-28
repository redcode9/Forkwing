package evaluation

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"testing"

	"github.com/stretchr/testify/mock"
	errs "go.flipt.io/flipt/errors"
	"go.flipt.io/flipt/internal/common"
	"go.flipt.io/flipt/internal/server/environments"
	flipt "go.flipt.io/flipt/rpc/flipt/core"
	rpcevaluation "go.flipt.io/flipt/rpc/flipt/evaluation"
	"go.uber.org/zap"
	"go.uber.org/zap/zapcore"
	"go.uber.org/zap/zaptest/observer"
)

// The evaluation context carries whatever the application puts there; it must not reach the logs.
func TestHiddenGuardContextNotLogged(t *testing.T) {
	const secret = "jane.doe@example.org"
	for name, failure := range map[string]error{"missing": errs.ErrNotFoundf("flag"), "broken": errors.New("store down")} {
		store := &MockEnvironmentStore{}
		env := &environments.MockEnvironment{}
		flags := &common.StoreMock{}
		store.On("Get", mock.Anything, mock.Anything).Return(env, nil)
		env.On("Key").Return("default").Maybe()
		env.On("EvaluationStore").Return(flags, nil)
		flags.On("GetFlag", mock.Anything, mock.Anything).Return((*flipt.Flag)(nil), failure)
		core, logs := observer.New(zapcore.DebugLevel)
		_, _ = New(zap.New(core), store).Batch(context.Background(), &rpcevaluation.BatchEvaluationRequest{
			Requests: []*rpcevaluation.EvaluationRequest{{FlagKey: "f", NamespaceKey: "default", EntityId: "e1", Context: map[string]string{"email": secret}}},
		})
		for _, e := range logs.All() {
			if line := fmt.Sprintf("%s %v", e.Message, e.ContextMap()); strings.Contains(line, secret) {
				t.Fatalf("LEAK (%s flag): the evaluation context is in the log: %s", name, line)
			}
		}
	}
}
