"""Minimal example: programmatic use of corpus-lens on a hand-built corpus.

Run: python examples/quickstart.py
"""
from corpuslens import analyze, embed, dashboard
from pathlib import Path

# 1. Build items by hand. Each must have id and text; everything else is
#    optional but enriches the dashboard.
items = [
    {
        "id":        "essay-1",
        "title":     "The Geometry of Robust Spectra",
        "date":      "2026-01-15",
        "programme": "spectral theory",
        "maturity":  "preprint",
        "tags":      ["koopman", "transfer-operator"],
        "text":      "We study the dominant invariant subspace under bounded "
                     "perturbations of transfer operators. Theorem 1 establishes "
                     "Holder continuity of the spectrum under L1 perturbations...",
    },
    {
        "id":        "essay-2",
        "title":     "Empirical Robustness Probes",
        "date":      "2026-02-20",
        "programme": "spectral theory",
        "maturity":  "preprint",
        "tags":      ["empirical", "validation"],
        "text":      "We measure spectral concentration on three benchmark "
                     "dynamical systems. Across all three datasets the dominant "
                     "subspace survives admissible perturbations...",
    },
    {
        "id":        "essay-3",
        "title":     "Notes on Reflexivity After Displacement",
        "date":      "2026-03-10",
        "programme": "philosophy",
        "maturity":  "draft",
        "tags":      ["reflexivity", "displacement"],
        "text":      "Post-displacement reflexivity is a structural response, "
                     "not a pathology. The displaced agent maintains a parallel "
                     "track that compares inferred local grammar against the "
                     "inherited one, exhaustingly, productively...",
    },
]

out = Path("./.lens-quickstart")
out.mkdir(exist_ok=True)

# 2. Run the analysis
result = analyze.run(items)
print(f"Analyzed {result['summary']['n_papers']} items, "
      f"{result['summary']['vocab_size']} vocab terms.")

# 3. Save the canonical artefacts (the dashboard expects these names)
import json
(out / "corpus_analysis.json").write_text(json.dumps({
    "summary": result["summary"], "papers": result["papers"]
}, indent=2, ensure_ascii=False))
(out / "corpus_similarity.json").write_text(json.dumps(result["similarity"], indent=2, ensure_ascii=False))
(out / "corpus_keyword_index.json").write_text(json.dumps(result["keyword_index"], indent=2, ensure_ascii=False))

# 4. Compute 2D embeddings
try:
    emb = embed.run(result)
    (out / "corpus_embedding.json").write_text(json.dumps(emb, indent=2, ensure_ascii=False))
    print(f"Embedded with: {[k for k in emb if k in ('pca', 'umap', 'pacmap')]}")
except ImportError as e:
    print(f"Skipping embeddings ({e}). Install: pip install corpus-lens[embed]")

# 5. Build the dashboard
target = dashboard.build(out, title="Quickstart Corpus")
print(f"Dashboard: {target}")
print(f"\nServe with: python -m http.server -d {out} 8765")
print(f"Then open:  http://127.0.0.1:8765/dashboard.html")
