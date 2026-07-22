"""
Spotify service — talks to the Spotify Web API.

For the basic API test (and for catalogue search in general) we use the
Client Credentials flow: a server-to-server token that needs only the app's
Client ID + Secret, no user login. This is enough to prove search works.

Later, saving playlists to a user's account will use the Authorization Code
flow instead (that part needs Spotify Premium + the user allowlist).
"""

import base64
import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()

SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

TOKEN_URL = "https://accounts.spotify.com/api/token"
SEARCH_URL = "https://api.spotify.com/v1/search"

# Simple in-memory token cache so we don't request a new token every call.
_token_cache = {"access_token": None, "expires_at": 0}


def _get_access_token():
    """Get (and cache) a Client Credentials access token."""
    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        raise RuntimeError(
            "Missing Spotify credentials. Set SPOTIFY_CLIENT_ID and "
            "SPOTIFY_CLIENT_SECRET in your .env file."
        )

    # Reuse a still-valid token.
    if _token_cache["access_token"] and time.time() < _token_cache["expires_at"]:
        return _token_cache["access_token"]

    auth = base64.b64encode(
        f"{SPOTIFY_CLIENT_ID}:{SPOTIFY_CLIENT_SECRET}".encode()
    ).decode()

    resp = requests.post(
        TOKEN_URL,
        headers={"Authorization": f"Basic {auth}"},
        data={"grant_type": "client_credentials"},
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()

    _token_cache["access_token"] = data["access_token"]
    # Refresh a minute early to be safe.
    _token_cache["expires_at"] = time.time() + data.get("expires_in", 3600) - 60
    return _token_cache["access_token"]


def search_tracks(query, limit=5):
    """
    Search the Spotify catalogue for tracks.

    `query` can use Spotify's search filters, e.g.:
        'artist:"Abdel Halim Hafez" year:1958-1976'

    Returns a list of normalized track dicts matching the shared song format.
    """
    token = _get_access_token()
    resp = requests.get(
        SEARCH_URL,
        headers={"Authorization": f"Bearer {token}"},
        params={"q": query, "type": "track", "limit": limit},
        timeout=10,
    )
    resp.raise_for_status()
    items = resp.json().get("tracks", {}).get("items", [])

    results = []
    for t in items:
        album = t.get("album", {})
        images = album.get("images", [])
        release_date = album.get("release_date", "")
        release_year = int(release_date[:4]) if release_date[:4].isdigit() else None
        results.append(
            {
                "spotify_id": t.get("id"),
                "title": t.get("name"),
                "artist": ", ".join(a["name"] for a in t.get("artists", [])),
                "release_year": release_year,
                "image_url": images[0]["url"] if images else None,
                "spotify_url": t.get("external_urls", {}).get("spotify"),
            }
        )
    return results
