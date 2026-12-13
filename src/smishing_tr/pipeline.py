"""Uçtan uca veri hattı: topla -> ayıkla -> temizle/anonimleştir -> birleştir -> böl."""
from __future__ import annotations

import json
import logging
import random
from collections import Counter
from dataclasses import asdict

import numpy as np
from sklearn.model_selection import GroupShuffleSplit

from . import config as C
from .anonymize import anonymize, pii_leaks, url_features
from .categorize import categorize
from .dedup import drop_exact_duplicates, near_duplicate_groups
from .extract import extract_sms
from .io import read_jsonl, write_jsonl
from .normalize import normalize, tr_lower
from .sources import templates

log = logging.getLogger(__name__)

RAW_DOCS = C.RAW / "sikayetvar_docs.jsonl"
EXTRACTED = C.INTERIM / "smishing_extracted.jsonl"

# Şikayet sahibinin mesajı sahte/dolandırıcı bulduğunu gösteren işaretler.
# Bunlar yoksa (ör. gerçek bir doğrulama kodundan şikayet) örnek smishing sayılmaz.
FRAUD_HINTS = ["sahte", "dolandır", "oltalama", "phishing", "şüpheli", "gerçek değil", "asılsız",
               "yanıltıcı", "ilgisi yok", "ilgisi olmadığı", "kandır", "tuzak", "siber", "suç duyurusu",
               "dikkat edin", "tıklamayın", "linke tıkla", "bilgilerimi gir"]


def scrape(max_pages: int = 20, delay: float = 3.0) -> int:
    from .scrapers.sikayetvar import SikayetvarSource

    src = SikayetvarSource(C.RAW / "sikayetvar_html", max_pages=max_pages, delay=delay)
    n = write_jsonl(RAW_DOCS, (asdict(d) for d in src.iter_docs()))
    log.info("%d şikayet kaydedildi -> %s", n, RAW_DOCS)
    return n


def extract() -> int:
    if not RAW_DOCS.exists():
        log.warning("Ham veri yok (%s). Önce `python run.py scrape` çalıştır.", RAW_DOCS)
        return 0
    rows, total = [], 0
    for doc in read_jsonl(RAW_DOCS):
        total += 1
        low = tr_lower(doc.get("title", "") + " " + doc["body"])
        if not any(h in low for h in FRAUD_HINTS):
            continue
        cand = extract_sms(doc["body"])
        if cand is None:
            continue  # ayıklanamayan örnek elenir, uydurulmaz
        rows.append({"text": cand.text, "label": "smishing", "source": "sikayetvar",
                     "method": cand.method, "score": round(cand.score, 2)})
    write_jsonl(EXTRACTED, rows)
    log.info("%d şikayetten %d SMS ayıklandı (%.0f%%)", total, len(rows), 100 * len(rows) / max(total, 1))
    return len(rows)


def _load_external() -> list[dict]:
    from .sources.external import load_ham_csv

    rows = []
    for p in sorted(C.EXTERNAL.glob("*.csv")):
        try:
            got = load_ham_csv(p)
            log.info("%s: %d normal SMS", p.name, len(got))
            rows += got
        except Exception as e:  # noqa: BLE001
            log.warning("%s okunamadı: %s", p.name, e)
    return rows


def _finalize(r: dict) -> dict | None:
    text = normalize(anonymize(r["text"]), lower=False)
    if len(text) < 15:
        return None
    out = {"text": text, "label": r["label"], "source": r["source"]}
    out.update(url_features(r["text"]))
    out["category"] = categorize(text) if r["label"] == "smishing" else "normal"
    out["lang"] = "tr"
    return out


def build(min_per_class: int = 600, max_synthetic_ratio: float = 0.5, seed: int = C.SEED) -> dict:
    smish = list(read_jsonl(EXTRACTED)) if EXTRACTED.exists() else []
    normal = _load_external()

    # Eksik kalan kısım şablonla tamamlanır; ama sınıf başına sentetik oran sınırlı tutulur.
    def fill(real: list[dict], label: str) -> int:
        need = max(0, min_per_class - len(real))
        cap = int(max_synthetic_ratio / (1 - max_synthetic_ratio) * len(real)) if real else min_per_class
        return min(need, cap) if real else need

    n_norm_syn, n_smi_syn = fill(normal, "normal"), fill(smish, "smishing")
    syn = templates.generate(n_norm_syn, n_smi_syn, seed=seed)

    rows = [x for x in (_finalize(r) for r in smish + normal + syn) if x]
    rows = drop_exact_duplicates(rows)

    # sınıf dengesi: büyük sınıfı küçük sınıfın 1.5 katına indir
    rnd = random.Random(seed)
    by = {lab: [r for r in rows if r["label"] == lab] for lab in ("smishing", "normal")}
    lim = int(1.5 * min(len(v) for v in by.values())) if all(by.values()) else None
    if lim:
        for lab, v in by.items():
            rnd.shuffle(v)
            by[lab] = v[:lim]
    rows = by["smishing"] + by["normal"]

    groups = near_duplicate_groups([r["text"] for r in rows])
    idx = np.arange(len(rows))
    gss = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=seed)
    tr, rest = next(gss.split(idx, groups=groups))
    gss2 = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=seed)
    va_i, te_i = next(gss2.split(rest, groups=groups[rest]))
    splits = {"train": tr, "val": rest[va_i], "test": rest[te_i]}

    stats: dict = {"total": len(rows)}
    for name, ids in splits.items():
        part = [rows[i] for i in ids]
        write_jsonl(C.PROCESSED / f"{name}.jsonl", part)
        stats[name] = dict(Counter(r["label"] for r in part))
    stats["by_source"] = dict(Counter(f'{r["label"]}/{r["source"].split(":")[0]}' for r in rows))
    stats["smishing_categories"] = dict(Counter(r["category"] for r in rows if r["label"] == "smishing"))
    stats["synthetic_ratio"] = round(sum(r["source"] == "sentetik" for r in rows) / max(len(rows), 1), 3)
    (C.PROCESSED / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    # elle kontrol için rastgele örneklem (etiket hata oranı dataset card'a yazılır)
    review = [r for r in rows if r["source"] != "sentetik"]
    rnd.shuffle(review)
    write_jsonl(C.INTERIM / "manual_review_sample.jsonl",
                ({**r, "dogru_mu": None} for r in review[:100]))
    log.info("Veri seti hazır: %s", json.dumps(stats, ensure_ascii=False))
    return stats


def pii_check() -> int:
    bad = 0
    for name in ("train", "val", "test"):
        p = C.PROCESSED / f"{name}.jsonl"
        if not p.exists():
            continue
        for i, r in enumerate(read_jsonl(p)):
            leaks = pii_leaks(r["text"])
            if leaks:
                bad += 1
                log.warning("PII şüphesi %s:%d %s -> %s", name, i, leaks, r["text"][:80])
    log.info("PII taraması: %d şüpheli satır", bad)
    return bad
