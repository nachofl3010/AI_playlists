# DJ Gemini — Text or Photo to Spotify

A Streamlit app that turns a mood, an idea, or a **photo of a tracklist** into a real Spotify
playlist. Describe what you want to hear ("jazz for reading in the rain"), or snap a picture
of an album back cover or a handwritten list — Gemini builds the tracklist, the app finds
each song on Spotify and saves the playlist to your account.

## How it works

1. **Generate** — Gemini 2.5 Flash receives either your text prompt or the uploaded image and
   returns a structured playlist as JSON (name, description, and a list of artist/track
   pairs). The response is constrained with `response_mime_type='application/json'` and
   defensively cleaned before parsing, since models sometimes wrap JSON in Markdown fences.
2. **Match** — each track is looked up through the Spotify API with a fielded query
   (`track:… artist:…`) for tighter matching than a plain text search.
3. **Save** — the app authenticates via OAuth, creates the playlist on your account, and
   adds every track it matched. Songs it could not find are reported back rather than
   silently dropped.

Reading a tracklist from a photo is the interesting part: it turns a physical album sleeve or
a scribbled list into something playable, which plain text-to-playlist tools cannot do.

## Stack

Python · Streamlit · Google Gemini (`google-genai`) · Spotify Web API (`spotipy`) · Pillow

## Setup

You need a Google Gemini API key and a Spotify app (from the
[developer dashboard](https://developer.spotify.com/dashboard)).

```bash
git clone https://github.com/nachofl3010/AI_playlists.git
cd AI_playlists
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your credentials:

```
GEMINI_API_KEY=your_gemini_key
SPOTIPY_CLIENT_ID=your_spotify_client_id
SPOTIPY_CLIENT_SECRET=your_spotify_client_secret
SPOTIPY_REDIRECT_URI=http://localhost:8888/callback
```

The redirect URI must match exactly what you registered in the Spotify dashboard.

```bash
streamlit run app.py
```

The first Spotify action opens a browser for OAuth consent. The token is cached in
`.spotify_cache` so you only authorise once — that file holds a real access token and is
gitignored.

## Notes

- Requires the `playlist-modify-public` scope; created playlists are public.
- Track matching is only as good as what Gemini returns. For photos, unclear artist names
  are left blank on purpose rather than guessed, so some tracks may not resolve.
