"""Akış 3 ekleri: Google Trends (geçmişli, haberle eşleşen) ve Güncelleme Radarı (işletim sistemi / uygulama / arayüz).
akis2.main() çağırır; ağ kullanmaz, site/feeds.json içinden okur."""
import json, os, re
from datetime import datetime
import masa as M

TECHTURCO = re.compile(r'tech\s?turco', re.I)   # Okan'ın kendi sitesi: kaynak olarak gösterilmez (23.12.2026)
GECMIS = 'site/trend-gecmis.json'      # trendin ilk görüldüğü an, tepe hacmi, hacim serisi (turlar arası: tools/durum.py)
ESLESEN_ULKE = {'TR', 'US', 'GB'}
ULKE_AD = {'TR': 'Türkiye', 'US': 'ABD', 'GB': 'Birleşik Krallık', 'DE': 'Almanya', 'FR': 'Fransa', 'JP': 'Japonya', 'KR': 'Güney Kore'}
# Maç skoru ve hava durumu araması haber fırsatı değildir
FIRSAT_DISI = re.compile(r"\s(?:vs\.?|–|-)\s|hava durumu|météo|\bweather\b|\bmaçı?\b", re.I)
SPOR_TREND = re.compile(r"\s(vs\.?|–|-)\s|\bmaçı?\b|\bfc\b|\bspor\b|galatasaray|fenerbahçe|beşiktaş|trabzonspor|uefa|şampiyonlar ligi|uluslar ligi|süper lig|nba|nfl|premier league|la liga|serie a|bundesliga|f1|formula", re.I)


def _https(u):
    """Görsel adresi http:// ise https:// (F9; akis2.https_yap ile aynı kural, döngüsel içe aktarma olmasın diye burada)."""
    if isinstance(u, str) and u.startswith('http://'): return 'https://' + u[7:]
    if isinstance(u, str) and u.startswith('//'): return 'https:' + u
    return u


KISA_TREND = 3          # harf sayısı (boşluksuz) bundan azsa kısa trend: 'cl', 'ev', 'tv'
KISA_TEYIT = .3         # kısa trendin kümeye bağlanması için açıklayıcı haber başlığıyla en az bu Jaccard benzerliği


def _tok(t):
    return {M.kok(w) for w in M.sozcuk(t) if len(w) > 1}


def _anahtar(t):
    return re.sub(r'\s+', ' ', t.strip().lower())


def simdi_fark(c):
    return max(0, _SIMDI[0] - c['son'])


_SIMDI = [0]


def trend_eslestir(trend, kumeler):
    """Trend terimini ve trendi açıklayan haber başlıklarını kümelerle karşılaştırır. En iyi (küme, puan) döner."""
    kel = [w for w in M.sozcuk(trend['t']) if len(w) > 1]
    if not kel: return None, 0
    hn = [_tok(h['t']) for h in trend.get('hn') or []]
    # F8 (2026-12-10): 3 harften kısa trend ('cl' = Şili alan adı, 'ev') tam sözcük olarak bile başka konulara düşüyordu
    # ('cl' -> Otomobil). Kısa trend yalnız tam sözcük eşleşir VE Google'ın verdiği açıklayıcı başlıklardan biri kümedeki bir
    # başlığa benzemelidir; aksi halde hiç eşlenmez (alan varsayılana düşer).
    kisa = len(re.sub(r'\W', '', trend['t'])) < KISA_TREND
    gerek = len(kel) if len(kel) <= 2 else max(2, len(kel) - 1)
    en, en_p = None, 0
    for c in kumeler:
        ck = c['_kel']
        # Terimin sözcükleri kümenin başlıklarında geçmeli (Türkçe ek için en çok 5 harflik uzantıya izin)
        ortak = sum(1 for w in kel if w in ck or (not kisa and len(w) >= 4 and any(x.startswith(w) and len(x) - len(w) <= 5 for x in ck)))
        if ortak < gerek: continue
        if kisa and not any(h and len(h & o) / max(1, len(h | o)) >= KISA_TEYIT for h in hn for o in c['_otok']): continue
        p = .7 + .3 * ortak / len(kel)
        # Trendi anlatan haber başlıkları kümedeki başlıklara benziyorsa güven artar
        for h in hn:
            if h: p = max(p, 1 + max((len(h & o) / max(1, len(h | o)) for o in c['_otok']), default=0))
        p2 = p + min(c['kb'], 10) * .01 - (simdi_fark(c) / 86400) * .05
        if p2 > en_p: en, en_p = c, p2
    return en, round(en_p, 2)


def trendler_uret(feeds, kumeler, simdi, temizle=None):
    """feeds: feeds.json 'feeds'; kumeler: akis2 küme sözlükleri (t, og, kb, son, alanlar, id). simdi: epoch sn."""
    _SIMDI[0] = simdi
    try: gecmis = json.load(open(GECMIS, encoding='utf-8'))
    except Exception: gecmis = {}
    for c in kumeler:
        c['_otok'] = [_tok(o['t']) for o in c['og']]
        c['_kel'] = {w for o in c['og'] for w in M.sozcuk(o['t'])} | set(M.sozcuk(c['t']))
        c['_tok'] = set().union(*c['_otok']) if c['_otok'] else set()
    yakin = [c for c in kumeler if simdi - c['son'] < 72 * 3600]
    ulkeler = {}
    for sid, f in feeds.items():
        if not sid.startswith('trends-'): continue
        geo = sid.split('-')[-1].upper()
        g = gecmis.setdefault(geo, {})
        aktif = []
        for it in f.get('items', []):
            k = _anahtar(it['t'])
            try: bas_z = datetime.fromisoformat(it['d']).timestamp() if it.get('d') else simdi
            except Exception: bas_z = simdi
            h = g.get(k) or dict(t=it['t'], ilk=int(min(bas_z, simdi)), tepe=0, seri=[])
            n = it.get('n') or 0
            h.update(son=int(simdi), hn=(it.get('hn') or [])[:4], i=_https(it.get('i')), tr=it.get('tr', ''), l=it['l'])
            h['tepe'] = max(h['tepe'], n)
            if not h['seri'] or h['seri'][-1][1] != n or simdi - h['seri'][-1][0] > 3 * 3600: h['seri'].append([int(simdi), n])
            h['seri'] = h['seri'][-24:]
            g[k] = h
            aktif.append(k)
        # eşleştir ve çıktı
        lst = []
        for k, h in g.items():
            if simdi - h['son'] > 48 * 3600: continue
            denendi = geo in ESLESEN_ULKE   # diğer ülkelerin trendleri haberlerle eşleştirilmez: 'bizde yok' denemez
            c, puan = trend_eslestir(h, yakin) if denendi else (None, 0)
            alan = (c['alanlar'][0] if c and c.get('alanlar') else ('spor' if SPOR_TREND.search(h['t'] + ' ' + ' '.join(x['t'] for x in h['hn'][:2])) else 'gundem'))
            onceki = h['seri'][-2][1] if len(h['seri']) > 1 else 0
            lst.append(dict(t=h['t'], tr=h.get('tr', ''), n=h['seri'][-1][1] if h['seri'] else 0, tepe=h['tepe'], ilk=h['ilk'], son=h['son'], aktif=k in aktif,
                            artis=(h['seri'][-1][1] > onceki > 0), seri=h['seri'][-12:], l=h['l'], i=_https(h.get('i')), alan=alan,
                            hn=[dict(x, t=temizle(x['t'])) if temizle else x for x in h['hn'] if not TECHTURCO.search((x.get('l') or '') + ' ' + (x.get('p') or ''))],
                            kume=dict(id=c['id'], t=c['t'], kb=c['kb'], son=c['son'], alanlar=c['alanlar']) if c else None, eslesme=puan,
                            firsat=((c is None or c['kb'] <= 1) and not FIRSAT_DISI.search(' ' + h['t'] + ' ')) if denendi else None))
        lst.sort(key=lambda x: (not x['aktif'], -x['n'], -x['ilk']))
        ulkeler[geo] = dict(ad=ULKE_AD.get(geo, geo), trendler=lst[:40], guncel=max((h['son'] for h in g.values()), default=0))
        # 48 saatten eski trendleri geçmişten at
        gecmis[geo] = {k: h for k, h in g.items() if simdi - h['son'] <= 48 * 3600}
    for c in kumeler: c.pop('_otok', None); c.pop('_tok', None); c.pop('_kel', None)
    os.makedirs(os.path.dirname(GECMIS), exist_ok=True)
    with open(GECMIS, 'w', encoding='utf-8') as f: json.dump(gecmis, f, ensure_ascii=False, separators=(',', ':'))
    sira = ['TR'] + sorted(k for k in ulkeler if k != 'TR')
    return dict(sira=[k for k in sira if k in ulkeler], ulkeler=ulkeler,
                not_='Google Trends günlük arama trendleri (RSS). Hacim yaklaşık değerdir. "Bizde yok" işareti: Akış kaynaklarında bu konuda en fazla 1 bağımsız haber var.')


# ------------------------------------------------------------------ Güncelleme Radarı
URUN = [  # (anahtar, ad, grup, desen)
    ('ios', 'iOS / iPadOS', 'Apple', r"\bi(?:pad)?os\s?\d{2}|\bi(?:pad)?os (?:update|güncelle|beta)|iphone (?:update|güncelle)|(?!.*\b(?:mac|macos|beats|airpods|watch)\b)(?!.*\bmac['’])\b(?:apple|iphone)\b.{0,70}\b(?:güvenlik|yazılım|kritik|acil|security|urgent|emergency|software|27\.\d(?:\.\d)?)\b.{0,20}(?:güncelle|yama|update|patch)|\b2\d\.\d\.\d\b.{0,30}\bupdate.{0,40}iphone"),
    ('macos', 'macOS', 'Apple', r"\bmacos\b|\bmac['’]?(?:l[ae]r|s)\w*.{0,40}(?:güncelle|yama|security update)"),
    ('watchos', 'watchOS / visionOS', 'Apple', r"\bwatchos\b|\bvisionos\b|\btvos\b"),
    ('android', 'Android', 'Google', r"\bandroid\s?1\d\b|\bandroid (?:drop|update|güncelle|beta|qpr)|pixel (?:drop|update|feature)|\bandroid'?(?:e|a|in|ın|un)? (?:yeni|gelen)|google (?:play )?system (?:services )?updates?|\bpixel\b.{0,60}(?:december|january|february|monthly|system) update"),
    ('oneui', 'Samsung One UI', 'Samsung', r"\bone ?ui\b|\b(?:samsung|galaxy)\b(?!.{0,60}\b(?:buds|earbuds|tv)\b).{0,110}(?:\bupdates?\b|\bfirmware\b|security patch|güvenlik yama|güncelleme)|(?:\bupdate\b|security patch|güncelleme\w*).{0,70}\bgalaxy\b(?! buds)"),
    ('hyperos', 'Xiaomi HyperOS', 'Xiaomi', r"\bhyperos\b|\bmiui\b"),
    ('oxygenos', 'OnePlus / OPPO / realme', 'Diğer Android', r"\boxygenos\b|\bcoloros\b|\brealme ui\b|\b(?:oneplus|oppo|realme)\b.{0,60}(?:\bupdate\b|güncelleme)"),
    ('digertel', 'vivo / Honor / Huawei / diğer', 'Diğer Android', r"\bfuntouch\b|\borigin ?os\b|\bharmonyos\b|\bmagicos\b|\bemui\b|\bnothing os\b|\b(?:vivo|honor|huawei|nothing phone|motorola|moto)\b.{0,60}(?:software update|security update|android 1\d update|güncelleme(?:si|sini)? (?:al|gel|yay|dağ))"),
    ('giyilebilir', 'Saat ve kulaklık', 'Giyilebilir', r"\bwear os\b|\b(?:galaxy buds|buds \d|airpods|pixel watch|pixel buds|beats|galaxy watch|huawei watch|watch gt)\b.{0,70}(?:\bupdate\b|firmware|güncelle|yazılım)|(?:firmware|update).{0,60}\b(?:galaxy buds|airpods|pixel watch|pixel buds|earbuds)\b"),
    ('windows', 'Windows', 'Microsoft', r"\bwindows 1[01]\b|\bwindows update\b|\bwindows insider\b|\bwindows (?:güncelle|yeni özellik)"),
    ('office', 'Microsoft 365 / Copilot', 'Microsoft', r"\bcopilot\b|\bmicrosoft 365\b|\bmicrosoft office\b.{0,20}(?:update|güncelle|feature|özellik)|\bteams\b.{0,20}(?:update|güncelle|feature|özellik)|\boutlook\b(?=.{0,40}(?:\bapp\b|uygulama|update|güncelle|feature|özellik|calendar|takvim|mail|posta))"),
    ('chrome', 'Chrome / tarayıcılar', 'Tarayıcı', r"\bchrome(?:os)?\b(?!cast)|\bfirefox\b|\bmicrosoft edge\b|\bedge (?:browser|tarayıcı)|\bsafari\b|\bopera\b|\bbrave\b|\barc browser\b"),
    ('whatsapp', 'WhatsApp', 'Meta', r"\bwhatsapp\b"),
    ('instagram', 'Instagram / Threads', 'Meta', r"\binstagram\b|\bthreads\b"),
    ('facebook', 'Facebook / Messenger', 'Meta', r"\bfacebook\b|\bmessenger\b"),
    ('x', 'X (Twitter)', 'Sosyal', r"\bx\.com\b|\btwitter\b|\bgrok\b|\bx'?(?:e|te|in|ın)? (?:yeni|gelen) özellik|^x (?:adds|rolls|launches|update)"),
    ('tiktok', 'TikTok', 'Sosyal', r"\btiktok\b"),
    ('youtube', 'YouTube', 'Google', r"\byoutube\b"),
    ('telegram', 'Telegram / Signal', 'Sosyal', r"\btelegram\b|\bsignal app\b|\bsignal'?(?:e|in)\b"),
    ('google', 'Google uygulamaları', 'Google', r"\bgmail\b|google (?:maps|haritalar|photos|fotoğraflar|drive|docs|dokümanlar|workspace|play|wallet|cüzdan|search|arama|lens|keep|calendar|takvim|messages|mesajlar|tv|home|meet|chat)\b"),
    ('chatgpt', 'ChatGPT / OpenAI', 'Yapay zekâ', r"\bchatgpt\b|\bopenai\b|\bsora\b|\bgpt-?\d"),
    ('gemini', 'Gemini', 'Yapay zekâ', r"\bgemini\b"),
    ('claude', 'Claude', 'Yapay zekâ', r"\bclaude\b|\banthropic\b"),
    ('spotify', 'Spotify / Netflix', 'Eğlence', r"\bspotify\b|\bnetflix\b(?=.{0,30}(?:\bapp\b|uygulama|update|güncelle|test ediyor|testing|yeni özellik|new feature))|\bapple music\b|\byoutube music\b"),
    ('oyun', 'Oyun platformları', 'Oyun', r"(?:\bsteam\b|\bplaystation\b|\bps5\b|\bxbox\b|\bnintendo switch\b|\bswitch 2\b|\bsteamos\b|\bsteam deck\b|\bepic games store\b)(?=.{0,40}(?:system (?:software|update)|sistem (?:yazılımı|güncelle)|firmware|update|güncelle|feature|özellik|arayüz|interface|redesign|beta))"),
    ('arac', 'Araç yazılımı', 'Otomobil', r"(?:tesla|togg|bmw|mercedes|volkswagen|byd|hyundai|ford).{0,40}(?:software update|ota|yazılım güncelle|yeni özellik|update|rolls? out)|\bcarplay\b|\bandroid auto\b"),
    ('edevlet', 'e-Devlet ve operatörler', 'Türkiye', r"e-?devlet|\bturkcell\b|\bvodafone\b|türk telekom|\bbip\b.{0,20}(?:özellik|güncelle)|\bpaycell\b|\bpapara\b"),
    ('linux', 'Linux', 'Diğer', r"\blinux\b|\bubuntu\b|\bfedora\b|\bgnome\b|\bkde\b"),
    ('uygulama', 'Diğer uygulamalar', 'Uygulama', r"^(?!.*\b(?:gta|dlc|oyun|playstation|xbox)\b)[\w .]{2,30} \d+\.\d+(?:\.\d+)? güncellemesi (?:yayınlandı|çıktı|yayımlandı)"),
]
URUN_RX = [(k, ad, g, re.compile(d, re.I)) for k, ad, g, d in URUN]
GUNCEL = re.compile(r"güncelleme|update[sd]?\b|upgrade|özellik|feature|rolling out|rolls? out|kullanıma sun|beta\b|preview|insider|canary|sürüm|redesign|arayüz|tasarım|new (?:look|design|interface|ui|tab|button|option|setting)|changelog|patch|yama|ekledi|ekleniyor|geliyor|getiriyor|\badds?\b|\bgets?\b|betas[ıi]\w*|test ediyor|testing|seçenek|sekme|widget|dağıtım|kararlı|stable|ota\b|firmware|\bintroduc(?:es|ing)\b|yenilik|\bnow lets\b|kullanıma aç|sunuyor|tanıttı|planlama|\d['’]?[a-zıiuü]* (?:çıkardı|yayınla|yayımla)", re.I)
TUR = [  # ilk eşleşen kazanır
    ('guvenlik', 'Güvenlik yaması', re.compile(r"güvenlik (?:açı|yama|güncelle)|açıkları(?:nı)? kapat|açığı(?:nı)? kapat|security (?:update|patch|fix)|zero-?day|sıfırıncı gün|vulnerab|exploit|cve-\d|patch tuesday", re.I)),
    ('sizinti', 'Sızıntı / iddia', re.compile(r"sızdı|sızıntı|iddia|leak|rumou?r|reportedly|could|might|may (?:get|soon)|kodda|code (?:reveals|hints)|apk teardown|spotted", re.I)),
    ('beta', 'Beta / test', re.compile(r"\bbeta\w*|\bpreview\b|\binsider\b|canary|dev channel|test ediyor|\btesting\b|\btests?\b|deneme sürümü|\bdeveloper", re.I)),
    ('tasarim', 'Arayüz / tasarım', re.compile(r"redesign|yeni (?:arayüz|tasarım|görünüm)|new (?:look|design|interface|ui|layout)|arayüz|tasarım|interface|\bui\b|dark mode|karanlık mod|icon|ikon|widget", re.I)),
    ('yayinda', 'Yayında', re.compile(r"rolling out|rolls? out|kullanıma sun|yayınlandı|released?|now available|available now|is out|arrives|çıktı|stable|kararlı|dağıtılıyor|erişime açıldı|indirmeye açıldı|herkese|dağıtma|dağıtıma|dağıtım(?:ı)? başla|(?:güncelleme|yama)\w* (?:ald[ıi]|alıyor|geldi|yay[ıi][nm]la|çıkardı)|yayınladı|yayımla|\bgets?\b.{0,60}(?:update|patch)|\breceiv\w+|\breaches\b|\bis (?:live|here)\b|update out now|yaz[ıi]l[ıi]m\w* (?:yayılıyor|alıyor)|\bbereikt\b|\bbrengt\b|\bpushes\b|\brollout\b|\bfix(?:es|ed)\b|\brolls?\b.{0,60}\bout\b|\bissues?\b.{0,30}patch", re.I)),
    ('ozellik', 'Yeni özellik', re.compile(r"özellik|feature|adds?\b|ekledi|ekleniyor|geliyor|getiriyor|gets?\b|option|seçenek", re.I)),
]
TUR_RX = {k: rx for k, _, rx in TUR}

TELEFON_URUNLERI = ('hyperos', 'oneui', 'android', 'ios', 'oxygenos', 'digertel')
# Üretici arayüzünün adı, aynı başlıkta geçen Android numarasından daha belirleyici.
URUN_RX.sort(key=lambda u: 0 if u[0] in ('hyperos', 'oxygenos') else 1 if u[0] == 'digertel' else 2 if u[0] == 'oneui' else 3 if u[0] in ('giyilebilir', 'arac') else 4)
CHROME_TEST = re.compile(r"\bchrome (?:dev|beta|canary)\b", re.I)
CHROME_MOBIL = re.compile(r"\bchrome\b.{0,30}\bfor (?:i(?:pad)?os|android)\b", re.I)
UYGULAMA_BASTA = re.compile(r"^(?:whatsapp|instagram|telegram|facebook|messenger|youtube|spotify|tiktok|chatgpt|gemini|claude)\b", re.I)   # "WhatsApp, Android betasında…" uygulama haberidir
TELEFON_SURUM = re.compile(
    r"güncelle|update[sd]?\b|upgrade|sürüm|patch|yama|dağıt|roll(?:s|ing|ed)? ?out|eligible|firmware|\bota\b|\bbeta\w*|\bqpr\d*\b|"
    r"\brc\b|release candidate|release[sd]?\b|çıkış|yayınla|yayımla|\bstable\b|kararlı|\b(?:alacak|almayacak)\b|"
    r"\bOS\d+(?:\.\d+){2}|(?:kabul|izleyecek).{0,8}takvim|paket(?:i|leri)?\b", re.I)
TELEFON_ISARET = re.compile(TELEFON_SURUM.pattern + r"|özelli[kğ]|\bfeatures?\b|\b(?:adds?|lets|gets?|could|might|may)\b|yenilik|getiriyor|geliyor|sızdı|sızıntı|\bleak\w*|düzelt|\bfix(?:es|ed)?\b|patch(?:es|ed)|\bexpected\b|\bupcoming\b|yolda\b|bekleni|mise à jour|\barrive\b|actualizaci|disponible|veröffentlicht|verfügbar|schließt|aggiorna|обновл|вышл|更新|正式版|配信|\bbrengt\b|\bkrijg|\bbereikt\b|çıkardı", re.I)
INCELEME = re.compile(
    r"\b(?:review|comparison|versus|compared|vs\.?|launcher|twrp|root module|custom rom|how to (?:install|leave|downgrade))\b|"
    r"^top stories:|^poll:|in (?:desperate )?need of an update|android.{0,25}ios.{0,25}çalıştıran|inceleme(si)?\b|karşılaştırma|denedik|başlatıcı|(?:sürümü|beta)[a-zçğıöşü]* (?:nasıl yüklenir|nasıl kaldırılır)", re.I)
HYPEROS_BASLATICI = re.compile(r"^(?:.{0,80}\b)?(?:system launcher|sistem başlatıcısı)\b", re.I)
URUN_DISI = re.compile(r"\b(?:riemann|abc kanıtı|abc conjecture|makaleleri?|papers?)\b", re.I)
APPLE_SURUM = re.compile(
    r"^(?:iOS|iPadOS|macOS|watchOS|visionOS|tvOS)\s+\d+(?:\.\d+)*(?:\s+(beta\s+\d+|RC(?:\s+\d+)?))?\s+\([A-Z0-9]+\)$", re.I)
BETA_TERIM = re.compile(r"\brc\b|release candidate|sürüm adayı", re.I)
PAKET_TERIM = re.compile(r"\b(?:rom|firmware) (?:paketi|package)\b|\b(?:Türkiye|küresel|Avrupa|China|global) (?:paketi|package)\b|\bOS\d+(?:\.\d+){3}\.[A-Z0-9]+", re.I)
TAKVIM_TERIM = re.compile(r"\b(?:release date|rollout (?:plan|schedule)|takvim[iu]?|çıkış tarihi|(?:ne zaman )?alacak|almayacak|eligible devices|next week|önümüzdeki hafta|year-end release|ahead of (?:its |the )?release)\b", re.I)
BULTEN_KAYNAK = 'developer.apple.com/news/releases/'
CHROME_BULTEN = 'chromereleases.googleblog.com'          # başlıkta ürün adı geçmez ("Stable Channel Update for Desktop")
# Ürün adı ve 'update' geçse de güncelleme olmayanlar: dolandırıcılık, dava, ürün tanıtımı, arıza, rehber
GUNC_DEGIL = re.compile(
    r"^(?!.*(?:güncelle|\bupdate|\bpatch|\byama)).*(?:uyarı(?:sı|lar\w*)?|warnings?) (?:yayınla|yaptı|issued)|dolandırıc|\bscammers?\b|\bscam\b(?! (?:protection|detection|alert|warning))|phish|bitcoin|altcoin|\bstocks?\b|\bprice cut\b|\$\d|\bhacker|malware|antitrust|lawsuit|\bdava\b|soruşturma|\brehber|\bdeals?\b|indirim|"
    r"\b(?:tablet|smartphone|phone|telefon) (?:launch|announced|arrives|with\b)|launches with|kutudan çık|tanıtıldı.{0,30}fiyat|fiyatı ve özellik|"
    r"nasıl (?:boşaltılır|gizlenir|silinir|yapılır|açılır|durdurulur|düzeltilir|kaldırılır|engellenir)|\bnedir\b|\b\d+ kontrol\b|"
    r"\bwas down\b|\bis down\b|outage|\bçöktü|erişim sorunu|insider warns|best free games|podcast|weekly update|top stories|should've been|jailbreak|\[update|account .{0,20}hacked|hesabı .{0,20}(?:hack|ele geçir)", re.I)


# Birinci ağız ve kullanım yazıları yeni sürüm haberi sayılmaz: 'özellik' olarak listelenir
KULLANIM = re.compile(r"^(?:i|my|how|why|what|these|change|here|\d+ (?:new|cool|fun|things|best|features|tips|yeni|özellik))\b|\bhow to\b|\bi (?:tried|got|was)\b|here['’]s how\b(?! it works)|ipuç|\bnasıl\b|\bm[ıiuü]\?|"
                      # sorun giderme, beklenti derlemesi ve bilgi yazısı: yeni sürüm haberi değil
                      r"\btry these\b|\bwhat to expect\b|everything (?:new|else|you|we know)|\bwe know\b|\bhidden (?:feature|setting|trick)|\bphone app hides\b|\ball i need|\bshould wait\b|\bdeadlines\b|"
                      r"\b(?:come|como) (?:installar|instalar|installare|provar|entrar|ativar|activar|actualizar)\w*|\becco come\b|\bgizli (?:özellik|ayar)|bilinmeyen özellik|bilmeniz gereken", re.I)


GECMIS_YIL = re.compile(r"\b(?:in|since) (20\d\d)\b(?! [a-z]*(?:update|patch))|\b(20\d\d)['’]?(?:de|da|te|ta)\b", re.I)   # eski bir özelliği anlatan arşiv yazısı


def gunc_elenir(baslik, simdi):
    if INCELEME.search(baslik) or URUN_DISI.search(baslik) or GUNC_DEGIL.search(baslik): return True
    m = GECMIS_YIL.search(baslik)
    return bool(m) and int(m.group(1) or m.group(2)) < datetime.fromtimestamp(simdi).year


def guncellemeler_uret(kumeler, simdi, gun=7):
    out = {}
    for c in kumeler:
        if simdi - c['son'] > gun * 86400: continue
        baslik = c['t']
        if gunc_elenir(baslik, simdi): continue
        if CHROME_BULTEN in c['l'] and 'chrome' not in baslik.lower(): baslik = 'Chrome: ' + baslik
        basliklar = [baslik] + [o['t'] for o in c['og'][:8]]
        metin = ' '.join(basliklar)
        apple = APPLE_SURUM.fullmatch(baslik) if BULTEN_KAYNAK in c['l'] else None
        urun = None
        for k, ad, grup, rx in URUN_RX:
            isaret = TELEFON_ISARET if k in TELEFON_URUNLERI else GUNCEL
            def yakin(b):
                m = rx.search(b)
                return bool(m) and bool(isaret.search(b[max(0, m.start() - 60):m.end() + 60]))
            if not rx.search(baslik) or (k in ('ios', 'android') and (CHROME_MOBIL.search(baslik) or UYGULAMA_BASTA.search(baslik))): continue
            if apple or yakin(baslik) or sum(1 for b in basliklar[1:] if yakin(b)) >= 2:
                urun = (k, ad, grup)
                break
        if not urun: continue
        if urun[0] == 'hyperos' and HYPEROS_BASLATICI.search((c.get('s') or '')[:100]): continue
        if apple:
            tur = 'beta' if apple[1] else 'yayinda'
        elif urun[0] == 'chrome' and CHROME_TEST.search(baslik):
            tur = 'beta'
        elif urun[0] in ('macos', 'watchos') and BETA_TERIM.search(baslik):
            tur = 'beta'
        elif urun[0] in TELEFON_URUNLERI:
            # Sürüm iddiası veya çıkış takvimi, kararlı dağıtım gibi gösterilmez.
            tur = next((k for k in ('sizinti', 'beta', 'guvenlik') if TUR_RX[k].search(baslik)), None)
            if not tur and BETA_TERIM.search(baslik): tur = 'beta'
            if not tur and TAKVIM_TERIM.search(baslik): tur = 'takvim'
            if not tur and PAKET_TERIM.search(baslik): tur = 'paket'
            if not tur and TUR_RX['yayinda'].search(baslik): tur = 'yayinda'
            tur = tur or 'ozellik'
        else:
            tur = next((k for k, ad, rx in TUR if rx.search(baslik)), None) or next((k for k, ad, rx in TUR if rx.search(metin)), 'ozellik')
        kul = not apple and bool(KULLANIM.search(baslik) or (baslik.rstrip().endswith('?') and not TUR_RX['yayinda'].search(baslik) and not TUR_RX['beta'].search(baslik)))
        if kul and tur in ('yayinda', 'guvenlik', 'beta'): tur = 'ozellik'
        elif CHROME_BULTEN in c['l'] and tur == 'ozellik': tur = 'yayinda'
        out.setdefault(urun[0], dict(k=urun[0], ad=urun[1], grup=urun[2], ogeler=[]))['ogeler'].append(dict(
            id=c['id'], t=baslik, s=(c.get('s') or '')[:180], l=c['l'], i=c.get('i'), son=c['son'], ilk=c['ilk'], kb=c['kb'], ks=c['ks'], tur=tur, **(dict(kul=1) if kul else {}),
            dil=c['dil'], kaynaklar=c['kaynaklar'][:5], og=[dict(t=o['t'], l=o['l'], p=o['p'], z=o['z'], d=o['d']) for o in c['og'][:6]]))
    urunler = []
    for u in out.values():
        u['ogeler'].sort(key=lambda x: -x['son'])
        u['son'] = u['ogeler'][0]['son']; u['n'] = len(u['ogeler']); u['n24'] = sum(1 for x in u['ogeler'] if simdi - x['son'] < 86400)
        urunler.append(u)
    urunler.sort(key=lambda u: (-u['n24'], -u['son']))
    return dict(urunler=urunler, turler=[dict(k=k, ad=ad) for k, ad, _ in TUR] + [dict(k='paket', ad='Paket kaydı'), dict(k='takvim', ad='Takvim')], gun=gun,
                not_='Son %d günde işletim sistemi, uygulama ve arayüz güncellemesi anlatan konular. Tür, başlıktaki ifadelerden kural tabanlı çıkarılır.' % gun)
