"""Şikayet yazısının içinden, kişinin aldığı asıl SMS'i bulup çıkarır.

Bulamazsa boş döner; tahminle mesaj uydurmaz.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .anonymize import URL_RE
from .normalize import tr_lower

# Açılan ve kapanan tırnak eşleşmeli. Yoksa iki ayrı alıntının arasındaki şikayet yazısı da SMS sanılır.
QUOTE_RE = re.compile(
    r"“([^“”]{20,600})”|„([^„“”]{20,600})[“”]|«([^«»]{20,600})»|\"([^\"]{20,600})\"|(?<!\w)'([^']{20,600})'(?!\w)"
)
# Bu kelimelerle başlıyorsa SMS değil, şikayetçinin kendi cümlesidir
PROSE_START = re.compile(
    r"^(şeklinde|seklinde|içerikli|içeren|diye|denil|yazan|olarak|bilgisi|notu|gibi|ve |ama |ancak |fakat )",
    re.IGNORECASE,
)

# "şu mesaj geldi: ...", "sms içeriği: ..." gibi, arkasından SMS gelen kalıplar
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

SMS_CTX_RE = re.compile(r"(sms|mesaj|ileti|kısa mesaj)", re.IGNORECASE)

# Tırnağın hemen yanında "bu bir SMS'ti" anlamına gelen ifadeler
CONTEXT_RE = re.compile(
    r"(sms|mesaj|ileti|içerikli|iceriklı|şeklinde|seklinde|yazan|diye|geldi|aldım|aldim|gönderil)",
    re.IGNORECASE,
)

# Cümlenin şikayetçiye ait olduğunu (SMS olmadığını) gösteren işaretler
COMPLAINT_HINTS = ["şikayet", "dolandırıcı", "dolandirici", "rica ediyorum", "istiyorum", "lütfen gereğinin"]


# SMS'ler "aldım, aradım, gördüm" diye yazılmaz; böyle cümleler şikayetçinin anlatımıdır.
FIRST_PERSON = re.compile(
    r"\b\w+(?:dım|dim|dum|düm|tım|tim|tum|tüm|ttım|ttim|madım|medim|yorum|ıyorum|iyorum|uyorum|üyorum)\b"
    r"|\b(?:benim|bana|beni|tarafımca|siparişim|hesabım|kartım)\b",
    re.IGNORECASE,
)
NARRATIVE = re.compile(r"\b(?:tarihinde|üzerinden|şikayet|şikâyet|mağdur edil|yaşadım|fark ettim)\b", re.IGNORECASE)


def looks_like_sms(text: str) -> bool:
    return not FIRST_PERSON.search(text) and not NARRATIVE.search(text)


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
    # SMS bitince şikayetçinin yazısı başlar; oraya taşmadan kes
    text = re.split(r"\s(?:Bu mesaj|bu mesaj|Bu sms|bu sms|Mesajdaki|Linke tıkla(?:dım|yınca))", text)[0]
    return text.strip(" .,;:")


def candidates(complaint: str) -> list[Candidate]:
    out: list[Candidate] = []
    for m in QUOTE_RE.finditer(complaint):
        t = _clean(next(g for g in m.groups() if g))
        if PROSE_START.match(t):
            continue
        around = complaint[max(0, m.start() - 80):m.start()] + complaint[m.end():m.end() + 80]
        has_ctx = bool(CONTEXT_RE.search(around))
        method = ("quote_sms" if SMS_CTX_RE.search(around) else "quote_ctx") if has_ctx else "quote"
        out.append(Candidate(t, _score(t) + 1.0 + (1.5 if has_ctx else 0.0), method))
    for m in INTRO_RE.finditer(complaint):
        t = _clean(m.group(1).split("\n")[0])
        if PROSE_START.match(t):
            continue
        out.append(Candidate(t, _score(t) + 0.5, "intro"))
    for line in complaint.splitlines():
        if URL_RE.search(line) and 20 <= len(line) <= 400:
            t = _clean(line)
            out.append(Candidate(t, _score(t), "url_line"))
    return out


def extract_sms(complaint: str, min_score: float = 2.5, require_context: bool = False,
                sms_context: bool = False) -> Candidate | None:
    """En olası SMS adayını döndürür. require_context=True ise sadece yanında "şu SMS geldi" gibi bir ifade olan alıntılar kabul edilir."""
    cands = [c for c in candidates(complaint) if len(c.text) >= 20 and looks_like_sms(c.text)]
    if require_context:
        cands = [c for c in cands if c.method in ("quote_sms", "quote_ctx", "intro")]
    if sms_context:
        cands = [c for c in cands if c.method in ("quote_sms", "intro")]
    if not cands:
        return None
    best = max(cands, key=lambda c: c.score)
    return best if best.score >= min_score else None
