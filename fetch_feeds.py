#!/usr/bin/env python3
"""sources.json içindeki RSS/Atom kaynaklarını çekip site/feeds.json dosyasına yazar."""
import json, re, html, gzip, random, time, concurrent.futures as cf, urllib.request, urllib.error, urllib.parse, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone, timedelta

class R(urllib.request.HTTPRedirectHandler):
    def http_error_308(self, req, fp, code, msg, headers):
        return self.http_error_302(req, fp, 302, msg, headers)
urllib.request.install_opener(urllib.request.build_opener(R))

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
MAX_ITEMS = 25

def strip(s):
    s = re.sub(r'<[^>]+>', ' ', s or ''); s = html.unescape(s)
    return re.sub(r'\s+', ' ', s).strip()

def ln(t): return t.split('}')[-1]

def pdate(s):
    if not s: return None
    s = s.strip()
    try: return parsedate_to_datetime(s).astimezone(timezone.utc).isoformat()
    except Exception: pass
    try: return datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(timezone.utc).isoformat()
    except Exception: return None

def clean(data):
    s = data.decode('utf-8', 'ignore') if isinstance(data, bytes) else data
    s = s.lstrip('﻿ \r\n\t')
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', s)

IMG_EXT = re.compile(r'\.(?:jpe?g|png|webp)(?:[?#].*)?$', re.I)

def _media_url(el):
    k = ln(el.tag)
    u = (el.get('url') or '').strip()
    if not u: return None
    if k in ('thumbnail', 'content'):
        t = (el.get('type') or '').lower()
        med = (el.get('medium') or '').lower()
        if med in ('', 'image') and (not t or 'image' in t): return u
        if 'image' in t or IMG_EXT.search(u): return u
    elif k == 'enclosure':
        if 'image' in (el.get('type') or '').lower() or IMG_EXT.search(u): return u
    return None

def _img_from_html(s):
    if not s: return None
    h = html.unescape(s)
    for tag in re.findall(r'<img\b[^>]+>', h, re.I):
        for attr in ('data-lazy-src', 'data-src', 'src'):
            m = re.search(r'\b' + attr + r'\s*=\s*["\']([^"\']+)["\']', tag, re.I)
            if m:
                u = m.group(1).strip()
                if u and not u.startswith('data:'): return u
    return None

def _tam_img(img, link='', base_url=''):
    if not img: return None
    img = html.unescape(img).strip()
    if not img or img.startswith('data:'): return None
    taban = link or base_url or ''
    if taban: img = urllib.parse.urljoin(taban, img)
    elif img.startswith('//'): img = 'https:' + img
    return img if img.startswith(('http://', 'https://')) else None

def parse_et(data, base_url=''):
    root = ET.fromstring(clean(data).encode('utf-8')); out = []
    for it in root.iter():
        if ln(it.tag) not in ('item', 'entry'): continue
        d = {}; img = None; desc = ''; descs = []
        for c in it:
            k = ln(c.tag); t = (c.text or '').strip()
            if k == 'title': d['t'] = strip(t)
            elif k == 'link':
                l = c.get('href') or t
                if l and c.get('rel') in (None, 'alternate'): d['l'] = d.get('l') or l
            elif k in ('pubDate', 'published', 'updated', 'date') and 'd' not in d: d['d'] = pdate(t)
            elif k in ('source', 'Source') and t and not t.startswith('http'): d['p'] = strip(t)      # 'Source': Bing Haberler (News:Source)
            elif k == 'Image' and t.startswith('http') and not img: img = t.replace('http://', 'https://', 1)
            elif k in ('description', 'summary', 'content', 'encoded'):
                if t: descs.append(t)
                if len(t) > len(desc): desc = t
            elif k in ('thumbnail', 'content', 'enclosure') and not img:
                u = _media_url(c)
                if u: img = u
            # Google Trends (ht:) alanları: yaklaşık arama hacmi ve trendi açıklayan haberler
            elif k == 'approx_traffic':
                d['tr'] = t; sayi = re.sub(r'\D', '', t)
                if sayi: d['n'] = int(sayi)
            elif k == 'picture' and t.startswith('http') and not img: img = t
            elif k == 'news_item':
                h = {ln(x.tag): (x.text or '').strip() for x in c}
                if h.get('news_item_title') and h.get('news_item_url') and not YASAK_YAYINCI.search(h['news_item_url'] + h.get('news_item_source', '')):
                    d.setdefault('hn', []).append(dict(t=html.unescape(strip(h['news_item_title']))[:160], l=h['news_item_url'], p=h.get('news_item_source', '')))
        if not img:
            for mc in it.iter():
                if mc is it: continue
                u = _media_url(mc)
                if u: img = u; break
        if not img:
            for blob in ([desc] + [x for x in descs if x != desc]):
                u = _img_from_html(blob)
                if u: img = u; break
        d['s'] = '' if 'news.google.com' in d.get('l', '') else strip(desc)[:200]
        img = _tam_img(img, d.get('l', ''), base_url)
        if img: d['i'] = img
        if not d.get('t') and d.get('s'): d['t'] = d['s'][:110]
        if d.get('t') and d.get('l'):
            yt = re.search(r'youtube\.com/(?:watch\?v=|shorts/)([\w-]{6,})', d['l'])
            if yt and not d.get('i'): d['i'] = 'https://i.ytimg.com/vi/%s/hqdefault.jpg' % yt.group(1)
            if 'news.google.com' in d['l']:
                gn = re.match(r'^(.{15,}) - ([^-]{2,50})$', d['t'])
                if gn: d['t'], d['p'] = gn.group(1).strip(), d.get('p') or gn.group(2).strip()
            if 'points' not in d:
                pts = re.search(r'Points:\s*(\d+)', desc)
                if pts: d['n'] = int(pts.group(1))
            if 'trends.google.com' in d['l']:
                d['l'] = 'https://www.google.com/search?q=' + urllib.parse.quote(d['t'])
            out.append(d)
    return out

def parse_re(data, base_url=''):
    """Bozuk XML için yedek: regex ile item/entry ayıkla."""
    s = clean(data); out = []
    for blk in re.findall(r'<(?:item|entry)[\s>].*?</(?:item|entry)>', s, re.S):
        def g(tag):
            m = re.search(r'<%s[^>]*>(.*?)</%s>' % (tag, tag), blk, re.S)
            if not m: return ''
            return re.sub(r'^<!\[CDATA\[(.*?)\]\]>$', r'\1', m.group(1).strip(), flags=re.S)
        t = strip(g('title'))
        l = g('link').strip() or (re.search(r'<link[^>]+href=["\']([^"\']+)', blk) or [None, ''])[1]
        d = pdate(g('pubDate') or g('published') or g('updated') or g('dc:date'))
        desc = g('description') or g('summary') or g('content:encoded')
        m_med = re.search(r'<(?:media:thumbnail|media:content|enclosure)[^>]+url=["\']([^"\']+)', blk)
        img = (m_med.group(1) if m_med else None) or _img_from_html(desc)
        it = dict(t=t, l=html.unescape(l), d=d, s=strip(desc)[:200])
        img = _tam_img(img, it['l'], base_url)
        if img: it['i'] = img
        if not it['t'] and it['s']: it['t'] = it['s'][:110]
        if it['t'] and it['l']: out.append(it)
    return out


import threading, unicodedata
_rl = threading.Lock()
def host_wait(url):
    if 'reddit.com' in url:
        with _rl: time.sleep(1.3)

TRUST = set("""webrazzi donanimhaber webtekno technopat log teknoseyir chip-tr tamindir hn verge techcrunch ars wired engadget gizmodo 9to5mac 9to5google macrumors mit-tr cnet zdnet techmeme theregister androidauthority tomshardware thenextweb hackaday producthunt xda gsmarena sammobile appleinsider bleepingcomputer krebs merlin donanimarsivi techinside electrek eurogamer the-decoder hf-blog openai nasa sciencedaily newscientist quanta nature livescience physorg smithsonian bilimgenc fizikist evrim sciencealert bloomberght ekonomim dunya-gzt cnbc bloomberg marketwatch coindesk cointelegraph economist fortune variety thr deadline rollingstone pitchfork polygon ign kotaku pcgamer tmz eonline espn bbc-sport skysports guardian-football fotomac aspor bbc-football aa-spor trthaber-spor atlas boingboing goodnews futurism kottke oddity vice mashable buzzfeed knowyourmeme theonion onedio gnq-gs gnq-fb gnq-bjk gnq-ts gnq-milli gnq-basket gnqe-nfl gnqe-celeb gnqe-crypto gnq-kripto gnq-dolar gnq-ekonomi gnq-ai gnqe-ai gnq-iphone gnq-oyun gnqe-ev gnqe-space gnq-uzay anthropic-gn androidpolice androidcentral gizmochina huaweicentral xiaomitime droidlife phonearena""".split())
MIXED = set("""hurriyet-tek milliyet-tek sabah-tek haberturk-tek sozcu-tek aa-bilim trthaber-bilim ntv-tek cnnturk-tek hurriyet-eko milliyet-eko sabah-eko haberturk-eko sozcu-eko aa-eko trthaber-eko cumhuriyet-eko""".split())
KW = {
 'tech': r"iphone|ipad|macbook|android|samsung|galaxy|xiaomi|huawei|apple|google|microsoft|windows|linux|openai|chatgpt|claude|gemini|anthropic|yapay zek|artificial intel|\bai\b|işlemci|ekran kart|nvidia|intel|amd|qualcomm|telefon|akıllı|bilgisayar|laptop|yazılım|uygulama|siber|hack|güvenlik açığ|robot|drone|tesla|elektrikli|togg|otomobil|oyun|playstation|xbox|steam|nintendo|teknoloji|teknofest|internet|5g|chip|çip|startup|girişim|güncelleme|whatsapp|instagram|tiktok|youtube|netflix|spotify|starlink|spacex|roket|uydu|bulut|veri|algoritma|kripto cüzdan|batarya|şarj|kamera|tablet|kulaklık|monitör|ssd|ram",
 'sport': r"maç|gol\b|futbol|basketbol|voleybol|lig\b|süper lig|şampiyon|transfer|teknik direktör|hakem|galatasaray|fenerbahçe|beşiktaş|trabzonspor|başakşehir|milli takım|euroleague|nba|nfl|uefa|fifa|olimpiyat|formula|f1\b|tenis|güreş|boks|ufc|premier league|champions|football|soccer|goal|coach|match|tournament|cup\b|stadyum|kupa",
 'eco': r"dolar|euro|altın|borsa|bist|enflasyon|faiz|merkez bankası|ekonomi|zam\b|maaş|asgari ücret|emekli|vergi|ihracat|ithalat|bütçe|kredi|banka|yatırım|hisse|petrol|akaryakıt|benzin|motorin|konut|kira|bitcoin|kripto|ethereum|fed\b|inflation|stock|market|economy|gdp|earnings|bank|tariff|oil|currency|sanayi|şirket|ticaret|piyasa",
 'sci': r"nasa|uzay|gezegen|astronom|bilim|araştırma|keşfetti|fosil|iklim|deprem|kanser|tedavi|hastalık|aşı|vitamin|beslenme|sağlık|doktor|ilaç|genetik|dna|evren|teleskop|asteroid|study|scientists|researchers|climate|vaccine|disease|health|planet|space|physics|biology|quantum|güneş|mars",
 'ent': r"dizi|film|sinema|oyuncu|şarkıcı|ünlü|magazin|konser|albüm|festival|ödül|oscar|netflix|gişe|fragman|yönetmen|survivor|masterchef|sanatçı|aktris|aktör|celebrity|movie|series|actor|actress|singer|album|box office|trailer|hollywood|streaming",
}
KWC = {k: re.compile(v, re.I) for k, v in KW.items()}
SUB = {
 'samsung': re.compile(r"\bsamsung\b|\bgalaxy\b|\bone\s?ui\b|\bexynos\b|\bsammobile\b", re.I),
 'mac': re.compile(r"\bmacos|macbook|\bimac\b|mac mini|mac studio|mac pro|apple silicon|\bm[1-5] (?:pro|max|ultra|chip|çip)|\bmacs?\b", re.I),
 'ios': re.compile(r"\biphone|\bios ?\d*\b|\bipados|\bwatchos|\bairpods|apple watch|\bipad\b|vision pro|\bapple\b|app store", re.I),
 # Android dünyası: Samsung dışındaki üreticiler, Pixel, yonga ve arayüzler (Samsung kendi kategorisinde).
 'mobil': re.compile(r"\bandroid\b|\bpixel\s?\d|\bgoogle pixel\b|\bxiaomi\b|\bredmi\b|\bpoco\b|\bhyperos\b|\bmiui\b|\bhuawei\b|\bharmonyos\b|\bhonor\b|\boppo\b|\bcoloros\b|\boneplus\b|\boxygenos\b|\bvivo\b|\biqoo\b|\brealme\b|\bmotorola\b|\bmoto [a-z]\d|\bnothing phone\b|\bnothing os\b|\bcmf phone\b|\bsnapdragon\b|\bdimensity\b|\bmediatek\b|\btensor g\d|\bwear ?os\b|\bzte\b|\bnubia\b|\btecno\b|\binfinix\b|\bsony xperia\b|\bxperia\b|\bakıllı telefon|\bsmartphones?\b|\bkatlanabilir telefon|\bfoldable phone", re.I),
 'win': re.compile(r"\bwindows\b|\bwin ?1[01]\b|copilot\+? ?pc|surface (?:pro|laptop|go)|microsoft edge|\bnotepad\b|microsoft 365", re.I),
 'auto': re.compile(r"otomobil|\baraba|otomotiv|elektrikli (?:araç|otomobil|araba|suv|model)|\btogg\b|\btesla\b|\bbmw\b|mercedes|\baudi\b|volkswagen|porsche|ferrari|\bford\b|\bfiat\b|renault|hyundai|toyota|\bhonda\b|\bopel\b|peugeot|citro|skoda|\bkia\b|volvo|\bbyd\b|tofaş|\begea\b|\bsuv\b|sedan|hatchback|electric (?:car|vehicle|suv)|\bcars?\b|motor show|lamborghini|mclaren|nissan|mazda|suzuki|leapmotor|chery|xpeng|lucid|rivian|\bjeep\b|dacia|paris otomobil|yeni model", re.I),
}
SUB_ORDER = ('samsung', 'mac', 'ios', 'win', 'mobil', 'auto')
def subclass(it):
    title = it.get('t', ''); summ = it.get('s', '')[:140]
    best, bs = None, 0
    for k in SUB_ORDER:
        sc = 3 * len(SUB[k].findall(title)) + len(SUB[k].findall(summ))
        if sc > bs: best, bs = k, sc
    return best if bs >= 3 else None

ACCIDENT = re.compile(r"kaza|yaralan|yaralı|hayatını kaybet|çarpış|şarampol|cinayet|gözaltı|tutuklan|devrildi|ölü|crash kills|killed|dies", re.I)
GENERAL = re.compile(r"cinayet|gözaltı|tutuklandı|erdoğan|cumhurbaşkanı|bakan\b|belediye|savcılık|operasyon|kaza\b|yaralandı|hayatını kaybetti|polis|cezaevi|soruşturma|başkan\b|seçim|chp|akp|mhp|meclis|tbmm|savaş|gaza|ukrayna|israil|iran|rusya|putin|trump|biden|police|killed|arrested|election|war\b|president", re.I)

def classify(it, s):
    """Kategori kaynağın bölümünden farklıysa (ör. teknoloji bölümünde gündem haberi) madde bazında düzelt."""
    c = _classify(it, s)
    if c == 'tech' and s['lang'] in ('tr', 'en'):
        sub = subclass(it)
        if sub: return sub
    return c

def _classify(it, s):
    c = s['cat']
    if c not in KWC or s['lang'] not in ('tr', 'en'): return c
    if not (s['id'] in MIXED or s['id'].startswith('gn-')): return c
    text = (it.get('t', '') + ' ' + it.get('s', '')[:120])
    if KWC[c].search(text): return c
    best, bn = None, 0
    for k, rx in KWC.items():
        if k == c: continue
        n = len(rx.findall(text))
        if n > bn: best, bn = k, n
    if best and bn >= 1 and not GENERAL.search(text): return best
    return 'tr' if s['lang'] == 'tr' else 'world'

ESKI_TARIH = {}   # main() doldurur: link -> onceki d tarihi (gelecek tarihli haberler her turda one ziplamasin)

def fix_future(items, eski_tarih=None):
    """Yerel saati GMT diye işaretleyen kaynakları (ör. CNN Türk) düzelt."""
    now = datetime.now(timezone.utc)
    et = ESKI_TARIH if eski_tarih is None else eski_tarih
    for it in items:
        if not it.get('d'): continue
        d = datetime.fromisoformat(it['d'])
        if d > now + timedelta(minutes=2):
            sh = d - timedelta(hours=3)
            if sh <= now + timedelta(minutes=2):
                it['d'] = sh.isoformat()
            else:
                prev = et.get(it.get('l', ''))
                it['d'] = prev if prev else (now - timedelta(hours=3)).isoformat()
    return items

def platform_coz(items, akis=''):
    """Bing/MSN ve Flipboard başkasının haberini listeler: bağlantı gerçek adrese, yayıncı gerçek yayıncıya çevrilir.
    Yoksa aynı haber iki bağımsız kaynak sayılır ve yasaklı yayıncı toplayıcı adıyla geri gelir."""
    out = []
    for i in items:
        u = urllib.parse.urlsplit(i['l'])
        if u.netloc.endswith('bing.com') and u.path == '/news/apiclick.aspx':
            asil = (urllib.parse.parse_qs(u.query).get('url') or [''])[0]
            if not asil.startswith(('http://', 'https://')) or 'techturco.com' in asil: continue   # kendi sitemiz kaynak değil
            i = dict(i, l=asil)
            if i.get('p'): i['p'] = re.sub(r'\s+on MSN$', '', i['p'])
        elif u.netloc == 'flipboard.com': continue        # Flipboard'un kendi video/dergi sayfası: haber değil
        elif 'flipboard.com/' in akis: i = dict(i, p=re.sub(r'^www\d?\.', '', u.netloc.lower()))
        out.append(i)
    return out

def parse(data, base_url=''):
    try: items = parse_et(data, base_url)
    except Exception: items = []
    if not items: items = parse_re(data, base_url)
    items = fix_future(platform_coz(items, base_url))
    items.sort(key=lambda x: x.get('d') or '', reverse=True)
    return items[:MAX_ITEMS]

class DegismedI(Exception):
    """Sunucu 304 dondurdu: kaynak son istekten beri degismedi."""

def fetch(url, etag=None, lm=None):
    """(veri, ETag, Last-Modified). Dogrulayici verildiyse ve sunucu 304 dondururse DegismedI firlatir."""
    basl = {'User-Agent': UA, 'Accept': 'application/rss+xml,application/atom+xml,application/xml,text/xml,*/*', 'Accept-Encoding': 'gzip'}
    if etag: basl['If-None-Match'] = etag
    if lm: basl['If-Modified-Since'] = lm
    req = urllib.request.Request(url, headers=basl)
    try:
        r = urllib.request.urlopen(req, timeout=15)
    except urllib.error.HTTPError as e:
        if e.code == 304: raise DegismedI()
        raise
    data = r.read()
    if r.headers.get('Content-Encoding') == 'gzip' or data[:2] == b'\x1f\x8b': data = gzip.decompress(data)
    return data, r.headers.get('ETag'), r.headers.get('Last-Modified')


def fetch_x(handle):
    """X (Twitter) herkese açık gömme zaman tünelinden gönderileri çeker (giriş gerektirmez; X engellerse boş döner)."""
    u = 'https://syndication.twitter.com/srv/timeline-profile/screen-name/' + handle
    req = urllib.request.Request(u, headers={'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9'})
    raw = urllib.request.urlopen(req, timeout=15).read().decode('utf-8', 'ignore')
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', raw, re.S)
    if not m: return []
    j = json.loads(m.group(1)); out = []
    for e in j.get('props', {}).get('pageProps', {}).get('timeline', {}).get('entries', []):
        tw = (e.get('content') or {}).get('tweet') or {}
        txt = html.unescape(tw.get('full_text') or tw.get('text') or '')
        if not txt or tw.get('in_reply_to_status_id_str'): continue
        txt = re.sub(r'https://t\.co/\w+', '', txt).strip()
        link = 'https://x.com' + (tw.get('permalink') or '/%s/status/%s' % (handle, tw.get('id_str')))
        media = ((tw.get('entities') or {}).get('media') or [{}])[0].get('media_url_https')
        it = dict(t=txt[:140], l=link, d=pdate(tw.get('created_at')), s=txt[:200])
        if media: it['i'] = media
        out.append(it)
    out.sort(key=lambda x: x.get('d') or '', reverse=True)
    return out[:MAX_ITEMS]

ESKI_DURUM = {}   # main() doldurur: kaynak -> onceki durum (ETag, Last-Modified)

def go(s):
    """(kaynak, haberler, hata, http_kodu, retry_after_sn, ek). 429'da ayni turda tekrar denenmez.
    ek: {'ms': yanit suresi, 'etag':..., 'lm':..., 'degismedi': bool}"""
    err = 'bos'; kod = None; bekle = None
    ek = {}
    od = ESKI_DURUM.get(s['id']) or {}
    yt = youtube_mu(s['url'])
    for attempt in range(2):
        if yt and attempt: time.sleep(random.uniform(1.5, 3.0))
        try:
            host_wait(s['url'])
            t0 = time.time()
            if s['url'].startswith('x://'):
                items = fetch_x(s['url'][4:]); et = lm = None
            else:
                data, et, lm = fetch(s['url'], od.get('etag') if attempt == 0 else None, od.get('lm') if attempt == 0 else None)
                items = parse(data, s['url'])
            ek = {'ms': int((time.time() - t0) * 1000), 'etag': et, 'lm': lm}
            if items: return s, items, None, 200, None, ek
        except DegismedI:
            ek = {'ms': int((time.time() - t0) * 1000), 'degismedi': True}
            return s, [], None, 304, None, ek
        except urllib.error.HTTPError as e:
            err = str(e)[:80]; kod = e.code
            bekle = retry_after(e.headers.get('Retry-After') if e.headers else None)
            if e.code in (403, 404, 410, 429): break   # 403/404/410/429'da ikinci deneme yapilmaz
        except Exception as e:
            err = str(e)[:80]
    return s, [], err, kod, bekle, ek


# YouTube kanal RSS'i veri merkezi IP'lerine ara ara 404/500 verir (geçici). 14.11.2026'da 5 deneme + her tur yeniden deneme
# istek fırtınası yarattı, YouTube 429'a geçti (15.11.2026 denetimi). Bu yüzden YouTube ayrı ve SIRAYLA çekilir:
# kanal başına en çok 2 deneme, kanallar arası 1-2 sn, bir kanal en sık YT_ARALIK_DK'da bir; 429 gelince o tur grup bırakılır.
YT_GECICI = {404, 500, 502, 503}
YT_ARALIK_DK = 30
YT_429_DK = (60, 90)
YT_BAYAT_SA = 72          # Videolar ekranı 72 saat gösterir: yanıt vermeyen kanalın son iyi kopyası o kadar tutulur
def youtube_mu(url): return 'youtube.com/feeds/' in (url or '')

def retry_after(deger):
    """Retry-After basligi: saniye ya da HTTP tarihi. Okunamazsa None."""
    if not deger: return None
    deger = deger.strip()
    if deger.isdigit(): return int(deger)
    try: return max(0, int((parsedate_to_datetime(deger) - datetime.now(timezone.utc)).total_seconds()))
    except Exception: return None


# --- Devre kesici (27.10.2026) -----------------------------------------
# X ve Reddit kaynaklari her turda 429 aliyordu; her tur yeniden istek atmak
# sinirin surmesine yol aciyor ve tur suresini uzatiyordu. Kaynak durumu
# site/kaynak-durum.json'da turlar arasi saklanir (is akisi site/ klasorunu
# commit ediyor). 429 ya da ardisik 3 hatada kaynak bir sure atlanir:
# min(2^(n-1) x 30 dk, 24 sa) + rastgele pay; Retry-After varsa o kullanilir.
DURUM_DOSYASI = 'site/kaynak-durum.json'
TABAN_DK = 30
TAVAN_SN = 24 * 3600

def bekleme_suresi(ardisik, retry_sn):
    if retry_sn: return min(retry_sn, TAVAN_SN)
    sn = TABAN_DK * 60 * (2 ** min(6, max(0, ardisik - 1)))
    return min(int(sn * random.uniform(1.0, 1.2)), TAVAN_SN)     # tavan rastgele paydan SONRA

def durum_guncelle(durum, sid, basarili, kod, hata, retry_sn, simdi, ek=None, n=None, son_haber=None):
    """Kaynak sagligi: son kontrol, son basari, son haber, yanit suresi (hareketli ortalama), ETag."""
    ek = ek or {}
    d = durum.setdefault(sid, {})
    d['son_kontrol'] = simdi.isoformat()
    if ek.get('ms') is not None:
        d['ms'] = int(ek['ms'] if not d.get('ms') else d['ms'] * .7 + ek['ms'] * .3)
    if basarili:
        yeni = {'ardisik_basarisiz': 0, 'son_basari': simdi.isoformat(), 'son_kod': kod or 200,
                'son_kontrol': d['son_kontrol'], 'ms': d.get('ms')}
        if not ek.get('degismedi'):
            if ek.get('etag'): yeni['etag'] = ek['etag']
            if ek.get('lm'): yeni['lm'] = ek['lm']
        else:
            for a in ('etag', 'lm'):
                if d.get(a): yeni[a] = d[a]
        if n is not None: yeni['n'] = n
        if son_haber: yeni['son_haber'] = son_haber
        elif d.get('son_haber'): yeni['son_haber'] = d['son_haber']
        durum[sid] = yeni
        return
    yt = sid.startswith('yt-')
    # geçici YouTube 404/500 sayacı şişirmez (şişen sayaç ilk 429'da bekleme süresini doğrudan 24 saate çıkarıyordu)
    n_ = d.get('ardisik_basarisiz', 0) + (0 if yt and kod in YT_GECICI else 1)
    d.update(ardisik_basarisiz=n_, son_hata=simdi.isoformat(), son_kod=kod, hata=hata)
    if yt and kod in YT_GECICI:
        d.pop('bekle_kadar', None)      # geçici YouTube hatası: kanal YT_ARALIK_DK sonra yeniden denenir
    elif yt and kod == 429:
        d['bekle_kadar'] = (simdi + timedelta(minutes=random.uniform(*YT_429_DK))).isoformat()
    elif kod == 429 or n_ >= 3:
        d['bekle_kadar'] = (simdi + timedelta(seconds=bekleme_suresi(n_, retry_sn))).isoformat()
    else:
        d.pop('bekle_kadar', None)


# --- Spam süzgeci (14.10.2026) -------------------------------------------
# Ele geçirilmiş üniversite/kurum sitelerinden gelen bahis-izle spam'i ve
# sembol yığını başlıklar akışı kirletiyordu (ör. uco.es "canlı izle" başlıkları).
SPAM_KELIME = re.compile(r'(canlı\s*izle|şifresiz|bedava|bahis|casino|jackpot|selçuk\s*sport|taraftarium|justin\s*tv|izle\b.*\b(maç|film))', re.I)
SPAM_ALAN = re.compile(r'(\.edu(\.[a-z]{2})?$|\.ac\.[a-z]{2}$|(^|\.)uco\.es$|\.gov(\.[a-z]{2})?$)', re.I)
def spam_mi(it):
    t = it.get('t', '') or ''
    l = it.get('l', '') or ''
    host = re.sub(r'^https?://([^/]+).*$', r'\1', l).lower()
    sembol = len(re.findall(r'[^\w\s\-\.,:;!?\'"()%/&]', t))
    yayinci = it.get('p', '') or ''
    kurum = SPAM_ALAN.search(host) or re.search(r'(universidad|university|üniversite|college|\.edu\b)', yayinci, re.I)
    if kurum and re.search(r'(izle|canlı|maç|bahis|bedava|şifresiz|bein|trt\s*1)', t, re.I):
        return True
    if sembol >= 5 and SPAM_KELIME.search(t):
        return True
    return False

# Okura degeri olmayan icerik: indirim, kupon, burc, bulmaca, SEO rehberi. Akisin alakasiz gorunmesinin bir sebebi.
COP = re.compile(r"(\b\d+% off\b|\$\d+ off\b|\bsave \$?\d|\bdeals?\b|\bcoupon|black friday|prime day|\bbest .{0,40}\b(for|under|to buy)\b|\bindirim kodu|kupon|\bburç|horoscope|wordle|nyt connections|connections hints|\bquordle|192\.168|\bpromosyon|\bsponsored\b|hoş ?geldin bonusu|how to (connect|fix|download|install)\b|nasıl (kullanılır|indirilir|yapılır)\??$)", re.I)
def cop_mu(it): return bool(COP.search(it.get('t', '') or ''))

# Gorseli olmayan yeni haberlere sayfanin og:image'i (kaynak basina degil haber basina, onbellekli).
GORSEL_DOSYA = 'site/gorsel.json'
GORSEL_TUR = 300
KOTU_GORSEL = re.compile(r"(logo|favicon|placeholder|default[-_]|sprite|blank\.|1x1|avatar|gravatar|/icons?/)", re.I)
def og_gorsel(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html'})
    r = urllib.request.urlopen(req, timeout=7)
    h = r.read(160000).decode('utf-8', 'ignore')
    m = re.search(r'<meta[^>]+(?:property|name)=["\'](?:og:image(?::secure_url)?|twitter:image)["\'][^>]+content=["\']([^"\']+)', h, re.I) or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)', h, re.I)
    u = html.unescape(m.group(1)) if m else ''
    return urllib.parse.urljoin(url, u) if u else ''

GORSEL_FAIL_TTL = 12 * 3600

def gorselleri_doldur(feeds):
    try: on = json.load(open(GORSEL_DOSYA))
    except Exception: on = {}
    now_ts = time.time()
    sinir = (datetime.now(timezone.utc) - timedelta(hours=72)).isoformat()
    bos = []
    for f in feeds.values():
        for it in f['items']:
            if it.get('i') and KOTU_GORSEL.search(it['i']): it.pop('i')
            if it.get('i'): continue
            l = it.get('l', '')
            val = on.get(l)
            if isinstance(val, str) and val.startswith(('http://', 'https://')):
                it['i'] = val
                continue
            if isinstance(val, str) and val.startswith('__fail:'):
                try: ts = int(val.split(':', 1)[1])
                except Exception: ts = 0
                if now_ts - ts < GORSEL_FAIL_TTL:
                    continue
            if f.get('plat') in ('web', 'hn') and (it.get('d') or '') >= sinir and 'news.google.com' not in l and f.get('cat') != 'viral':
                bos.append((it, l))
    bos.sort(key=lambda x: x[0].get('d') or '', reverse=True)
    def al(p):
        try:
            u = og_gorsel(p[1])
            return p, (u if u.startswith(('http://', 'https://')) and not KOTU_GORSEL.search(u) else '')
        except Exception:
            return p, ''
    with cf.ThreadPoolExecutor(20) as ex:
        for (it, l), u in ex.map(al, bos[:GORSEL_TUR]):
            if u:
                on[l] = u
                it['i'] = u
            else:
                on[l] = "__fail:%d" % int(now_ts)
    gecerli, negatif = [], []
    for k, v in on.items():
        if not isinstance(v, str) or not v: continue
        if v.startswith(('http://', 'https://')):
            gecerli.append((k, v))
        elif v.startswith('__fail:'):
            try: ts = int(v.split(':', 1)[1])
            except Exception: continue
            if now_ts - ts < GORSEL_FAIL_TTL:
                negatif.append((k, v))
    gecerli = gecerli[-4000:]
    kalan = 4000 - len(gecerli)
    kayit = dict(gecerli + (negatif[-kalan:] if kalan > 0 else []))
    json.dump(kayit, open(GORSEL_DOSYA, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('og:image denendi', len(bos[:GORSEL_TUR]))

# Kaynak olarak yasak yayincilar (kullanici karari): haber karti ve kaynak listesinde gorunmez.
# Google News gibi toplayicilarda yayinci adi "p" alanindadir ya da baslik sonundaki " - Yayinci" ekindedir.
YASAK_YAYINCI = re.compile(r'shift\s*delete|shiftdelete', re.I)
def yasak_mi(it):
    return bool(YASAK_YAYINCI.search((it.get('p') or '') + ' ' + (it.get('l') or '') + ' ' + (it.get('t') or '')[-40:]))

# Kişisel alanlar (ör. Pırıl Cennet): ayrı kaynak listesi, ayrı durum/akış/görsel dosyası. Ana dosyalara dokunmaz.
def profil_yollari(profil):
    k = 'site/kisisel/%s' % profil
    return dict(kaynak='kisisel/%s/sources.json' % profil, cikti=k + '/feeds.json', durum=k + '/kaynak-durum.json', gorsel=k + '/gorsel.json')

def main(profil=None):
    global DURUM_DOSYASI, GORSEL_DOSYA
    kaynak_yol, cikti_yol = 'sources.json', 'site/feeds.json'
    if profil:
        y = profil_yollari(profil)
        kaynak_yol, cikti_yol, DURUM_DOSYASI, GORSEL_DOSYA = y['kaynak'], y['cikti'], y['durum'], y['gorsel']
        import os; os.makedirs(os.path.dirname(cikti_yol), exist_ok=True)
    sources = [s for s in json.load(open(kaynak_yol)) if not YASAK_YAYINCI.search(s['id'] + s['name'] + s['url'])]
    try: old = json.load(open(cikti_yol)).get('feeds', {})
    except Exception: old = {}
    try: durum = json.load(open(DURUM_DOSYASI))
    except Exception: durum = {}
    simdi = datetime.now(timezone.utc)
    uc_sa = (simdi + timedelta(hours=3)).isoformat()
    for sid, d in durum.items():   # eski formülden kalan uzun YouTube kilitleri (24-29 sa) ve şişmiş sayaçlar düzeltilir
        if not sid.startswith('yt-'): continue
        if d.get('son_kod') in YT_GECICI or d.get('bekle_kadar', '') > uc_sa: d.pop('bekle_kadar', None)
        if d.get('ardisik_basarisiz', 0) > 3: d['ardisik_basarisiz'] = 3
    ESKI_DURUM.update(durum)
    ESKI_TARIH.clear()
    for f in old.values():
        for it in f.get('items', []):
            if it.get('l') and it.get('d'): ESKI_TARIH[it['l']] = it['d']
    now = simdi.isoformat(); feeds = {}; failed = []
    # Beklemedeki kaynaklar bu tur cekilmez; eski verisi asagidaki 12 saat kuralina tabidir.
    # aktif=false kaynaklar (devre disi) hic cekilmez ve hata sayilmaz.
    pasif = {s['id'] for s in sources if s.get('aktif') is False}
    beklemede = {s['id'] for s in sources if (durum.get(s['id']) or {}).get('bekle_kadar', '') > now and s['id'] not in pasif}
    # YouTube: en sık YT_ARALIK_DK'da bir; sırası gelmeyen kanal bu tur istenmez (eski kopyası tutulur, hata sayılmaz)
    yt_sinir = (simdi - timedelta(minutes=YT_ARALIK_DK)).isoformat()
    ertelenen = {s['id'] for s in sources if youtube_mu(s['url']) and s['id'] not in beklemede and s['id'] not in pasif
                 and (durum.get(s['id']) or {}).get('son_kontrol', '') > yt_sinir}
    cekilecek = [s for s in sources if s['id'] not in beklemede and s['id'] not in pasif and s['id'] not in ertelenen]
    yt_liste = [s for s in cekilecek if youtube_mu(s['url'])]
    random.shuffle(yt_liste)
    diger = [s for s in cekilecek if not youtube_mu(s['url'])]
    sonuclar = [(s, [], 'beklemede', None, None, {}) for s in sources if s['id'] in beklemede or s['id'] in ertelenen]
    atlanan = set()
    def yt_sirali():
        out, dur = [], False
        for s in yt_liste:
            if dur:
                atlanan.add(s['id']); out.append((s, [], 'beklemede', None, None, {})); continue
            r = go(s); out.append(r)
            if r[3] == 429: dur = True        # YouTube sınırladı: bu tur kalan kanallar istenmez
            time.sleep(random.uniform(1.0, 2.0))
        return out
    with cf.ThreadPoolExecutor(24) as ex:
        yt_is = ex.submit(yt_sirali)          # YouTube tek iş parçacığında sırayla, diğerleriyle paralel
        sonuclar += list(ex.map(go, diger))
        sonuclar += yt_is.result()
    beklemede = beklemede | atlanan   # aşağıda: durum güncellenmez, eski kopya kuralına girer (ertelenen YT ayrı tutulur)
    for s, items, err, kod, retry_sn, ek in sonuclar:
            desen = re.compile(s["baslik_deseni"], re.I) if s.get("baslik_deseni") else None
            if s['id'] in ertelenen:
                if s['id'] in old:
                    lim_yt = (datetime.now(timezone.utc) - timedelta(hours=YT_BAYAT_SA)).isoformat()
                    taze = [i for i in old[s['id']].get('items', []) if i.get('d') and i['d'] >= lim_yt and not yasak_mi(i)]
                    if taze:
                        feeds[s['id']] = {**{a: b for a, b in old[s['id']].items() if a != 'bayat'}, 'items': taze}
                continue
            if ek.get('degismedi') and s['id'] in old:
                # 304: kaynak degismedi. Eski haberler 30 gun kuralina tabi, "bayat" sayilmaz.
                lim = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
                items = [i for i in old[s['id']].get('items', [])
                         if (not i.get('d') or i['d'] >= lim) and (not desen or desen.search(i.get('t', '')))]
                if items:
                    durum_guncelle(durum, s['id'], True, 304, None, None, simdi, ek, len(items), max((i.get('d') or '' for i in items), default=''))
                    feeds[s['id']] = {**{a: b for a, b in old[s['id']].items() if a != 'bayat'}, 'items': items}
                    continue
                ek = {}; err = 'eski'; kod = 304
            elif ek.get('degismedi'):
                # Eski kopya yok ama sunucu 304 dedi (dogrulayici kaldi): bu turu atla, sonraki tur dogrulayicisiz denenir
                durum.get(s['id'], {}).pop('etag', None); durum.get(s['id'], {}).pop('lm', None)
                failed.append((s['id'], 'beklemede')); continue
            ham = bool(items)     # kaynak yanıt verdi; süzgeçten boş çıkması hata değildir
            if items:
                lim = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
                items = [i for i in items if (not i.get('d') or i['d'] >= lim)
                         and (not desen or desen.search(i.get('t', '')))]
                for i in items:
                    c = classify(i, s)
                    if c != s['cat']: i['c'] = c
                if s['cat'] == 'auto': items = [i for i in items if not ACCIDENT.search(i.get('t', ''))]
                items = [i for i in items if not spam_mi(i) and not cop_mu(i) and not yasak_mi(i)]
            if s['id'] not in beklemede and s['id'] not in pasif:
                durum_guncelle(durum, s['id'], ham, kod, err, retry_sn, simdi, ek, len(items) if items else 0,
                               max((i.get('d') or '' for i in items), default='') if items else None)
            if items:
                feeds[s['id']] = dict(name=s['name'], lang=s['lang'], cat=s['cat'], plat=s.get('plat') or 'web', url=s['url'], items=items, updated=now)
            elif s['id'] in pasif:
                continue
            else:
                failed.append((s['id'], err))
                # Bayat kopya 12 saatten eskiyse dusurulur: kaynak yanit vermediginde
                # eski haber 'yeni' gibi akisa dolmasin.
                lim12 = (datetime.now(timezone.utc) - timedelta(hours=YT_BAYAT_SA if youtube_mu(s['url']) else 12)).isoformat()
                if s['id'] in old:
                    taze = [i for i in old[s['id']].get('items', []) if i.get('d') and i['d'] >= lim12 and not yasak_mi(i)
                            and (not desen or desen.search(i.get('t', '')))]
                    if taze: feeds[s['id']] = {**old[s['id']], 'items': taze, 'bayat': True}
    import os; os.makedirs('site', exist_ok=True)
    gorselleri_doldur(feeds)
    n = sum(len(f['items']) for f in feeds.values())
    saglik = dict(kaynak=len(sources), basarili=len(feeds) - sum(1 for f in feeds.values() if f.get('bayat')), bayat=sum(1 for f in feeds.values() if f.get('bayat')), basarisiz=sum(1 for _, e in failed if e != 'beklemede'), beklemede=len(beklemede))
    gecerli = {s['id'] for s in sources}
    json.dump({k: v for k, v in durum.items() if k in gecerli}, open(DURUM_DOSYASI, 'w'), ensure_ascii=False, indent=1, sort_keys=True)
    json.dump(dict(generated=now, saglik=saglik, feeds=feeds), open(cikti_yol, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(f"{len(feeds)} kaynak, {n} haber, {len(failed)} başarısız", *failed, sep='\n  ')

if __name__ == '__main__':
    import sys
    main(sys.argv[sys.argv.index('--profil') + 1] if '--profil' in sys.argv else None)
