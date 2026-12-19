"""Siteleri yormadan sayfa indiren yardımcı: sitenin izin verdiği sayfalara girer, istekler arasında bekler, indirdiğini diske kaydeder."""
from __future__ import annotations

import hashlib
import logging
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator
from urllib import robotparser
from urllib.parse import urljoin, urlparse

import requests

log = logging.getLogger(__name__)

USER_AGENT = "smishing-tr-research-bot/0.1 (+academic, non-commercial; one-time collection)"


@dataclass
class RawDoc:
    url: str
    source: str
    title: str
    body: str
    meta: dict = field(default_factory=dict)


class PoliteFetcher:
    """Sayfa indirici. Sitenin kurallarına (robots.txt) uyar, acele etmez, aynı sayfayı iki kez indirmez."""

    def __init__(self, base_url: str, cache_dir: Path, delay: float = 3.0, user_agent: str = USER_AGENT,
                 offline: bool = False):
        self.offline = offline
        self.base_url = base_url.rstrip("/")
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent, "Accept-Language": "tr-TR,tr;q=0.9"})
        self._last = 0.0
        self.robots = robotparser.RobotFileParser()
        self.robots.set_url(self.base_url + "/robots.txt")
        if offline:
            return
        try:
            resp = self.session.get(self.base_url + "/robots.txt", timeout=20)
            self.robots.parse(resp.text.splitlines())
        except requests.RequestException as e:  # sitenin kuralları okunamazsa hiçbir şey indirme
            raise RuntimeError(f"robots.txt okunamadı, toplama durduruldu: {e}") from e

    def allowed(self, url: str) -> bool:
        return self.robots.can_fetch("*", url)

    def _cache_path(self, url: str) -> Path:
        path = urlparse(url).path.strip("/").replace("/", "__") or "index"
        q = urlparse(url).query
        name = path + (("__" + hashlib.md5(q.encode()).hexdigest()[:8]) if q else "")
        return self.cache_dir / f"{name[:180]}.html"

    def get(self, url: str, use_cache: bool = True) -> str | None:
        url = urljoin(self.base_url + "/", url)
        cp = self._cache_path(url)
        if use_cache and cp.exists():
            return cp.read_text(encoding="utf-8")
        if self.offline:
            return None
        if not self.allowed(url):
            log.info("robots.txt izin vermiyor, atlandı: %s", url)
            return None
        wait = self.delay + random.uniform(0, 0.5) - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        for attempt in range(3):
            try:
                resp = self.session.get(url, timeout=30, allow_redirects=False)
                self._last = time.time()
            except requests.RequestException as e:
                log.warning("istek hatası (%s): %s", attempt + 1, e)
                time.sleep(10 * (attempt + 1))
                continue
            if resp.status_code in (301, 302, 303, 307, 308):
                target = urljoin(url, resp.headers.get("Location", ""))
                if not self.allowed(target):
                    log.info("yönlendirme hedefi robots.txt'de yasak, atlandı: %s", target)
                    return None
                url = target
                cp = self._cache_path(url)
                continue
            if resp.status_code == 200:
                cp.write_text(resp.text, encoding="utf-8")
                self.fetched = getattr(self, "fetched", 0) + 1
                if self.fetched % 50 == 0:
                    log.info("%d yeni sayfa indirildi (son: %s)", self.fetched, url)
                return resp.text
            if resp.status_code in (404, 410):
                return None
            if resp.status_code in (429, 503):
                log.warning("site yavaşla diyor (%s), bekleniyor", resp.status_code)
                time.sleep(60 * (attempt + 1))
                continue
            log.warning("HTTP %s: %s", resp.status_code, url)
            return None
        return None


class Source(ABC):
    name: str

    @abstractmethod
    def iter_docs(self) -> Iterator[RawDoc]:
        ...
