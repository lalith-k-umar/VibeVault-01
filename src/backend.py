from fastapi import FastAPI
from src.spotifyclient import get_tracks
from src.cache import get_cached, set_cache

app = FastAPI()
def mood_to_query(mood: str) -> str:
    mapping = {
        "happy": "upbeat happy songs",
        "sad": "sad emotional songs",
        "travel": "road trip songs",
        "energy": "high energy workout music",
        "romantic": "romantic love songs",
        "fun": "party songs"
    }
    return mapping.get(mood, "popular songs")

@app.get("/recommend/{mood}")
def recommend(mood: str):
    # 1. Check cache
    cached = get_cached(mood)
    if cached:
        return {"source": "cache", "songs": cached}

    # 2. Generate query
    query = mood_to_query(mood)

    # 3. Call Spotify
    songs = get_tracks(query)

    # 4. Store in cache
    set_cache(mood, songs)

    return {"source": "spotify", "songs": songs}