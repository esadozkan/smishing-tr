"""Tek komutla pipeline.

    python run.py all            # ayıkla -> veri seti -> eğit -> değerlendir -> PII taraması
    python run.py scrape         # Şikayetvar'dan ham veri (yavaş, nazik; bir kere çalıştır)
    python run.py extract | build | train | evaluate | pii | berturk
    python run.py predict "SMS metni"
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
    ap.add_argument("step", choices=["scrape", "extract", "build", "train", "evaluate", "pii", "berturk", "all", "predict"])
    ap.add_argument("text", nargs="?", help="predict için SMS metni")
    ap.add_argument("--max-pages", type=int, default=20)
    ap.add_argument("--delay", type=float, default=3.0, help="istekler arası bekleme (sn)")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")

    if a.step == "scrape":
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
        pipeline.extract()
        pipeline.build()
        M.train()
        evaluate()
        bad = pipeline.pii_check()
        print(summary_table())
        if bad:
            print(f"UYARI: {bad} satırda PII şüphesi var, yayınlamadan önce kontrol et.")


if __name__ == "__main__":
    main()
