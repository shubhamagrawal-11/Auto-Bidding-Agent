# Auto Bidding Bot

Automated system that detects posts where users are looking for freelancers/developers
on LinkedIn and X (Twitter), and automatically posts a personalized AI-generated bid comment.

---

## Project Structure

```
Auto Bidding Bot/
├── browser_session/
│   ├── config.py           # All credentials, API keys, settings
│   ├── linkedin/           # LinkedIn persistent browser session (auto-created)
│   └── twitter/            # Twitter persistent browser session (auto-created)
├── Scripts/
│   ├── linkedin_bot.py     # LinkedIn automation (Playwright)
│   ├── twitter_bot.py      # Twitter/X automation (Playwright)
│   ├── comment_generator.py# AI comment generation (Groq + OpenRouter)
│   ├── dedup.py            # SQLite deduplication
│   ├── apiserver.py        # Flask REST API for n8n integration
│   └── dashboard.py        # Terminal dashboard for stats
├── start_all.bat           # One-click startup script
├── requirements.txt        # Python dependencies
└── dedup.db                # SQLite database (auto-created)
```

---

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
python -m playwright install chromium
npm install -g n8n
```

### 2. Configure credentials

Edit `browser_session/config.py` and fill in:

```python
LINKEDIN_EMAIL    = "your_linkedin_email@example.com"
LINKEDIN_PASSWORD = "your_linkedin_password"

TWITTER_EMAIL     = "your_twitter_email@example.com"
TWITTER_USERNAME  = "your_twitter_username"
TWITTER_PASSWORD  = "your_twitter_password"

GROQ_API_KEY       = "gsk_..."        # https://console.groq.com (free)
OPENROUTER_API_KEY = "sk-or-v1-..."   # https://openrouter.ai (free fallback)

YOUR_SKILLS = "your skills description here"
```

### 3. First Run (Login)

On first run, a browser window will open. Log in manually, then press ENTER in the terminal.
The session is saved — future runs will not require login.

```bash
cd Scripts
python linkedin_bot.py
python twitter_bot.py
```

---

## Running

### Option A — Run bots directly

```bash
cd Scripts
python linkedin_bot.py    # Run LinkedIn bot
python twitter_bot.py     # Run Twitter bot
python dashboard.py       # View stats
```

### Option B — Run via API + n8n (recommended)

**Terminal 1 — Start API server:**
```bash
cd Scripts
python apiserver.py
```

**Terminal 2 — Start n8n:**
```bash
n8n start
```

Or just double-click `start_all.bat` to launch everything at once.

### API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| POST | `http://127.0.0.1:8080/run/linkedin` | Start LinkedIn bot |
| POST | `http://127.0.0.1:8080/run/twitter` | Start Twitter bot |
| GET  | `http://127.0.0.1:8080/status` | Daily counts + busy status |
| GET  | `http://127.0.0.1:8080/result/linkedin` | Last LinkedIn run result |
| GET  | `http://127.0.0.1:8080/result/twitter` | Last Twitter run result |

### n8n Workflow Setup

1. Open n8n at `http://localhost:5678`
2. Create a new workflow
3. Add **Schedule Trigger** — set to 9 AM daily
4. Add **HTTP Request** node → `POST http://127.0.0.1:8080/run/linkedin`
5. Add **HTTP Request** node → `POST http://127.0.0.1:8080/run/twitter`

---

## Dashboard

```bash
cd Scripts
python dashboard.py
```

Shows total comments, per-platform breakdown, last 10 comments, and 7-day stats.

---

## Settings (config.py)

| Setting | Default | Description |
|---------|---------|-------------|
| `LINKEDIN_DAILY_LIMIT` | 12 | Max LinkedIn comments per day |
| `TWITTER_DAILY_LIMIT` | 7 | Max Twitter replies per day |
| `BUSINESS_HOURS_START` | 9 | Bot only runs after this hour |
| `BUSINESS_HOURS_END` | 18 | Bot stops after this hour |
| `KEYWORDS` | list | Search terms to find relevant posts |
| `YOUR_SKILLS` | string | Injected into AI prompt for personalization |

---

## Safety Features

- Runs only during business hours (9 AM – 6 PM)
- Random delays between keystrokes and actions
- Daily comment limits enforced
- Persistent browser session (no repeated logins)
- Author deduplication — never comments on same person twice per day
- Post deduplication — never comments on same post twice ever
- `--disable-blink-features=AutomationControlled` to reduce bot detection

---

## Risk Warning

Both LinkedIn and Twitter have strict bot detection. Use a real aged account,
keep daily limits low, and do not run outside business hours.
