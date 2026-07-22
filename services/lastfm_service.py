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
