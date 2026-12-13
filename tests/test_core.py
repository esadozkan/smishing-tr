import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from smishing_tr.anonymize import anonymize, pii_leaks, url_features  # noqa: E402
from smishing_tr.categorize import categorize  # noqa: E402
from smishing_tr.dedup import near_duplicate_groups  # noqa: E402
from smishing_tr.extract import extract_sms  # noqa: E402
from smishing_tr.normalize import normalize, tr_lower  # noqa: E402


def test_tr_lower():
    assert tr_lower("IŞIK İSTANBUL") == "ışık istanbul"


def test_normalize_spaces_and_emoji():
    assert normalize("Merhaba   🎁  DÜNYA", lower=False) == "Merhaba DÜNYA"


def test_anonymize_pii():
    t = "Sayın Ahmet Yılmaz 0532 123 45 67 TR33 0006 1005 1978 6457 8413 26 a@b.com 10000000146 bit.ly/abc"
    out = anonymize(t)
    for tok in ("<AD>", "<TELEFON>", "<IBAN>", "<EPOSTA>", "<TCKN>", "<URL>"):
        assert tok in out, (tok, out)
    assert "Ahmet" not in out and "0532" not in out
    assert pii_leaks(out) == []


def test_anonymize_site_masked():
    out = anonymize("0546********65 numaradan Sn. Halit E*** tarafınıza")
    assert "<TELEFON>" in out and "Halit" not in out


def test_invalid_tckn_kept():
    assert "<TCKN>" not in anonymize("sipariş no 12345678901")


def test_url_features():
    f = url_features("kargonuz bekliyor bit.ly/x1")
    assert f["has_url"] and f["has_short_url"]
    assert not url_features("merhaba")["has_url"]


def test_extract_quoted_sms():
    c = ('Dün telefonuma "PTT: Gönderiniz adres bilgisi eksik olduğu için depoda bekletilmektedir. '
         'Güncellemek için ptt-takip.xyz adresine giriniz" şeklinde bir mesaj geldi. Bu bir dolandırıcılık, şikayetçiyim.')
    cand = extract_sms(c)
    assert cand is not None and cand.text.startswith("PTT: Gönderiniz")


def test_extract_none_when_no_sms():
    assert extract_sms("Kargom 10 gündür gelmedi, müşteri hizmetlerine ulaşamıyorum. Çözüm istiyorum.") is None


def test_categorize():
    assert categorize("Kargonuz adres eksik nedeniyle bekletiliyor") == "kargo"
    assert categorize("e-Devlet tazminat başvurusu") == "e-devlet"


def test_near_dup_groups():
    g = near_duplicate_groups([
        "Gönderiniz adres eksik, güncelleyin: <URL>",
        "Gönderiniz adres eksik, güncelleyiniz: <URL>",
        "MHRS randevunuz oluşturulmuştur.",
    ])
    assert g[0] == g[1] != g[2]
