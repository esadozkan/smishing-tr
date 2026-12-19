from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"            # indirilen ham sayfalar (yayınlanmaz)
EXTERNAL = DATA / "external"  # dışarıdan eklenen normal SMS dosyaları (yayınlanmaz)
INTERIM = DATA / "interim"    # ara dosyalar (yayınlanmaz)
PROCESSED = DATA / "processed"  # yayınlanan, temiz veri seti
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
SEED = 42
