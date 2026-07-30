# Content QA App

An internal tool for QA'ing new website content against a client's own site, using
Claude to catch typos, duplicate/repetitive content, keyword stuffing, and awkward
phrasing — nothing else. It deliberately does not give SEO strategy advice.

## How it works

1. You paste in a client's homepage URL and the new content you want checked.
2. The app crawls that client's site (same domain only, up to ~20 pages) and builds
   a "knowledge base" of their existing text — this crawl is cached, so QA'ing a
   second piece of content for the same client re-uses it instead of re-crawling
   (unless it's more than 7 days old, or you tick "force a fresh crawl").
3. The submitted content and the knowledge base are sent to Claude with instructions
   to flag only: typos/grammar, duplicate/repetitive content, keyword density issues,
   and awkward phrasing.
4. You get a table of issues — type, exact problematic text, and a suggested fix.
5. Every submission and every crawl is saved, so you can look back at QA history per client.

## Project files

| File | Purpose |
|---|---|
| `app.py` | Starts the app, wires the database and login system together |
| `config.py` | Reads all settings from environment variables |
| `models.py` | The database tables |
| `crawler.py` | Crawls a client's website |
| `analyzer.py` | Sends content to Claude and gets back structured issues |
| `auth.py` | Login/logout |
| `main.py` | Dashboard, new submission form, results, history |
| `templates/`, `static/` | The web pages and styling |

## Running it locally

You'll need Python 3.10+ installed.

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up your settings
cp .env.example .env
# then open .env in any text editor and fill in:
#   - ANTHROPIC_API_KEY (get one at https://console.anthropic.com)
#   - TEAM_USERS (your team's login emails/passwords)

# 3. Run it
python app.py
```

Open http://localhost:5000 in your browser and log in with one of the accounts you
put in `TEAM_USERS`.

This local run uses a SQLite file (`seo_qa.db`) that gets created automatically —
fine for trying things out.

## Deploying (Render or Railway)

Both work the same way for this app:

1. Push this repo to GitHub (if you haven't already).
2. Create a new "Web Service" (Render) or "Project from GitHub repo" (Railway).
3. It should auto-detect Python. If asked:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `gunicorn app:app --timeout 120` (already in the `Procfile`, so most platforms pick it up automatically)
4. Add environment variables in the platform's dashboard (same names as in `.env.example`):
   - `SECRET_KEY` — any random string
   - `ANTHROPIC_API_KEY` — your Claude API key
   - `TEAM_USERS` — your team's `email:password` pairs, comma-separated
   - `ANTHROPIC_MODEL`, `CRAWL_MAX_PAGES`, `CRAWL_STALE_DAYS` — optional, sensible defaults are already set

### Important: use a real database in production

By default the app uses a SQLite file sitting next to the code. On Render and
Railway, the disk a web service runs on can be wiped whenever the app redeploys or
restarts — which would silently erase your crawl history and QA logs. To avoid
that:

1. Add a free/starter Postgres database on Render or Railway (both offer one in a
   couple of clicks).
2. Copy the connection URL it gives you.
3. Set it as the `DATABASE_URL` environment variable on your web service.

The app automatically uses Postgres instead of SQLite as soon as `DATABASE_URL` is
set — no code changes needed.

### Adding or removing teammates later

Edit the `TEAM_USERS` environment variable in your hosting dashboard (add a name,
change a password, remove someone) and redeploy/restart the service. Accounts are
synced from that list every time the app starts.

## Notes and limits

- The crawler only follows links on the same domain as the homepage you submit, and
  stops after `CRAWL_MAX_PAGES` pages (default 20), so it won't wander off-site or
  run up API costs on a huge site.
- Crawls are cached per client site and reused for `CRAWL_STALE_DAYS` (default 7)
  days before being refreshed automatically.
- The Claude prompt is deliberately restricted to four issue categories (typos,
  duplication, keyword density, awkward phrasing) and is explicitly told not to give
  SEO/strategy advice — that's enforced by the tool definition it's given, not just
  a suggestion in the prompt.
