# Music Memory App

**Memory Map** helps caregivers discover personally meaningful music for people
living with dementia. Caregivers enter basic life-history information, remembered
artists, cultural music preferences, and important life chapters. The app suggests
songs from relevant years and lets caregivers record observable responses,
gradually revealing which songs work best in different care situations.

> This is a caregiver-support and music-discovery tool, not a medical device or a
> replacement for professional music therapy.

## Tech stack

- **Backend:** Flask (Python)
- **Database:** SQLite (SQLAlchemy)
- **APIs:** Spotify Web API (search + save playlist) · Last.fm API (music discovery)

## Project structure

```
Music-Memory-App/
├── app.py                  # Flask app (Person 2)
├── models.py               # SQLAlchemy models (Person 2)
├── recommendation.py       # Scoring logic
├── requirements.txt
├── .env.example            # Copy to .env and fill in secrets
├── verify_apis.py          # Smoke test: proves both APIs work
├── services/
│   ├── spotify_service.py  # Spotify search / token
│   └── lastfm_service.py   # Last.fm discovery
├── templates/              # HTML (Person 2)
├── static/css/
├── tests/
└── docs/
    └── API_SETUP.md        # How to register + test the APIs
```

## Getting started

1. Register the APIs and get credentials — see [docs/API_SETUP.md](docs/API_SETUP.md).
2. Copy `.env.example` to `.env` and fill in your keys.
3. Install and test:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python verify_apis.py
```

## Security

Never commit `.env`, API secrets, access tokens, or the database file. These are
all listed in `.gitignore`.
