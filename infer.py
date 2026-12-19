"""Bir SMS'in dolandırıcılık olup olmadığını söyler.

    python infer.py "e-Devlet: Adınıza 2.450 TL tazminat tanımlanmıştır: bit.ly/xyz"
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from smishing_tr.model import load, predict  # noqa: E402

if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or sys.stdin.read()
    print(json.dumps(predict(load(), text), ensure_ascii=False, indent=2))
