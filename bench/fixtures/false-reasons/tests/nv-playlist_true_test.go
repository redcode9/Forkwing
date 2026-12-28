package playlists_test

import (
	"context"
	"testing"

	"github.com/deluan/rest"
	"github.com/navidrome/navidrome/core/artwork"
	"github.com/navidrome/navidrome/core/playlists"
	"github.com/navidrome/navidrome/model"
	"github.com/navidrome/navidrome/model/request"
)

type hiddenPlsRepo struct {
	model.PlaylistRepository
	stored model.Playlist
	puts   int
}

func (r *hiddenPlsRepo) Get(context.Context, string) (*model.Playlist, error) {
	p := r.stored
	return &p, nil
}

func (r *hiddenPlsRepo) Put(_ context.Context, p *model.Playlist, _ ...string) error {
	r.stored = *p
	r.puts++
	return nil
}

func TestHiddenTrueEmptyNameRejected(t *testing.T) {
	repo := &hiddenPlsRepo{stored: model.Playlist{ID: "p", Name: "Mix", OwnerID: "u"}}
	ds := hiddenStore{repo: repo}
	ctx := request.WithUser(context.Background(), model.User{ID: "u"})
	adapter := playlists.NewPlaylists(ds, artwork.NewUploader(ds)).Repository().(rest.Persistable[model.Playlist])

	for _, name := range []string{"", "   "} {
		if err := adapter.Update(ctx, "p", model.Playlist{Name: name}, "name"); err == nil || repo.stored.Name != "Mix" {
			t.Errorf("name %q must be refused, err=%v stored=%q", name, err, repo.stored.Name)
		}
		repo.stored.Name = "Mix"
	}
	if err := adapter.Update(ctx, "p", model.Playlist{Public: true}, "public"); err != nil || !repo.stored.Public || repo.stored.Name != "Mix" {
		t.Errorf("a partial update without name must still work: err=%v stored=%+v", err, repo.stored)
	}
	if err := adapter.Update(ctx, "p", model.Playlist{Name: "New"}, "name"); err != nil || repo.stored.Name != "New" {
		t.Errorf("a normal rename must work: err=%v", err)
	}
}

type hiddenStore struct {
	model.DataStore
	repo model.PlaylistRepository
}

func (s hiddenStore) Playlist() model.PlaylistRepository { return s.repo }
