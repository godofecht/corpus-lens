"""corpus-lens: drop-in TF-IDF + rhetorical-fingerprint + embedding analysis
for any research corpus.

Public API:
    from corpuslens import analyze, embed, compare, extract, dashboard

CLI:
    corpus-lens prepare <input>
    corpus-lens analyze <input> --output <out>
    corpus-lens dashboard <out> --serve
    corpus-lens compare <out> --against arxiv:cs.LG
"""
__version__ = "0.1.0"

from . import analyze, embed, extract, dashboard, compare  # noqa: F401
