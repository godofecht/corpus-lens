"""2D embeddings of the corpus via UMAP / PaCMAP / PCA.

Requires numpy + sklearn. UMAP and PaCMAP are optional; PCA always available.
"""
import math


def run(analysis_result, methods=("pcamap_safe",)):
    """Compute 2D embeddings on top-30 TF-IDF vectors.

    `methods` may include any of: "pca", "umap", "pacmap".
    Auto-detects which extras are installed; silently skips unavailable ones.

    Returns:
        {
            "config": {n_papers, vocab_size, feature_type},
            "papers": [{slug, title, programme, maturity, date, tokens}],
            "<method>": {slug -> {x, y}},
            "method_default": "<first available>",
        }
    """
    try:
        import numpy as np
    except ImportError:
        raise ImportError("corpus-lens embeddings require numpy + sklearn. "
                          "Install: pip install corpus-lens[embed]")
    try:
        from sklearn.decomposition import PCA
    except ImportError:
        raise ImportError("corpus-lens embeddings require sklearn. "
                          "Install: pip install corpus-lens[embed]")

    slugs = sorted(analysis_result["papers"].keys())
    vocab_set = set()
    for sid in slugs:
        for kw in analysis_result["papers"][sid]["keywords"][:30]:
            vocab_set.add(kw["term"])
    vocab = sorted(vocab_set)
    term_idx = {t: i for i, t in enumerate(vocab)}

    X = np.zeros((len(slugs), len(vocab)), dtype=np.float32)
    for i, sid in enumerate(slugs):
        for kw in analysis_result["papers"][sid]["keywords"][:30]:
            j = term_idx[kw["term"]]
            X[i, j] = kw["tfidf"]
    norms = np.linalg.norm(X, axis=1, keepdims=True)
    norms[norms == 0] = 1
    X = X / norms

    methods_in = methods if methods else ("pacmap", "umap", "pca")
    if "all" in methods_in:
        methods_in = ("pca", "umap", "pacmap")
    if "pcamap_safe" in methods_in:
        methods_in = ("pca", "umap", "pacmap")

    out = {
        "config": {
            "n_papers": len(slugs),
            "vocab_size": len(vocab),
            "feature_type": "tf-idf top-30 per paper, union vocabulary, L2 normalised",
        },
        "papers": [],
    }
    for sid in slugs:
        m = analysis_result["papers"][sid]["meta"]
        out["papers"].append({
            "slug": sid, "title": m["title"], "programme": m["programme"],
            "maturity": m["maturity"], "date": m["date_iso"],
            "tokens": m["tokens"],
        })

    embeddings = {}
    if "pca" in methods_in:
        pca = PCA(n_components=2, random_state=0)
        embeddings["pca"] = pca.fit_transform(X)
    if "umap" in methods_in:
        try:
            import umap
            reducer = umap.UMAP(n_neighbors=12, min_dist=0.18, n_components=2,
                                metric="cosine", random_state=42)
            embeddings["umap"] = reducer.fit_transform(X)
        except ImportError:
            pass
    if "pacmap" in methods_in:
        try:
            import pacmap
            reducer = pacmap.PaCMAP(n_components=2, n_neighbors=10,
                                    MN_ratio=0.6, FP_ratio=2.0,
                                    random_state=42, apply_pca=False)
            embeddings["pacmap"] = reducer.fit_transform(X, init="pca")
        except ImportError:
            pass

    def normalise(E):
        E = E.copy()
        E -= E.mean(axis=0)
        s = max(E.max() - E.min(), 1e-6)
        E /= s / 2
        return E.tolist()

    for method, E in embeddings.items():
        E_norm = normalise(E)
        out[method] = {sid: {"x": float(E_norm[i][0]), "y": float(E_norm[i][1])}
                       for i, sid in enumerate(slugs)}

    avail = [m for m in ("pacmap", "umap", "pca") if m in embeddings]
    out["method_default"] = avail[0] if avail else None
    return out
