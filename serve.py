"""Tiny local server so the dashboard's Refresh button works.

Usage:
    python serve.py
Then open in your browser:
    http://localhost:8765/youtube_dashboard.html

The Refresh button POSTs to /refresh, which runs refresh_activity.py and
build_dashboard.py, then the page auto-reloads with fresh data.
"""
import http.server
import json
import socketserver
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).parent
PORT = 8765
URL = f"http://localhost:{PORT}/youtube_dashboard.html"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(HERE), **kwargs)

    def end_headers(self):
        # Disable browser caching so reloads always pick up the rebuilt HTML.
        # Allow CORS so the Refresh button works even when the dashboard is
        # opened via file:// (origin "null").
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/refresh":
            self._run_scripts(
                [["refresh_activity.py"], ["build_dashboard.py"]],
                label="Refresh",
            )
            return
        if path == "/generate-digest":
            self._run_scripts(
                [["summarise_week.py"], ["build_dashboard.py"]],
                label="Weekly digest",
            )
            return
        self.send_error(404)

    def _run_scripts(self, scripts, label):
        print(f"{label} requested — running {[' '.join(s) for s in scripts]}...")
        try:
            for script in scripts:
                subprocess.run(
                    [sys.executable, *script], cwd=HERE, check=True
                )
            self._json(200, {"ok": True})
            print(f"{label} complete.")
        except subprocess.CalledProcessError as e:
            print(f"{label} failed: {e}")
            self._json(500, {"ok": False, "error": str(e)})

    def _json(self, status, body):
        payload = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        # Quieter than the default — only print non-200s
        if args and args[1] not in ("200", "304"):
            super().log_message(format, *args)


def main():
    open_browser = "--no-open" not in sys.argv
    try:
        httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    except OSError as e:
        if getattr(e, "winerror", None) == 10048 or "Address already in use" in str(e):
            print(
                f"\nPort {PORT} is already in use — another dashboard server is "
                "still running.\n"
                "Fix: double-click stop_dashboard.bat to free the port, then "
                "start_dashboard.bat to launch a fresh server."
            )
            return
        raise

    with httpd:
        print(f"Serving {HERE} at {URL}")
        print("Click the Refresh button in the dashboard, or Ctrl+C to stop.")
        if open_browser:
            webbrowser.open(URL)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
