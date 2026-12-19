---
language: [tr]
license: mit
pipeline_tag: text-classification
tags: [smishing, phishing, sms, turkish, berturk, security]
datasets: [esadozkan/smishing-tr]
base_model: dbmdz/bert-base-turkish-cased
---

# smishing-tr modelleri

Türkçe bir SMS'i `smishing` veya `normal` olarak sınıflandırır.

| Model | Açıklama |
|---|---|
| `baseline.joblib` | TF-IDF (kelime 1-2 gram + karakter 2-5 gram) + Logistic Regression (`class_weight=balanced`). CPU'da milisaniyeler, kelime bazında açıklama verir. |
| `berturk` | `dbmdz/bert-base-turkish-cased` ince ayarı, 3 epoch, lr 3e-5, max 128 token. |

## Sonuçlar (test)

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

## Kullanım

```python
from smishing_tr.model import load, predict
print(predict(load(), "e-Devlet: Adınıza 2.450 TL tazminat tanımlanmıştır: bit.ly/xyz"))
```

```python
from transformers import pipeline
clf = pipeline("text-classification", model="esadozkan/smishing-tr-berturk")
clf("e-Devlet: Adınıza tazminat tanımlanmıştır: bit.ly/xyz")
```

Girdi, eğitimle aynı şekilde önce anonimleştirilmelidir (`smishing_tr.anonymize.anonymize`); linkler `<URL>` olur.

## Sınırlar ve sorumlu kullanım

- Küçük veriyle eğitilmiş v0 sürümüdür; yeni dolandırıcılık kalıplarını kaçırabilir. Bilinen zayıf nokta: "adresinizi güncelleyin + link" tarzı kargo oltalamaları.
- Öncelik smishing'i kaçırmamaktır (yüksek recall); bu yüzden bazı meşru kampanya SMS'leri şüpheli bulunabilir.
- Kesin karar aracı değildir; şüpheli durumda kurumun resmi kanalını kontrol edin.
