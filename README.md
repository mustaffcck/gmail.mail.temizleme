# Gmail Temizleyici

Gmail'deki **tüm mailleri** (okunmuş ve okunmamış) tarar, kategorilere ayırır, gereksiz olanları
önerir ve **senin seçtiğin** kategorileri çöp kutusuna taşır. **Yapay zeka (Gemini) desteği isteğe bağlıdır.**

- Giriş **sadece Gmail uygulama şifresiyle** yapılır; Google Cloud kurulumu gerekmez.
- **CMD menüsü** ile yönetilir: `BASLAT.bat`'a çift tıkla, numarayı seç.
- Sonuçlar **tablo** halinde: kategori, toplam, okunmamış, önerilen, korunan, nereden geldiği.
- Sen kategori seçip onay vermeden hiçbir şey taşınmaz; mailler kalıcı silinmez, çöp kutusuna gider.
- Yapay zekasız kullanım için **ek paket gerekmez**. Ücretsizdir.

## Kurulum (2 dakika)

1. [Python](https://www.python.org/downloads/) kurulu olsun (kurarken **Add python.exe to PATH** işaretli).
2. Google hesabında **2 adımlı doğrulama** açık olsun: https://myaccount.google.com/signinoptions/twosv
3. **Uygulama şifresi** oluştur: https://myaccount.google.com/apppasswords
   Bir isim yaz (ör. `Gmail Temizleyici`) → çıkan **16 haneli şifreyi** kopyala.
4. Bu depoyu indir (**Code → Download ZIP**), klasörü aç ve **`BASLAT.bat`**'a çift tıkla.

## Giriş

Her açılışta sırayla sorulur:

1. **Gmail adresi** (bir kere yazınca hatırlanır, Enter ile geçilir)
2. **Uygulama şifresi** — yazarken **ilk ve son iki karakter görünür**, arası yıldızlı olur
3. **Yapay zeka desteği kullanılsın mı? (e/h)** — "e" dersen **Gemini API anahtarı** da elle
   istenir (ücretsiz: https://aistudio.google.com/apikey), aynı şekilde maskeli görünür ve hemen doğrulanır

```
Uygulama şifresi: ab************yz  (16/16)
Yapay zeka desteği kullanılsın mı? (e/h): e
Gemini API anahtarı (boş = vazgeç): AI*************************************xQ
Gemini bağlandı.
```

Şifre ve anahtar **hiçbir dosyaya yazılmaz ve otomatik çekilmez**; sadece program açıkken hafızada durur.

> Adres alanına sadece e-posta yazılır; şifre yazılırsa program reddeder.
> `getaddrinfo failed` hatası internet/DNS sorunudur: bağlantını, VPN/proxy'yi kontrol et.
>
> Normal Gmail şifren **çalışmaz**. Şirket/okul hesaplarında ya da "Gelişmiş Koruma" açık
> hesaplarda uygulama şifresi alınamayabilir; bu program o hesaplarda çalışmaz.

## Menü

```
  1) Tara: tüm mailleri kategorize et, tabloda göster, istediğin kategorileri sil
  2) Son temizliği geri al
  3) Temizlik geçmişi
  4) Ayarlar (tarih, eşik, limit, yapay zeka)
  5) Korunan gönderenler
  6) Giriş yap / hesap değiştir
  7) Bağlantıyı test et
  8) Nasıl karar veriyor? (koruma ve eşik)
  9) Uygulama şifresi nasıl alınır?
  0) Çıkış
```

### Tarama sonucu

```
  TARAMA SONUCU: 412 mail kategorize edildi | okunmamış 96 | önerilen 158 | korunan 37 | eşik 4

  Seç │ No │ Kategori    │ Toplam │ Okunmamış │ Önerilen │ Korunan │ Nereden geliyor          │ Örnek konu
  ────┼────┼─────────────┼────────┼───────────┼──────────┼─────────┼──────────────────────────┼──────────────────────
  [x] │  1 │ Reklamlar   │    120 │        41 │      112 │       2 │ trendyol.com (38), n11.… │ Sepetinde %50 indirim
  [ ] │  2 │ Sosyal      │     35 │        12 │       30 │       0 │ linkedin.com (20) +3     │ 5 yeni bildirim
  [ ] │  3 │ Bildirimler │     80 │        10 │        9 │      21 │ getir.com (14), banka.…  │ Haftalık özetiniz
  [ ] │  4 │ Bültenler   │     22 │        15 │       7 │       0 │ medium.com (9) +4        │ Daily digest
  [ ] │  5 │ Birincil    │    155 │        18 │        0 │      14 │ gmail.com (60) +40       │ Yarınki toplantı

  Silme modu : ÖNERİLENLER (sadece önerilen mailler)
  Seçili     : 1 kategori  ->  112 mail silinecek
```

| Komut | Ne yapar |
|---|---|
| `1` / `1,3` / `1-4` | Kategori seç / seçimi kaldır |
| `t` / `y` | Tümünü seç / seçimi temizle |
| `d 2` | 2. kategorinin detayı: gönderenler, mailler, puan ve koruma nedenleri |
| `m` | Silme modu: **önerilenler** (varsayılan) ya da **tümü** (korunanlar hariç) |
| `p` | Koruma modunu kapat / aç (kapalıyken korunanlar da silinebilir) |
| `?` | Koruma ve eşik açıklaması |
| `s` | Seçili kategorileri çöp kutusuna taşı (onay ister) |
| `0` | Hiçbir şey taşımadan çık |

**Detay ekranında** her gönderenin kaç maili, kaçının okunmamış olduğu ve kaçının silineceği görünür.
Gönderenin numarasını yazınca mailleri; her mailin **puanı, neden önerildiği ya da neden korunduğu**
listelenir. `h 3` ile gönderen/mail eklenip çıkarılır, `k 3` ile gönderen kalıcı olarak korunur.

## Nasıl karar veriyor?

**Kategoriler:** Reklamlar, Sosyal, Bildirimler, Forumlar (Gmail'in kendi sekmeleri), Bültenler
(Birincil'de olup abonelikten çıkma linki olanlar), Birincil (geri kalan kişisel mailler).

**Koruma (varsayılan açık) — şunlara dokunulmaz:**
- Korunan gönderenler listesi (menü 5)
- Yıldızlı mailler
- Gmail'in "önemli" olarak işaretledikleri
- Konusunda fatura, ödeme, dekont, şifre, parola, doğrulama, güvenlik, sipariş, kargo, randevu,
  sözleşme, e-devlet, vergi, maaş, invoice, receipt, payment, password, verification, security,
  otp, order, ticket, bilet geçenler

**Koruma modunu kapatma:** Ayarlar > `7` ya da tarama ekranında `p` ile kapatılabilir (uyarı ve onay
ister). Kapalıyken yukarıdaki korunan mailler de normal mail gibi puanlanır: eşiği geçerse önerilir,
`TÜMÜ` modunda hepsi silinir. Silme onayında kaç tanesinin normalde korunan mail olduğu ayrıca yazılır.
Sadece o oturum için geçerlidir; program **her açılışta koruma AÇIK** başlar. Komut satırında: `--korumasiz`.

**Puan — korunmayan her maile:**

| Durum | Puan |
|---|---|
| Reklamlar sekmesi | +3 |
| Sosyal sekmesi | +2 |
| Forumlar / Bildirimler sekmesi | +1 |
| Hiç açılmamış (okunmamış) | +1 |
| Abonelikten çıkma linki var | +2 |
| Gönderen no-reply, newsletter, info@ vb. | +1 |
| Konuda "indirim", "kampanya", "%50" vb. | +2 |

**Eşik (varsayılan 4):** puanı eşiğe eşit ya da büyük olan mail **önerilen** olur. Eşiği yükseltirsen
daha az mail önerilir. Örnek: reklam sekmesi (3) + okunmamış (1) = 4 → önerilir; Birincil'de
okunmamış kişisel mail (1) → önerilmez.

**Yapay zeka (açıksa):** korunmayan ve en az bir reklam/bildirim işareti taşıyan maillerde
"önerilen" kararını Gemini verir, gerekçesi tabloda görünür. İşaretsiz kişisel mailler ve korunanlar
Gemini'ye hiç gönderilmez. Ücretsiz katmanda Google gönderilen verileri ürünlerini geliştirmek için
kullanabilir; istemiyorsan yapay zekayı kapalı bırak.

## Komut satırı

Argümansız çalıştırınca menü açılır. Argüman verilirse doğrudan çalışır:

| Komut | Ne yapar |
|---|---|
| `python gmail_temizleyici.py --deneme` | Tabloyu ve önerilenleri listeler, taşımaz |
| `python gmail_temizleyici.py --temizle` | Tablo gösterir, seçtiğin kategorileri taşır |
| `python gmail_temizleyici.py --gun 60 --esik 5 --limit 2000` | Farklı ayarlarla tara (`--gun 0` = hepsi) |
| `python gmail_temizleyici.py --koru "banka.com,okul.edu.tr"` | Ek korunan gönderenler |
| `python gmail_temizleyici.py --gemini` | Yapay zeka destekli (anahtar elle sorulur) |
| `python gmail_temizleyici.py --temizle --evet` | Onay sormadan tüm önerilenleri taşı |
| `python gmail_temizleyici.py --deneme --korumasiz` | Koruma kapalıyken neyin silineceğini gör |
| `python gmail_temizleyici.py --geri-al` | Son temizliği geri al |

## Geri alma ve güvenlik

- Her temizlik `gmail_geri_al_kaydi.json` dosyasına yazılır; **Son temizliği geri al** mailleri
  çöpten Gelen Kutusu'na döndürür. Gmail çöp kutusunu 30 günde bir boşaltır.
- Uygulama şifresi ve Gemini anahtarı hiçbir dosyaya yazılmaz.
- `ayarlar.json` ve `gmail_geri_al_kaydi.json` kişiseldir; `.gitignore` sayesinde depoya gitmez.
- Uygulama şifresini istediğin an https://myaccount.google.com/apppasswords adresinden silebilirsin.
