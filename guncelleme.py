"""Güncellemeler sayfasının iki ek parçası.
1) surumlere_ayir / gecmisle_birlestir: ekler.guncellemeler_uret çıktısını sürüm başına toplar; kaynağın listesinden düşen güncellemeyi GUN gün saklar (ağ yok).
2) resmi_uret: Xiaomi paket listesi, App Store sürümleri ve Windows yapı tablosu (ağ var; `python guncelleme.py`).
   Bilerek feeds.json'a yazılmaz: feeds.json masa.json'u (TechTurco paneli) besler, paket kayıtları oraya karışmamalı."""
import concurrent.futures as cf
import html, json, os, re, time, urllib.request
from collections import Counter

import ekler as E
import masa as M

GECMIS = 'site/guncelleme-gecmis.json'
RESMI = 'site/surumler.json'            # son iyi kopya (turlar arası: tools/durum.py); sayfa site/data/surumler.json'u okur
GUN = 14
YAYIN_TUR = ('guvenlik', 'yayinda', 'beta', 'paket', 'takvim')   # 'Yeni güncellemeler' listesi; özellik/arayüz/sızıntı ayrı durur
# Bu uygulamalarda güncelleme, yeni özelliğin kendisidir (sürüm numarası haber olmaz)
OZELLIK_URUN = {'whatsapp', 'instagram', 'facebook', 'x', 'tiktok', 'youtube', 'telegram', 'google', 'spotify'}


SURUM_IZI = re.compile(r'\b\d+\.\d+|\b2\dH[12]\b')


def yayin_mi(k, x):
    # Yabancı dildeki tek kaynaklı ve sürüm adı yazmayan haber 'Tüm haberler'de kalır
    if x['dil'] not in ('tr', 'en') and x['kb'] < 2 and not (surum_bul(x['t'])[0] or modeller(x['t']) or SURUM_IZI.search(x['t'])): return False
    return x['tur'] in YAYIN_TUR or (k in OZELLIK_URUN and x['tur'] in ('ozellik', 'tasarim') and not x.get('kul') and x['dil'] in ('tr', 'en'))


AY = ['ocak', 'şubat', 'mart', 'nisan', 'mayıs', 'haziran', 'temmuz', 'ağustos', 'eylül', 'ekim', 'kasım', 'aralık']
MONTH = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']
AY_RX = re.compile(r'\b(%s)\b' % '|'.join(AY + MONTH), re.I)
APPLE = re.compile(r'\b(ios|ipados|macos|watchos|tvos|visionos)\b(?: (?:golden gate|tahoe|sequoia|sonoma))? ?(\d{2}(?:\.\d+){1,2})', re.I)
APPLE_AD = {'ios': 'iOS', 'ipados': 'iOS', 'macos': 'macOS', 'watchos': 'watchOS', 'tvos': 'tvOS', 'visionos': 'visionOS'}
BETA_NO = re.compile(r'\b(?:public |genel )?(beta|rc)(?:s|\b|(?=[a-zçğıöşü]{2,}))[a-zçğıöşü]* ?(?:(\d{1,2})(?![.\d]| (?:%s)))?' % '|'.join(AY + MONTH), re.I)
YENILENEN = re.compile(r'\brevised\b|\byenile(?:di|nmiş|ndi)\b|\brevize\b|\bgüncellenmiş beta|\bbeta \d v\d', re.I)
ANDROID = re.compile(r'\bandroid (1\d)\b(?: (qpr\d))?(?: beta ?(\d(?:\.\d)?)?)?', re.I)
KB = re.compile(r'\bKB\d{7}\b', re.I)
ARAYUZ = re.compile(r'\b(one ui|hyperos|coloros|oxygenos|realme ui|originos|funtouch os|magicos|harmonyos|nothing os|wear os)\b(?: (\d{1,2}(?:\.\d+)?))?( watch)?', re.I)
ARAYUZ_AD = {'one ui': 'One UI', 'hyperos': 'HyperOS', 'coloros': 'ColorOS', 'oxygenos': 'OxygenOS', 'realme ui': 'realme UI', 'originos': 'OriginOS',
             'funtouch os': 'Funtouch OS', 'magicos': 'MagicOS', 'harmonyos': 'HarmonyOS', 'nothing os': 'Nothing OS', 'wear os': 'Wear OS'}
GALAXY = re.compile(r'\b(?:galaxy )?(?:(z (?:fold|flip) ?\d(?: fe)?)|(tab [sa]\d{1,2}(?: ultra| fe)?)|(watch ?\d(?: classic)?|watch ultra(?: ?\d)?)|(buds ?\d(?: pro| fe)?)|([samf]\d{2}(?: fe| ultra| plus)?))\b', re.I)
DIGER_MODEL = re.compile(r'\b((?:redmi (?:note |k|pad |a)?\d+\w*|poco [a-z]\d+|xiaomi (?:pad )?\d+\w*|oneplus (?:nord )?\d+\w*|oppo (?:find |reno ?)?\w*\d+\w*|realme (?:gt ?)?\d+|vivo \w?\d+\w*|pixel (?:watch )?\d+\w*|'
                         r'honor (?:magic ?)?\d+|moto(?:rola)? \w+ ?\d+|nothing phone \(?\d\w?\)?)(?: (?:pro|ultra|max|lite|plus))*)\b', re.I)


def modeller(t):
    """Başlıkta adı geçen cihazlar (küçük harf, yinelenmesiz)."""
    out = []
    if re.search(r'\b(?:galaxy|samsung)\b', t, re.I):
        out += [re.sub(r'(?<=[a-z])(?=\d)', ' ', next(x for x in m.groups() if x).lower()) if not m.group(5) else m.group(5).lower() for m in GALAXY.finditer(t)]
    out += [m.group(1).lower() for m in DIGER_MODEL.finditer(t)]
    return list(dict.fromkeys(out))


def _surum_no(s): return tuple(int(x) for x in s.split('.'))


def surum_bul(t):
    """(ad, kesin). kesin=True: bu ad tek bir sürümü gösterir, aynı adlı bütün haberler birleşir.
    kesin=False: arayüz ana sürümü (One UI 9); yalnız aynı cihazlardan söz eden haberler birleşir."""
    a = [(APPLE_AD[m.group(1).lower()], m.group(2)) for m in APPLE.finditer(t)]
    if not a and re.search(r'\bapple\b|iphone', t, re.I):
        m = re.search(r'\b(2\d\.\d(?:\.\d)?)\b', t)
        if m: a = [('iOS', m.group(1))]
    if a:
        ilk = a[0][0]                                                     # çok ürünlü başlıkta ilk ürün, o ürünün en yeni sürümü
        no = max((v for ad, v in a if ad == ilk), key=_surum_no)
        b = BETA_NO.search(t); ek = ''
        if b:
            ek = ' RC' if b.group(1).lower() == 'rc' else ' beta'
            if b.group(2) and int(b.group(2)) > 1: ek += ' ' + b.group(2)
            if YENILENEN.search(t): ek += ' (yenilendi)'
        return '%s %s%s' % (ilk, no, ek), True
    m = KB.search(t)
    if m: return m.group(0).upper(), True
    m = ARAYUZ.search(t)
    if m and (m.group(2) or modeller(t)):
        return ' '.join(x for x in (ARAYUZ_AD[m.group(1).lower()], m.group(2), 'Watch' if m.group(3) or re.search(r'\bwatch', t, re.I) else '', 'beta' if re.search(r'\bbeta', t, re.I) else '') if x), False
    m = ANDROID.search(t)
    if m and (m.group(2) or m.group(3)):
        return ' '.join(x for x in ('Android ' + m.group(1), (m.group(2) or '').upper(), 'beta ' + m.group(3) if m.group(3) else '') if x), True
    if modeller(t) and re.search(r'patch|yama|update|güncelle', t, re.I):
        ay = AY_RX.search(t)
        if ay:
            i = (AY.index(ay.group(1).lower()) if ay.group(1).lower() in AY else MONTH.index(ay.group(1).lower()))
            return AY[i].capitalize() + ' güncellemesi', False
    return '', False


# Sürüm adı yazmayan haberlerde aynı gelişme: ürün adı ve genel güncelleme sözleri dışındaki ayırt edici sözcükler ortak olmalı
GENEL_SOZ = {M.kok(w) for w in M.sozcuk(
    "whatsapp youtube instagram facebook samsung galaxy apple iphone ipad google android windows microsoft chatgpt openai claude anthropic gemini spotify tiktok telegram tesla xiaomi "
    "new now gets get adds add update updates updated upgrade feature features beta release released releases rolling rolls out app apps users user for with and the its that your you phones phone "
    "yeni özellik özellikler özelliği güncelleme güncellemesi güncellemeleri geldi geliyor sunuyor yayınladı yayınlandı ekledi kullanıcı kullanıcıları için ile bir çok tüm telefon telefonlar music maps "
    "chrome chromeos channel flex desktop stable early security güvenlik patch yama device devices cihaz cihazlar model modeller older serisi series")}
AYNI_SAAT = 72


def _soz(t): return {M.kok(w) for w in M.sozcuk(t)} - GENEL_SOZ


def ayni_gelisme(a, b):
    """Sürüm adı geçmeyen iki haber aynı güncellemeyi mi anlatıyor? Farklı cihaz ya da farklı sayı varsa ayrı kalır."""
    if abs(a['ilk'] - b['ilk']) > AYNI_SAAT * 3600: return False
    ma, mb = set(modeller(a['t'])), set(modeller(b['t']))
    if (ma or mb) and not _ortusur(ma, mb): return False
    x, y = _soz(a['t']), _soz(b['t'])
    sa, sb = ({w for w in k if w[:1].isdigit()} for k in (x, y))
    if sa and sb and not sa & sb: return False
    if ma and ma == mb and sa and sa == sb: return True          # aynı telefon, aynı yıl/sayı
    n = len(x & y)
    return n >= 3 and n / min(len(x), len(y)) >= .6


def _ortusur(a, b): return bool(a and b) and len(a & b) / min(len(a), len(b)) >= .5


# Çıkmamış sürümden söz eden yazı, sürümün 'ilk görülme' anını öne çekmez
BEKLENEN = re.compile(r"\bexpected\b|\bsoon\b|\bupcoming\b|\bprep(?:ping|aring)\b|yakında|bekleni|yolda\b|hazırlan", re.I)
SURUM_GUN = 180     # sürümün ilk görüldüğü an bu kadar gün saklanır


def _cikis_kaniti(x): return x['tur'] not in ('sizinti', 'takvim') and not BEKLENEN.search(x['t'])


def surumlere_ayir(urunler, ilkler=None):
    """Aynı sürümün haberlerini tek kayıtta toplar. Dönüş: yeniden eskiye [{ad,k,urun,tur,ilk,son,n,ids,modeller}]; ids[0] başlık haberidir.
    ilkler: {'ürün|sürüm': ilk görülme} kalıcı kaydı; eski sürüm yeni bir yazıyla yeniden 'yeni' görünmesin diye okunur ve güncellenir."""
    ilkler = {} if ilkler is None else ilkler
    grup = []
    dizin = {}
    adsiz = {}
    ek = []                                       # özellik/sızıntı: yalnız var olan kesin sürüme eklenir
    for u in urunler:
        for x in u['ogeler']:
            ad, kesin = surum_bul(x['t'])
            m = frozenset(modeller(x['t']))
            if not yayin_mi(u['k'], x):
                if ad and kesin: ek.append((u['k'], ad, x))
                continue
            g = None
            if ad:
                for aday in dizin.get((u['k'], ad), ()):
                    if kesin or _ortusur(m, aday['_m']) or (not m and not aday['_m']): g = aday; break
            else:
                g = next((h for h in adsiz.get(u['k'], ()) if any(ayni_gelisme(x, y) for y in h['_x'])), None)
            if g is None:
                g = dict(ad=ad, kesin=kesin, k=u['k'], urun=u['ad'], _m=set(m), _x=[])
                grup.append(g)
                if ad: dizin.setdefault((u['k'], ad), []).append(g)
                else: adsiz.setdefault(u['k'], []).append(g)
            g['_m'] |= m; g['_x'].append(x)
    for k, ad, x in ek:
        for g in dizin.get((k, ad), ())[:1]: g.setdefault('_ek', []).append(x)
    out = []
    for g in grup:
        xs = g['_x']
        bas = max(xs, key=lambda x: (x['dil'] == 'tr', x['dil'] == 'en', x['kb'], x['son']))
        tur = Counter()
        for x in xs: tur[x['tur']] += x['kb']
        sirali = [bas] + sorted((x for x in xs if x is not bas), key=lambda x: (x['dil'] not in ('tr', 'en'), -x['kb'], -x['son']))
        sirali += sorted(g.get('_ek', []), key=lambda x: (x['dil'] != 'tr', -x['kb'], -x['son']))
        kay = {p for x in xs for p in x['kaynaklar']}
        kanit = [x['ilk'] for x in xs + g.get('_ek', []) if _cikis_kaniti(x)] if g['kesin'] else []
        ilk = min(kanit or [x['ilk'] for x in xs])
        if kanit:
            anahtar = g['k'] + '|' + g['ad']
            ilk = ilkler[anahtar] = min(ilk, ilkler.get(anahtar, ilk))
        out.append(dict(ad=g['ad'], k=g['k'], urun=g['urun'], tur=tur.most_common(1)[0][0], ilk=ilk, son=max(x['son'] for x in xs),
                        n=max(len(kay), max(x['kb'] for x in xs)), modeller=sorted(g['_m'])[:12], ids=[x['id'] for x in sirali][:25]))
    out.sort(key=lambda g: -g['ilk'])
    return out


def gecmisle_birlestir(sonuc, simdi, yol=GECMIS):
    """Önceki turlarda görülen ama artık hiçbir kaynağın listesinde olmayan güncellemeleri geri ekler, birleşik listeyi saklar."""
    try:
        with open(yol, encoding='utf-8') as f: kayitli = json.load(f)
    except Exception: kayitli = []
    if isinstance(kayitli, list): kayitli = dict(ogeler=kayitli, surum={})      # 23.12.2026 sabahki ilk biçim
    eski, ilkler = kayitli['ogeler'], {k: v for k, v in kayitli['surum'].items() if simdi - v < SURUM_GUN * 86400}
    onceki = {e['x']['l']: e['x']['ilk'] for e in eski}
    for u in sonuc['urunler']:
        for x in u['ogeler']: x['ilk'] = min(x['ilk'], onceki.get(x['l'], x['ilk']))      # kümenin eski haberi pencereden düşünce saat ileri kaymasın
    baglar = {l for u in sonuc['urunler'] for x in u['ogeler'] for l in [x['l']] + [o['l'] for o in x['og']]}
    basliklar = {(u['k'], x['t'].lower()) for u in sonuc['urunler'] for x in u['ogeler']}
    urun = {u['k']: u for u in sonuc['urunler']}
    for e in eski:
        x = e['x']
        if simdi - x['son'] > GUN * 86400 or E.gunc_elenir(x['t'], simdi): continue      # sonradan eklenen eleme kuralı geçmişe de uygulanır
        if x['l'] in baglar or (e['k'], x['t'].lower()) in basliklar: continue
        u = urun.setdefault(e['k'], dict(k=e['k'], ad=e['ad'], grup=e['grup'], ogeler=[]))
        u['ogeler'].append(x); baglar.add(x['l'])
    sonuc['urunler'] = list(urun.values())
    for u in sonuc['urunler']:
        u['ogeler'].sort(key=lambda x: -x['son'])
        u['n'] = len(u['ogeler']); u['son'] = u['ogeler'][0]['son']; u['n24'] = sum(1 for x in u['ogeler'] if simdi - x['son'] < 86400)
    sonuc['urunler'].sort(key=lambda u: (-u['n24'], -u['son']))
    sonuc['surumler'] = surumlere_ayir(sonuc['urunler'], ilkler)
    kayit = [dict(k=u['k'], ad=u['ad'], grup=u['grup'], x=dict(x, og=x['og'][:3], s='')) for u in sonuc['urunler'] for x in u['ogeler']]
    os.makedirs(os.path.dirname(yol) or '.', exist_ok=True)
    with open(yol, 'w', encoding='utf-8') as f: json.dump(dict(ogeler=kayit, surum=ilkler), f, ensure_ascii=False, separators=(',', ':'))
    return sonuc


# ------------------------------------------------------------------ Resmî sürüm kayıtları (ağ)
XIAOMI_URL = 'https://raw.githubusercontent.com/XiaomiFirmwareUpdater/miui-updates-tracker/master/data/latest.yml'
WINDOWS_URL = 'https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information'
APP_URL = 'https://itunes.apple.com/lookup?country=tr&id='
UYGULAMALAR = {310633997: 'WhatsApp', 1386412985: 'WhatsApp Business', 389801252: 'Instagram', 6446901002: 'Threads', 284882215: 'Facebook', 454638411: 'Messenger', 333903271: 'X',
               835599320: 'TikTok', 544007664: 'YouTube', 1017492454: 'YouTube Music', 686449807: 'Telegram', 874139669: 'Signal', 447188370: 'Snapchat', 583274826: 'BiP',
               976505454: 'e-Devlet', 6448311069: 'ChatGPT', 6477489729: 'Gemini', 6473753684: 'Claude', 6670324846: 'Grok', 541164041: 'Microsoft Copilot', 1668000334: 'Perplexity',
               6737597349: 'DeepSeek', 284815942: 'Google', 585027354: 'Google Haritalar', 535886823: 'Chrome', 422689480: 'Gmail', 962194608: 'Google Fotoğraflar', 324684580: 'Spotify',
               363590051: 'Netflix', 951937596: 'Outlook', 1113153706: 'Microsoft Teams', 429047995: 'Pinterest', 1064216828: 'Reddit', 288429040: 'LinkedIn', 1500855883: 'CapCut',
               897446215: 'Canva', 546505307: 'Zoom'}
BOLGE = {'Turkey': 'Türkiye', 'Global': 'Küresel', 'EEA': 'Avrupa', 'China': 'Çin', 'India': 'Hindistan', 'Russia': 'Rusya', 'Indonesia': 'Endonezya', 'Taiwan': 'Tayvan', 'Japan': 'Japonya', 'Korea': 'Güney Kore'}


def _al(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; Akis)'})
    with urllib.request.urlopen(req, timeout=25) as r: return r.read().decode('utf-8', 'replace')


def xiaomi_oku(metin, simdi):
    """latest.yml -> son GUN günün kararlı paketleri. Aynı sürümün recovery ve fastboot kaydı tek sayılır; Türkiye paketleri önde."""
    esik = time.strftime('%Y-%m-%d', time.gmtime(simdi - GUN * 86400)); out = {}
    for blok in re.split(r'\n?- (?=android:)', metin):
        r = {k: v.strip().strip("'\"") for k, v in re.findall(r'^\s*(\w+): (.*)$', blok, re.M)}
        if r.get('branch') != 'Stable' or not r.get('version') or r.get('date', '') < esik: continue
        ad, _, bolge = r.get('name', '').rpartition(' ')
        if bolge not in BOLGE: ad, bolge = r.get('name', ''), ''
        out.setdefault((r.get('codename'), r['version']), dict(ad=ad, bolge=BOLGE.get(bolge, ''), surum=r['version'], android=r.get('android', '').split('.')[0], tarih=r['date']))
    l = sorted(out.values(), key=lambda x: x['ad'])
    l.sort(key=lambda x: x['tarih'], reverse=True)
    return l


def uygulama_oku(metin):
    out = []
    for r in json.loads(metin).get('results', []):
        if r.get('trackId') not in UYGULAMALAR or not r.get('version'): continue
        out.append(dict(ad=UYGULAMALAR[r['trackId']], surum=r['version'].rstrip('.'), tarih=r.get('currentVersionReleaseDate', ''), not_=re.sub(r'\s+', ' ', r.get('releaseNotes') or '').strip()[:400],
                        l='https://apps.apple.com/tr/app/id%d' % r['trackId']))
    return sorted(out, key=lambda x: x['tarih'], reverse=True)


def windows_oku(metin):
    """Sürüm tablosu: her Windows 11 sürümünün yayımlanan son yapıları (tarih, yapı, KB)."""
    out = {}
    for t in re.findall(r'<tr.*?</tr>', metin, re.S):
        h = [html.unescape(re.sub(r'<[^>]+>|\s+', ' ', c)).strip() for c in re.findall(r'<td.*?</td>', t, re.S)]
        if len(h) == 5 and re.fullmatch(r'KB\d{7}', h[4]) and re.fullmatch(r'\d{4}-\d\d-\d\d', h[2]):
            out.setdefault((h[2], h[4]), dict(kb=h[4], yapi=h[3], tarih=h[2], tur=h[1], l='https://support.microsoft.com/help/' + h[4][2:]))
    return sorted(out.values(), key=lambda x: (x['tarih'], x['yapi']), reverse=True)[:10]


def resmi_uret(simdi, al=_al):
    """Her bölüm ayrı denenir; alınamayan bölümde son iyi kopya kalır ve 'hata' listesine yazılır."""
    try: eski = json.load(open(RESMI, encoding='utf-8'))
    except Exception: eski = {}
    isler = dict(xiaomi=lambda: xiaomi_oku(al(XIAOMI_URL), simdi), uygulama=lambda: uygulama_oku(al(APP_URL + ','.join(map(str, UYGULAMALAR)))), windows=lambda: windows_oku(al(WINDOWS_URL)))
    out = dict(generated=time.strftime('%Y-%m-%dT%H:%M:%S+00:00', time.gmtime(simdi)), alindi=dict(eski.get('alindi') or {}), hata=[])
    with cf.ThreadPoolExecutor(3) as ex:
        gelecek = {k: ex.submit(f) for k, f in isler.items()}
        for k, g in gelecek.items():
            try:
                l = g.result()
                if not l: raise ValueError('boş yanıt')
                out[k] = l; out['alindi'][k] = int(simdi)
            except Exception as e:
                out[k] = eski.get(k) or []; out['hata'].append(k); print('resmî sürüm alınamadı:', k, str(e)[:100])
    return out


def main():
    j = resmi_uret(time.time())
    os.makedirs('site/data', exist_ok=True)
    for yol in (RESMI, 'site/data/surumler.json'):
        with open(yol, 'w', encoding='utf-8') as f: json.dump(j, f, ensure_ascii=False, separators=(',', ':'))
    print('resmî sürümler', {k: len(j[k]) for k in ('xiaomi', 'uygulama', 'windows')}, 'hata', j['hata'])


if __name__ == '__main__': main()
