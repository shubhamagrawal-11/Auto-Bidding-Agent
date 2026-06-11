import sqlite3, sys, os, time
from datetime import datetime, timedelta, timezone

sys.stdout.reconfigure(encoding='utf-8')
os.system('chcp 65001 > nul')

sys.path.insert(0, r"e:\Auto Bidding Bot\browser_session")
from config import DB_PATH

def _conn():
    return sqlite3.connect(DB_PATH)

def _get_posts():
    with _conn() as con:
        cur = con.execute("SELECT * FROM processed_posts LIMIT 1")
        if not cur.description:
            return []
        cols = [d[0] for d in cur.description]
        rows = con.execute("SELECT * FROM processed_posts").fetchall()

    posts = []
    for row in rows:
        d = dict(zip(cols, row))
        ts = d.get("timestamp") or ""
        if not ts:
            for v in row:
                if v and isinstance(v, str) and "T" in v and len(v) > 15:
                    ts = v
                    break
        posts.append({
            "post_id":   d.get("post_id", row[0]),
            "platform":  d.get("platform", row[1]),
            "author":    d.get("author", "") or "",
            "timestamp": ts,
        })

    posts.sort(key=lambda x: x["timestamp"], reverse=True)
    return posts

def display(posts):
    os.system('cls' if os.name == 'nt' else 'clear')
    total    = len(posts)
    linkedin = [p for p in posts if p["platform"] == "linkedin"]
    twitter  = [p for p in posts if p["platform"] == "twitter"]
    today    = datetime.now(timezone.utc).date().isoformat()
    today_posts = [p for p in posts if p["timestamp"][:10] == today]

    print("=" * 54)
    print("      AUTO BID BOT DASHBOARD")
    print("=" * 54)
    print(f"  Total Comments Posted : {total}")
    print(f"  Today's Comments      : {len(today_posts)}")
    print()
    print("  By Platform:")
    print(f"    LINKEDIN    -> {len(linkedin)} comments")
    print(f"    TWITTER     -> {len(twitter)} comments")

    print()
    print("  Last 10 Comments:")
    print("-" * 54)
    for p in posts[:10]:
        ts     = p["timestamp"][:19].replace("T", " ") if p["timestamp"] else "unknown"
        pid    = p["post_id"][:16] + "..."
        author = f" @{p['author']}" if p["author"] else ""
        print(f"  [{p['platform'].upper():<8}] {ts}{author}")

    print()
    print("  Daily Stats (Last 7 Days):")
    print("-" * 54)
    found = False
    for i in range(6, -1, -1):
        day = (datetime.now(timezone.utc).date() - timedelta(days=i)).isoformat()
        for platform in ["linkedin", "twitter"]:
            count = sum(1 for p in posts if p["platform"] == platform and p["timestamp"].startswith(day))
            if count > 0:
                bar = "█" * min(count, 20)
                print(f"  {day} | {platform.upper():<10} | {bar} ({count})")
                found = True
    if not found:
        print("  No activity in last 7 days.")

    print("=" * 54)
    print(f"  Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  (refreshes every 30s)")
    print("  Press Ctrl+C to exit")
    print("=" * 54)

def run():
    print("Starting dashboard... Press Ctrl+C to exit.")
    try:
        while True:
            posts = _get_posts()
            display(posts)
            time.sleep(30)
    except KeyboardInterrupt:
        print("\nDashboard closed.")

if __name__ == "__main__":
    run()
