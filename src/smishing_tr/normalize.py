"""Türkçe'ye uygun metin normalizasyonu."""
from __future__ import annotations

import re
import unicodedata

_TR_UPPER = str.maketrans({"I": "ı", "İ": "i"})
_WS = re.compile(r"\s+")
# Emoji ve sembol blokları (anlamı bozmamak için sadece bunları atıyoruz)
_EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF️‍]+"
)


def tr_lower(text: str) -> str:
    """Türkçe kurallarıyla küçük harfe çevirir (I -> ı, İ -> i)."""
    return text.translate(_TR_UPPER).lower()


def normalize(text: str, lower: bool = True) -> str:
    text = unicodedata.normalize("NFC", text)
    text = _EMOJI.sub(" ", text)
    text = _WS.sub(" ", text).strip()
    return tr_lower(text) if lower else text
