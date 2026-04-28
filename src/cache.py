import sqlite3
import json
import time
from datetime import datetime

# TTL in seconds (e.g., 1 hour = 3600)
TTL = 3600

conn = sqlite3.connect("cache.db", check_same_thread=False)
cursor = conn.cursor()

# Create table with timestamp
cursor.execute("""
CREATE TABLE IF NOT EXISTS cache (
    key TEXT PRIMARY KEY,
    data TEXT,
    timestamp REAL
)
""")

# 🕒 Helper: get time_of_day bucket
def get_time_of_day():
    hour = datetime.now().hour
    
    if 5 <= hour < 12:
        return "morning"
    elif 12 <= hour < 17:
        return "afternoon"
    elif 17 <= hour < 21:
        return "evening"
    else:
        return "night"

# 🔑 Generate composite key
def generate_key(mood: str):
    time_of_day = get_time_of_day()
    return f"{mood}_{time_of_day}"

# 📥 Get from cache with TTL check
def get_cached(mood):
    key = generate_key(mood)

    cursor.execute("SELECT data, timestamp FROM cache WHERE key=?", (key,))
    row = cursor.fetchone()

    if not row:
        return None

    data, timestamp = row

    # ⏳ Check expiry
    if time.time() - timestamp > TTL:
        print(f"Cache expired for {key}")
        cursor.execute("DELETE FROM cache WHERE key=?", (key,))
        conn.commit()
        return None

    return json.loads(data)

# 📤 Store in cache with timestamp
def set_cache(mood, data):
    key = generate_key(mood)

    cursor.execute(
        "INSERT OR REPLACE INTO cache (key, data, timestamp) VALUES (?, ?, ?)",
        (key, json.dumps(data), time.time())
    )
    conn.commit()