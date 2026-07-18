# Preparation guide: getting your corpus into shape

Ten minutes of preparation makes the difference between a useful dashboard and a noisy one. None of this is mandatory &mdash; `corpus-lens` will run on a folder of HTML files with no metadata at all &mdash; but the dashboard tells you much more when the corpus is well-formed.

## 1. One file per paper

The unit of analysis is the paper. Don't pre-concatenate. Don't put multiple papers in one HTML file separated by headings. If you have an existing combined PDF (a book, a thesis, a conference proceedings), split it into chapters / sections before analysing.

Why: TF-IDF, similarity, and the embedding all treat each file as one document. A 20-paper concatenation gives you *one* point in the map.

## 2. Use frontmatter on every file

Both Markdown and HTML support a YAML-style header block. `corpus-lens` reads it for title, date, programme, maturity, and tags:

**Markdown** (`.md`):

```markdown
---
title: The Spectral Geometry of Slow Manifolds
date: 2026-03-14
programme: dynamical systems
maturity: preprint
tags: koopman, transfer operator, persistence
---

# The Spectral Geometry of Slow Manifolds

[body]
```

**HTML** (`.html`):

The extractor reads `<title>`, `<h1>`, and `<meta name="...">` tags:

```html
<head>
  <title>The Spectral Geometry of Slow Manifolds</title>
  <meta name="date" content="2026-03-14">
  <meta name="programme" content="dynamical systems">
  <meta name="maturity" content="preprint">
  <meta name="tags" content="koopman, transfer operator, persistence">
</head>
```

If you skip frontmatter:
- **Title** falls back to the first `<h1>` or `# heading`, then the filename.
- **Date** falls back to file mtime (use `touch -t` to backdate if needed).
- **Programme**, **maturity**, **tags** are empty &mdash; the dashboard colour-bys default to one bucket.

## 3. Define a programme label per paper

A "programme" is a 1-3 word grouping of related papers. It's the colour-coding in the dashboard. Pick whatever taxonomy fits your work:

- Research programme (`perturbation`, `rstd`, `eml`)
- Subject area (`neuro`, `dsp`, `philosophy`)
- Project (`thesis-ch1`, `notes-from-2025`, `book-draft`)
- Audience (`internal`, `arxiv`, `blog`)

There's no right answer. The dashboard's Map tab shows where your programme labels match the actual vocabulary structure and where they don't &mdash; both are useful signals.

## 4. Set maturity tags

A small fixed set helps the dashboard's filter-by-maturity feature. Convention:

| maturity   | use for |
|---|---|
| `draft`    | rough, unstructured working notes |
| `preprint` | structured paper, not yet finalised |
| `published`| in a venue (journal, conference, book) |
| `working`  | actively in development |
| `archived` | superseded but kept for history |

Pick three or four. Consistency matters more than the exact labels.

## 5. Strip boilerplate from your sources

Everything that isn't your prose skews the keyword counts.

### HTML

The extractor automatically drops `<script>`, `<style>`, `<pre>`, `<code>`, and any element whose class is in the dropped-classes list (`nav`, `navbar`, `site-header`, `sidebar`, etc.).

You can extend the dropped-classes list:

```python
from corpuslens import extract
items = extract.from_directory("./papers",
    drop_classes=("nav", "site-footer", "ad", "comments", "enh-panel"))
```

The HTML extractor also drops the `<h2>References</h2>` section (anywhere from the heading to the next `<h2>` or `</body>`) so bibliography entries don't dominate the TF-IDF.

### Markdown

Code fences and inline code are dropped (` ```...``` `, `` `code` ``). The frontmatter block is dropped. A `## References` section is dropped (heading to next `##` or end).

Anything else &mdash; including embedded HTML, embedded math, citation markers like `[3]`, footnotes &mdash; is kept. If you want to drop more, pre-process your `.md` files or write a manifest.

### PDF

PDFs are parsed with `pypdf`. Headers, footers, and page numbers will leak into the text. For a clean PDF analysis, regenerate the source as markdown if you have it; otherwise expect a slight noise floor.

## 6. Decide on the unit of "programme" vs the unit of "paper"

If you have a 12-paper programme, do you want it as 12 dots on the map (one per paper, all sharing a programme label), or one dot (the whole programme concatenated)?

Default and usually correct: **one dot per paper.** This lets the map show internal structure within the programme, similarity edges link related papers, and the timeline shows the programme's publication trajectory.

Use one-dot-per-programme only if your underlying papers are so short (a few paragraphs each) that the individual fingerprints are noisy. In that case, concatenate the papers within each programme into one file before running `corpus-lens prepare`.

## 7. Re-run as you add papers

`corpus-lens analyze` is idempotent and fast (single-digit seconds for ~100 papers, stdlib-only). Add it to your pre-commit or to a daily cron:

```bash
#!/usr/bin/env bash
cd /path/to/your/corpus
corpus-lens analyze ./papers --output ./.lens
corpus-lens embed --output ./.lens
corpus-lens compare --output ./.lens --against arxiv:cs.LG \
    --against arxiv-author:YourFavouriteAuthor
corpus-lens dashboard --output ./.lens --title "$(basename $PWD)"
```

The dashboard regenerates atomically &mdash; the previous version stays usable until the new files land.

## 8. Common pitfalls

**Mixed languages.** The default stoplist and lexicons are English. For a mixed-language corpus, pass `--stopwords` and `--lexicons` overrides via the Python API. (CLI options for non-English lexicons are on the roadmap.)

**Very short documents.** Anything under ~200 tokens gets skipped. The default cutoff is `100` characters of plain text. Pass `--min-chars 50` if you have a corpus of haiku-length notes.

**Papers that are mostly equations.** The tokenizer drops pure numbers and unit-bearing tokens (`\\sigma`, `\\Delta`, `=`, `\\int`). A paper that's 80% LaTeX equations will have a sparse TF-IDF profile. The quantitative-density axis catches this; the keyword tab will not.

**Auto-generated content.** If a paper template injects the same boilerplate everywhere (a cookie banner, a citation style guide, an author bio), the boilerplate terms will dominate the corpus-wide vocabulary and depress every paper's TF-IDF for those terms. Strip with `drop_classes` or pre-process.

**Very different lengths.** A 30k-token paper and a 500-token note will both produce one dot on the map, but the 500-token dot is much noisier. The dashboard sizes dots by token count so the difference is visible; for analysis purposes, consider whether the short notes belong in the same corpus.

## 9. The corner cases

- **Books and theses.** Treat each chapter as a "paper" &mdash; one file each. Set `programme` to the book title and `maturity` to `published`. The dashboard's per-paper similarity will show which chapters cluster.
- **Slide decks.** Convert to PDF or markdown first. Don't analyse PowerPoint directly &mdash; the keyword profile will be useless without prose.
- **Lecture transcripts.** Excellent fit. Set `programme` to the course code, `maturity` to `archived`.
- **Email archives.** Filter to emails you authored, strip quoted text, then run. The Mark-V-of-this-Email problem (repeated threading) inflates the same content many times &mdash; deduplicate before analysing.
- **Codebases.** `corpus-lens` is for prose, not code. Use a code-analysis tool. (You can analyse the doc-strings or the README files, but not the source.)

## 10. After preparation

Run the four commands in order:

```bash
corpus-lens prepare ./papers --output ./.lens     # discover
corpus-lens analyze ./papers --output ./.lens     # TF-IDF + fingerprint
corpus-lens embed --output ./.lens                # 2D coordinates
corpus-lens dashboard --output ./.lens --serve    # open in browser
```

Then read [`INTERPRETATION.md`](INTERPRETATION.md) for how to read the dashboard.
