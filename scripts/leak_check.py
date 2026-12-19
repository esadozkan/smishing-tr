"""Skor şişkin mi diye kontrol eder: test mesajları eğitimdekilere ne kadar benziyor,
benzemeyenlerde model ne kadar başarılı?"""
import json, sys
from pathlib import Path
import joblib, numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
rd = lambda n: [json.loads(l) for l in open(ROOT / "data/processed" / f"{n}.jsonl", encoding="utf-8")]
tr, te = rd("train"), rd("test")
te = [r for r in te if r["source"] != "sentetik"]
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True).fit([r["text"] for r in tr + te])
A, B = vec.transform([r["text"] for r in tr]), vec.transform([r["text"] for r in te])
sim = (B @ A.T).max(axis=1).toarray().ravel()
m = joblib.load(ROOT / "models/baseline.joblib")
p = m.predict_proba([r["text"] for r in te])[:, 1]
yhat = (p >= getattr(m, "threshold_", 0.5)).astype(int)
y = np.array([r["label"] == "smishing" for r in te]).astype(int)
def rep(name, mask):
    if mask.sum() == 0: return
    tp = int(((y == 1) & (yhat == 1) & mask).sum()); fp = int(((y == 0) & (yhat == 1) & mask).sum())
    fn = int(((y == 1) & (yhat == 0) & mask).sum())
    print(f"{name:28s} n={mask.sum():4d}  P={precision_score(y[mask], yhat[mask], zero_division=0):.3f}  "
          f"R={recall_score(y[mask], yhat[mask], zero_division=0):.3f}  F1={f1_score(y[mask], yhat[mask], zero_division=0):.3f}  (TP={tp} FP={fp} FN={fn})")
print("test-train en yakın benzerlik: medyan %.2f, >=0.9 oranı %.0f%%" % (np.median(sim), 100 * (sim >= 0.9).mean()))
rep("tüm gerçek test", np.ones(len(te), bool))
rep("benzerlik < 0.8", sim < 0.8)
rep("benzerlik < 0.6", sim < 0.6)
cat = np.array([r.get("category", "") for r in te])
rep("hukuk dışı (normal + diğer)", cat != "hukuk")
