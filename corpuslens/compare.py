"""External comparison: fetch sample abstracts from arxiv and apply the same
fingerprint so a user can position their corpus against published baselines.

CLI: `corpus-lens compare <output_dir> --against arxiv:cs.LG --against author:Friston`
"""
import json
import re
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from . import analyze


USER_AGENT_DEFAULT = "corpus-lens/0.1.0 (+https://github.com/corpus-lens)"
ARXIV_API = "http://export.arxiv.org/api/query"


def _parse_arxiv_xml(xml):
    out = []
    for block in re.findall(r"<entry>[\s\S]*?</entry>", xml):
        sm = re.search(r"<summary>\s*([\s\S]*?)\s*</summary>", block)
        if sm:
            s = re.sub(r"\s+", " ", sm.group(1)).strip()
            if len(s) > 100:
                out.append(s)
    return out


def fetch_arxiv(query, max_results=40, user_agent=USER_AGENT_DEFAULT,
                delay=4.0):
    """Pull abstracts via arxiv Atom API. Returns list of abstract strings."""
    params = {
        "search_query": query,
        "max_results": str(max_results),
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    if "+AND+" in query:
        encoded = (f"max_results={params['max_results']}"
                   f"&sortBy={params['sortBy']}&sortOrder={params['sortOrder']}"
                   f"&search_query={query}")
        url = f"{ARXIV_API}?{encoded}"
    else:
        url = f"{ARXIV_API}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with urllib.request.urlopen(req, timeout=30) as r:
        xml = r.read().decode("utf-8", errors="replace")
    time.sleep(delay)
    return _parse_arxiv_xml(xml)


def aggregate(abstracts, lexicons=None, stopwords=None):
    joined = "\n\n".join(abstracts)
    toks = analyze.tokenize(joined, stopwords=stopwords)
    fp = analyze.fingerprint(joined, toks, lexicons=lexicons)
    tf = Counter(toks).most_common(20)
    bg = Counter(analyze.bigrams(toks, stopwords=stopwords)).most_common(15)
    return {
        "n_abstracts":  len(abstracts),
        "total_tokens": fp["tokens"],
        "fingerprint":  fp,
        "top_keywords": [{"term": t, "tf": n} for t, n in tf],
        "top_bigrams":  [{"phrase": p, "n": n} for p, n in bg],
    }


def run(against_specs, mailto=None, max_results=40,
        lexicons=None, stopwords=None, our_analysis=None):
    """Fetch a list of comparison sources and aggregate each.

    `against_specs` is a list of strings like:
      "arxiv:cs.LG"            -- arxiv category
      "arxiv-author:Friston"   -- arxiv author search
      "arxiv-query:cat:math.PR+AND+abs:Markov"   -- raw arxiv query

    If `our_analysis` is passed (an analyze.run() result), it is included as
    the first source so the dashboard can plot the user's corpus alongside.
    """
    ua = USER_AGENT_DEFAULT
    if mailto:
        ua = f"corpus-lens/0.1.0 (mailto:{mailto})"

    results = []
    if our_analysis:
        # Aggregate over our corpus
        from collections import Counter as C
        from .analyze import DEFAULT_LEXICONS
        lex = lexicons or DEFAULT_LEXICONS
        total_count = C()
        total_tokens = 0
        for sid, p in our_analysis["papers"].items():
            fp = p["fingerprint"]
            total_tokens += fp["tokens"]
            for k in lex:
                total_count[k] += fp.get(f"{k}_count", 0)
        our_fp = {"tokens": total_tokens,
                  **{f"{k}_per_1k": round(c / max(total_tokens, 1) * 1000, 2)
                     for k, c in total_count.items()},
                  **{f"{k}_count": c for k, c in total_count.items()}}
        results.append({
            "label": "Our corpus", "kind": "self", "query": None,
            "n_abstracts": our_analysis["summary"]["n_papers"],
            "total_tokens": our_analysis["summary"]["n_tokens"],
            "fingerprint": our_fp, "top_keywords": [], "top_bigrams": [],
        })

    for spec in against_specs:
        if spec.startswith("arxiv:"):
            cat = spec[6:]
            query = f"cat:{cat}"
            label = f"arxiv {cat}"
            kind = "category"
        elif spec.startswith("arxiv-author:"):
            name = spec[len("arxiv-author:"):]
            query = f"au:{name}"
            label = name
            kind = "researcher"
        elif spec.startswith("arxiv-query:"):
            query = spec[len("arxiv-query:"):]
            label = f"arxiv [{query[:30]}]"
            kind = "query"
        else:
            print(f"Skipping unsupported spec: {spec}")
            continue
        try:
            abstracts = fetch_arxiv(query, max_results=max_results, user_agent=ua)
        except Exception as e:
            print(f"Error fetching {spec}: {e}")
            continue
        if not abstracts:
            continue
        agg = aggregate(abstracts, lexicons=lexicons, stopwords=stopwords)
        results.append({"label": label, "kind": kind, "query": query, **agg})

    return results
