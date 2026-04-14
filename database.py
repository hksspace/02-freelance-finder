import sqlite3
from datetime import datetime

DB_FILE = "jobs.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            platform TEXT,
            title TEXT,
            description TEXT,
            url TEXT,
            posted_at TEXT,
            scraped_at TEXT,
            match_score INTEGER DEFAULT 0,
            match_reason TEXT,
            notified INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def job_exists(job_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT 1 FROM jobs WHERE id = ?", (job_id,))
    exists = c.fetchone() is not None
    conn.close()
    return exists

def save_job(job):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        INSERT OR IGNORE INTO jobs (id, platform, title, description, url, posted_at, scraped_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        job["id"], job["platform"], job["title"], job["description"],
        job["url"], job["posted_at"], datetime.utcnow().isoformat()
    ))
    conn.commit()
    conn.close()

def update_score(job_id, score, reason):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE jobs SET match_score = ?, match_reason = ? WHERE id = ?", (score, reason, job_id))
    conn.commit()
    conn.close()

def get_unscored_jobs():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM jobs WHERE match_score = 0")
    jobs = [dict(row) for row in c.fetchall()]
    conn.close()
    return jobs

def get_unnotified_jobs(min_score=50):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('''
        SELECT * FROM jobs WHERE notified = 0 AND match_score >= ?
        ORDER BY match_score DESC
    ''', (min_score,))
    jobs = [dict(row) for row in c.fetchall()]
    conn.close()
    return jobs

def mark_notified(job_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE jobs SET notified = 1 WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()
