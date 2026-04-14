"""
Reddit scraper — uses Reddit's public JSON API (no credentials needed).
Scrapes r/forhire, r/freelance_forhire, r/jobbit for Azure/M365 contract work.
"""

import requests
import time
from datetime import datetime, timezone

# Best subreddits for hiring Azure/M365 freelancers
SUBREDDITS = [
    "forhire",
    "freelance_forhire",
    "jobbit",
]

HEADERS = {"User-Agent": "freelance-finder-bot/1.0 (personal use)"}

def scrape_reddit():
    jobs = []
    seen_ids = set()

    for sub in SUBREDDITS:
        try:
            url = f"https://www.reddit.com/r/{sub}/new.json?limit=50"
            response = requests.get(url, headers=HEADERS, timeout=10)
            response.raise_for_status()
            posts = response.json()["data"]["children"]

            for post in posts:
                d = post["data"]

                if d.get("stickied"):
                    continue

                post_id = f"reddit_{d['id']}"
                if post_id in seen_ids:
                    continue
                seen_ids.add(post_id)

                title = d.get("title", "")
                title_lower = title.lower()

                # Only keep [Hiring] posts — skip [For Hire] (freelancers advertising)
                if "[for hire]" in title_lower or "for hire]" in title_lower:
                    continue
                if "[hiring]" not in title_lower and "[hire]" not in title_lower:
                    continue

                body = d.get("selftext", "")
                created = datetime.fromtimestamp(
                    d.get("created_utc", 0), tz=timezone.utc
                ).isoformat()

                jobs.append({
                    "id": post_id,
                    "platform": f"Reddit r/{sub}",
                    "title": title,
                    "description": f"{title}\n\n{body}"[:1000],
                    "url": f"https://www.reddit.com{d.get('permalink', '')}",
                    "posted_at": created,
                })

            time.sleep(1)  # be polite to Reddit

        except Exception as e:
            print(f"[Reddit] Error scraping r/{sub}: {e}")

    print(f"[Reddit] {len(jobs)} hiring posts found")
    return jobs
