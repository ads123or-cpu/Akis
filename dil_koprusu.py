#!/usr/bin/env python3
"""Aynı olayın Türkçe ve İngilizce konularını birleştirir (akis2.kumele_akis'in son geçişi).

Önceki geçişler iki dili ancak ortak özel ad çifti, sayı ya da birkaç kavramla eşliyor. Tek marka çevresinde geçen olayda
("Google Says Gemini AI Models' Code Stolen" / "Gemini modellerinin kodları çalındı") bunların hiçbiri yok; konu iki kez,
biri İngilizce başlıkla görünüyordu. Burada başlıkların fiil ve nesneleri küçük bir sözlükle ortak kavrama iner.

Kural temkinlidir; emin olunamayan İngilizce konu ayrı kalır:
- yalnız içinde Türkçe haber OLMAYAN İngilizce konu, Türkçe bir konuya katılır; aynı dildeki konular birbirine bağlanmaz;
- tek bir başlık çifti hem özel adı hem en az iki kavramı paylaşmalı (kanıt iki ayrı haberden toplanmaz);
- ortak sözcükler veride seyrek olmalı ve kısa başlığın büyük bölümünü karşılamalı;
- Türkçe konunun çoğu başlığında geçen özel ad (KAAN haberinde HAVELSAN'ın payı) İngilizcede hiç yoksa haber başkadır;
- dava açılması ile davanın parayla kapanması, olay ile yıl dönümü ayrı gelişmedir;
- üç ya da daha çok başlıklı İngilizce konuda eşleşmeyi ikinci bir başlık da (daha gevşek eşikle) desteklemeli;
- model ya da sürüm numarası çelişiyorsa (iPhone 18 / iPhone 20) eşleşmez.
"""
import math, re
from collections import Counter, defaultdict

from hesap_uyum import kat

PENCERE = 36 * 3600
EN_AZ_AGIRLIK = 18     # ortak sözcüklerin toplam seyrekliği (ln N/df)
EN_AZ_ORAN = (.7, .5)  # ortak ağırlık / (kısa, uzun) başlığın ağırlığı: uzun başlıkta karşılıksız kalan ayrıntı başka olayı gösterir
EN_AZ_KONU = 5000      # seyreklik ölçüsü küçük veride (test, tek alan) anlamını yitirmesin
DESTEK = .6           # ikinci başlığın eşik oranı
UYE = 12               # konu başına karşılaştırılan başlık

# Her haberde geçebilen kavramlar: tek başlarına olayı ayırt etmez, yanında belirgin bir kavram ya da model adı aranır.
GENEL = {
    'tanitim': r'tanit\w*|duyur\w*|introduc\w*|unveil\w*|announc\w*|reveals?|launch\w*', 'yayin': r'yayin\w*|yayim\w*|releas\w*|roll\w* out',
    'guncelleme': r'guncelle\w*|updates?|updated', 'ozellik': r'ozelli\w*|features?|specs?', 'sizinti': r'siz(?:di|dir|inti)\w*|leak\w*',
    'iddia': r'iddia\w*|rumou?r\w*|reportedly|alleged\w*|claims?', 'yapay-zeka': r'yapay zek\w*|ai|a\.i\.', 'model': r'model\w*', 'uygulama': r'uygulama\w*|apps?',
    'telefon': r'telefon\w*|(?:smart)?phones?', 'kullanici': r'kullanici\w*|users?', 'destek': r'destek\w*|supports?', 'fiyat': r'fiyat\w*|pric\w*',
    'satis': r'sat(?:is|il)\w*|sales?|sells?|sold', 'guvenlik': r'guvenli\w*|security|safety', 'tarih': r'tarih(?:i|ini)|dates?', 'oyun': r'oyun(?!cu)\w*|games?|gaming',
    'bilgisayar': r'bilgisayar\w*|pcs?|computers?', 'yilbasi': r'noel\w*|yilbasi\w*|christmas',
    'hollanda': r'hollanda\w*|netherlands|dutch', 'japonya': r'japon\w*|japan\w*', 'hindistan': r'hindistan\w*|hint|indian?', 'cin': r'cin(?:li|de|den|in|e)?|china|chinese', 'kore': r'(?:guney )?kore\w*|(?:south )?korean?',
}
BELIRGIN = {
    'kod': r'kod(?:u|un|unu|una|lar\w*)?|codes?', 'calinti': r'cal(?:in|di)\w*|ele gecir\w*|hirsiz\w*|st[eo]l\w*|steals?|theft', 'saldiri': r'siber saldir\w*|hack\w*|cyber ?-?attack\w*|attackers?|ihlal\w*|breach\w*',
    'ucus': r'uc(?:us|tu|ur)\w*|havalan\w*|fl(?:ights?|ew|y|ies)', 'ilk': r'ilk|first|maiden|debut\w*', 'prototip': r'prototip\w*|prototypes?',
    'dava': r'dava\w*|mahkeme\w*|su(?:es?|ed|ing)|lawsuits?|courts?|trial', 'uzlasma': r'uzlas\w*|settle\w*', 'odeme': r'ode(?:me|di|ye)\w*|pay(?:s|ment\w*)?|paid',
    'oyuncu': r'oyuncu\w*|players?|gamers?', 'egitim': r'egit\w*|train(?:s|ed|ing)?', 'veri': r'veri(?:ler\w*|si\w*|yi|nin)?|data', 'mahremiyet': r'gizlilik\w*|mahremiyet\w*|privacy',
    'gizli': r'gizli(?:ce)?|hidden|secret(?:ly)?|quietly|silently', 'silme': r'sil(?:di|in|ec|iy|me)\w*|delet\w*', 'kaldirma': r'kaldir\w*|son ver\w*|remov\w*|shuts? down|pulled', 'tarama': r'tara(?:di|yan|ma|yor)\w*|scann?\w*',
    'acik': r'acig\w*|vulnerabilit\w*|flaws?', 'arka-kapi': r'arka kapi\w*|backdoors?', 'depolama': r'depola\w*|hafiza\w*|storage', 'dolma': r'doldur\w*|fills?', 'hata': r'hata\w*|bugs?|glitch\w*',
    'ucretsiz': r'ucretsiz\w*|bedava|free', 'kamera': r'kamera\w*|cameras?', 'ekran': r'ekran\w*|displays?|screens?', 'pil': r'pil(?:i|li|le)?|batarya\w*|batter\w*', 'sensor': r'sensor\w*', 'yakinlastirma': r'yakinlastir\w*|zoom\w*',
    'yasak': r'yasak\w*|bans?|banned', 'kesinti': r'coktu|cokme\w*|kesinti\w*|erisim sorunu|outages?', 'cocuk': r'cocuk\w*|child(?:ren)?|kids', 'sifreleme': r'sifrele\w*|encrypt\w*', 'kuantum': r'kuantum\w*|quantum',
    'fotograf': r'foto\w*|photos?', 'galeri': r'galeri\w*|gallery', 'yazma': r'yazdi\w*|yazil(?:di|mis)\w*|written|wrote', 'isitme': r'isitme\w*|hearing', 'cihaz': r'cihaz\w*|devices?',
    'savas-ucagi': r'savas uca\w*|muharip uca\w*|fighters?(?: jets?)?|combat aircraft', 'fuze': r'fuze\w*|missiles?', 'teslim': r'teslim\w*|deliver\w*', 'uretim': r'uret\w*|produc\w*|manufactur\w*', 'anlasma': r'sozlesme\w*|anlasma\w*|contracts?|deals?|agreement', 'ihracat': r'ihra[cç]\w*|exports?',
    'roket': r'roket\w*|rockets?', 'firlatma': r'firlat\w*|launched', 'yakalama': r'yakala\w*|catch\w*|caught', 'uydu': r'uydu\w*|satellites?', 'sorusturma': r'sorustur\w*|investigat\w*|probe', 'geri-cagirma': r'geri cagir\w*|recall\w*',
    'fragman': r'fragman\w*|trailers?', 'film': r'film\w*|movies?', 'iptal': r'iptal\w*|cancel\w*', 'kontrol': r'kontrol\w*|denetim\w*|controls?', 'tasarim': r'tasarim\w*|designs?|redesign', 'renk': r'renk\w*|colou?rs?',
    'cip': r'cip\w*|chips?', 'yatirim': r'yatirim\w*|invest\w*', 'satin-alma': r'satin al\w*|acquir\w*|acquisition', 'isten-cikarma': r'isten cikar\w*|layoffs?|lay(?:s|ing)? off', 'calisan': r'calisan\w*|employees?|workers?',
    'odul': r'odul\w*|awards?|prize', 'rekor': r'rekor\w*|records?', 'ceza': r'ceza\w*|fine[sd]?|penalt\w*', 'gozluk': r'gozlu[kg]\w*|glasses', 'bellek': r'bellek\w*|ram|memory', 'elektrikli': r'elektrikli\w*|electric|evs?',
    'sarj': r'sarj\w*|charg(?:ing|ers?)', 'dis-hekimi': r'dis hekim\w*|dentists?', 'musteri': r'musteri\w*|customers?', 'yil-donumu': r'yil ?donum\w*|anniversary', 'grafik': r'grafik\w*|graphics', 'kutuphane': r'kutuphane\w*|librar\w*', 'deprem': r'deprem\w*|earthquakes?',
}
_RX = [(k, re.compile(r'(?<![a-z0-9])(?:' + v + r')(?![a-z0-9])')) for k, v in {**GENEL, **BELIRGIN}.items()]
_KAVRAM_SOZU = re.compile('(?:' + '|'.join({**GENEL, **BELIRGIN}.values()) + ')')
# Büyük harfle başladığı için özel ad sanılan sıradan sözcükler
_AD_DEGIL = set("""says said two one iki uc get gets got can will may still over best just now all year years buyuk big not milli turk turkish turkiye turkey abd usa america american amerikan dunya world today
bugun three full early next more most out use using uses here neden iste artik analiz ozel test tests times top good day days week why when her his she him they you your our team code data store muharip ucak ucagi yapay zeka zekasi desktop series""".split())

_OLCU = re.compile(r'\$?\d[\d.,]*(?:-?[a-z+]{2,}|[mb]?\+?)')        # 7-inch, 4gb, $75m, 2027 (18e model adıdır, kalır)


# "Samsung" ya da "Apple" yazılmadan da Galaxy ve iPhone haberi anlaşılır; bu adların eksikliği fark sayılmaz
_SOYLENMEZ = set('apple samsung google alphabet microsoft openai anthropic meta nvidia tesla xiaomi redmi huawei oppo sony tiktok togg spacex iphone galaxy'.split())


def kavramlar(t):
    t = kat(t)
    return {'#' + k for k, rx in _RX if rx.search(t)}


def _modeller(ad):
    """{'iphone': {'18'}, 's': {'27'}}: aynı ürünün hangi modeli ya da sürümü."""
    out = defaultdict(set)
    for a in ad:
        p = a.split()
        for once, w in zip([''] + p, p):
            if once and re.fullmatch(r'\d+(?:\.\d+)*', w): out[once].add(w)
            m = re.fullmatch(r'([a-z]+)-?(\d+(?:\.\d+)*)[a-z]?', w)
            if m: out[m[1]].add(m[2])
    return out


def _celisir(a, b):
    ayni = lambda x, y: x == y or x.startswith(y + '.') or y.startswith(x + '.')
    return any(not any(ayni(x, y) for x in a[k] for y in b[k]) for k in a.keys() & b.keys())


class _Imza:
    __slots__ = ('ad', 'kavram', 'sayi', 'model', 'hepsi')

    def __init__(self, o, adlar):
        ham = {x.replace('\ufeff', '') for x in adlar(o['t']) if not x.startswith('#')}
        self.model = _modeller(ham)
        ham = {re.sub(r'\b([a-z]{4,})-?\d{1,2}\b', r'\1', x) for x in ham}        # KAAN-1 ile KAAN P1 aynı uçağın yazımı
        self.ad = {w for a in ham for w in a.split() if len(w) >= 2 and not _OLCU.fullmatch(w) and w not in _AD_DEGIL and not _KAVRAM_SOZU.fullmatch(w)}
        self.kavram = kavramlar(o['t'])
        self.sayi = {x for x in o['tok'] if x.startswith('n:') and not re.fullmatch(r'n:20\d\d', x)}
        self.hepsi = self.ad | self.kavram | self.sayi


_GENEL_AD = {'#' + k for k in GENEL}
_KAPANIS = {'#odeme', '#uzlasma'}


def _puan(a, b, agirlik, gevsek=1.):
    """İki başlık aynı olayı anlatıyorsa puan, yoksa 0. gevsek < 1: eşikler o oranda iner (destek başlığı)."""
    ad, kavram = a.ad & b.ad, a.kavram & b.kavram
    if not ad or len(kavram) < (2 if gevsek == 1 else 1): return 0
    if not (kavram - _GENEL_AD) and not any(re.search(r'\d', w) for w in ad): return 0
    if _celisir(a.model, b.model): return 0
    if ('#yil-donumu' in a.kavram) != ('#yil-donumu' in b.kavram): return 0
    if '#dava' in kavram and bool(a.kavram & _KAPANIS) != bool(b.kavram & _KAPANIS): return 0
    ortak = agirlik(ad | kavram | (a.sayi & b.sayi))
    kisa, uzun = sorted((agirlik(a.hepsi), agirlik(b.hepsi)))
    if ortak < gevsek * EN_AZ_AGIRLIK or ortak < gevsek * EN_AZ_ORAN[0] * kisa or ortak < gevsek * EN_AZ_ORAN[1] * uzun: return 0
    return ortak * ortak / uzun


def _cekirdek(imzalar):
    """En az üç başlıklı konuda başlıkların üçte ikisinde geçen özel adlar."""
    if len(imzalar) < 3: return set()
    say = Counter(w for x in imzalar for w in x.ad if not re.search(r'\d', w))
    return {w for w, n in say.items() if n * 3 >= 2 * len(imzalar)}


def birlestir(kumeler, adlar):
    """Türkçe haberi olmayan İngilizce konuları, aynı olayı anlatan Türkçe konuya katar. adlar: başlık -> özel ad kümesi."""
    dilde = lambda k, dil: [o for o in k['ogeler'] if o['dil'] == dil][:UYE]
    tr = {i: x for i, k in enumerate(kumeler) if (x := dilde(k, 'tr'))}
    en = {i: x for i, k in enumerate(kumeler) if i not in tr and (x := dilde(k, 'en'))}
    if not tr or not en: return kumeler
    imza = {id(o): _Imza(o, adlar) for g in (tr, en) for og in g.values() for o in og}
    tum_ad = {i: set().union(*(imza[id(o)].ad for o in og)) for g in (tr, en) for i, og in g.items()}
    cekirdek = {i: _cekirdek([imza[id(o)] for o in og]) - _SOYLENMEZ for i, og in tr.items()}
    # Seyreklik konu başına bir kez sayılır: çok yazılan olay kendi sözcüklerini sıradanlaştırmasın
    df = Counter(x for g in (tr, en) for og in g.values() for x in imza[id(og[0])].hepsi)
    n = max(EN_AZ_KONU, len(tr) + len(en))
    agirlik = lambda s: math.fsum(math.log(n / max(1, df[x])) for x in s)
    dizin = defaultdict(set)
    for i, og in tr.items():
        for o in og:
            for w in imza[id(o)].ad: dizin[w].add(i)
    katilan = defaultdict(list)
    for i, og in en.items():
        en_iyi, hedef = 0, None
        for j in sorted({j for o in og for w in imza[id(o)].ad for j in dizin.get(w, ())}):
            if cekirdek[j] - tum_ad[i]: continue
            cift = [(imza[id(o)], imza[id(q)], x) for x, o in enumerate(og) for q in tr[j] if abs(o['z'] - q['z']) <= PENCERE]
            p = max((_puan(a, b, agirlik) for a, b, _ in cift), default=0) * (1 + math.log10(len(kumeler[j]['ogeler'])))      # yakın puanda olayın ana konusu
            if not p or p <= en_iyi: continue
            if len(og) >= 3 and len({x for a, b, x in cift if _puan(a, b, agirlik, DESTEK)}) < 2: continue
            en_iyi, hedef = p, j
        if hedef is not None: katilan[hedef].append(i)
    giden = {i for v in katilan.values() for i in v}
    sonuc = []
    for i, k in enumerate(kumeler):
        if i in giden: continue
        if i in katilan:
            grup = [k] + [kumeler[x] for x in katilan[i]]
            gor, og = set(), []
            for g in grup:
                for o in g['ogeler']:
                    if o['l'] not in gor: gor.add(o['l']); og.append(o)
            k = dict(k, ogeler=og, tok=set().union(*(g['tok'] for g in grup)), son=max(g['son'] for g in grup))
        sonuc.append(k)
    return sonuc
