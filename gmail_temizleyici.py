import argparse
import email
import getpass
import imaplib
import json
import os
import re
import socket
import subprocess
import sys
import textwrap
import time
import webbrowser
from collections import Counter
from datetime import datetime
from email.header import decode_header, make_header
from email.utils import parseaddr
from pathlib import Path
KLASOR = Path(__file__).resolve().parent
GERI_AL_DOSYASI = KLASOR / 'gmail_geri_al_kaydi.json'
AYAR_DOSYASI = KLASOR / 'ayarlar.json'
IMAP_SUNUCU = 'imap.gmail.com'
PARCA_BOYU = 100
UYGULAMA_SIFRESI_ADRESI = 'https://myaccount.google.com/apppasswords'
GEMINI_ANAHTAR_ADRESI = 'https://aistudio.google.com/apikey'
VARSAYILAN_AYARLAR = {'eposta': '', 'gun': 0, 'esik': 4, 'limit': 1000, 'koru': [], 'gemini_model': 'gemini-3.5-flash-lite'}
GEMINI_MODELLERI = ['gemini-3.5-flash-lite', 'gemini-3.5-flash', 'gemini-3.1-flash-lite']
SEKME_ADLARI = {'CATEGORY_PROMOTIONS': 'Reklamlar', 'CATEGORY_SOCIAL': 'Sosyal', 'CATEGORY_UPDATES': 'Bildirimler', 'CATEGORY_FORUMS': 'Forumlar'}
KATEGORI_SIRASI = ['Reklamlar', 'Sosyal', 'Bildirimler', 'Forumlar', 'Bültenler', 'Birincil']
ETIKET_SORGULARI = {'CATEGORY_PROMOTIONS': 'category:promotions', 'CATEGORY_SOCIAL': 'category:social', 'CATEGORY_UPDATES': 'category:updates', 'CATEGORY_FORUMS': 'category:forums', 'STARRED': 'is:starred', 'IMPORTANT': 'is:important'}
ETIKET_PUANLARI = {'CATEGORY_PROMOTIONS': 3, 'CATEGORY_SOCIAL': 2, 'CATEGORY_FORUMS': 1, 'CATEGORY_UPDATES': 1, 'UNREAD': 1}
ETIKET_ACIKLAMALARI = {'CATEGORY_PROMOTIONS': 'reklam sekmesi +3', 'CATEGORY_SOCIAL': 'sosyal sekmesi +2', 'CATEGORY_FORUMS': 'forum sekmesi +1', 'CATEGORY_UPDATES': 'bildirim sekmesi +1', 'UNREAD': 'okunmamış +1'}
PUAN_TABLOSU = [('Reklamlar sekmesinde', 3), ('Sosyal sekmesinde', 2), ('Forumlar ya da Bildirimler sekmesinde', 1), ('Hiç açılmamış (okunmamış)', 1), ('Abonelikten çıkma (unsubscribe) linki var', 2), ('Gönderen no-reply, newsletter, info@ vb.', 1), ('Konuda indirim, kampanya, %50 gibi reklam dili', 2)]
TOPLU_GONDEREN = re.compile('no-?reply|do-?not-?reply|newsletter|bulten|bülten|kampanya|marketing|promo|info@|news@|notifications?@|mailer', re.I)
REKLAM_DILI = re.compile('indirim|kampanya|fırsat|firsat|kupon|%\\s?\\d+|\\d+\\s?%|son gün|kaçırma|bedava|hediye|özel teklif|yeni sezon|sale|deal|offer|discount|newsletter|bülten|webinar', re.I)
ONEMLI_KELIMELER = ['fatura', 'ödeme', 'odeme', 'dekont', 'şifre', 'sifre', 'parola', 'doğrulama', 'dogrulama', 'güvenlik', 'guvenlik', 'sipariş', 'siparis', 'kargo', 'randevu', 'sözleşme', 'sozlesme', 'e-devlet', 'vergi', 'maaş', 'invoice', 'receipt', 'payment', 'password', 'verification', 'security', 'otp', 'order', 'ticket', 'bilet']
ONEMLI_DESEN = re.compile('|'.join(map(re.escape, ONEMLI_KELIMELER)), re.I)
TEMEL_SORGU = '-in:trash -in:spam -in:chats'
SILINECEK_DURUMLAR = ('silinecek', 'eklendi')
KORUMA = {'acik': True}
GEMINI_PARCA_BOYU = 50
GEMINI_BEKLEME = 7
GEMINI_DENEME_SAYISI = 3
GEMINI_KOMUTU = 'Sen bir e-posta temizlik asistanısın. Aşağıdaki her mail için, kullanıcının\ngelen kutusunda tutmasına gerek olmayan bir mail mi (reklam, kampanya, bülten, sosyal medya\nbildirimi, otomatik pazarlama, önemsiz otomatik bildirim) karar ver.\nKişisel yazışmalar, iş, okul, banka, fatura, ödeme, sipariş, kargo, güvenlik, hesap,\nrandevu ve resmi kurum mailleri gereksiz DEĞİLDİR. Emin değilsen "gereksiz": false de.\nSadece şu biçimde JSON dizi döndür, başka hiçbir şey yazma:\n[{"no": 0, "gereksiz": true, "neden": "en fazla 6 kelime"}]\nMailler (her satır bir JSON):\n'

class TemizleyiciHatasi(Exception):
    pass

class EksikPaketHatasi(TemizleyiciHatasi):

    def __init__(self, paketler, ozellik):
        self.paketler = paketler
        super().__init__(f"{ozellik} için eksik paket. Kurmak için:\n  {Path(sys.executable).name} -m pip install {' '.join(paketler)}")

def ilerleme_yaz(sayi, toplam):
    print(f'\r  {min(sayi, toplam)}/{toplam}', end='', flush=True)

def baslik_coz(metin):
    try:
        return str(make_header(decode_header(metin)))
    except Exception:
        return metin

def maskele(metin):
    return metin if len(metin) <= 4 else metin[:2] + '*' * (len(metin) - 4) + metin[-2:]

def gizli_sor(soru, uygulama_sifresi_mi=True):
    try:
        import msvcrt
    except ImportError:
        metin = getpass.getpass(soru)
        return metin.replace(' ', '') if uygulama_sifresi_mi else metin
    print(soru, end='', flush=True)
    karakterler, onceki_uzunluk = ([], 0)
    while True:
        veri = msvcrt.getwch()
        if veri in ('\r', '\n'):
            print()
            return ''.join(karakterler)
        if veri == '\x03':
            raise KeyboardInterrupt
        if veri in ('\x00', 'à'):
            msvcrt.getwch()
            continue
        if veri == '\x08':
            if karakterler:
                karakterler.pop()
        elif veri == ' ' and uygulama_sifresi_mi:
            continue
        elif veri.isprintable():
            karakterler.append(veri)
        gorunen = maskele(''.join(karakterler)) + (f'  ({len(karakterler)}/16)' if uygulama_sifresi_mi else '')
        print('\r' + soru + gorunen + ' ' * max(0, onceki_uzunluk - len(gorunen)), end='', flush=True)
        print('\r' + soru + gorunen, end='', flush=True)
        onceki_uzunluk = len(gorunen)

def eposta_gecerli_mi(e):
    return bool(re.fullmatch('[^@\\s]+@[^@\\s]+\\.[^@\\s]+', e or ''))

def evet_mi(soru):
    return input(soru + ' (e/h): ').strip().lower() in ('e', 'evet', 'y', 'yes')

def paket_kur(paketler):
    print(f"Kuruluyor: {' '.join(paketler)}")
    if subprocess.run([sys.executable, '-m', 'pip', 'install', *paketler]).returncode != 0:
        raise TemizleyiciHatasi('Paket kurulumu başarısız oldu.')

def kisalt(metin, sayi):
    metin = ' '.join(str(metin).split())
    return metin[:sayi - 1] + '…' if len(metin) > sayi else metin.ljust(sayi)

def ayarlari_oku():
    ayar = dict(VARSAYILAN_AYARLAR)
    if AYAR_DOSYASI.exists():
        try:
            ayar.update(json.loads(AYAR_DOSYASI.read_text(encoding='utf-8')))
        except Exception:
            print(f'  ! {AYAR_DOSYASI.name} okunamadı, varsayılan ayarlar kullanılıyor.')
    return ayar

def ayarlari_kaydet(ayar):
    AYAR_DOSYASI.write_text(json.dumps(ayar, ensure_ascii=False, indent=2), encoding='utf-8')

def tarih_metni(gun):
    return 'tüm tarihler' if gun <= 0 else f'{gun} günden eski'

class ImapBaglantisi:
    ad = 'imap'

    def __init__(self, adres, sifre):
        print(f'{IMAP_SUNUCU} adresine bağlanılıyor...')
        for deneme in range(2):
            try:
                self.imap = imaplib.IMAP4_SSL(IMAP_SUNUCU)
                break
            except OSError as e:
                if deneme == 0:
                    print('Bağlanılamadı, 3 saniye sonra tekrar deneniyor...')
                    time.sleep(3)
                    continue
                dns_hatasi = 'getaddrinfo' in str(e) or isinstance(e, socket.gaierror)
                raise TemizleyiciHatasi(("İnternet bağlantısı yok ya da DNS çalışmıyor: imap.gmail.com adresi bulunamadı.\n  - Wi-Fi / kablo bağlantını kontrol et, bir web sitesi açılıyor mu bak.\n  - VPN, proxy ya da güvenlik duvarı varsa kapatıp tekrar dene.\n  - Olmazsa CMD'de: ipconfig /flushdns" if dns_hatasi else "Gmail'e bağlanılamadı (internet bağlantısı ya da güvenlik duvarı?).") + f'\n  Ayrıntı: {e}')
        try:
            self.imap.login(adres, sifre)
        except imaplib.IMAP4.error:
            raise TemizleyiciHatasi(f'Giriş başarısız.\n  - Normal Gmail şifren değil, 16 haneli UYGULAMA ŞİFRESİ gerekir:\n    {UYGULAMA_SIFRESI_ADRESI}\n  - Bunun için hesabında 2 adımlı doğrulama açık olmalı.\n  - Adresi doğru yazdığından emin ol.')
        self.hesap = adres
        self.tum_mailler_klasoru = self.klasor_bul('\\All')
        self.cop_klasoru = self.klasor_bul('\\Trash')
        self.son_sorgu = ''
        print('Bağlandı.')

    def klasor_bul(self, bayrak):
        _, satirlar = self.imap.list()
        for metin in satirlar:
            metin = metin.decode(errors='replace') if isinstance(metin, bytes) else str(metin)
            baglanti = re.match('\\((.*?)\\)', metin)
            if baglanti and bayrak in baglanti.group(1).split():
                return metin.rsplit(' "/" ', 1)[1]
        raise TemizleyiciHatasi(f"Gmail'de {bayrak} klasörü bulunamadı (Gmail ayarları > IMAP'te gizlenmiş olabilir).")

    @staticmethod
    def tirnakla(metin):
        return '"' + metin.replace('\\', '\\\\').replace('"', '\\"') + '"'

    def ara(self, sorgu):
        durum, cevap = self.imap.uid('SEARCH', 'X-GM-RAW', self.tirnakla(sorgu))
        return [uid.decode() for uid in cevap[0].split()] if durum == 'OK' and cevap and cevap[0] else []

    def canli_mi(self):
        try:
            return self.imap.noop()[0] == 'OK'
        except Exception:
            return False

    def mailleri_bul(self, sorgu, limit):
        self.son_sorgu = sorgu
        self.imap.select(self.tum_mailler_klasoru)
        return self.ara(sorgu)[-limit:]

    def bilgileri_al(self, uid_listesi):
        uid_kumesi = set(uid_listesi)
        uid_etiketleri = {}
        for etiketler, etiket_sorgusu in ETIKET_SORGULARI.items():
            for uid in self.ara(f'{self.son_sorgu} {etiket_sorgusu}'):
                if uid in uid_kumesi:
                    uid_etiketleri.setdefault(uid, []).append(etiketler)
        sonuc = []
        for i in range(0, len(uid_listesi), PARCA_BOYU):
            durum, cevap = self.imap.uid('FETCH', ','.join(uid_listesi[i:i + PARCA_BOYU]), '(X-GM-MSGID FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT LIST-UNSUBSCRIBE)])')
            for j, uyg in enumerate(cevap if durum == 'OK' else []):
                if not isinstance(uyg, tuple):
                    continue
                sonraki = cevap[j + 1] if j + 1 < len(cevap) and isinstance(cevap[j + 1], bytes) else b''
                basliklar = (uyg[0] + b' ' + sonraki).decode(errors='replace')
                uid_eslesme, msgid_eslesme = (re.search('UID (\\d+)', basliklar), re.search('X-GM-MSGID (\\d+)', basliklar))
                if not uid_eslesme or not msgid_eslesme:
                    continue
                bayraklar = re.search('FLAGS \\((.*?)\\)', basliklar)
                mesaj = email.message_from_string(uyg[1].decode('utf-8', errors='replace'))
                etiketler = list(uid_etiketleri.get(uid_eslesme.group(1), []))
                if not bayraklar or '\\Seen' not in bayraklar.group(1):
                    etiketler.append('UNREAD')
                sonuc.append({'id': msgid_eslesme.group(1), 'uid': uid_eslesme.group(1), 'etiketler': etiketler, 'kimden': baslik_coz(mesaj.get('From', '')), 'konu': baslik_coz(mesaj.get('Subject', '')) or '(konusuz)', 'abonelik': mesaj.get('List-Unsubscribe') is not None})
            ilerleme_yaz(i + PARCA_BOYU, len(uid_listesi))
        print()
        return sonuc

    def cope_tasi(self, mailler):
        self.imap.select(self.tum_mailler_klasoru)
        hatalar = {}
        for i in range(0, len(mailler), PARCA_BOYU):
            parca = mailler[i:i + PARCA_BOYU]
            durum, cevap = self.imap.uid('MOVE', ','.join((mail['uid'] for mail in parca)), self.cop_klasoru)
            if durum != 'OK':
                hatalar.update({mail['id']: cevap for mail in parca})
            ilerleme_yaz(i + PARCA_BOYU, len(mailler))
        print()
        return hatalar

    def gelen_kutusuna_al(self, kimlikler):
        self.imap.select(self.cop_klasoru)
        hatalar = {}
        for sayi, kayitlar in enumerate(kimlikler, 1):
            durum, cevap = self.imap.uid('SEARCH', 'X-GM-MSGID', kayitlar)
            uid = cevap[0].decode().split() if durum == 'OK' and cevap and cevap[0] else []
            if not uid:
                hatalar[kayitlar] = 'çöp kutusunda bulunamadı (30 gün geçmiş olabilir)'
            else:
                durum, cevap = self.imap.uid('MOVE', ','.join(uid), 'INBOX')
                if durum != 'OK':
                    hatalar[kayitlar] = cevap
            ilerleme_yaz(sayi, len(kimlikler))
        print()
        return hatalar

    def kapat(self):
        try:
            self.imap.logout()
        except Exception:
            pass

def gemini_baglan(anahtar, model):
    try:
        from google import genai
    except ImportError:
        raise EksikPaketHatasi(['google-genai'], 'Yapay zeka (Gemini) desteği')
    if not anahtar:
        raise TemizleyiciHatasi('Gemini anahtarı girilmedi.')
    print('Gemini anahtarı doğrulanıyor...')
    istemci = genai.Client(api_key=anahtar)
    try:
        next(iter(istemci.models.list(config={'page_size': 1})), None)
    except Exception as e:
        raise TemizleyiciHatasi(f'Gemini anahtarı geçersiz ya da bağlanılamadı: {str(e)[:200]}\n  Ücretsiz anahtar: {GEMINI_ANAHTAR_ADRESI}')
    print('Gemini bağlandı.')
    return (istemci, model)

def gemini_degerlendir(gemini, mailler):
    from google.genai import types
    istemci, model = gemini
    kararlar, denenen_modeller = ({}, set())
    print(f'Yapay zeka ({model}) {len(mailler)} maili değerlendiriyor...')
    for i in range(0, len(mailler), GEMINI_PARCA_BOYU):
        parca_listesi = mailler[i:i + GEMINI_PARCA_BOYU]
        satirlar = '\n'.join((json.dumps({'no': j, 'kimden': mail['kimden'], 'konu': mail['konu'], 'sekme': kategori_bul(mail), 'abonelik_linki': mail['abonelik']}, ensure_ascii=False) for j, mail in enumerate(parca_listesi)))
        if i:
            time.sleep(GEMINI_BEKLEME)
        try:
            for deneme in range(GEMINI_DENEME_SAYISI + 1):
                try:
                    ai_cevabi = istemci.models.generate_content(model=model, contents=GEMINI_KOMUTU + satirlar, config=types.GenerateContentConfig(response_mime_type='application/json', temperature=0))
                    break
                except Exception as e:
                    model_yok = 'NOT_FOUND' in str(e) or '404' in str(e)
                    yedek_model = next((aday for aday in GEMINI_MODELLERI if aday != model and aday not in denenen_modeller), None)
                    if model_yok and yedek_model:
                        print(f'\n  … {model} artık kullanılamıyor, {yedek_model} deneniyor')
                        denenen_modeller.add(model)
                        model = yedek_model
                        continue
                    kota_doldu = '429' in str(e) or 'RESOURCE_EXHAUSTED' in str(e)
                    if not kota_doldu or deneme == GEMINI_DENEME_SAYISI:
                        raise
                    print(f'\n  … ücretsiz kota sınırı, {30 * (deneme + 1)} sn bekleniyor')
                    time.sleep(30 * (deneme + 1))
            for veri in json.loads(ai_cevabi.text):
                j = int(veri['no'])
                if 0 <= j < len(parca_listesi):
                    kararlar[parca_listesi[j]['id']] = (veri.get('gereksiz') is True, str(veri.get('neden', ''))[:60])
        except Exception as e:
            print(f'\n  ! Yapay zeka hatası: {str(e)[:200]}\n    Bu {len(parca_listesi)} mail için kural puanı kullanılacak.')
        ilerleme_yaz(i + GEMINI_PARCA_BOYU, len(mailler))
    print()
    return kararlar

def kategori_bul(mail):
    return next((ad for e, ad in SEKME_ADLARI.items() if e in mail['etiketler']), 'Bültenler' if mail['abonelik'] else 'Birincil')

def puanla(mail, korunanlar):
    gonderen = mail['kimden'].lower()
    komut = next((oge for oge in korunanlar if oge in gonderen), None)
    onemli_eslesme = ONEMLI_DESEN.search(mail['konu'])
    if komut:
        koruma_nedeni = f'korunan gönderen ({komut})'
    elif 'STARRED' in mail['etiketler']:
        koruma_nedeni = 'yıldızlı mail'
    elif 'IMPORTANT' in mail['etiketler']:
        koruma_nedeni = "Gmail 'önemli' işaretlemiş"
    elif onemli_eslesme:
        koruma_nedeni = f"konuda önemli kelime: '{onemli_eslesme.group(0).lower()}'"
    else:
        koruma_nedeni = None
    parca, sayi = (0, [])
    for e, deger in ETIKET_PUANLARI.items():
        if e in mail['etiketler']:
            parca += deger
            sayi.append(ETIKET_ACIKLAMALARI[e])
    if mail['abonelik']:
        parca += 2
        sayi.append('abonelik linki +2')
    if TOPLU_GONDEREN.search(mail['kimden']):
        parca += 1
        sayi.append('toplu gönderen +1')
    if REKLAM_DILI.search(mail['konu']):
        parca += 2
        sayi.append('reklam dili +2')
    return (parca, sayi, koruma_nedeni)

def reklam_isareti_var(oge):
    return oge['puan'] - (1 if 'UNREAD' in oge['m']['etiketler'] else 0) > 0

def tara(baglanti, gun, limit, esik, korunanlar, gemini=None):
    sorgu = TEMEL_SORGU + (f' older_than:{gun}d' if gun > 0 else '')
    print(f'Mailler aranıyor ({tarih_metni(gun)}, en fazla {limit})...')
    kimlikler = baglanti.mailleri_bul(sorgu, limit)
    if not kimlikler:
        return []
    print(f'{len(kimlikler)} mail bulundu, kategorize ediliyor...')
    sonuclar = []
    for mail in baglanti.bilgileri_al(kimlikler):
        puan, nedenler, koruma_nedeni = puanla(mail, korunanlar)
        sonuclar.append({'m': mail, 'puan': puan, 'neden': nedenler, 'koruma': koruma_nedeni, 'oneri': koruma_nedeni is None and puan >= esik, 'esik_gecti': puan >= esik})
    if gemini:
        ai_adaylari = [oge['m'] for oge in sonuclar if not oge['koruma'] and reklam_isareti_var(oge)]
        kararlar = gemini_degerlendir(gemini, ai_adaylari) if ai_adaylari else {}
        for oge in sonuclar:
            if oge['m']['id'] in kararlar:
                oge['oneri'], ai_nedeni = kararlar[oge['m']['id']]
                oge['neden'] = oge['neden'] + [f"yapay zeka: {ai_nedeni or ('gereksiz' if oge['oneri'] else 'gerekli')}"]
    sonuclar.sort(key=lambda oge: (KATEGORI_SIRASI.index(kategori_bul(oge['m'])), -oge['puan']))
    return sonuclar

def korunuyor_mu(oge):
    return oge['koruma'] if KORUMA['acik'] else None

def onerilen_mi(oge):
    if korunuyor_mu(oge):
        return False
    return oge.get('esik_gecti', False) if oge['koruma'] else oge['oneri']

def koruma_metni():
    return 'AÇIK' if KORUMA['acik'] else 'KAPALI (korunan mailler de silinebilir!)'

def koruma_degistir():
    if not KORUMA['acik']:
        KORUMA['acik'] = True
        return print('Koruma modu AÇILDI. Korunan maillere yine dokunulmaz.')
    print('\n  !!! DİKKAT: KORUMA MODU KAPATILIYOR !!!')
    print("  Kapalıyken yıldızlı, Gmail'in 'önemli' dediği, korunan gönderenlerden gelen ve konusunda")
    print('  fatura/şifre/sipariş vb. geçen mailler de NORMAL mail gibi puanlanır ve silinebilir.')
    print('  Sadece bu oturum için geçerlidir; program her açılışta koruma AÇIK başlar.')
    if evet_mi('  Koruma modu KAPATILSIN mı?'):
        KORUMA['acik'] = False
        print('Koruma modu KAPATILDI. Silmeden önce listeyi dikkatle kontrol edin.')
    else:
        print('Koruma açık kaldı.')

def durum_bul(oge, degisiklikler, silme_modu):
    if korunuyor_mu(oge):
        return 'korunuyor'
    metin = degisiklikler.get(oge['m']['id'])
    if metin is False:
        return 'çıkarıldı'
    if metin is True:
        return 'eklendi'
    return 'silinecek' if onerilen_mi(oge) or silme_modu == 'tumu' else 'kalacak'

def durum_degistir(oge, degisiklikler, silme_modu):
    cevap, i = (durum_bul(oge, degisiklikler, silme_modu), oge['m']['id'])
    if cevap == 'silinecek':
        degisiklikler[i] = False
    elif cevap in ('eklendi', 'çıkarıldı'):
        degisiklikler.pop(i, None)
    elif cevap == 'kalacak':
        degisiklikler[i] = True

def neden_metni(oge):
    if korunuyor_mu(oge):
        return 'KORUNUYOR: ' + oge['koruma']
    on_ek = f"KORUMA KAPALI ({oge['koruma']}) | " if oge['koruma'] else ''
    return on_ek + (f"puan {oge['puan']}: " + ', '.join(oge['neden']) if oge['neden'] else 'puan 0: reklam işareti yok')

def gonderen_bilgisi(mail):
    ad, adres = parseaddr(mail['kimden'])
    adres = (adres or mail['kimden']).lower()
    return (ad.strip() or adres, adres)

def alan_adi(adres):
    return adres.rsplit('@', 1)[-1] if '@' in adres else adres

def hucre(deger, genislik):
    return str(deger).rjust(genislik) if isinstance(deger, int) else kisalt(deger, genislik)

def tablo_yaz(sutunlar, genislikler, satirlar):
    print('  ' + ' │ '.join((kisalt(mesaj, genislik) for mesaj, genislik in zip(sutunlar, genislikler))))
    print('  ' + '─┼─'.join(('─' * genislik for genislik in genislikler)))
    for metin in satirlar:
        print('  ' + ' │ '.join((hucre(deger, genislik) for deger, genislik in zip(metin, genislikler))))
    if not satirlar:
        print('  (boş)')

def kategorilere_ayir(sonuclar):
    kayitlar = {ad: [] for ad in KATEGORI_SIRASI}
    for oge in sonuclar:
        kayitlar[kategori_bul(oge['m'])].append(oge)
    return {ad: grup for ad, grup in kayitlar.items() if grup}

def gonderen_ozeti(sonuclar):
    veri = Counter((alan_adi(gonderen_bilgisi(oge['m'])[1]) for oge in sonuclar))
    metin = ', '.join((f'{cevap} ({sayi})' for cevap, sayi in veri.most_common(2)))
    return metin + (f' +{len(veri) - 2}' if len(veri) > 2 else '') if veri else '-'

def secim_coz(metin, sayi):
    sonuc = set()
    for parca_listesi in re.split('[,\\s]+', metin.strip()):
        if not parca_listesi:
            continue
        ayar = re.fullmatch('(\\d+)-(\\d+)', parca_listesi)
        if ayar:
            oge, aday = sorted((int(ayar[1]), int(ayar[2])))
            sonuc.update(range(oge, aday + 1))
        elif parca_listesi.isdigit():
            sonuc.add(int(parca_listesi))
        else:
            return None
    sonuc = {i for i in sonuc if 1 <= i <= sayi}
    return sonuc or None

def sayimlar(sonuclar):
    return (sum(('UNREAD' in oge['m']['etiketler'] for oge in sonuclar)), sum((1 for oge in sonuclar if onerilen_mi(oge))), sum((1 for oge in sonuclar if korunuyor_mu(oge))))

def kategori_tablosu(kategoriler, secili=None):
    satirlar = []
    for i, (ad, sonuclar) in enumerate(kategoriler.items(), 1):
        okunmamis, onerilen, korunan = sayimlar(sonuclar)
        ornek_konu = next((oge for oge in sonuclar if onerilen_mi(oge)), sonuclar[0])['m']['konu']
        satir = (i, ad, len(sonuclar), okunmamis, onerilen, korunan, gonderen_ozeti(sonuclar), ornek_konu)
        satirlar.append(('[x]' if ad in secili else '[ ]',) + satir if secili is not None else satir)
    basliklar = ['No', 'Kategori', 'Toplam', 'Okunmamış', 'Önerilen', 'Korunan', 'Nereden geliyor', 'Örnek konu']
    sutun_genislikleri = [2, 11, 6, 9, 8, 7, 24, 22]
    if secili is not None:
        basliklar, sutun_genislikleri = (['Seç'] + basliklar, [3] + sutun_genislikleri)
    tablo_yaz(basliklar, sutun_genislikleri, satirlar)
    print('  Önerilen = gereksiz görünen (puanı eşiği geçen / yapay zekanın seçtiği)   ' + ('Korunan = asla silinmez' if KORUMA['acik'] else 'KORUMA KAPALI: korunanlar da silinebilir'))

def mail_tablosu(sonuclar, degisiklikler, silme_modu, gonderen_goster=False):
    satirlar = []
    for i, oge in enumerate(sonuclar, 1):
        mail = oge['m']
        okundu = 'hayır' if 'UNREAD' in mail['etiketler'] else 'evet'
        on_ek = (i, durum_bul(oge, degisiklikler, silme_modu), okundu, oge['puan'])
        satirlar.append(on_ek + ((gonderen_bilgisi(mail)[0],) if gonderen_goster else ()) + (mail['konu'], neden_metni(oge)))
    if gonderen_goster:
        tablo_yaz(['No', 'Durum', 'Okundu', 'Puan', 'Gönderen', 'Konu', 'Neden / koruma'], [3, 9, 6, 4, 16, 28, 32], satirlar)
    else:
        tablo_yaz(['No', 'Durum', 'Okundu', 'Puan', 'Konu', 'Neden / koruma'], [3, 9, 6, 4, 34, 44], satirlar)

def ozet_yaz(sonuclar, esik, ayrinti=False):
    if not sonuclar:
        return print('Taranacak mail bulunamadı.')
    okunmamis, onerilen, korunan = sayimlar(sonuclar)
    print(f'\nTARAMA SONUCU: {len(sonuclar)} mail | okunmamış {okunmamis} | önerilen {onerilen} | korunan {korunan} | eşik {esik}\n')
    kategoriler = kategorilere_ayir(sonuclar)
    kategori_tablosu(kategoriler)
    if ayrinti:
        for ad, grup in kategoriler.items():
            on_ek = [oge for oge in grup if onerilen_mi(oge)]
            if on_ek:
                print(f'\n[{ad}] önerilen {len(on_ek)} mail')
                mail_tablosu(on_ek, {}, 'oneri', gonderen_goster=True)

def kurallari_anlat(uyg):
    ayar = uyg.ayarlar
    print('NASIL KARAR VERİYOR?  (koruma ve eşik)\n')
    print(f"1) TARAMA: Çöp kutusu, spam ve sohbetler hariç TÜM mailler ({tarih_metni(ayar['gun'])},")
    print(f"   en fazla {ayar['limit']}) taranır; okunmuş/okunmamış hepsi kategorize edilir:")
    print("     Reklamlar / Sosyal / Bildirimler / Forumlar = Gmail'in kendi sekmeleri")
    print("     Bültenler = Birincil'de olup abonelikten çıkma linki olanlar")
    print('     Birincil  = geri kalan (kişisel) mailler\n')
    print("2) KORUMA: Şunlara ASLA dokunulmaz (tabloda 'korunuyor' ve nedeni yazar):")
    print(f"     - Korunan gönderenler listesi (menü 5)  -> şu an {len(ayar['koru'])} kayıt")
    print('     - Yıldızlı mailler')
    print("     - Gmail'in 'önemli' olarak işaretledikleri")
    print('     - Konusunda şu kelimeler geçenler:')
    for satir in textwrap.wrap(', '.join(ONEMLI_KELIMELER), 86):
        print('       ' + satir)
    print('\n3) PUAN: Korunmayan her maile gereksizlik puanı verilir:')
    tablo_yaz(['Durum', 'Puan'], [48, 4], [(cevap, parca) for cevap, parca in PUAN_TABLOSU])
    print(f"\n4) EŞİK (şu an {ayar['esik']}): Puanı eşiğe eşit ya da büyük olan korunmayan mail 'önerilen' olur.")
    print('   Eşiği yükseltirsen daha az mail önerilir (menü 4 > 2). Örnekler:')
    print("     reklam sekmesi 3 + okunmamış 1 = 4            -> eşik 4'te önerilir")
    print("     reklam sekmesi 3 + abonelik 2 + reklam dili 2 = 7 -> eşik 4'te önerilir")
    print('     birincilde okunmamış kişisel mail = 1         -> önerilmez')
    print('\n5) YAPAY ZEKA (isteğe bağlı): Açıksa, korunmayan ve en az bir reklam/bildirim işareti')
    print("   taşıyan maillerde 'önerilen' kararını puan yerine Gemini verir; gerekçesi tabloda yazar.")
    print("   İşaretsiz kişisel mailler ve korunanlar Gemini'ye hiç gönderilmez.")
    print("\n6) SİLME: Sen kategori seçip onay vermeden hiçbir şey silinmez. Silme modu ('m' tuşu):")
    print('     ÖNERİLENLER (varsayılan) = seçili kategorilerde sadece önerilen mailler')
    print('     TÜMÜ                     = seçili kategorilerde korunanlar hariç bütün mailler')
    print('   Detay ekranında tek tek mail ya da gönderen ekleyip çıkarabilirsin.')
    print("   Silinen mailler çöp kutusuna gider; 30 gün içinde 'Son temizliği geri al' ile döner.")
    print(f"\n7) KORUMA MODU (şu an {koruma_metni()}): Ayarlar > 7 ya da tarama ekranında 'p' ile")
    print('   kapatılabilir. Kapalıyken 2. maddedeki korunan mailler de normal mail gibi puanlanır;')
    print("   eşiği geçerse önerilir, 'TÜMÜ' modunda hepsi silinir. Her açılışta koruma AÇIK başlar.")

def mail_listesi_ekrani(sonuclar, degisiklikler, silme_modu, ekran_basligi, gonderen_goster=False):
    while True:
        ekrani_temizle()
        print(f'  {ekran_basligi}\n')
        mail_tablosu(sonuclar, degisiklikler, silme_modu, gonderen_goster)
        print('\n  h 2 / h 1,4 : mail(ler)i silinecekler listesine ekle / çıkar      0 : geri')
        komut = input('\n  Komut: ').strip().lower()
        if komut in ('0', ''):
            return
        for i in (secim_coz(komut[1:], len(sonuclar)) if komut.startswith('h') else None) or ():
            durum_degistir(sonuclar[i - 1], degisiklikler, silme_modu)

def kategori_detayi(uyg, ad, sonuclar, degisiklikler, silme_modu, kategori_secili):
    uyari = ''
    while True:
        ekrani_temizle()
        gonderen_gruplari = {}
        for oge in sonuclar:
            gonderen_gruplari.setdefault(gonderen_bilgisi(oge['m'])[1], []).append(oge)
        gonderenler = sorted(gonderen_gruplari.items(), key=lambda cift: -len(cift[1]))
        silinecek_sayisi = sum((1 for oge in sonuclar if durum_bul(oge, degisiklikler, silme_modu) in SILINECEK_DURUMLAR))
        okunmamis, onerilen, korunan = sayimlar(sonuclar)
        print(f'  [{ad}] {len(sonuclar)} mail, {len(gonderenler)} gönderen | okunmamış {okunmamis} | önerilen {onerilen} | korunan {korunan} | silinecek {silinecek_sayisi}')
        if not kategori_secili:
            print('  (Bu kategori ana tabloda SEÇİLİ DEĞİL; silmek için ana tabloda numarasını yazın.)')
        print()
        satirlar = []
        for i, (adres, gonderen_mailleri) in enumerate(gonderenler, 1):
            satirlar.append((i, gonderen_bilgisi(gonderen_mailleri[0]['m'])[0], adres, len(gonderen_mailleri), sum(('UNREAD' in oge['m']['etiketler'] for oge in gonderen_mailleri)), sum((1 for oge in gonderen_mailleri if durum_bul(oge, degisiklikler, silme_modu) in SILINECEK_DURUMLAR)), gonderen_mailleri[0]['m']['konu']))
        tablo_yaz(['No', 'Gönderen', 'Adres', 'Mail', 'Okunmamış', 'Silinecek', 'Son konu'], [3, 18, 26, 4, 9, 9, 28], satirlar)
        print('\n  ─ Komutlar ─')
        print('  3      : 3 numaralı gönderenin maillerini, puanlarını ve koruma nedenlerini göster')
        print('  h 3    : 3 numaralı gönderenin maillerini silinecekler listesine ekle / çıkar (h 1,4 de olur)')
        print('  k 3    : 3 numaralı gönderen korunanlara eklensin (bir daha hiç dokunulmaz)')
        print('  a      : bu kategorideki tüm mailleri listele')
        print('  0      : geri')
        if uyari:
            print(f'\n  ! {uyari}')
            uyari = ''
        komut = input('\n  Komut: ').strip().lower()
        if komut in ('0', ''):
            return
        if komut == 'a':
            mail_listesi_ekrani(sonuclar, degisiklikler, silme_modu, f'[{ad}] tüm mailler', gonderen_goster=True)
        elif komut[:1] in ('h', 'k'):
            sayi = secim_coz(komut[1:], len(gonderenler))
            if not sayi:
                uyari = f'Örnek: {komut[:1]} 3'
                continue
            for i in sorted(sayi):
                adres, gonderen_mailleri = gonderenler[i - 1]
                if komut[0] == 'k':
                    if adres not in uyg.ayarlar['koru']:
                        uyg.ayarlar['koru'].append(adres)
                    for oge in gonderen_mailleri:
                        oge['koruma'] = f'korunan gönderen ({adres})'
                    uyari = f"Korunanlara eklendi: {', '.join((gonderenler[j - 1][0] for j in sorted(sayi)))}"
                elif any((durum_bul(oge, degisiklikler, silme_modu) in SILINECEK_DURUMLAR for oge in gonderen_mailleri)):
                    for oge in gonderen_mailleri:
                        if durum_bul(oge, degisiklikler, silme_modu) == 'silinecek':
                            degisiklikler[oge['m']['id']] = False
                        elif durum_bul(oge, degisiklikler, silme_modu) == 'eklendi':
                            degisiklikler.pop(oge['m']['id'], None)
                else:
                    for oge in gonderen_mailleri:
                        if durum_bul(oge, degisiklikler, silme_modu) == 'kalacak':
                            degisiklikler[oge['m']['id']] = True
                        elif durum_bul(oge, degisiklikler, silme_modu) == 'çıkarıldı':
                            degisiklikler.pop(oge['m']['id'], None)
            if komut[0] == 'k':
                uyg.kaydet()
        elif komut.isdigit() and 1 <= int(komut) <= len(gonderenler):
            adres, gonderen_mailleri = gonderenler[int(komut) - 1]
            mail_listesi_ekrani(gonderen_mailleri, degisiklikler, silme_modu, f"[{ad}] {gonderen_bilgisi(gonderen_mailleri[0]['m'])[0]} <{adres}> - {len(gonderen_mailleri)} mail")
        else:
            uyari = 'Anlaşılmadı. Numara ya da komut girin.'

def tarama_ekrani(uyg, baglanti, sonuclar):
    kategoriler = kategorilere_ayir(sonuclar)
    kategori_adlari = list(kategoriler)
    secili, degisiklikler, silme_modu, uyari = (set(), {}, 'oneri', '')

    def silinecekler(ad):
        return [oge for oge in kategoriler[ad] if durum_bul(oge, degisiklikler, silme_modu) in SILINECEK_DURUMLAR]
    while True:
        ekrani_temizle()
        okunmamis, onerilen, korunan = sayimlar(sonuclar)
        print(f"  TARAMA SONUCU: {len(sonuclar)} mail kategorize edildi | okunmamış {okunmamis} | önerilen {onerilen} | korunan {korunan} | eşik {uyg.ayarlar['esik']}" + (f' | yapay zeka: {uyg.gemini[1]}' if uyg.gemini else ''))
        print(f'  Koruma modu: {koruma_metni()}')
        print()
        kategori_tablosu(kategoriler, secili)
        silinecek_toplam = sum((len(silinecekler(ayar)) for ayar in secili))
        print(f"\n  Silme modu : {('ÖNERİLENLER (sadece önerilen mailler)' if silme_modu == 'oneri' else 'TÜMÜ (korunanlar hariç hepsi)' if KORUMA['acik'] else 'TÜMÜ (KORUMA KAPALI: korunanlar dahil hepsi)')}")
        print(f'  Seçili     : {len(secili)} kategori  ->  {silinecek_toplam} mail silinecek')
        print('\n  ─ Komutlar ─')
        print('  1 / 1,3 / 1-4 : kategori seç / seçimi kaldır        t : tümünü seç      y : seçimi temizle')
        print('  d 2           : 2 numaralı kategorinin detayı (gönderenler, mailler, puan ve koruma nedenleri)')
        print('  m             : silme modunu değiştir (önerilenler / tümü)')
        print(f"  p             : koruma modunu {('KAPAT (korunanlar da silinebilir)' if KORUMA['acik'] else 'AÇ')}")
        print('  ?             : nasıl karar veriyor? (koruma ve eşik açıklaması)')
        print('  s             : seçili kategorileri çöp kutusuna taşı')
        print('  0             : çık (hiçbir şey taşınmaz)')
        if uyari:
            print(f'\n  ! {uyari}')
            uyari = ''
        komut = input('\n  Komut: ').strip().lower()
        if komut == '0':
            return print('Hiçbir şey taşınmadı.')
        if komut == 't':
            secili = set(kategori_adlari)
        elif komut == 'y':
            secili.clear()
        elif komut == 'm':
            silme_modu = 'tumu' if silme_modu == 'oneri' else 'oneri'
        elif komut == 'p':
            koruma_degistir()
            devam_bekle()
        elif komut == '?':
            ekrani_temizle()
            kurallari_anlat(uyg)
            devam_bekle()
        elif komut.startswith('d'):
            sayi = secim_coz(komut[1:], len(kategori_adlari))
            if sayi and len(sayi) == 1:
                ad = kategori_adlari[sayi.pop() - 1]
                kategori_detayi(uyg, ad, kategoriler[ad], degisiklikler, silme_modu, ad in secili)
            else:
                uyari = 'Örnek: d 2'
        elif komut == 's':
            tasinacaklar = [oge['m'] for ayar in kategori_adlari if ayar in secili for oge in silinecekler(ayar)]
            if not tasinacaklar:
                uyari = "Silinecek mail yok. Önce kategori seçin (ör. 1,3) ya da silme modunu 'm' ile değiştirin."
                continue
            print()
            for ayar in kategori_adlari:
                if ayar in secili:
                    print(f'  - {ayar}: {len(silinecekler(ayar))} mail')
            korunan_silinecek = sum((1 for ayar in kategori_adlari if ayar in secili for oge in silinecekler(ayar) if oge['koruma']))
            if korunan_silinecek:
                print(f'\n  !!! KORUMA KAPALI: bunların {korunan_silinecek} tanesi normalde KORUNAN mail (yıldızlı / önemli / fatura vb.) !!!')
            if evet_mi(f'\n  Toplam {len(tasinacaklar)} mail çöp kutusuna taşınsın mı?'):
                tasi_ve_kaydet(baglanti, tasinacaklar)
                return
        else:
            sayi = secim_coz(komut, len(kategori_adlari))
            if not sayi:
                uyari = 'Anlaşılmadı. Kategori numarası ya da komut girin.'
            for i in sayi or ():
                secili.symmetric_difference_update({kategori_adlari[i - 1]})

def gecmisi_oku():
    try:
        return json.loads(GERI_AL_DOSYASI.read_text(encoding='utf-8')) if GERI_AL_DOSYASI.exists() else []
    except Exception:
        raise TemizleyiciHatasi(f'{GERI_AL_DOSYASI.name} okunamadı (bozulmuş olabilir).')

def gecmisi_yaz(kayitlar):
    GERI_AL_DOSYASI.write_text(json.dumps(kayitlar, ensure_ascii=False, indent=2), encoding='utf-8')

def tasi_ve_kaydet(baglanti, mailler):
    print('Çöp kutusuna taşınıyor...')
    mesaj = baglanti.cope_tasi(mailler)
    for kimlik, e in mesaj.items():
        print(f'  ! {kimlik}: {e}')
    oge = [mail for mail in mailler if mail['id'] not in mesaj]
    kayitlar = gecmisi_oku()
    kayitlar.append({'tarih': datetime.now().isoformat(timespec='seconds'), 'yontem': baglanti.ad, 'hesap': baglanti.hesap, 'tasinanlar': [{'id': mail['id'], 'kimden': mail['kimden'], 'konu': mail['konu']} for mail in oge]})
    gecmisi_yaz(kayitlar)
    print(f'\nBitti! {len(oge)}/{len(mailler)} mail çöp kutusuna taşındı. (Geri alınabilir, 30 gün)')

def geri_al(uyg, onay_sor=True):
    kayitlar = gecmisi_oku()
    if not kayitlar:
        raise TemizleyiciHatasi('Geri alınacak işlem yok.')
    grup = kayitlar[-1]
    hesap = grup.get('hesap', '')
    kimlikler = [tasinan['id'] for tasinan in grup['tasinanlar']]
    if grup.get('yontem') == 'api':
        kimlikler = [str(int(i, 16)) for i in kimlikler]
    if hesap and uyg.ayarlar['eposta'] and (hesap.lower() != uyg.ayarlar['eposta'].lower()):
        raise TemizleyiciHatasi(f'Bu temizlik {hesap} hesabında yapılmış. Önce o hesapla giriş yapın.')
    print(f"{grup['tarih'].replace('T', ' ')} tarihli temizlik ({hesap or '-'}): {len(kimlikler)} mail")
    if onay_sor and (not evet_mi('Bu mailler gelen kutusuna geri taşınsın mı?')):
        return print('İptal edildi.')
    baglanti = uyg.baglanti_al()
    mesaj = baglanti.gelen_kutusuna_al(kimlikler)
    for kimlik, e in mesaj.items():
        print(f'  ! {kimlik}: {e}')
    kayitlar.pop()
    gecmisi_yaz(kayitlar)
    print(f'Bitti: {len(kimlikler) - len(mesaj)} mail gelen kutusuna döndü, {len(mesaj)} hata.')

class Oturum:

    def __init__(self, ayarlar, kaydet_acik=True):
        self.ayarlar = ayarlar
        self.kaydet_acik = kaydet_acik
        self.baglanti = None
        self.sifre = None
        self.gemini = None

    def kaydet(self):
        if self.kaydet_acik:
            ayarlari_kaydet(self.ayarlar)

    def baglanti_al(self):
        if self.baglanti and self.baglanti.canli_mi():
            return self.baglanti
        self.kapat()
        if not eposta_gecerli_mi(self.ayarlar['eposta']):
            self.ayarlar['eposta'] = ''
            e = input('Gmail adresiniz: ').strip()
            if not eposta_gecerli_mi(e):
                raise TemizleyiciHatasi('Geçerli bir Gmail adresi girin (ör. ad@gmail.com). Uygulama şifresi bir sonraki adımda sorulur.')
            self.ayarlar['eposta'] = e
            self.kaydet()
        if not self.sifre:
            print(f"Hesap: {self.ayarlar['eposta']}")
            print(f'Uygulama şifresi yoksa: {UYGULAMA_SIFRESI_ADRESI}')
            self.sifre = gizli_sor('Uygulama şifresi: ')
            if not self.sifre:
                raise TemizleyiciHatasi('Uygulama şifresi girilmedi.')
            print(f'Girilen: {maskele(self.sifre)}  ({len(self.sifre)} karakter)')
        try:
            self.baglanti = ImapBaglantisi(self.ayarlar['eposta'], self.sifre)
        except TemizleyiciHatasi:
            self.sifre = None
            raise
        return self.baglanti

    def giris_yap(self, yapay_zeka_sor=True):
        print('GİRİŞ  (Gmail uygulama şifresi ile)\n')
        if not eposta_gecerli_mi(self.ayarlar['eposta']):
            self.ayarlar['eposta'] = ''
        for _ in range(3):
            e = input(f"Gmail adresiniz [{self.ayarlar['eposta'] or '-'}]: ").strip()
            if e and (not eposta_gecerli_mi(e)):
                print('\n! Bu bir e-posta adresi değil (ör. ad@gmail.com). Uygulama şifresini buraya yazmayın; şifre bir sonraki adımda gizli olarak sorulur.\n')
                continue
            if e:
                self.ayarlar['eposta'] = e
                self.kaydet()
            self.kapat()
            self.sifre = None
            try:
                self.baglanti_al()
                break
            except TemizleyiciHatasi as mesaj:
                print(f'\n! {mesaj}\n')
        else:
            raise TemizleyiciHatasi("Giriş yapılamadı. Menüden '6) Giriş yap' ile tekrar deneyebilirsiniz.")
        if yapay_zeka_sor:
            self.yapay_zeka_sor()

    def yapay_zeka_sor(self):
        print('\nYapay zeka (Gemini) destekli silme İSTEĞE BAĞLIDIR.')
        print("  Açarsan reklam/bildirim işareti taşıyan maillerin gönderen ve konusu Google Gemini'ye")
        print("  gönderilir, 'gereksiz mi?' kararını o verir. Kapalıysa program kendi puanlamasıyla karar verir.")
        if evet_mi('Yapay zeka desteği kullanılsın mı?'):
            self.gemini_ac()
        else:
            self.gemini = None
            print('Yapay zeka kapalı.')

    def gemini_ac(self):
        print(f'\nGemini API anahtarı gerekir (ücretsiz): {GEMINI_ANAHTAR_ADRESI}')
        for _ in range(3):
            komut = gizli_sor('Gemini API anahtarı (boş = vazgeç): ', uygulama_sifresi_mi=False).strip()
            if not komut:
                self.gemini = None
                return print('Yapay zeka kapalı.')
            print(f'Girilen: {maskele(komut)}  ({len(komut)} karakter)')
            try:
                self.gemini = gemini_baglan(komut, self.ayarlar['gemini_model'])
                return
            except EksikPaketHatasi as e:
                print(f'! {e}')
                if not evet_mi('Şimdi otomatik kurulsun mu?'):
                    break
                paket_kur(e.paketler)
                try:
                    self.gemini = gemini_baglan(komut, self.ayarlar['gemini_model'])
                    return
                except TemizleyiciHatasi as mesaj:
                    print(f'! {mesaj}')
            except TemizleyiciHatasi as mesaj:
                print(f'! {mesaj}')
        self.gemini = None
        print('Yapay zeka kapalı.')

    def kapat(self):
        if self.baglanti:
            self.baglanti.kapat()
            self.baglanti = None

def ekrani_temizle():
    os.system('cls' if os.name == 'nt' else 'clear')

def devam_bekle():
    input("\nDevam etmek için Enter'a basın...")

def guvenli_calistir(uyg, islem):
    for _ in range(2):
        try:
            return islem()
        except EksikPaketHatasi as e:
            print(f'\n! {e}')
            if not evet_mi('Şimdi otomatik kurulsun mu?'):
                return
            try:
                paket_kur(e.paketler)
            except TemizleyiciHatasi as kurulum_hatasi:
                return print(f'! {kurulum_hatasi}')
            print('Kuruldu, tekrar deneniyor...\n')
        except TemizleyiciHatasi as e:
            return print(f'\n! {e}')
        except (imaplib.IMAP4.abort, OSError) as e:
            uyg.kapat()
            return print(f'\n! Bağlantı koptu: {e}\n  Tekrar deneyin, otomatik yeniden bağlanılacak.')
        except KeyboardInterrupt:
            return print('\nİşlem durduruldu.')

def ust_bilgi_yaz(uyg):
    ayar = uyg.ayarlar
    print('=' * 64)
    print('  GMAIL TEMİZLEYİCİ')
    print('=' * 64)
    print(f"  Hesap      : {ayar['eposta'] or '-'}  ({('giriş yapıldı' if uyg.baglanti else 'giriş yapılmadı')})")
    print(f"  Yapay zeka : {('AÇIK (Gemini ' + uyg.gemini[1] + ')' if uyg.gemini else 'kapalı (kural puanı)')}")
    print(f"  Tarama     : {tarih_metni(ayar['gun'])} | en fazla {ayar['limit']} mail | eşik {ayar['esik']}")
    print(f"  Korunan    : {len(ayar['koru'])} gönderen")
    print(f'  Koruma     : {koruma_metni()}')
    print('-' * 64)

def tara_ve_goster(uyg):
    baglanti = uyg.baglanti_al()
    ayar = uyg.ayarlar
    sonuclar = tara(baglanti, ayar['gun'], ayar['limit'], ayar['esik'], [komut.lower() for komut in ayar['koru']], uyg.gemini)
    if not sonuclar:
        return print('Taranacak mail bulunamadı.')
    tarama_ekrani(uyg, baglanti, sonuclar)

def sayi_sor(soru, mevcut, en_az, en_fazla):
    metin = input(f'{soru} [şu an {mevcut}] (boş = değiştirme): ').strip()
    if not metin:
        return mevcut
    if metin.isdigit() and en_az <= int(metin) <= en_fazla:
        return int(metin)
    print(f'  ! {en_az}-{en_fazla} arası bir sayı girin.')
    return mevcut

def ayarlar_menusu(uyg):
    ayar = uyg.ayarlar
    while True:
        ekrani_temizle()
        ust_bilgi_yaz(uyg)
        print('  AYARLAR')
        print(f"  1) Kaç günden eski mailler taransın (0 = hepsi)  [{ayar['gun']}]")
        print(f"  2) Eşik puanı (yüksek = daha az önerir)          [{ayar['esik']}]")
        print(f"  3) En fazla kaç mail taransın                    [{ayar['limit']}]")
        print(f"  4) Yapay zeka desteği (Gemini)                   [{('açık' if uyg.gemini else 'kapalı')}]")
        print(f"  5) Gemini modeli                                 [{ayar['gemini_model']}]")
        print('  6) Varsayılan ayarlara dön')
        print(f"  7) Koruma modu (kapatırsan korunanlar da silinir) [{('açık' if KORUMA['acik'] else 'KAPALI')}]")
        print('  ?) Eşik ve koruma nasıl çalışır?')
        print('  0) Geri')
        metin = input('\nSeçim: ').strip()
        if metin == '1':
            ayar['gun'] = sayi_sor('Gün', ayar['gun'], 0, 36500)
        elif metin == '2':
            ayar['esik'] = sayi_sor('Eşik', ayar['esik'], 1, 20)
        elif metin == '3':
            ayar['limit'] = sayi_sor('Limit', ayar['limit'], 1, 100000)
        elif metin == '4':
            if uyg.gemini:
                uyg.gemini = None
                print('Yapay zeka kapatıldı.')
            else:
                uyg.gemini_ac()
            devam_bekle()
        elif metin == '5':
            mail = input(f"Model adı [şu an {ayar['gemini_model']}] (boş = değiştirme): ").strip()
            if mail:
                ayar['gemini_model'] = mail
                if uyg.gemini:
                    uyg.gemini = (uyg.gemini[0], mail)
        elif metin == '6':
            if evet_mi('Tüm ayarlar varsayılana dönsün mü? (hesap ve korunanlar kalır)'):
                for komut in ('gun', 'esik', 'limit', 'gemini_model'):
                    ayar[komut] = VARSAYILAN_AYARLAR[komut]
                if uyg.gemini:
                    uyg.gemini = (uyg.gemini[0], ayar['gemini_model'])
        elif metin == '7':
            koruma_degistir()
            devam_bekle()
        elif metin == '?':
            ekrani_temizle()
            kurallari_anlat(uyg)
            devam_bekle()
        elif metin == '0':
            return
        uyg.kaydet()

def korunanlar_menusu(uyg):
    ayar = uyg.ayarlar
    while True:
        ekrani_temizle()
        ust_bilgi_yaz(uyg)
        print('  KORUNAN GÖNDERENLER (bunlara asla dokunulmaz)\n')
        tablo_yaz(['No', 'Adres ya da alan adı'], [3, 50], list(enumerate(ayar['koru'], 1)))
        print("\n  Ayrıca her zaman korunanlar: yıldızlı mailler, Gmail'in 'önemli' dedikleri ve")
        print("  konusunda fatura, ödeme, şifre, sipariş, kargo vb. geçenler ('?' ile tam liste).")
        print('\n  e) Ekle   s) Sil   ?) Koruma kuralları   0) Geri')
        metin = input('\nSeçim: ').strip().lower()
        if metin == 'e':
            girdi = input('Adres ya da alan adı (virgülle birden fazla, ör. banka.com,ali@x.com): ')
            for komut in (oge.strip().lower() for oge in girdi.split(',')):
                if komut and komut not in ayar['koru']:
                    ayar['koru'].append(komut)
        elif metin == 's':
            sayi = input('Silinecek numara: ').strip()
            if sayi.isdigit() and 1 <= int(sayi) <= len(ayar['koru']):
                ayar['koru'].pop(int(sayi) - 1)
        elif metin == '?':
            ekrani_temizle()
            kurallari_anlat(uyg)
            devam_bekle()
        elif metin == '0':
            return
        uyg.kaydet()

def gecmis_menusu(uyg):
    kayitlar = gecmisi_oku()
    if not kayitlar:
        return print('Henüz hiç temizlik yapılmadı.')
    print('TEMİZLİK GEÇMİŞİ (en yeni en üstte; sadece en yenisi geri alınabilir)\n')
    tablo_yaz(['No', 'Tarih', 'Hesap', 'Mail'], [3, 19, 32, 5], [(i, grup['tarih'].replace('T', ' '), grup.get('hesap', '') or '-', len(grup['tasinanlar'])) for i, grup in list(enumerate(kayitlar, 1))[::-1][:15]])
    sayi = input('\nAyrıntı için numara (boş = geri): ').strip()
    if sayi.isdigit() and 1 <= int(sayi) <= len(kayitlar):
        durum = kayitlar[int(sayi) - 1]['tasinanlar']
        print()
        tablo_yaz(['Gönderen', 'Konu'], [34, 60], [(tasinan['kimden'], tasinan['konu']) for tasinan in durum[:40]])
        if len(durum) > 40:
            print(f'  … ve {len(durum) - 40} mail daha')

def uygulama_sifresi_yardimi():
    print('Giriş sadece Gmail UYGULAMA ŞİFRESİ ile yapılır (normal Gmail şifren çalışmaz).\n')
    print('Uygulama şifresi nasıl alınır:')
    print('  1) Google hesabında 2 adımlı doğrulama açık olmalı.')
    print(f'  2) {UYGULAMA_SIFRESI_ADRESI} adresine gir, bir isim yaz (ör. Gmail Temizleyici).')
    print('  3) Çıkan 16 haneli şifreyi kopyala; giriş ekranında yapıştır.')
    print('     Şifre hiçbir dosyaya kaydedilmez, her açılışta sorulur.')
    if evet_mi('\nUygulama şifresi sayfası tarayıcıda açılsın mı?'):
        webbrowser.open(UYGULAMA_SIFRESI_ADRESI)
    print()

def menu(uyg):
    ekrani_temizle()
    print("Gmail Temizleyici'ye hoş geldiniz!\n")
    if not AYAR_DOSYASI.exists():
        uygulama_sifresi_yardimi()
    guvenli_calistir(uyg, uyg.giris_yap)
    devam_bekle()
    while True:
        ekrani_temizle()
        ust_bilgi_yaz(uyg)
        print('  1) Tara: tüm mailleri kategorize et, tabloda göster, istediğin kategorileri sil')
        print('  2) Son temizliği geri al')
        print('  3) Temizlik geçmişi')
        print('  4) Ayarlar (tarih, eşik, limit, yapay zeka)')
        print('  5) Korunan gönderenler')
        print('  6) Giriş yap / hesap değiştir')
        print('  7) Bağlantıyı test et')
        print('  8) Nasıl karar veriyor? (koruma ve eşik)')
        print('  9) Uygulama şifresi nasıl alınır?')
        print('  0) Çıkış')
        metin = input('\nSeçim: ').strip()
        if metin == '0':
            return
        ekrani_temizle()
        if metin == '1':
            guvenli_calistir(uyg, lambda: tara_ve_goster(uyg))
        elif metin == '2':
            guvenli_calistir(uyg, lambda: geri_al(uyg))
        elif metin == '3':
            guvenli_calistir(uyg, lambda: gecmis_menusu(uyg))
        elif metin == '4':
            ayarlar_menusu(uyg)
            continue
        elif metin == '5':
            korunanlar_menusu(uyg)
            continue
        elif metin == '6':
            guvenli_calistir(uyg, lambda: uyg.giris_yap(yapay_zeka_sor=uyg.gemini is None))
        elif metin == '7':
            guvenli_calistir(uyg, lambda: (uyg.baglanti_al(), print('Bağlantı çalışıyor.')))
        elif metin == '8':
            kurallari_anlat(uyg)
        elif metin == '9':
            uygulama_sifresi_yardimi()
        else:
            continue
        devam_bekle()

def komut_satiri(ayarlar):
    ayristirici = argparse.ArgumentParser(description="Gmail'deki tüm mailleri kategorize eder, gereksizleri önerir ve seçtiklerini çöp kutusuna taşır. Giriş sadece uygulama şifresiyle yapılır. Argümansız çalıştırınca menü açılır.")
    ayristirici.add_argument('--eposta', help='Gmail adresi (uygulama şifresi her zaman elle sorulur)')
    ayristirici.add_argument('--gun', type=int, default=ayarlar['gun'], help=f"bu kadar günden eski mailler, 0 = hepsi (şu an {ayarlar['gun']})")
    ayristirici.add_argument('--esik', type=int, default=ayarlar['esik'], help=f"önerilmek için en az puan (şu an {ayarlar['esik']})")
    ayristirici.add_argument('--limit', type=int, default=ayarlar['limit'], help=f"en fazla taranacak mail (şu an {ayarlar['limit']})")
    ayristirici.add_argument('--koru', default='', help='ek korunan gönderenler, virgülle: a@b.com,site.com')
    ayristirici.add_argument('--gemini', action='store_true', help='yapay zeka desteği (Gemini anahtarı elle sorulur)')
    ayristirici.add_argument('--gemini-model', default=ayarlar['gemini_model'], help=f"Gemini modeli (şu an {ayarlar['gemini_model']})")
    ayristirici.add_argument('--korumasiz', action='store_true', help='koruma modunu kapat (yıldızlı/önemli/fatura vb. de silinebilir)')
    ayristirici.add_argument('--deneme', action='store_true', help='sadece tabloyu ve önerilenleri listele, taşıma')
    ayristirici.add_argument('--temizle', action='store_true', help='tablo göster, seçilen kategorileri çöpe taşı')
    ayristirici.add_argument('--evet', action='store_true', help='onay sormadan tüm önerilenleri taşı')
    ayristirici.add_argument('--geri-al', action='store_true', help='son temizliği geri al')
    ayristirici.add_argument('--menu', action='store_true', help='etkileşimli menüyü aç')
    ayar = ayristirici.parse_args()
    if ayar.menu:
        uyg = Oturum(ayarlar)
        try:
            return menu(uyg)
        finally:
            uyg.kapat()
    calisma_ayarlari = dict(ayarlar, gun=ayar.gun, esik=ayar.esik, limit=ayar.limit, gemini_model=ayar.gemini_model, koru=ayarlar['koru'] + [komut.strip().lower() for komut in ayar.koru.split(',') if komut.strip()])
    if ayar.eposta:
        calisma_ayarlari['eposta'] = ayar.eposta
    uyg = Oturum(calisma_ayarlari, kaydet_acik=False)
    if ayar.korumasiz:
        KORUMA['acik'] = False
        print('! KORUMA MODU KAPALI: korunan mailler de önerilebilir ve silinebilir.')
    try:
        if ayar.geri_al:
            return geri_al(uyg, onay_sor=not ayar.evet)
        baglanti = uyg.baglanti_al()
        if ayar.gemini:
            uyg.gemini_ac()
        sonuclar = tara(baglanti, calisma_ayarlari['gun'], calisma_ayarlari['limit'], calisma_ayarlari['esik'], calisma_ayarlari['koru'], uyg.gemini)
        if ayar.deneme or ayar.evet or (not sonuclar):
            ozet_yaz(sonuclar, calisma_ayarlari['esik'], ayrinti=ayar.deneme)
        if not sonuclar:
            return
        if ayar.deneme:
            return print('\n[DENEME MODU] Hiçbir şey taşınmadı.')
        if ayar.evet:
            tasinacaklar = [oge['m'] for oge in sonuclar if durum_bul(oge, {}, 'oneri') in SILINECEK_DURUMLAR]
            return tasi_ve_kaydet(baglanti, tasinacaklar) if tasinacaklar else print('Önerilen mail yok.')
        tarama_ekrani(uyg, baglanti, sonuclar)
    finally:
        uyg.kapat()

def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    ayarlar = ayarlari_oku()
    if len(sys.argv) == 1:
        uyg = Oturum(ayarlar)
        try:
            return menu(uyg)
        finally:
            uyg.kapat()
    try:
        komut_satiri(ayarlar)
    except TemizleyiciHatasi as e:
        sys.exit(f'! {e}')
if __name__ == '__main__':
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        sys.exit('\nÇıkıldı.')
