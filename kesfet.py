"""Keşfet sayfası: sıra dışı haberler ve haber platformlarında (MSN, Bing, Yahoo, Flipboard, Google Haberler) öne çıkanlar.
Google Keşfet'te çıkma garantisi ya da tahmini değildir: liste, başlıkta görülen sıra dışılığa ve ölçülen kaynak sayısına göre sıralanır."""
import math, re
from collections import Counter, defaultdict

SAAT = 72
SINIR = 60
PLATFORM_SINIR = 40

# (anahtar, ekrandaki ad, ağırlık, desen). Desen başlıkta aranır; konu sözcüğü tek başına yetmez, alışılmadık olan bir şey aranır.
TURLER = [(k, ad, p, re.compile(rx, re.I)) for k, ad, p, rx in [
    ('ilk', 'İlk kez ya da rekor', 6,
     r"\bdünyan[ıi]n ilk\b|\bdünyada (?:bir )?ilk\b(?! \d)|\btarihte (?:bir )?ilk\b(?! \d)|\bilk kez (?:kaydedil|gözlemlen|keşfedil|bulun|gerçekleş|başar|denen|insan)\w*|\bguinness\b|\bdünya(?:n[ıi]n)? rekoru\w*|"
     r"\bdünyan[ıi]n en (?:büyük|küçük|uzun|k[ıi]sa|yaşl[ıi]|hızl[ıi]|pahal[ıi]|eski|derin|yüksek|ağ[ıi]r|hafif|ince|nadir|zehirli|tehlikeli|yaln[ıi]z|sessiz|soğuk|s[ıi]cak)\w*|"
     r"\bworld record\b|\bworld['’]s (?:first|largest|smallest|longest|oldest|tallest|fastest|deepest|rarest|heaviest|thinnest|loudest|loneliest)\b|\bnever[- ]before[- ]seen\b|\bfirst time in (?:\d+|a century|decades|history)\b"),
    ('kesif', 'Keşif ve gizem', 6,
     r"\b(?:\d[\d.,]*|bin|milyon|milyar)(?: (?:bin|milyon|milyar))? y[ıi]ll[ıi]k\b.{0,60}\b(?:bul|keşf|ortaya ç[ıi]k|gün yüz|kal[ıi]nt|mezar|fosil|heykel|iskelet|şehir|kent|mozaik|batık|yıldız)\w*|"
     r"\b(?:gizemli|esrarengiz|aç[ıi]klanamayan|bilinmeyen (?:bir )?(?:tür|sinyal|cisim|yap[ıi]))\b|\b(?:s[ıi]rr[ıi]|gizemi|gizem) (?:çözül|çözd|aç[ıi]ğa|ortaya)\w*|\byeni (?:bir )?(?:tür|canl[ıi] türü)\w* (?:keşfedil|bulun)\w*|"
     r"\b[\d.,]+[- ](?:million-|billion-)?year[- ]old\b.{0,80}\b(?:found|discover\w*|tomb|fossil|city|skeleton|statue|mummy|shipwreck|mosaic|temple|unearth\w*|reveal\w*|star)\b|\bunearth(?:ed|s)?\b|"
     r"\b(?:found|discover\w*|unearth\w*).{0,60}\b(?:ancient|centuries-old|medieval|roman|egyptian|viking)\b|\b(?:ancient|lost|hidden|secret|sunken)\b.{0,50}\b(?:city|tomb|ship|shipwreck|cave|tunnel|temple|treasure|room|chamber|settlement)\b|"
     r"\bmyster(?:y|ious)\b|\bunknown (?:species|signal|object)\b|\bnew species\b|\bunexplained\b"),
    ('tuhaf', 'Tuhaf olay', 6,
     r"\bs[ıi]ra d[ıi]ş[ıi]\b|\bgörülmemiş\b|\bilginç\b|\bgarip\b|\btuhaf\b|\bak[ıi]lalmaz\b|\bpes dedirt\w*|\byanl[ıi]şl[ıi]kla\b|\bfark etmeden\b|\bhaberi olmadan\b|\bsan[ıi]p\b|\b(?:çöpten|çöpe att[ıi]ğ[ıi])\w*|"
     r"\bbizarre\b|\bweird\b|\bstrange(?:st)?\b|\bunusual\b|\boddest\b|\bby mistake\b|\baccidentally\b|\bmistaken(?:ly)? (?:for|as)\b|\bwithout (?:realizing|knowing)\b|\bturns out (?:to be|it)\b|\bthought (?:it|he|she|they) (?:was|were)\b"),
    ('doga', 'Hayvanlar ve doğa', 5,
     r"\b(?:kedi|köpek|penguen|ay[ıi]|kurt|tilki|y[ıi]lan|timsah|köpek ?bal[ıi]ğ[ıi]|balina|yunus|ahtapot|karga|baykuş|maymun|goril|fil|aslan|kaplan|leopar|panda|kaplumbağa|yarasa|kar[ıi]nca|örümcek|geyik|domuz)(?:[ıiuü]|y[ıi]|n[ıi]n|l[ae]r\w*)?\b.{0,70}\b(?:şaş[ıi]rt|görüntülen|girdi|kaçt[ıi]|kurtar[ıi]l|yakalan|ziyaret|bulun|bast[ıi]|mahsur|keşf|ilk kez)\w*|"
     r"\b(?:cat|dog|puppy|kitten|bear|owl|snake|python|alligator|crocodile|shark|whale|dolphin|octopus|crow|monkey|gorilla|elephant|lion|tiger|leopard|panther|tortoise|turtle|penguin|emu|pig|goat|deer|moose|raccoon|calf|otter|seal|bee|spider)s?\b.{0,70}\b(?:rescued?|found|loose|wrangled|escapes?|wanders?|crash\w*|steals?|interrupts?|stuck|stranded|spotted|surprise\w*|breaks? into|captured|reunited|discover\w*)\b"),
    ('tekno', 'Alışılmadık teknoloji', 5,
     r"\b(?:robot|insans[ıi]|yapay zek[aâ]|drone|sohbet botu|chatgpt|claude|gemini)\w*\b.{0,70}\b(?:âş[ıi]k|evlen|düğün|kand[ıi]r|yalan|hile|kaçt[ıi]|rahip|doktorlar[ıi] geç|dans et|maraton|rüya|hayalet|taklit|ölüm risk|kay[ıi]p kent)\w*|\binsans[ıi] robot\w*\b.{0,40}\bsald[ıi]r\w*|"
     r"\b(?:robot|humanoid|ai|chatbot|drone|cybercab|robotaxi)s?\b.{0,70}\b(?:marr(?:y|ied)|wedding|lied|lies|cheat\w*|confess\w*|priest|falls? in love|escap\w*|deliver(?:s|ed)? itself|decipher\w*|dream\w*|dance\w*|marathon|ghost)\b|"
     r"\b(?:eski|1[89]\d\d|\d{2} y[ıi]l(?:l[ıi]k| önce)).{0,50}\b(?:bilgisayar|telefon|konsol|yaz[ıi]l[ıi]m|disket|radyo)\w*.{0,50}\b(?:hâlâ|hala|yeniden|çal[ıi]ş|geri)\w*|\bcomes? back to life\b|\bstill runs? on\b"),
    ('insan', 'İnsan hikâyesi', 5,
     r"\b(?:sadece|yaln[ıi]zca) \d+ (?:kişi|nüfus)\w*|\b\d+ y[ıi]l(?:d[ıi]r| boyunca| sonra)\b.{0,60}\b(?:yaş|sakla|bul|kavuş|geri|arad|biriktir|ortaya|kendi|tek baş[ıi]na)\w*|\btek baş[ıi]na\b.{0,40}\b(?:inşa|yapt[ıi]|yaş|geçti|dolaş)\w*|\b(?:garaj|bodrum|evinin alt)\w*.{0,50}\b(?:yapt[ıi]|kurdu|buldu|üretti|ç[ıi]kt[ıi])\w*|\bişini b[ıi]rak[ıi]p\b|"
     r"\b(?:after|for) \d+ years\b.{0,60}\b(?:found|returned?|reunited|living|hid(?:den)?|secret|mail\w*|lost)\b|\breturned? \d+ years (?:later|overdue)\b|\bfinds? .{0,50}\b(?:in (?:his|her|their) (?:attic|basement|garage|backyard|garden)|worth \$?\d)\w*|\bonly \d+ (?:people|residents)\b"),
]]

# Sıra dışı görünüp Keşfet için uygun olmayanlar: suç, ölüm, magazin, siyaset, burç/kehanet, liste/rehber, reklam, içi boş tık tuzağı
RED = re.compile(
    r"\b(?:öldü\w*|ölüm\w*|ölü\b|ölen\w*|cinayet\w*|katlet\w*|b[ıi]çak\w*|silahl[ıi]\w*|tecavüz\w*|taciz\w*|istismar\w*|intihar\w*|cesed\w*|ceset\w*|yaral[ıi]\w*|yaralan\w*|kaza\b|kazas[ıi]\w*|gözalt[ıi]\w*|tutuk\w*|iddianame\w*|hapis\w*|uyuşturucu\w*|dehşet\w*|vahşet\w*|enkaz\w*|savaş\w*|füze\w*|bomba\w*|"
    r"kill(?:s|ed|ing|er)?|dead|death\w*|dies|died|murder\w*|stab\w*|shoot\w*|shot|gunman|rape\w*|sexual\w*|suicide\w*|abus\w*|corpse\w*|decapitat\w*|arrest\w*|prison|jail\w*|convict\w*|lawsuit\w*|war|missile\w*|bomb\w*|cancer|kanser\w*)\b|"
    r"\b(?:milletvekili|bakan[ıi]?|cumhurbaşkan\w*|chp|akp|ak parti|mhp|dem parti|meclis\w*|belediye başkan\w*|seçim\w*|trump\w*|biden|putin\w*|erdoğan\w*|netanyahu|senat\w*|congress\w*|president|republican\w*|democrat\w*|election\w*)\b|"
    r"\b(?:ünlü (?:oyuncu|şark[ıi]c[ıi]|isim|model)|magazin|sevgilisi|boşan\w*|kardashian|celebrit\w*|actor|actress|reality|müge anl[ıi]|masterchef|survivor|dizi(?:si|nin|de)?|film(?:i|in|de)?|movie|netflix|box office|episode|season \d|trailer|fragman\w*|album|konser\w*)\b|"
    r"\b(?:burç\w*|astrolo\w*|kehanet\w*|baba vanga|horoscope\w*|zodiac|nostradamus|predictions?|psychic\w*|medyum\w*)\b|"
    r"\b(?:gol\w*|maç\w*|lig(?:i|de|in)?|transfer\w*|teknik direktör\w*|futbol\w*|basketbol\w*|nba|nfl|mlb|nhl|quarterback|touchdown\w*|coach\w*|playoffs?|fantasy football|referee\w*)\b|"
    r"\b(?:lottery|jackpot|loto|piyango\w*|promo\w*|deals?|discount\w*|coupon|off for|indirim\w*|kampanya\w*|hisse\w*|borsa\w*|stock\w*|shares|coin\w*|kripto\w*)\b|"
    r"\b(?:podcast|vault|quiz|crossword|wordle|hints?|walkthrough|codes?|review|inceleme(?:si)?|opinion|explained|how to|nas[ıi]l yap[ıi]l\w*|rehber\w*)\b|"
    r"^(?:the )?\d+ (?:best|of the|things|ways|signs|gadgets|en iyi)|\ben iyi \d+|\b\d+ (?:öneri|yöntem|ipucu)\w*|\b(?:20\d\d)(?:'?n[ıi]n|'?in)? en\b|\bof (?:the year|20\d\d)\b|\b20\d\d'?s (?:best|biggest|weirdest|strangest|top)\b", re.I)
# Sıra dışı görünen ama Keşfet konusu olmayanlar (24.12.2026 örneklemi): sızıntı görseli, sağlık paniği, adliye, okul etkinliği, siber saldırı
RED2 = re.compile(
    r"\b(?:vir[uü]s\w*|salg[ıi]n\w*|outbreak|cases|belirtiler\w*|soruşturma\w*|skandal\w*|gizli kamera|promil|ehliyetsiz\w*|ak partili|bütçe\w*|öğretmenler|öğrenciler\w*|esra erol|kanye|kardashian|nikah\w*|gelinlik|"
    r"scams?|scammers?|hack\w*|malware|siber sald[ıi]r\w*|cyberattack\w*|epic games\w*|free (?:mystery )?games?|ücretsiz oyun\w*|raid|pokemon|fortnite|skins?|vtubers?|marvel\w*|lego|christmas eve|black hawk|compliance officer|"
    r"heyecanland[ıi]ran|çağr[ıi]|uyar[ıi]s[ıi]\w*|müzesi|coasttocoastam|bigfoot|sasquatch|haunted|collab|weird and wonderful|how weird|superconduct\w*|yeni oyunu|car stuck|h[ıi]rs[ıi]z\w*|çald[ıi]\w*|thie(?:f|ves)|theft|özgürlüğüne kavuş\w*|tuhaf geçecek|strange tale|metaphor|parfüm\w*|trendleri|banka hesab\w*|al[ıi]şkanl[ıi]ğ[ıi]\w*)\b", re.I)
# "İnanamayacaksınız" türü: olguyu söylemeyen başlık
BOS = re.compile(r"(?:görenler|gören|duyan|izleyen)\w* .{0,25}(?:inanamad|şaşk[ıi]n|dönüp|şoke|hayret)\w*|gündem oldu\s*$|sosyal medya\w* .{0,20}(?:salland|y[ıi]k[ıi]ld)\w*|işte (?:nedeni|sebebi|o an|detaylar)|you won'?t believe|what happened next|jaw[- ]dropping|\?\s*$|^(?:what|why|how|who)\b[^?]*\?|\bbak[ıi]n\b", re.I)


def uygun(t, alanlar=()):
    """Başlık sıra dışı bir olguyu söylüyorsa türleri [(anahtar, ad, ağırlık)], değilse boş liste. Oyun haberinde yalnız alışılmadık teknoloji sayılır."""
    if len(t) < 25 or RED.search(t) or RED2.search(t) or BOS.search(t): return []
    if 'spor' in alanlar: return []
    return [(k, ad, p) for k, ad, p, rx in TURLER if rx.search(t) and (k == 'tekno' or 'oyun' not in alanlar)]


def sayilar(t):
    """Başlıktaki ayırt edici sayılar (yıl ve tek haneliler hariç): iki dildeki aynı keşfi eşlemek için."""
    return {n.replace(',', '').replace('.', '') for n in re.findall(r'\d[\d.,]*\d', t)} - {str(y) for y in range(2020, 2031)}


# Aynı olayın Türkçe ve İngilizce haberini eşleyen kavramlar (başlıklar ortak sözcük taşımaz)
KAVRAM = {k: re.compile(rx, re.I) for k, rx in dict(
    hile=r'\b(?:hile|yalan|cheat|lied|lies)', dugun=r'\bdüğün|\bwedding', karanlik=r'karanl[ıi]k madde|dark matter', ramses=r'\brams[ea]s|\bramesses', solucan=r'solucan.*dna|dna.*solucan|worm.*dna',
    antik_yildiz=r'\bdesi\b|(?:star|y[ıi]ld[ıi]z).*(?:chemical|kimyasal)|ancient star', voyager=r'\bvoyager', okseotu=r'mistletoe|ökse ?otu', kayip_kent=r'kay[ıi]p kent|lost cit').items()}


def kavramlar(t): return {k for k, rx in KAVRAM.items() if rx.search(t)}


def platform_bul(j, src, og_kume, kanonik):
    """{küme kimliği: {platform: o platformdaki yayıncı}}. Tekrar diye kümeye girmeyen kopya da sayılır (bağlantı ya da başlıktan bulunur)."""
    out = defaultdict(dict)
    for sid, f in j['feeds'].items():
        ad = (src.get(sid) or {}).get('platform')
        if not ad or src[sid].get('aktif') is False: continue
        for it in f['items']:
            kid = og_kume.get(kanonik(it.get('l') or '')) or og_kume.get(duz(it.get('t') or ''))
            if kid: out[kid].setdefault(ad, it.get('p') or f['name'])
    return out


def duz(t): return re.sub(r'\W+', '', t.lower())[:80]


def uret(cikti, j, src, simdi, kanonik, ayni, markalar, kisa_ozet):
    og_kume = {}
    for c, og, _ in cikti:
        for o in og:
            og_kume.setdefault(kanonik(o['l']), c['id']); og_kume.setdefault(duz(o['t']), c['id'])
    plat = platform_bul(j, src, og_kume, kanonik)

    def kart(c, **ek):
        d = {k: c[k] for k in ('id', 't', 'i', 'l', 'dil', 'diller', 'ks', 'kb', 'ilk', 'son', 'alanlar', 'kanit')}
        d.update(s=kisa_ozet(c['s'], 180), kaynaklar=c['kaynaklar'][:6], og=c['og'][:6], farkli=c['farkli'][:3], plt=sorted(plat.get(c['id'], ())), **ek)
        return d

    aday = []
    for c, og, bas in cikti:
        if simdi - c['son'] > SAAT * 3600 or c['dil'] not in ('tr', 'en') or c['elen']: continue
        tur = uygun(bas['t'], c['alanlar'])
        if not tur: continue
        p = (min(9, sum(x[2] for x in tur)) + 1.6 * math.log2(1 + min(c['kb'], 12)) + (1.5 if c['i'] else 0)
             + min(2, len(plat.get(c['id'], ())))) * math.exp(-(simdi - c['son']) / 3600 / 48)
        aday.append((p, c, tur))
    tr_iz = set()
    for c, og, _ in cikti:
        if not c['sadece_yabanci']:
            for o in og: tr_iz |= sayilar(o['t']) | kavramlar(o['t'])
    sec, gor, turn, kay = [], [], Counter(), Counter()
    for p, c, tur in sorted(aday, key=lambda x: -x[0]):
        t = c['t']; mk = markalar(t); sy = sayilar(t) | kavramlar(t); k0 = tur[0][0]; kn = c['kaynaklar'][0]
        if any(ayni(t, x['t']) or (k0 == x['k'] and mk & x['mk'] and k0 == 'tekno') or sy & x['sy'] for x in gor): continue
        if turn[k0] >= 16 or kay[kn] >= 4: continue
        turn[k0] += 1; kay[kn] += 1; gor.append(dict(t=t, k=k0, mk=mk, sy=sy))
        # Gerekçe yalnız ölçülen ya da başlıkta görülen şeyi söyler
        neden = ['Türkçe haberiyle eşleşmedi'] if c['sadece_yabanci'] and not sy & tr_iz else []
        neden.append('%d bağımsız kaynak' % c['kb'] if c['kb'] > 1 else 'Tek kaynak, teyit et')
        if not c['i']: neden.append('Görseli yok')
        sec.append(kart(c, tur=[x[0] for x in tur], etiket=tur[0][1], neden=' · '.join(neden), **({} if c['kb'] > 1 else dict(teyit=1))))
        if len(sec) == SINIR: break
    listeler = []
    for ad in ('MSN', 'Yahoo', 'Bing', 'Flipboard', 'Google Haberler'):
        l = sorted((c for c, _, _ in cikti if not c['elen'] and ad in plat.get(c['id'], ()) and simdi - c['son'] <= SAAT * 3600 and c['dil'] in ('tr', 'en')), key=lambda c: -c['son'])
        listeler.append(dict(ad=ad, kumeler=[kart(c, yayinci=plat[c['id']][ad]) for c in l[:PLATFORM_SINIR]]))
    return dict(turler=[dict(k=k, ad=ad) for k, ad, _, _ in TURLER], siradisi=sec, platformlar=listeler)
