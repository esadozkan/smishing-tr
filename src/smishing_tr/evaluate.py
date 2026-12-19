"""Modelin başarısını ölçer: ne kadarını doğru yakaladı, nerede yanıldı, hangi mesajları kaçırdı."""
from __future__ import annotations

import json

import numpy as np
from sklearn.metrics import classification_report, confusion_matrix

from . import config as C
from .model import LABELS, load, load_split


def _report(y, pred) -> dict:
    rep = classification_report(y, pred, labels=[0, 1], target_names=LABELS, output_dict=True, zero_division=0)
    cm = confusion_matrix(y, pred, labels=[0, 1]).tolist()
    return {"report": rep, "confusion_matrix": cm, "n": int(len(y))}


def evaluate(model=None, split: str = "test", name: str = "baseline") -> dict:
    model = model or load()
    X, y, rows = load_split(split)
    proba = model.predict_proba(X)[:, 1]
    thr = getattr(model, "threshold_", 0.5)
    pred = (proba >= thr).astype(int)
    out = {"model": name, "split": split, "threshold": thr, "all": _report(y, pred)}

    real = np.array([r["source"] != "sentetik" for r in rows])
    if real.any() and len(set(y[real])) > 1:
        out["real_only"] = _report(y[real], pred[real])

    errors = [{"text": rows[i]["text"], "gold": LABELS[y[i]], "pred": LABELS[pred[i]],
               "prob": round(float(proba[i]), 3), "source": rows[i]["source"]}
              for i in np.nonzero(pred != y)[0]]
    C.REPORTS.mkdir(parents=True, exist_ok=True)
    (C.REPORTS / f"metrics_{name}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(C.REPORTS / f"errors_{name}.md", "w", encoding="utf-8") as f:
        f.write(f"# Hata analizi ({name}, {split})\n\n| gerçek | tahmin | olasılık | kaynak | metin |\n|---|---|---|---|---|\n")
        for e in errors[:50]:
            t = e["text"].replace("|", "/")
            f.write(f"| {e['gold']} | {e['pred']} | {e['prob']} | {e['source']} | {t} |\n")
    _save_cm(out["all"]["confusion_matrix"], name)
    return out


def _save_cm(cm, name: str) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, ax = plt.subplots(figsize=(3.6, 3.2))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1], LABELS)
    ax.set_yticks([0, 1], LABELS)
    ax.set_xlabel("Tahmin")
    ax.set_ylabel("Gerçek")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, cm[i][j], ha="center", va="center", color="black")
    ax.set_title(name)
    fig.tight_layout()
    fig.savefig(C.REPORTS / f"confusion_{name}.png", dpi=150)
    plt.close(fig)


def summary_table(names: list[str] = ("baseline", "berturk")) -> str:
    lines = ["| Model | Smishing P | Smishing R | Smishing F1 | Normal F1 | Gerçek-veri F1 |", "|---|---|---|---|---|---|"]
    for n in names:
        p = C.REPORTS / f"metrics_{n}.json"
        if not p.exists():
            continue
        m = json.loads(p.read_text(encoding="utf-8"))
        s = m["all"]["report"]["smishing"]
        nf = m["all"]["report"]["normal"]["f1-score"]
        rf = m.get("real_only", {}).get("report", {}).get("smishing", {}).get("f1-score")
        lines.append(f"| {n} | {s['precision']:.3f} | {s['recall']:.3f} | {s['f1-score']:.3f} | {nf:.3f} | "
                     f"{'-' if rf is None else f'{rf:.3f}'} |")
    return "\n".join(lines)
