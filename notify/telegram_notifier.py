import os
import requests

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"

def send_telegram(message):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        print("[Telegram] Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID in .env")
        return False

    url = TELEGRAM_API.format(token=token)
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return True
    except Exception as e:
        print(f"[Telegram] Send error: {e}")
        return False

def notify_jobs(jobs):
    if not jobs:
        print("[Telegram] No new jobs to notify")
        return

    # Send summary header
    send_telegram(f"*Freelance Finder* — {len(jobs)} new opportunities found!")

    for job in jobs:
        score = job.get("match_score", 0)
        platform = job.get("platform", "")
        title = job.get("title", "")[:80]
        reason = job.get("match_reason", "")
        url = job.get("url", "")

        # Score emoji
        if score >= 80:
            badge = "🔥"
        elif score >= 60:
            badge = "✅"
        else:
            badge = "👀"

        message = (
            f"{badge} *Score: {score}/100*\n"
            f"*{title}*\n"
            f"Platform: {platform}\n"
            f"Why: {reason}\n"
            f"[View Job]({url})"
        )

        send_telegram(message)

    print(f"[Telegram] Sent {len(jobs)} job notifications")
