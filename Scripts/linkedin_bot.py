import sys, time, random, re
from datetime import datetime
from playwright.sync_api import sync_playwright

sys.path.insert(0, r"e:\Auto Bidding Bot\browser_session")
from config import (
    LINKEDIN_EMAIL, LINKEDIN_PASSWORD, LINKEDIN_SESSION_DIR,
    KEYWORDS, LINKEDIN_DAILY_LIMIT, BUSINESS_HOURS_START, BUSINESS_HOURS_END
)
from dedup import is_duplicate, mark_done, count_today, author_commented_today
from comment_generator import generate_comment
from logger import get_logger

log = get_logger("LinkedIn")

def in_business_hours():
    h = datetime.now().hour
    return BUSINESS_HOURS_START <= h < BUSINESS_HOURS_END

def human_delay(a=2.5, b=6.0):
    time.sleep(random.uniform(a, b))

def safe_goto(page, url):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=20000)
    except Exception as e:
        log.warning(f"Navigation interrupted ({e.__class__.__name__}), settling...")
        time.sleep(3)

def login(page):
    safe_goto(page, "https://www.linkedin.com/login")
    human_delay(2, 3)
    try:
        page.fill("#username", LINKEDIN_EMAIL)
        human_delay(0.5, 1)
        page.fill("#password", LINKEDIN_PASSWORD)
        human_delay(0.5, 1)
        page.click("button[type='submit']")
    except Exception:
        pass
    log.info(">>> If verification appears, complete it in the browser, then press ENTER <<<")

def search_and_comment(page, keyword: str, daily_count: list, dry_run: bool = False):
    safe_goto(page, f"https://www.linkedin.com/search/results/content/?keywords={keyword.replace(' ', '%20')}&sortBy=date_posted")
    human_delay(3, 6)

    posts = page.query_selector_all("div[data-urn], div.feed-shared-update-v2")
    log.info(f"'{keyword}' -> {len(posts)} posts found.")

    for post in posts:
        if daily_count[0] >= LINKEDIN_DAILY_LIMIT:
            log.info("Daily limit reached.")
            return

        try:
            urn = post.get_attribute("data-urn") or post.get_attribute("data-id")
            if not urn:
                link_el = post.query_selector("a[href*='/posts/'], a[href*='/feed/update/'], a[href*='/activity-']")
                href = link_el.get_attribute("href") if link_el else None
                if href:
                    match = re.search(r'(\d{10,})', href)
                    urn = match.group(1) if match else href
            pid = urn
        except Exception:
            continue

        if not pid:
            continue
        if is_duplicate(pid, "linkedin"):
            log.info("Skipping — already commented")
            continue

        author = ""
        try:
            el = post.query_selector("span.update-components-actor__name, span[aria-hidden='true'].hoverable-link-text")
            if el:
                author = el.inner_text().strip()
        except Exception:
            pass

        if author_commented_today(author, "linkedin"):
            log.info(f"Skipping — already commented on {author}'s post today")
            continue

        post_text = ""
        for sel in ["span.break-words", "div.update-components-text", "div[class*='commentary']"]:
            try:
                el = post.query_selector(sel)
                if el:
                    post_text = el.inner_text().strip()
                    break
            except Exception:
                continue

        if len(post_text) < 30:
            continue

        log.info(f"Generating comment for: {post_text[:80]}...")
        comment = generate_comment(post_text)

        if dry_run:
            log.info(f"[DRY-RUN] Would post: {comment[:100]}...")
            mark_done(pid, "linkedin", author)
            daily_count[0] += 1
            continue

        try:
            page.keyboard.press("Escape")
            human_delay(0.5, 1)
            post.scroll_into_view_if_needed()
            human_delay(0.5, 1)

            comment_btn = post.query_selector(
                "button[aria-label*='omment'], button[aria-label*='comment'], "
                "button.comment-button, button[data-control-name='comment']"
            )
            if not comment_btn:
                log.warning("Comment button not found, skipping.")
                continue

            try:
                comment_btn.wait_for_element_state("enabled", timeout=5000)
            except Exception:
                log.warning("Comment button not enabled, skipping.")
                continue

            comment_btn.click()
            human_delay(2, 4)

            box = post.query_selector("div.ql-editor[contenteditable='true'], div[contenteditable='true'][role='textbox']")
            if not box:
                page.keyboard.press("Escape")
                human_delay(0.5, 1)
                comment_btn.click()
                human_delay(1, 2)
                box = post.query_selector("div.ql-editor[contenteditable='true'], div[contenteditable='true'][role='textbox']")
            if not box:
                continue

            box.click()
            human_delay(0.5, 1)
            for char in comment:
                box.type(char, delay=random.randint(30, 90))
            human_delay(1, 2)

            submit = post.query_selector(
                "button.comments-comment-box__submit-button, "
                "button[class*='submit'], button[data-control-name='submit']"
            )
            if submit:
                submit.click()
                mark_done(pid, "linkedin", author)
                daily_count[0] += 1
                log.info(f"Comment posted ({daily_count[0]}/{LINKEDIN_DAILY_LIMIT})")
                human_delay(30, 90)
        except Exception as e:
            log.error(f"Error posting comment: {e}")
            continue

def run(dry_run: bool = False):
    if not in_business_hours():
        log.info("Outside business hours. Exiting.")
        return

    today_count = [count_today("linkedin")]
    if today_count[0] >= LINKEDIN_DAILY_LIMIT:
        log.info("Daily limit already reached.")
        return

    mode = "DRY-RUN" if dry_run else "LIVE"
    log.info(f"Starting LinkedIn bot [{mode}]")

    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(
            LINKEDIN_SESSION_DIR,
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

        safe_goto(page, "https://www.linkedin.com/feed/")
        human_delay(4, 7)

        if not any(x in page.url for x in ["/feed", "/mynetwork", "/jobs", "/onboarding"]):
            log.info("Not logged in — opening login page...")
            login(page)
            input("[LinkedIn] >>> Press ENTER after you are logged in <<<")
            safe_goto(page, "https://www.linkedin.com/feed/")
            human_delay(3, 5)
        else:
            log.info("Session restored — already logged in.")

        random.shuffle(KEYWORDS)
        for kw in KEYWORDS:
            if today_count[0] >= LINKEDIN_DAILY_LIMIT:
                break
            search_and_comment(page, kw, today_count, dry_run=dry_run)
            human_delay(10, 25)

        browser.close()
    log.info(f"Done. Total comments today: {today_count[0]}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Find posts and generate comments but do not post")
    args = parser.parse_args()
    run(dry_run=args.dry_run)
