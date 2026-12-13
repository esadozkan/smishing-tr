<div align="center">

# 📱 smishing-tr

**Türkçe SMS oltalama (smishing) tespiti için açık veri seti ve model**

[![tests](https://github.com/KULLANICI_ADI/smishing-tr/actions/workflows/tests.yml/badge.svg)](https://github.com/KULLANICI_ADI/smishing-tr/actions)
[![License: MIT](https://img.shields.io/badge/kod-MIT-blue.svg)](LICENSE)
[![Data: CC BY-NC 4.0](https://img.shields.io/badge/veri-CC%20BY--NC%204.0-lightgrey.svg)](DATASET_CARD.md)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
[![HF Space](https://img.shields.io/badge/%F0%9F%A4%97%20Demo-Space-yellow)](https://huggingface.co/spaces/KULLANICI_ADI/smishing-tr)
[![HF Dataset](https://img.shields.io/badge/%F0%9F%A4%97%20Veri%20seti-Hub-orange)](https://huggingface.co/datasets/KULLANICI_ADI/smishing-tr)

[**🚀 Canlı demo**](https://huggingface.co/spaces/KULLANICI_ADI/smishing-tr) · [Veri seti](DATASET_CARD.md) · [Model kartı](MODEL_CARD.md) · [📩 SMS bağışla](../../issues/new?template=sms-bagisla.yml)

</div>

> *"PTT: Gönderiniz adres eksikliği nedeniyle depoda bekletilmektedir: ptt-takip.xyz"*
> Bu mesajı hepimiz aldık. Ama Türkçe smishing için **açık bir veri seti yok.** Bu proje onu dolduruyor.

<!-- Demo GIF'ini buraya koy: ![demo](docs/demo.gif) -->

## Neler var?

- 🗂️ **Açık Türkçe smishing veri seti**: gerçek şikayetlerden ayıklanmış, anonimleştirilmiş SMS'ler + gerçek normal SMS'ler
- 🏷️ **Kategori etiketi**: kargo, e-Devlet, banka, vergi, ödül, fatura
- 🤖 **İki model**: açıklanabilir TF-IDF + Logistic Regression ve BERTurk ince ayarı
- 🔍 **Açıklanabilirlik**: hangi kelimenin "şüpheli" bulunduğunu gösterir
- 🔒 **KVKK dostu**: telefon, IBAN, TCKN, isim, e-posta otomatik maskelenir; yayın öncesi PII taraması
- ♻️ **Tek komutla tekrar üretilebilir** pipeline

## Sonuçlar

Test seti, benzer mesajlar train/test arasında bölünmeyecek şekilde ayrıldı (sızıntı yok). "Gerçek-veri F1" sadece sentetik olmayan örneklerde ölçülür.

<!-- SONUC_TABLOSU: `python run.py evaluate` çıktısını buraya yapıştır -->
| Model | Smishing P | Smishing R | Smishing F1 | Normal F1 | Gerçek-veri F1 |
|---|---|---|---|---|---|
| TF-IDF + LogReg | - | - | - | - | - |
| BERTurk | - | - | - | - | - |

## Hızlı başlangıç

```bash
git clone https://github.com/KULLANICI_ADI/smishing-tr.git
cd smishing-tr
pip install -r requirements.txt

python run.py all                    # veri seti -> eğitim -> değerlendirme -> PII taraması
python infer.py "e-Devlet: Adınıza 2.450 TL tazminat tanımlanmıştır: bit.ly/xyz"
```

```json
{ "label": "smishing", "smishing_prob": 0.97, "explanation": [["tazminat", 0.41], ["<URL>", 0.33], ...] }
```

### Veriyi sıfırdan toplamak

```bash
python run.py scrape --delay 3      # Şikayetvar (robots.txt'ye uyar, yavaş ve tek seferlik)
python run.py all
python run.py berturk               # opsiyonel, GPU önerilir: pip install -r requirements-berturk.txt
```

Normal SMS için gerçek bir koleksiyonu (ör. TurkishSMSCollection) `data/external/` klasörüne `.csv` olarak koyman yeterli; pipeline sadece normal mesajları alır.

## Nasıl çalışıyor?

```
Şikayetvar şikayetleri ─► SMS ayıklama ─► anonimleştirme ─► tekrar temizliği ─┐
Gerçek normal SMS'ler  ───────────────────────────────────────────────────────┼─► sızıntısız bölme ─► model ─► değerlendirme
Şablon SMS'ler (sınırlı, "sentetik" etiketli) ─────────────────────────────────┘
```

1. **Toplama**: Sadece robots.txt'nin izin verdiği marka/SMS sayfaları; istekler arası bekleme ve diske cache.
2. **Ayıklama**: Şikayet metni ≠ SMS. Tırnak içi alıntılar ve "şu mesaj geldi:" kalıpları puanlanır. Ayıklanamayan örnek **elenir, uydurulmaz.**
3. **Anonimleştirme**: `<TELEFON>`, `<IBAN>`, `<TCKN>`, `<AD>`, `<EPOSTA>`, `<URL>`
4. **Bölme**: Yakın kopyalar aynı gruba konur, gruplar 70/15/15 bölünür.

## Proje yapısı

```
src/smishing_tr/
  scrapers/     kaynaktan bağımsız nazik scraper + Şikayetvar
  sources/      dış koleksiyon okuyucu + şablon üretici
  extract.py    şikayetten SMS ayıklama
  anonymize.py  PII maskeleme ve tarama
  pipeline.py   uçtan uca veri hattı
  model.py      baseline + açıklama
  transformer.py BERTurk
run.py  infer.py  app.py (HF Space)
```

## Katkı

En değerli katkı **gerçek SMS'ler**. Aldığın dolandırıcı mesajı [bu form](../../issues/new?template=sms-bagisla.yml) ile gönderebilirsin. Kod katkıları için PR açabilirsin, testler: `python -m pytest`.

## Sınırlar

- Veri küçük (v0). Metrikleri "ilk sürüm" olarak değerlendir.
- Şikayetlerden ayıklama kural tabanlı; elle kontrol edilen örneklemdeki hata oranı [veri kartında](DATASET_CARD.md).
- Normal sınıfın bir kısmı şablon tabanlı olabilir; oran `data/processed/stats.json` ve veri kartında.
- Sadece tespit yapar. SMS dinleme, mobil uygulama ve çok dillilik kapsam dışı.

## Etik ve lisans

Kod **MIT**. Veri seti **CC BY-NC 4.0** (ticari olmayan kullanım). Ham şikayet metinleri yayınlanmaz; sadece ayıklanmış ve anonimleştirilmiş SMS cümleleri yayınlanır. Kaynak: [Şikayetvar](https://www.sikayetvar.com) kullanıcı şikayetleri.

## Atıf

```bibtex
@misc{smishingtr2026,
  title  = {smishing-tr: Türkçe SMS Oltalama Tespiti için Açık Veri Seti ve Model},
  author = {Esad},
  year   = {2026},
  url    = {https://github.com/KULLANICI_ADI/smishing-tr}
}
```

---

<details>
<summary>🇬🇧 English summary</summary>

**smishing-tr** is an open Turkish SMS phishing (smishing) dataset and detection model. Smishing samples are extracted from public consumer complaints (Şikayetvar) and anonymized (phones, IBANs, national IDs, names, e-mails masked). It ships a TF-IDF + Logistic Regression baseline with word-level explanations, a fine-tuned BERTurk model, a leak-free split, and a Gradio demo on Hugging Face Spaces. Code: MIT. Data: CC BY-NC 4.0.
</details>
