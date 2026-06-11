import sqlite3
from datetime import datetime
import sys
sys.path.insert(0, r"e:\Auto Bidding Bot\browser_session")
from config import DB_PATH

def _conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    with _conn() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS processed_posts (
                post_id   TEXT,
                platform  TEXT,
                author    TEXT,
                timestamp TEXT,
                PRIMARY KEY (post_id, platform)
            )
        """)
        # add author column if upgrading from old schema
        try:
            con.execute("ALTER TABLE processed_posts ADD COLUMN author TEXT")
        except Exception:
            pass

def is_duplicate(post_id: str, platform: str) -> bool:
    with _conn() as con:
        row = con.execute(
            "SELECT 1 FROM processed_posts WHERE post_id=? AND platform=?",
            (post_id, platform)
        ).fetchone()
    return row is not None

def author_commented_today(author: str, platform: str) -> bool:
    """Returns True if we already commented on any post by this author today."""
    if not author:
        return False
    today = datetime.utcnow().date().isoformat()
    with _conn() as con:
        row = con.execute(
            "SELECT 1 FROM processed_posts WHERE author=? AND platform=? AND timestamp LIKE ?",
            (author, platform, f"{today}%")
        ).fetchone()
    return row is not None

def mark_done(post_id: str, platform: str, author: str = ""):
    with _conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO processed_posts VALUES (?,?,?,?)",
            (post_id, platform, author, datetime.utcnow().isoformat())
        )

def count_today(platform: str) -> int:
    today = datetime.utcnow().date().isoformat()
    with _conn() as con:
        row = con.execute(
            "SELECT COUNT(*) FROM processed_posts WHERE platform=? AND timestamp LIKE ?",
            (platform, f"{today}%")
        ).fetchone()
    return row[0]

init_db()
