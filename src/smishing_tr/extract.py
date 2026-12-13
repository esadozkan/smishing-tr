"""Şikayet metninden asıl SMS cümlesini ayıklar.

Kural: ayıklanamıyorsa None döner; örnek uydurulmaz.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .anonymize import URL_RE
from .normalize import tr_lower

QUOTE_RE = re.compile(r"[\"“”„«»]([^\"“”„«»]{20,600})[\"“”„«»]|'([^']{20,600})'")

# "şu mesaj geldi: ...", "sms içeriği: ..." gibi giriş kalıpları
INTRO_RE = re.compile(
    r"(?:mesaj(?:ı|i|da)?|sms(?:'?[iı]|'?de)?|ileti(?:si)?|içeri[ğg]i|yaz[ıi]yordu|yaz[ıi]yor|şöyle(?:ydi)?)"
    r"\s*(?:geldi|gönderildi|attılar|atıldı|şu şekilde|aşağıdaki gibi|şöyle)?\s*[:\-–]\s*(.{20,600})",
    re.IGNORECASE | re.DOTALL,
)

SMS_HINTS = [
    "tıkla", "tikla", "link", "kargo", "gönderiniz", "gonderiniz", "adres", "teslim",
    "e-devlet", "edevlet", "ödeme", "odeme", "borcunuz", "ceza", "icra", "hesabınız",
    "hesabiniz", "kartınız", "kartiniz", "puan", "hediye", "kazandınız", "kazandiniz",
    "iade", "vergi", "gümrük", "gumruk", "ptt", "doğrula", "dogrula", "güncelle",
    "guncelle", "askıya", "bloke", "son gün", "acil", "tl", "sayın", "sayin",
    "değerli müşterimiz", "degerli musterimiz", "kod", "şifre", "sifre", "sn.", "soruşturma",
    "tebligat", "dosya", "irtibat", "mağduriyet yaşamamak", "süre", "son gün", "hesabınıza",
    "tarafınıza", "adınıza", "başvuru", "aktif", "tanımlanmıştır", "kazandı",
]

# Alıntının hemen etrafında "bu bir SMS'ti" diyen kalıplar
CONTEXT_RE = re.compile(
    r"(sms|mesaj|ileti|içerikli|iceriklı|şeklinde|seklinde|yazan|diye|geldi|aldım|aldim|gönderil)",
    re.IGNORECASE,
)

# Şikayet yazarının kendi cümlesi olduğunu gösteren işaretler (SMS değil)
COMPLAINT_HINTS = ["şikayet", "dolandırıcı", "dolandirici", "rica ediyorum", "istiyorum", "lütfen gereğinin"]


@dataclass
class Candidate:
    text: str
    score: float
    method: str


def _score(text: str) -> float:
    low = tr_lower(text)
    s = 0.0
    if URL_RE.search(text):
        s += 2.0
    s += sum(0.5 for h in SMS_HINTS if h in low)
    s -= sum(1.0 for h in COMPLAINT_HINTS if h in low)
    n = len(text)
    if n < 30:
        s -= 1.0
    if n > 400:
        s -= 1.0
    return s


def _clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip(" .,;:\"'“”")
    # giriş kalıbında sonraki cümleye taşmayı kes: SMS genelde ilk satır / ilk "Bu mesaj" öncesi
    text = re.split(r"\s(?:Bu mesaj|bu mesaj|Bu sms|bu sms|Mesajdaki|Linke tıkla(?:dım|yınca))", text)[0]
    return text.strip(" .,;:")


def candidates(complaint: str) -> list[Candidate]:
    out: list[Candidate] = []
    for m in QUOTE_RE.finditer(complaint):
        t = _clean(m.group(1) or m.group(2))
        around = complaint[max(0, m.start() - 80):m.start()] + complaint[m.end():m.end() + 80]
        ctx = 1.5 if CONTEXT_RE.search(around) else 0.0
        out.append(Candidate(t, _score(t) + 1.0 + ctx, "quote"))
    for m in INTRO_RE.finditer(complaint):
        t = _clean(m.group(1).split("\n")[0])
        out.append(Candidate(t, _score(t) + 0.5, "intro"))
    for line in complaint.splitlines():
        if URL_RE.search(line) and 20 <= len(line) <= 400:
            t = _clean(line)
            out.append(Candidate(t, _score(t), "url_line"))
    return out


def extract_sms(complaint: str, min_score: float = 2.5) -> Candidate | None:
    cands = [c for c in candidates(complaint) if len(c.text) >= 20]
    if not cands:
        return None
    best = max(cands, key=lambda c: c.score)
    return best if best.score >= min_score else None
