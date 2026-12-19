"""Başka bir yerden indirilmiş gerçek Türkçe SMS dosyalarını okur (normal örnek olarak).

Örnek: TurkishSMSCollection (Karasoy & Ballı). Dosyayı data/external/ klasörüne koyman yeterli.
O koleksiyondaki "spam" mesajlar çoğunlukla reklamdır, dolandırıcılık değildir;
bu yüzden SADECE normal mesajlar alınır.
"""
from __future__ import annotations

import csv
import io
from pathlib import Path

HAM_VALUES = {"2", "ham", "normal", "0"}  # dosyaya göre farklı yazılmış olabilir


def _sniff(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "cp1254", "iso-8859-9"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(f"{path} okunamadı")
    dialect = csv.Sniffer().sniff(text[:5000], delimiters=",;\t")
    return text, dialect.delimiter


def load_ham_csv(path: str | Path, text_col: str | None = None, label_col: str | None = None) -> list[dict]:
    path = Path(path)
    text, delim = _sniff(path)
    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    cols = reader.fieldnames or []
    text_col = text_col or next(c for c in cols if c.lower() in {"message", "mesaj", "text", "sms"})
    label_col = label_col or next(c for c in cols if c.lower() in {"group", "label", "etiket", "class"})
    rows = []
    for r in reader:
        if str(r.get(label_col, "")).strip().lower() in HAM_VALUES and r.get(text_col):
            rows.append({"text": r[text_col].strip(), "label": "normal", "source": f"external:{path.stem}"})
    return rows
