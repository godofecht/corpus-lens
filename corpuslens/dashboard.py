"""Generate a self-contained HTML dashboard from a `corpus-lens` analysis
directory.

The dashboard is a single HTML file that loads its data files as siblings.
Open `dashboard.html` (and the JSON files next to it) in any browser; no
build step. Or `corpus-lens dashboard <dir> --serve` to start a local
HTTP server.
"""
import json
from pathlib import Path


def build(out_dir, title="My Corpus", brand="research"):
    """Drop a dashboard.html into out_dir alongside the analysis JSON files."""
    out_dir = Path(out_dir)
    template_path = Path(__file__).resolve().parent.parent / "templates" / "dashboard.html"
    if not template_path.exists():
        raise FileNotFoundError(f"Dashboard template not found at {template_path}")
    html = template_path.read_text(encoding="utf-8")
    html = html.replace("{{TITLE}}", title).replace("{{BRAND}}", brand)
    target = out_dir / "dashboard.html"
    target.write_text(html, encoding="utf-8")
    return target


def serve(out_dir, port=8765, open_browser=True):
    """Spin up a tiny HTTP server pointing at out_dir."""
    import http.server
    import socketserver
    import webbrowser
    import os
    os.chdir(out_dir)
    handler = http.server.SimpleHTTPRequestHandler
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    url = f"http://127.0.0.1:{port}/dashboard.html"
    print(f"Serving {out_dir} at {url}")
    if open_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down.")
        httpd.shutdown()
