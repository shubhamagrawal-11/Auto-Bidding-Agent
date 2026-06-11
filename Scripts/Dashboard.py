import sqlite3, sys, os
from datetime import datetime, timedelta, timezone

sys.stdout.reconfigure(encoding='utf-8')
os.system('chcp 65001 > nul')

sys.path.insert(0, r"e:\Auto Bidding Bot\browser_session")
from config import DB_PATH

def _conn():
    return sqlite3.connect(DB_PATH)

def _get_posts():
    with _conn() as con:
        # Get column names
        cur = con.execute("SELECT * FROM processed_posts LIMIT 1")
        cols = [d[0] for d in cur.description]

        rows = con.execute("SELECT * FROM processed_posts").fetchall()

    posts = []
    for row in rows:
        d = dict(zip(cols, row))
        # timestamp may be in col index 1 or 3 depending on schema version
        ts = d.get("timestamp") or ""
        if not ts:
            # find first value that looks like a timestamp
            for v in row:
                if v and isinstance(v, str) and "T" in v and len(v) > 15:
                    ts = v
                    break
        posts.append({
            "post_id":  d.get("post_id", row[0]),
            "platform": d.get("platform", row[1]),
            "author":   d.get("author", ""),
            "timestamp": ts,
        })

    posts.sort(key=lambda x: x["timestamp"], reverse=True)
    return posts

def run():
    posts = _get_posts()
    total    = len(posts)
    linkedin = [p for p in posts if p["platform"] == "linkedin"]
    twitter  = [p for p in posts if p["platform"] == "twitter"]
    today    = datetime.now(timezone.utc).date().isoformat()
    today_posts = [p for p in posts if p["timestamp"][:10] == today]

    print("=" * 52)
    print("   📊 AUTO BID BOT DASHBOARD")
    print("=" * 52)
    print(f"\n📌 Total Comments Posted : {total}")
    print(f"\n📱 By Platform:")
    print(f"   {'LINKEDIN':<12} → {len(linkedin)} comments")
    print(f"   {'TWITTER':<12} → {len(twitter)} comments")
    print(f"\n📅 Today's Comments      : {len(today_posts)}")

    print(f"\n🕐 Last 10 Comments:")
    print("-" * 52)
    for p in posts[:10]:
        ts     = p["timestamp"][:19].replace("T", " ") if p["timestamp"] else "unknown"
        pid    = p["post_id"][:14] + "..."
        author = f" | @{p['author']}" if p["author"] else ""
        print(f"   [{p['platform'].upper():<8}] {ts}{author}")
        print(f"              ID: {pid}")

    print(f"\n📈 Daily Stats (Last 7 Days):")
    print("-" * 52)
    found_any = False
    for i in range(6, -1, -1):
        day = (datetime.now(timezone.utc).date() - timedelta(days=i)).isoformat()
        for platform in ["linkedin", "twitter"]:
            count = sum(1 for p in posts if p["platform"] == platform and p["timestamp"].startswith(day))
            if count > 0:
                bar = "█" * min(count, 20)
                print(f"   {day} | {platform.upper():<10} | {bar} ({count})")
                found_any = True
    if not found_any:
        print("   No activity in last 7 days.")

    print("=" * 52)

if __name__ == "__main__":
    run()
