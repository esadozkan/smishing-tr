"""Dolandırıcılık mesajının konusunu bulur (hukuk, kargo, banka...). Anahtar kelimelere bakar."""
from __future__ import annotations

from .normalize import tr_lower

CATEGORIES: dict[str, list[str]] = {
    "kargo": ["kargo", "ptt", "gönderi", "gonderi", "paket", "teslimat", "adres", "gümrük", "gumruk", "yurtiçi", "aras", "mng"],
    "hukuk": ["icra", "dava", "uzlaşma", "uzlasma", "tebligat", "soruşturma", "sorusturma", "hukuk", "avukat",
              "arabulucu", "dosyanız", "dosyaniz", "infaz", "mahkeme", "savcılık", "ifadeniz", "yasal süre"],
    "e-devlet": ["e-devlet", "edevlet", "turkiye.gov", "nüfus", "nufus", "kimlik", "sgk", "hgs", "ogs", "trafik ceza"],
    "banka": ["banka", "hesabınız", "hesabiniz", "kart", "kredi", "bloke", "askıya", "askiya", "şifre", "sifre", "limit", "iban"],
    "vergi": ["vergi", "gib", "gelir idaresi", "borcunuz", "iade tutarı", "harç", "harc"],
    "odul": ["kazandınız", "kazandiniz", "hediye", "çekiliş", "cekilis", "ödül", "odul", "puan", "bonus", "ücretsiz", "ucretsiz"],
    "fatura": ["fatura", "turkcell", "vodafone", "türk telekom", "turk telekom", "elektrik", "doğalgaz", "dogalgaz"],
}


def categorize(text: str) -> str:
    low = tr_lower(text)
    scores = {k: sum(1 for w in ws if w in low) for k, ws in CATEGORIES.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "diger"
