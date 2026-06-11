import sys, time, random, re
from datetime import datetime
from playwright.sync_api import sync_playwright

sys.path.insert(0, r"e:\Auto Bidding Bot\browser_session")
from config import (
    TWITTER_EMAIL, TWITTER_USERNAME, TWITTER_PASSWORD, TWITTER_SESSION_DIR,
    KEYWORDS, TWITTER_DAILY_LIMIT, BUSINESS_HOURS_START, BUSINESS_HOURS_END
)
from dedup import is_duplicate, mark_done, count_today, author_commented_today
from comment_generator import generate_comment

def in_business_hours():
    h = datetime.now().hour
    return BUSINESS_HOURS_START <= h <= BUSINESS_HOURS_END

def human_delay(a=2.5, b=6.0):
    time.sleep(random.uniform(a, b))

def extract_tweet_id(tweet) -> str:
    """Extract stable numeric tweet ID from status URL."""
    try:
        link_el = tweet.query_selector("a[href*='/status/']")
        if link_el:
            href = link_el.get_attribute("href") or ""
            match = re.search(r'/status/(\d+)', href)
            if match:
                return match.group(1)
    except Exception:
        pass
    return ""

def safe_goto(page, url):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=20000)
    except Exception as e:
        print(f"[Twitter] Navigation interrupted ({e.__class__.__name__}), settling...")
        time.sleep(3)

def login(page):
    safe_goto(page, "https://x.com/i/flow/login")
    human_delay(2, 4)
    try:
        page.fill("input[autocomplete='username']", TWITTER_EMAIL)
        human_delay(0.5, 1.5)
        page.keyboard.press("Enter")
        human_delay(2, 3)
        # Handle username confirmation if prompted
        try:
            user_input = page.wait_for_selector("input[data-testid='ocfEnterTextTextInput']", timeout=4000)
            user_input.fill(TWITTER_USERNAME)
            page.keyboard.press("Enter")
            human_delay(2, 3)
        except Exception:
            pass
        page.fill("input[name='password']", TWITTER_PASSWORD)
        human_delay(0.5, 1.5)
        page.keyboard.press("Enter")
    except Exception:
        pass
    print("[Twitter] >>> If verification appears, complete it in the browser, then press ENTER <<<")

def search_and_reply(page, keyword: str, daily_count: list):
    search_url = f"https://x.com/search?q={keyword.replace(' ', '%20')}&f=live"
    safe_goto(page, search_url)
    human_delay(3, 6)

    replied_this_keyword = 0

    for attempt in range(10):  # max 10 tweets per keyword
        if daily_count[0] >= TWITTER_DAILY_LIMIT:
            print("[Twitter] Daily limit reached.")
            return

        # Re-query tweets fresh each iteration to avoid stale DOM
        tweets = page.query_selector_all("article[data-testid='tweet']")
        if attempt == 0:
            print(f"[Twitter] '{keyword}' → {len(tweets)} tweets found.")
        if attempt >= len(tweets):
            break

        tweet = tweets[attempt]

        # Stable tweet ID from status URL
        pid = extract_tweet_id(tweet)
        if not pid:
            continue
        if is_duplicate(pid, "twitter"):
            print("[Twitter] Skipping — already replied")
            continue

        # Extract author
        author = ""
        try:
            author_el = tweet.query_selector("div[data-testid='User-Name'] span")
            if author_el:
                author = author_el.inner_text().strip()
        except Exception:
            pass

        if author_commented_today(author, "twitter"):
            print(f"[Twitter] Skipping — already replied to {author} today")
            continue

        # Extract tweet text
        try:
            text_el = tweet.query_selector("div[data-testid='tweetText']")
            tweet_text = text_el.inner_text().strip() if text_el else ""
        except Exception:
            tweet_text = ""

        if len(tweet_text) < 30:
            continue

        print(f"[Twitter] Generating reply for: {tweet_text[:80]}...")
        comment = generate_comment(tweet_text)
        if len(comment) > 270:
            comment = comment[:270].rsplit(' ', 1)[0] + "..."

        try:
            page.keyboard.press("Escape")
            human_delay(0.5, 1)

            # Re-query the tweet fresh before clicking
            tweets_fresh = page.query_selector_all("article[data-testid='tweet']")
            if attempt >= len(tweets_fresh):
                continue
            tweet_fresh = tweets_fresh[attempt]
            tweet_fresh.scroll_into_view_if_needed()
            human_delay(0.5, 1)

            reply_btn = tweet_fresh.query_selector("button[data-testid='reply']")
            if not reply_btn:
                continue
            reply_btn.click()
            human_delay(2, 4)

            box = page.query_selector("div[data-testid='tweetTextarea_0'][contenteditable='true']")
            if not box:
                continue
            box.click()
            human_delay(0.5, 1)

            for char in comment:
                box.type(char, delay=random.randint(30, 90))

            human_delay(1, 2)
            submit = page.query_selector("button[data-testid='tweetButton']")
            if submit:
                submit.click()
                mark_done(pid, "twitter", author)
                daily_count[0] += 1
                replied_this_keyword += 1
                print(f"[Twitter] ✓ Reply posted ({daily_count[0]}/{TWITTER_DAILY_LIMIT})")
                human_delay(40, 100)
        except Exception as e:
            print(f"[Twitter] Error posting reply: {e}")
            continue

def run():
    if not in_business_hours():
        print("[Twitter] Outside business hours. Exiting.")
        return

    today_count = [count_today("twitter")]
    if today_count[0] >= TWITTER_DAILY_LIMIT:
        print("[Twitter] Daily limit already reached.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(
            TWITTER_SESSION_DIR,
            headless=False,
            slow_mo=50,
            args=["--disable-blink-features=AutomationControlled"],
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        )
        page = browser.pages[0] if browser.pages else browser.new_page()

        safe_goto(page, "https://x.com/home")
        human_delay(4, 7)

        if not any(x in page.url for x in ["/home", "/feed"]):
            print("[Twitter] Not logged in. Opening login page...")
            login(page)
            input("[Twitter] >>> Press ENTER after you are logged in <<<")
            safe_goto(page, "https://x.com/home")
            human_delay(3, 5)
        else:
            print("[Twitter] Session restored — already logged in.")

        random.shuffle(KEYWORDS)
        for kw in KEYWORDS:
            if today_count[0] >= TWITTER_DAILY_LIMIT:
                break
            search_and_reply(page, kw, today_count)
            human_delay(15, 30)

        browser.close()
    print(f"[Twitter] Done. Total replies today: {today_count[0]}")

if __name__ == "__main__":
    run()
