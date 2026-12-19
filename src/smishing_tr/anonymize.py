"""Mesajlardaki kişisel bilgileri gizler: telefon, IBAN, TC kimlik no, e-posta, isim, link.

Sıra önemli: link ve e-postaların içinde de rakam olabildiği için önce onlar, sonra IBAN, TC no ve telefon gizlenir.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

URL_RE = re.compile(
    r"(?:(?:https?://|www\.)[^\s<>\"']+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|info|xyz|top|site|online|link|live|club|shop|icu|vip|me|co|io|ly|gl|tk|ml|ga|cf|gq|tr|com\.tr|gov\.tr)(?:/[^\s<>\"']*)?)",
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
IBAN_RE = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.IGNORECASE)
TCKN_RE = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
PHONE_RE = re.compile(
    r"(?<![\w<])(?:\+?90[\s-]?)?\(?0?[2-5]\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)"
    r"|(?<![\w<])(?:0?850|0?444)[\s-]?\d{1,3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)"
)
# Şikayetvar'ın yıldızladığı numaralar: "0546********65", "0 54*********91"
MASKED_PHONE_RE = re.compile(r"(?<![\w<])(?:\+?90\s?)?0?\s?\d{1,4}\s?\*{3,}[\d\s*]*\d")
# Yıldızlanmış isimler: "Ahmet Y***", "B*****", "h* B*"
MASKED_NAME_RE = re.compile(r"\b(?:[A-Za-zÇĞİÖŞÜçğıöşü]+\s)?[A-Za-zÇĞİÖŞÜçğıöşü]\*+(?:\s[A-Za-zÇĞİÖŞÜçğıöşü]\*+)*")

# "Sayın Ahmet Yılmaz", "Sn. AYŞE K." gibi hitaplardan sonra gelen isimler
NAME_RE = re.compile(
    r"\b(Sayın|Sayin|Sn\.?|Değerli|Degerli|Merhaba|Sevgili)\s+"
    r"((?:[A-ZÇĞİÖŞÜ][a-zçğıöşüA-ZÇĞİÖŞÜ]+\.?\s?){1,3})"
)

SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "shorturl.at", "rb.gy",
    "is.gd", "ow.ly", "t.ly", "tiny.cc", "s.id", "rebrand.ly", "bitly.com",
}


def _is_valid_tckn(s: str) -> bool:
    d = [int(c) for c in s]
    if len(d) != 11 or d[0] == 0:
        return False
    if ((sum(d[0:9:2]) * 7 - sum(d[1:8:2])) % 10) != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


def url_domain(url: str) -> str:
    u = url if url.lower().startswith(("http://", "https://")) else "http://" + url
    try:
        host = (urlparse(u).hostname or "").lower()
    except ValueError:  # düzgün olmayan link (ör. "[link]")
        return ""
    return host[4:] if host.startswith("www.") else host


def find_urls(text: str) -> list[str]:
    return [m.group(0).rstrip(".,;:!?)") for m in URL_RE.finditer(text)]


def anonymize(text: str) -> str:
    text = EMAIL_RE.sub("<EPOSTA>", text)
    text = URL_RE.sub("<URL>", text)
    text = IBAN_RE.sub("<IBAN>", text)
    text = TCKN_RE.sub(lambda m: "<TCKN>" if _is_valid_tckn(m.group(0)) else m.group(0), text)
    text = MASKED_PHONE_RE.sub("<TELEFON>", text)
    text = PHONE_RE.sub("<TELEFON>", text)
    text = MASKED_NAME_RE.sub("<AD>", text)
    text = NAME_RE.sub(lambda m: f"{m.group(1)} <AD> ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def url_features(text: str) -> dict:
    urls = find_urls(text)
    domains = [url_domain(u) for u in urls]
    return {
        "has_url": bool(urls),
        "has_short_url": any(d in SHORTENERS for d in domains),
    }


# Yayınlamadan önce son kontrol: gizlenmemiş kişisel bilgi kaldı mı?
_LEAK_CHECKS = {
    "telefon": PHONE_RE,
    "iban": IBAN_RE,
    "eposta": EMAIL_RE,
}


def pii_leaks(text: str) -> list[str]:
    found = [k for k, rx in _LEAK_CHECKS.items() if rx.search(text)]
    if any(_is_valid_tckn(m.group(0)) for m in TCKN_RE.finditer(text)):
        found.append("tckn")
    return found
