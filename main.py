"""
Freelance Opportunity Finder
Scrapes Reddit + HackerNews, scores with Claude AI, notifies via Telegram.
Run: python main.py
"""

import os
from dotenv import load_dotenv

load_dotenv()

from database import init_db, job_exists, save_job, update_score, get_unscored_jobs, get_unnotified_jobs, mark_notified
from scrapers.reddit_scraper import scrape_reddit
from scrapers.hackernews_scraper import scrape_hackernews
from filter.scorer import keyword_filter, score_jobs
from notify.telegram_notifier import notify_jobs

def run():
    print("=" * 50)
    print("  Freelance Opportunity Finder")
    print("=" * 50)

    # Step 1: Initialize database
    init_db()

    # Step 2: Scrape all sources
    print("\n[Step 1] Scraping sources...")
    all_jobs = []
    all_jobs.extend(scrape_reddit())
    all_jobs.extend(scrape_hackernews())
    print(f"Total scraped: {len(all_jobs)} posts")

    # Step 3: Save new jobs (skip duplicates)
    print("\n[Step 2] Saving new jobs...")
    new_count = 0
    for job in all_jobs:
        if not job_exists(job["id"]):
            save_job(job)
            new_count += 1
    print(f"New jobs saved: {new_count}")

    # Step 4: Keyword filter + Claude scoring
    print("\n[Step 3] Scoring jobs with AI...")
    unscored = get_unscored_jobs()
    if unscored:
        matched = keyword_filter(unscored)
        if matched:
            scores = score_jobs(matched)
            for s in scores:
                update_score(s["id"], s["score"], s["reason"])
        # Mark irrelevant jobs (didn't pass keyword filter) with score -1 so they're skipped next time
        matched_ids = {j["id"] for j in matched}
        for job in unscored:
            if job["id"] not in matched_ids:
                update_score(job["id"], -1, "Did not match any relevant keywords")
    else:
        print("No unscored jobs found")

    # Step 5: Notify via Telegram
    print("\n[Step 4] Sending Telegram notifications...")
    jobs_to_notify = get_unnotified_jobs(min_score=50)
    notify_jobs(jobs_to_notify)
    for job in jobs_to_notify:
        mark_notified(job["id"])

    print("\nDone!")

if __name__ == "__main__":
    run()
