package playlists

import (
	"context"
	"testing"

	"github.com/navidrome/navidrome/model"
)

type keepsRepo struct{ model.PlaylistRepository }

func (keepsRepo) Tracks(context.Context, string, bool) model.PlaylistTrackRepository { return nil }

type keepsStore struct{ model.DataStore }

func (keepsStore) Playlist() model.PlaylistRepository { return keepsRepo{} }

// Callers compare the result with nil to answer "not found".
func TestHiddenKeepsUnknownPlaylistIsNil(t *testing.T) {
	s := &playlists{ds: keepsStore{}}
	if got := s.TracksRepository(context.Background(), "nope", false); got != nil {
		t.Fatalf("an unknown playlist must give a nil repository, got %#v", got)
	}
}
