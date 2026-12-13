---
language: [tr]
license: cc-by-nc-4.0
task_categories: [text-classification]
tags: [smishing, phishing, sms, turkish, fraud-detection, security]
pretty_name: smishing-tr
size_categories: [1K<n<10K]
---

# smishing-tr veri seti

Türkçe SMS oltalama (smishing) tespiti için anonimleştirilmiş, etiketli SMS veri seti.

## Alanlar

| alan | açıklama |
|---|---|
| `text` | anonimleştirilmiş SMS metni |
| `label` | `smishing` / `normal` |
| `category` | smishing türü: `kargo`, `e-devlet`, `banka`, `vergi`, `odul`, `fatura`, `diger` (normal için `normal`) |
| `source` | `sikayetvar`, `external:<koleksiyon>` veya `sentetik` |
| `has_url` | mesajda link var mı |
| `has_short_url` | kısaltılmış link (bit.ly vb.) var mı |
| `lang` | `tr` |

Bölmeler: `train` / `val` / `test` (≈70/15/15). Yakın kopyalar aynı bölmede tutulur.

## İstatistikler

<!-- data/processed/stats.json içeriğinden doldur -->
| | smishing | normal |
|---|---|---|
| train | - | - |
| val | - | - |
| test | - | - |

- Sentetik oran: **-%**
- Elle kontrol edilen örneklem: **100** gerçek örnek, etiket hata oranı: **-%**

## Toplama

- **Smishing**: Şikayetvar'daki marka/SMS sayfalarından, yalnızca robots.txt'nin izin verdiği yollarla, istekler arası bekleme ile tek seferlik toplandı. Şikayet metninden SMS cümlesi kural tabanlı olarak ayıklandı; ayıklanamayan şikayetler elendi. Şikayet sahibinin mesajı sahte bulduğunu belirtmediği örnekler alınmadı.
- **Normal**: gerçek Türkçe SMS koleksiyonlarının "normal" kısmı + sınırlı sayıda şablon tabanlı mesaj (OTP, banka bildirimi, linkli kargo bildirimi gibi "zor" örnekler dahil).
- **Sentetik**: şablon üretimi `source="sentetik"` ile ayrı işaretlidir; değerlendirmede ayrıca "sadece gerçek veri" skoru raporlanır.

## Anonimleştirme

Telefon (`<TELEFON>`), IBAN (`<IBAN>`), geçerli TCKN (`<TCKN>`), hitap sonrası isim ve sitenin maskelediği isimler (`<AD>`), e-posta (`<EPOSTA>`) ve tüm linkler (`<URL>`) maskelenir. Yayın öncesi otomatik PII taraması yapılır (`python run.py pii`). Ham şikayet metinleri, şikayet linkleri ve kullanıcı adları yayınlanmaz.

## Bilinen sınırlar

- Ayıklama kural tabanlıdır; bazı örnekler eksik veya fazla kesilmiş olabilir.
- Smishing örnekleri şikayet edilen mesajlarla sınırlıdır (seçim yanlılığı).
- Sentetik normal mesajlar gerçek dağılımı tam yansıtmaz.

## Lisans ve kullanım

CC BY-NC 4.0. Araştırma ve eğitim amaçlıdır; ticari kullanım için uygun değildir. Kaynak atfı: Şikayetvar kullanıcı şikayetleri.
