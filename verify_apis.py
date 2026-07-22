"""
verify_apis.py — prove both APIs work before building recommendation logic.

Runs:
  1. One basic Spotify search.
  2. One basic Last.fm artist search (similar artists + top tracks).

Usage:
    1. Fill in your credentials in .env
    2. python verify_apis.py
"""

from services import spotify_service, lastfm_service


def test_spotify():
    print("=" * 60)
    print("SPOTIFY  — searching: artist:\"Abdel Halim Hafez\" year:1958-1976")
    print("=" * 60)
    tracks = spotify_service.search_tracks(
        'artist:"Abdel Halim Hafez" year:1958-1976', limit=5
    )
    if not tracks:
        print("  No tracks returned (search worked, but 0 results).")
    for t in tracks:
        print(f"  • {t['title']} — {t['artist']} ({t['release_year']})")
        print(f"    {t['spotify_url']}")
    print(f"\n  Spotify OK — {len(tracks)} track(s) returned.\n")


def test_lastfm():
    print("=" * 60)
    print("LAST.FM  — artist: Abdel Halim Hafez")
    print("=" * 60)
    similar = lastfm_service.get_similar_artists("Abdel Halim Hafez", limit=5)
    print("  Similar artists:")
    for name in similar:
        print(f"  • {name}")

    top = lastfm_service.get_top_tracks("Abdel Halim Hafez", limit=5)
    print("\n  Top tracks:")
    for name in top:
        print(f"  • {name}")
    print(f"\n  Last.fm OK — {len(similar)} similar, {len(top)} top tracks.\n")


if __name__ == "__main__":
    ok = True
    try:
        test_spotify()
    except Exception as e:
        ok = False
        print(f"  SPOTIFY FAILED: {e}\n")

    try:
        test_lastfm()
    except Exception as e:
        ok = False
        print(f"  LAST.FM FAILED: {e}\n")

    print("=" * 60)
    print("ALL APIS WORKING ✅" if ok else "SOME APIS FAILED ❌ — see errors above")
    print("=" * 60)
