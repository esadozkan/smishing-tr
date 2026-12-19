<div align="center">

# 📱 smishing-tr

**Türkçe SMS oltalama (smishing) tespiti için açık veri seti ve model**

[![tests](https://github.com/esadozkan/smishing-tr/actions/workflows/tests.yml/badge.svg)](https://github.com/esadozkan/smishing-tr/actions)
[![License: MIT](https://img.shields.io/badge/kod-MIT-blue.svg)](LICENSE)
[![Data: CC BY-NC 4.0](https://img.shields.io/badge/veri-CC%20BY--NC%204.0-lightgrey.svg)](DATASET_CARD.md)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
[![HF Dataset](https://img.shields.io/badge/%F0%9F%A4%97%20Veri%20seti-Hub-orange)](https://huggingface.co/datasets/esadozkan/smishing-tr)

[**🤗 Veri seti (Hugging Face)**](https://huggingface.co/datasets/esadozkan/smishing-tr) · [Veri kartı](DATASET_CARD.md) · [Model kartı](MODEL_CARD.md) · [📩 SMS bağışla](../../issues/new?template=sms-bagisla.yml)

</div>

## Neler var?

- 🗂️ **Açık Türkçe smishing veri seti**: gerçek şikayetlerden ayıklanmış, anonimleştirilmiş SMS'ler + gerçek normal SMS'ler
- 🏷️ **Kategori etiketi**: hukuk/icra, kargo, e-Devlet, banka, vergi, ödül, fatura
- 🤖 **İki model**: açıklanabilir TF-IDF + Logistic Regression ve BERTurk ince ayarı
- 🔍 **Açıklanabilirlik**: hangi kelimenin "şüpheli" bulunduğunu gösterir
- 🔒 **KVKK dostu**: telefon, IBAN, TCKN, isim, e-posta otomatik maskelenir; yayın öncesi PII taraması
- ♻️ **Tek komutla tekrar üretilebilir** pipeline

## Sonuçlar

**3.122 SMS**: 2.692 gerçek (20.000+ şikayetten ayıklandı, **her biri tek tek kontrol edildi**) + 430 şablon takviyesi (OTP, linkli kargo/banka oltalaması gibi az temsil edilen türler için, %14). Test seti, benzer mesajlar train/test arasında bölünmeyecek şekilde ayrıldı. "Gerçek-veri F1" sadece sentetik olmayan örneklerde ölçülür.


| Model | Smishing P | Smishing R | Smishing F1 | Normal F1 | Gerçek-veri F1 |
|---|---|---|---|---|---|
| TF-IDF + LogReg (eşik 0.4) | 0.977 | 0.977 | 0.977 | 0.965 | 0.974 |
| BERTurk (ince ayar, 3 epoch) | 0.980 | 0.967 | 0.973 | 0.961 | 0.970 |

Genel skorda iki model neredeyse aynı.

Skor yüksek görünüyor çünkü gerçek smishing'in büyük kısmı birbirine benzeyen sahte hukuk bürosu mesajları. Daha zor dilimlerde (`scripts/leak_check.py`): eğitimdeki hiçbir mesaja çok benzemeyen test örneklerinde ve hukuk dışı mesajlarda skorlar düşüyor:

| Dilim | TF-IDF + LogReg | BERTurk |
|---|---|---|
| Benzemeyen örnekler (167) | 0.88 | 0.87 |
| Hukuk dışı (215) | 0.85 | 0.83 |

Gerçek hayattaki başarıyı bu sayılar daha iyi anlatır. İki model burada da yakın, ama farklı yerlerde hata yapıyor: örneğin "PTT: adresinizi güncelleyin + link" tarzı kargo oltalamasını temel model kaçırırken BERTurk %99,8 ile yakalıyor.

## Hızlı başlangıç

```bash
git clone https://github.com/esadozkan/smishing-tr.git
cd smishing-tr
pip install -r requirements.txt

python run.py all                    # hazır veri setiyle eğitim -> değerlendirme -> PII taraması
python infer.py "e-Devlet: Adınıza 2.450 TL tazminat tanımlanmıştır: bit.ly/xyz"
```

```json
{ "label": "smishing", "smishing_prob": 0.89, "explanation": [["<URL>", 0.33], ["adınıza", 0.25], ["tanımlanmıştır", 0.15], ...] }
```

### Veriyi sıfırdan toplamak

```bash
python run.py scrape --delay 3      # Şikayetvar (robots.txt'ye uyar, yavaş ve tek seferlik)
python run.py all                   # ham veri varsa ayıklama ve veri seti adımları da çalışır
python run.py berturk               # GPU önerilir; ya da notebooks/berturk_colab.ipynb'yi Colab'da aç
```

Normal SMS için gerçek bir koleksiyonu (ör. TurkishSMSCollection) `data/external/` klasörüne `.csv` olarak koymak yeterli; pipeline sadece normal mesajları alır.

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
run.py  infer.py  app.py (demo arayüzü)
```

## Katkı

En değerli katkı **gerçek SMS'ler**. Aldığın dolandırıcı mesajı [bu form](../../issues/new?template=sms-bagisla.yml) ile gönderebilirsin. Kod katkıları için PR açabilirsin, testler: `python -m pytest`.

## Geliştirme hakkında

Bu proje, yapay zeka destekli bir kodlama asistanı (agent) kullanılarak geliştirilmiştir. Proje fikri, veri kaynağı, toplama kuralları ve mimari kararlar proje sahibine aittir.

## Etik ve lisans

Kod **MIT**. Veri seti **CC BY-NC 4.0** 

## Atıf

```bibtex
@misc{smishingtr2026,
  title  = {smishing-tr: Türkçe SMS Oltalama Tespiti için Açık Veri Seti ve Model},
  author = {Esad},
  year   = {2026},
  url    = {https://github.com/esadozkan/smishing-tr}
}
```

---

<details>
<summary>🇬🇧 English summary</summary>

**smishing-tr** is an open Turkish SMS phishing (smishing) dataset and detection model. Smishing samples are extracted from public consumer complaints (Şikayetvar) and anonymized (phones, IBANs, national IDs, names, e-mails masked). All 3,372 automatically extracted messages were manually reviewed. It ships a TF-IDF + Logistic Regression baseline with word-level explanations, a BERTurk fine-tuning script, a leak-free split, and a Gradio demo app. The dataset is on the Hugging Face Hub. Code: MIT. Data: CC BY-NC 4.0.
</details>
