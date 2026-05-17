"""Regenerate youtube_dashboard.html from channels.json."""
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
channels = json.loads((HERE / "channels.json").read_text(encoding="utf-8"))

for c in channels:
    base = c["url"].rstrip("/")
    c["videosUrl"] = base if base.endswith("/videos") else base + "/videos"

total = len(channels)
categories = sorted({c["category"] for c in channels})
cat_count = len(categories)
generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
total_videos = sum(len(c.get("recentVideos") or []) for c in channels)
data_js = json.dumps(channels, ensure_ascii=False)

digest_path = HERE / "weekly_digest.json"
digest = json.loads(digest_path.read_text(encoding="utf-8")) if digest_path.exists() else None
digest_js = json.dumps(digest, ensure_ascii=False)

html = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>My YouTube Channels</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
    background: #0f0f0f;
    color: #f1f1f1;
    min-height: 100vh;
    padding: 32px 24px;
  }
  .container { max-width: 1400px; margin: 0 auto; }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 20px;
    flex-wrap: wrap;
    gap: 16px;
  }
  h1 { font-size: 28px; font-weight: 700; letter-spacing: -0.5px; }
  h1 .red { color: #ff0033; }
  .stats { color: #aaa; font-size: 14px; }
  .view-tabs {
    display: flex;
    gap: 4px;
    background: #1f1f1f;
    padding: 4px;
    border-radius: 10px;
    margin-bottom: 20px;
    width: fit-content;
  }
  .view-tab {
    padding: 8px 20px;
    border: none;
    background: transparent;
    color: #aaa;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    border-radius: 8px;
    transition: all .15s;
  }
  .view-tab.active { background: #ff0033; color: #fff; }
  .view-tab:not(.active):hover { color: #f1f1f1; background: #2a2a2a; }
  .controls { display: flex; gap: 12px; margin-bottom: 20px; flex-wrap: wrap; }
  #search {
    flex: 1;
    min-width: 240px;
    padding: 12px 18px;
    font-size: 15px;
    background: #272727;
    border: 1px solid #303030;
    border-radius: 24px;
    color: #f1f1f1;
    outline: none;
    transition: border-color .15s;
  }
  #search:focus { border-color: #ff0033; }
  .cat-filters {
    display: flex;
    gap: 8px;
    overflow-x: auto;
    padding-bottom: 12px;
    margin-bottom: 24px;
    scrollbar-width: thin;
  }
  .cat-filters::-webkit-scrollbar { height: 6px; }
  .cat-filters::-webkit-scrollbar-thumb { background: #404040; border-radius: 3px; }
  .chip {
    flex: 0 0 auto;
    padding: 8px 16px;
    background: #272727;
    border: 1px solid #303030;
    border-radius: 18px;
    color: #f1f1f1;
    font-size: 13px;
    cursor: pointer;
    white-space: nowrap;
    transition: all .15s;
    user-select: none;
  }
  .chip:hover { background: #3a3a3a; }
  .chip.active { background: #f1f1f1; color: #0f0f0f; border-color: #f1f1f1; }
  .category-section { margin-bottom: 36px; }
  .category-title {
    font-size: 18px;
    font-weight: 600;
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid #303030;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .category-title .count {
    font-size: 12px;
    color: #aaa;
    font-weight: 400;
    background: #272727;
    padding: 2px 10px;
    border-radius: 10px;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 12px;
  }
  .card {
    background: #1f1f1f;
    border: 1px solid #303030;
    border-radius: 12px;
    padding: 16px;
    text-decoration: none;
    color: inherit;
    display: flex;
    flex-direction: column;
    gap: 8px;
    transition: all .15s;
    cursor: pointer;
  }
  .card:hover {
    background: #2a2a2a;
    border-color: #ff0033;
    transform: translateY(-2px);
  }
  .card-head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 8px;
  }
  .card-name { font-weight: 600; font-size: 15px; line-height: 1.3; }
  .card-subs { font-size: 12px; color: #aaa; white-space: nowrap; flex-shrink: 0; }
  .card-desc { font-size: 13px; color: #aaa; line-height: 1.4; flex: 1; }
  .badge {
    display: inline-block;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.5px;
    padding: 2px 7px;
    border-radius: 10px;
    text-transform: uppercase;
  }
  .badge.new { background: #ff0033; color: #fff; }
  .badge.recent { background: #2a2a2a; color: #aaa; border: 1px solid #404040; }
  .card.has-new { box-shadow: inset 3px 0 0 #ff0033; }
  .card-meta { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #888; }
  .filter-toggle {
    padding: 8px 16px;
    background: transparent;
    border: 1px solid #ff0033;
    border-radius: 18px;
    color: #ff6088;
    font-size: 13px;
    cursor: pointer;
    white-space: nowrap;
    transition: all .15s;
  }
  .filter-toggle:hover { background: rgba(255,0,51,0.1); }
  .filter-toggle.active { background: #ff0033; color: #fff; }
  .filter-toggle:disabled { opacity: 0.6; cursor: wait; }
  .toast {
    position: fixed;
    bottom: 24px;
    left: 50%;
    transform: translateX(-50%) translateY(120%);
    background: #1f1f1f;
    border: 1px solid #303030;
    color: #f1f1f1;
    padding: 12px 20px;
    border-radius: 24px;
    font-size: 14px;
    box-shadow: 0 4px 16px rgba(0,0,0,0.4);
    transition: transform .2s ease;
    z-index: 1000;
    max-width: 90%;
    text-align: center;
  }
  .toast.show { transform: translateX(-50%) translateY(0); }
  .toast.error { border-color: #ff0033; }

  /* Channel modal */
  .modal-overlay {
    position: fixed;
    inset: 0;
    background: rgba(0,0,0,0.75);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 200;
    padding: 24px;
    animation: fadeIn .15s ease;
  }
  .modal-overlay[hidden] { display: none; }
  @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
  .modal {
    background: #1f1f1f;
    border: 1px solid #303030;
    border-radius: 16px;
    width: 100%;
    max-width: 760px;
    max-height: 85vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    position: relative;
    box-shadow: 0 20px 60px rgba(0,0,0,0.5);
  }
  .modal-close {
    position: absolute;
    top: 12px;
    right: 12px;
    background: transparent;
    border: none;
    color: #aaa;
    font-size: 22px;
    line-height: 1;
    width: 32px;
    height: 32px;
    border-radius: 8px;
    cursor: pointer;
    z-index: 1;
  }
  .modal-close:hover { background: #303030; color: #fff; }
  .modal-header {
    padding: 24px 56px 16px 24px;
    border-bottom: 1px solid #303030;
  }
  .modal-cat {
    font-size: 11px;
    color: #ff6088;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    font-weight: 600;
    margin-bottom: 6px;
  }
  .modal-title {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 22px;
    font-weight: 700;
    margin-bottom: 6px;
    line-height: 1.2;
  }
  .modal-meta { color: #aaa; font-size: 13px; }
  .modal-desc { color: #aaa; font-size: 14px; margin-top: 10px; line-height: 1.5; }
  .modal-body { padding: 12px 12px; overflow-y: auto; flex: 1; }
  .modal-footer {
    padding: 14px 24px;
    border-top: 1px solid #303030;
    display: flex;
    justify-content: flex-end;
  }
  .modal-yt-link {
    color: #ff6088;
    text-decoration: none;
    font-size: 13px;
    font-weight: 500;
  }
  .modal-yt-link:hover { text-decoration: underline; }

  /* Weekly digest view */
  .digest-list { display: flex; flex-direction: column; gap: 4px; }
  .digest-item {
    padding: 10px 14px;
    border-radius: 8px;
    transition: background .12s;
    display: flex;
    align-items: flex-start;
    gap: 10px;
  }
  .digest-item:hover { background: #1f1f1f; }
  .digest-text { flex: 1; min-width: 0; }
  .digest-title {
    color: #f1f1f1;
    text-decoration: none;
    font-weight: 500;
    line-height: 1.4;
    display: block;
  }
  .digest-title:hover { color: #ff6088; }
  .digest-meta { font-size: 12px; color: #888; margin-top: 2px; }

  /* Star / favorite button */
  .star-btn {
    background: transparent;
    border: none;
    color: #555;
    font-size: 18px;
    cursor: pointer;
    padding: 0 4px;
    line-height: 1;
    flex-shrink: 0;
    transition: color .12s, transform .12s;
    user-select: none;
  }
  .star-btn:hover { color: #ffcc33; transform: scale(1.15); }
  .star-btn.filled { color: #ffcc33; }
  .star-btn.filled:hover { color: #ff9900; }
  .video-table .star-btn { margin-right: 4px; }
  .card-cat {
    font-size: 11px;
    color: #ff6088;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    font-weight: 600;
    display: none;
  }
  .showing-all .card-cat { display: block; }
  .empty { text-align: center; color: #aaa; padding: 40px; }

  /* Videos table view */
  .video-table {
    width: 100%;
    border-collapse: collapse;
    background: #1f1f1f;
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid #303030;
  }
  .video-table thead th {
    background: #272727;
    color: #aaa;
    text-align: left;
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    padding: 14px 16px;
    border-bottom: 1px solid #303030;
  }
  .video-table tbody tr {
    border-bottom: 1px solid #272727;
    transition: background .1s;
  }
  .video-table tbody tr:last-child { border-bottom: none; }
  .video-table tbody tr:hover { background: #272727; }
  .video-table tbody tr.is-new { box-shadow: inset 3px 0 0 #ff0033; }
  .video-table td { padding: 14px 16px; vertical-align: middle; }
  .video-table td.col-when { width: 110px; white-space: nowrap; color: #aaa; font-size: 13px; }
  .video-table td.col-channel { width: 220px; white-space: nowrap; }
  .video-table td.col-cat { width: 180px; white-space: nowrap; }
  .video-table td.col-watch { width: 80px; text-align: right; white-space: nowrap; }
  .video-title {
    color: #f1f1f1;
    text-decoration: none;
    font-weight: 500;
    line-height: 1.3;
    display: block;
  }
  .video-title:hover { color: #ff6088; }
  .chan-link {
    color: #aaa;
    text-decoration: none;
    font-size: 13px;
  }
  .chan-link:hover { color: #ff6088; text-decoration: underline; }
  .cat-pill {
    display: inline-block;
    font-size: 11px;
    padding: 3px 8px;
    background: #272727;
    border: 1px solid #303030;
    border-radius: 10px;
    color: #aaa;
  }
  .watch-btn {
    display: inline-block;
    padding: 6px 14px;
    background: #ff0033;
    color: #fff;
    text-decoration: none;
    font-size: 12px;
    font-weight: 600;
    border-radius: 16px;
    transition: background .15s;
  }
  .watch-btn:hover { background: #cc0029; }

  @media (max-width: 800px) {
    .video-table td.col-cat, .video-table th.col-cat { display: none; }
    .video-table td.col-channel, .video-table th.col-channel { width: auto; }
  }
  @media (max-width: 600px) {
    body { padding: 16px 12px; }
    h1 { font-size: 22px; }
    .grid { grid-template-columns: 1fr; }
    .video-table td.col-channel, .video-table th.col-channel { display: none; }
    .video-table td, .video-table th { padding: 12px 10px; }
    .video-table td.col-when { width: 80px; font-size: 11px; }
  }
</style>
</head>
<body>
<div class="container">
  <header>
    <h1><span class="red">&#9654;</span> My YouTube Channels</h1>
    <div class="stats">__TOTAL__ channels &middot; __VIDCOUNT__ videos &middot; refreshed __GENERATED__</div>
  </header>

  <div class="view-tabs">
    <button class="view-tab active" data-view="channels">Channels</button>
    <button class="view-tab" data-view="videos">Latest videos</button>
    <button class="view-tab" data-view="digest">Weekly digest</button>
    <button class="view-tab" data-view="favorites">&#9733; Watch later <span id="favCount" style="opacity:.7;font-weight:400;"></span></button>
    <button class="view-tab" data-view="favchannels">&#9733; My channels <span id="chanFavCount" style="opacity:.7;font-weight:400;"></span></button>
  </div>

  <div class="controls">
    <input type="text" id="search" placeholder="Search...">
    <button id="newOnly" class="filter-toggle">&#9679; New this week (<span id="newCount">0</span>)</button>
    <button id="refreshBtn" class="filter-toggle" title="Re-fetch latest videos and rebuild the dashboard">&#x21bb; Refresh</button>
  </div>
  <div id="toast" class="toast"></div>

  <div class="cat-filters" id="catFilters"></div>

  <div id="content"></div>
</div>

<div id="modalOverlay" class="modal-overlay" hidden>
  <div class="modal" role="dialog" aria-modal="true">
    <button class="modal-close" id="modalClose" aria-label="Close">&times;</button>
    <div id="modalContent"></div>
  </div>
</div>

<script>
const DATA = __DATA__;
const DIGEST = __DIGEST__;
const NOW = Date.now();

// ---- Favorites (Watch later) ---------------------------------------------
// Stored in localStorage keyed by videoId. Each entry holds enough metadata
// (title, channel, url, etc.) to render the Watch later tab even after the
// video rolls out of the recent-videos window.
const FAVS_KEY = 'youtube_dashboard_favorites_v1';
function loadFavs() {
  try { return JSON.parse(localStorage.getItem(FAVS_KEY) || '{}'); }
  catch (e) { return {}; }
}
function saveFavs(f) { localStorage.setItem(FAVS_KEY, JSON.stringify(f)); }
let FAVORITES = loadFavs();
function isFav(vid) { return Object.prototype.hasOwnProperty.call(FAVORITES, vid); }
function toggleFav(vid, data) {
  if (isFav(vid)) {
    delete FAVORITES[vid];
  } else {
    FAVORITES[vid] = Object.assign({}, data, { savedAt: new Date().toISOString() });
  }
  saveFavs(FAVORITES);
}
function favCount() { return Object.keys(FAVORITES).length; }
function starHtml(videoId) {
  const filled = isFav(videoId);
  const label = filled ? 'Remove from Watch later' : 'Save to Watch later';
  return '<button class="star-btn ' + (filled ? 'filled' : '') + '" data-vid="' + escapeAttr(videoId) + '" title="' + label + '" aria-label="' + label + '">' + (filled ? '&#9733;' : '&#9734;') + '</button>';
}
// Index every renderable video by id so star clicks know what metadata to save.
const VIDEO_BY_ID = {};

// ---- Channel favorites (My channels) -------------------------------------
const CHAN_FAVS_KEY = 'youtube_dashboard_channel_favorites_v1';
function loadChanFavs() {
  try { return JSON.parse(localStorage.getItem(CHAN_FAVS_KEY) || '{}'); }
  catch (e) { return {}; }
}
function saveChanFavs(f) { localStorage.setItem(CHAN_FAVS_KEY, JSON.stringify(f)); }
let CHAN_FAVORITES = loadChanFavs();
function isChanFav(url) { return Object.prototype.hasOwnProperty.call(CHAN_FAVORITES, url); }
function toggleChanFav(url, data) {
  if (isChanFav(url)) {
    delete CHAN_FAVORITES[url];
  } else {
    CHAN_FAVORITES[url] = Object.assign({}, data, { savedAt: new Date().toISOString() });
  }
  saveChanFavs(CHAN_FAVORITES);
}
function chanFavCount() { return Object.keys(CHAN_FAVORITES).length; }
function chanStarHtml(url) {
  const filled = isChanFav(url);
  const label = filled ? 'Remove from My channels' : 'Add to My channels';
  return '<button class="star-btn ' + (filled ? 'filled' : '') + '" data-chan-url="' + escapeAttr(url) + '" title="' + label + '" aria-label="' + label + '">' + (filled ? '&#9733;' : '&#9734;') + '</button>';
}

function fmtSubs(n) {
  if (!n) return '';
  if (n >= 1000000) return (n/1000000).toFixed(n>=10000000?0:1) + 'M subs';
  if (n >= 1000) return (n/1000).toFixed(0) + 'K subs';
  return n + ' subs';
}

function daysAgo(iso) {
  if (!iso) return null;
  const t = new Date(iso).getTime();
  if (isNaN(t)) return null;
  // Use Date.now() (not cached NOW) so saves made after page load show as
  // "Today" instead of "-1 days ago". Clamp negative values to 0 for safety.
  const diff = Date.now() - t;
  if (diff < 0) return 0;
  return Math.floor(diff / (24*60*60*1000));
}

// Strict "within last N days" — matches the Python digest's 168-hour window.
// Use this for filtering, not daysAgo (daysAgo's floor() rounds 7.9d down to 7).
const WEEK_MS = 7 * 24 * 60 * 60 * 1000;
function isWithinWeek(iso) {
  if (!iso) return false;
  const t = new Date(iso).getTime();
  if (isNaN(t)) return false;
  return (NOW - t) <= WEEK_MS;
}

function relTime(iso) {
  const d = daysAgo(iso);
  if (d === null) return '';
  if (d === 0) return 'Today';
  if (d === 1) return 'Yesterday';
  if (d < 7) return d + ' days ago';
  if (d < 30) return Math.floor(d/7) + 'w ago';
  if (d < 365) return Math.floor(d/30) + 'mo ago';
  return Math.floor(d/365) + 'y ago';
}

function activityBadge(iso) {
  const d = daysAgo(iso);
  if (d === null) return '';
  if (d <= 7) return '<span class="badge new">NEW &middot; ' + d + 'd</span>';
  if (d <= 30) return '<span class="badge recent">' + d + 'd ago</span>';
  return '';
}

DATA.forEach(c => {
  c._isNew = isWithinWeek(c.lastVideo);
});

// Flatten recent videos across all channels.
const ALL_VIDEOS = [];
DATA.forEach(c => {
  (c.recentVideos || []).forEach(v => {
    ALL_VIDEOS.push({
      videoId: v.videoId,
      title: v.title,
      url: v.url,
      published: v.published,
      channelName: c.name,
      channelUrl: c.videosUrl,
      category: c.category,
      _isNew: isWithinWeek(v.published),
    });
  });
});
ALL_VIDEOS.sort((a, b) => new Date(b.published) - new Date(a.published));

ALL_VIDEOS.forEach(v => { VIDEO_BY_ID[v.videoId] = v; });
if (DIGEST) {
  DIGEST.categories.forEach(cat => {
    cat.videos.forEach(v => {
      if (!VIDEO_BY_ID[v.videoId]) {
        VIDEO_BY_ID[v.videoId] = {
          videoId: v.videoId,
          title: v.title,
          url: v.url,
          channelName: v.channel,
          channelUrl: '',
          category: cat.name,
          published: v.published,
        };
      }
    });
  });
}

// Star + card click delegation — single handler so we control precedence.
document.addEventListener('click', e => {
  // 1) Star buttons take priority (so clicking the star never opens the modal)
  const btn = e.target.closest('.star-btn');
  if (btn) {
    e.preventDefault();
    e.stopPropagation();
    if (btn.dataset.chanUrl) {
      const url = btn.dataset.chanUrl;
      const c = DATA.find(d => d.url === url);
      const meta = c ? {
        url: c.url,
        name: c.name,
        videosUrl: c.videosUrl,
        category: c.category,
        description: c.description,
        subs: c.subs,
      } : (CHAN_FAVORITES[url] || { url });
      toggleChanFav(url, meta);
      // If the modal is open for this channel, refresh its star
      const open = document.getElementById('modalOverlay');
      if (open && !open.hidden && open.dataset.chanUrl === url) {
        showChannelModal(url);
      } else {
        render();
      }
      return;
    }
    const vid = btn.dataset.vid;
    if (!vid) return;
    const meta = VIDEO_BY_ID[vid] || FAVORITES[vid];
    if (!meta) return;
    toggleFav(vid, {
      videoId: vid,
      title: meta.title,
      url: meta.url,
      channel: meta.channelName || meta.channel,
      channelUrl: meta.channelUrl || '',
      category: meta.category,
      published: meta.published,
    });
    // If modal is open, re-render it; else re-render the page
    const open = document.getElementById('modalOverlay');
    if (open && !open.hidden && open.dataset.chanUrl) {
      showChannelModal(open.dataset.chanUrl);
    } else {
      render();
    }
    return;
  }

  // 2) Channel card click → open in-dashboard modal instead of jumping to YouTube
  const card = e.target.closest('[data-chan-card]');
  if (card) {
    e.preventDefault();
    showChannelModal(card.dataset.chanCard);
    return;
  }
});

// ---- Channel modal -------------------------------------------------------
function showChannelModal(channelUrl) {
  const c = DATA.find(d => d.url === channelUrl);
  if (!c) return;
  const overlay = document.getElementById('modalOverlay');
  overlay.dataset.chanUrl = channelUrl;

  const videos = c.recentVideos || [];
  const metaParts = [];
  if (c.subs) metaParts.push(fmtSubs(c.subs));
  if (c.category) metaParts.push(escapeHtml(c.category));
  if (c.lastVideo) metaParts.push('latest ' + escapeHtml(relTime(c.lastVideo)));

  let body = '';
  if (videos.length === 0) {
    body = '<div class="empty">No recent videos for this channel.</div>';
  } else {
    body = '<div class="digest-list">' + videos.map(v =>
      '<div class="digest-item">' +
        starHtml(v.videoId) +
        '<div class="digest-text">' +
          '<a href="' + escapeAttr(v.url) + '" target="_blank" rel="noopener" class="digest-title">' + escapeHtml(v.title) + '</a>' +
          '<div class="digest-meta">' + escapeHtml(relTime(v.published)) + '</div>' +
        '</div>' +
      '</div>'
    ).join('') + '</div>';
  }

  document.getElementById('modalContent').innerHTML =
    '<div class="modal-header">' +
      '<div class="modal-cat">' + escapeHtml(c.category) + '</div>' +
      '<div class="modal-title">' +
        chanStarHtml(c.url) +
        '<span>' + escapeHtml(c.name) + '</span>' +
      '</div>' +
      (metaParts.length ? '<div class="modal-meta">' + metaParts.join(' &middot; ') + '</div>' : '') +
      (c.description ? '<div class="modal-desc">' + escapeHtml(c.description) + '</div>' : '') +
    '</div>' +
    '<div class="modal-body">' + body + '</div>' +
    '<div class="modal-footer">' +
      '<a class="modal-yt-link" href="' + escapeAttr(c.videosUrl) + '" target="_blank" rel="noopener">&rarr; Open channel on YouTube</a>' +
    '</div>';
  overlay.hidden = false;
}

function closeModal() {
  const overlay = document.getElementById('modalOverlay');
  overlay.hidden = true;
  delete overlay.dataset.chanUrl;
}

document.getElementById('modalClose').addEventListener('click', closeModal);
document.getElementById('modalOverlay').addEventListener('click', e => {
  // Click on the backdrop (not the modal box) closes
  if (e.target.id === 'modalOverlay') closeModal();
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && !document.getElementById('modalOverlay').hidden) closeModal();
});

const categories = [...new Set(DATA.map(c => c.category))].sort();
let view = 'channels';
let activeCategory = 'All';
let searchTerm = '';
let newOnly = false;

function renderFilters() {
  const el = document.getElementById('catFilters');
  const all = ['All', ...categories];
  el.innerHTML = all.map(c => {
    let count;
    if (view === 'videos') {
      count = c === 'All' ? ALL_VIDEOS.length : ALL_VIDEOS.filter(v => v.category === c).length;
    } else {
      count = c === 'All' ? DATA.length : DATA.filter(d => d.category === c).length;
    }
    const cls = c === activeCategory ? 'chip active' : 'chip';
    return '<div class="' + cls + '" data-cat="' + escapeAttr(c) + '">' + escapeHtml(c) + ' <span style="opacity:.6">· ' + count + '</span></div>';
  }).join('');
  el.querySelectorAll('.chip').forEach(chip => {
    chip.onclick = () => { activeCategory = chip.dataset.cat; render(); };
  });
}

function render() {
  // Reset toolbar visibility — digest view hides them, others restore
  const filtersEl = document.getElementById('catFilters');
  filtersEl.style.display = '';
  document.getElementById('newOnly').style.display = '';
  document.getElementById('search').style.display = '';

  renderFilters();
  const newVideoCount = ALL_VIDEOS.filter(v => v._isNew).length;
  const newChannelCount = DATA.filter(c => c._isNew).length;
  document.getElementById('newCount').textContent = view === 'videos' ? newVideoCount : newChannelCount;
  document.getElementById('newOnly').classList.toggle('active', newOnly);

  const search = document.getElementById('search');
  search.placeholder = view === 'videos'
    ? 'Search video titles, channels, topics...'
    : 'Search channels, topics, descriptions...';

  // Update Watch later + My channels count badges
  const fc = favCount();
  document.getElementById('favCount').textContent = fc ? '(' + fc + ')' : '';
  const cfc = chanFavCount();
  document.getElementById('chanFavCount').textContent = cfc ? '(' + cfc + ')' : '';

  if (view === 'videos') renderVideos();
  else if (view === 'digest') renderDigest();
  else if (view === 'favorites') renderFavorites();
  else if (view === 'favchannels') renderFavoriteChannels();
  else renderChannels();
}

function renderFavoriteChannels() {
  const content = document.getElementById('content');
  const filtersEl = document.getElementById('catFilters');
  filtersEl.style.display = 'none';
  document.getElementById('newOnly').style.display = 'none';
  document.getElementById('search').style.display = '';
  const search = document.getElementById('search');
  search.placeholder = 'Search videos from your favourite channels...';

  // Resolve starred channels — prefer fresh data from DATA, fall back to stored metadata
  const starred = Object.keys(CHAN_FAVORITES).map(url => {
    const live = DATA.find(d => d.url === url);
    return live || Object.assign({ recentVideos: [] }, CHAN_FAVORITES[url]);
  });

  if (starred.length === 0) {
    content.innerHTML =
      '<div class="empty">' +
      '<p style="font-size:16px;margin-bottom:8px;">No favourite channels yet.</p>' +
      '<p>Click the &#9734; star on any channel card in <b>Channels</b> to add it here.</p>' +
      '</div>';
    return;
  }

  // Sort starred channels by their latest video date (newest activity first)
  starred.sort((a, b) => {
    const ta = a.lastVideo ? new Date(a.lastVideo).getTime() : 0;
    const tb = b.lastVideo ? new Date(b.lastVideo).getTime() : 0;
    return tb - ta;
  });

  const q = (searchTerm || '').toLowerCase();

  let html = '<div style="color:#aaa;font-size:13px;margin-bottom:20px;">' +
    starred.length + ' favourite channel' + (starred.length === 1 ? '' : 's') +
    ' &middot; click &#9733; to remove' +
    '</div>';

  let totalShown = 0;
  starred.forEach(c => {
    let videos = c.recentVideos || [];
    if (q) {
      videos = videos.filter(v => (v.title || '').toLowerCase().includes(q));
    }
    if (q && videos.length === 0) return; // hide channels with no matching videos when searching

    totalShown++;
    const channelMeta = [];
    if (c.subs) channelMeta.push(fmtSubs(c.subs));
    if (c.category) channelMeta.push(escapeHtml(c.category));
    if (c.lastVideo) channelMeta.push('latest ' + escapeHtml(relTime(c.lastVideo)));

    html += '<div class="category-section">' +
      '<div class="category-title">' +
        chanStarHtml(c.url) +
        '<a href="' + escapeAttr(c.videosUrl || c.url) + '" target="_blank" rel="noopener" style="color:inherit;text-decoration:none;">' + escapeHtml(c.name || '(unknown)') + '</a>' +
        ' <span class="count">' + videos.length + '</span>' +
        (channelMeta.length ? ' <span style="font-size:12px;color:#888;font-weight:400;margin-left:4px;">&middot; ' + channelMeta.join(' &middot; ') + '</span>' : '') +
      '</div>';

    if (videos.length === 0) {
      html += '<div style="color:#666;font-size:13px;padding:8px 14px;">No recent videos.</div>';
    } else {
      html += '<div class="digest-list">';
      videos.slice(0, 15).forEach(v => {
        html += '<div class="digest-item">' +
          starHtml(v.videoId) +
          '<div class="digest-text">' +
            '<a href="' + escapeAttr(v.url) + '" target="_blank" rel="noopener" class="digest-title">' + escapeHtml(v.title) + '</a>' +
            '<div class="digest-meta">' + escapeHtml(relTime(v.published)) + '</div>' +
          '</div>' +
        '</div>';
      });
      html += '</div>';
    }
    html += '</div>';
  });

  if (q && totalShown === 0) {
    html += '<div class="empty">No videos in your favourite channels match "' + escapeHtml(searchTerm) + '".</div>';
  }

  content.innerHTML = html;
}

function renderFavorites() {
  const content = document.getElementById('content');
  const filtersEl = document.getElementById('catFilters');
  filtersEl.style.display = 'none';
  document.getElementById('newOnly').style.display = 'none';

  const items = Object.entries(FAVORITES)
    .map(([vid, v]) => Object.assign({ videoId: vid }, v))
    .sort((a, b) => new Date(b.savedAt) - new Date(a.savedAt));

  if (items.length === 0) {
    document.getElementById('search').style.display = 'none';
    content.innerHTML =
      '<div class="empty">' +
      '<p style="font-size:16px;margin-bottom:8px;">No saved videos yet.</p>' +
      '<p>Click the &#9734; star next to any video title in <b>Latest videos</b> or <b>Weekly digest</b> to save it here.</p>' +
      '</div>';
    return;
  }

  // Search across favorites
  const search = document.getElementById('search');
  search.placeholder = 'Search saved videos...';
  let filtered = items;
  if (searchTerm) {
    const q = searchTerm.toLowerCase();
    filtered = items.filter(v =>
      (v.title || '').toLowerCase().includes(q) ||
      (v.channel || '').toLowerCase().includes(q) ||
      (v.category || '').toLowerCase().includes(q)
    );
  }

  if (filtered.length === 0) {
    content.innerHTML = '<div class="empty">No saved videos match your search.</div>';
    return;
  }

  const rows = filtered.map(v => {
    const saved = v.savedAt ? new Date(v.savedAt) : null;
    const savedStr = saved && !isNaN(saved) ? relTime(v.savedAt) : '';
    return '<tr>' +
      '<td class="col-when">' + escapeHtml(savedStr) + '</td>' +
      '<td>' + starHtml(v.videoId) +
        '<a class="video-title" style="display:inline" href="' + escapeAttr(v.url || '') + '" target="_blank" rel="noopener">' + escapeHtml(v.title || '(untitled)') + '</a></td>' +
      '<td class="col-channel">' + escapeHtml(v.channel || '') + '</td>' +
      '<td class="col-cat"><span class="cat-pill">' + escapeHtml(v.category || '') + '</span></td>' +
      '<td class="col-watch"><a class="watch-btn" href="' + escapeAttr(v.url || '') + '" target="_blank" rel="noopener">Watch &#9655;</a></td>' +
    '</tr>';
  }).join('');

  content.innerHTML =
    '<div style="color:#aaa;font-size:13px;margin-bottom:12px;">' +
      filtered.length + ' saved video' + (filtered.length === 1 ? '' : 's') +
      ' &middot; click &#9733; to remove' +
    '</div>' +
    '<table class="video-table">' +
      '<thead><tr>' +
        '<th class="col-when">Saved</th>' +
        '<th>Title</th>' +
        '<th class="col-channel">Channel</th>' +
        '<th class="col-cat">Category</th>' +
        '<th class="col-watch"></th>' +
      '</tr></thead>' +
      '<tbody>' + rows + '</tbody>' +
    '</table>';
}

function renderDigest() {
  const content = document.getElementById('content');
  const filtersEl = document.getElementById('catFilters');
  filtersEl.style.display = 'none';
  document.getElementById('newOnly').style.display = 'none';
  document.getElementById('search').style.display = 'none';

  if (!DIGEST) {
    content.innerHTML =
      '<div class="empty">' +
      '<p style="font-size:16px;margin-bottom:8px;">No weekly digest yet.</p>' +
      '<p style="margin-bottom:20px;">Click below to ask the AI to group all videos from the last 7 days into newsletter-friendly categories.</p>' +
      '<button id="generateDigestBtn" class="filter-toggle">&#9889; Generate weekly digest</button>' +
      '</div>';
    document.getElementById('generateDigestBtn').addEventListener('click', generateDigest);
    return;
  }

  const ts = new Date(DIGEST.generated_at);
  const tsStr = isNaN(ts) ? DIGEST.generated_at : ts.toLocaleString();

  let html = '<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:24px;">' +
    '<div style="color:#aaa;font-size:13px;">' +
      'Generated ' + escapeHtml(tsStr) + ' &middot; ' + DIGEST.video_count + ' videos &middot; model: ' + escapeHtml(DIGEST.model) +
    '</div>' +
    '<div style="display:flex;gap:8px;">' +
      '<button id="copyDigestBtn" class="filter-toggle">&#128203; Copy as markdown</button>' +
      '<button id="regenerateDigestBtn" class="filter-toggle">&#x21bb; Regenerate</button>' +
    '</div>' +
  '</div>';

  if (DIGEST.categories.length === 0) {
    html += '<div class="empty">No new videos in the last 7 days.</div>';
  } else {
    DIGEST.categories.forEach(cat => {
      html += '<div class="category-section">' +
        '<div class="category-title">' + escapeHtml(cat.name) +
          ' <span class="count">' + cat.videos.length + '</span>' +
        '</div>' +
        (cat.summary ? '<div style="color:#aaa;font-size:14px;margin-bottom:14px;line-height:1.5;">' + escapeHtml(cat.summary) + '</div>' : '') +
        '<div class="digest-list">';
      cat.videos.forEach(v => {
        html += '<div class="digest-item">' +
          starHtml(v.videoId) +
          '<div class="digest-text">' +
            '<a href="' + escapeAttr(v.url) + '" target="_blank" rel="noopener" class="digest-title">' + escapeHtml(v.title) + '</a>' +
            '<div class="digest-meta">' + escapeHtml(v.channel) + ' &middot; ' + escapeHtml(relTime(v.published)) + '</div>' +
          '</div>' +
        '</div>';
      });
      html += '</div></div>';
    });
  }

  content.innerHTML = html;
  document.getElementById('copyDigestBtn').addEventListener('click', copyDigestAsMarkdown);
  document.getElementById('regenerateDigestBtn').addEventListener('click', generateDigest);
}

function digestAsMarkdown() {
  if (!DIGEST) return '';
  const lines = ['# Weekly YouTube digest', ''];
  lines.push('_' + DIGEST.video_count + ' videos from the last 7 days, grouped by topic._');
  lines.push('');
  DIGEST.categories.forEach(cat => {
    lines.push('## ' + cat.name);
    if (cat.summary) lines.push('', '_' + cat.summary + '_');
    lines.push('');
    cat.videos.forEach(v => {
      lines.push('- [' + v.title.replace(/\]/g, '\\]') + '](' + v.url + ') — ' + v.channel);
    });
    lines.push('');
  });
  return lines.join('\n');
}

async function copyDigestAsMarkdown() {
  const md = digestAsMarkdown();
  if (!md) { showToast('No digest to copy.', true); return; }
  try {
    await navigator.clipboard.writeText(md);
    showToast('Markdown copied to clipboard. Paste into your email client.');
  } catch (e) {
    showToast('Could not copy. Your browser may block clipboard access from file://. Open via http://localhost:8765.', true);
  }
}

async function generateDigest() {
  const btn = document.getElementById('generateDigestBtn') || document.getElementById('regenerateDigestBtn');
  if (btn) { btn.disabled = true; btn.innerHTML = '&#9889; Working — calling OpenAI...'; }
  try {
    const res = await fetch(SERVER_BASE + '/generate-digest', { method: 'POST' });
    const data = await res.json();
    if (res.ok && data.ok) {
      if (btn) btn.innerHTML = '&#10003; Done — reloading...';
      setTimeout(() => {
        if (location.protocol === 'file:') {
          location.href = SERVER_BASE + '/youtube_dashboard.html#digest';
        } else {
          location.reload();
        }
      }, 600);
    } else {
      showToast('Digest failed: ' + (data.error || 'unknown error') + '. Check the server terminal — most likely cause is a missing or invalid OPENAI_API_KEY in .env', true);
      if (btn) { btn.disabled = false; btn.innerHTML = '&#9889; Try again'; }
    }
  } catch (e) {
    showToast('Server not running. Double-click start_dashboard.bat to start it.', true);
    if (btn) { btn.disabled = false; btn.innerHTML = '&#9889; Generate weekly digest'; }
  }
}

function renderChannels() {
  const content = document.getElementById('content');
  let filtered = DATA;
  if (newOnly) filtered = filtered.filter(c => c._isNew);
  if (activeCategory !== 'All') filtered = filtered.filter(c => c.category === activeCategory);
  if (searchTerm) {
    const q = searchTerm.toLowerCase();
    filtered = filtered.filter(c =>
      c.name.toLowerCase().includes(q) ||
      (c.description||'').toLowerCase().includes(q) ||
      c.category.toLowerCase().includes(q)
    );
  }

  if (filtered.length === 0) {
    content.innerHTML = '<div class="empty">No channels match your search.</div>';
    return;
  }

  const showFlat = searchTerm || activeCategory !== 'All' || newOnly;
  content.className = showFlat ? 'showing-all' : '';

  if (showFlat) {
    const sorted = filtered.slice().sort((a,b) => {
      const da = daysAgo(a.lastVideo), db = daysAgo(b.lastVideo);
      if (da === null && db === null) return b.subs - a.subs;
      if (da === null) return 1;
      if (db === null) return -1;
      return da - db;
    });
    content.innerHTML = '<div class="grid">' + sorted.map(cardHtml).join('') + '</div>';
  } else {
    const grouped = {};
    filtered.forEach(c => { (grouped[c.category] = grouped[c.category] || []).push(c); });
    content.innerHTML = Object.keys(grouped).sort().map(cat => {
      const items = grouped[cat].slice().sort((a,b) => {
        if (a._isNew !== b._isNew) return a._isNew ? -1 : 1;
        return b.subs - a.subs;
      });
      const newInCat = items.filter(i => i._isNew).length;
      const newBadge = newInCat ? ' <span class="badge new">' + newInCat + ' NEW</span>' : '';
      return '<div class="category-section">' +
        '<div class="category-title">' + escapeHtml(cat) + ' <span class="count">' + items.length + '</span>' + newBadge + '</div>' +
        '<div class="grid">' + items.map(cardHtml).join('') + '</div>' +
      '</div>';
    }).join('');
  }
}

function renderVideos() {
  const content = document.getElementById('content');
  let videos = ALL_VIDEOS;
  if (newOnly) videos = videos.filter(v => v._isNew);
  if (activeCategory !== 'All') videos = videos.filter(v => v.category === activeCategory);
  if (searchTerm) {
    const q = searchTerm.toLowerCase();
    videos = videos.filter(v =>
      (v.title||'').toLowerCase().includes(q) ||
      v.channelName.toLowerCase().includes(q) ||
      v.category.toLowerCase().includes(q)
    );
  }

  if (videos.length === 0) {
    content.innerHTML = '<div class="empty">No videos match your search.</div>';
    return;
  }

  const rows = videos.map(v => {
    const isNew = v._isNew;
    return '<tr class="' + (isNew ? 'is-new' : '') + '">' +
      '<td class="col-when">' + escapeHtml(relTime(v.published)) + '</td>' +
      '<td>' + starHtml(v.videoId) +
        '<a class="video-title" style="display:inline" href="' + escapeAttr(v.url) + '" target="_blank" rel="noopener">' + escapeHtml(v.title) + '</a></td>' +
      '<td class="col-channel"><a class="chan-link" href="' + escapeAttr(v.channelUrl) + '" target="_blank" rel="noopener">' + escapeHtml(v.channelName) + '</a></td>' +
      '<td class="col-cat"><span class="cat-pill">' + escapeHtml(v.category) + '</span></td>' +
      '<td class="col-watch"><a class="watch-btn" href="' + escapeAttr(v.url) + '" target="_blank" rel="noopener">Watch &#9655;</a></td>' +
    '</tr>';
  }).join('');

  content.innerHTML =
    '<div style="color:#aaa;font-size:13px;margin-bottom:12px;">Showing ' + videos.length + ' video' + (videos.length === 1 ? '' : 's') + ', newest first.</div>' +
    '<table class="video-table">' +
      '<thead><tr>' +
        '<th class="col-when">When</th>' +
        '<th>Title</th>' +
        '<th class="col-channel">Channel</th>' +
        '<th class="col-cat">Category</th>' +
        '<th class="col-watch"></th>' +
      '</tr></thead>' +
      '<tbody>' + rows + '</tbody>' +
    '</table>';
}

function cardHtml(c) {
  const desc = c.description ? '<div class="card-desc">' + escapeHtml(c.description) + '</div>' : '';
  const subs = c.subs ? '<div class="card-subs">' + fmtSubs(c.subs) + '</div>' : '';
  const badge = activityBadge(c.lastVideo);
  const meta = badge ? '<div class="card-meta">' + badge + '</div>' : '';
  const cls = 'card' + (c._isNew ? ' has-new' : '');
  return '<a href="' + escapeAttr(c.videosUrl) + '" target="_blank" rel="noopener" class="' + cls + '" data-chan-card="' + escapeAttr(c.url) + '">' +
    '<div class="card-cat">' + escapeHtml(c.category) + '</div>' +
    '<div class="card-head">' +
      '<div class="card-name">' + escapeHtml(c.name) + '</div>' +
      '<div style="display:flex;align-items:center;gap:6px;flex-shrink:0;">' +
        subs + chanStarHtml(c.url) +
      '</div>' +
    '</div>' +
    meta +
    desc +
  '</a>';
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
}
function escapeAttr(s) { return escapeHtml(s); }

document.getElementById('search').addEventListener('input', e => {
  searchTerm = e.target.value;
  render();
});

document.getElementById('newOnly').addEventListener('click', () => {
  newOnly = !newOnly;
  render();
});

function showToast(msg, isError) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.toggle('error', !!isError);
  t.classList.add('show');
  clearTimeout(showToast._h);
  showToast._h = setTimeout(() => t.classList.remove('show'), 4000);
}

const SERVER_BASE = 'http://localhost:8765';

document.getElementById('refreshBtn').addEventListener('click', async () => {
  const btn = document.getElementById('refreshBtn');
  const original = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = '&#x21bb; Refreshing...';

  try {
    const res = await fetch(SERVER_BASE + '/refresh', { method: 'POST' });
    const data = await res.json();
    if (res.ok && data.ok) {
      btn.innerHTML = '&#10003; Done — reloading...';
      setTimeout(() => {
        // If opened via file://, switch to the server URL so future refreshes
        // happen in-place. Otherwise just reload.
        if (location.protocol === 'file:') {
          location.href = SERVER_BASE + '/youtube_dashboard.html';
        } else {
          location.reload();
        }
      }, 600);
    } else {
      showToast('Refresh failed: ' + (data.error || 'unknown error'), true);
      btn.disabled = false;
      btn.innerHTML = original;
    }
  } catch (e) {
    showToast('Server not running. Double-click start_dashboard.bat in the project folder to start it.', true);
    btn.disabled = false;
    btn.innerHTML = original;
  }
});

document.querySelectorAll('.view-tab').forEach(tab => {
  tab.addEventListener('click', () => {
    if (view === tab.dataset.view) return;
    view = tab.dataset.view;
    document.querySelectorAll('.view-tab').forEach(t => t.classList.toggle('active', t === tab));
    activeCategory = 'All';
    render();
  });
});

// Honour URL hash on load (e.g. /youtube_dashboard.html#digest)
const hash = (location.hash || '').replace('#', '');
if (['channels', 'videos', 'digest', 'favorites', 'favchannels'].includes(hash)) {
  view = hash;
  document.querySelectorAll('.view-tab').forEach(t => t.classList.toggle('active', t.dataset.view === view));
}

render();
</script>
</body>
</html>
"""

html = (html
    .replace("__TOTAL__", str(total))
    .replace("__CATCOUNT__", str(cat_count))
    .replace("__VIDCOUNT__", str(total_videos))
    .replace("__GENERATED__", generated_at)
    .replace("__DIGEST__", digest_js)
    .replace("__DATA__", data_js))

(HERE / "youtube_dashboard.html").write_text(html, encoding="utf-8")
print(f"Wrote youtube_dashboard.html ({len(html)} bytes, {total} channels, {total_videos} videos)")
