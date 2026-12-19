"""Aynı ya da çok benzer mesajları bulur."""
from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors


def near_duplicate_groups(texts: list[str], threshold: float = 0.85) -> np.ndarray:
    """Birbirine çok benzeyen mesajlara aynı grup numarasını verir.

    Veri bölünürken aynı gruptakiler hep aynı tarafa düşer. Böylece model testte,
    eğitimde gördüğü mesajın neredeyse aynısıyla sınanmaz (yoksa skor şişiyor).
    """
    n = len(texts)
    if n == 0:
        return np.array([], dtype=int)
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1)
    X = vec.fit_transform(texts)
    k = min(10, n)
    nn = NearestNeighbors(n_neighbors=k, metric="cosine").fit(X)
    dist, idx = nn.kneighbors(X)

    parent = list(range(n))

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i in range(n):
        for d, j in zip(dist[i], idx[i]):
            if j != i and 1 - d >= threshold:
                ra, rb = find(i), find(int(j))
                if ra != rb:
                    parent[ra] = rb
    roots = [find(i) for i in range(n)]
    _, groups = np.unique(roots, return_inverse=True)
    return groups


def drop_exact_duplicates(records: list[dict], key: str = "text") -> list[dict]:
    seen: set[str] = set()
    out = []
    for r in records:
        k = r[key].strip().lower()
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out
