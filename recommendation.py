"""
recommendation.py — turn a patient profile into a scored, explained playlist.

Pipeline (matches the project plan):
    1. Work out the patient's "formative years" window (ages 12-30).
    2. Use Last.fm to expand each remembered artist into similar artists
       (music discovery).
    3. Use Spotify to turn those artists into real, playable tracks from the
       target years (usable results with links + artwork).
    4. Score every candidate with an explainable formula and keep the top N.

Everything the app needs comes back as a list of normalized song dicts:

    {
        "spotify_id", "title", "artist", "release_year",
        "image_url", "spotify_url", "score", "reason"
    }

The scoring is a transparent heuristic, NOT machine learning and NOT a medical
rule — every recommendation carries a human-readable "reason".
"""

from concurrent.futures import ThreadPoolExecutor

from services import lastfm_service, spotify_service

# How many API requests to run at once (network calls, so threads help).
MAX_WORKERS = 8

# ---- Tuning knobs (kept small so we don't fire hundreds of API calls) ----
SIMILAR_ARTISTS_PER_REMEMBERED = 5   # Last.fm similar artists per remembered artist
TRACKS_PER_ARTIST = 8                # Spotify tracks pulled per artist
FORMATIVE_START_AGE = 12
FORMATIVE_END_AGE = 30

# ---- Scoring weights (from the project plan) ----
SCORE_REMEMBERED = 5
SCORE_SIMILAR = 3
SCORE_IN_RANGE = 4
SCORE_KEYWORD = 2
SCORE_PRIOR_POSITIVE = 5
SCORE_PRIOR_NEGATIVE = -10


# ---------------------------------------------------------------------------
# Small pure helpers (no network — easy to unit test)
# ---------------------------------------------------------------------------
def parse_list(text):
    """Split a comma-separated string into a clean list of items."""
    if not text:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def formative_window(birth_year):
    """Return (start_year, end_year) for the patient's formative years."""
    return (birth_year + FORMATIVE_START_AGE, birth_year + FORMATIVE_END_AGE)


def score_track(
    track,
    remembered_lower,
    similar_lower,
    keywords_lower,
    target_start,
    target_end,
    positive_ids=None,
    negative_ids=None,
):
    """
    Score a single normalized Spotify track and build its explanation.

    Returns (score, reason_string).
    """
    positive_ids = positive_ids or set()
    negative_ids = negative_ids or set()

    score = 0
    reasons = []

    artist_lower = (track.get("artist") or "").lower()
    title_lower = (track.get("title") or "").lower()
    year = track.get("release_year")

    # Is the track by (or credited to) a remembered artist?
    if any(name in artist_lower for name in remembered_lower):
        score += SCORE_REMEMBERED
        reasons.append("by a remembered artist")
    # Otherwise, is it by an artist Last.fm says is similar?
    elif any(name in artist_lower for name in similar_lower):
        score += SCORE_SIMILAR
        reasons.append("by a similar artist")

    # Released during the formative-years window?
    if year and target_start <= year <= target_end:
        score += SCORE_IN_RANGE
        reasons.append(f"released in {year}, during the formative years")

    # Mentions a cultural keyword (in artist or title)?
    matched_kw = [
        kw for kw in keywords_lower if kw and (kw in artist_lower or kw in title_lower)
    ]
    if matched_kw:
        score += SCORE_KEYWORD
        reasons.append(f"matches '{matched_kw[0]}'")

    # Learn from past caregiver responses (wired for when responses exist).
    if track.get("spotify_id") in positive_ids:
        score += SCORE_PRIOR_POSITIVE
        reasons.append("previously got a positive response")
    if track.get("spotify_id") in negative_ids:
        score += SCORE_PRIOR_NEGATIVE
        reasons.append("previously got a negative response")

    reason = "Recommended because it is " + ", ".join(reasons) + "." if reasons \
        else "Suggested as a general match."
    return score, reason


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------
def recommend_for_patient(
    patient, limit=10, positive_ids=None, negative_ids=None, use_mock_on_error=True
):
    """
    Build a scored playlist for a patient.

    `patient` is any object with: birth_year, cultural_background,
    remembered_artists  (e.g. the SQLAlchemy Patient model).

    Returns a list of normalized song dicts, highest score first.
    """
    try:
        return _build_recommendations(patient, limit, positive_ids, negative_ids)
    except Exception as exc:  # noqa: BLE001 — demo must not crash on API hiccups
        if use_mock_on_error:
            print(f"[recommendation] API error, using mock fallback: {exc}")
            return _mock_playlist(limit)
        raise


def _build_recommendations(patient, limit, positive_ids, negative_ids):
    remembered = parse_list(patient.remembered_artists)
    keywords = parse_list(patient.cultural_background)
    target_start, target_end = formative_window(patient.birth_year)

    # 1. Discovery: expand remembered artists into similar ones via Last.fm.
    #    Requests run in parallel; ThreadPoolExecutor.map keeps input order,
    #    so results are identical to running them one by one — just faster.
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        similar_lists = pool.map(_safe_similar_artists, remembered)
    similar_artists = []
    for names in similar_lists:
        similar_artists.extend(names)

    # De-dupe while preserving order; remembered artists stay separate.
    similar_artists = _dedupe_keep_order(similar_artists)

    # 2. Usable tracks: search Spotify for each artist within the year window
    #    (also in parallel, order preserved for deterministic de-dupe).
    remembered_lower = [a.lower() for a in remembered]
    similar_lower = [a.lower() for a in similar_artists]
    keywords_lower = [k.lower() for k in keywords]

    all_artists = remembered + similar_artists
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        track_lists = pool.map(
            lambda a: _safe_search(a, target_start, target_end), all_artists
        )

    candidates = {}  # spotify_id -> track dict (natural de-dupe)
    for tracks in track_lists:
        for track in tracks:
            sid = track.get("spotify_id")
            if sid and sid not in candidates:
                candidates[sid] = track

    # 3. Score every candidate and attach its explanation.
    scored = []
    for track in candidates.values():
        score, reason = score_track(
            track,
            remembered_lower,
            similar_lower,
            keywords_lower,
            target_start,
            target_end,
            set(positive_ids or []),
            set(negative_ids or []),
        )
        track = {**track, "score": score, "reason": reason}
        scored.append(track)

    # 4. Highest score first; return the top `limit`.
    scored.sort(key=lambda t: t["score"], reverse=True)
    return scored[:limit]


def _safe_similar_artists(artist):
    """Last.fm similar-artist lookup that never raises (returns [] on error)."""
    try:
        return lastfm_service.get_similar_artists(
            artist, limit=SIMILAR_ARTISTS_PER_REMEMBERED
        )
    except Exception as exc:  # noqa: BLE001 — skip a bad artist, keep going
        print(f"[recommendation] Last.fm failed for '{artist}': {exc}")
        return []


def _safe_search(artist, target_start, target_end):
    """Spotify search that never raises (returns [] on error)."""
    query = f'artist:"{artist}" year:{target_start}-{target_end}'
    try:
        return spotify_service.search_tracks(query, limit=TRACKS_PER_ARTIST)
    except Exception as exc:  # noqa: BLE001
        print(f"[recommendation] Spotify search failed for '{artist}': {exc}")
        return []


def _dedupe_keep_order(items):
    seen = set()
    out = []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def _mock_playlist(limit):
    """Emergency fallback so a live demo never shows an empty page."""
    mock = [
        {
            "spotify_id": "mock1",
            "title": "Ahwak",
            "artist": "Abdel Halim Hafez",
            "release_year": 1957,
            "image_url": None,
            "spotify_url": "https://open.spotify.com/",
            "score": 9,
            "reason": "Recommended because it is by a remembered artist, "
            "released in 1957, during the formative years. (offline sample)",
        },
        {
            "spotify_id": "mock2",
            "title": "Enta Omri",
            "artist": "Umm Kulthum",
            "release_year": 1964,
            "image_url": None,
            "spotify_url": "https://open.spotify.com/",
            "score": 9,
            "reason": "Recommended because it is by a remembered artist, "
            "released in 1964, during the formative years. (offline sample)",
        },
    ]
    return mock[:limit]


if __name__ == "__main__":
    # Quick manual check against the demo patient (uses real APIs via .env).
    from types import SimpleNamespace

    ahmed = SimpleNamespace(
        name="Ahmed",
        birth_year=1945,
        cultural_background="Egyptian tarab, Arabic classics",
        remembered_artists="Abdel Halim Hafez, Umm Kulthum",
    )

    start, end = formative_window(ahmed.birth_year)
    print(f"Formative years for {ahmed.name}: {start}-{end}\n")

    playlist = recommend_for_patient(ahmed, limit=10)
    print(f"Top {len(playlist)} recommendations:\n")
    for i, t in enumerate(playlist, 1):
        print(f"{i:>2}. [{t['score']:>2}] {t['title']} — {t['artist']} "
              f"({t['release_year']})")
        print(f"     {t['reason']}")
        print(f"     {t['spotify_url']}")
