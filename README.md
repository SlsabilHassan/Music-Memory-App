# Memory Map

**A music memory tool for dementia care.**

Music can reach someone living with dementia long after conversation becomes
difficult. The hard part is knowing *which* songs. Memory Map helps caregivers
find them — and learns which ones actually work.

<p>
  <img alt="Python 3" src="https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white">
  <img alt="Flask" src="https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-SQLAlchemy-003B57?logo=sqlite&logoColor=white">
  <img alt="Spotify" src="https://img.shields.io/badge/Spotify-Web%20API-1DB954?logo=spotify&logoColor=white">
  <img alt="Last.fm" src="https://img.shields.io/badge/Last.fm-API-D51007?logo=lastdotfm&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/tests-6%20passing-brightgreen">
</p>

> [!NOTE]
> This is a caregiver-support and music-discovery tool — **not a medical device**
> and not a replacement for professional music therapy. All patient data shown in
> screenshots is fictional demo data.

---

## Why we built it

- **57 million** people were living with dementia in 2021, with roughly **10 million
  new cases each year** — [World Health Organization](https://www.who.int/news-room/fact-sheets/detail/dementia)
- Informal caregivers provide an average of **~5 hours of care per day** — WHO
- Familiar music **may reduce agitation and offer connection** even after verbal
  communication becomes difficult — [Alzheimer's Association](https://www.alz.org/)

Music works. But caregivers have no structured way to find the right songs — they
guess, and whatever they learn isn't recorded anywhere.

**Our user is the caregiver, not the patient.** The patient is who it's *for*; the
caregiver is who uses it.

---

## Screenshots

| Patient profile | Generated playlist | Response history |
|---|---|---|
| ![Home](docs/screenshots/home.png) | ![Playlist](docs/screenshots/playlist.png) | ![History](docs/screenshots/history.png) |

---

## How it works

**1 · Build a life profile** → the caregiver enters birth year, remembered artists,
and cultural background.

**2 · Generate an explainable playlist** → songs from the person's *formative years*,
each with a plain-English reason it was chosen.

**3 · Record reactions and learn** → the caregiver logs how their person responded,
and those reactions re-rank future playlists.

### What makes it different

- **Explainable, not a black box.** Every recommendation carries its reasoning:
  *"Recommended because it is by a remembered artist, released in 1969, during the
  formative years, previously got a positive response."* This is a transparent
  scoring heuristic — deliberately **not** machine learning — because a caregiver
  making a decision for a vulnerable person has to be able to trust and understand it.
- **It learns per patient.** Logged reactions feed straight back into scoring, so
  the playlist adapts to the individual rather than to general taste.

---

## The recommendation engine

The **formative-years window** is `birth_year + 12` to `birth_year + 30`, based on
the *reminiscence bump* — the finding that people imprint most strongly on music
from adolescence and young adulthood. It's a starting heuristic, not a clinical rule.

Every candidate track starts at zero and earns points:

| Signal | Points |
|---|---:|
| By an artist the patient remembers | **+5** |
| By a similar artist (via Last.fm) | +3 |
| Released during the formative years | **+4** |
| Matches a cultural keyword | +2 |
| Previously got a positive reaction | **+5** |
| Previously got a negative reaction | **−10** |

Tracks are sorted by score and the top 10 are returned. Because each rule that fires
also appends to a `reason` string, the explanation is produced *as* the score is
calculated — not bolted on afterwards.

---

## Architecture

```mermaid
flowchart TD
    A["Caregiver browser<br/><i>patient form + reaction buttons</i>"] -->|HTTP| B

    subgraph Flask["Flask application"]
        B["Routes + Jinja2 templates"]
        E["Recommendation engine<br/><i>explainable scoring</i>"]
    end

    B --> C["Last.fm API<br/><i>similar artists — discovery</i>"]
    B --> D["Spotify Web API<br/><i>real tracks — OAuth</i>"]
    C --> E
    D --> E
    E --> F[("SQLite<br/>Patients · Tracks · Responses")]
    F -.->|past reactions feed the scoring| E
    E --> B
```

**Last.fm tells us *who* to look for; Spotify gives us the *actual playable songs*.**
Each `Response` row links one patient to one track — that relationship is what makes
the feedback loop possible.

---

## Tech stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3, Flask, SQLAlchemy |
| **Database** | SQLite |
| **Frontend** | HTML, CSS, Jinja2 templates |
| **APIs** | Spotify Web API (OAuth 2.0 client credentials), Last.fm API (API key) |
| **Testing** | pytest — external APIs mocked |

---

## Getting started

### 1. Clone and install

```bash
git clone https://github.com/SlsabilHassan/Music-Memory-App.git
cd Music-Memory-App
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Add your API credentials

Register a [Spotify app](https://developer.spotify.com/dashboard) and a
[Last.fm API account](https://www.last.fm/api/account/create), then:

```bash
cp .env.example .env
```

Fill in your keys in `.env`. **It is gitignored and must never be committed.**
Full walkthrough: [`docs/API_SETUP.md`](docs/API_SETUP.md).

### 3. Verify both APIs work

```bash
python verify_apis.py
```

### 4. Run the app

```bash
python app.py
```

Open <http://127.0.0.1:5000>.

> On macOS, port 5000 is often taken by AirPlay Receiver. Run
> `PORT=5001 python app.py` and use <http://127.0.0.1:5001> instead.

---

## Running the tests

```bash
pytest -v
```

Six unit tests covering input parsing, the formative-year window, each scoring rule,
the negative-reaction penalty, and the full pipeline end-to-end. **Spotify and
Last.fm are mocked**, so the suite runs offline, in under a second, and never fails
because of a slow network.

---

## Project structure

```
Music-Memory-App/
├── app.py                     # Flask routes + SQLAlchemy models
├── recommendation.py          # Explainable scoring engine
├── similar_songs.py           # "Similar songs" exploration
├── verify_apis.py             # API smoke test
├── services/
│   ├── spotify_service.py     # OAuth token + track search
│   └── lastfm_service.py      # Similar artists / tracks
├── templates/                 # Jinja2 pages
├── static/                    # CSS + loading-state JS
├── tests/                     # pytest suite (APIs mocked)
└── docs/                      # Setup guide + screenshots
```

### Routes

| Method | Route | Purpose |
|---|---|---|
| `GET` `POST` | `/` | Patient list and profile form |
| `GET` | `/playlist/<patient_id>` | Generated playlist |
| `GET` | `/playlist/<patient_id>/similar` | Similar-songs panel (fetched inline) |
| `POST` | `/playlist/<patient_id>/react` | Record a caregiver reaction |
| `GET` | `/patient/<patient_id>/history` | Response history |

---

## Engineering notes

- **One clean data contract.** Spotify and Last.fm return very different, messy
  JSON. Both are normalized in `services/` into a single song dictionary
  (`spotify_id, title, artist, release_year, image_url, spotify_url, score, reason`),
  so the rest of the app never touches raw API responses — and swapping a provider
  would mean changing one file.
- **Parallelized API calls.** Generating a playlist takes ~15 requests. Running them
  concurrently with a thread pool cut generation from **3.7s to 1.4s**, with results
  kept deterministic by preserving input order.
- **Cache with correct invalidation.** Playlists are cached per patient so revisits
  are near-instant — and the cache is cleared the moment a new reaction is recorded,
  so speed never costs freshness.
- **Graceful degradation.** Each API call is individually guarded, so one failed
  artist lookup can't sink a playlist; if everything fails, a fallback playlist is
  returned rather than an error page.
- **Secrets stay out of Git.** API keys live only in a gitignored `.env`.

---

## Limitations and future work

We'd rather name these than hide them:

- **No primary user research.** Personas were built from published caregiver data,
  not interviews. Speaking with real caregivers and dementia-care professionals is
  the clearest next step.
- **Cultural-keyword matching is weak.** Genre terms like *"Egyptian tarab"* rarely
  appear in Spotify track metadata, so that signal seldom fires. Genre/tag matching
  would fix it.
- **Not clinically validated.** We can show the logic is sound and that it adapts to
  recorded responses — not that it improves outcomes.

**Planned:** care-context scoring (which songs calm at bedtime vs. engage in the
morning) · multiple caregiver accounts · exportable care reports · saving playlists
directly to a Spotify account.

---

## Team

| | Role |
|---|---|
| **Slsabil Hassan** | API integrations, recommendation engine, feedback loop, performance, tests |
| **Edomias Zerihun** | Flask application, database models, UI and templates, similar-songs feature |
