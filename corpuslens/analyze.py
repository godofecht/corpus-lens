"""Core corpus analysis: TF-IDF keywords, bigrams, rhetorical fingerprints,
similarity, inverted index.

Stdlib-only. Returns plain dicts/lists; no I/O.

Usage:
    from corpuslens import analyze, extract
    items = extract.from_directory("./my_papers")
    result = analyze.run(items)
    # result has: papers, summary, keyword_index, similarity
"""
import math
import re
from collections import Counter, defaultdict


# Default English content-word stoplist. Override via `extra_stopwords`.
DEFAULT_STOPWORDS = set("""
the a an of and in on for with to as by from at is are be this that these those
via into through it its we us our you your they their he she his her them
i my me have has had been was were do does did will would should could may
might can must about after again against all am any because before but
each few further here how if itself just more most no nor not now off
once only or other own same so some such t than then there too under
until up very what when where which while who whom why with within without
also yet thus hence therefore however moreover although though indeed
between among across over per among less more two three first second next
following used use using uses one two three four five six seven eight nine ten
fig figure figures table tables eq equation equations section sec ch chap chapter
e g ie eg cf p pp vol no et al inc ltd
am pm ad bc cent
""".split())


DEFAULT_LEXICONS = {
    "hedging":     {"may", "might", "could", "perhaps", "possibly", "presumably",
                    "plausibly", "suggests", "suggest", "appears", "appear",
                    "seems", "seem", "likely", "probably", "conjecture",
                    "conjectured", "hypothesise", "hypothesized", "hypothesise",
                    "speculative", "tentative", "approximate", "approximately",
                    "roughly", "broadly", "loosely", "potential", "potentially"},
    "assertion":   {"proves", "proved", "shows", "show", "showed", "shown",
                    "establish", "establishes", "established", "demonstrates",
                    "demonstrate", "demonstrated", "confirms", "confirmed",
                    "verifies", "verified", "clearly", "definitively",
                    "certainly", "always", "exactly", "precisely", "rigorously"},
    "empirical":   {"experiment", "experiments", "experimental", "dataset",
                    "datasets", "data", "result", "results", "measure",
                    "measured", "measurement", "measurements", "observe",
                    "observed", "observation", "observations", "sample",
                    "samples", "baseline", "baselines", "benchmark",
                    "benchmarks", "evaluate", "evaluated", "evaluation",
                    "subject", "subjects", "trial", "trials", "test",
                    "testing", "validation", "validated"},
    "theoretical": {"theorem", "theorems", "lemma", "lemmas", "proposition",
                    "propositions", "proof", "proofs", "axiom", "axioms",
                    "corollary", "corollaries", "definition", "definitions",
                    "abstract", "abstraction", "formal", "formally",
                    "formalism", "formalisation", "formalization"},
    "critical":    {"refutes", "refuted", "contradicts", "contradicted",
                    "fails", "failed", "fail", "mistaken", "incorrect",
                    "false", "problematic", "naive", "naively", "wrong",
                    "flawed", "broken", "breaks", "untenable", "spurious",
                    "hallucinated", "hallucinates"},
}


QUANT_RE = re.compile(r"\b\d+(?:\.\d+)?(?:%|ms|hz|khz|mhz|db|hz|s|m|cm|mm|km|kg|g)?\b")
NUM_ONLY = re.compile(r"^\d+(\.\d+)?$")
TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9'\-]+")


def tokenize(text, stopwords=None):
    sw = stopwords if stopwords is not None else DEFAULT_STOPWORDS
    return [t.lower() for t in TOKEN_RE.findall(text)
            if t.lower() not in sw and len(t) > 2 and not NUM_ONLY.match(t)]


def bigrams(tokens, stopwords=None):
    sw = stopwords if stopwords is not None else DEFAULT_STOPWORDS
    return [f"{a} {b}" for a, b in zip(tokens, tokens[1:])
            if a not in sw and b not in sw]


def fingerprint(text, tokens, lexicons=None):
    lex = lexicons or DEFAULT_LEXICONS
    n = max(1, len(tokens))
    text_lower = text.lower()
    fp = {}
    for k, terms in lex.items():
        count = sum(1 for t in tokens if t in terms)
        fp[f"{k}_per_1k"] = round(count / n * 1000, 2)
        fp[f"{k}_count"] = count
    fp["quant_per_1k"] = round(len(QUANT_RE.findall(text_lower)) / n * 1000, 2)
    fp["tokens"] = n
    return fp


def tfidf(per_paper_tokens, top_n=30):
    n_docs = len(per_paper_tokens)
    df = Counter()
    for toks in per_paper_tokens.values():
        for t in set(toks):
            df[t] += 1
    idf = {t: math.log((n_docs + 1) / (df[t] + 1)) + 1 for t in df}
    out = {}
    for slug, toks in per_paper_tokens.items():
        if not toks:
            out[slug] = []; continue
        tf = Counter(toks)
        scores = {t: c * idf[t] for t, c in tf.items()}
        top = sorted(scores.items(), key=lambda kv: -kv[1])[:top_n]
        out[slug] = [{"term": t, "tfidf": round(s, 3),
                      "tf": tf[t], "df": df[t]} for t, s in top]
    return out, df


def keyword_index(per_paper_tokens, top_n=2000):
    all_terms = Counter()
    for toks in per_paper_tokens.values():
        all_terms.update(toks)
    keep = {t for t, _ in all_terms.most_common(top_n)}
    inv = defaultdict(list)
    for slug, toks in per_paper_tokens.items():
        tf = Counter(toks)
        for t, c in tf.items():
            if t in keep:
                inv[t].append({"slug": slug, "tf": c})
    return {t: sorted(L, key=lambda x: -x["tf"]) for t, L in inv.items()}


def similarity(per_paper_keywords, top_k=5):
    vecs = {slug: {kw["term"]: kw["tfidf"] for kw in kws}
            for slug, kws in per_paper_keywords.items()}
    norms = {s: math.sqrt(sum(v ** 2 for v in vec.values()) + 1e-9)
             for s, vec in vecs.items()}
    out = {}
    slugs = list(vecs)
    for a in slugs:
        scores = []
        for b in slugs:
            if a == b: continue
            va, vb = vecs[a], vecs[b]
            if len(va) > len(vb): va, vb = vb, va
            dot = sum(v * vb.get(t, 0) for t, v in va.items())
            scores.append({"slug": b, "score": round(dot / (norms[a] * norms[b]), 3)})
        scores.sort(key=lambda x: -x["score"])
        out[a] = scores[:top_k]
    return out


def run(items, top_keywords=30, top_index=2000, similarity_k=5,
        stopwords=None, lexicons=None):
    """Run the full analysis pipeline on a list of items from `extract`.

    Each item must have at least `id` and `text` keys. Other fields are
    passed through to the output for use in the dashboard.

    Returns:
        {
            "summary": {...corpus-level totals...},
            "papers": {id -> {meta, keywords, distinctive, bigrams, fingerprint}},
            "keyword_index": {term -> [{slug, tf}]},
            "similarity": {id -> [{slug, score}]},
        }
    """
    per_paper_tokens = {}
    per_paper_meta = {}
    per_paper_text = {}

    for it in items:
        if not it.get("text"):
            continue
        item_id = it["id"]
        toks = tokenize(it["text"], stopwords=stopwords)
        if not toks: continue
        per_paper_tokens[item_id] = toks
        per_paper_text[item_id] = it["text"]
        per_paper_meta[item_id] = {
            "title":     it.get("title", item_id),
            "programme": it.get("programme", ""),
            "maturity":  it.get("maturity", ""),
            "date_iso":  it.get("date", ""),
            "tags":      it.get("tags", []),
            "tokens":    len(toks),
            "chars":     len(it["text"]),
            "metadata":  it.get("metadata", {}),
        }

    kws, df = tfidf(per_paper_tokens, top_n=top_keywords)
    fps = {sid: fingerprint(per_paper_text[sid], toks, lexicons=lexicons)
           for sid, toks in per_paper_tokens.items()}
    bgs = {sid: [{"phrase": p, "n": c}
                 for p, c in Counter(bigrams(t, stopwords=stopwords)).most_common(10)]
           for sid, t in per_paper_tokens.items()}
    distinctive = {sid: [kw for kw in kws[sid] if kw["df"] <= 3][:10]
                   for sid in kws}
    inv = keyword_index(per_paper_tokens, top_n=top_index)
    sim = similarity(kws, top_k=similarity_k)

    return {
        "summary": {
            "n_papers":   len(per_paper_tokens),
            "n_tokens":   sum(len(t) for t in per_paper_tokens.values()),
            "vocab_size": len(df),
        },
        "papers": {
            sid: {
                "meta":         per_paper_meta[sid],
                "keywords":     kws[sid][:20],
                "distinctive":  distinctive[sid],
                "bigrams":      bgs[sid],
                "fingerprint":  fps[sid],
            }
            for sid in per_paper_tokens
        },
        "keyword_index": inv,
        "similarity":    sim,
    }
