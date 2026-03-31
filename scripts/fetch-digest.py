#!/usr/bin/env python3
"""
fetch-digest.py — Pull all original posts from trusted X accounts in the last 24h.

Uses X's internal API directly with your session cookies — no twscrape, no extra deps.

Usage:
  python3 scripts/fetch-digest.py           # full run
  python3 scripts/fetch-digest.py --dry-run  # check auth only

Output: formatted post feed on stdout for Claude to synthesize into daily digest.
Auth: AUTH_TOKEN + ct0 from .env in edge_lab root.
"""

import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

try:
    import requests
except ImportError:
    print("ERROR: requests not installed. Run: pip3 install requests --break-system-packages", file=sys.stderr)
    sys.exit(1)

# ── Config ────────────────────────────────────────────────────────────────────

ACCOUNTS = [
    ("GoldTelegraph_",  "Gold, precious metals, mining"),
    ("BRICSinfo",       "Geopolitics, BRICS, global trade"),
    ("KobeissiLetter",  "Macro, rates, equities, commodities"),
    ("spectatorindex",  "Global news, macro events, data releases"),
    ("unusual_whales",  "Options flow, institutional activity"),
    ("Barchart",        "Commodity prices, technical levels"),
]

LOOKBACK_HOURS = 24
RECENCY_CUTOFF_HOURS = 4
RECENCY_MULTIPLIER = 3.0

# Cache: handle → user ID. Avoids repeat user-lookup calls.
USER_ID_CACHE = Path(__file__).parent.parent / ".digest-user-ids.json"

# Bearer token from X web client. Get it from browser DevTools:
# x.com → DevTools → Network → any XHR to twitter.com/i/api → Authorization header → copy after "Bearer "
# Set as X_BEARER_TOKEN in .env
BEARER = (
    "AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs"
    "%3D1Zv7ttfk8LW81IUq16cHjhLTvJu4FA33AGWWjCpTnA"
)  # fallback — override with X_BEARER_TOKEN in .env if this fails

# ── Auth & headers ────────────────────────────────────────────────────────────

def make_headers(auth_token, ct0):
    bearer = os.getenv("X_BEARER_TOKEN", BEARER)
    return {
        "Authorization": f"Bearer {bearer}",
        "Cookie": f"auth_token={auth_token}; ct0={ct0}",
        "X-Csrf-Token": ct0,
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        ),
        "X-Twitter-Auth-Type": "OAuth2Session",
        "X-Twitter-Active-User": "yes",
    }

# ── ID cache ──────────────────────────────────────────────────────────────────

def load_id_cache():
    if USER_ID_CACHE.exists():
        return json.loads(USER_ID_CACHE.read_text())
    return {}

def save_id_cache(cache):
    USER_ID_CACHE.write_text(json.dumps(cache, indent=2))

# ── API calls ─────────────────────────────────────────────────────────────────

def get_user_id(handle, headers, cache):
    if handle in cache:
        return cache[handle]
    r = requests.get(
        "https://api.twitter.com/1.1/users/show.json",
        params={"screen_name": handle},
        headers=headers,
        timeout=15,
    )
    r.raise_for_status()
    user_id = r.json()["id_str"]
    cache[handle] = user_id
    save_id_cache(cache)
    return user_id


def get_timeline(user_id, headers, since):
    """Fetch up to 200 original posts from last 24h for user_id."""
    posts = []
    max_id = None

    while True:
        params = {
            "user_id": user_id,
            "count": 200,
            "exclude_replies": "false",
            "include_rts": "false",
            "tweet_mode": "extended",
        }
        if max_id:
            params["max_id"] = max_id

        r = requests.get(
            "https://api.twitter.com/1.1/statuses/user_timeline.json",
            params=params,
            headers=headers,
            timeout=15,
        )
        r.raise_for_status()
        batch = r.json()

        if not batch:
            break

        for tweet in batch:
            created = datetime.strptime(
                tweet["created_at"], "%a %b %d %H:%M:%S +0000 %Y"
            ).replace(tzinfo=timezone.utc)

            if created < since:
                return posts  # Passed 24h window — done

            posts.append({
                "id": tweet["id_str"],
                "date": created,
                "text": tweet["full_text"],
                "likes": tweet["favorite_count"],
                "retweets": tweet["retweet_count"],
                "replies": tweet.get("reply_count", 0),
            })

        # Paginate: max_id = oldest id - 1
        oldest_id = int(batch[-1]["id_str"])
        if max_id and oldest_id >= int(max_id):
            break  # No progress — stop
        max_id = str(oldest_id - 1)
        time.sleep(0.5)  # Be polite between pagination calls

    return posts

# ── Scoring ───────────────────────────────────────────────────────────────────

def score(post, now):
    base = post["likes"] + (post["retweets"] * 2) + post["replies"]
    age_h = (now - post["date"]).total_seconds() / 3600
    return base * RECENCY_MULTIPLIER if age_h < RECENCY_CUTOFF_HOURS else base

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    if "--dry-run" in sys.argv:
        print("Dry run — checking environment:")
        for var in ["AUTH_TOKEN", "ct0"]:
            print(f"  {var}: {'✓ set' if os.getenv(var) else '✗ MISSING'}")
        return

    auth_token = os.getenv("AUTH_TOKEN")
    ct0 = os.getenv("ct0")
    if not auth_token or not ct0:
        print("ERROR: AUTH_TOKEN and ct0 required in .env", file=sys.stderr)
        sys.exit(1)

    headers = make_headers(auth_token, ct0)
    id_cache = load_id_cache()

    now = datetime.now(timezone.utc)
    since = now - timedelta(hours=LOOKBACK_HOURS)

    print(f"Window: {since.strftime('%Y-%m-%d %H:%M')} → {now.strftime('%Y-%m-%d %H:%M')} UTC", file=sys.stderr)
    cached = [h for h, _ in ACCOUNTS if h in id_cache]
    if cached:
        print(f"Using cached IDs for: {', '.join('@' + h for h in cached)}", file=sys.stderr)
    print(file=sys.stderr)

    all_posts = []
    for handle, coverage in ACCOUNTS:
        try:
            user_id = get_user_id(handle, headers, id_cache)
            posts = get_timeline(user_id, headers, since)
            for p in posts:
                all_posts.append((handle, p))
            print(f"  ✓ @{handle} ({coverage}): {len(posts)} posts", file=sys.stderr)
        except requests.HTTPError as e:
            print(f"  ✗ @{handle}: HTTP {e.response.status_code}", file=sys.stderr)
        except Exception as e:
            print(f"  ✗ @{handle}: {e}", file=sys.stderr)
        time.sleep(1)  # Pace requests between accounts

    if not all_posts:
        print("No posts retrieved — check AUTH_TOKEN and ct0 in .env", file=sys.stderr)
        sys.exit(1)

    # Sort chronologically, newest first
    all_posts.sort(key=lambda x: x[1]["date"], reverse=True)

    total = len(all_posts)
    print(f"\n  Total: {total} posts across {len(ACCOUNTS)} accounts", file=sys.stderr)

    # ── stdout: clean feed for Claude ────────────────────────────────────────
    print("# DAILY DIGEST FEED")
    print(f"# Window: {since.strftime('%Y-%m-%d %H:%M')} — {now.strftime('%Y-%m-%d %H:%M')} UTC")
    print(f"# {total} original posts · no retweets · all accounts")
    print(f"# Engagement score = likes + RT×2 + replies  (×{RECENCY_MULTIPLIER} if < {RECENCY_CUTOFF_HOURS}h old)")
    print()

    for handle, post in all_posts:
        age_h = (now - post["date"]).total_seconds() / 3600
        eng = score(post, now)
        recency = " [RECENT]" if age_h < RECENCY_CUTOFF_HOURS else ""
        print(f"[@{handle}] {post['date'].strftime('%Y-%m-%d %H:%M')} UTC  ({age_h:.0f}h ago){recency}")
        print(f"Score: {eng:.0f}  |  ♥ {post['likes']}  RT {post['retweets']}  💬 {post['replies']}")
        print(post["text"])
        print()


if __name__ == "__main__":
    main()
