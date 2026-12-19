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
| `category` | smishing türü: `hukuk`, `kargo`, `e-devlet`, `banka`, `vergi`, `odul`, `fatura`, `diger` (normal için `normal`) |
| `source` | `sikayetvar`, `external:<koleksiyon>` veya `sentetik` |
| `has_url` | mesajda link var mı |
| `has_short_url` | kısaltılmış link (bit.ly vb.) var mı |
| `lang` | `tr` |

Bölmeler: `train` / `val` / `test` (≈70/15/15). Yakın kopyalar aynı bölmede tutulur.

## İstatistikler

| | smishing | normal |
|---|---|---|
| train | 1222 | 914 |
| val | 289 | 195 |
| test | 300 | 202 |

- Sentetik oran: **%14** (430 şablon mesaj; geri kalan 2.692 örnek gerçek şikayetlerden)
- **Tek tek kontrol: otomatik ayıklanan 3.372 mesajın tamamı** yapay zeka asistanıyla birlikte tek tek okundu.
  - %21,9'u (737) atıldı: SMS olmayan cümleler (çalışanın sözlü cevabı, ürün adı, şikayetçinin özeti), kesik metinler, gerçek mi sahte mi belli olmayanlar, dolandırıcılık sırasında bankanın gönderdiği gerçek OTP'ler.
  - %1,5'inin (50) etiketi düzeltildi (ör. Sahte Kargo sayfasındaki gerçek kargo bildirimi → normal; marka sayfasındaki sahte hukuk bürosu mesajı → smishing).
  - Yani kural tabanlı ayıklamanın ham hata oranı ~%23; yayınlanan veri bu kontrolden geçmiş hâlidir. Kararlar `data/review/decisions.json` dosyasında (metin değil, sadece özet/hash).

Smishing kategorileri: hukuk: 1267, diger: 219, kargo: 87, e-devlet: 85, banka: 52, odul: 43, vergi: 33, fatura: 25. En büyük grup sahte hukuk bürosu / icra / uzlaşma mesajları.

## Toplama

- **Smishing**: Şikayetvar'daki marka/SMS sayfalarından, yalnızca robots.txt'nin izin verdiği yollarla, istekler arası bekleme ile tek seferlik toplandı. Şikayet metninden SMS cümlesi kural tabanlı olarak ayıklandı; ayıklanamayan şikayetler elendi. Etiket, şikayetin yapıldığı sayfaya (ör. "Sahte SMS", "Dava/İcra SMS Dolandırıcılığı") ve şikayet başlığına göre verildi, ardından tek tek kontrol edildi.
- **Normal**: kurumların (banka, operatör, kargo, market) gerçek SMS'leri; yine Şikayetvar'daki marka şikayetlerinden ayıklandı. Bunlara sınırlı sayıda şablon tabanlı mesaj eklendi (OTP, banka bildirimi, linkli kargo bildirimi gibi "zor" örnekler).
- **Sentetik**: şablon üretimi `source="sentetik"` ile ayrı işaretlidir; değerlendirmede ayrıca "sadece gerçek veri" skoru raporlanır.

## Anonimleştirme

Telefon (`<TELEFON>`), IBAN (`<IBAN>`), geçerli TCKN (`<TCKN>`), hitap sonrası isim ve sitenin maskelediği isimler (`<AD>`), e-posta (`<EPOSTA>`) ve tüm linkler (`<URL>`) maskelenir. Yayın öncesi otomatik PII taraması yapılır (`python run.py pii`). Ham şikayet metinleri, şikayet linkleri ve kullanıcı adları yayınlanmaz.

## Bilinen sınırlar

- Ayıklama kural tabanlıdır; kontrolden sonra da bazı örnekler eksik kesilmiş olabilir.
- Smishing örnekleri şikayet edilen mesajlarla sınırlıdır (seçim yanlılığı).
- Sentetik normal mesajlar gerçek dağılımı tam yansıtmaz.

## Lisans ve kullanım

CC BY-NC 4.0. Araştırma ve eğitim amaçlıdır; ticari kullanım için uygun değildir. Kaynak atfı: Şikayetvar kullanıcı şikayetleri.
