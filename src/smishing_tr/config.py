from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"            # scraper cache (yayınlanmaz)
EXTERNAL = DATA / "external"  # dışarıdan indirilen normal SMS koleksiyonları (yayınlanmaz)
INTERIM = DATA / "interim"    # ayıklanmış ara çıktılar (yayınlanmaz)
PROCESSED = DATA / "processed"  # yayınlanan veri seti
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"
SEED = 42
