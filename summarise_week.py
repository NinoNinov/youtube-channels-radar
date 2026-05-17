"""Generate a weekly digest of new videos, grouped by topic.

Reads channels.json, picks all non-Short videos published in the last 7 days,
and asks an OpenAI model to cluster them into 4-8 broad newsletter-friendly
categories. Writes the grouped result to weekly_digest.json for the dashboard
to render.

Setup (one-time):
    1. Copy .env.example to .env and paste your OPENAI_API_KEY
    2. (Optional) Set OPENAI_MODEL in .env to override the default

Usage:
    python summarise_week.py
"""
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    sys.exit("Missing dependency. Run: pip install python-dotenv")

try:
    from openai import OpenAI
except ImportError:
    sys.exit("Missing dependency. Run: pip install openai")


HERE = Path(__file__).parent
load_dotenv(HERE / ".env")

CHANNELS_FILE = HERE / "channels.json"
DIGEST_FILE = HERE / "weekly_digest.json"
DAYS_WINDOW = 7
# gpt-4o-mini is non-reasoning, finishes in seconds, handles json_schema strict reliably.
# Override via OPENAI_MODEL in .env if you want a smarter (slower, more expensive) model.
MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
API_TIMEOUT_SECONDS = 90

SYSTEM_PROMPT = """You are organizing a weekly YouTube digest for a viewer who follows channels across many topics — finance, programming, AI, data science, news, self-development, business, and more.

Given a list of new videos from this week, group them into 4 to 8 broad, newsletter-friendly categories. Pick category names that:
- Are clear, broad section headings someone would expect in an email digest (e.g. "Data Science & ML", "Finance & Investing", "AI & Automation", "Politics & News", "Self-Development", "Programming & Tech", "Business & Startups").
- Combine closely-related topics rather than splitting them. Don't have a separate "Stock Investing" and "Stock Trading" — merge into "Finance & Investing".
- Reflect what is actually present in the input — don't invent categories with no videos.

For each category, write a one-sentence summary (max 25 words) describing the theme of the videos this week.

Assign every video to exactly one category. Use the channel name and the original spreadsheet category as context to help you classify, but feel free to override the spreadsheet category — your goal is reader-friendly grouping, not preserving the original taxonomy.

Order categories from most videos to fewest. Within each category, keep the input order.
"""


SCHEMA = {
    "type": "object",
    "properties": {
        "categories": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "summary": {"type": "string"},
                    "video_ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["name", "summary", "video_ids"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["categories"],
    "additionalProperties": False,
}


def collect_recent_videos(channels, days=DAYS_WINDOW):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    rows = []
    for c in channels:
        for v in c.get("recentVideos") or []:
            try:
                pub = datetime.fromisoformat(v["published"].replace("Z", "+00:00"))
            except (KeyError, ValueError):
                continue
            if pub < cutoff:
                continue
            rows.append({
                "videoId": v["videoId"],
                "title": v["title"],
                "url": v["url"],
                "published": v["published"],
                "channel": c["name"],
                "spreadsheet_category": c["category"],
            })
    rows.sort(key=lambda v: v["published"], reverse=True)
    return rows


def format_user_message(videos):
    lines = [f"There are {len(videos)} new videos this week. Here they are:\n"]
    for v in videos:
        lines.append(
            f"[{v['videoId']}] \"{v['title']}\" — {v['channel']} "
            f"(original category: {v['spreadsheet_category']})"
        )
    return "\n".join(lines)


def call_openai(client, videos):
    user_msg = format_user_message(videos)
    kwargs = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "weekly_digest",
                "schema": SCHEMA,
                "strict": True,
            },
        },
        "timeout": API_TIMEOUT_SECONDS,
    }
    # For reasoning models (gpt-5*, o1*, o3*), keep latency reasonable.
    if any(MODEL.lower().startswith(p) for p in ("gpt-5", "o1", "o3", "o4")):
        kwargs["reasoning_effort"] = "minimal"
    return client.chat.completions.create(**kwargs)


def main():
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit(
            "OPENAI_API_KEY is not set.\n"
            "Copy .env.example to .env and paste your key, then re-run."
        )

    channels = json.loads(CHANNELS_FILE.read_text(encoding="utf-8"))
    videos = collect_recent_videos(channels)
    if not videos:
        DIGEST_FILE.write_text(
            json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(),
                        "model": MODEL, "video_count": 0, "categories": []},
                       ensure_ascii=False, indent=2),
            encoding="utf-8")
        print("No new videos in the last 7 days — wrote an empty digest.")
        return

    import time
    print(f"Asking {MODEL} to group {len(videos)} videos (timeout {API_TIMEOUT_SECONDS}s)...")
    t0 = time.monotonic()
    client = OpenAI()
    try:
        response = call_openai(client, videos)
    except Exception as e:
        sys.exit(f"OpenAI call failed: {type(e).__name__}: {e}")
    print(f"  Got response in {time.monotonic()-t0:.1f}s")
    parsed = json.loads(response.choices[0].message.content)

    by_id = {v["videoId"]: v for v in videos}
    categories_out = []
    used_ids = set()
    for cat in parsed["categories"]:
        cat_videos = []
        for vid_id in cat["video_ids"]:
            v = by_id.get(vid_id)
            if v is None or vid_id in used_ids:
                continue
            cat_videos.append(v)
            used_ids.add(vid_id)
        if cat_videos:
            categories_out.append({
                "name": cat["name"],
                "summary": cat["summary"],
                "videos": cat_videos,
            })

    # Catch any videos the model dropped — assign to "Other"
    leftover = [v for v in videos if v["videoId"] not in used_ids]
    if leftover:
        categories_out.append({
            "name": "Other",
            "summary": "Videos that didn't fit cleanly into the other categories.",
            "videos": leftover,
        })

    digest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model": MODEL,
        "video_count": len(videos),
        "categories": categories_out,
    }
    DIGEST_FILE.write_text(
        json.dumps(digest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    usage = response.usage
    print(f"Wrote {DIGEST_FILE.name}: {len(categories_out)} categories, {len(videos)} videos.")
    print(f"Tokens used: {usage.prompt_tokens} in + {usage.completion_tokens} out")


if __name__ == "__main__":
    main()
