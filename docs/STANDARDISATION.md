# Standardisation guide

If you're running `corpus-lens` over your own work, the dashboard is going to be most useful when the inputs are clean and consistent. If you're building a tool *on top of* `corpus-lens` and want to share artefacts (analysis JSON, embeddings, dashboards), this is the standard.

## The corpus-lens artefact set

A "corpus-lens artefact set" is the contents of `.lens/` after `analyze + embed`. Five files:

```
.lens/
  manifest.json              (input description)
  corpus_analysis.json       (per-paper analysis)
  corpus_keyword_index.json  (inverted term index)
  corpus_similarity.json     (top-K similar)
  corpus_embedding.json      (2D embeddings)
```

A *valid* artefact set has all five. A *complete* artefact set also has:

```
  comparison_corpora.json    (external baselines via compare)
  dashboard.html             (the interactive viewer)
```

Both should be the output of a single `corpus-lens` version. Mixing versions is undefined.

## File schemas

All files are JSON, UTF-8, with `indent=2` for human inspection.

### manifest.json

```jsonc
{
  "_about": "human-readable note",
  "source_root": "/absolute/path",   // optional
  "items": [
    {
      "id":         "<unique string>",
      "title":      "<string>",
      "date":       "<ISO date>",     // optional, "YYYY-MM-DD"
      "programme":  "<string>",       // optional
      "maturity":   "<string>",       // optional
      "tags":       ["<string>"],     // optional, list
      "metadata":   { ... }           // optional, passthrough
    }
  ]
}
```

### corpus_analysis.json

```jsonc
{
  "summary": {
    "n_papers":   <int>,
    "n_tokens":   <int>,
    "vocab_size": <int>
  },
  "papers": {
    "<id>": {
      "meta": {
        "title":     "<string>",
        "programme": "<string>",
        "maturity":  "<string>",
        "date_iso":  "<ISO date>",
        "tags":      ["<string>"],
        "tokens":    <int>,
        "chars":     <int>,
        "metadata":  { ... }
      },
      "keywords": [
        { "term": "<string>", "tfidf": <float>, "tf": <int>, "df": <int> }
      ],
      "distinctive": [ ... ],   // subset of keywords with df <= 3
      "bigrams":     [ { "phrase": "<two-word>", "n": <int> } ],
      "fingerprint": {
        "tokens":             <int>,
        "hedging_per_1k":     <float>,
        "hedging_count":      <int>,
        "assertion_per_1k":   <float>,
        "assertion_count":    <int>,
        "empirical_per_1k":   <float>,
        "empirical_count":    <int>,
        "theoretical_per_1k": <float>,
        "theoretical_count":  <int>,
        "critical_per_1k":    <float>,
        "critical_count":     <int>,
        "quant_per_1k":       <float>
      }
    }
  }
}
```

### corpus_keyword_index.json

```jsonc
{
  "<term>": [
    { "slug": "<paper id>", "tf": <int> }
  ]
}
```

Sorted within each list by `tf` descending. Only the top-2000 corpus terms are indexed by default.

### corpus_similarity.json

```jsonc
{
  "<paper id>": [
    { "slug": "<other paper id>", "score": <float in [0, 1]> }
  ]
}
```

Top-K per paper (default K=5). Sorted by score descending.

### corpus_embedding.json

```jsonc
{
  "config": {
    "n_papers":     <int>,
    "vocab_size":   <int>,
    "feature_type": "<string>"
  },
  "papers": [
    {
      "slug":      "<id>",
      "title":     "<string>",
      "programme": "<string>",
      "maturity":  "<string>",
      "date":      "<ISO date>",
      "tokens":    <int>
    }
  ],
  "method_default": "<pacmap | umap | pca>",
  "pca":    { "<id>": { "x": <float>, "y": <float> } },
  "umap":   { "<id>": { "x": <float>, "y": <float> } },
  "pacmap": { "<id>": { "x": <float>, "y": <float> } }
}
```

Each method's coordinates are normalised to roughly the box `[-1, 1]`. Methods may be absent if not requested or not installed.

### comparison_corpora.json

```jsonc
[
  {
    "label":        "<string>",     // human-readable
    "kind":         "<self | category | researcher | query>",
    "query":        "<string or null>",
    "n_abstracts":  <int>,
    "total_tokens": <int>,
    "fingerprint":  { ... same shape as paper fingerprint ... },
    "top_keywords": [ { "term": "<string>", "tf": <int> } ],
    "top_bigrams":  [ { "phrase": "<string>", "n":  <int> } ]
  }
]
```

The first entry has `kind: "self"` and represents the user's own corpus aggregated. Subsequent entries are external baselines.

## Versioning

Every JSON file should embed the `corpus-lens` version that produced it. (Roadmap item: not yet in v0.1.0.) For now, include the version in your own pipeline metadata if you're publishing artefacts.

## Stability guarantees

`corpus-lens` v0.x: schemas may evolve. Field additions are non-breaking. Field renames or removals are breaking. Pin to a minor version.

v1.x onwards: schemas are stable within a major version. Field additions are non-breaking; renames or removals are breaking and require a major bump.

## Vocabulary conventions

Some fields use free-form strings. To keep dashboards comparable across users, the following conventions are encouraged but not enforced:

### `maturity` (suggested values)

`draft`, `working`, `preprint`, `published`, `archived`

### `programme` (suggested format)

`<short label>` &mdash; one to three lowercase tokens, no slashes, no `/` separators. The dashboard treats the first whitespace-delimited token as the programme key for grouping. Long programme names are fine but use spaces, not slashes.

### Tags (suggested format)

Lowercase, hyphen-separated multi-word tags. Example: `stochastic-resonance`, `transfer-operator`, `not-yet-validated`. Comma-separated in YAML frontmatter, list-of-strings in JSON.

### Dates

Always ISO 8601: `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM:SSZ`. The dashboard rounds to month / quarter / year as needed.

## Reproducibility

`corpus-lens analyze` is deterministic given the same input. UMAP and PaCMAP are seeded (`random_state=42`) but can drift across library versions; pin `umap-learn` and `pacmap` if you need bit-identical embeddings.

## What `corpus-lens` does *not* standardise

- Bibliographic metadata (use [`citeverify`](https://research.abhishek-shivakumar.com/citeverify/) for citation verification)
- Author identity / disambiguation
- Code dependencies / artefact archival
- Peer review / editorial process

If those matter for your use, layer them on top.
