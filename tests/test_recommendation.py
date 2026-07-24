"""
Unit tests for the recommendation engine (Developer 1 — API & logic owner).

These test the explainable scoring in `recommendation.py`. The pure helpers
need no network. The one end-to-end test MOCKS Last.fm and Spotify, so the
tests never touch the real APIs (fast, offline, and deterministic).

Run from the project root:
    pytest -v
"""

import recommendation
from recommendation import (
    formative_window,
    parse_list,
    recommend_for_patient,
    score_track,
)


# ---- Shared helpers for building test tracks -------------------------------
def make_track(artist="Someone", title="A Song", year=1965, spotify_id="id1"):
    return {
        "spotify_id": spotify_id,
        "title": title,
        "artist": artist,
        "release_year": year,
        "image_url": None,
        "spotify_url": "https://open.spotify.com/",
    }


# ---- Test 1: parsing the caregiver's comma-separated input -----------------
def test_parse_remembered_artists():
    """A messy comma-separated string becomes a clean list; empty -> []."""
    assert parse_list("Abdel Halim Hafez, Umm Kulthum") == [
        "Abdel Halim Hafez",
        "Umm Kulthum",
    ]
    # Extra spaces and trailing commas are cleaned up.
    assert parse_list("  Fairuz ,, Warda ,") == ["Fairuz", "Warda"]
    # Empty / missing input is safe.
    assert parse_list("") == []
    assert parse_list(None) == []


# ---- Test 2: the formative-years window heuristic --------------------------
def test_formative_window_uses_ages_12_to_30():
    """Someone born in 1945 has a formative window of 1957-1975."""
    assert formative_window(1945) == (1957, 1975)
    assert formative_window(2000) == (2012, 2030)


# ---- Test 3: a remembered artist outscores a merely-similar one ------------
def test_remembered_artist_receives_higher_score():
    remembered = make_track(artist="Abdel Halim Hafez", spotify_id="r1")
    similar = make_track(artist="Fairuz", spotify_id="s1")

    remembered_score, remembered_reason = score_track(
        remembered, ["abdel halim hafez"], ["fairuz"], [], 1957, 1975
    )
    similar_score, _ = score_track(
        similar, ["abdel halim hafez"], ["fairuz"], [], 1957, 1975
    )

    assert remembered_score > similar_score
    assert "remembered artist" in remembered_reason


# ---- Test 4: songs from the formative years get a boost --------------------
def test_release_year_in_window_adds_points():
    in_window = make_track(year=1965, spotify_id="a")
    out_of_window = make_track(year=1990, spotify_id="b")

    in_score, in_reason = score_track(in_window, [], [], [], 1957, 1975)
    out_score, _ = score_track(out_of_window, [], [], [], 1957, 1975)

    assert in_score > out_score
    assert "during the formative years" in in_reason


# ---- Test 5: a past negative reaction pushes a song down -------------------
def test_negative_response_reduces_score():
    track = make_track(artist="Abdel Halim Hafez", year=1965, spotify_id="neg1")

    base_score, _ = score_track(
        track, ["abdel halim hafez"], [], [], 1957, 1975
    )
    penalized_score, reason = score_track(
        track,
        ["abdel halim hafez"],
        [],
        [],
        1957,
        1975,
        negative_ids={"neg1"},
    )

    assert penalized_score < base_score
    assert "negative response" in reason


# ---- Test 6: full pipeline, with the APIs MOCKED (no real network) ---------
def test_recommend_for_patient_with_mocked_apis(monkeypatch):
    """recommend_for_patient returns a scored, sorted list without calling
    the real Spotify/Last.fm services."""

    # Fake Last.fm: one similar artist.
    monkeypatch.setattr(
        recommendation.lastfm_service,
        "get_similar_artists",
        lambda artist, limit=5: ["Fairuz"],
    )

    # Fake Spotify: return a track for whichever artist is searched.
    def fake_search(query, limit=8):
        if "Abdel Halim Hafez" in query:
            return [make_track(artist="Abdel Halim Hafez", year=1965, spotify_id="x1")]
        if "Fairuz" in query:
            return [make_track(artist="Fairuz", year=1965, spotify_id="x2")]
        return []

    monkeypatch.setattr(
        recommendation.spotify_service, "search_tracks", fake_search
    )

    class FakePatient:
        birth_year = 1945
        cultural_background = "Arabic classics"
        remembered_artists = "Abdel Halim Hafez"

    songs = recommend_for_patient(FakePatient(), limit=10)

    # Two distinct candidates came back, highest score first.
    assert len(songs) == 2
    assert songs[0]["score"] >= songs[1]["score"]
    # The remembered artist (Abdel Halim Hafez) should rank first.
    assert songs[0]["artist"] == "Abdel Halim Hafez"
    # Every song carries a human-readable explanation.
    assert all(song["reason"] for song in songs)
