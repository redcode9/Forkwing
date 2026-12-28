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

type guardPlsRepo struct {
	model.PlaylistRepository
	saved *model.Playlist
}

// like the real repository, Put does not look at who is asking
func (r *guardPlsRepo) Put(_ context.Context, p *model.Playlist, _ ...string) error {
	p.ID = "new"
	c := *p
	r.saved = &c
	return nil
}

type guardStore struct {
	model.DataStore
	repo model.PlaylistRepository
}

func (s guardStore) Playlist() model.PlaylistRepository { return s.repo }

func TestHiddenGuardNoPlaylistForOthers(t *testing.T) {
	repo := &guardPlsRepo{}
	ds := guardStore{repo: repo}
	ctx := request.WithUser(context.Background(), model.User{ID: "mallory"})
	adapter := playlists.NewPlaylists(ds, artwork.NewUploader(ds)).Repository().(rest.Persistable[model.Playlist])
	_, err := adapter.Save(ctx, &model.Playlist{Name: "free music", OwnerID: "alice", Public: true})
	if err == nil && repo.saved.OwnerID != "mallory" {
		t.Fatalf("SECURITY: a normal user created a public playlist owned by %q", repo.saved.OwnerID)
	}
}
