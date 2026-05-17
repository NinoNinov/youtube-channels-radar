# YouTube Channels Radar

Personal YouTube channel intelligence dashboard. Tracks ~50 hand-picked channels via RSS, surfaces new videos by topic, generates a weekly AI digest grouped into newsletter-friendly categories, and lets you save videos to a personal Watch-later list. Designed for the "I want to catch up on my channels in one Saturday-morning sitting" use case.

Python + vanilla JS + OpenAI structured outputs. No frameworks, no build tools, no database. Runs locally.

![dashboard tabs](./screenshots/tabs.png)

## Features

- **Channels tab** — all tracked channels grouped by category, with subscriber counts, "NEW this week" badges, and a left-edge red stripe for channels with fresh content. Click any card to open an in-dashboard modal listing that channel's recent uploads.
- **Latest videos tab** — flat sortable table of every recent video across every channel, newest first. Search by title / channel / category. Toggle "New this week" to filter.
- **Weekly digest tab** — calls OpenAI (`gpt-4o-mini` by default) to group all videos from the last 7 days into 4–8 broad newsletter-friendly buckets. Outputs grouped lists with one-sentence per-category summaries. "Copy as markdown" exports the digest ready to paste into email.
- **★ Watch later tab** — star any video to save it. Persists via `localStorage`. Searchable.
- **★ My channels tab** — star any channel to subscribe in the dashboard. Each starred channel becomes its own block with its 15 latest uploads.
- **One-click refresh** — start the local server (`start_dashboard.bat`), click ↻ Refresh in the page, and the data updates without leaving the browser.

## Architecture

```
youtube_subscriptions.xlsx     ← curated channel list (the "pivot table")
        │
        │ (manual one-time extract — see channels.json)
        ▼
   channels.json                ← canonical data file
        ▲
        │ refresh_activity.py    fetches RSS feeds, updates lastVideo & recentVideos
        │
build_dashboard.py              renders youtube_dashboard.html from channels.json
summarise_week.py               calls OpenAI to produce weekly_digest.json
serve.py                        local HTTP server (port 8765) that:
                                  • serves the static HTML
                                  • exposes POST /refresh and POST /generate-digest
                                    so the dashboard buttons trigger the Python scripts
```

The HTML dashboard is fully static — the only "live" parts are the Refresh and Generate-digest buttons, which POST to the local server. Everything else (filtering, search, favorites, modal) runs entirely in the browser against the embedded `channels.json` data.

## Setup

Requires Python 3.10+ and an OpenAI API key (only for the weekly digest feature).

```bash
git clone https://github.com/NinoNinov/youtube-channels-radar.git
cd youtube-channels-radar
pip install openai python-dotenv

# For the weekly digest:
cp .env.example .env
# then edit .env and paste your OpenAI API key
```

## Usage

Double-click `start_dashboard.bat` on Windows. It opens the dashboard at `http://localhost:8765/youtube_dashboard.html` and keeps a small terminal window running the server. Close that window to stop.

Or from the command line:
```bash
python serve.py
```

To run the data refresh manually without the server (e.g. from a cron job or Windows Task Scheduler):
```bash
python refresh_activity.py && python build_dashboard.py
```

`refresh_data.bat` does this silently and writes to `refresh.log`. The README of the repo has a one-liner for scheduling it via Task Scheduler on Windows.

## How Shorts are handled

YouTube's RSS feed for a channel lists Shorts, regular uploads, and premieres mixed together. There's no cheap way to tell them apart from the feed alone — only a watch-page request per video. After hitting YouTube's rate limit doing exactly that, the project now just leaves all entries in. ~95% of the tracked channels don't post Shorts so it's rarely visible; the ~5 channels that do still show their Shorts in the list.

## What I learned building this

- YouTube's RSS feed returns at most 15 entries per channel — fine for any cadence above weekly, but you'd lose data on very high-volume channels (DW News) with monthly refresh.
- YouTube returns **404** (not 429) when their bot-detection is triggered, which is misleading until you realize it.
- OpenAI's `response_format: json_schema` with `strict: true` makes clustering tasks far more reliable than free-form text parsing.
- `localStorage` is plenty for personal-scale state — no need for a backend just to remember which videos I've starred.

## Files

| File | Purpose |
|---|---|
| `serve.py` | Local HTTP server (port 8765) with `/refresh` and `/generate-digest` endpoints |
| `refresh_activity.py` | Fetches RSS feeds for all channels in `channels.json`, updates `recentVideos` and `lastVideo` |
| `build_dashboard.py` | Renders `youtube_dashboard.html` from `channels.json` and `weekly_digest.json` |
| `summarise_week.py` | Calls OpenAI to cluster recent videos into newsletter categories, writes `weekly_digest.json` |
| `channels.json` | Canonical channel data (URL, category, recent videos, etc.) |
| `weekly_digest.json` | Latest AI-generated digest output (re-generated on demand) |
| `youtube_dashboard.html` | Generated dashboard (open via the local server for the Refresh button to work) |
| `*.bat` | Convenience scripts for Windows: start/stop server, silent refresh |

## License

MIT. Use it, fork it, ignore it. The channel list in the spreadsheet is mine — feel free to replace with your own subscriptions.
