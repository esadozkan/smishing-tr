"""Hazır kalıplardan örnek SMS üretir (gerçek veride az olan türler için).

Bunlar `source="sentetik"` diye ayrı işaretlenir ve oranları veri kartında yazar.
Normal örneklerde özellikle kafa karıştırıcı olanlar var: link içeren gerçek banka/kargo mesajları gibi.
"""
from __future__ import annotations

import random

BANKS = ["Garanti BBVA", "Akbank", "Yapı Kredi", "İş Bankası", "Ziraat Bankası", "VakıfBank", "Halkbank", "QNB", "DenizBank", "Enpara.com"]
BANK_DOMAINS = {"Garanti BBVA": "garantibbva.com.tr", "Akbank": "akbank.com", "Yapı Kredi": "yapikredi.com.tr",
                "İş Bankası": "isbank.com.tr", "Ziraat Bankası": "ziraatbank.com.tr", "VakıfBank": "vakifbank.com.tr",
                "Halkbank": "halkbank.com.tr", "QNB": "qnb.com.tr", "DenizBank": "denizbank.com", "Enpara.com": "enpara.com"}
CARGO = {"Yurtiçi Kargo": "yurticikargo.com", "Aras Kargo": "araskargo.com.tr", "MNG Kargo": "mngkargo.com.tr",
         "PTT Kargo": "ptt.gov.tr", "Sürat Kargo": "suratkargo.com.tr", "HepsiJET": "hepsijet.com", "Trendyol Express": "trendyol.com"}
SHOPS = ["Trendyol", "Hepsiburada", "Amazon", "Migros", "A101", "LC Waikiki", "Getir", "Yemeksepeti", "n11"]
OPERATORS = ["Turkcell", "Vodafone", "Türk Telekom"]
FAKE_TLDS = ["xyz", "top", "info", "online", "site", "live", "net", "click", "shop", "icu"]
SHORT = ["bit.ly", "cutt.ly", "t.ly", "rb.gy", "shorturl.at", "tinyurl.com"]


def _code(r: random.Random, n: int = 6) -> str:
    return "".join(r.choice("0123456789") for _ in range(n))


def _amount(r: random.Random) -> str:
    return f"{r.randint(15, 9500)},{r.choice(['00', '50', '90', '99'])}"


def _date(r: random.Random) -> str:
    return f"{r.randint(1, 28):02d}.{r.randint(1, 12):02d}.2026"


def _fake_url(r: random.Random, hint: str) -> str:
    if r.random() < 0.35:
        return f"https://{r.choice(SHORT)}/{''.join(r.choice('abcdefghjkmnpqrstuvwxyz23456789') for _ in range(6))}"
    sep = r.choice(["-", "", "."])
    word = r.choice(["takip", "odeme", "basvuru", "dogrula", "guncelle", "iade", "online", "tr"])
    return f"{r.choice(['https://', 'http://', 'www.', ''])}{hint}{sep}{word}.{r.choice(FAKE_TLDS)}"


def normal_templates(r: random.Random) -> list[str]:
    bank = r.choice(BANKS)
    cargo, cdom = r.choice(list(CARGO.items()))
    shop = r.choice(SHOPS)
    op = r.choice(OPERATORS)
    code = _code(r)
    return [
        f"{code} tek kullanımlık şifrenizdir. Bu şifreyi banka çalışanları dahil kimseyle paylaşmayınız. {bank}",
        f"{bank} kartınızla {_date(r)} tarihinde {shop} işyerinden {_amount(r)} TL harcama yapılmıştır. Bilginiz dışındaysa 444 numarayı arayınız.",
        f"{shop} siparişiniz {cargo}'ya teslim edilmiştir. Takip no: {_code(r, 10)}. Gönderinizi {cdom} adresinden takip edebilirsiniz.",
        f"Sayın müşterimiz, {_code(r, 12)} numaralı gönderiniz bugün dağıtıma çıkmıştır. {cargo}",
        f"{cargo}: {_code(r, 10)} takip numaralı gönderiniz şubemize ulaşmıştır. Detay: https://www.{cdom}",
        f"{op} faturanız {_amount(r)} TL'dir. Son ödeme tarihi {_date(r)}. Faturanızı uygulamamızdan ödeyebilirsiniz.",
        f"MHRS randevunuz {_date(r)} saat {r.randint(8, 16)}:{r.choice(['00', '15', '30', '45'])} için oluşturulmuştur. Randevunuza gidemeyecekseniz iptal ediniz.",
        f"e-Devlet Kapısı doğrulama kodunuz: {code}. Bu kodu kimseyle paylaşmayınız.",
        f"{shop} hesabınıza giriş için doğrulama kodunuz: {code}",
        f"{bank} hesabınıza {_amount(r)} TL havale gelmiştir. Mevcut bakiye bilgisi için mobil uygulamanızı kullanabilirsiniz.",
        f"{shop}'da hafta sonuna özel %{r.choice([10, 20, 30, 40])} indirim seni bekliyor! Ret için RET yazıp 3{_code(r, 3)}'e gönder. Mersis: 0{_code(r, 15)}",
        f"{bank} kredi kartı ekstreniz kesilmiştir. Dönem borcu {_amount(r)} TL, son ödeme {_date(r)}. Detaylar {BANK_DOMAINS[bank]} ve mobil şubede.",
        f"{op}: Paketinizin %80'ini kullandınız. Ek paket için uygulamayı kullanabilirsiniz.",
        f"Siparişiniz hazırlanıyor, kuryemiz yaklaşık {r.randint(15, 45)} dakika içinde kapınızda olacak. {shop}",
        f"Aidat ödemeniz alınmıştır. Teşekkür ederiz. {r.choice(['Site Yönetimi', 'Apartman Yönetimi'])}",
        f"Vergi borcunuz bulunmamaktadır. Gelir İdaresi Başkanlığı. Bilgi için gib.gov.tr",
        f"{op}: Yurt dışı paketiniz tanımlanmıştır. İyi yolculuklar dileriz.",
    ]


def smishing_templates(r: random.Random) -> list[str]:
    bank = r.choice(BANKS)
    cargo, _ = r.choice(list(CARGO.items()))
    op = r.choice(OPERATORS)
    amt = _amount(r)
    return [
        f"{cargo}: Gönderiniz adres bilgisi eksik olduğu için depoda bekletilmektedir. Adresinizi güncellemek için: {_fake_url(r, 'kargo')}",
        f"PTT: {_code(r, 10)} numaralı gönderinizin gümrük ücreti {amt} TL ödenmemiştir. 24 saat içinde ödenmezse iade edilecektir {_fake_url(r, 'ptt')}",
        f"e-Devlet: Adınıza {amt} TL tazminat ödemesi tanımlanmıştır. Başvuru için son gün bugün: {_fake_url(r, 'edevlet')}",
        f"Sayın vatandaşımız, adınıza düzenlenen trafik cezası ödenmediği için icra işlemi başlatılacaktır. Ödeme: {_fake_url(r, 'turkiye')}",
        f"{bank}: Hesabınız güvenlik nedeniyle askıya alınmıştır. Bilgilerinizi doğrulamak için {_fake_url(r, 'banka')} adresine giriş yapınız.",
        f"Değerli müşterimiz {bank} kartınıza {r.randint(500, 5000)} TL bonus puan tanımlanmıştır. Son kullanım {_date(r)}. Hemen kullan: {_fake_url(r, 'bonus')}",
        f"Tebrikler! {op} çekilişinde iPhone kazandınız. Kargo ücretini ödeyip hediyenizi almak için tıklayın {_fake_url(r, op.lower().replace(' ', ''))}",
        f"GİB: {amt} TL vergi iadeniz bulunmaktadır. İade için IBAN bilgilerinizi girin: {_fake_url(r, 'gib')}",
        f"HGS bakiyeniz yetersiz olduğundan {amt} TL cezalı geçiş tespit edilmiştir. Ceza yazılmaması için ödeyin: {_fake_url(r, 'hgs')}",
        f"Sn. müşterimiz, e-tebligatınıza ilişkin süre sona ermiştir. Mağduriyet yaşamamak için acilen irtibata geçiniz.",
        f"{op}: Faturanızdan fazla tahsilat yapılmıştır. {amt} TL iadenizi almak için {_fake_url(r, 'iade')}",
        f"SGK: Emeklilik maaş promosyonunuz {amt} TL olarak belirlenmiştir. Almak için başvurun {_fake_url(r, 'sgk')}",
    ]


def generate(n_normal: int, n_smishing: int, seed: int = 42) -> list[dict]:
    r = random.Random(seed)
    rows = []
    for _ in range(n_normal):
        t = r.choice(normal_templates(r))
        rows.append({"text": t, "label": "normal", "source": "sentetik"})
    for _ in range(n_smishing):
        t = r.choice(smishing_templates(r))
        rows.append({"text": t, "label": "smishing", "source": "sentetik"})
    return rows
