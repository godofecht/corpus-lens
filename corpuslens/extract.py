"""Input extraction.

A corpus-lens *corpus* is a list of items, each a dict:
  {
    "id": <str, unique>,
    "title": <str>,
    "date": <ISO date, optional>,
    "programme": <str, group/cluster/category label, optional>,
    "maturity": <str, e.g. preprint/published/draft, optional>,
    "tags": [<str>], optional
    "text": <plain text, the body the analyser will read>,
    "metadata": {...},  # passthrough for the dashboard tooltips
  }

This module provides:
  - `from_directory(path, ...)` -- discover and extract from a folder of files
  - `from_manifest(path)` -- load a JSON manifest you've prepared by hand
  - `strip_html(text, drop_classes=...)` -- HTML to plain text

Supported file types in `from_directory`:
  - .md, .markdown -- plain markdown, parsed without rendering
  - .html, .htm   -- HTML, stripped via regex (drops script/style/pre/code
                     and any tag whose class is in `drop_classes`)
  - .txt          -- plain text
  - .pdf          -- requires `pypdf` (optional). Skips if not installed.

Each item's `id` defaults to the file path relative to the input root with the
extension stripped. `title` defaults to the first H1 in the file or the
filename. `date` is read from front-matter if present, else file mtime.
"""
import re
import json
from datetime import datetime, timezone
from pathlib import Path


HTML_DROP_TAGS = ("script", "style", "pre", "code", "noscript")
HTML_DROP_DEFAULT_CLASSES = (
    "nav", "navbar", "site-header", "site-footer", "sidebar",
    "comments", "related", "advert",
)


def strip_html(text, drop_classes=HTML_DROP_DEFAULT_CLASSES):
    """Strip HTML to plain text, dropping script/style/pre/code and any
    element whose class attribute contains any of `drop_classes`."""
    for tag in HTML_DROP_TAGS:
        text = re.sub(rf"<{tag}\b[^>]*>.*?</{tag}>", " ", text,
                      flags=re.DOTALL | re.IGNORECASE)
    for cls in drop_classes:
        text = re.sub(rf"<details[^>]*class=\"[^\"]*{re.escape(cls)}[^\"]*\"[^>]*>.*?</details>",
                      " ", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(rf"<div[^>]*class=\"[^\"]*{re.escape(cls)}[^\"]*\"[^>]*>.*?</div>",
                      " ", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(rf"<section[^>]*class=\"[^\"]*{re.escape(cls)}[^\"]*\"[^>]*>.*?</section>",
                      " ", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(rf"<aside[^>]*class=\"[^\"]*{re.escape(cls)}[^\"]*\"[^>]*>.*?</aside>",
                      " ", text, flags=re.DOTALL | re.IGNORECASE)
    # Drop References section (anywhere from <h2>References</h2> to next h2)
    text = re.sub(r"<h2[^>]*>\s*References\s*</h2>.*?(?=<h2|</body)",
                  " ", text, flags=re.DOTALL | re.IGNORECASE)
    plain = re.sub(r"<[^>]+>", " ", text)
    from html import unescape
    plain = unescape(plain)
    return re.sub(r"\s+", " ", plain).strip()


def extract_h1(text, content_type):
    if content_type in ("html", "htm"):
        m = re.search(r"<h1[^>]*>(.*?)</h1>", text, flags=re.DOTALL | re.IGNORECASE)
        if m:
            return re.sub(r"<[^>]+>", "", m.group(1)).strip()
    elif content_type in ("md", "markdown"):
        m = re.search(r"(?m)^#\s+(.+)$", text)
        if m:
            return m.group(1).strip()
    return None


def extract_frontmatter(text):
    """Parse YAML-ish frontmatter from `---` blocks at top of file.
    Returns dict; missing or invalid frontmatter returns empty dict."""
    if not text.lstrip().startswith("---"):
        return {}
    m = re.match(r"---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if not m:
        return {}
    out = {}
    for line in m.group(1).split("\n"):
        if ":" in line:
            k, _, v = line.partition(":")
            out[k.strip()] = v.strip().strip("\"'")
    return out


def from_directory(root, recursive=True, drop_classes=HTML_DROP_DEFAULT_CLASSES,
                   id_from_path=True, content_globs=None):
    """Yield items from a directory tree."""
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError(root)
    glob = "**/*" if recursive else "*"
    EXT_MAP = {
        ".md": "md", ".markdown": "md",
        ".html": "html", ".htm": "html",
        ".txt": "txt",
        ".pdf": "pdf",
    }
    if content_globs is None:
        content_globs = list(EXT_MAP)

    items = []
    for path in sorted(root.glob(glob)):
        if not path.is_file():
            continue
        ext = path.suffix.lower()
        if ext not in EXT_MAP:
            continue
        try:
            raw = path.read_bytes()
        except Exception:
            continue
        ctype = EXT_MAP[ext]
        if ctype == "pdf":
            try:
                from pypdf import PdfReader
                from io import BytesIO
                pages = PdfReader(BytesIO(raw)).pages
                text = "\n".join(p.extract_text() or "" for p in pages)
            except ImportError:
                continue
            except Exception:
                continue
            fm = {}
            h1 = None
        else:
            text_raw = raw.decode("utf-8", errors="replace")
            fm = extract_frontmatter(text_raw)
            h1 = extract_h1(text_raw, ctype)
            if ctype == "html":
                text = strip_html(text_raw, drop_classes=drop_classes)
            elif ctype == "md":
                # Drop code fences and frontmatter, keep prose
                t = re.sub(r"^---\n.*?\n---\n", "", text_raw, flags=re.DOTALL)
                t = re.sub(r"```[\s\S]*?```", " ", t)
                t = re.sub(r"`[^`]+`", " ", t)
                # Drop References section
                t = re.sub(r"##\s+References[\s\S]*?(?=##|\Z)", " ", t, flags=re.IGNORECASE)
                text = re.sub(r"\s+", " ", t).strip()
            else:
                text = text_raw
        if len(text) < 100:
            continue
        item_id = (str(path.relative_to(root).with_suffix("")) if id_from_path
                   else path.stem)
        title = fm.get("title") or h1 or path.stem.replace("_", " ").replace("-", " ").title()
        date = fm.get("date")
        if not date:
            ts = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
            date = ts.strftime("%Y-%m-%d")
        items.append({
            "id":         item_id,
            "title":      title,
            "date":       date,
            "programme":  fm.get("programme") or fm.get("category") or "",
            "maturity":   fm.get("maturity") or "",
            "tags":       (fm.get("tags") or "").split(",") if fm.get("tags") else [],
            "text":       text,
            "metadata":   {"source_path": str(path.relative_to(root))},
        })
    return items


def from_manifest(path):
    """Load a JSON manifest file describing the corpus directly."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "items" in data:
        data = data["items"]
    if not isinstance(data, list):
        raise ValueError(f"Expected list of items, got {type(data).__name__}")
    return data
