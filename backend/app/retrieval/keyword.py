"""BM25 keyword search.

BM25 scores a document by how many of the query's words it contains, giving
more weight to rare words ("WELCOME10") than common ones ("app"), and less
weight to very long documents. No model, no network, instant. It wins when the
user types an exact term: a ticket ID, a promo code, an error message.
It loses when the user's words differ from the evidence's ("elderly" vs "older").
"""

import re

from rank_bm25 import BM25Okapi

# Keep hyphenated codes together, so "T-0042" is one token, not "t" and "0042".
_TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# Common words that would match almost every item and drown out the useful ones.
# A short hand-made list is enough for BM25; it already down-weights common words.
STOPWORDS = frozenset(
    """a an and are as at be but by can do does did for from had has have how i if in into
    is it its me my no not of on or our so that the their them there they this to was we
    were what when where which who why will with you your about any get got than then""".split()
)


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS]


class KeywordIndex:
    """BM25 over a fixed list of texts. Rebuild it when the list changes."""

    def __init__(self, texts: list[str]):
        self.size = len(texts)
        tokenized = [tokenize(t) for t in texts]
        # BM25Okapi crashes on an empty corpus, so keep None and return nothing.
        self._bm25 = BM25Okapi(tokenized) if texts else None

    def search(self, query: str, k: int) -> list[tuple[int, float]]:
        """Return (index, score) pairs, best first. Items that share no word with the query are left out."""
        terms = tokenize(query)
        if self._bm25 is None or not terms:
            return []
        scores = self._bm25.get_scores(terms)
        ranked = sorted(range(self.size), key=lambda i: -scores[i])
        # A score of 0 means no query word appears, so it isn't a match at all.
        return [(i, float(scores[i])) for i in ranked[:k] if scores[i] > 0]
