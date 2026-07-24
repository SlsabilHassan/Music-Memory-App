"""
Last.fm service — talks to the Last.fm API.

The discovery methods we need (artist.getSimilar, artist.getTopTracks,
track.getSimilar) are read-only and require only an API key — no user session.
"""

import os

import requests
from dotenv import load_dotenv

load_dotenv()

LASTFM_API_KEY = os.getenv("LASTFM_API_KEY")
BASE_URL = "https://ws.audioscrobbler.com/2.0/"


def _require_key():
    if not LASTFM_API_KEY:
        raise RuntimeError(
            "Missing Last.fm credentials. Set LASTFM_API_KEY in your .env file."
        )


def _get(params):
    """Make a GET request to the Last.fm API and return parsed JSON."""
    _require_key()
    params = {**params, "api_key": LASTFM_API_KEY, "format": "json"}
    resp = requests.get(BASE_URL, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(f"Last.fm error {data['error']}: {data.get('message')}")
    return data


def get_similar_artists(artist, limit=10):
    """Return a list of artist names similar to the given artist."""
    data = _get(
        {"method": "artist.getSimilar", "artist": artist, "limit": limit}
    )
    similar = data.get("similarartists", {}).get("artist", [])
    return [a["name"] for a in similar]


def get_top_tracks(artist, limit=10):
    """Return a list of an artist's top track titles."""
    data = _get(
        {"method": "artist.getTopTracks", "artist": artist, "limit": limit}
    )
    tracks = data.get("toptracks", {}).get("track", [])
    return [t["name"] for t in tracks]


def get_similar_tracks(artist, track, limit=10):
    """
    Return similar tracks from Last.fm as dicts with title and artist.

    Uses track.getSimilar (API key only — no user session).
    """
    data = _get(
        {
            "method": "track.getSimilar",
            "artist": artist,
            "track": track,
            "limit": limit,
        }
    )
    tracks = data.get("similartracks", {}).get("track", [])
    if isinstance(tracks, dict):
        tracks = [tracks]

    results = []
    for t in tracks:
        title = t.get("name")
        artist_info = t.get("artist") or {}
        artist_name = (
            artist_info.get("name") if isinstance(artist_info, dict) else artist_info
        )
        if title and artist_name:
            results.append({"title": title, "artist": artist_name})
    return results
