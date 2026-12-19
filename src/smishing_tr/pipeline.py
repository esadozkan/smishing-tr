"""Veri setinin baştan sona hazırlanışı: indir, SMS'i çıkar, temizle, kişisel bilgileri gizle, böl."""
from __future__ import annotations

import hashlib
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
DECISIONS = C.DATA / "review" / "decisions.json"

# Şikayetçinin mesajı sahte bulduğunu açıkça gösteren kelimeler.
FRAUD_HINTS = ["sahte sms", "sahte mesaj", "sahte link", "dolandır", "oltalama", "phishing",
               "kimlik avı", "taklit", "taklid", "gerçek olmayan", "korkut", "hukuk bürosu",
               "avukatlık bürosu", "arabulucu", "gerçek değil", "asılsız", "ilgisi yok", "ilgisi olmadığı",
               "kandır", "tuzak", "suç duyurusu", "tıklamayın", "bilgilerimi gir", "şüpheli sms",
               "şüpheli mesaj", "şüpheli link", "sahte site", "sahte hukuk", "sahte icra", "sahte e-devlet"]
# Bunlardan biri bile geçiyorsa mesaj "normal" sayılmaz (emin olunamayanlar atılır).
WEAK_FRAUD_HINTS = FRAUD_HINTS + ["sahte", "şüpheli", "izinsiz", "tanımadığım", "bilmediğim numara"]


# Tamamı SMS dolandırıcılığı olan sayfalar (diğer dolandırıcılık sayfalarında telefon, site, ilan dolandırıcılığı da var)
SMS_SCAM_SEEDS = {"/dava-icra-sms-dolandiriciligi", "/sahte-sms", "/sahte-mesaj", "/sahte-kargo", "/sahte-e-devlet",
                  "/sahte-link", "/dolandirici/mesaj", "/dolandirici/link", "/kargo-sms-dolandiriciligi",
                  "/kripto-para-sms-dolandiriciligi"}

NOT_SMISHING_TITLE = ["sahte teslimat", "sahte kayıt", "sahte dağıtım", "sahte evde yok", "sahte bildirim",
                      "sahte ürün", "sahte teslim", "sahte şube", "sahte adres"]

SMS_WORDS = ["sms", "mesaj", "ileti", "kısa mesaj"]


def _doc_label(doc: dict) -> str | None:
    """Şikayetteki SMS dolandırıcılık mı, firmanın kendi gerçek mesajı mı, yoksa belli değil mi, ona karar verir."""
    low = tr_lower(doc.get("title", "") + " " + doc["body"])
    meta = doc.get("meta", {})
    if not any(w in low for w in SMS_WORDS):
        return None  # SMS'ten bahsetmiyor (ör. sahte site, telefon araması)
    seed = meta.get("seed") or ""
    title = tr_lower(doc.get("title", ""))
    if meta.get("scam_page") and seed in SMS_SCAM_SEEDS:
        return "smishing"
    if meta.get("scam_page"):
        # genel dolandırıcılık sayfası: sadece başlıkta SMS/mesaj geçiyorsa al
        return "smishing" if any(w in title for w in ("sms", "mesaj", "link")) else None
    # Firma sayfalarında "dolandırıcı" kelimesi çoğu zaman firmaya kızgınlıktan yazılır;
    # bu yüzden dolandırıcılık kararı sadece BAŞLIĞA bakılarak verilir.
    if any(h in title for h in FRAUD_HINTS) and not any(h in title for h in NOT_SMISHING_TITLE):
        return "smishing"
    if any(h in low for h in FRAUD_HINTS):
        return None  # yazıda şüphe var ama başlıkta yok: emin değiliz, atla
    if not any(h in low for h in WEAK_FRAUD_HINTS):
        return "normal"  # firmanın kendi gerçek SMS'i (ör. "adreste bulunamadınız" bildirimi)
    return None


def scrape(max_pages: int = 30, delay: float = 2.5, offline: bool = False) -> int:
    """Şikayetvar'dan şikayetleri indirir. offline=True ise internete çıkmaz, daha önce indirilenleri kullanır."""
    from .scrapers.sikayetvar import SikayetvarSource

    src = SikayetvarSource(C.RAW / "sikayetvar_html", max_pages=max_pages, delay=delay, offline=offline)
    n = write_jsonl(RAW_DOCS if not offline else RAW_DOCS.with_name("sikayetvar_docs_cache.jsonl"),
                    (asdict(d) for d in src.iter_docs()))
    log.info("%d şikayet kaydedildi -> %s", n, RAW_DOCS)
    return n


def extract() -> int:
    cache_docs = RAW_DOCS.with_name("sikayetvar_docs_cache.jsonl")
    src_docs = RAW_DOCS
    if cache_docs.exists() and (not RAW_DOCS.exists() or cache_docs.stat().st_size > RAW_DOCS.stat().st_size):
        src_docs = cache_docs  # indirme hâlâ sürüyorsa hangisi daha doluysa onu kullan
    if not src_docs.exists():
        log.warning("Ham veri yok (%s). Önce `python run.py scrape` çalıştır.", RAW_DOCS)
        return 0
    rows, total = [], 0
    for doc in read_jsonl(src_docs):
        total += 1
        label = _doc_label(doc)
        if label is None:
            continue
        cand = extract_sms(doc["body"], require_context=True, sms_context=(label == "smishing"))
        if cand is None:
            continue  # SMS bulunamadıysa bu şikayet atlanır
        rows.append({"text": cand.text, "label": label, "source": "sikayetvar",
                     "method": cand.method, "score": round(cand.score, 2)})
    write_jsonl(EXTRACTED, rows)
    from collections import Counter as _C
    log.info("%d şikayetten %d SMS ayıklandı (%.0f%%): %s", total, len(rows),
             100 * len(rows) / max(total, 1), dict(_C(r["label"] for r in rows)))
    return len(rows)


def _h(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:12]


def _apply_review(rows: list[dict]) -> tuple[list[dict], dict]:
    """Tek tek yapılan kontrolün sonucunu uygular: SMS olmayanları atar, yanlış etiketlileri düzeltir."""
    if not DECISIONS.exists():
        return rows, {}
    d = json.loads(DECISIONS.read_text(encoding="utf-8"))
    drop, flip = set(d.get("drop", [])), set(d.get("flip", []))
    out, n_drop, n_flip = [], 0, 0
    for r in rows:
        keys = {_h(r["text"]), _h(normalize(anonymize(r["text"]), lower=False))}
        if keys & drop:
            n_drop += 1
            continue
        if keys & flip:
            r = {**r, "label": "normal" if r["label"] == "smishing" else "smishing", "flipped": True}
            n_flip += 1
        out.append(r)
    log.info("Kontrol kararları: %d satır atıldı, %d etiket düzeltildi", n_drop, n_flip)
    return out, {"reviewed": d.get("reviewed"), "dropped": n_drop, "flipped": n_flip}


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


def build(min_per_class: int = 600, max_synthetic_ratio: float = 0.5, synthetic_per_class: int = 300,
          seed: int = C.SEED) -> dict:
    scraped = list(read_jsonl(EXTRACTED)) if EXTRACTED.exists() else []
    scraped, review_info = _apply_review(scraped)
    smish = [r for r in scraped if r["label"] == "smishing"]
    normal = [r for r in scraped if r["label"] == "normal"] + _load_external()

    # Gerçek veri azsa şablon mesajlarla tamamlanır, ama şablonların oranı sınırlı tutulur.
    def fill(real: list[dict], label: str) -> int:
        need = max(0, min_per_class - len(real))
        cap = int(max_synthetic_ratio / (1 - max_synthetic_ratio) * len(real)) if real else min_per_class
        return min(need, cap) if real else need

    n_norm_syn, n_smi_syn = fill(normal, "normal"), fill(smish, "smishing")
    # Gerçek veride az bulunan türler (doğrulama kodu, linkli kargo/banka mesajları) için biraz şablon eklenir.
    # Bunlar "sentetik" diye işaretlenir; sonuçlarda sadece gerçek mesajlardaki başarı da ayrıca gösterilir.
    n_norm_syn = max(n_norm_syn, synthetic_per_class)
    n_smi_syn = max(n_smi_syn, synthetic_per_class)
    syn = templates.generate(n_norm_syn, n_smi_syn, seed=seed)

    rows = [x for x in (_finalize(r) for r in smish + normal + syn) if x]
    rows = drop_exact_duplicates(rows)

    # iki sınıf arasında fark çok olmasın: büyük olan, küçüğün en fazla 1,5 katı olsun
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
    if review_info:
        stats["manual_review"] = review_info
    stats["synthetic_ratio"] = round(sum(r["source"] == "sentetik" for r in rows) / max(len(rows), 1), 3)
    (C.PROCESSED / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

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
