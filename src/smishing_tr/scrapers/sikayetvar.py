"""Şikayetvar'dan şikayet indirme.

Sadece sitenin izin verdiği (robots.txt) sayfalar kullanılır:
  /<marka>/<konu>?page=N   (liste)    ör. /ptt-kargo/sms
  /<marka>/<şikayet-slug>  (detay)
Site içi arama (?k=) site tarafından yasaklandığı için kullanılmaz.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable, Iterator

from bs4 import BeautifulSoup

from ..normalize import tr_lower
from .base import PoliteFetcher, RawDoc, Source

log = logging.getLogger(__name__)

BASE = "https://www.sikayetvar.com"

# İçindeki şikayetlerin hepsi dolandırıcılıkla ilgili sayfalar: hepsi indirilir.
SCAM_SEEDS = [
    "/dava-icra-sms-dolandiriciligi",
    "/sahte-sms",
    "/sahte-mesaj",
    "/sahte-kargo",
    "/sahte-e-devlet",
    "/sahte-link",
    "/dolandirici/mesaj",
    "/dolandirici/link",
    "/dolandirici-numara",
    "/e-devlet-turkiyegovtr/dolandiricilik",
    "/ziraat-bankasi/dolandiricilik",
    "/papara/dolandiricilik",
    "/sahibinden/dolandiricilik",
    "/dolandirici",
    "/dolandiricilik",
    "/kargo-sms-dolandiriciligi",
    "/kripto-para-sms-dolandiriciligi",
    "/banka-hesabi-dolandiriciligi",
    "/sahte-sigorta-dolandiriciligi",
    "/vakif-sosyal-yardim-dolandiriciligi",
    "/instagram-cekilis-dolandiriciligi",
    "/kuveyt-turk/dolandiricilik",
    "/garanti-bbva/dolandiricilik",
    "/akbank/dolandiricilik",
    "/is-bankasi/dolandiricilik",
    "/yapi-kredi-bankasi/dolandiricilik",
    "/turkcell/dolandirici",
    "/ptt-kargo/dolandirici",
    "/e-devlet-turkiyegovtr/dolandirici",
]

# Firmaların SMS şikayet sayfaları: burada hem sahte mesajlar hem de firmanın kendi gerçek SMS'leri
# var. Gerçek SMS'ler "normal" örnek olarak çok işe yarar.
BRAND_SEEDS = [
    "/ptt-kargo/sms",
    "/ptt-kargo/mesaj",
    "/e-devlet-turkiyegovtr/sms",
    "/yurtici-kargo/sms",
    "/aras-kargo/sms",
    "/dhl-ecommerce-turkiye/sms",
    "/hepsijet/sms",
    "/trendyol/sms",
    "/getir/sms",
    "/sahibinden/sms",
    "/ziraat-bankasi/sms",
    "/is-bankasi/sms",
    "/garanti-bbva/sms",
    "/garanti-bbva/mesaj",
    "/akbank/sms",
    "/yapi-kredi-bankasi/sms",
    "/vakifbank/sms",
    "/halkbank/sms",
    "/qnb-turkiye/sms",
    "/denizbank/sms",
    "/enpara-bank/sms",
    "/papara/sms",
    "/turkcell/sms",
    "/vodafone/sms",
    "/turk-telekom/sms",
    "/hgs/sms",
    "/gelir-idaresi-baskanligi/sms",
    "/sgk/sms",
    "/karayollari-genel-mudurlugu/sms",
    "/mhrs-182/sms",
    "/pttavm/sms",
    "/digiturk/sms",
    "/superonline/sms",
    "/kuveyt-turk/sms",
    "/ing/sms",
    "/fibabanka/sms",
    "/hadi-bank/sms",
    "/migros/sms",
    "/kahve-dunyasi/sms",
    "/dolap/sms",
    "/kolay-gelsin/sms",
    "/surat-kargo/mesaj",
    "/yurtici-kargo/mesaj",
    "/aras-kargo/mesaj",
    "/turkcell/mesaj",
    "/vodafone/mesaj",
    "/turk-telekom/mesaj",
    "/ziraat-bankasi/mesaj",
    "/akbank/mesaj",
    "/bimcell/sms",
    "/turknet/sms",
    "/paycell/sms",
    "/tosla/sms",
    "/param/sms",
    "/getir/mesaj",
    "/yemeksepeti/sms",
    "/pegasus/sms",
    "/thy/sms",
]

# Önce firma sayfaları (az sayfa, normal örnekler için şart), sonra dolandırıcılık sayfaları.
DEFAULT_SEEDS = BRAND_SEEDS + SCAM_SEEDS
BRAND_MAX_PAGES = 15

# SMS dolandırıcılığıyla ilgili olabilecek şikayetleri ayırmak için aranan kelimeler
SMISHING_HINTS = [
    "sahte", "dolandır", "oltalama", "phishing", "şüpheli sms", "şüpheli mesaj", "link",
    "bağlantıya", "bağlantıyı", "tebligat", "icra", "kazandınız", "hediye", "gümrük", "adres güncelle",
    "ödeme yap", "http", "www.", ".com", "bit.ly", "tıkla",
    "tıklayın", "mesaj geldi", "sms geldi", "içerikli", "şeklinde bir sms", "borcunuz",
    "ceza", "puan", "askıya", "bloke", "doğrula", "gerçek değil", "bizimle ilgisi",
    "taklit", "kimlik avı", "şüpheli", "mesajında", "mesajda", "sms'te", "sms’te", "smste",
    "şeklinde", "içerikli", "diye bir", "yazan", "adlı", "adına", "numaradan", "numarasından",
    "dolandırıcı", "kargo bekliyor", "gönderiniz", "teslim edilemedi", "adreste bulunamadı",
    "kampanya", "indirim", "fatura", "ekstre", "hesabınız", "kartınız", "otp", "tek kullanımlık",
    "randevu", "tahsilat", "ödeme", "iade", "tebrik", "kupon", "hediye", "çekiliş", "ücret",
    "aktivasyon", "abonelik", "taahhüt", "paket", "uyarı", "bilgilendirme", "onay", "hgs", "ogs",
    "tazminat", "e-devlet", "arabulucu", "uzlaşma", "soruşturma", "dava", "infaz", "avukat",
    "whatsapp", "telegram", "kısa mesaj", "smsler", "mesajlar",
    "kod", "şifre", "bildirim", "\u201c", "\"",
]


def _parse_listing(html: str) -> list[tuple[str, str]]:
    """Şikayet listesindeki her şikayetin linkini ve kısa özetini döndürür."""
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for art in soup.select("article"):
        a = art.select_one("h3 a[href], h2 a[href]")
        if not a:
            continue
        href = a.get("href", "")
        if href.startswith("/") and href.count("/") == 2 and not href.endswith("-video"):
            out.append((href, art.get_text(" ", strip=True)))
    return out


def _parse_detail(html: str) -> tuple[str, str, dict]:
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find("h1")
    title = h1.get_text(" ", strip=True) if h1 else ""
    paras = [p.get_text(" ", strip=True) for p in soup.select("p.mb-0.text-base")]
    body = "\n".join(p for p in paras if p)
    time_el = soup.find("time")
    meta = {"date": time_el.get("datetime") if time_el else None}
    return title, body, meta


class SikayetvarSource(Source):
    name = "sikayetvar"

    def __init__(self, cache_dir: Path, seeds: Iterable[str] = DEFAULT_SEEDS,
                 max_pages: int = 30, delay: float = 2.5, only_relevant: bool = True, offline: bool = False):
        self.fetcher = PoliteFetcher(BASE, cache_dir, delay=delay, offline=offline)
        self.seeds = list(seeds)
        self.max_pages = max_pages
        self.only_relevant = only_relevant

    def iter_complaint_urls(self) -> Iterator[tuple[str, str]]:
        """Şikayet listelerini sayfa sayfa gezer. Özeti SMS dolandırıcılığına benzemeyen
        şikayetin içine hiç girilmez; böylece siteye gereksiz yük bindirilmez."""
        seen: set[str] = set()
        for seed in self.seeds:
            limit = self.max_pages if seed in SCAM_SEEDS else min(self.max_pages, BRAND_MAX_PAGES)
            for page in range(1, limit + 1):
                url = seed if page == 1 else f"{seed}?page={page}"
                html = self.fetcher.get(url)
                if not html:
                    break
                cards = _parse_listing(html)
                new = [(l, t) for l, t in cards if l not in seen]
                if not new:
                    break
                scam = seed in SCAM_SEEDS
                for l, card_text in new:
                    seen.add(l)
                    if self.only_relevant and not scam and not self.is_relevant(card_text, ""):
                        continue
                    yield l, seed
            log.info("%s tamam, toplam %d şikayet linki", seed, len(seen))

    @staticmethod
    def is_relevant(title: str, body: str) -> bool:
        low = tr_lower(title + " " + body)
        return any(h in low for h in SMISHING_HINTS)

    def iter_docs(self) -> Iterator[RawDoc]:
        for path, seed in self.iter_complaint_urls():
            html = self.fetcher.get(path)
            if not html:
                continue
            title, body, meta = _parse_detail(html)
            if not body:
                continue
            meta.update({"seed": seed, "scam_page": seed in SCAM_SEEDS})
            yield RawDoc(url=BASE + path, source=self.name, title=title, body=body, meta=meta)
