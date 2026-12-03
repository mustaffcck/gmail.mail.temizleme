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
_lOOll0O0llI = Path(__file__).resolve().parent
_I0Il110I1OI = _lOOll0O0llI / 'gmail_geri_al_kaydi.json'
_I1I0l0l1lO0 = _lOOll0O0llI / 'ayarlar.json'
_l1O1lIIl0ll = 'imap.gmail.com'
_l0l1l00IO11 = 100
_l1OO01lOll1 = 'https://myaccount.google.com/apppasswords'
_I001IIO0OlO = 'https://aistudio.google.com/apikey'
_IlOO10IOOO0 = {'eposta': '', 'gun': 0, 'esik': 4, 'limit': 1000, 'koru': [], 'gemini_model': 'gemini-3.5-flash-lite'}
_llO10O01lll = ['gemini-3.5-flash-lite', 'gemini-3.5-flash', 'gemini-3.1-flash-lite']
_IIlI1lll1lI = {'CATEGORY_PROMOTIONS': 'Reklamlar', 'CATEGORY_SOCIAL': 'Sosyal', 'CATEGORY_UPDATES': 'Bildirimler', 'CATEGORY_FORUMS': 'Forumlar'}
_lOO0O0lII0l = ['Reklamlar', 'Sosyal', 'Bildirimler', 'Forumlar', 'Bültenler', 'Birincil']
_I0llOIO10OO = {'CATEGORY_PROMOTIONS': 'category:promotions', 'CATEGORY_SOCIAL': 'category:social', 'CATEGORY_UPDATES': 'category:updates', 'CATEGORY_FORUMS': 'category:forums', 'STARRED': 'is:starred', 'IMPORTANT': 'is:important'}
_lI0lO1OOO1l = {'CATEGORY_PROMOTIONS': 3, 'CATEGORY_SOCIAL': 2, 'CATEGORY_FORUMS': 1, 'CATEGORY_UPDATES': 1, 'UNREAD': 1}
_lIllII01IOl = {'CATEGORY_PROMOTIONS': 'reklam sekmesi +3', 'CATEGORY_SOCIAL': 'sosyal sekmesi +2', 'CATEGORY_FORUMS': 'forum sekmesi +1', 'CATEGORY_UPDATES': 'bildirim sekmesi +1', 'UNREAD': 'okunmamış +1'}
_lII0ll01OlO = [('Reklamlar sekmesinde', 3), ('Sosyal sekmesinde', 2), ('Forumlar ya da Bildirimler sekmesinde', 1), ('Hiç açılmamış (okunmamış)', 1), ('Abonelikten çıkma (unsubscribe) linki var', 2), ('Gönderen no-reply, newsletter, info@ vb.', 1), ('Konuda indirim, kampanya, %50 gibi reklam dili', 2)]
_l0OllOlI11l = re.compile('no-?reply|do-?not-?reply|newsletter|bulten|bülten|kampanya|marketing|promo|info@|news@|notifications?@|mailer', re.I)
_IIlIIll1OI1 = re.compile('indirim|kampanya|fırsat|firsat|kupon|%\\s?\\d+|\\d+\\s?%|son gün|kaçırma|bedava|hediye|özel teklif|yeni sezon|sale|deal|offer|discount|newsletter|bülten|webinar', re.I)
_I0lOl0I00I1 = ['fatura', 'ödeme', 'odeme', 'dekont', 'şifre', 'sifre', 'parola', 'doğrulama', 'dogrulama', 'güvenlik', 'guvenlik', 'sipariş', 'siparis', 'kargo', 'randevu', 'sözleşme', 'sozlesme', 'e-devlet', 'vergi', 'maaş', 'invoice', 'receipt', 'payment', 'password', 'verification', 'security', 'otp', 'order', 'ticket', 'bilet']
_l1lO1OO0001 = re.compile('|'.join(map(re.escape, _I0lOl0I00I1)), re.I)
_I00l101ll10 = '-in:trash -in:spam -in:chats'
_IOO00OllIl1 = ('silinecek', 'eklendi')
_lOIlIIOOl1O = {'acik': True}
_l0OI101111O = 50
_l0lOI0lI1lI = 7
_I1O0OlOIlOI = 3
_lO1Ol0IOlOI = 'Sen bir e-posta temizlik asistanısın. Aşağıdaki her mail için, kullanıcının\ngelen kutusunda tutmasına gerek olmayan bir mail mi (reklam, kampanya, bülten, sosyal medya\nbildirimi, otomatik pazarlama, önemsiz otomatik bildirim) karar ver.\nKişisel yazışmalar, iş, okul, banka, fatura, ödeme, sipariş, kargo, güvenlik, hesap,\nrandevu ve resmi kurum mailleri gereksiz DEĞİLDİR. Emin değilsen "gereksiz": false de.\nSadece şu biçimde JSON dizi döndür, başka hiçbir şey yazma:\n[{"no": 0, "gereksiz": true, "neden": "en fazla 6 kelime"}]\nMailler (her satır bir JSON):\n'
class _l0lIIII00lI(Exception):
 pass
class _I10l0lll011(_l0lIIII00lI):
 def __init__(self, _IOl001O1I00, _llIl1110I1l):
  self._IOl001O1I00 = _IOl001O1I00
  super().__init__(f"{_llIl1110I1l} için eksik paket. Kurmak için:\n  {Path(sys.executable).name} -m pip install {' '.join(_IOl001O1I00)}")
def _IIII10O00I0(_l01I1OOOOOl, _IlIO1O1lOIl):
 print(f'\r  {min(_l01I1OOOOOl, _IlIO1O1lOIl)}/{_IlIO1O1lOIl}', end='', flush=True)
def _lllllOIOIl0(_IIII0I1011O):
 try:
  return str(make_header(decode_header(_IIII0I1011O)))
 except Exception:
  return _IIII0I1011O
def _I10OI0II0IO(_IIII0I1011O):
 return _IIII0I1011O if len(_IIII0I1011O) <= 4 else _IIII0I1011O[:2] + '*' * (len(_IIII0I1011O) - 4) + _IIII0I1011O[-2:]
def _I01lI0l1l1O(_l0O1l11lI1O, _I0Ol001lIlI=True):
 try:
  import msvcrt
 except ImportError:
  _IIII0I1011O = getpass.getpass(_l0O1l11lI1O)
  return _IIII0I1011O.replace(' ', '') if _I0Ol001lIlI else _IIII0I1011O
 print(_l0O1l11lI1O, end='', flush=True)
 _IO1llll11l1, _lllIIlI001O = ([], 0)
 while True:
  _IIl0Ol0lOll = msvcrt.getwch()
  if _IIl0Ol0lOll in ('\r', '\n'):
   print()
   return ''.join(_IO1llll11l1)
  if _IIl0Ol0lOll == '\x03':
   raise KeyboardInterrupt
  if _IIl0Ol0lOll in ('\x00', 'à'):
   msvcrt.getwch()
   continue
  if _IIl0Ol0lOll == '\x08':
   if _IO1llll11l1:
    _IO1llll11l1.pop()
  elif _IIl0Ol0lOll == ' ' and _I0Ol001lIlI:
   continue
  elif _IIl0Ol0lOll.isprintable():
   _IO1llll11l1.append(_IIl0Ol0lOll)
  _lIIIlIIIOOO = _I10OI0II0IO(''.join(_IO1llll11l1)) + (f'  ({len(_IO1llll11l1)}/16)' if _I0Ol001lIlI else '')
  print('\r' + _l0O1l11lI1O + _lIIIlIIIOOO + ' ' * max(0, _lllIIlI001O - len(_lIIIlIIIOOO)), end='', flush=True)
  print('\r' + _l0O1l11lI1O + _lIIIlIIIOOO, end='', flush=True)
  _lllIIlI001O = len(_lIIIlIIIOOO)
def _Illll1l0OlI(_l01l0O0Il1I):
 return bool(re.fullmatch('[^@\\s]+@[^@\\s]+\\.[^@\\s]+', _l01l0O0Il1I or ''))
def _Il0O0OIOI0l(_l0O1l11lI1O):
 return input(_l0O1l11lI1O + ' (e/h): ').strip().lower() in ('e', 'evet', 'y', 'yes')
def _l10ll1lIlll(_IOl001O1I00):
 print(f"Kuruluyor: {' '.join(_IOl001O1I00)}")
 if subprocess.run([sys.executable, '-m', 'pip', 'install', *_IOl001O1I00]).returncode != 0:
  raise _l0lIIII00lI('Paket kurulumu başarısız oldu.')
def _llllIIOI100(_IIII0I1011O, _l01I1OOOOOl):
 _IIII0I1011O = ' '.join(str(_IIII0I1011O).split())
 return _IIII0I1011O[:_l01I1OOOOOl - 1] + '…' if len(_IIII0I1011O) > _l01I1OOOOOl else _IIII0I1011O.ljust(_l01I1OOOOOl)
def _lI101l0OlOI():
 _l0Il000Ol0l = dict(_IlOO10IOOO0)
 if _I1I0l0l1lO0.exists():
  try:
   _l0Il000Ol0l.update(json.loads(_I1I0l0l1lO0.read_text(encoding='utf-8')))
  except Exception:
   print(f'  ! {_I1I0l0l1lO0.name} okunamadı, varsayılan ayarlar kullanılıyor.')
 return _l0Il000Ol0l
def _llIl0101lO0(_l0Il000Ol0l):
 _I1I0l0l1lO0.write_text(json.dumps(_l0Il000Ol0l, ensure_ascii=False, indent=2), encoding='utf-8')
def _lIOl1IlOO11(_I01OIllll1l):
 return 'tüm tarihler' if _I01OIllll1l <= 0 else f'{_I01OIllll1l} günden eski'
class _I1101IOOO1O:
 _III10lO10I0 = 'imap'
 def __init__(self, _IlllOOI1IIO, _IlIOOIlIOOO):
  print(f'{_l1O1lIIl0ll} adresine bağlanılıyor...')
  for _Ill10lOO1Ol in range(2):
   try:
    self._I1l01lO1l11 = imaplib.IMAP4_SSL(_l1O1lIIl0ll)
    break
   except OSError as _l01l0O0Il1I:
    if _Ill10lOO1Ol == 0:
     print('Bağlanılamadı, 3 saniye sonra tekrar deneniyor...')
     time.sleep(3)
     continue
    _I111lI0l1lO = 'getaddrinfo' in str(_l01l0O0Il1I) or isinstance(_l01l0O0Il1I, socket.gaierror)
    raise _l0lIIII00lI(("İnternet bağlantısı yok ya da DNS çalışmıyor: imap.gmail.com adresi bulunamadı.\n  - Wi-Fi / kablo bağlantını kontrol et, bir web sitesi açılıyor mu bak.\n  - VPN, proxy ya da güvenlik duvarı varsa kapatıp tekrar dene.\n  - Olmazsa CMD'de: ipconfig /flushdns" if _I111lI0l1lO else "Gmail'e bağlanılamadı (internet bağlantısı ya da güvenlik duvarı?).") + f'\n  Ayrıntı: {_l01l0O0Il1I}')
  try:
   self._I1l01lO1l11.login(_IlllOOI1IIO, _IlIOOIlIOOO)
  except imaplib.IMAP4.error:
   raise _l0lIIII00lI(f'Giriş başarısız.\n  - Normal Gmail şifren değil, 16 haneli UYGULAMA ŞİFRESİ gerekir:\n    {_l1OO01lOll1}\n  - Bunun için hesabında 2 adımlı doğrulama açık olmalı.\n  - Adresi doğru yazdığından emin ol.')
  self._I1lOlOllO1O = _IlllOOI1IIO
  self._IO11I0IOIIl = self._ll1O1I0IOIl('\\All')
  self._lI1000llO10 = self._ll1O1I0IOIl('\\Trash')
  self._lIOIOOII01O = ''
  print('Bağlandı.')
 def _ll1O1I0IOIl(self, _lIO1II0IO01):
  _II01O0ll0I1, _lO1IIlI10OO = self._I1l01lO1l11.list()
  for _IIII0I1011O in _lO1IIlI10OO:
   _IIII0I1011O = _IIII0I1011O.decode(errors='replace') if isinstance(_IIII0I1011O, bytes) else str(_IIII0I1011O)
   _IOll1OO0000 = re.match('\\((.*?)\\)', _IIII0I1011O)
   if _IOll1OO0000 and _lIO1II0IO01 in _IOll1OO0000.group(1).split():
    return _IIII0I1011O.rsplit(' "/" ', 1)[1]
  raise _l0lIIII00lI(f"Gmail'de {_lIO1II0IO01} klasörü bulunamadı (Gmail ayarları > IMAP'te gizlenmiş olabilir).")
 @staticmethod
 def _I0ll010ll1O(_IIII0I1011O):
  return '"' + _IIII0I1011O.replace('\\', '\\\\').replace('"', '\\"') + '"'
 def _l001O10I0ll(self, _IllI0OllI00):
  _lOl1lO01111, _lO10000100l = self._I1l01lO1l11.uid('SEARCH', 'X-GM-RAW', self._I0ll010ll1O(_IllI0OllI00))
  return [_l0Ol0IO1IOl.decode() for _l0Ol0IO1IOl in _lO10000100l[0].split()] if _lOl1lO01111 == 'OK' and _lO10000100l and _lO10000100l[0] else []
 def _lO0OI0IllOl(self):
  try:
   return self._I1l01lO1l11.noop()[0] == 'OK'
  except Exception:
   return False
 def _ll0l1lO00OI(self, _IllI0OllI00, _l0lOl0lI0O0):
  self._lIOIOOII01O = _IllI0OllI00
  self._I1l01lO1l11.select(self._IO11I0IOIIl)
  return self._l001O10I0ll(_IllI0OllI00)[-_l0lOl0lI0O0:]
 def _I0lI0O0OO1l(self, _ll00Ill0lII):
  _Il1IOIl1100 = set(_ll00Ill0lII)
  _ll01OIO111I = {}
  for _l11OOIII1Ol, _l1lIlO01ll1 in _I0llOIO10OO.items():
   for _l0Ol0IO1IOl in self._l001O10I0ll(f'{self._lIOIOOII01O} {_l1lIlO01ll1}'):
    if _l0Ol0IO1IOl in _Il1IOIl1100:
     _ll01OIO111I.setdefault(_l0Ol0IO1IOl, []).append(_l11OOIII1Ol)
  _l1OlI1IllIl = []
  for _IIlI1IlIl1I in range(0, len(_ll00Ill0lII), _l0l1l00IO11):
   _lOl1lO01111, _lO10000100l = self._I1l01lO1l11.uid('FETCH', ','.join(_ll00Ill0lII[_IIlI1IlIl1I:_IIlI1IlIl1I + _l0l1l00IO11]), '(X-GM-MSGID FLAGS BODY.PEEK[HEADER.FIELDS (FROM SUBJECT LIST-UNSUBSCRIBE)])')
   for _l00ll0I0I0I, _II1I0OIIl1l in enumerate(_lO10000100l if _lOl1lO01111 == 'OK' else []):
    if not isinstance(_II1I0OIIl1l, tuple):
     continue
    _II0O1IOl10O = _lO10000100l[_l00ll0I0I0I + 1] if _l00ll0I0I0I + 1 < len(_lO10000100l) and isinstance(_lO10000100l[_l00ll0I0I0I + 1], bytes) else b''
    _lO1IO1l1l0l = (_II1I0OIIl1l[0] + b' ' + _II0O1IOl10O).decode(errors='replace')
    _ll1I1l1lOII, _l0OlO1l00Ol = (re.search('UID (\\d+)', _lO1IO1l1l0l), re.search('X-GM-MSGID (\\d+)', _lO1IO1l1l0l))
    if not _ll1I1l1lOII or not _l0OlO1l00Ol:
     continue
    _l1lIO1IlOOI = re.search('FLAGS \\((.*?)\\)', _lO1IO1l1l0l)
    _Il01OI0IllI = email.message_from_string(_II1I0OIIl1l[1].decode('utf-8', errors='replace'))
    _l11OOIII1Ol = list(_ll01OIO111I.get(_ll1I1l1lOII.group(1), []))
    if not _l1lIO1IlOOI or '\\Seen' not in _l1lIO1IlOOI.group(1):
     _l11OOIII1Ol.append('UNREAD')
    _l1OlI1IllIl.append({'id': _l0OlO1l00Ol.group(1), 'uid': _ll1I1l1lOII.group(1), 'etiketler': _l11OOIII1Ol, 'kimden': _lllllOIOIl0(_Il01OI0IllI.get('From', '')), 'konu': _lllllOIOIl0(_Il01OI0IllI.get('Subject', '')) or '(konusuz)', 'abonelik': _Il01OI0IllI.get('List-Unsubscribe') is not None})
   _IIII10O00I0(_IIlI1IlIl1I + _l0l1l00IO11, len(_ll00Ill0lII))
  print()
  return _l1OlI1IllIl
 def _IO010lI1OIl(self, _lI0IO0I11II):
  self._I1l01lO1l11.select(self._IO11I0IOIIl)
  _IlIIO10I111 = {}
  for _IIlI1IlIl1I in range(0, len(_lI0IO0I11II), _l0l1l00IO11):
   _I1l1OOl1I0I = _lI0IO0I11II[_IIlI1IlIl1I:_IIlI1IlIl1I + _l0l1l00IO11]
   _lOl1lO01111, _lO10000100l = self._I1l01lO1l11.uid('MOVE', ','.join((_l100OIlOlO1['uid'] for _l100OIlOlO1 in _I1l1OOl1I0I)), self._lI1000llO10)
   if _lOl1lO01111 != 'OK':
    _IlIIO10I111.update({_l100OIlOlO1['id']: _lO10000100l for _l100OIlOlO1 in _I1l1OOl1I0I})
   _IIII10O00I0(_IIlI1IlIl1I + _l0l1l00IO11, len(_lI0IO0I11II))
  print()
  return _IlIIO10I111
 def _lII0Oll0IIl(self, _IOlO100l00I):
  self._I1l01lO1l11.select(self._lI1000llO10)
  _IlIIO10I111 = {}
  for _l01I1OOOOOl, _I0lI01I0ll0 in enumerate(_IOlO100l00I, 1):
   _lOl1lO01111, _lO10000100l = self._I1l01lO1l11.uid('SEARCH', 'X-GM-MSGID', _I0lI01I0ll0)
   _l0Ol0IO1IOl = _lO10000100l[0].decode().split() if _lOl1lO01111 == 'OK' and _lO10000100l and _lO10000100l[0] else []
   if not _l0Ol0IO1IOl:
    _IlIIO10I111[_I0lI01I0ll0] = 'çöp kutusunda bulunamadı (30 gün geçmiş olabilir)'
   else:
    _lOl1lO01111, _lO10000100l = self._I1l01lO1l11.uid('MOVE', ','.join(_l0Ol0IO1IOl), 'INBOX')
    if _lOl1lO01111 != 'OK':
     _IlIIO10I111[_I0lI01I0ll0] = _lO10000100l
   _IIII10O00I0(_l01I1OOOOOl, len(_IOlO100l00I))
  print()
  return _IlIIO10I111
 def _ll0IIO01II0(self):
  try:
   self._I1l01lO1l11.logout()
  except Exception:
   pass
def _IlIIO10OO00(_lO1IlO10I0O, _II0010lO1OI):
 try:
  from google import genai
 except ImportError:
  raise _I10l0lll011(['google-genai'], 'Yapay zeka (Gemini) desteği')
 if not _lO1IlO10I0O:
  raise _l0lIIII00lI('Gemini anahtarı girilmedi.')
 print('Gemini anahtarı doğrulanıyor...')
 _lI11Il0IO1I = genai.Client(api_key=_lO1IlO10I0O)
 try:
  next(iter(_lI11Il0IO1I.models.list(config={'page_size': 1})), None)
 except Exception as _l01l0O0Il1I:
  raise _l0lIIII00lI(f'Gemini anahtarı geçersiz ya da bağlanılamadı: {str(_l01l0O0Il1I)[:200]}\n  Ücretsiz anahtar: {_I001IIO0OlO}')
 print('Gemini bağlandı.')
 return (_lI11Il0IO1I, _II0010lO1OI)
def _l101OIOO101(_Il0O11IlOOO, _lI0IO0I11II):
 from google.genai import types
 _lI11Il0IO1I, _II0010lO1OI = _Il0O11IlOOO
 _l001lI0Ol0O, _ll1IOlOO0ll = ({}, set())
 print(f'Yapay zeka ({_II0010lO1OI}) {len(_lI0IO0I11II)} maili değerlendiriyor...')
 for _IIlI1IlIl1I in range(0, len(_lI0IO0I11II), _l0OI101111O):
  _l1lIOlOIOII = _lI0IO0I11II[_IIlI1IlIl1I:_IIlI1IlIl1I + _l0OI101111O]
  _lO1IIlI10OO = '\n'.join((json.dumps({'no': _l00ll0I0I0I, 'kimden': _l100OIlOlO1['kimden'], 'konu': _l100OIlOlO1['konu'], 'sekme': _lO000I0llIl(_l100OIlOlO1), 'abonelik_linki': _l100OIlOlO1['abonelik']}, ensure_ascii=False) for _l00ll0I0I0I, _l100OIlOlO1 in enumerate(_l1lIOlOIOII)))
  if _IIlI1IlIl1I:
   time.sleep(_l0lOI0lI1lI)
  try:
   for _Ill10lOO1Ol in range(_I1O0OlOIlOI + 1):
    try:
     _l0O1IOlIIIO = _lI11Il0IO1I.models.generate_content(model=_II0010lO1OI, contents=_lO1Ol0IOlOI + _lO1IIlI10OO, config=types.GenerateContentConfig(response_mime_type='application/json', temperature=0))
     break
    except Exception as _l01l0O0Il1I:
     _l0lO11O1Il1 = 'NOT_FOUND' in str(_l01l0O0Il1I) or '404' in str(_l01l0O0Il1I)
     _lIl1Ol01OOI = next((_lOllIOl0II1 for _lOllIOl0II1 in _llO10O01lll if _lOllIOl0II1 != _II0010lO1OI and _lOllIOl0II1 not in _ll1IOlOO0ll), None)
     if _l0lO11O1Il1 and _lIl1Ol01OOI:
      print(f'\n  … {_II0010lO1OI} artık kullanılamıyor, {_lIl1Ol01OOI} deneniyor')
      _ll1IOlOO0ll.add(_II0010lO1OI)
      _II0010lO1OI = _lIl1Ol01OOI
      continue
     _ll001I0IIII = '429' in str(_l01l0O0Il1I) or 'RESOURCE_EXHAUSTED' in str(_l01l0O0Il1I)
     if not _ll001I0IIII or _Ill10lOO1Ol == _I1O0OlOIlOI:
      raise
     print(f'\n  … ücretsiz kota sınırı, {30 * (_Ill10lOO1Ol + 1)} sn bekleniyor')
     time.sleep(30 * (_Ill10lOO1Ol + 1))
   for _IIl0Ol0lOll in json.loads(_l0O1IOlIIIO.text):
    _l00ll0I0I0I = int(_IIl0Ol0lOll['no'])
    if 0 <= _l00ll0I0I0I < len(_l1lIOlOIOII):
     _l001lI0Ol0O[_l1lIOlOIOII[_l00ll0I0I0I]['id']] = (_IIl0Ol0lOll.get('gereksiz') is True, str(_IIl0Ol0lOll.get('neden', ''))[:60])
  except Exception as _l01l0O0Il1I:
   print(f'\n  ! Yapay zeka hatası: {str(_l01l0O0Il1I)[:200]}\n    Bu {len(_l1lIOlOIOII)} mail için kural puanı kullanılacak.')
  _IIII10O00I0(_IIlI1IlIl1I + _l0OI101111O, len(_lI0IO0I11II))
 print()
 return _l001lI0Ol0O
def _lO000I0llIl(_l100OIlOlO1):
 return next((_III10lO10I0 for _l01l0O0Il1I, _III10lO10I0 in _IIlI1lll1lI.items() if _l01l0O0Il1I in _l100OIlOlO1['etiketler']), 'Bültenler' if _l100OIlOlO1['abonelik'] else 'Birincil')
def _IIlI1O0I0Ol(_l100OIlOlO1, _Il111OlIlII):
 _lOOO0I0I1l0 = _l100OIlOlO1['kimden'].lower()
 _lOI0O1l10O0 = next((_I1l011lOIlO for _I1l011lOIlO in _Il111OlIlII if _I1l011lOIlO in _lOOO0I0I1l0), None)
 _IIOOll0Illl = _l1lO1OO0001.search(_l100OIlOlO1['konu'])
 if _lOI0O1l10O0:
  _lIO1I1l001O = f'korunan gönderen ({_lOI0O1l10O0})'
 elif 'STARRED' in _l100OIlOlO1['etiketler']:
  _lIO1I1l001O = 'yıldızlı mail'
 elif 'IMPORTANT' in _l100OIlOlO1['etiketler']:
  _lIO1I1l001O = "Gmail 'önemli' işaretlemiş"
 elif _IIOOll0Illl:
  _lIO1I1l001O = f"konuda önemli kelime: '{_IIOOll0Illl.group(0).lower()}'"
 else:
  _lIO1I1l001O = None
 _I1l1OOl1I0I, _l01I1OOOOOl = (0, [])
 for _l01l0O0Il1I, _lll0IlOO1ll in _lI0lO1OOO1l.items():
  if _l01l0O0Il1I in _l100OIlOlO1['etiketler']:
   _I1l1OOl1I0I += _lll0IlOO1ll
   _l01I1OOOOOl.append(_lIllII01IOl[_l01l0O0Il1I])
 if _l100OIlOlO1['abonelik']:
  _I1l1OOl1I0I += 2
  _l01I1OOOOOl.append('abonelik linki +2')
 if _l0OllOlI11l.search(_l100OIlOlO1['kimden']):
  _I1l1OOl1I0I += 1
  _l01I1OOOOOl.append('toplu gönderen +1')
 if _IIlIIll1OI1.search(_l100OIlOlO1['konu']):
  _I1l1OOl1I0I += 2
  _l01I1OOOOOl.append('reklam dili +2')
 return (_I1l1OOl1I0I, _l01I1OOOOOl, _lIO1I1l001O)
def _Il10Ol0ll0l(_I1l011lOIlO):
 return _I1l011lOIlO['puan'] - (1 if 'UNREAD' in _I1l011lOIlO['m']['etiketler'] else 0) > 0
def _ll1l11I1l0l(_IOll1OO0000, _I01OIllll1l, _l0lOl0lI0O0, _lll1l0IOI0I, _Il111OlIlII, _Il0O11IlOOO=None):
 _IllI0OllI00 = _I00l101ll10 + (f' older_than:{_I01OIllll1l}d' if _I01OIllll1l > 0 else '')
 print(f'Mailler aranıyor ({_lIOl1IlOO11(_I01OIllll1l)}, en fazla {_l0lOl0lI0O0})...')
 _IOlO100l00I = _IOll1OO0000._ll0l1lO00OI(_IllI0OllI00, _l0lOl0lI0O0)
 if not _IOlO100l00I:
  return []
 print(f'{len(_IOlO100l00I)} mail bulundu, kategorize ediliyor...')
 _lI0lIOOlO0I = []
 for _l100OIlOlO1 in _IOll1OO0000._I0lI0O0OO1l(_IOlO100l00I):
  _IlI1I0IIlI0, _IlII1lllllI, _lIO1I1l001O = _IIlI1O0I0Ol(_l100OIlOlO1, _Il111OlIlII)
  _lI0lIOOlO0I.append({'m': _l100OIlOlO1, 'puan': _IlI1I0IIlI0, 'neden': _IlII1lllllI, 'koruma': _lIO1I1l001O, 'oneri': _lIO1I1l001O is None and _IlI1I0IIlI0 >= _lll1l0IOI0I, 'esik_gecti': _IlI1I0IIlI0 >= _lll1l0IOI0I})
 if _Il0O11IlOOO:
  _lOI0I00lll1 = [_I1l011lOIlO['m'] for _I1l011lOIlO in _lI0lIOOlO0I if not _I1l011lOIlO['koruma'] and _Il10Ol0ll0l(_I1l011lOIlO)]
  _l001lI0Ol0O = _l101OIOO101(_Il0O11IlOOO, _lOI0I00lll1) if _lOI0I00lll1 else {}
  for _I1l011lOIlO in _lI0lIOOlO0I:
   if _I1l011lOIlO['m']['id'] in _l001lI0Ol0O:
    _I1l011lOIlO['oneri'], _I0IOOlOII1l = _l001lI0Ol0O[_I1l011lOIlO['m']['id']]
    _I1l011lOIlO['neden'] = _I1l011lOIlO['neden'] + [f"yapay zeka: {_I0IOOlOII1l or ('gereksiz' if _I1l011lOIlO['oneri'] else 'gerekli')}"]
 _lI0lIOOlO0I.sort(key=lambda _I1l011lOIlO: (_lOO0O0lII0l.index(_lO000I0llIl(_I1l011lOIlO['m'])), -_I1l011lOIlO['puan']))
 return _lI0lIOOlO0I
def _IlIlIllO0Il(_I1l011lOIlO):
 return _I1l011lOIlO['koruma'] if _lOIlIIOOl1O['acik'] else None
def _IlIOl0lIl1I(_I1l011lOIlO):
 if _IlIlIllO0Il(_I1l011lOIlO):
  return False
 return _I1l011lOIlO.get('esik_gecti', False) if _I1l011lOIlO['koruma'] else _I1l011lOIlO['oneri']
def _l1llI01Oll1():
 return 'AÇIK' if _lOIlIIOOl1O['acik'] else 'KAPALI (korunan mailler de silinebilir!)'
def _I0IO10lIIl1():
 if not _lOIlIIOOl1O['acik']:
  _lOIlIIOOl1O['acik'] = True
  return print('Koruma modu AÇILDI. Korunan maillere yine dokunulmaz.')
 print('\n  !!! DİKKAT: KORUMA MODU KAPATILIYOR !!!')
 print("  Kapalıyken yıldızlı, Gmail'in 'önemli' dediği, korunan gönderenlerden gelen ve konusunda")
 print('  fatura/şifre/sipariş vb. geçen mailler de NORMAL mail gibi puanlanır ve silinebilir.')
 print('  Sadece bu oturum için geçerlidir; program her açılışta koruma AÇIK başlar.')
 if _Il0O0OIOI0l('  Koruma modu KAPATILSIN mı?'):
  _lOIlIIOOl1O['acik'] = False
  print('Koruma modu KAPATILDI. Silmeden önce listeyi dikkatle kontrol edin.')
 else:
  print('Koruma açık kaldı.')
def _l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10):
 if _IlIlIllO0Il(_I1l011lOIlO):
  return 'korunuyor'
 _IIII0I1011O = _Il1Il00lOOl.get(_I1l011lOIlO['m']['id'])
 if _IIII0I1011O is False:
  return 'çıkarıldı'
 if _IIII0I1011O is True:
  return 'eklendi'
 return 'silinecek' if _IlIOl0lIl1I(_I1l011lOIlO) or _l1111O1II10 == 'tumu' else 'kalacak'
def _l001lOl0IOI(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10):
 _lO10000100l, _IIlI1IlIl1I = (_l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10), _I1l011lOIlO['m']['id'])
 if _lO10000100l == 'silinecek':
  _Il1Il00lOOl[_IIlI1IlIl1I] = False
 elif _lO10000100l in ('eklendi', 'çıkarıldı'):
  _Il1Il00lOOl.pop(_IIlI1IlIl1I, None)
 elif _lO10000100l == 'kalacak':
  _Il1Il00lOOl[_IIlI1IlIl1I] = True
def _I0O10OlI00l(_I1l011lOIlO):
 if _IlIlIllO0Il(_I1l011lOIlO):
  return 'KORUNUYOR: ' + _I1l011lOIlO['koruma']
 _l0OOO11O0OO = f"KORUMA KAPALI ({_I1l011lOIlO['koruma']}) | " if _I1l011lOIlO['koruma'] else ''
 return _l0OOO11O0OO + (f"puan {_I1l011lOIlO['puan']}: " + ', '.join(_I1l011lOIlO['neden']) if _I1l011lOIlO['neden'] else 'puan 0: reklam işareti yok')
def _l0lllII0OlO(_l100OIlOlO1):
 _III10lO10I0, _IlllOOI1IIO = parseaddr(_l100OIlOlO1['kimden'])
 _IlllOOI1IIO = (_IlllOOI1IIO or _l100OIlOlO1['kimden']).lower()
 return (_III10lO10I0.strip() or _IlllOOI1IIO, _IlllOOI1IIO)
def _Illl0I00lI1(_IlllOOI1IIO):
 return _IlllOOI1IIO.rsplit('@', 1)[-1] if '@' in _IlllOOI1IIO else _IlllOOI1IIO
def _IOOlO0lIl0I(_lll0IlOO1ll, _lOlO10ll1Ol):
 return str(_lll0IlOO1ll).rjust(_lOlO10ll1Ol) if isinstance(_lll0IlOO1ll, int) else _llllIIOI100(_lll0IlOO1ll, _lOlO10ll1Ol)
def _l1l10IlIOI0(_I0ll1I0I1Ol, _lII1l1O0llI, _lO1IIlI10OO):
 print('  ' + ' │ '.join((_llllIIOI100(_Il01OI0IllI, _lOlO10ll1Ol) for _Il01OI0IllI, _lOlO10ll1Ol in zip(_I0ll1I0I1Ol, _lII1l1O0llI))))
 print('  ' + '─┼─'.join(('─' * _lOlO10ll1Ol for _lOlO10ll1Ol in _lII1l1O0llI)))
 for _IIII0I1011O in _lO1IIlI10OO:
  print('  ' + ' │ '.join((_IOOlO0lIl0I(_lll0IlOO1ll, _lOlO10ll1Ol) for _lll0IlOO1ll, _lOlO10ll1Ol in zip(_IIII0I1011O, _lII1l1O0llI))))
 if not _lO1IIlI10OO:
  print('  (boş)')
def _l0IO100IO0I(_lI0lIOOlO0I):
 _I0lI01I0ll0 = {_III10lO10I0: [] for _III10lO10I0 in _lOO0O0lII0l}
 for _I1l011lOIlO in _lI0lIOOlO0I:
  _I0lI01I0ll0[_lO000I0llIl(_I1l011lOIlO['m'])].append(_I1l011lOIlO)
 return {_III10lO10I0: _I01I1110IOl for _III10lO10I0, _I01I1110IOl in _I0lI01I0ll0.items() if _I01I1110IOl}
def _II1lO0OOOIl(_lI0lIOOlO0I):
 _IIl0Ol0lOll = Counter((_Illl0I00lI1(_l0lllII0OlO(_I1l011lOIlO['m'])[1]) for _I1l011lOIlO in _lI0lIOOlO0I))
 _IIII0I1011O = ', '.join((f'{_lO10000100l} ({_l01I1OOOOOl})' for _lO10000100l, _l01I1OOOOOl in _IIl0Ol0lOll.most_common(2)))
 return _IIII0I1011O + (f' +{len(_IIl0Ol0lOll) - 2}' if len(_IIl0Ol0lOll) > 2 else '') if _IIl0Ol0lOll else '-'
def _Il00l01OIOl(_IIII0I1011O, _l01I1OOOOOl):
 _l1OlI1IllIl = set()
 for _l1lIOlOIOII in re.split('[,\\s]+', _IIII0I1011O.strip()):
  if not _l1lIOlOIOII:
   continue
  _l0Il000Ol0l = re.fullmatch('(\\d+)-(\\d+)', _l1lIOlOIOII)
  if _l0Il000Ol0l:
   _I1l011lOIlO, _lOllIOl0II1 = sorted((int(_l0Il000Ol0l[1]), int(_l0Il000Ol0l[2])))
   _l1OlI1IllIl.update(range(_I1l011lOIlO, _lOllIOl0II1 + 1))
  elif _l1lIOlOIOII.isdigit():
   _l1OlI1IllIl.add(int(_l1lIOlOIOII))
  else:
   return None
 _l1OlI1IllIl = {_IIlI1IlIl1I for _IIlI1IlIl1I in _l1OlI1IllIl if 1 <= _IIlI1IlIl1I <= _l01I1OOOOOl}
 return _l1OlI1IllIl or None
def _I11lII11001(_lI0lIOOlO0I):
 return (sum(('UNREAD' in _I1l011lOIlO['m']['etiketler'] for _I1l011lOIlO in _lI0lIOOlO0I)), sum((1 for _I1l011lOIlO in _lI0lIOOlO0I if _IlIOl0lIl1I(_I1l011lOIlO))), sum((1 for _I1l011lOIlO in _lI0lIOOlO0I if _IlIlIllO0Il(_I1l011lOIlO))))
def _I1Oll1lI1IO(_lOIlO00OIOl, _l1l1l0ll1ll=None):
 _lO1IIlI10OO = []
 for _IIlI1IlIl1I, (_III10lO10I0, _lI0lIOOlO0I) in enumerate(_lOIlO00OIOl.items(), 1):
  _lIlI1ll0lIO, _I01O1Ol0I0l, _IOO010l11lO = _I11lII11001(_lI0lIOOlO0I)
  _I1001l1l0lO = next((_I1l011lOIlO for _I1l011lOIlO in _lI0lIOOlO0I if _IlIOl0lIl1I(_I1l011lOIlO)), _lI0lIOOlO0I[0])['m']['konu']
  _IIOlOl0lO0l = (_IIlI1IlIl1I, _III10lO10I0, len(_lI0lIOOlO0I), _lIlI1ll0lIO, _I01O1Ol0I0l, _IOO010l11lO, _II1lO0OOOIl(_lI0lIOOlO0I), _I1001l1l0lO)
  _lO1IIlI10OO.append(('[x]' if _III10lO10I0 in _l1l1l0ll1ll else '[ ]',) + _IIOlOl0lO0l if _l1l1l0ll1ll is not None else _IIOlOl0lO0l)
 _lO1IO1l1l0l = ['No', 'Kategori', 'Toplam', 'Okunmamış', 'Önerilen', 'Korunan', 'Nereden geliyor', 'Örnek konu']
 _II0llll0O0l = [2, 11, 6, 9, 8, 7, 24, 22]
 if _l1l1l0ll1ll is not None:
  _lO1IO1l1l0l, _II0llll0O0l = (['Seç'] + _lO1IO1l1l0l, [3] + _II0llll0O0l)
 _l1l10IlIOI0(_lO1IO1l1l0l, _II0llll0O0l, _lO1IIlI10OO)
 print('  Önerilen = gereksiz görünen (puanı eşiği geçen / yapay zekanın seçtiği)   ' + ('Korunan = asla silinmez' if _lOIlIIOOl1O['acik'] else 'KORUMA KAPALI: korunanlar da silinebilir'))
def _lO11lIIl0Il(_lI0lIOOlO0I, _Il1Il00lOOl, _l1111O1II10, _IIIl11Il1lI=False):
 _lO1IIlI10OO = []
 for _IIlI1IlIl1I, _I1l011lOIlO in enumerate(_lI0lIOOlO0I, 1):
  _l100OIlOlO1 = _I1l011lOIlO['m']
  _IIlOlIO1OOO = 'hayır' if 'UNREAD' in _l100OIlOlO1['etiketler'] else 'evet'
  _l0OOO11O0OO = (_IIlI1IlIl1I, _l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10), _IIlOlIO1OOO, _I1l011lOIlO['puan'])
  _lO1IIlI10OO.append(_l0OOO11O0OO + ((_l0lllII0OlO(_l100OIlOlO1)[0],) if _IIIl11Il1lI else ()) + (_l100OIlOlO1['konu'], _I0O10OlI00l(_I1l011lOIlO)))
 if _IIIl11Il1lI:
  _l1l10IlIOI0(['No', 'Durum', 'Okundu', 'Puan', 'Gönderen', 'Konu', 'Neden / koruma'], [3, 9, 6, 4, 16, 28, 32], _lO1IIlI10OO)
 else:
  _l1l10IlIOI0(['No', 'Durum', 'Okundu', 'Puan', 'Konu', 'Neden / koruma'], [3, 9, 6, 4, 34, 44], _lO1IIlI10OO)
def _lOlIIOIll1O(_lI0lIOOlO0I, _lll1l0IOI0I, _IIlOl1O0I0I=False):
 if not _lI0lIOOlO0I:
  return print('Taranacak mail bulunamadı.')
 _lIlI1ll0lIO, _I01O1Ol0I0l, _IOO010l11lO = _I11lII11001(_lI0lIOOlO0I)
 print(f'\nTARAMA SONUCU: {len(_lI0lIOOlO0I)} mail | okunmamış {_lIlI1ll0lIO} | önerilen {_I01O1Ol0I0l} | korunan {_IOO010l11lO} | eşik {_lll1l0IOI0I}\n')
 _lOIlO00OIOl = _l0IO100IO0I(_lI0lIOOlO0I)
 _I1Oll1lI1IO(_lOIlO00OIOl)
 if _IIlOl1O0I0I:
  for _III10lO10I0, _I01I1110IOl in _lOIlO00OIOl.items():
   _l0OOO11O0OO = [_I1l011lOIlO for _I1l011lOIlO in _I01I1110IOl if _IlIOl0lIl1I(_I1l011lOIlO)]
   if _l0OOO11O0OO:
    print(f'\n[{_III10lO10I0}] önerilen {len(_l0OOO11O0OO)} mail')
    _lO11lIIl0Il(_l0OOO11O0OO, {}, 'oneri', _IIIl11Il1lI=True)
def _II1O1l0OlIl(_II1I0OIIl1l):
 _l0Il000Ol0l = _II1I0OIIl1l._IO001lI00OI
 print('NASIL KARAR VERİYOR?  (koruma ve eşik)\n')
 print(f"1) TARAMA: Çöp kutusu, spam ve sohbetler hariç TÜM mailler ({_lIOl1IlOO11(_l0Il000Ol0l['gun'])},")
 print(f"   en fazla {_l0Il000Ol0l['limit']}) taranır; okunmuş/okunmamış hepsi kategorize edilir:")
 print("     Reklamlar / Sosyal / Bildirimler / Forumlar = Gmail'in kendi sekmeleri")
 print("     Bültenler = Birincil'de olup abonelikten çıkma linki olanlar")
 print('     Birincil  = geri kalan (kişisel) mailler\n')
 print("2) KORUMA: Şunlara ASLA dokunulmaz (tabloda 'korunuyor' ve nedeni yazar):")
 print(f"     - Korunan gönderenler listesi (menü 5)  -> şu an {len(_l0Il000Ol0l['koru'])} kayıt")
 print('     - Yıldızlı mailler')
 print("     - Gmail'in 'önemli' olarak işaretledikleri")
 print('     - Konusunda şu kelimeler geçenler:')
 for _IIOlOl0lO0l in textwrap.wrap(', '.join(_I0lOl0I00I1), 86):
  print('       ' + _IIOlOl0lO0l)
 print('\n3) PUAN: Korunmayan her maile gereksizlik puanı verilir:')
 _l1l10IlIOI0(['Durum', 'Puan'], [48, 4], [(_lO10000100l, _I1l1OOl1I0I) for _lO10000100l, _I1l1OOl1I0I in _lII0ll01OlO])
 print(f"\n4) EŞİK (şu an {_l0Il000Ol0l['esik']}): Puanı eşiğe eşit ya da büyük olan korunmayan mail 'önerilen' olur.")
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
 print(f"\n7) KORUMA MODU (şu an {_l1llI01Oll1()}): Ayarlar > 7 ya da tarama ekranında 'p' ile")
 print('   kapatılabilir. Kapalıyken 2. maddedeki korunan mailler de normal mail gibi puanlanır;')
 print("   eşiği geçerse önerilir, 'TÜMÜ' modunda hepsi silinir. Her açılışta koruma AÇIK başlar.")
def _IlII0lllIlO(_lI0lIOOlO0I, _Il1Il00lOOl, _l1111O1II10, _IOIl1OOIIll, _IIIl11Il1lI=False):
 while True:
  _IOO0l1OII1l()
  print(f'  {_IOIl1OOIIll}\n')
  _lO11lIIl0Il(_lI0lIOOlO0I, _Il1Il00lOOl, _l1111O1II10, _IIIl11Il1lI)
  print('\n  h 2 / h 1,4 : mail(ler)i silinecekler listesine ekle / çıkar      0 : geri')
  _lOI0O1l10O0 = input('\n  Komut: ').strip().lower()
  if _lOI0O1l10O0 in ('0', ''):
   return
  for _IIlI1IlIl1I in (_Il00l01OIOl(_lOI0O1l10O0[1:], len(_lI0lIOOlO0I)) if _lOI0O1l10O0.startswith('h') else None) or ():
   _l001lOl0IOI(_lI0lIOOlO0I[_IIlI1IlIl1I - 1], _Il1Il00lOOl, _l1111O1II10)
def _lIII00lIlI0(_II1I0OIIl1l, _III10lO10I0, _lI0lIOOlO0I, _Il1Il00lOOl, _l1111O1II10, _l1O10lOO1O1):
 _lIO100lOOlO = ''
 while True:
  _IOO0l1OII1l()
  _I01lOlI0OOI = {}
  for _I1l011lOIlO in _lI0lIOOlO0I:
   _I01lOlI0OOI.setdefault(_l0lllII0OlO(_I1l011lOIlO['m'])[1], []).append(_I1l011lOIlO)
  _l0Ill1ll0lI = sorted(_I01lOlI0OOI.items(), key=lambda _ll111OOIlI1: -len(_ll111OOIlI1[1]))
  _I0lIO0lOl0I = sum((1 for _I1l011lOIlO in _lI0lIOOlO0I if _l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10) in _IOO00OllIl1))
  _lIlI1ll0lIO, _I01O1Ol0I0l, _IOO010l11lO = _I11lII11001(_lI0lIOOlO0I)
  print(f'  [{_III10lO10I0}] {len(_lI0lIOOlO0I)} mail, {len(_l0Ill1ll0lI)} gönderen | okunmamış {_lIlI1ll0lIO} | önerilen {_I01O1Ol0I0l} | korunan {_IOO010l11lO} | silinecek {_I0lIO0lOl0I}')
  if not _l1O10lOO1O1:
   print('  (Bu kategori ana tabloda SEÇİLİ DEĞİL; silmek için ana tabloda numarasını yazın.)')
  print()
  _lO1IIlI10OO = []
  for _IIlI1IlIl1I, (_IlllOOI1IIO, _l00l0I0l00I) in enumerate(_l0Ill1ll0lI, 1):
   _lO1IIlI10OO.append((_IIlI1IlIl1I, _l0lllII0OlO(_l00l0I0l00I[0]['m'])[0], _IlllOOI1IIO, len(_l00l0I0l00I), sum(('UNREAD' in _I1l011lOIlO['m']['etiketler'] for _I1l011lOIlO in _l00l0I0l00I)), sum((1 for _I1l011lOIlO in _l00l0I0l00I if _l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10) in _IOO00OllIl1)), _l00l0I0l00I[0]['m']['konu']))
  _l1l10IlIOI0(['No', 'Gönderen', 'Adres', 'Mail', 'Okunmamış', 'Silinecek', 'Son konu'], [3, 18, 26, 4, 9, 9, 28], _lO1IIlI10OO)
  print('\n  ─ Komutlar ─')
  print('  3      : 3 numaralı gönderenin maillerini, puanlarını ve koruma nedenlerini göster')
  print('  h 3    : 3 numaralı gönderenin maillerini silinecekler listesine ekle / çıkar (h 1,4 de olur)')
  print('  k 3    : 3 numaralı gönderen korunanlara eklensin (bir daha hiç dokunulmaz)')
  print('  a      : bu kategorideki tüm mailleri listele')
  print('  0      : geri')
  if _lIO100lOOlO:
   print(f'\n  ! {_lIO100lOOlO}')
   _lIO100lOOlO = ''
  _lOI0O1l10O0 = input('\n  Komut: ').strip().lower()
  if _lOI0O1l10O0 in ('0', ''):
   return
  if _lOI0O1l10O0 == 'a':
   _IlII0lllIlO(_lI0lIOOlO0I, _Il1Il00lOOl, _l1111O1II10, f'[{_III10lO10I0}] tüm mailler', _IIIl11Il1lI=True)
  elif _lOI0O1l10O0[:1] in ('h', 'k'):
   _l01I1OOOOOl = _Il00l01OIOl(_lOI0O1l10O0[1:], len(_l0Ill1ll0lI))
   if not _l01I1OOOOOl:
    _lIO100lOOlO = f'Örnek: {_lOI0O1l10O0[:1]} 3'
    continue
   for _IIlI1IlIl1I in sorted(_l01I1OOOOOl):
    _IlllOOI1IIO, _l00l0I0l00I = _l0Ill1ll0lI[_IIlI1IlIl1I - 1]
    if _lOI0O1l10O0[0] == 'k':
     if _IlllOOI1IIO not in _II1I0OIIl1l._IO001lI00OI['koru']:
      _II1I0OIIl1l._IO001lI00OI['koru'].append(_IlllOOI1IIO)
     for _I1l011lOIlO in _l00l0I0l00I:
      _I1l011lOIlO['koruma'] = f'korunan gönderen ({_IlllOOI1IIO})'
     _lIO100lOOlO = f"Korunanlara eklendi: {', '.join((_l0Ill1ll0lI[_l00ll0I0I0I - 1][0] for _l00ll0I0I0I in sorted(_l01I1OOOOOl)))}"
    elif any((_l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10) in _IOO00OllIl1 for _I1l011lOIlO in _l00l0I0l00I)):
     for _I1l011lOIlO in _l00l0I0l00I:
      if _l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10) == 'silinecek':
       _Il1Il00lOOl[_I1l011lOIlO['m']['id']] = False
      elif _l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10) == 'eklendi':
       _Il1Il00lOOl.pop(_I1l011lOIlO['m']['id'], None)
    else:
     for _I1l011lOIlO in _l00l0I0l00I:
      if _l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10) == 'kalacak':
       _Il1Il00lOOl[_I1l011lOIlO['m']['id']] = True
      elif _l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10) == 'çıkarıldı':
       _Il1Il00lOOl.pop(_I1l011lOIlO['m']['id'], None)
   if _lOI0O1l10O0[0] == 'k':
    _II1I0OIIl1l._llIII10IIlI()
  elif _lOI0O1l10O0.isdigit() and 1 <= int(_lOI0O1l10O0) <= len(_l0Ill1ll0lI):
   _IlllOOI1IIO, _l00l0I0l00I = _l0Ill1ll0lI[int(_lOI0O1l10O0) - 1]
   _IlII0lllIlO(_l00l0I0l00I, _Il1Il00lOOl, _l1111O1II10, f"[{_III10lO10I0}] {_l0lllII0OlO(_l00l0I0l00I[0]['m'])[0]} <{_IlllOOI1IIO}> - {len(_l00l0I0l00I)} mail")
  else:
   _lIO100lOOlO = 'Anlaşılmadı. Numara ya da komut girin.'
def _IlIIl1l0OIl(_II1I0OIIl1l, _IOll1OO0000, _lI0lIOOlO0I):
 _lOIlO00OIOl = _l0IO100IO0I(_lI0lIOOlO0I)
 _ll011l0lII0 = list(_lOIlO00OIOl)
 _l1l1l0ll1ll, _Il1Il00lOOl, _l1111O1II10, _lIO100lOOlO = (set(), {}, 'oneri', '')
 def _l0lO10Ol0Ol(_III10lO10I0):
  return [_I1l011lOIlO for _I1l011lOIlO in _lOIlO00OIOl[_III10lO10I0] if _l001lI10III(_I1l011lOIlO, _Il1Il00lOOl, _l1111O1II10) in _IOO00OllIl1]
 while True:
  _IOO0l1OII1l()
  _lIlI1ll0lIO, _I01O1Ol0I0l, _IOO010l11lO = _I11lII11001(_lI0lIOOlO0I)
  print(f"  TARAMA SONUCU: {len(_lI0lIOOlO0I)} mail kategorize edildi | okunmamış {_lIlI1ll0lIO} | önerilen {_I01O1Ol0I0l} | korunan {_IOO010l11lO} | eşik {_II1I0OIIl1l._IO001lI00OI['esik']}" + (f' | yapay zeka: {_II1I0OIIl1l._Il0O11IlOOO[1]}' if _II1I0OIIl1l._Il0O11IlOOO else ''))
  print(f'  Koruma modu: {_l1llI01Oll1()}')
  print()
  _I1Oll1lI1IO(_lOIlO00OIOl, _l1l1l0ll1ll)
  _I1lOl10IIO1 = sum((len(_l0lO10Ol0Ol(_l0Il000Ol0l)) for _l0Il000Ol0l in _l1l1l0ll1ll))
  print(f"\n  Silme modu : {('ÖNERİLENLER (sadece önerilen mailler)' if _l1111O1II10 == 'oneri' else 'TÜMÜ (korunanlar hariç hepsi)' if _lOIlIIOOl1O['acik'] else 'TÜMÜ (KORUMA KAPALI: korunanlar dahil hepsi)')}")
  print(f'  Seçili     : {len(_l1l1l0ll1ll)} kategori  ->  {_I1lOl10IIO1} mail silinecek')
  print('\n  ─ Komutlar ─')
  print('  1 / 1,3 / 1-4 : kategori seç / seçimi kaldır        t : tümünü seç      y : seçimi temizle')
  print('  d 2           : 2 numaralı kategorinin detayı (gönderenler, mailler, puan ve koruma nedenleri)')
  print('  m             : silme modunu değiştir (önerilenler / tümü)')
  print(f"  p             : koruma modunu {('KAPAT (korunanlar da silinebilir)' if _lOIlIIOOl1O['acik'] else 'AÇ')}")
  print('  ?             : nasıl karar veriyor? (koruma ve eşik açıklaması)')
  print('  s             : seçili kategorileri çöp kutusuna taşı')
  print('  0             : çık (hiçbir şey taşınmaz)')
  if _lIO100lOOlO:
   print(f'\n  ! {_lIO100lOOlO}')
   _lIO100lOOlO = ''
  _lOI0O1l10O0 = input('\n  Komut: ').strip().lower()
  if _lOI0O1l10O0 == '0':
   return print('Hiçbir şey taşınmadı.')
  if _lOI0O1l10O0 == 't':
   _l1l1l0ll1ll = set(_ll011l0lII0)
  elif _lOI0O1l10O0 == 'y':
   _l1l1l0ll1ll.clear()
  elif _lOI0O1l10O0 == 'm':
   _l1111O1II10 = 'tumu' if _l1111O1II10 == 'oneri' else 'oneri'
  elif _lOI0O1l10O0 == 'p':
   _I0IO10lIIl1()
   _II0111OOOII()
  elif _lOI0O1l10O0 == '?':
   _IOO0l1OII1l()
   _II1O1l0OlIl(_II1I0OIIl1l)
   _II0111OOOII()
  elif _lOI0O1l10O0.startswith('d'):
   _l01I1OOOOOl = _Il00l01OIOl(_lOI0O1l10O0[1:], len(_ll011l0lII0))
   if _l01I1OOOOOl and len(_l01I1OOOOOl) == 1:
    _III10lO10I0 = _ll011l0lII0[_l01I1OOOOOl.pop() - 1]
    _lIII00lIlI0(_II1I0OIIl1l, _III10lO10I0, _lOIlO00OIOl[_III10lO10I0], _Il1Il00lOOl, _l1111O1II10, _III10lO10I0 in _l1l1l0ll1ll)
   else:
    _lIO100lOOlO = 'Örnek: d 2'
  elif _lOI0O1l10O0 == 's':
   _IIOI1I0O010 = [_I1l011lOIlO['m'] for _l0Il000Ol0l in _ll011l0lII0 if _l0Il000Ol0l in _l1l1l0ll1ll for _I1l011lOIlO in _l0lO10Ol0Ol(_l0Il000Ol0l)]
   if not _IIOI1I0O010:
    _lIO100lOOlO = "Silinecek mail yok. Önce kategori seçin (ör. 1,3) ya da silme modunu 'm' ile değiştirin."
    continue
   print()
   for _l0Il000Ol0l in _ll011l0lII0:
    if _l0Il000Ol0l in _l1l1l0ll1ll:
     print(f'  - {_l0Il000Ol0l}: {len(_l0lO10Ol0Ol(_l0Il000Ol0l))} mail')
   _Il000lIl0I1 = sum((1 for _l0Il000Ol0l in _ll011l0lII0 if _l0Il000Ol0l in _l1l1l0ll1ll for _I1l011lOIlO in _l0lO10Ol0Ol(_l0Il000Ol0l) if _I1l011lOIlO['koruma']))
   if _Il000lIl0I1:
    print(f'\n  !!! KORUMA KAPALI: bunların {_Il000lIl0I1} tanesi normalde KORUNAN mail (yıldızlı / önemli / fatura vb.) !!!')
   if _Il0O0OIOI0l(f'\n  Toplam {len(_IIOI1I0O010)} mail çöp kutusuna taşınsın mı?'):
    _l0l01lOlI10(_IOll1OO0000, _IIOI1I0O010)
    return
  else:
   _l01I1OOOOOl = _Il00l01OIOl(_lOI0O1l10O0, len(_ll011l0lII0))
   if not _l01I1OOOOOl:
    _lIO100lOOlO = 'Anlaşılmadı. Kategori numarası ya da komut girin.'
   for _IIlI1IlIl1I in _l01I1OOOOOl or ():
    _l1l1l0ll1ll.symmetric_difference_update({_ll011l0lII0[_IIlI1IlIl1I - 1]})
def _lOlOlOl001l():
 try:
  return json.loads(_I0Il110I1OI.read_text(encoding='utf-8')) if _I0Il110I1OI.exists() else []
 except Exception:
  raise _l0lIIII00lI(f'{_I0Il110I1OI.name} okunamadı (bozulmuş olabilir).')
def _IOlO100Il1l(_I0lI01I0ll0):
 _I0Il110I1OI.write_text(json.dumps(_I0lI01I0ll0, ensure_ascii=False, indent=2), encoding='utf-8')
def _l0l01lOlI10(_IOll1OO0000, _lI0IO0I11II):
 print('Çöp kutusuna taşınıyor...')
 _Il01OI0IllI = _IOll1OO0000._IO010lI1OIl(_lI0IO0I11II)
 for _I111OIlO0lO, _l01l0O0Il1I in _Il01OI0IllI.items():
  print(f'  ! {_I111OIlO0lO}: {_l01l0O0Il1I}')
 _I1l011lOIlO = [_l100OIlOlO1 for _l100OIlOlO1 in _lI0IO0I11II if _l100OIlOlO1['id'] not in _Il01OI0IllI]
 _I0lI01I0ll0 = _lOlOlOl001l()
 _I0lI01I0ll0.append({'tarih': datetime.now().isoformat(timespec='seconds'), 'yontem': _IOll1OO0000._III10lO10I0, 'hesap': _IOll1OO0000._I1lOlOllO1O, 'tasinanlar': [{'id': _l100OIlOlO1['id'], 'kimden': _l100OIlOlO1['kimden'], 'konu': _l100OIlOlO1['konu']} for _l100OIlOlO1 in _I1l011lOIlO]})
 _IOlO100Il1l(_I0lI01I0ll0)
 print(f'\nBitti! {len(_I1l011lOIlO)}/{len(_lI0IO0I11II)} mail çöp kutusuna taşındı. (Geri alınabilir, 30 gün)')
def _lII0Il1lII1(_II1I0OIIl1l, _lIIl11lI1lI=True):
 _I0lI01I0ll0 = _lOlOlOl001l()
 if not _I0lI01I0ll0:
  raise _l0lIIII00lI('Geri alınacak işlem yok.')
 _I01I1110IOl = _I0lI01I0ll0[-1]
 _I1lOlOllO1O = _I01I1110IOl.get('hesap', '')
 _IOlO100l00I = [_ll0IlOllI0l['id'] for _ll0IlOllI0l in _I01I1110IOl['tasinanlar']]
 if _I01I1110IOl.get('yontem') == 'api':
  _IOlO100l00I = [str(int(_IIlI1IlIl1I, 16)) for _IIlI1IlIl1I in _IOlO100l00I]
 if _I1lOlOllO1O and _II1I0OIIl1l._IO001lI00OI['eposta'] and (_I1lOlOllO1O.lower() != _II1I0OIIl1l._IO001lI00OI['eposta'].lower()):
  raise _l0lIIII00lI(f'Bu temizlik {_I1lOlOllO1O} hesabında yapılmış. Önce o hesapla giriş yapın.')
 print(f"{_I01I1110IOl['tarih'].replace('T', ' ')} tarihli temizlik ({_I1lOlOllO1O or '-'}): {len(_IOlO100l00I)} mail")
 if _lIIl11lI1lI and (not _Il0O0OIOI0l('Bu mailler gelen kutusuna geri taşınsın mı?')):
  return print('İptal edildi.')
 _IOll1OO0000 = _II1I0OIIl1l._l1lllIllI1l()
 _Il01OI0IllI = _IOll1OO0000._lII0Oll0IIl(_IOlO100l00I)
 for _I111OIlO0lO, _l01l0O0Il1I in _Il01OI0IllI.items():
  print(f'  ! {_I111OIlO0lO}: {_l01l0O0Il1I}')
 _I0lI01I0ll0.pop()
 _IOlO100Il1l(_I0lI01I0ll0)
 print(f'Bitti: {len(_IOlO100l00I) - len(_Il01OI0IllI)} mail gelen kutusuna döndü, {len(_Il01OI0IllI)} hata.')
class _lOIllOlI0l0:
 def __init__(self, _IO001lI00OI, _lIOI00Il10l=True):
  self._IO001lI00OI = _IO001lI00OI
  self._lIOI00Il10l = _lIOI00Il10l
  self._IOll1OO0000 = None
  self._IlIOOIlIOOO = None
  self._Il0O11IlOOO = None
 def _llIII10IIlI(self):
  if self._lIOI00Il10l:
   _llIl0101lO0(self._IO001lI00OI)
 def _l1lllIllI1l(self):
  if self._IOll1OO0000 and self._IOll1OO0000._lO0OI0IllOl():
   return self._IOll1OO0000
  self._ll0IIO01II0()
  if not _Illll1l0OlI(self._IO001lI00OI['eposta']):
   self._IO001lI00OI['eposta'] = ''
   _l01l0O0Il1I = input('Gmail adresiniz: ').strip()
   if not _Illll1l0OlI(_l01l0O0Il1I):
    raise _l0lIIII00lI('Geçerli bir Gmail adresi girin (ör. ad@gmail.com). Uygulama şifresi bir sonraki adımda sorulur.')
   self._IO001lI00OI['eposta'] = _l01l0O0Il1I
   self._llIII10IIlI()
  if not self._IlIOOIlIOOO:
   print(f"Hesap: {self._IO001lI00OI['eposta']}")
   print(f'Uygulama şifresi yoksa: {_l1OO01lOll1}')
   self._IlIOOIlIOOO = _I01lI0l1l1O('Uygulama şifresi: ')
   if not self._IlIOOIlIOOO:
    raise _l0lIIII00lI('Uygulama şifresi girilmedi.')
   print(f'Girilen: {_I10OI0II0IO(self._IlIOOIlIOOO)}  ({len(self._IlIOOIlIOOO)} karakter)')
  try:
   self._IOll1OO0000 = _I1101IOOO1O(self._IO001lI00OI['eposta'], self._IlIOOIlIOOO)
  except _l0lIIII00lI:
   self._IlIOOIlIOOO = None
   raise
  return self._IOll1OO0000
 def _lI0lOI11I1l(self, _lIOll1I0lO0=True):
  print('GİRİŞ  (Gmail uygulama şifresi ile)\n')
  if not _Illll1l0OlI(self._IO001lI00OI['eposta']):
   self._IO001lI00OI['eposta'] = ''
  for _II01O0ll0I1 in range(3):
   _l01l0O0Il1I = input(f"Gmail adresiniz [{self._IO001lI00OI['eposta'] or '-'}]: ").strip()
   if _l01l0O0Il1I and (not _Illll1l0OlI(_l01l0O0Il1I)):
    print('\n! Bu bir e-posta adresi değil (ör. ad@gmail.com). Uygulama şifresini buraya yazmayın; şifre bir sonraki adımda gizli olarak sorulur.\n')
    continue
   if _l01l0O0Il1I:
    self._IO001lI00OI['eposta'] = _l01l0O0Il1I
    self._llIII10IIlI()
   self._ll0IIO01II0()
   self._IlIOOIlIOOO = None
   try:
    self._l1lllIllI1l()
    break
   except _l0lIIII00lI as _Il01OI0IllI:
    print(f'\n! {_Il01OI0IllI}\n')
  else:
   raise _l0lIIII00lI("Giriş yapılamadı. Menüden '6) Giriş yap' ile tekrar deneyebilirsiniz.")
  if _lIOll1I0lO0:
   self._lIOll1I0lO0()
 def _lIOll1I0lO0(self):
  print('\nYapay zeka (Gemini) destekli silme İSTEĞE BAĞLIDIR.')
  print("  Açarsan reklam/bildirim işareti taşıyan maillerin gönderen ve konusu Google Gemini'ye")
  print("  gönderilir, 'gereksiz mi?' kararını o verir. Kapalıysa program kendi puanlamasıyla karar verir.")
  if _Il0O0OIOI0l('Yapay zeka desteği kullanılsın mı?'):
   self._lI1IOIIO101()
  else:
   self._Il0O11IlOOO = None
   print('Yapay zeka kapalı.')
 def _lI1IOIIO101(self):
  print(f'\nGemini API anahtarı gerekir (ücretsiz): {_I001IIO0OlO}')
  for _II01O0ll0I1 in range(3):
   _lOI0O1l10O0 = _I01lI0l1l1O('Gemini API anahtarı (boş = vazgeç): ', _I0Ol001lIlI=False).strip()
   if not _lOI0O1l10O0:
    self._Il0O11IlOOO = None
    return print('Yapay zeka kapalı.')
   print(f'Girilen: {_I10OI0II0IO(_lOI0O1l10O0)}  ({len(_lOI0O1l10O0)} karakter)')
   try:
    self._Il0O11IlOOO = _IlIIO10OO00(_lOI0O1l10O0, self._IO001lI00OI['gemini_model'])
    return
   except _I10l0lll011 as _l01l0O0Il1I:
    print(f'! {_l01l0O0Il1I}')
    if not _Il0O0OIOI0l('Şimdi otomatik kurulsun mu?'):
     break
    _l10ll1lIlll(_l01l0O0Il1I._IOl001O1I00)
    try:
     self._Il0O11IlOOO = _IlIIO10OO00(_lOI0O1l10O0, self._IO001lI00OI['gemini_model'])
     return
    except _l0lIIII00lI as _Il01OI0IllI:
     print(f'! {_Il01OI0IllI}')
   except _l0lIIII00lI as _Il01OI0IllI:
    print(f'! {_Il01OI0IllI}')
  self._Il0O11IlOOO = None
  print('Yapay zeka kapalı.')
 def _ll0IIO01II0(self):
  if self._IOll1OO0000:
   self._IOll1OO0000._ll0IIO01II0()
   self._IOll1OO0000 = None
def _IOO0l1OII1l():
 os.system('cls' if os.name == 'nt' else 'clear')
def _II0111OOOII():
 input("\nDevam etmek için Enter'a basın...")
def _I0I10IIOl1I(_II1I0OIIl1l, _I001Ol0OI11):
 for _II01O0ll0I1 in range(2):
  try:
   return _I001Ol0OI11()
  except _I10l0lll011 as _l01l0O0Il1I:
   print(f'\n! {_l01l0O0Il1I}')
   if not _Il0O0OIOI0l('Şimdi otomatik kurulsun mu?'):
    return
   try:
    _l10ll1lIlll(_l01l0O0Il1I._IOl001O1I00)
   except _l0lIIII00lI as _Il0lO1OOIOl:
    return print(f'! {_Il0lO1OOIOl}')
   print('Kuruldu, tekrar deneniyor...\n')
  except _l0lIIII00lI as _l01l0O0Il1I:
   return print(f'\n! {_l01l0O0Il1I}')
  except (imaplib.IMAP4.abort, OSError) as _l01l0O0Il1I:
   _II1I0OIIl1l._ll0IIO01II0()
   return print(f'\n! Bağlantı koptu: {_l01l0O0Il1I}\n  Tekrar deneyin, otomatik yeniden bağlanılacak.')
  except KeyboardInterrupt:
   return print('\nİşlem durduruldu.')
def _II1lIOlll0l(_II1I0OIIl1l):
 _l0Il000Ol0l = _II1I0OIIl1l._IO001lI00OI
 print('=' * 64)
 print('  GMAIL TEMİZLEYİCİ')
 print('=' * 64)
 print(f"  Hesap      : {_l0Il000Ol0l['eposta'] or '-'}  ({('giriş yapıldı' if _II1I0OIIl1l._IOll1OO0000 else 'giriş yapılmadı')})")
 print(f"  Yapay zeka : {('AÇIK (Gemini ' + _II1I0OIIl1l._Il0O11IlOOO[1] + ')' if _II1I0OIIl1l._Il0O11IlOOO else 'kapalı (kural puanı)')}")
 print(f"  Tarama     : {_lIOl1IlOO11(_l0Il000Ol0l['gun'])} | en fazla {_l0Il000Ol0l['limit']} mail | eşik {_l0Il000Ol0l['esik']}")
 print(f"  Korunan    : {len(_l0Il000Ol0l['koru'])} gönderen")
 print(f'  Koruma     : {_l1llI01Oll1()}')
 print('-' * 64)
def _IIIll0lIOIO(_II1I0OIIl1l):
 _IOll1OO0000 = _II1I0OIIl1l._l1lllIllI1l()
 _l0Il000Ol0l = _II1I0OIIl1l._IO001lI00OI
 _lI0lIOOlO0I = _ll1l11I1l0l(_IOll1OO0000, _l0Il000Ol0l['gun'], _l0Il000Ol0l['limit'], _l0Il000Ol0l['esik'], [_lOI0O1l10O0.lower() for _lOI0O1l10O0 in _l0Il000Ol0l['koru']], _II1I0OIIl1l._Il0O11IlOOO)
 if not _lI0lIOOlO0I:
  return print('Taranacak mail bulunamadı.')
 _IlIIl1l0OIl(_II1I0OIIl1l, _IOll1OO0000, _lI0lIOOlO0I)
def _ll1111lOO1l(_l0O1l11lI1O, _lIOl011l1l0, _Il1IOOOIlIO, _I010lOIl0Ol):
 _IIII0I1011O = input(f'{_l0O1l11lI1O} [şu an {_lIOl011l1l0}] (boş = değiştirme): ').strip()
 if not _IIII0I1011O:
  return _lIOl011l1l0
 if _IIII0I1011O.isdigit() and _Il1IOOOIlIO <= int(_IIII0I1011O) <= _I010lOIl0Ol:
  return int(_IIII0I1011O)
 print(f'  ! {_Il1IOOOIlIO}-{_I010lOIl0Ol} arası bir sayı girin.')
 return _lIOl011l1l0
def _Il1lOO1I100(_II1I0OIIl1l):
 _l0Il000Ol0l = _II1I0OIIl1l._IO001lI00OI
 while True:
  _IOO0l1OII1l()
  _II1lIOlll0l(_II1I0OIIl1l)
  print('  AYARLAR')
  print(f"  1) Kaç günden eski mailler taransın (0 = hepsi)  [{_l0Il000Ol0l['gun']}]")
  print(f"  2) Eşik puanı (yüksek = daha az önerir)          [{_l0Il000Ol0l['esik']}]")
  print(f"  3) En fazla kaç mail taransın                    [{_l0Il000Ol0l['limit']}]")
  print(f"  4) Yapay zeka desteği (Gemini)                   [{('açık' if _II1I0OIIl1l._Il0O11IlOOO else 'kapalı')}]")
  print(f"  5) Gemini modeli                                 [{_l0Il000Ol0l['gemini_model']}]")
  print('  6) Varsayılan ayarlara dön')
  print(f"  7) Koruma modu (kapatırsan korunanlar da silinir) [{('açık' if _lOIlIIOOl1O['acik'] else 'KAPALI')}]")
  print('  ?) Eşik ve koruma nasıl çalışır?')
  print('  0) Geri')
  _IIII0I1011O = input('\nSeçim: ').strip()
  if _IIII0I1011O == '1':
   _l0Il000Ol0l['gun'] = _ll1111lOO1l('Gün', _l0Il000Ol0l['gun'], 0, 36500)
  elif _IIII0I1011O == '2':
   _l0Il000Ol0l['esik'] = _ll1111lOO1l('Eşik', _l0Il000Ol0l['esik'], 1, 20)
  elif _IIII0I1011O == '3':
   _l0Il000Ol0l['limit'] = _ll1111lOO1l('Limit', _l0Il000Ol0l['limit'], 1, 100000)
  elif _IIII0I1011O == '4':
   if _II1I0OIIl1l._Il0O11IlOOO:
    _II1I0OIIl1l._Il0O11IlOOO = None
    print('Yapay zeka kapatıldı.')
   else:
    _II1I0OIIl1l._lI1IOIIO101()
   _II0111OOOII()
  elif _IIII0I1011O == '5':
   _l100OIlOlO1 = input(f"Model adı [şu an {_l0Il000Ol0l['gemini_model']}] (boş = değiştirme): ").strip()
   if _l100OIlOlO1:
    _l0Il000Ol0l['gemini_model'] = _l100OIlOlO1
    if _II1I0OIIl1l._Il0O11IlOOO:
     _II1I0OIIl1l._Il0O11IlOOO = (_II1I0OIIl1l._Il0O11IlOOO[0], _l100OIlOlO1)
  elif _IIII0I1011O == '6':
   if _Il0O0OIOI0l('Tüm ayarlar varsayılana dönsün mü? (hesap ve korunanlar kalır)'):
    for _lOI0O1l10O0 in ('gun', 'esik', 'limit', 'gemini_model'):
     _l0Il000Ol0l[_lOI0O1l10O0] = _IlOO10IOOO0[_lOI0O1l10O0]
    if _II1I0OIIl1l._Il0O11IlOOO:
     _II1I0OIIl1l._Il0O11IlOOO = (_II1I0OIIl1l._Il0O11IlOOO[0], _l0Il000Ol0l['gemini_model'])
  elif _IIII0I1011O == '7':
   _I0IO10lIIl1()
   _II0111OOOII()
  elif _IIII0I1011O == '?':
   _IOO0l1OII1l()
   _II1O1l0OlIl(_II1I0OIIl1l)
   _II0111OOOII()
  elif _IIII0I1011O == '0':
   return
  _II1I0OIIl1l._llIII10IIlI()
def _lIlOl0l10O1(_II1I0OIIl1l):
 _l0Il000Ol0l = _II1I0OIIl1l._IO001lI00OI
 while True:
  _IOO0l1OII1l()
  _II1lIOlll0l(_II1I0OIIl1l)
  print('  KORUNAN GÖNDERENLER (bunlara asla dokunulmaz)\n')
  _l1l10IlIOI0(['No', 'Adres ya da alan adı'], [3, 50], list(enumerate(_l0Il000Ol0l['koru'], 1)))
  print("\n  Ayrıca her zaman korunanlar: yıldızlı mailler, Gmail'in 'önemli' dedikleri ve")
  print("  konusunda fatura, ödeme, şifre, sipariş, kargo vb. geçenler ('?' ile tam liste).")
  print('\n  e) Ekle   s) Sil   ?) Koruma kuralları   0) Geri')
  _IIII0I1011O = input('\nSeçim: ').strip().lower()
  if _IIII0I1011O == 'e':
   _I0l1I1II000 = input('Adres ya da alan adı (virgülle birden fazla, ör. banka.com,ali@x.com): ')
   for _lOI0O1l10O0 in (_I1l011lOIlO.strip().lower() for _I1l011lOIlO in _I0l1I1II000.split(',')):
    if _lOI0O1l10O0 and _lOI0O1l10O0 not in _l0Il000Ol0l['koru']:
     _l0Il000Ol0l['koru'].append(_lOI0O1l10O0)
  elif _IIII0I1011O == 's':
   _l01I1OOOOOl = input('Silinecek numara: ').strip()
   if _l01I1OOOOOl.isdigit() and 1 <= int(_l01I1OOOOOl) <= len(_l0Il000Ol0l['koru']):
    _l0Il000Ol0l['koru'].pop(int(_l01I1OOOOOl) - 1)
  elif _IIII0I1011O == '?':
   _IOO0l1OII1l()
   _II1O1l0OlIl(_II1I0OIIl1l)
   _II0111OOOII()
  elif _IIII0I1011O == '0':
   return
  _II1I0OIIl1l._llIII10IIlI()
def _I1lO1lllIOl(_II1I0OIIl1l):
 _I0lI01I0ll0 = _lOlOlOl001l()
 if not _I0lI01I0ll0:
  return print('Henüz hiç temizlik yapılmadı.')
 print('TEMİZLİK GEÇMİŞİ (en yeni en üstte; sadece en yenisi geri alınabilir)\n')
 _l1l10IlIOI0(['No', 'Tarih', 'Hesap', 'Mail'], [3, 19, 32, 5], [(_IIlI1IlIl1I, _I01I1110IOl['tarih'].replace('T', ' '), _I01I1110IOl.get('hesap', '') or '-', len(_I01I1110IOl['tasinanlar'])) for _IIlI1IlIl1I, _I01I1110IOl in list(enumerate(_I0lI01I0ll0, 1))[::-1][:15]])
 _l01I1OOOOOl = input('\nAyrıntı için numara (boş = geri): ').strip()
 if _l01I1OOOOOl.isdigit() and 1 <= int(_l01I1OOOOOl) <= len(_I0lI01I0ll0):
  _lOl1lO01111 = _I0lI01I0ll0[int(_l01I1OOOOOl) - 1]['tasinanlar']
  print()
  _l1l10IlIOI0(['Gönderen', 'Konu'], [34, 60], [(_ll0IlOllI0l['kimden'], _ll0IlOllI0l['konu']) for _ll0IlOllI0l in _lOl1lO01111[:40]])
  if len(_lOl1lO01111) > 40:
   print(f'  … ve {len(_lOl1lO01111) - 40} mail daha')
def _lOIlOIll0ll():
 print('Giriş sadece Gmail UYGULAMA ŞİFRESİ ile yapılır (normal Gmail şifren çalışmaz).\n')
 print('Uygulama şifresi nasıl alınır:')
 print('  1) Google hesabında 2 adımlı doğrulama açık olmalı.')
 print(f'  2) {_l1OO01lOll1} adresine gir, bir isim yaz (ör. Gmail Temizleyici).')
 print('  3) Çıkan 16 haneli şifreyi kopyala; giriş ekranında yapıştır.')
 print('     Şifre hiçbir dosyaya kaydedilmez, her açılışta sorulur.')
 if _Il0O0OIOI0l('\nUygulama şifresi sayfası tarayıcıda açılsın mı?'):
  webbrowser.open(_l1OO01lOll1)
 print()
def _llIlO0I1OOO(_II1I0OIIl1l):
 _IOO0l1OII1l()
 print("Gmail Temizleyici'ye hoş geldiniz!\n")
 if not _I1I0l0l1lO0.exists():
  _lOIlOIll0ll()
 _I0I10IIOl1I(_II1I0OIIl1l, _II1I0OIIl1l._lI0lOI11I1l)
 _II0111OOOII()
 while True:
  _IOO0l1OII1l()
  _II1lIOlll0l(_II1I0OIIl1l)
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
  _IIII0I1011O = input('\nSeçim: ').strip()
  if _IIII0I1011O == '0':
   return
  _IOO0l1OII1l()
  if _IIII0I1011O == '1':
   _I0I10IIOl1I(_II1I0OIIl1l, lambda: _IIIll0lIOIO(_II1I0OIIl1l))
  elif _IIII0I1011O == '2':
   _I0I10IIOl1I(_II1I0OIIl1l, lambda: _lII0Il1lII1(_II1I0OIIl1l))
  elif _IIII0I1011O == '3':
   _I0I10IIOl1I(_II1I0OIIl1l, lambda: _I1lO1lllIOl(_II1I0OIIl1l))
  elif _IIII0I1011O == '4':
   _Il1lOO1I100(_II1I0OIIl1l)
   continue
  elif _IIII0I1011O == '5':
   _lIlOl0l10O1(_II1I0OIIl1l)
   continue
  elif _IIII0I1011O == '6':
   _I0I10IIOl1I(_II1I0OIIl1l, lambda: _II1I0OIIl1l._lI0lOI11I1l(_lIOll1I0lO0=_II1I0OIIl1l._Il0O11IlOOO is None))
  elif _IIII0I1011O == '7':
   _I0I10IIOl1I(_II1I0OIIl1l, lambda: (_II1I0OIIl1l._l1lllIllI1l(), print('Bağlantı çalışıyor.')))
  elif _IIII0I1011O == '8':
   _II1O1l0OlIl(_II1I0OIIl1l)
  elif _IIII0I1011O == '9':
   _lOIlOIll0ll()
  else:
   continue
  _II0111OOOII()
def _IOOI0l0Il00(_IO001lI00OI):
 _I1OOIlIOOO0 = argparse.ArgumentParser(description="Gmail'deki tüm mailleri kategorize eder, gereksizleri önerir ve seçtiklerini çöp kutusuna taşır. Giriş sadece uygulama şifresiyle yapılır. Argümansız çalıştırınca menü açılır.")
 _I1OOIlIOOO0.add_argument('--eposta', help='Gmail adresi (uygulama şifresi her zaman elle sorulur)')
 _I1OOIlIOOO0.add_argument('--gun', type=int, default=_IO001lI00OI['gun'], help=f"bu kadar günden eski mailler, 0 = hepsi (şu an {_IO001lI00OI['gun']})")
 _I1OOIlIOOO0.add_argument('--esik', type=int, default=_IO001lI00OI['esik'], help=f"önerilmek için en az puan (şu an {_IO001lI00OI['esik']})")
 _I1OOIlIOOO0.add_argument('--limit', type=int, default=_IO001lI00OI['limit'], help=f"en fazla taranacak mail (şu an {_IO001lI00OI['limit']})")
 _I1OOIlIOOO0.add_argument('--koru', default='', help='ek korunan gönderenler, virgülle: a@b.com,site.com')
 _I1OOIlIOOO0.add_argument('--gemini', action='store_true', help='yapay zeka desteği (Gemini anahtarı elle sorulur)')
 _I1OOIlIOOO0.add_argument('--gemini-model', default=_IO001lI00OI['gemini_model'], help=f"Gemini modeli (şu an {_IO001lI00OI['gemini_model']})")
 _I1OOIlIOOO0.add_argument('--korumasiz', action='store_true', help='koruma modunu kapat (yıldızlı/önemli/fatura vb. de silinebilir)')
 _I1OOIlIOOO0.add_argument('--deneme', action='store_true', help='sadece tabloyu ve önerilenleri listele, taşıma')
 _I1OOIlIOOO0.add_argument('--temizle', action='store_true', help='tablo göster, seçilen kategorileri çöpe taşı')
 _I1OOIlIOOO0.add_argument('--evet', action='store_true', help='onay sormadan tüm önerilenleri taşı')
 _I1OOIlIOOO0.add_argument('--geri-al', action='store_true', help='son temizliği geri al')
 _I1OOIlIOOO0.add_argument('--menu', action='store_true', help='etkileşimli menüyü aç')
 _l0Il000Ol0l = _I1OOIlIOOO0.parse_args()
 if _l0Il000Ol0l.menu:
  _II1I0OIIl1l = _lOIllOlI0l0(_IO001lI00OI)
  try:
   return _llIlO0I1OOO(_II1I0OIIl1l)
  finally:
   _II1I0OIIl1l._ll0IIO01II0()
 _l10OOII101I = dict(_IO001lI00OI, gun=_l0Il000Ol0l.gun, esik=_l0Il000Ol0l.esik, limit=_l0Il000Ol0l.limit, gemini_model=_l0Il000Ol0l.gemini_model, koru=_IO001lI00OI['koru'] + [_lOI0O1l10O0.strip().lower() for _lOI0O1l10O0 in _l0Il000Ol0l.koru.split(',') if _lOI0O1l10O0.strip()])
 if _l0Il000Ol0l.eposta:
  _l10OOII101I['eposta'] = _l0Il000Ol0l.eposta
 _II1I0OIIl1l = _lOIllOlI0l0(_l10OOII101I, _lIOI00Il10l=False)
 if _l0Il000Ol0l.korumasiz:
  _lOIlIIOOl1O['acik'] = False
  print('! KORUMA MODU KAPALI: korunan mailler de önerilebilir ve silinebilir.')
 try:
  if _l0Il000Ol0l.geri_al:
   return _lII0Il1lII1(_II1I0OIIl1l, _lIIl11lI1lI=not _l0Il000Ol0l.evet)
  _IOll1OO0000 = _II1I0OIIl1l._l1lllIllI1l()
  if _l0Il000Ol0l.gemini:
   _II1I0OIIl1l._lI1IOIIO101()
  _lI0lIOOlO0I = _ll1l11I1l0l(_IOll1OO0000, _l10OOII101I['gun'], _l10OOII101I['limit'], _l10OOII101I['esik'], _l10OOII101I['koru'], _II1I0OIIl1l._Il0O11IlOOO)
  if _l0Il000Ol0l.deneme or _l0Il000Ol0l.evet or (not _lI0lIOOlO0I):
   _lOlIIOIll1O(_lI0lIOOlO0I, _l10OOII101I['esik'], _IIlOl1O0I0I=_l0Il000Ol0l.deneme)
  if not _lI0lIOOlO0I:
   return
  if _l0Il000Ol0l.deneme:
   return print('\n[DENEME MODU] Hiçbir şey taşınmadı.')
  if _l0Il000Ol0l.evet:
   _IIOI1I0O010 = [_I1l011lOIlO['m'] for _I1l011lOIlO in _lI0lIOOlO0I if _l001lI10III(_I1l011lOIlO, {}, 'oneri') in _IOO00OllIl1]
   return _l0l01lOlI10(_IOll1OO0000, _IIOI1I0O010) if _IIOI1I0O010 else print('Önerilen mail yok.')
  _IlIIl1l0OIl(_II1I0OIIl1l, _IOll1OO0000, _lI0lIOOlO0I)
 finally:
  _II1I0OIIl1l._ll0IIO01II0()
def _lOI100lllIO():
 try:
  sys.stdout.reconfigure(encoding='utf-8')
 except Exception:
  pass
 _IO001lI00OI = _lI101l0OlOI()
 if len(sys.argv) == 1:
  _II1I0OIIl1l = _lOIllOlI0l0(_IO001lI00OI)
  try:
   return _llIlO0I1OOO(_II1I0OIIl1l)
  finally:
   _II1I0OIIl1l._ll0IIO01II0()
 try:
  _IOOI0l0Il00(_IO001lI00OI)
 except _l0lIIII00lI as _l01l0O0Il1I:
  sys.exit(f'! {_l01l0O0Il1I}')
if __name__ == '__main__':
 try:
  _lOI100lllIO()
 except (EOFError, KeyboardInterrupt):
  sys.exit('\nÇıkıldı.')
