# Interpretation guide: reading the dashboard

How to read each tab and what to act on.

## Per-paper view

Pick any paper from the list on the left. The detail panel shows:

- **Top keywords (TF-IDF)** &mdash; the 20 most distinctive terms in this paper relative to the rest of the corpus. Use these to answer "what is this paper actually about?" If a paper's top keyword is something boilerplate (`paper`, `study`, `analysis`), your stoplist needs extending.
- **Distinctive keywords** (used by &le; 3 papers in the whole corpus) &mdash; the terms that *only* this paper and a handful of others share. These are your distinctive intellectual fingerprint. A paper with many distinctive keywords is doing something nobody else in the corpus is doing.
- **Top bigrams** &mdash; two-word phrases by raw frequency. Often more informative than single words.
- **Rhetorical fingerprint** &mdash; six densities per 1k tokens. Read in pairs:
  - High `hedging` + low `assertion`: open, exploratory, "I think" register
  - Low `hedging` + high `assertion`: declarative, "I claim" register
  - High `empirical` + low `theoretical`: data-driven
  - Low `empirical` + high `theoretical`: derivation-driven
  - High `critical`: a polemical or refutational paper
  - High `quantitative`: numbers-dense, often experimental or simulation work
- **Most similar papers** &mdash; cosine on the top-30 TF-IDF vectors. The papers that share your vocabulary, not necessarily your conclusions.

## Map (UMAP / PaCMAP / PCA)

Each paper is a 2D point obtained by nonlinear dimensionality reduction on its top-30 TF-IDF vector. Distance in the map approximates distance in keyword space.

What to look for:
- **Tight clusters of one programme colour** &mdash; the editorial decomposition matches the vocabulary structure. Your programmes are real, not just labels.
- **A programme colour scattered across the map** &mdash; the label is a meta-programme that touches many vocabularies. Often happens for "philosophy", "methodology", "synthesis" papers.
- **Papers from different programmes adjacent** &mdash; bridges. The two papers' vocabularies overlap; one might be a synthesis or a cross-application.
- **A paper alone in empty space** &mdash; intellectually orphaned within the corpus. Either it's the leading edge of a new programme or it doesn't belong.

PaCMAP vs UMAP: PaCMAP preserves global structure (so clusters that are far apart in concept-space stay far apart on the map); UMAP biases toward local structure (so within-cluster neighbours are more accurate). PCA is the linear baseline &mdash; useful as a sanity check, often shows fewer clean clusters.

## Network

Force-directed graph. Each paper is a node; an edge connects two papers when one is in the other's top-K most-similar list (above a cosine threshold).

Reading the graph:
- **Hub nodes** (many edges) &mdash; central papers that share vocabulary with many others. Often programme-spanning theorems or surveys.
- **Bridge edges** between two visually separate clusters &mdash; the paper at one end has unusual cross-programme connections. Worth opening.
- **Disconnected nodes** &mdash; no top-K neighbour above the threshold. Either an outlier or the threshold is too high.
- **Triangles** (three mutually-similar papers) &mdash; tight conceptual neighbourhoods; the three often share a sub-programme.

Increase `top-k similar` to densify the graph; raise the `min similarity` threshold to remove weak edges.

## Timeline

Lane chart. Horizontal axis: date. Vertical lanes: programmes. Marker size: token count.

Reading the timeline:
- **A burst of dots in one lane** &mdash; an active programme. The width of the burst is the duration; the number is the productivity.
- **An empty lane for months** &mdash; either a paused programme or a programme you only label retrospectively.
- **A run of small dots followed by a large one** &mdash; the programme moved from notes/working-papers to a synthesis.
- **Lanes that fire in sequence** &mdash; the programmes have a dependency: each finished before the next started.

Switch `size by` to `hedging density` or `theoretical density` to see whether your rhetorical posture shifts over time.

## Heatmap (programme &times; rhetorical dimension)

Each cell is the mean density of one rhetorical marker within one programme. Colour intensity is the cell value relative to the column maximum.

What to look at:
- **A column with one dark cell** &mdash; the programme that uniquely owns that dimension. ("All the hedging happens in Philosophy"; "All the empirical density happens in the experimental programme".)
- **A row with several dark cells** &mdash; a programme that's uniformly intense across multiple rhetorical dimensions. Usually a synthesis programme.
- **A row that's uniformly pale** &mdash; a programme that's quiet across all markers. Often a programme of short notes whose token counts are below the threshold for the markers to register.

The "distinctive vocabulary fingerprint" panel below the heatmap shows the top 8 distinctive terms per programme &mdash; these are the words that would route a new paper into that programme.

## Plots

- **Fingerprint scatter** &mdash; pick X and Y axes from the six dimensions, see all papers in that 2D space. Toggle the comparison overlay to see where each external baseline would fall.
- **Length histogram** &mdash; distribution of token counts. A long right tail is normal; a bimodal distribution suggests your corpus mixes two distinct paper sizes (notes vs. preprints) and might benefit from being analysed separately.
- **Programme bars** &mdash; mean of any rhetorical dimension per programme. Sorted descending. Quick way to ask "which programme is most theoretical?"

## Compare

Side-by-side with external baselines. Use this to answer:

- **"How does my corpus compare to the field as a whole?"** Look at the arxiv category bars (`arxiv:cs.LG`, `arxiv:math.PR`, etc.).
- **"How does my writing compare to a specific researcher I admire?"** Add `--against arxiv-author:NAME` to your compare run.
- **"Am I more theoretical than the field?"** Look at the theoretical-density column.

A note on calibration: the comparison fingerprints are computed on arxiv abstracts (typically 100-300 tokens each). Your corpus is presumably full-text papers (thousands of tokens). Absolute densities are roughly comparable, but the variance is higher on the short abstracts. Treat the comparison as ordinal, not exact.

## Search by term

Type any term; see every paper that uses it, sorted by raw frequency. Useful for:
- "Where did I first introduce this concept?" (filter by date, then look at the earliest hit)
- "Have I used this term consistently across papers?" (look at the tf distribution; a term that's used heavily in one paper and lightly in others is your one-off; a term that's distributed evenly is your stable vocabulary)
- "What did I really mean by X?" (open the papers and read the contexts)

If a term has no exact match, the tool offers substring-related terms as suggestions.

## Leaderboard

Sort all papers by any metric. Use this when you want a list, not a chart:

- Sort by tokens descending &mdash; find your longest papers
- Sort by hedging density &mdash; find your most cautious
- Sort by quantitative density &mdash; find the most numbers-heavy

Click any paper to jump to the per-paper view.

## Acting on what you see

The dashboard surfaces patterns. What you do with them depends on what you're trying to learn. A few common moves:

| Pattern | What it might mean | What to do |
|---|---|---|
| Programme colours scattered across the map | The programme label is loose | Sub-divide into sub-programmes |
| One paper alone in empty space | Intellectual outlier | Read it carefully &mdash; is it leading-edge or off-corpus? |
| A programme uniformly low on every fingerprint dimension | Short notes, not papers | Re-prepare with a length filter, or split off the notes |
| Bridge edges between two programmes | Real interconnection | Write a synthesis paper that names the bridge |
| Comparison shows higher hedging than the field | Cautious posture | Decide if that's deliberate or if it's tic |
| Timeline burst followed by silence | Programme paused | Decide whether to resume or to formally close |

The dashboard doesn't tell you what to do. It shows you what's there. The decisions are yours.
