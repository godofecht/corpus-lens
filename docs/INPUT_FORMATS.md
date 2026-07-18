# Input formats

`corpus-lens` ingests three kinds of input. Pick the one that fits your situation.

## 1. Directory of files (auto-discovery)

The default. `corpus-lens prepare` and `corpus-lens analyze` both walk a directory tree looking for supported file extensions.

```bash
corpus-lens analyze ./papers --output ./.lens
```

### Supported extensions

| extension | parser | requires |
|---|---|---|
| `.md`, `.markdown` | strip frontmatter + code fences, keep prose | stdlib |
| `.html`, `.htm` | strip script/style/pre/code + drop classes + drop references | stdlib |
| `.txt` | passthrough | stdlib |
| `.pdf` | `pypdf` | `pip install corpus-lens[pdf]` |

### Per-file frontmatter

A YAML-style block at the top of the file:

```
---
title: ...
date: 2026-06-18      # ISO format; date or datetime
programme: ...        # group label, free-form
maturity: ...         # e.g. draft / preprint / published
tags: tag1, tag2      # comma-separated
---

...body...
```

All fields optional. Falls back to:
- title -> first H1 -> filename
- date -> file mtime
- programme -> empty
- maturity -> empty
- tags -> empty list

### HTML metadata

Read from `<title>`, `<h1>`, and `<meta>` tags in `<head>`:

```html
<head>
  <title>Paper Title</title>
  <meta name="date" content="2026-06-18">
  <meta name="programme" content="dynamical systems">
  <meta name="maturity" content="preprint">
  <meta name="tags" content="koopman, perturbation">
</head>
<body>
  <h1>Paper Title</h1>
  ...
</body>
```

## 2. JSON manifest

For non-file inputs (database dumps, API exports, programmatically generated content), write the manifest directly.

```bash
corpus-lens analyze --manifest ./manifest.json --output ./.lens
```

### Schema

```jsonc
{
  "_about": "optional human-readable note, ignored by the tool",
  "source_root": "/optional/absolute/path/to/files",
  "items": [
    {
      "id":         "paper-001",                  // REQUIRED, unique
      "title":      "Paper Title",                // REQUIRED
      "date":       "2026-06-18",                 // optional, ISO date
      "programme":  "dynamical systems",          // optional
      "maturity":   "preprint",                   // optional
      "tags":       ["koopman", "perturbation"],  // optional, list of strings
      "text":       "The full plain-text body...", // REQUIRED if no source_path
      "metadata": {                                // optional, passthrough
        "source_path": "papers/paper-001.html",    // for the tool to re-extract text if needed
        "author":      "...",
        "venue":       "..."
      }
    }
  ]
}
```

The `metadata` object is passed through to the dashboard tooltips. Add whatever you want to surface.

### When to use a manifest

- You have papers stored in a database / Notion / Roam / Obsidian, not as standalone files
- You want to override auto-extracted titles or dates en masse
- You're scripting a pipeline that produces JSON, not files
- You want to include programmatically computed metadata (e.g., citation counts) that should appear in the dashboard

## 3. `corpus-lens prepare` workflow

`corpus-lens prepare ./papers --output ./.lens` does the auto-discovery, then emits a manifest you can hand-edit:

```
./.lens/
  manifest.json   <- this is the file to edit
```

The manifest contains every discovered item with its extracted metadata, but **not** the body text. Edit the manifest, then re-run `analyze`:

```bash
corpus-lens analyze ./papers --manifest ./.lens/manifest.json --output ./.lens
```

The analyzer reads the manifest's metadata and re-extracts each body from the source path. This is the recommended workflow when you have a directory of HTML or markdown files but want to override some titles / dates / programmes that the auto-extractor got wrong.

## Programmatic / Python use

```python
from corpuslens import extract, analyze

# Option 1: directory
items = extract.from_directory("./papers")

# Option 2: manifest
items = extract.from_manifest("./manifest.json")

# Option 3: build by hand
items = [
    {"id": "p1", "title": "First", "date": "2026-01-01", "text": "..."},
    {"id": "p2", "title": "Second", "date": "2026-02-01", "text": "..."},
]

result = analyze.run(items)
```

`items` is just a list of dicts. The analyzer doesn't care where they came from.

## Custom field name mapping

If your input uses different field names (`name` instead of `title`, `created_at` instead of `date`), pre-process before calling `analyze.run`:

```python
import json
raw = json.load(open("my-custom-export.json"))
items = [{
    "id":    r["uuid"],
    "title": r["name"],
    "date":  r["created_at"][:10],
    "programme": r.get("category", ""),
    "text":  r["body"],
} for r in raw["records"]]
result = analyze.run(items)
```

## Edge cases

**Duplicate IDs.** The analyzer treats `id` as a primary key. If you have duplicate IDs, the second wins; you'll silently lose the first. Pre-deduplicate.

**Items with empty or very short text.** Items with under 100 characters of plain text after stripping are skipped silently. Pass `--min-chars N` to lower the threshold.

**Bodies as separate files.** Set `metadata.source_path` in your manifest and leave `text` empty; the analyzer will read the file.

**Multilingual corpora.** The default stoplist and rhetorical lexicons are English. For mixed or non-English corpora, pass overrides via the Python API:

```python
from corpuslens.analyze import DEFAULT_STOPWORDS, DEFAULT_LEXICONS, run
my_stopwords = DEFAULT_STOPWORDS | {"der", "die", "das", "und", "ist", "es"}
my_lexicons = dict(DEFAULT_LEXICONS,
    hedging={"vielleicht", "möglicherweise", "scheint", *DEFAULT_LEXICONS["hedging"]})
result = run(items, stopwords=my_stopwords, lexicons=my_lexicons)
```

CLI options for non-English language packs are on the roadmap.
