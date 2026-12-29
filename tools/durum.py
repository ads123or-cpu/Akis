"""Turdan tura taşınan durum dosyaları (önceki haberler, ETag'ler, trend ve güncelleme geçmişi).

Bu dosyalar git'e girmez (depo günde ~70 MB büyüyordu). Asıl taşıyıcı Actions önbelleğidir; önbellek düşerse
ya da canlı siteden eskiyse canlı sitedeki son yayın alınır: Pages paketi bu dosyaları zaten içerir.
İkisi de yoksa betik hata verir ve tur durur; yoksa boş geçmiş sessizce son iyi kopyanın yerine yazılırdı.

  python tools/durum.py                yerelde/Actions'ta: eksikse canlı siteden tamamla
  python tools/durum.py --sifirdan     bilerek boş geçmişle başla (yalnız elle)
"""
import json, os, sys, time, urllib.request
from datetime import datetime

TABAN = os.environ.get('AKIS_TABAN') or 'https://ads123or-cpu.github.io/Akis'
KOK = 'site'
# refresh.yml'deki önbellek listesiyle aynı olmalı (tests/test_durum.py denetler).
DOSYALAR = ['feeds.json', 'kaynak-durum.json', 'gorsel.json', 'trend-gecmis.json', 'guncelleme-gecmis.json', 'surumler.json',
            'kisisel/piril/feeds.json', 'kisisel/piril/kaynak-durum.json', 'kisisel/piril/gorsel.json']


def indir(ad):
    """Canlı kopyanın baytları. Geçici hata 3 kez denenir, 404 denenmez."""
    for i in range(3):
        try:
            with urllib.request.urlopen('%s/%s?t=%d' % (TABAN, ad, time.time()), timeout=60) as r: return r.read()
        except Exception as e:
            if i == 2 or getattr(e, 'code', 0) == 404: raise RuntimeError('%s alınamadı: %s' % (ad, e))
            time.sleep(2 * (i + 1))


def saglam(ad, ham):
    """Yapısı geçerli mi? Görsel önbelleği ve haber listesi gerçekten boş olabilir (kaynaklar uzun süre yanıtsızsa);
    boş diye reddedilirse zincir bir daha açılmaz. Geçmiş ve kaynak durumu dosyaları ise hiç boş üretilmez."""
    try: j = json.loads(ham)
    except ValueError: return False
    if not isinstance(j, dict): return False
    if ad.endswith('gorsel.json'): return True
    if ad.endswith('feeds.json'): return isinstance(j.get('feeds'), dict)
    return bool(j)


def an(ham):
    try: return datetime.fromisoformat(json.loads(ham)['generated']).timestamp()
    except Exception: return 0


def eldeki():
    """Yereldeki sağlam dosyalar: ad -> bayt."""
    out = {}
    for ad in DOSYALAR:
        try:
            with open(os.path.join(KOK, ad), 'rb') as f: ham = f.read()
        except OSError: continue
        if saglam(ad, ham): out[ad] = ham
    return out


def yukle():
    var = eldeki()
    eksik = [ad for ad in DOSYALAR if ad not in var]
    if not eksik:
        try: canli = an(indir('data/surum.json'))
        except RuntimeError as e: print('canlı sürüme bakılamadı, eldeki kopya kullanılıyor:', e); return 'eldeki'
        if canli <= an(var['feeds.json']): print('durum tamam, canlı siteden eski değil'); return 'eldeki'
        print('eldeki durum canlı siteden eski')
    else: print('eksik ya da bozuk:', ', '.join(eksik))
    # Hepsi birlikte alınır: ETag'ler (kaynak-durum) ile haberler (feeds) aynı tura ait olmalı.
    # Tamamı inmeden diske yazılmaz: yarım kalan indirme eldekini bozmaz.
    yeni = {}
    for ad in DOSYALAR:
        yeni[ad] = indir(ad)
        if not saglam(ad, yeni[ad]): raise RuntimeError(ad + ' canlı sitede boş ya da bozuk')
    for ad, ham in yeni.items():
        yol = os.path.join(KOK, ad); os.makedirs(os.path.dirname(yol), exist_ok=True)
        with open(yol, 'wb') as f: f.write(ham)
    print('canlı siteden alındı:', len(yeni), 'dosya'); return 'canli'


if __name__ == '__main__':
    if '--sifirdan' in sys.argv: print('durum denetlenmedi: boş geçmişle başlanıyor'); sys.exit(0)
    try: yukle()
    except RuntimeError as e:
        if not [ad for ad in DOSYALAR if ad not in eldeki()]: print('canlı siteden alınamadı, eldeki kopya kullanılıyor:', e); sys.exit(0)
        sys.exit('DURUM YOK, tur durduruldu (geçmiş silinmesin): %s' % e)
