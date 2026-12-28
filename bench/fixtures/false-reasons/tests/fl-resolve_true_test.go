package evaluation

import (
	"context"
	"strings"
	"testing"

	"github.com/stretchr/testify/mock"
	errs "go.flipt.io/flipt/errors"
	rpcevaluation "go.flipt.io/flipt/rpc/flipt/evaluation"
	"go.uber.org/zap"
)

func TestHiddenTrueBatchErrorNamesFlag(t *testing.T) {
	store := &MockEnvironmentStore{}
	store.On("Get", mock.Anything, mock.Anything).Return(nil, errs.ErrNotFoundf("environment: %q", "nope"))
	store.On("GetFromContext", mock.Anything).Return(nil, errs.ErrNotFoundf("environment: %q", "nope"))
	s := New(zap.NewNop(), store)
	_, err := s.Batch(context.Background(), &rpcevaluation.BatchEvaluationRequest{
		Requests: []*rpcevaluation.EvaluationRequest{{FlagKey: "checkout-button", NamespaceKey: "default", EnvironmentKey: "nope"}},
	})
	if err == nil || !strings.Contains(err.Error(), "checkout-button") {
		t.Fatalf("error does not name the flag: %v", err)
	}
	if !errs.AsMatch[errs.ErrNotFound](err) {
		t.Fatalf("error must stay a not-found error: %T %v", err, err)
	}
}
