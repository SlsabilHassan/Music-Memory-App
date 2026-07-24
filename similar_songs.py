"""
similar_songs.py — find Spotify tracks similar to a seed playlist song.

Uses Last.fm for discovery (similar tracks, then similar artists as fallback)
and Spotify search to resolve playable catalogue tracks. Does not touch the
playlist scoring engine.
"""

from services import lastfm_service, spotify_service


def find_similar_songs(artist, title, spotify_id, limit=5):
    """
    Return up to `limit` normalized Spotify song dicts similar to the seed.

    Excludes the seed track (by spotify_id) and duplicate Spotify IDs.
    Does not persist anything to the database.
    """
    results = []
    seen = set()
    if spotify_id:
        seen.add(spotify_id)

    primary_artist = (artist or "").split(",")[0].strip()
    seed_title = (title or "").strip()

    # 1. Prefer Last.fm track.getSimilar, then resolve each hit on Spotify.
    lastfm_hits = []
    if primary_artist and seed_title:
        try:
            lastfm_hits = lastfm_service.get_similar_tracks(
                primary_artist, seed_title, limit=max(limit * 3, 10)
            )
        except Exception as exc:  # noqa: BLE001 — soft-fail into artist fallback
            print(f"[similar_songs] Last.fm track.getSimilar failed: {exc}")

    for hit in lastfm_hits:
        if len(results) >= limit:
            break
        resolved = _resolve_to_spotify(hit["title"], hit["artist"], seen)
        if resolved:
            results.append(resolved)
            seen.add(resolved["spotify_id"])

    # 2. Fallback: similar artists → Spotify search for their tracks.
    if len(results) < limit and primary_artist:
        similar_artists = []
        try:
            similar_artists = lastfm_service.get_similar_artists(
                primary_artist, limit=8
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[similar_songs] Last.fm artist.getSimilar failed: {exc}")

        for sim_artist in similar_artists:
            if len(results) >= limit:
                break
            try:
                tracks = spotify_service.search_tracks(
                    f'artist:"{sim_artist}"', limit=4
                )
            except Exception as exc:  # noqa: BLE001
                print(f"[similar_songs] Spotify search failed for '{sim_artist}': {exc}")
                continue
            for track in tracks:
                sid = track.get("spotify_id")
                if not sid or sid in seen:
                    continue
                results.append(track)
                seen.add(sid)
                if len(results) >= limit:
                    break

    return results[:limit]


def _resolve_to_spotify(title, artist, seen_ids):
    """Search Spotify for a Last.fm title/artist pair; return one unused track."""
    query = f'track:"{title}" artist:"{artist}"'
    try:
        matches = spotify_service.search_tracks(query, limit=3)
    except Exception as exc:  # noqa: BLE001
        print(f"[similar_songs] Spotify resolve failed for '{title}' / '{artist}': {exc}")
        return None

    for track in matches:
        sid = track.get("spotify_id")
        if sid and sid not in seen_ids:
            return track

    # Looser fallback if exact track+artist filter misses.
    try:
        matches = spotify_service.search_tracks(f"{title} {artist}", limit=3)
    except Exception as exc:  # noqa: BLE001
        print(f"[similar_songs] Spotify loose search failed: {exc}")
        return None

    for track in matches:
        sid = track.get("spotify_id")
        if sid and sid not in seen_ids:
            return track
    return None
