# API Setup Guide (Person 1 — APIs)

This guide covers registering the two APIs and proving they work.

## 1. Spotify Developer app

1. Go to <https://developer.spotify.com/dashboard> and log in with a Spotify account.
2. Accept the Developer Terms if prompted.
3. Click **Create app**.
4. Fill in:
   - **App name:** `Music Memory App`
   - **App description:** `Caregiver music-discovery tool for dementia patients`
   - **Redirect URI:** `http://127.0.0.1:5000/callback` → click **Add**
   - **Which API/SDKs are you planning to use?:** check **Web API**
5. Agree to the terms and click **Save**.
6. Open the app → **Settings**. Copy:
   - **Client ID** → paste into `.env` as `SPOTIFY_CLIENT_ID`
   - **View client secret** → **Client secret** → paste as `SPOTIFY_CLIENT_SECRET`

> **Note on Development Mode:** newly created Spotify apps run in Development Mode.
> Saving playlists to a user account later requires the app owner to have Spotify
> **Premium** and the user to be added to the app's **User Management** allowlist
> (max 5 users). The basic *search* test in this step does NOT need any of that —
> it uses the Client Credentials flow (app-only token).

## 2. Last.fm API account

1. Go to <https://www.last.fm/api/account/create> and log in (create a Last.fm
   account first if needed).
2. Fill in:
   - **Application name:** `Music Memory App`
   - **Application description:** `Music discovery for a caregiver support tool`
   - Leave callback URL / homepage blank or use the repo URL.
3. Submit. You'll get:
   - **API key** → paste into `.env` as `LASTFM_API_KEY`
   - **Shared secret** → paste as `LASTFM_SHARED_SECRET`

## 3. Put credentials in `.env`

```bash
cp .env.example .env   # if you don't already have a .env
```

Open `.env` and paste in the four values above. **Never commit `.env`** — it is
already listed in `.gitignore`.

## 4. Test both APIs

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python verify_apis.py
```

You should see Spotify search results and Last.fm similar artists + top tracks,
ending with `ALL APIS WORKING ✅`.

## 5. Push the setup files (without secrets)

```bash
git add .gitignore .env.example requirements.txt services/ verify_apis.py docs/ README.md
git status          # confirm .env is NOT listed
git commit -m "Add Spotify + Last.fm API setup and smoke test"
git push
```

## Open question for the mentor

The rubric says both APIs must "utilize authorization." A Last.fm **API key**
authenticates the app but is not full user OAuth. Ask the mentor:

> Does API-key authentication count as authorization, or do both APIs need user OAuth?

If strict user OAuth is required, options are: (1) Last.fm user-session auth,
(2) reuse Google OAuth + Google People API from Project 1, or (3) add Last.fm as
a third discovery API alongside two OAuth APIs.
