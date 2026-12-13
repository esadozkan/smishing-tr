---
language: [tr]
license: mit
pipeline_tag: text-classification
tags: [smishing, phishing, sms, turkish, berturk, security]
datasets: [KULLANICI_ADI/smishing-tr]
base_model: dbmdz/bert-base-turkish-cased
---

# smishing-tr modelleri

Türkçe bir SMS'i `smishing` veya `normal` olarak sınıflandırır.

| Model | Açıklama |
|---|---|
| `baseline.joblib` | TF-IDF (kelime 1-2 gram + karakter 2-5 gram) + Logistic Regression (`class_weight=balanced`). CPU'da milisaniyeler, kelime bazında açıklama verir. |
| `berturk` | `dbmdz/bert-base-turkish-cased` ince ayarı, 3 epoch, lr 3e-5, max 128 token. |

## Sonuçlar (test)

<!-- reports/metrics_*.json'dan doldur -->
| Model | Smishing P | Smishing R | Smishing F1 | Normal F1 | Gerçek-veri F1 |
|---|---|---|---|---|---|
| baseline | - | - | - | - | - |
| berturk | - | - | - | - | - |

## Kullanım

```python
from smishing_tr.model import load, predict
print(predict(load(), "PTT: Gönderiniz adres eksik, güncelleyin: ptt-takip.xyz"))
```

```python
from transformers import pipeline
clf = pipeline("text-classification", model="KULLANICI_ADI/smishing-tr-berturk")
clf("e-Devlet: Adınıza tazminat tanımlanmıştır: bit.ly/xyz")
```

Girdi, eğitimle aynı şekilde önce anonimleştirilmelidir (`smishing_tr.anonymize.anonymize`); linkler `<URL>` olur.

## Sınırlar ve sorumlu kullanım

- Küçük veriyle eğitilmiş v0 sürümüdür; yeni dolandırıcılık kalıplarını kaçırabilir.
- Öncelik smishing'i kaçırmamaktır (yüksek recall); bu yüzden bazı meşru kampanya SMS'leri şüpheli bulunabilir.
- Kesin karar aracı değildir; şüpheli durumda kurumun resmi kanalını kontrol edin.
