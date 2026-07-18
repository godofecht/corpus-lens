"""Command-line interface for corpus-lens.

Usage:
    corpus-lens prepare    -- inspect input + write a starter manifest
    corpus-lens analyze    -- run the full analysis pipeline
    corpus-lens embed      -- compute UMAP/PaCMAP/PCA 2D embeddings
    corpus-lens compare    -- fetch comparison baselines via arxiv
    corpus-lens dashboard  -- build a self-contained HTML dashboard
    corpus-lens serve      -- start a local HTTP server for the dashboard

Each subcommand is self-contained and idempotent. See per-subcommand
`--help`.
"""
import argparse
import json
import sys
from pathlib import Path

from . import extract, analyze, embed as embed_mod, compare as compare_mod, dashboard


def _save(out_path, obj):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_prepare(args):
    """Discover input + emit a starter manifest the user can edit."""
    src = Path(args.input)
    if not src.exists():
        print(f"Input path does not exist: {src}", file=sys.stderr); sys.exit(1)
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    items = extract.from_directory(src, recursive=not args.no_recursive)
    # Strip the heavy `text` field from the manifest -- users edit metadata,
    # not bodies. The analyze step re-extracts text from source.
    manifest_items = [{k: v for k, v in it.items() if k != "text"} for it in items]
    manifest = {
        "_about": "Edit this manifest to override extracted titles, dates, "
                  "programmes, etc. Re-run `corpus-lens analyze` to pick up.",
        "source_root": str(src.resolve()),
        "items": manifest_items,
    }
    p = _save(out_dir / "manifest.json", manifest)
    print(f"Discovered {len(items)} items.")
    print(f"Manifest: {p}")
    print(f"\nEdit the manifest to refine metadata, then:")
    print(f"  corpus-lens analyze {args.input} --output {args.output}")


def cmd_analyze(args):
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.manifest:
        items = extract.from_manifest(args.manifest)
        # Items in manifest may not have text bodies -- re-extract if a
        # `metadata.source_path` field is present.
        for it in items:
            if "text" not in it or not it["text"]:
                src = it.get("metadata", {}).get("source_path")
                if src:
                    p = Path(src)
                    if not p.is_absolute() and args.input:
                        p = Path(args.input) / p
                    if p.exists():
                        rough = extract.from_directory(p.parent, recursive=False)
                        for r in rough:
                            if r["id"].endswith(it["id"].split("/")[-1]):
                                it["text"] = r["text"]; break
    elif args.input:
        items = extract.from_directory(args.input, recursive=not args.no_recursive)
    else:
        print("Pass --input <dir> or --manifest <path>", file=sys.stderr); sys.exit(2)

    print(f"Loaded {len(items)} items.")
    result = analyze.run(items)
    _save(out_dir / "corpus_analysis.json", {
        "summary": result["summary"], "papers": result["papers"],
    })
    _save(out_dir / "corpus_keyword_index.json", result["keyword_index"])
    _save(out_dir / "corpus_similarity.json", result["similarity"])
    print(f"  {result['summary']['n_papers']} papers analyzed")
    print(f"  vocab: {result['summary']['vocab_size']} terms, "
          f"{result['summary']['n_tokens']:,} tokens")
    print(f"\nWrote analysis to {out_dir}.")
    print(f"Next: corpus-lens embed --output {out_dir}")


def cmd_embed(args):
    out_dir = Path(args.output)
    analysis = _load(out_dir / "corpus_analysis.json")
    result = embed_mod.run(analysis, methods=args.methods or ("pcamap_safe",))
    _save(out_dir / "corpus_embedding.json", result)
    avail = [k for k in result if k in ("pacmap", "umap", "pca")]
    print(f"Wrote embeddings: {avail}")
    print(f"  default method: {result.get('method_default')}")


def cmd_compare(args):
    out_dir = Path(args.output)
    analysis = _load(out_dir / "corpus_analysis.json")
    results = compare_mod.run(
        args.against, mailto=args.mailto,
        max_results=args.max_results, our_analysis=analysis,
    )
    _save(out_dir / "comparison_corpora.json", results)
    print(f"Wrote {len(results)} comparison sources to comparison_corpora.json")
    for r in results:
        fp = r["fingerprint"]
        print(f"  {r['label']:40s} n={r['n_abstracts']:4d}  "
              f"hedge={fp.get('hedging_per_1k',0):5.2f} "
              f"assert={fp.get('assertion_per_1k',0):5.2f} "
              f"theo={fp.get('theoretical_per_1k',0):5.2f}")


def cmd_dashboard(args):
    out_dir = Path(args.output)
    target = dashboard.build(out_dir, title=args.title, brand=args.brand)
    print(f"Dashboard built: {target}")
    if args.serve:
        dashboard.serve(out_dir, port=args.port, open_browser=not args.no_browser)
    else:
        print(f"To view: corpus-lens serve --output {out_dir}")


def cmd_serve(args):
    dashboard.serve(args.output, port=args.port, open_browser=not args.no_browser)


def main():
    p = argparse.ArgumentParser(prog="corpus-lens", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    pp = sub.add_parser("prepare", help="Inspect input + emit a starter manifest.")
    pp.add_argument("input")
    pp.add_argument("--output", default=".corpus-lens",
                    help="Output directory (default ./.corpus-lens/).")
    pp.add_argument("--no-recursive", action="store_true")
    pp.set_defaults(func=cmd_prepare)

    pa = sub.add_parser("analyze", help="Run the analysis pipeline.")
    pa.add_argument("input", nargs="?", help="Input directory (or pass --manifest).")
    pa.add_argument("--manifest", help="Path to a manifest.json (overrides --input metadata).")
    pa.add_argument("--output", default=".corpus-lens")
    pa.add_argument("--no-recursive", action="store_true")
    pa.set_defaults(func=cmd_analyze)

    pe = sub.add_parser("embed", help="Compute 2D embeddings (UMAP/PaCMAP/PCA).")
    pe.add_argument("--output", default=".corpus-lens")
    pe.add_argument("--methods", nargs="*",
                    help="Subset of {pca, umap, pacmap}. Defaults to all installed.")
    pe.set_defaults(func=cmd_embed)

    pc = sub.add_parser("compare", help="Fetch external comparison baselines.")
    pc.add_argument("--against", action="append", default=[],
                    help="arxiv:cs.LG | arxiv-author:Friston | arxiv-query:<raw>. "
                         "Pass multiple times to add several baselines.")
    pc.add_argument("--mailto", help="Optional contact email for arxiv polite-pool UA.")
    pc.add_argument("--max-results", type=int, default=40)
    pc.add_argument("--output", default=".corpus-lens")
    pc.set_defaults(func=cmd_compare)

    pd = sub.add_parser("dashboard", help="Build the self-contained HTML dashboard.")
    pd.add_argument("--output", default=".corpus-lens")
    pd.add_argument("--title", default="My Corpus")
    pd.add_argument("--brand", default="research")
    pd.add_argument("--serve", action="store_true")
    pd.add_argument("--port", type=int, default=8765)
    pd.add_argument("--no-browser", action="store_true")
    pd.set_defaults(func=cmd_dashboard)

    ps = sub.add_parser("serve", help="Start a local HTTP server for the dashboard.")
    ps.add_argument("--output", default=".corpus-lens")
    ps.add_argument("--port", type=int, default=8765)
    ps.add_argument("--no-browser", action="store_true")
    ps.set_defaults(func=cmd_serve)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
