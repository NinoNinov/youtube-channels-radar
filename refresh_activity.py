"""Fetch recent videos for each channel via YouTube's public RSS feed.

For each channel in channels.json, records:
- `lastVideo`: ISO timestamp of the most recent upload
- `recentVideos`: up to 15 recent videos, each {title, videoId, url, published}

A small number of Shorts may appear mixed in — YouTube's RSS feed lists
them alongside regular uploads. Filtering Shorts out would require one
extra HTTP request per video to check the canonical URL, which is what
previously triggered YouTube's bot interstitial. The cost (a few Shorts
in the list) is lower than the cost (rate-limit blocks on every refresh).

Re-run this whenever you want the dashboard's "NEW" badges and Videos view
to refresh (e.g. Saturday morning before browsing).
"""
import json
import random
import re
import time
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).parent
CHANNELS_FILE = HERE / "channels.json"
# Browser-like headers — bare "Mozilla/5.0" triggers YouTube's bot interstitial
# more easily, returning 404 for legitimate channel URLs.
UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
ATOM_NS = {"a": "http://www.w3.org/2005/Atom"}

CHANNEL_ID_RE = re.compile(r'"(?:channelId|externalId|browseId)":"(UC[0-9A-Za-z_-]{22})"')


def fetch(url, timeout=15, retries=2):
    req = urllib.request.Request(url, headers=UA)
    last_exc = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            last_exc = e
            # 429 (rate limit), 5xx (server hiccup), 404 (YouTube bot interstitial)
            # — all worth retrying after a backoff
            if e.code in (404, 429, 500, 502, 503) and attempt < retries:
                time.sleep((2 ** attempt) + random.uniform(0.3, 0.8))
                continue
            raise
        except Exception as e:
            last_exc = e
            if attempt < retries:
                time.sleep(1 + random.uniform(0.3, 0.8))
                continue
            raise
    if last_exc:
        raise last_exc


def get_channel_id(channel_url):
    html = fetch(channel_url)
    m = CHANNEL_ID_RE.search(html)
    return m.group(1) if m else None


def get_recent_videos(channel_id, limit=15):
    xml = fetch(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}")
    root = ET.fromstring(xml)
    videos = []
    for entry in root.findall("a:entry", ATOM_NS)[:limit]:
        vid_el = entry.find("{http://www.youtube.com/xml/schemas/2015}videoId")
        title_el = entry.find("a:title", ATOM_NS)
        pub_el = entry.find("a:published", ATOM_NS)
        if vid_el is None or title_el is None or pub_el is None:
            continue
        vid = vid_el.text
        videos.append({
            "videoId": vid,
            "title": title_el.text,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "published": pub_el.text,
        })
    return videos


def fetch_one(channel):
    try:
        cid = get_channel_id(channel["url"])
        if not cid:
            return channel["name"], [], "no channel_id found"
        videos = get_recent_videos(cid)
        return channel["name"], videos, None
    except urllib.error.HTTPError as e:
        return channel["name"], [], f"HTTP {e.code}"
    except Exception as e:
        return channel["name"], [], str(e)[:80]


def main():
    channels = json.loads(CHANNELS_FILE.read_text(encoding="utf-8"))
    print(f"Fetching recent videos for {len(channels)} channels...")

    results = {}
    errors = {}
    # Keep concurrency low — YouTube blocks aggressive scraping by returning
    # 404 on the channel page (their bot interstitial). 3 workers is polite.
    with ThreadPoolExecutor(max_workers=3) as ex:
        futures = {ex.submit(fetch_one, c): c for c in channels}
        done = 0
        for fut in as_completed(futures):
            name, videos, err = fut.result()
            if err is None:
                results[name] = videos
            else:
                errors[name] = err
            done += 1
            if err is None:
                latest = videos[0]["published"][:10] if videos else "(none)"
                status = f"{len(videos):2d} videos, latest {latest}"
            else:
                status = f"FAIL ({err}) — keeping existing data"
            print(f"  [{done:2d}/{len(channels)}] {name[:35]:35s}  {status}")

    # Only overwrite recentVideos / lastVideo for channels that fetched
    # successfully. Failed channels keep whatever they had before — never
    # destroy existing data on a network error.
    updated = 0
    for c in channels:
        if c["name"] in results:
            vids = results[c["name"]]
            c["recentVideos"] = vids
            c["lastVideo"] = vids[0]["published"] if vids else None
            updated += 1

    CHANNELS_FILE.write_text(
        json.dumps(channels, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    total_videos = sum(len(v) for v in results.values())
    stale = len(errors)
    print(
        f"\nDone. {updated}/{len(channels)} channels updated, "
        f"{stale} kept their previous data due to fetch errors. "
        f"{total_videos} videos fetched."
    )
    if stale:
        print(
            "If many channels failed, YouTube is rate-limiting. "
            "Wait 20-30 minutes before retrying."
        )


if __name__ == "__main__":
    main()
