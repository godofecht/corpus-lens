"""Tests for the analysis primitives.

These are the functions whose output ends up in the dashboard and in the
similarity graph, so their behaviour needs to be pinned down. Everything here
is a pure function of its inputs: no network, no filesystem, no config.
"""
import math

from corpuslens.analyze import (
    bigrams,
    fingerprint,
    keyword_index,
    similarity,
    tfidf,
    tokenize,
)


class TestTokenize:
    def test_lowercases(self):
        assert tokenize("Transformer ATTENTION") == ["transformer", "attention"]

    def test_drops_stopwords(self):
        toks = tokenize("the model and the data")
        assert "the" not in toks and "and" not in toks

    def test_drops_short_tokens(self):
        # Tokens of 3 characters or fewer carry little signal and dominate counts.
        assert all(len(t) > 2 for t in tokenize("a an if of the model"))

    def test_keeps_hyphenated_and_apostrophes(self):
        assert "state-of-the-art" in tokenize("state-of-the-art results")

    def test_bare_numbers_are_not_tokens(self):
        assert tokenize("we ran 42 experiments") == ["ran", "experiments"]

    def test_custom_stopwords_override_default(self):
        assert tokenize("model data", stopwords={"model"}) == ["data"]

    def test_empty_text(self):
        assert tokenize("") == []


class TestBigrams:
    def test_adjacent_pairs(self):
        assert bigrams(["neural", "network", "training"]) == [
            "neural network",
            "network training",
        ]

    def test_single_token_yields_nothing(self):
        assert bigrams(["alone"]) == []

    def test_empty(self):
        assert bigrams([]) == []

    def test_stopword_pairs_dropped(self):
        assert bigrams(["the", "model"], stopwords={"the"}) == []


class TestFingerprint:
    def test_rates_are_per_thousand_tokens(self):
        toks = ["may"] + ["filler"] * 999          # 1 hedging term in 1000 tokens
        fp = fingerprint("may " + "filler " * 999, toks)
        assert fp["tokens"] == 1000
        assert fp["hedging_count"] == 1
        assert fp["hedging_per_1k"] == 1.0

    def test_empty_token_list_does_not_divide_by_zero(self):
        fp = fingerprint("", [])
        assert fp["tokens"] == 1          # clamped to avoid ZeroDivisionError
        assert fp["hedging_count"] == 0

    def test_quantitative_density_counts_numbers(self):
        fp = fingerprint("we saw 40% and 12ms and 3.5db", ["a", "b"])
        assert fp["quant_per_1k"] > 0

    def test_custom_lexicon_replaces_default(self):
        fp = fingerprint("banana", ["banana"], lexicons={"fruit": {"banana"}})
        assert fp["fruit_count"] == 1
        assert "hedging_count" not in fp

    def test_every_lexicon_yields_a_count_and_a_rate(self):
        fp = fingerprint("text", ["text"])
        for key in [k for k in fp if k.endswith("_count")]:
            assert key.replace("_count", "_per_1k") in fp


class TestTfidf:
    def test_term_common_to_all_docs_scores_below_a_distinctive_one(self):
        docs = {
            "a": ["shared", "alpha", "alpha"],
            "b": ["shared", "beta"],
            "c": ["shared", "gamma"],
        }
        out, df = tfidf(docs)
        terms = {k["term"]: k["tfidf"] for k in out["a"]}
        assert terms["alpha"] > terms["shared"]
        assert df["shared"] == 3

    def test_document_frequency_counts_documents_not_occurrences(self):
        # "x" appears three times but in a single document.
        _, df = tfidf({"a": ["x", "x", "x"], "b": ["y"]})
        assert df["x"] == 1

    def test_empty_document_yields_empty_list(self):
        out, _ = tfidf({"a": [], "b": ["term"]})
        assert out["a"] == []

    def test_top_n_is_respected(self):
        out, _ = tfidf({"a": [f"t{i}" for i in range(50)]}, top_n=5)
        assert len(out["a"]) == 5

    def test_results_are_sorted_descending(self):
        out, _ = tfidf({"a": ["x"] * 5 + ["y"] * 2 + ["z"], "b": ["q"]})
        scores = [k["tfidf"] for k in out["a"]]
        assert scores == sorted(scores, reverse=True)


class TestKeywordIndex:
    def test_inverts_documents_to_terms(self):
        idx = keyword_index({"a": ["neural"], "b": ["neural", "neural"]})
        assert {e["slug"] for e in idx["neural"]} == {"a", "b"}

    def test_entries_sorted_by_term_frequency(self):
        idx = keyword_index({"a": ["x"], "b": ["x", "x", "x"]})
        assert [e["slug"] for e in idx["x"]] == ["b", "a"]

    def test_top_n_limits_vocabulary(self):
        docs = {"a": [f"term{i}" for i in range(100)] + ["common"] * 50}
        assert len(keyword_index(docs, top_n=3)) <= 3

    def test_empty_corpus(self):
        assert keyword_index({}) == {}


class TestSimilarity:
    def _kw(self, **terms):
        return [{"term": t, "tfidf": v} for t, v in terms.items()]

    def test_identical_documents_score_near_one(self):
        kws = {"a": self._kw(x=1.0, y=1.0), "b": self._kw(x=1.0, y=1.0)}
        assert similarity(kws)["a"][0]["score"] > 0.99

    def test_disjoint_documents_score_zero(self):
        kws = {"a": self._kw(x=1.0), "b": self._kw(y=1.0)}
        assert similarity(kws)["a"][0]["score"] == 0.0

    def test_a_document_is_never_its_own_neighbour(self):
        kws = {"a": self._kw(x=1.0), "b": self._kw(x=1.0)}
        assert all(n["slug"] != "a" for n in similarity(kws)["a"])

    def test_top_k_is_respected(self):
        kws = {s: self._kw(x=1.0) for s in "abcdef"}
        assert len(similarity(kws, top_k=2)["a"]) == 2

    def test_neighbours_sorted_descending(self):
        kws = {
            "a": self._kw(x=1.0, y=1.0),
            "b": self._kw(x=1.0, y=1.0),   # identical to a
            "c": self._kw(x=1.0),          # partial overlap
            "d": self._kw(z=1.0),          # disjoint
        }
        scores = [n["score"] for n in similarity(kws)["a"]]
        assert scores == sorted(scores, reverse=True)

    def test_single_document_has_no_neighbours(self):
        assert similarity({"a": self._kw(x=1.0)})["a"] == []

    def test_symmetric(self):
        kws = {"a": self._kw(x=1.0, y=0.5), "b": self._kw(x=0.5, y=1.0)}
        s = similarity(kws)
        assert math.isclose(s["a"][0]["score"], s["b"][0]["score"], abs_tol=0.002)

    def test_empty_keyword_list_does_not_crash(self):
        # A document with no keywords still has to appear in the graph.
        s = similarity({"a": [], "b": self._kw(x=1.0)})
        assert s["a"][0]["score"] == 0.0
