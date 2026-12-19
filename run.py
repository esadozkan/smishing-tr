"""Projenin bütün adımlarını buradan çalıştırırsın.

    python run.py all            # hepsini sırayla yap: veri setini hazırla, modeli eğit, sonuçları ölç
    python run.py scrape         # Şikayetvar'dan şikayetleri indir (yavaş çalışır, bir kere yeter)
    python run.py extract        # şikayetlerin içinden SMS metinlerini çıkar
    python run.py build          # SMS'leri temizle ve train/val/test olarak böl
    python run.py train          # modeli eğit
    python run.py evaluate       # modelin test setindeki başarısını ölç
    python run.py pii            # yayınlamadan önce veride kişisel bilgi kaldı mı kontrol et
    python run.py berturk        # BERTurk modelini eğit (GPU ister)
    python run.py predict "SMS"  # tek bir mesajı dene
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from smishing_tr import pipeline  # noqa: E402
from smishing_tr import model as M  # noqa: E402
from smishing_tr.evaluate import evaluate, summary_table  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="smishing-tr pipeline")
    ap.add_argument("step", choices=["scrape", "rebuild", "extract", "build", "train", "evaluate", "pii", "berturk", "all", "predict"])
    ap.add_argument("text", nargs="?", help="denenecek SMS metni (predict için)")
    ap.add_argument("--max-pages", type=int, default=30)
    ap.add_argument("--delay", type=float, default=2.5, help="siteye iki istek arasında kaç saniye beklensin")
    a = ap.parse_args()
    log_file = Path(__file__).parent / "data" / "raw" / "run.log"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S",
                        handlers=[logging.StreamHandler(), logging.FileHandler(log_file, encoding="utf-8")])

    if a.step == "rebuild":
        pipeline.scrape(max_pages=a.max_pages, offline=True)
    elif a.step == "scrape":
        pipeline.scrape(max_pages=a.max_pages, delay=a.delay)
    elif a.step == "extract":
        pipeline.extract()
    elif a.step == "build":
        pipeline.build()
    elif a.step == "train":
        M.train()
    elif a.step == "evaluate":
        evaluate()
        print(summary_table())
    elif a.step == "pii":
        sys.exit(1 if pipeline.pii_check() else 0)
    elif a.step == "berturk":
        from smishing_tr.transformer import train_and_evaluate
        train_and_evaluate()
        print(summary_table())
    elif a.step == "predict":
        print(json.dumps(M.predict(M.load(), a.text or sys.stdin.read()), ensure_ascii=False, indent=2))
    elif a.step == "all":
        if pipeline.extract() or pipeline.EXTRACTED.exists():
            pipeline.build()
        else:
            print("Ham veri yok; repodaki hazır veri seti (data/processed) kullanılıyor.")
        M.train()
        evaluate()
        bad = pipeline.pii_check()
        print(summary_table())
        if bad:
            print(f"UYARI: {bad} satırda PII şüphesi var, yayınlamadan önce kontrol et.")


if __name__ == "__main__":
    main()
