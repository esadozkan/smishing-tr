"""Temel model: mesajdaki kelimelere ve harf gruplarına bakan basit, hızlı bir sınıflandırıcı.

Hangi kelimenin kararı etkilediğini de gösterebilir."""
from __future__ import annotations

import re
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from . import config as C
from .io import read_jsonl
from .normalize import tr_lower

LABELS = ["normal", "smishing"]
MODEL_PATH = C.MODELS / "baseline.joblib"
_TOKEN = re.compile(r"<[A-Z]+>|[a-zçğıöşü0-9]+")


def _prep(text: str) -> str:
    return tr_lower(text)


def _tokenize(text: str) -> list[str]:
    # <URL>, <TELEFON> gibi etiketler küçük harfe çevrilip bozulmasın diye korunur
    return _TOKEN.findall(text.replace("<url>", "<URL>").replace("<telefon>", "<TELEFON>")
                          .replace("<iban>", "<IBAN>").replace("<ad>", "<AD>")
                          .replace("<eposta>", "<EPOSTA>").replace("<tckn>", "<TCKN>"))


def build_model(seed: int = C.SEED) -> Pipeline:
    feats = FeatureUnion([
        ("word", TfidfVectorizer(preprocessor=_prep, tokenizer=_tokenize, token_pattern=None,
                                 ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
        ("char", TfidfVectorizer(preprocessor=_prep, analyzer="char_wb", ngram_range=(2, 5),
                                 min_df=2, sublinear_tf=True, max_features=60000)),
    ])
    clf = LogisticRegression(class_weight="balanced", max_iter=2000, random_state=seed)
    return Pipeline([("feats", feats), ("clf", clf)])


def load_split(name: str) -> tuple[list[str], np.ndarray, list[dict]]:
    rows = list(read_jsonl(C.PROCESSED / f"{name}.jsonl"))
    return [r["text"] for r in rows], np.array([LABELS.index(r["label"]) for r in rows]), rows


def train(path: Path = MODEL_PATH) -> Pipeline:
    X, y, _ = load_split("train")
    model = build_model().fit(X, y)
    model.threshold_ = tune_threshold(model)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)
    return model


def tune_threshold(model: Pipeline, beta: float = 1.5) -> float:
    """Model "yüzde kaçtan sonra dolandırıcılık desin?" sorusunun cevabını seçer.

    Dolandırıcılığı kaçırmamak, yanlış alarmdan daha önemli sayılır."""
    from sklearn.metrics import fbeta_score

    p = C.PROCESSED / "val.jsonl"
    if not p.exists():
        return 0.5
    Xv, yv, _ = load_split("val")
    proba = model.predict_proba(Xv)[:, 1]
    grid = np.arange(0.2, 0.71, 0.02)
    scores = [fbeta_score(yv, (proba >= t).astype(int), beta=beta, zero_division=0) for t in grid]
    return float(round(grid[int(np.argmax(scores))], 2))


def load(path: Path = MODEL_PATH) -> Pipeline:
    return joblib.load(path)


def explain(model: Pipeline, text: str, top_k: int = 8) -> list[tuple[str, float]]:
    """Mesajdaki hangi kelimenin kararı ne kadar etkilediğini döndürür."""
    word_vec: TfidfVectorizer = model.named_steps["feats"].transformer_list[0][1]
    coefs = model.named_steps["clf"].coef_[0][: len(word_vec.vocabulary_)]
    x = word_vec.transform([text]).toarray()[0]
    contrib = x * coefs
    vocab = np.array(word_vec.get_feature_names_out())
    nz = np.nonzero(contrib)[0]
    order = nz[np.argsort(-np.abs(contrib[nz]))][:top_k]
    return [(str(vocab[i]), float(contrib[i])) for i in order]


def predict(model: Pipeline, text: str, threshold: float | None = None) -> dict:
    from .anonymize import anonymize

    clean = anonymize(text)
    p = float(model.predict_proba([clean])[0][1])
    threshold = threshold if threshold is not None else getattr(model, "threshold_", 0.5)
    return {"label": "smishing" if p >= threshold else "normal", "smishing_prob": round(p, 4),
            "explanation": explain(model, clean)}
