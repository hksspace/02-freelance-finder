"""
HackerNews scraper — uses Algolia HN API (no key needed).
Only pulls the latest 'Who is hiring' and 'Freelancer? Seeking freelancer?' monthly threads.
"""

import requests
from datetime import datetime, timezone, timedelta

ALGOLIA_URL = "https://hn.algolia.com/api/v1/search"

# Searches include current year so Algolia returns recent threads
def _search_queries():
    year = datetime.now(timezone.utc).year
    return [
        f"Who is hiring {year}",
        f"Freelancer seeking freelancer {year}",
    ]

# Only consider threads posted in the last 60 days
CUTOFF_DAYS = 60

def scrape_hackernews():
    jobs = []
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(days=CUTOFF_DAYS)).timestamp())

    for query in _search_queries():
        try:
            response = requests.get(ALGOLIA_URL, params={
                "query": query,
                "tags": "story",
                "hitsPerPage": 5,
            }, timeout=10)
            response.raise_for_status()
            hits = response.json().get("hits", [])

            for hit in hits:
                created_ts = hit.get("created_at_i", 0)
                if created_ts < cutoff_ts:
                    continue

                story_id = hit.get("objectID")
                if not story_id:
                    continue

                title = hit.get("title", query)
                # Tag thread type so the filter can decide what to keep
                is_freelancer_thread = "freelancer" in title.lower()
                print(f"[HackerNews] Scraping: {title}")
                comments = _fetch_comments(story_id, title, is_freelancer_thread)
                jobs.extend(comments)

        except Exception as e:
            print(f"[HackerNews] Error fetching '{query}': {e}")

    print(f"[HackerNews] Found {len(jobs)} entries from recent threads")
    return jobs

def _fetch_comments(story_id, story_title, is_freelancer_thread):
    """Fetch top-level comments — each comment is a job or freelancer listing."""
    jobs = []
    try:
        response = requests.get(
            f"https://hn.algolia.com/api/v1/items/{story_id}",
            timeout=10
        )
        response.raise_for_status()
        data = response.json()

        for child in data.get("children", [])[:200]:
            text = child.get("text") or ""
            if len(text) < 50:
                continue

            text_upper = text[:100].upper()

            # From freelancer thread: only keep "SEEKING FREELANCER" posts (skip "SEEKING WORK")
            if is_freelancer_thread:
                if "SEEKING WORK" in text_upper or "AVAILABLE FOR" in text_upper:
                    continue  # freelancer advertising themselves, not what we want

            # From "Who is hiring" thread: only keep contract/freelance roles
            else:
                if not any(w in text.lower() for w in ["contract", "freelance", "part-time", "part time"]):
                    continue

            jobs.append({
                "id": f"hn_{child.get('id')}",
                "platform": "HackerNews",
                "title": story_title,
                "description": text[:1000],
                "url": f"https://news.ycombinator.com/item?id={child.get('id')}",
                "posted_at": child.get("created_at", datetime.now(timezone.utc).isoformat()),
            })

    except Exception as e:
        print(f"[HackerNews] Error fetching comments for {story_id}: {e}")

    return jobs
