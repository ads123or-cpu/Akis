#!/usr/bin/env python3
"""Akış 2.0 veri üreticisi. site/feeds.json + sources.json + site/kaynak-durum.json -> site/data/*.json

Eski çıktılar (site/masa.json, site/index.html içindeki id="snap") masa.py/build.py ile aynen üretilmeye devam eder;
TechTurco paneli onları okur. Bu betik yalnız yeni arayüzün parçalı verisini üretir:

  data/ozet.json       ana ekran: sıcak konular (1s/6s/24s), yükselen konular, son gelişmeler, sayılar, yöntem notları
  data/kume-<alan>.json çalışma alanı başına konu kümeleri (tembel yüklenir)
  data/reels.json      Reels Fikir Radarı adayları (v2 puanlama)
  data/kaynaklar.json  Kaynak Yönetim Merkezi
  data/indeks.json     arama dizini (ilk aramada yüklenir)

Kümeleme ve puanlama açık kuraldır, yapay zekâ değildir; her puanın dökümü çıktıda durur."""
import html, json, re, math, hashlib, os, sys, urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import teknoloji as T
from reels_fikir import fikir_bul
import ekler as E  # Akış 3: Google Trends ve Güncelleme Radarı
import guncelleme as G  # sürüm grupları ve güncelleme geçmişi
import dil_koprusu as D  # aynı olayın Türkçe ve İngilizce konuları
import kesfet as K  # Keşfet: sıra dışı haberler ve platform akışları
import masa as M   # sozcuk/kok yardımcıları ve STOP listesi eski hattan alınır
import hesap_uyum as HU   # Reels: @okangulesofficial'in ölçülmüş sonuçlarına göre konu uyumu

SAAT = 168                     # kümelemeye giren haber yaşı (saat)
CIKTI = 'site/data'
ALANLAR = ['gundem', 'adana', 'tekno', 'yz', 'siyaset', 'spor', 'ekonomi', 'bilim', 'siber', 'savunma', 'oto', 'oyun', 'eglence']
ALAN_AD = {'gundem': 'Gündem Radarı', 'adana': 'Adana', 'tekno': 'Teknoloji Radarı', 'siyaset': 'Siyaset ve Jeopolitik', 'spor': 'Spor', 'ekonomi': 'Ekonomi ve Finans',
           'bilim': 'Bilim ve Uzay', 'siber': 'Siber Güvenlik', 'oto': 'Otomobil ve Ulaşım', 'eglence': 'Kültür ve Eğlence',
           'yz': 'Yapay Zekâ', 'oyun': 'Oyun', 'savunma': 'Savunma Sanayi'}
KUME_ALAN_SINIR = 360          # alan başına dosyaya yazılan küme sayısı
# Geçmiş bantları (2026-12-06): ana dosyaya sığmayan konular alan başına yaş bantlarına bölünür ve arayüzde zaman süzgeciyle yüklenir.
# (ad, en az yaş sa, en çok yaş sa, bant başına küme sınırı). Ana dosya yalnız en yüksek puanlı KUME_ALAN_SINIR konuyu taşıdığı için eskiden 24 saatten eski haber hiç görünmüyordu.
ESKI_BANT = (('a', 0, 24, 1300), ('b', 24, 72, 700), ('c', 72, 168, 450))
ESKI_BAYT = 1000 * 1024        # bant dosyası üst sınırı
# Türkçe/İngilizce dışındaki diller çoğunlukla tek kaynaklı kalır ve önem sıralamasında 360'ın altına düşer;
# her alan dosyasında her dile ayrıca bu kadar yer ayrılır (Akış'taki dil süzgeci boş kalmasın).
DIL_AYRILAN = 6            # 2026-11-20: 12'den indirildi (kume-tekno/gundem 1100 KB sınırına yaklaşıyordu)
DIL_DOSYA_SINIR = 150          # dil-XX.json başına küme
KAYNAK_DOSYA_SINIR = 25        # Belirli kaynağı açınca genel sıralamanın dışında kalan konular da okunur.
DIL_AD = {'tr': ('Türkçe', 'Türkçe'), 'en': ('English', 'İngilizce'), 'zh': ('中文', 'Çince'), 'ja': ('日本語', 'Japonca'),
          'ko': ('한국어', 'Korece'), 'de': ('Deutsch', 'Almanca'), 'fr': ('Français', 'Fransızca'), 'es': ('Español', 'İspanyolca'),
          'it': ('Italiano', 'İtalyanca'), 'ru': ('Русский', 'Rusça'), 'uk': ('Українська', 'Ukraynaca'), 'pt': ('Português', 'Portekizce'),
          'ar': ('العربية', 'Arapça'), 'hi': ('हिन्दी', 'Hintçe'), 'vi': ('Tiếng Việt', 'Vietnamca'), 'id': ('Bahasa Indonesia', 'Endonezce'),
          'pl': ('Polski', 'Lehçe'), 'nl': ('Nederlands', 'Felemenkçe'), 'ro': ('Română', 'Rumence'),
          'he': ('עברית', 'İbranice'), 'el': ('Ελληνικά', 'Yunanca'), 'fa': ('فارسی', 'Farsça')}

# ------------------------------------------------------------------ kimlik / URL
IZ_PARAM = re.compile(r'^(utm_|fbclid|gclid|mc_|ref$|ref_|source$|cmpid|ocid|at_|igshid|spm|share)', re.I)
def kanonik(url):
    """Aynı sayfanın izleme parametreli, amp'li, www'li biçimlerini tek adrese indirir."""
    try:
        u = urllib.parse.urlsplit(url.strip())
        host = u.netloc.lower()
        host = re.sub(r'^(www\d?|m|amp|mobile)\.', '', host)
        yol = re.sub(r'/(amp|amp/)$', '', u.path).rstrip('/') or '/'
        yol = re.sub(r'\.amp(\.html)?$', '', yol)
        q = [(k, v) for k, v in urllib.parse.parse_qsl(u.query) if not IZ_PARAM.match(k)]
        if 'news.google.com' in host: return url            # yönlendirme adresi: olduğu gibi
        return urllib.parse.urlunsplit(('https', host, yol, urllib.parse.urlencode(sorted(q)), ''))
    except Exception:
        return url

# Google Haberler "Teknoloji" konu akışları (gnt-*) Google'ın kendi sınıflandırmasıdır ve her dilde teknoloji dışı haber de taşır
# (savaş, günlük yaşam, ekonomi...). Bu akıştan gelen haber, başlığında/özetinde teknoloji belirtisi yoksa teknoloji sayılmaz.
# Sözlük yabancı dilleri de kapsar (arayüz dili Türkçe/İngilizce dışındaki gerçek teknoloji haberi elenmesin).
TEKNO_COK = re.compile(r"smartphone|\bphone\b|\bpc\b|laptop|notebook|processor|\bcpu\b|\bgpu\b|chip|semiconductor|software|firmware|\bapp\b|\bapps\b|android|\bios\b|iphone|ipad|macbook|apple|samsung|galaxy|pixel|xiaomi|huawei|oppo|vivo|nvidia|\bamd\b|intel|qualcomm|tsmc|microsoft|windows|google|\bai\b|(?-i:(?<![A-Za-z])(?:AI|KI)(?![A-Za-z]))|\bllm\b|chatgpt|openai|\bgemini\b|claude|anthropic|robot|gadget|router|\bkvm\b|data ?center|rechenzentrum|datacenter|power ?station|power bank|projector|proyector|zero-day|vulnerab|kwetsbaarheid|exploit|sicherheitsl|robotaxi|waymo|dram\b|\bhbm\b|memory chip|\bmem[oó]ria|内存|記憶體|存储|ドローン|無人|无人驾驶|自動運転|하이닉스|wi-?fi|bluetooth|5g|battery|\bssd\b|keyboard|headphone|earbuds|smartwatch|vpn|hack|cyber|malware|ransomware|startup|tesla|spacex|starlink|electric (car|vehicle)|\bev\b|console|playstation|xbox|nintendo|steam|gaming|\bgta\b|streaming|netflix|youtube|tiktok|instagram|whatsapp|\bos\b|\bupdate\b|review|teardown|"
    r"telefon|akıllı|bilgisayar|işlemci|yazılım|uygulama|teknoloji|yapay zek|telekom|turkcell|vodafone|şarj|batarya|kulaklık|oyun|"
    r"téléphone|ordinateur|processeur|logiciel|écran|numérique|"
    r"handy|prozessor|rechner|computer|bildschirm|kamera|"
    r"teléfono|móvil|procesador|ordenador|programa|aplicación|inteligencia artificial|"
    r"telefono|processore|computer|applicazione|intelligenza artificiale|"
    r"celular|processador|computador|aplicativo|inteligência artificial|"
    r"điện thoại|vi xử lý|máy tính|trí tuệ nhân tạo|ứng dụng|"
    r"телефон|смартфон|процессор|ноутбук|видеокарт|приложени|нейросет|искусственн|"
    r"手机|手機|芯片|晶片|处理器|處理器|电脑|電腦|软件|軟體|人工智能|人工智慧|鸿蒙|鴻蒙|华为|華為|小米|苹果|蘋果|英伟达|輝達|辉达|电动车|電動車|游戏|遊戲|"
    r"スマホ|スマートフォン|チップ|半導体|ソフトウェア|アプリ|人工知能|ゲーム|"
    r"스마트폰|반도체|갤럭시|소프트웨어|앱|인공지능|게임|"
    r"هاتف|معالج|ذكاء|اصطناعي|تطبيق|حاسوب|روبوت|إنفيديا|انفيديا|الرقائق|رقائق|الألعاب|ألعاب|جي تي إيه|إنترنت|"
    r"विंडोज|ऑपरेटिंग सिस्टम|स्क्रीन|प्रोजेक्टर|स्मार्टफोन|"
    r"телефон|процесор|смартфон|штучний інтелект|комп.ютер|"
    r"smartfon|scroll|aplikacj|komputer|procesor|sztuczn\w+ inteligencj|besturingssysteem|slimme|"
    r"kirin|snapdragon|exynos|ryzen|geforce|radeon|ps5|ps6|switch 2|\bhdd\b|linux|debian|ubuntu|"
    r"smart ?glasses|akıllı gözlük|ray-?ban|meta\s+(?:ai|quest|ray-?ban|smart ?glasses|glasses)|(?-i:\bMeta\b)(?!\s+(?:de|del|para|en|do|da|e|que|por|con|es|son|fue|data|analiz)\b)", re.I)
# Suç/savaş/dava bağlamı: 'drone', 'robot', 'siber' gibi tek başına teknoloji sayılabilen sözcükler bu bağlamda haberi teknolojiye çekmesin
SUC_BAGLAM = re.compile(r"\bhapis\b|tutuklan|gözaltı|cinayet|\bkaza\b|\bölü\b|\böldü\b|öldürül|hayatını kaybet|yaşamını yitir|yaralan|saldırı|saldırdı|işgal|\bsavaş|ateşkes|\bmahkeme|\bdava\b|soruşturma|"
    r"\bkilled|\bwar\b|\battacks?\b|\battacked\b|airstrike|\barrest|\bcourt\b|\bsentenced|\bprison\b|\bwarship|"
    r"krieg|angriff|polizei|drohnen|guerra|attacco|ataque|guerre|attaque|война|атак|战争|战事|空袭", re.I)

# Kaynağın yayın dili ve başlıkta geçen terimler, Çince yayınları İngilizce anahtar kelimelere bağımlı bırakmaz.
ZH_ALAN = {alan: re.compile(desen, re.I) for alan, desen in {
    'tekno': r'手机|手機|电脑|電腦|平板|显示器|顯示器|芯片|晶片|半導體|半导体|处理器|處理器|显卡|顯卡|内存|記憶體|光刻机|光刻機|操作系统|作業系統|路由器|全息通信|数据中心|資料中心|机器人|機器人|折叠屏|摺疊螢幕|(?<![a-z])(?:AMD|Intel|ASML|RTX|Ryzen|DirectStorage|EUV|APU|GPU|CPU|OLED|Wi-Fi)(?![a-z])',
    'yz': r'人工智能|人工智慧|生成式|大语言模型|大型語言模型|DeepSeek',
    'siber': r'网络攻击|網路攻擊|网络入侵|網路入侵|勒索软件|勒索軟體|数据泄露|資料外洩|隐私法|隱私法|安全漏洞|密码.{0,5}漏洞|密碼.{0,5}漏洞|黑客|駭客',
    'bilim': r'气候变暖|氣候暖化|升温突破.{0,8}℃|海底火山|恒星|恆星|天文学|天文學|系外行星|量子物理|织物电极|織物電極',
    'oto': r'福特|丰田|豐田|整车生产|整車生產|电动车|電動車|电动汽车|自動駕駛|自动驾驶',
    'oyun': r'游戏|遊戲|游戏机|遊戲機',
    'eglence': r'电影票房|電影票房|电影院|電影院|电影节|電影節',
    'ekonomi': r'富豪榜|股市|股价|股價',
    'gundem': r'逝世|发文悼念|發文悼念',
}.items()}

ORG_ALIAS = [  # (desen, kurum) — aynı kuruluşun farklı bölüm akışları / yazımları tek kurum sayılır
    (r'anadolu (ajans|agency)|^aa$|\baa\b', 'aa'), (r'^trt|trt ', 'trt'), (r'^ntv|ntv ', 'ntv'), (r'\bh[üu]rriyet\b(?! ?(i|haber))', 'hurriyet'), (r'milliyet', 'milliyet'),
    (r'\bsabah\b|^a ?haber$|^a haber\b|^ahaber|^atv\b', 'sabah'), (r'sözcü|sozcu', 'sozcu'), (r'habertürk|haberturk', 'haberturk'), (r'cnn ?türk|cnnturk', 'cnnturk'),
    (r'bbc', 'bbc'), (r'\bdw\b|deutsche welle', 'dw'), (r'france ?24', 'france24'), (r'al ?jazeera|aljazeera', 'aljazeera'),
    (r'guardian', 'guardian'), (r'new york times|nytimes|^nyt', 'nyt'), (r'washington post|wapo', 'wapo'), (r'reuters', 'reuters'),
    (r'associated press|^ap$|ap news', 'ap'), (r'\bafp\b|agence france', 'afp'), (r'bloomberg', 'bloomberg'), (r'cnbc(?!-?e\b)', 'cnbc'),
    (r'euronews', 'euronews'), (r'^(the )?independent\b', 'independent'), (r'daily sabah', 'dailysabah'), (r'9to5mac|9to5google', '9to5'),
    (r'ars technica|arstechnica|ars$', 'ars'), (r'the verge|theverge|^verge', 'verge'), (r'google', 'googlehaber'), (r'youtube|^yt-', 'youtube'),
    (r'fanatik|^a ?spor\b', 'sabah'), (r'^motorsport\b', 'motorsport'),
    (r'^android central\b', 'androidcentral'), (r'^techturco\b', 'techturco'),
    (r'^samsung (?:newsroom|türkiye haber merkezi)\b', 'samsung-newsroom'),
    (r'^playstation[. ]blog\b', 'playstation-blog'),
    (r'^apple (developer|newsroom)\b', 'apple'), (r'^microsoft windows\b|^windows insider\b', 'microsoft'),
]
ORG_RX = [(re.compile(a, re.I), b) for a, b in ORG_ALIAS]
AJANS_ISARET = re.compile(r'\((aa|dha|iha|ihlas|anka|reuters|afp|ap|apa|epa)\)|^(aa|dha|iha|reuters|afp|ap)\b|\b(reuters|afp|associated press)\b.{0,12}(reported|dedi|aktardı)', re.I)
AJANS_KURUM = {'aa', 'reuters', 'ap', 'afp', 'dha', 'iha', 'anka', 'xinhua', 'tass', 'yonhap'}
def kurum(p, sid):
    ad = re.sub(r'\.(com\.tr|com|net|org|info|tr|co\.uk|de|fr)$', '', (p or '').strip().lower().translate(M.TR))
    for rx, k in ORG_RX:
        if rx.search(ad): return k
    ham = ad.strip()
    ad = ad.translate(str.maketrans('çğıöşü', 'cgiosu'))
    ascii_ = re.sub(r'[^a-z0-9]+', '', ad)[:24]
    # Latin dışı yayıncı adı (Arapça, CJK…): kaynak kimliğine değil adın kendisine düş; yoksa bir akıştaki tüm yayıncılar tek kurum olurdu
    return ascii_ or re.sub(r'\s+', '', ham)[:24] or sid

# ------------------------------------------------------------------ çok dilli varlık sözlüğü
# Aynı varlığın dillerdeki yazımı tek jetona iner; farklı dildeki iki haber ancak ortak varlıklarla eşleşir.
CANON = {
 'rusya': r'rusya|russia|russland|russie|俄罗斯|俄国|روسيا|ロシア|러시아|россия', 'ukrayna': r'ukrayna|ukraine|ukraina|乌克兰|أوكرانيا|ウクライナ|우크라이나|украин',
 'abd': r'\babd\b|amerika|united states|\bu\.?s\.?\b|états-unis|vereinigte staaten|usa\b|美国|أمريكا|الولايات المتحدة|アメリカ|미국', 'cin': r'\bçin\b|çin\'|china|chine|中国|الصين|中国|중국',
 'iran': r'\biran|\bİran|إيران|イラン|이란|伊朗', 'israil': r'israil|israel|israël|以色列|إسرائيل|イスラエル|이스라엘', 'filistin': r'filistin|palestin|巴勒斯坦|فلسطين|パレスチナ|팔레스타인',
 'gazze': r'gazze|gaza|加沙|غزة|ガザ|가자', 'hamas': r'hamas|哈马斯|حماس', 'suriye': r'suriye|syria|syrie|syrien|叙利亚|سوريا|シリア|시리아',
 'turkiye': r'türkiye|turkey|türkei|turquie|土耳其|تركيا|トルコ|튀르키예|터키', 'almanya': r'almanya|germany|deutschland|allemagne|德国|ألمانيا|ドイツ|독일',
 'fransa': r'fransa|france\b|frankreich|法国|فرنسا|フランス|프랑스', 'ingiltere': r'ingiltere|britain|\buk\b|united kingdom|großbritannien|royaume-uni|英国|بريطانيا|イギリス|영국',
 'japonya': r'japonya|japan|japon\b|日本|اليابان|일본', 'hindistan': r'hindistan|india|\binde\b|indien|印度|الهند|インド|인도',
 'trump': r'trump|特朗普|ترامب|トランプ|트럼프', 'biden': r'biden|拜登|بايدن', 'putin': r'putin|普京|بوتين|プーチン|푸틴', 'zelenski': r'zelen[sc]k|泽连斯基|زيلينسكي',
 'erdogan': r'erdoğan|erdogan|埃尔多安|أردوغان', 'netanyahu': r'netanyahu|内塔尼亚胡|نتنياهو', 'macron': r'macron|马克龙|ماكرون', 'xi': r'şi cinping|xi jinping|习近平|شي جين',
 'nato': r'\bnato\b|北约|الناتو', 'bm': r'\bbm\b|birleşmiş milletler|united nations|\bun\b|nations unies|联合国|الأمم المتحدة|国連', 'ab': r'avrupa birliği|european union|\beu\b|\bab\b|union européenne|欧盟|الاتحاد الأوروبي',
 'apple': r'\bapple\b|iphone|ipad|macbook|苹果|أبل|アップル', 'samsung': r'samsung|galaxy|三星|سامسونج|サムスン|삼성', 'google': r'\bgoogle\b|pixel|\bgemini\b|谷歌|جوجل|グーグル|구글',
 'microsoft': r'microsoft|windows|copilot|微软|مايكروسوفت', 'openai': r'openai|chatgpt|sam altman', 'anthropic': r'anthropic|\bclaude\b', 'meta': r'\bmeta\b|facebook|instagram|whatsapp',
 'nvidia': r'nvidia|英伟达|엔비디아', 'tesla': r'tesla|特斯拉|تسلا', 'musk': r'\bmusk\b|马斯克', 'spacex': r'spacex|starship', 'nasa': r'\bnasa\b',
 'xiaomi': r'xiaomi|小米', 'huawei': r'huawei|华为|هواوي', 'tiktok': r'tiktok|抖音', 'togg': r'\btogg\b', 'bitcoin': r'bitcoin|比特币|بيتكوين', 'altin': r'\baltın|\bgold price|goldpreis|黄金',
 'dolar': r'\bdolar|\bdollar\b|美元', 'faiz': r'faiz|interest rate|zinsen|taux d.intérêt|利率', 'fed': r'\bfed\b|federal reserve', 'tcmb': r'merkez bankası|tcmb|central bank of turkey',
 'galatasaray': r'galatasaray', 'fenerbahce': r'fenerbahçe|fenerbahce', 'besiktas': r'beşiktaş|besiktas', 'trabzonspor': r'trabzonspor', 'real': r'real madrid', 'barcelona': r'barcelona|barça',
 'f1': r'formula ?1|\bf1\b|一级方程式', 'nba': r'\bnba\b', 'uefa': r'\buefa\b|şampiyonlar ligi|champions league', 'fifa': r'\bfifa\b|dünya kupası|world cup',
 'deprem': r'deprem|earthquake|erdbeben|séisme|地震|زلزال|地震', 'sel': r'\bsel\b|flood|hochwasser|inondation|洪水|فيضان',
}
CANON_RX = [(k, re.compile(v, re.I)) for k, v in CANON.items()]
LIDER = {'trump', 'biden', 'putin', 'zelenski', 'erdogan', 'netanyahu', 'macron', 'xi'}
ULKE = {'rusya', 'ukrayna', 'abd', 'cin', 'iran', 'israil', 'filistin', 'suriye', 'turkiye', 'almanya', 'fransa', 'ingiltere', 'japonya', 'hindistan'}
MARKA = {'apple', 'samsung', 'google', 'microsoft', 'openai', 'anthropic', 'meta', 'nvidia', 'tesla', 'xiaomi', 'huawei', 'tiktok', 'togg', 'spacex'}
def canon_bul(t):
    return {k for k, rx in CANON_RX if rx.search(t)}

def sayilar(t):
    """Başlıktaki anlamlı sayılar (5,7 -> 5.7; tek haneli tam sayılar yok). Farklı dillerdeki aynı olayı ayırt eder."""
    out = set()
    for m in re.findall(r'\d+(?:[.,]\d+)?', t):
        m = m.replace(',', '.')
        if '.' in m or len(m) >= 2: out.add('n:' + m)
    return out

def tok2(t):
    """Latin sözcükleri kökleştirir; Arapça sözcükleri ve CJK karakter ikililerini ekler (Türkçe tokenizer bunları görmez)."""
    s = {M.kok(w) for w in M.sozcuk(t) if not w[0].isdigit() or len(w) > 1}
    s |= sayilar(t)
    for w in re.findall(r'[؀-ۿ]{3,}', t): s.add('ar:' + w)
    for run in re.findall(r'[぀-ヿ㐀-鿿가-힯]{2,}', t):
        for i in range(len(run) - 1): s.add('cj:' + run[i:i + 2])
    return s

# ------------------------------------------------------------------ çalışma alanı kuralları
KURAL = {
 # Adana: il adı, ilçeler (başka anlamı olan Seyhan/Ceyhan/Kozan/İmamoğlu/Aladağ/Feke yalnız "Adana" ile birlikte sayılır), kurum ve kulüpler
 'adana': re.compile(r"\badana|yüreğir|sarıçam|karaisalı|pozantı|yumurtalık|tufanbeyli|saimbeyli|incirlik|seyhan barajı|çukurova üniversitesi|adana demirspor|adanaspor|\bçukurova(da|'da|’da)?\b", re.I),
 # Başka anlamı da olan ilçe adları: yalnız Adana kaynaklı haberde sayılır. İmamoğlu yalnız yer ekiyle (İmamoğlu'nda) ilçe sayılır.
 'adana_ilce': re.compile(r"\b(seyhan|ceyhan|kozan|karataş|feke|aladağ|çukurova)\b|imamoğlu['’]n(da|dan)\b|İmamoğlu['’]n(da|dan)\b|imamoğlu ilçe", re.I),
 'siyaset': re.compile(r"erdoğan|cumhurbaşkan|chp\b|akp\b|mhp\b|dem parti|tbmm|meclis|seçim|siyasi|muhalefet|iktidar|özgür özel|bahçeli|yaptırım|diplomasi|diplomat|zirve|büyükelçi|dışişleri|nato\b|birleşmiş milletler|güvenlik konseyi|trump|biden|harris|putin|zelen|netanyahu|macron|şi cinping|xi jinping|kongre|senato|beyaz saray|kremlin|brüksel|avrupa birliği|\bab\b|israil|filistin|gazze|hamas|hizbullah|\biran(?!\w)|\biran(lı|ian)|\biran['’]|suriye|ukrayna|rusya|tayvan|savunma bakan|savunma sanayi|election|parliament|sanction|diplomat|summit|ambassador|president|prime minister|congress|senate|white house|kremlin|nato\b|united nations|security council|ceasefire|ateşkes|treaty|referendum|coalition|opposition party|defen[cs]e minister|sanctions", re.I),
 'savas': re.compile(r"savaş|çatışma|saldırı|füze|hava saldırısı|ateşkes|asker|ordu\b|cephe|işgal|bombardıman|silahlı|terör|drone saldırı|war\b|attack|missile|airstrike|strike|troops|frontline|invasion|military|ceasefire|offensive|bombing|terror", re.I),
 'siber': re.compile(r"siber(?!ia)|güvenlik açığ|veri sızıntı|veri ihlali|fidye|ransomware|zero-?day|malware|zararlı yazılım|oltalama|phishing|hacker|(?:cyber|data|account|phone|iphone|android|server|website|system|crypto|bank|wifi|cloud|email|network|app|software)\s+hack\b|\bhack(?:ed|ers?|ing|len\w*|led\w*)\b|saldırgan|cve-\d|vulnerab|data breach|botnet|exploit|backdoor|apt\d|cyberattack|cyber attack|ddos|kimlik avı|(?:siber|dijital|internet|online|yapay zek[aâ]|kripto|iban|kart|hesap|whatsapp|sms|oltalama|telefon.{0,25}(?:uygulama|yazılım|link|sms|casus|hack)).{0,25}dolandırıcı|dolandırıcı\w*.{0,25}(?:yazılım|uygulama|site|link|bağlantı|yapay zek|siber|hesap|kart|kripto)", re.I),
 'spor_guclu': re.compile(r"maç|gol\b|futbol|basketbol|voleybol|süper lig|şampiyonlar ligi|teknik direktör|hakem|transfer|milli takım|\bnba\b|euroleague|uefa|fifa|olimpiyat|formula ?1|\bf1\b|motogp|tenis|wimbledon|grand slam|\batp\b|\bwta\b|ufc|boks|güreş|espor|e-spor|premier league|la liga|serie a|bundesliga|champions league|football|soccer|basketball|volleyball|tennis|coach|goal\b|stadium|tournament|athlete|olympic|grand prix|galatasaray|fenerbahçe|beşiktaş|trabzonspor|başakşehir|real madrid|barcelona|atletico|manchester (united|city)|liverpool|bayern|juventus|inter milan|\binter['’](in|e|i)\b|ac milan|\bpsg\b|arsenal|chelsea|tottenham|sözleşmesini uzattı|futbolcu|kaleci|forvet|stoper", re.I),
 'ekonomi_guclu': re.compile(r"dolar|euro\b(?!\s?(20\d\d|cup|kupa|league|lig|elemeler))|altın(?!da(?:yken|ki\w*|n)?\b|\s?(madalya|top\b|gol|eldiven|krampon|küre|kelebek|portakal|yaş|kız|çocuk))|borsa|bist|enflasyon|faiz|merkez bankası|ekonomi|asgari ücret|emekli maaş|vergi|ihracat|ithalat|bütçe|petrol|akaryakıt|benzin|motorin|konut|kira artış|bitcoin|kripto|\bfed\b|inflation|interest rate|stocks?\b|wall street|gdp|tariff|oil price|currency|ticaret|piyasa|cari açık|işsizlik|unemployment|central bank|recession|ipo\b|nasdaq|s&p", re.I),
 'bilim_guclu': re.compile(r"nasa\b|uzay|gezegen|astronom|teleskop|asteroid|meteor yağmuru|meteor shower|fosil|keşfetti|araştırmacılar|bilim insanları|genetik|\bdna\b|kanser tedavi|iklim değişikliği|kuantum|fizik|evren|mars\b|ay'a|space station|scientists|researchers|study finds|astronomers|physics|biology|quantum|exoplanet|(?<!samsung )galax(y|ies)(?!\s?([szamf]\d|z (fold|flip)|tab|buds|watch|fold|flip|ring|book|ai\b|xr\b|unpacked|store|phone|series|ultra|edge|\d))|black hole|climate|vaccine|clinical trial|peer-reviewed", re.I),
 'oto_guclu': re.compile(r"otomobil|araba\b|otomotiv|elektrikli (araç|otomobil|araba|suv)|togg|tesla|bmw|mercedes|\baudi\b|volkswagen|porsche|ferrari|\bford\b|fiat|renault|hyundai|toyota|byd\b|şarj istasyon|sürücüsüz|otonom (?:araç|otomobil|sürüş|taksi)|suv\b|sedan|electric vehicle|\bevs\b|\bev (charging|charger|battery|sales|maker|market|startup|range|tax|subsid)|self-driving|autonomous (?:car|driving|vehicle)|car maker|automaker|recall|lamborghini|mclaren|yeni model|raylı sistem|metro hattı|hızlı tren|havalimanı|thy\b|pegasus|ulaşım|trafik|köprü(?:sü|ler)?\w* (?:geçiş|ücret|trafi|zam)|otoyol|\bairlines? (?:strike|passenger|fare|ticket)|\bflights? (?:cancel|delay|disrupt)|(?:cancell?ed|delayed|passenger|commercial) flights?\b", re.I),
 'tekno_guclu': re.compile(r"iphone|ipad|macbook|android|samsung|galaxy|xiaomi|huawei|google|pixel|microsoft|windows|openai|chatgpt|claude|\bgemini\b|anthropic|yapay zek|artificial intelligence|\bai\b|işlemci|ekran kart|nvidia|intel\b|amd\b|qualcomm|snapdragon|telefon|akıllı|bilgisayar|laptop|yazılım|uygulama|siber(?!ia)|robot|drone|oyun|playstation|xbox|steam|nintendo|teknoloji|whatsapp|instagram|tiktok|youtube|netflix|starlink|spacex|çip|yarı iletken|chip|startup|giyilebilir|akıllı saat|kulaklık|tablet|5g|bulut|veri merkezi|ios \d|one ui|oneplus|motorola|\boppo\b|realme|\bhonor\b|smartphone|akıllı telefon", re.I),
 # Yapay zekâ ve oyun 2026-11-18'de ayrı alan oldu (Teknoloji ve Eğlence içindeki en kalabalık iki konu); oyun artık Eğlence'ye girmez.
 'yz_guclu': re.compile(r"yapay zek|chatgpt|openai|claude|anthropic|\bgemini\b|grok\b|deepseek|\bllm|büyük dil model|language model|\bai\b|artificial intelligence|midjourney|\bsora\b|copilot|mistral|perplexity|\bgpt-?\d|\bagi\b|chatbot|sohbet robotu|deepfake|künstliche intelligenz|intelligence artificielle|inteligencia artificial|人工智能|生成式|人工知能|인공지능", re.I),
 'oyun_guclu': re.compile(r"playstation|\bps5\b|\bps6\b|xbox|nintendo|switch 2|\bsteam\b|\bgta\b|video ?game|videogame|gaming|oyun (dünyası|severler|sektörü|stüdyosu|konsolu)|bilgisayar oyunu|mobil oyun|oyunu\b|oyunun\b|game awards|game pass|epic games|ubisoft|rockstar|bethesda|blizzard|riot games|valorant|fortnite|minecraft|call of duty|battlefield|zelda|pokemon|pokémon|elden ring|\bdlc\b|game (studio|developer|update|trailer|release|director)|games? (industry|studio)|(new|upcoming|indie|mobile|pc|console) games?\b|\bgamers?\b", re.I),
 'eglence_guclu': re.compile(r"dizi|film|sinema|oyuncu|şarkıcı|ünlü|konser|albüm|festival|oscar|gişe|fragman|yönetmen|survivor|masterchef|sanatçı|netflix dizisi|trailer|box office|movie|series|actor|singer|album|anime|hollywood|billboard|grammy|emmy|viral|fenomen|tiktok", re.I),
 # Savunma sanayi (2026-11-20). İki katman: ÖZEL (şirket, ürün, program, "savunma sanayi") tek başına yeter;
 # GENEL (füze, savaş uçağı, denizaltı…) en az iki terim ya da savunma kaynağı ister. "savunma" kelimesi tek başına
 # (futbolda savunma, sanığın savunması) sayılmaz; yalnız sanayi/bakanlık/sistem bağlamında.
 'savunma_guclu': re.compile(r"savunma sanayi|savunma (bakan|sistem|teknoloji|şirket|firma|ihracat|proje|harcama|bütçe|tedarik|fuar|sektör|ürün|dev[iı]|alanında|işbirliği|anlaşma|platform|araştırma)|(hava|füze|milli|ulusal|çok katmanlı) savunma|savunma ve havacılık|(?<!tonluk )çelik kubbe(?!.{0,40}(vinç|cami))|(?-i:\bSSB\b)|savunma sanayii başkan|haluk görgün|aselsan|roketsan|tusaş|havelsan|\bmkek?\b|\bfnss\b|otokar (cobra|arma|altay|tulpar|kaya|savunma|zırhlı)|nurol (makina|ejder|yörük)|\bstm (savunma|kargu|togan)|baykar|bayraktar (tb\d|akıncı|kızılelma|kizilelma)|selçuk bayraktar|akıncı (tiha|siha|iha)|kızılelma|kizilelma|(?-i:\bKAAN\b)|kaan (savaş|uçağı|milli|projesi|motor)|milli muharip uçak|hürjet|hurjet|\banka-?3\b|\bgökbey\b|altay tank|(?-i:\bTCG [A-ZÇĞİÖŞÜ])|anadolu (gemisi|sınıfı)|milgem|\bhisar-?[ao]\b|\bsiper\b (füze|hava|sistem)|korkut (hava|sistem|namlu)|\btayfun (füze|blok)|atmaca (füze|seyir|gemisavar)|\bçakır füze|defen[cs]e (industry|industr|contractor|firm|company|companies|ministry|minister|budget|spending|procurement|deal|export|sector|tech|startup)|defen[cs]e and aerospace|aerospace and defen[cs]e|lockheed|raytheon|\brtx (corp|corporation)|northrop|general dynamics|bae systems|rheinmetall|saab (gripen|globaleye|defen|ab\b)|gripen|dassault|\brafale\b|eurofighter|\bthales\b|\bmbda\b|\bkongsberg\b|\banduril\b|palantir.{0,40}(army|pentagon|military|defen)|loyal wingman", re.I),
 # platform adları (İHA, F-35, Patriot…): savaş/saldırı haberinde de geçer; saldırı dili varsa tek başına savunma açmaz
 'savunma_platform': re.compile(r"(?-i:\bS?İHA(lar|ların|ları|sı|'lar|'ların|'sı)?\b)|\bsiha(lar|sı)?\b|silahlı insansız|insansız (hava|deniz|kara|savaş) (aracı|uçağı|botu)|\bf-?(16|35|47)\b|\bb-21\b|\buav\b|\bucav\b|\bhimars\b|\bpatriot (missile|system|battery|air)|iron dome|\bthaad\b|s-400", re.I),
 'savunma_genel': re.compile(r"füze(si|ler|leri)?\b|balistik|seyir füzesi|hava savunma|savaş uçağı|savaş uçakları|savaş gemisi|fırkateyn|korvet|denizaltı|muharip|mühimmat|zırhlı (araç|personel)|obüs|tank(ı|lar|ları)?\b|savaş helikopteri|taarruz helikopteri|donanma|hava kuvvetleri|kara kuvvetleri|deniz kuvvetleri|tatbikat|missiles?\b|ballistic|air defen[cs]e|fighter (jet|aircraft)s?|warships?|frigate|corvette|submarine|munitions?|ammunition|artillery|armou?red vehicle|\btanks?\b|navy|air force|\barmy\b|military (contract|procurement|aircraft|drone)|pentagon|nato (tedarik|procurement|summit|exercise|tatbikat)|military exercise|drills?\b|hypersonic|hipersonik", re.I),
 'savunma_saldiri': re.compile(r"saldırı|saldırdı|vurdu|bombard|hayatını kaybetti|öldü|yaralandı|\bstrikes?\b|airstrike|attack|killed|dead\b|wounded|shot down|düşürüldü", re.I),
 'gundem_guclu': re.compile(r"cinayet|gözaltı|tutuklandı|soruşturma|dava\b|mahkeme|savcılık|yargıtay|anayasa mahkemesi|hapis|ceza\b|belediye|valilik|yangın|sel\b|deprem|afet|kaza\b|yaralandı|hayatını kaybetti|okul|üniversite|sınav|yks|meb\b|öğrenci|hastane|sağlık bakan|salgın|aşı\b|ilaç|grip|zam\b|maaş|emekli|asgari ücret", re.I),
}
RE_HUKUK = re.compile(r"mahkeme|dava\b|savcı|yargıtay|anayasa mahkemesi|hakim|hâkim|tutuklan|beraat|iddianame|court|judge|lawsuit|indict|trial|verdict|sentenc", re.I)
RE_AFET = re.compile(r"deprem|sel\b|yangın|orman yangını|fırtına|hortum|çığ|heyelan|afet|afad|earthquake|flood|wildfire|storm|hurricane|tornado|landslide|tsunami|eruption|volkan", re.I)
RE_SAGLIK = re.compile(r"sağlık|hastane|salgın|aşı\b|ilaç|grip|kanser|tedavi|doktor|virüs|health|hospital|outbreak|vaccine|disease|cancer|virus|who\b", re.I)
RE_EGITIM = re.compile(r"okul|üniversite|sınav|yks|lgs|meb\b|öğrenci|öğretmen|eğitim|karne|school|university|exam|student|teacher|education", re.I)
RE_TOPLUM = re.compile(r"toplum|kadın|çocuk|göç|mülteci|yoksulluk|işsiz|emekli|asgari ücret|kira|barınma|şiddet|eşitlik|protesto|grev|society|migrant|refugee|poverty|protest|strike|housing", re.I)
ALT = {
 'adana': [('seyhan', r'\bseyhan\b'), ('cukurova', r'\bçukurova\b'), ('yuregir', r'yüreğir'), ('saricam', r'sarıçam'), ('ceyhan', r'\bceyhan\b'), ('kozan', r'\bkozan'),
           ('imamoglu', r"imamoğlu['’]n(da|dan)\b|İmamoğlu['’]n(da|dan)\b|imamoğlu ilçe"), ('karatas', r'karataş'), ('karaisali', r'karaisalı'), ('pozanti', r'pozantı'), ('yumurtalik', r'yumurtalık'),
           ('kuzey-ilceler', r'tufanbeyli|saimbeyli|\bfeke\b|\baladağ'),
           ('asayis', r'gözaltı|tutukla|kaza(sı|da|ya)?\b|yaralan|hayatını kaybet|\böldü|cinayet|operasyon|yangın|bıçak|silahlı|saldır|jandarma|\bpolis|emniyet|uyuşturucu|hırsız|dolandırıc'),
           ('belediye', r'belediye|büyükşehir|muhtar|kaymakam|\bvali(lik)?\b|asfalt|altyapı|\bpark(ı|ı|lar)?\b|otogar|toplu taşıma|\bmetro'),
           ('ekonomi-adana', r'pamuk|narenciye|mandalina|portakal|çiftçi|üretici|hasat|tarım|\bosb\b|aosb|organize sanayi|fabrika|ihracat|yatırım'),
           ('spor-adana', r'adanaspor|demirspor|futbol|\bmaç|\bgol\b|turnuva|basketbol|voleybol|\blig\b')],
 'tekno': [('apple', r'iphone|ipad|macbook|\bmac\b|ios \d|apple|airpods|vision pro|watchos|苹果|蘋果'), ('samsung', r'samsung|galaxy|one ?ui|exynos|三星'), ('android', r'\bandroid\b|\bpixel\s*(?:\d|phone)|\b(?:hyperos|miui|one ?ui|coloros|oxygenos)\b|安卓'),
          ('google', r'\bgoogle\b|\bgemini\b|chrome|youtube|deepmind|waymo'), ('microsoft', r'microsoft|windows|copilot|xbox|azure|surface'), ('yz', r'yapay zek|chatgpt|openai|claude|anthropic|\bgemini\b|grok|deepseek|llm|\bai\b|artificial intelligence|midjourney|sora|copilot|mistral|perplexity'),
          ('bilgisayar', r'bilgisayar|laptop|macbook|notebook|\bpc\b|masaüstü|monitör|电脑|電腦|键盘|鍵盤'), ('cip', r'işlemci|yarı iletken|\bçip|chip|nvidia|\bamd\b|intel\b|qualcomm|tsmc|gpu|rtx|ryzen|snapdragon|dimensity|ASML|光刻机|光刻機|芯片|晶片|半導體|半导体|显卡|顯卡|处理器|處理器|台积电|台積電|英伟达|輝達|锐龙|銳龍'),
          ('siber', r'siber|güvenlik açığ|hack|ransomware|veri ihlali|malware|phishing'), ('sosyal', r'instagram|whatsapp|tiktok|x\.com|twitter|facebook|threads|snapchat|telegram|reddit|bluesky|sosyal medya|youtube'), ('uygulama', r'\buygulama\w*|\bapps?\b|play store|app store|whatsapp|instagram|tiktok|spotify|telegram'),
          ('yazilim', r'yazılım|software|windows|macos|işletim sistemi'), ('oyun', r'\boyun\w*|playstation|xbox|nintendo|\bsteam\b|\bgta\b|\bgames?\b|\bgaming\b|epic games'), ('oto-tekno', r'otonom|sürücüsüz|tesla|togg|elektrikli (?:araç|otomobil)|autopilot|self-driving|android auto|carplay'),
          ('robotik', r'robot|insansı|humanoid|drone|boston dynamics|optimus'), ('giyilebilir', r'akıllı saat|giyilebilir|apple watch|galaxy watch|pixel watch|galaxy buds|pixel buds|akıllı bileklik|smartwatch|wearable|airpods|kulaklık|smart ring'), ('ev', r'elektrikli araç|elektrikli otomobil|\bevs\b|\bev (charging|charger|battery|sales|maker|market|startup|range|tax|subsid)|electric vehicle')],
 'siyaset': [('tr-siyaset', r'erdoğan|chp\b|akp\b|mhp\b|dem parti|tbmm|meclis|özgür özel|bahçeli|belediye başkan|ekrem imamoğlu|türkiye siyaset|turkish politics'), ('abd', r'\babd\b|amerika|trump|biden|harris|kongre|senato|beyaz saray|washington|\bu\.?s\.?\b|congress|white house'), ('avrupa', r'avrupa|\bab\b|brüksel|almanya|fransa|macron|scholz|merz|ingiltere|starmer|european|\beu\b|brussels|germany|france|britain'),
          ('cin', r'\bçin\b|şi cinping|pekin|tayvan|china|beijing|taiwan|xi jinping'), ('rusya', r'rusya|putin|kremlin|moskova|ukrayna|zelen|russia|moscow|ukraine'), ('orta-dogu', r'orta doğu|suriye|\birak\b|\birak[\x27’]|\biran(?!\w)|\biran(lı|ian)|\biran[\x27’]|lübnan|yemen|körfez|suudi|katar|middle east|syria|iraq|lebanon|yemen|saudi|gulf'),
          ('israil-filistin', r'israil|filistin|gazze|hamas|hizbullah|netanyahu|batı şeria|israel|palestin|gaza|hezbollah|west bank'), ('nato', r'\bnato\b'), ('bm', r'birleşmiş milletler|\bbm\b|güvenlik konseyi|united nations|security council|\bun\b'), ('secim', r'seçim|oy\b|sandık|anket|referandum|election|poll\b|ballot|referendum|vote'),
          ('kriz', r'kriz|gerilim|büyükelçi|sınır|ateşkes|müzakere|crisis|tension|ambassador|ceasefire|negotiat'), ('yaptirim', r'yaptırım|ambargo|sanction|embargo|tariff|gümrük'), ('savunma', r'savunma|silah|füze|f-?35|f-?16|tank|donanma|hava kuvvetleri|baykar|aselsan|defen[cs]e|missile|fighter jet|navy|weapon|military')],
 'spor': [('futbol', r'futbol|süper lig|şampiyonlar ligi|avrupa ligi|premier league|la liga|serie a|bundesliga|football|soccer|champions league|galatasaray|fenerbahçe|beşiktaş|trabzonspor|teknik direktör|hakem|maç\b|gol\b'), ('basketbol', r'basketbol|nba|euroleague|basketball|a milli basketbol|tbf'), ('tenis', r'tenis|tennis|wimbledon|roland garros|us open|australian open|\batp\b|\bwta\b'), ('f1', r'formula ?1|\bf1\b|grand prix|verstappen|hamilton|leclerc'),
         ('motor', r'motogp|motorsport|ralli|\bwrc\b|superbike|nascar|indycar|sofuoğlu|tuncer'), ('voleybol', r'voleybol|volleyball|filenin sultanları|vakıfbank|eczacıbaşı|tvf'), ('olimpiyat', r'olimpiyat|olympic|paralimpik|paralympic'), ('dovus', r'ufc|boks|boxing|güreş|wrestling|mma|judo|karate|taekwondo'),
         ('espor', r'espor|e-spor|esports?|league of legends|valorant|counter-strike|dota'), ('transfer', r'transfer|bonservis|sözleşme imzaladı|kiralık|loan deal|signs? (a )?(contract|deal)|here we go'), ('kulup', r'galatasaray|fenerbahçe|beşiktaş|trabzonspor|başakşehir|real madrid|barcelona|manchester|liverpool|bayern|juventus|psg|arsenal|chelsea'), ('milli', r'milli takım|a milli|national team|türkiye milli')],
 'ekonomi': [('doviz', r'dolar|euro\b(?!\s?(20\d\d|cup|kupa|league|lig|elemeler))|kur\b|döviz|dollar|currency|forex'), ('altin', r'altın(?!\s?(madalya|top\b|gol|eldiven|krampon|küre|kelebek|portakal))|gram altın|\bons\b|\bgold\b(?!\s?medal)'), ('borsa', r'borsa|bist|hisse|wall street|nasdaq|stocks?\b|s&p|dow jones'), ('enflasyon', r'enflasyon|tüfe|üfe|inflation|cpi\b'), ('faiz', r'faiz|merkez bankası|tcmb|\bfed\b|ecb|interest rate|central bank'), ('kripto', r'bitcoin|kripto|ethereum|crypto|btc\b|stablecoin'),
             ('enerji', r'petrol|akaryakıt|benzin|motorin|doğalgaz|elektrik zammı|brent|oil|gas price|opec|energy'), ('istihdam', r'asgari ücret|maaş|işsizlik|emekli|zam\b|istihdam|unemployment|wages|jobs report'), ('sirket', r'bilanço|kâr|zarar|şirket|ihale|satın alma|birleşme|earnings|merger|acquisition|revenue|ipo\b'), ('ticaret', r'ihracat|ithalat|ticaret|gümrük|tariff|trade war|export|import'), ('konut', r'konut|kira|tapu|mortgage|housing|rent')],
 'bilim': [('uzay', r'nasa|uzay|gezegen|astronom|teleskop|asteroid|mars\b|ay\b|spacex|esa\b|space|planet|(?<!samsung )galax(y|ies)(?!\s?([szamf]\d|z (fold|flip)|tab|buds|watch|fold|flip|ring|book|ai\b|xr\b|unpacked|store|phone|series|ultra|edge|\d))|exoplanet|rocket|artemis|iss\b'), ('saglik', r'sağlık|kanser|aşı|ilaç|tedavi|virüs|salgın|health|cancer|vaccine|drug|disease|clinical|medicine|who\b'), ('iklim', r'iklim|küresel ısınma|sera gazı|buzul|kuraklık|climate|warming|emission|glacier|drought'), ('fizik', r'fizik|kuantum|parçacık|cern|physics|quantum|particle'), ('biyoloji', r'biyoloji|genetik|\bdna\b|fosil|evrim|hayvan|bitki|biology|genetic|fossil|species|evolution'), ('yz-arastirma', r'yapay zek|makine öğren|nöral|machine learning|neural|deep learning|arxiv|llm')],
 'siber': [('acik', r'güvenlik açığ|cve-\d|zero-?day|vulnerab|exploit|patch|yama'), ('fidye', r'fidye|ransomware'), ('veri-ihlali', r'veri ihlali|sızıntı|sızdı|data breach|leak'), ('oltalama', r'oltalama|phishing|dolandırıcı|scam|kimlik avı|smishing'), ('devlet-aktoru', r'apt\d|devlet destekli|state-sponsored|nation-state|lazarus|sandworm|çin bağlantılı|rus bağlantılı'), ('zararli', r'malware|zararlı|trojan|botnet|backdoor|stealer|spyware|casus yazılım')],
 'oto': [('elektrikli', r'elektrikli|\bevs\b|\bev (charging|charger|battery|sales|maker|market|startup|range|tax|subsid)|şarj|batarya|tesla|byd|togg|electric'), ('marka', r'bmw|mercedes|\baudi\b|volkswagen|porsche|ferrari|\bford\b|fiat|renault|hyundai|toyota|honda|volvo|skoda|lamborghini|mclaren|nissan'), ('otonom', r'otonom|sürücüsüz|autopilot|fsd|self-driving|robotaxi|waymo'), ('ulasim', r'havalimanı|hızlı tren|metro|köprü|otoyol|thy\b|pegasus|havayolu|airline|flight|railway|airport|ulaşım'), ('yeni-model', r'yeni model|tanıtıldı|unveil|launch|debut|concept|facelift'), ('motorsporu', r'formula ?1|\bf1\b|motogp|ralli')],
 'yz': [('sohbet', r'chatgpt|claude|\bgemini\b|grok|copilot|perplexity|deepseek|chatbot|sohbet robotu'), ('yz-sirket', r'openai|anthropic|google deepmind|deepmind|xai\b|meta ai|mistral|nvidia|microsoft'),
        ('model', r'\bgpt-?\d|model|llm|dil modeli|benchmark|reasoning'), ('gorsel-video', r'sora|midjourney|\bveo\b|görsel üret|video üret|image gen|video gen|deepfake|nano banana'),
        ('duzenleme', r'yasa|düzenleme|regulation|ai act|telif|copyright|lawsuit|dava|yasak|ban\b|privacy|gizlilik'), ('donanim-yz', r'nvidia|gpu|çip|chip|veri merkez|data center|tpu'),
        ('is-hayati', r'işsiz|işten çıkar|layoff|jobs?\b|istihdam|meslek|workers?'), ('ajan', r'\bagent|ajan|otonom asistan|browser agent')],
 'savunma': [('yerli', r"aselsan|roketsan|tusaş|havelsan|baykar|bayraktar|\bmkek?\b|\bfnss\b|otokar|nurol|\bstm\b|kızılelma|kizilelma|\bkaan\b|hürjet|hurjet|altay|\btcg\b|milgem|akıncı|\bsiha\b|hisar|siper|korkut|tayfun|atmaca|(?<!tonluk )çelik kubbe(?!.{0,40}(vinç|cami))|\bssb\b|savunma sanayii başkan|yerli|milli|türk savunma|turkish defen[cs]e|türkiye"),
              ('hava', r"savaş uçağı|kızılelma|kizilelma|\bkaan\b|hürjet|hurjet|\bf-?(16|35|47)\b|eurofighter|rafale|hava kuvvetleri|helikopter|fighter|aircraft|air force|\bb-21\b|tusaş"),
              ('deniz', r"\btcg\b|donanma|fırkateyn|korvet|denizaltı|savaş gemisi|milgem|anadolu gemisi|deniz kuvvetleri|navy|warship|frigate|corvette|submarine|naval"),
              ('kara', r"altay|tank|zırhlı|obüs|kara kuvvetleri|\barmy\b|armou?red|artillery|howitzer|himars"),
              ('fuze-hava-savunma', r"füze|balistik|hava savunma|(?<!tonluk )çelik kubbe(?!.{0,40}(vinç|cami))|hisar|siper|korkut|tayfun|missile|ballistic|air defen[cs]e|iron dome|patriot|thaad|s-400|hypersonic|hipersonik"),
              ('iha', r"\b[sİi]?iha\b|\bsiha|insansız|bayraktar|akıncı|kızılelma|kizilelma|anka|\buav\b|\bucav\b|\bdrones?\b|loyal wingman"),
              ('ihracat-anlasma', r"ihracat|ihraç|sözleşme|anlaşma|sipariş|satış|tedarik|ihale|teslim|export|contract|deal\b|order|procurement|deliver"),
              ('uluslararasi', r"lockheed|raytheon|\brtx (corp|corporation)|northrop|general dynamics|bae systems|rheinmetall|\bsaab\b|dassault|eurofighter|thales|mbda|anduril|pentagon|\bnato\b|\babd\b|amerika|\bu\.?s\.?\b|ukrayna|ukraine|rusya|russia|israil|israel|\bçin\b|china|avrupa|europe|yunanistan|greece|hindistan|india|pakistan|tayvan|taiwan|japonya|japan|kore|korea")],
 'oyun': [('konsol', r'playstation|ps5|ps6|xbox|nintendo|switch 2'), ('pc-oyun', r'\bsteam\b|\bpc\b|epic games|gpu|ekran kart'), ('mobil-oyun', r'mobil oyun|mobile game|ios oyun|android oyun'),
          ('gta', r'\bgta\b|grand theft auto|rockstar'), ('cikis', r'çıkış tarihi|release date|launch|ertelendi|delay|fragman|trailer|duyuruldu|announced'),
          ('ucretsiz', r'ücretsiz|bedava|free\b|game pass|ps plus|epic games store'), ('sektor', r'işten çıkar|layoff|stüdyo|studio|satın al|acquisition|ubisoft|microsoft gaming'), ('espor-oyun', r'espor|e-spor|esports?|turnuva')],
 'eglence': [('film-dizi', r'dizi|film|sinema|fragman|gişe|yönetmen|netflix|disney|hbo|prime video|trailer|box office|movie|series|streaming|oscar|emmy'), ('muzik', r'şarkıcı|albüm|konser|müzik|billboard|grammy|spotify|album|singer|concert|tour\b'), ('kultur', r'sergi|tiyatro|kitap|festival|müze|edebiyat|exhibition|theater|museum|book|festival'), ('internet', r'viral|fenomen|trend|tiktok|youtube|meme|influencer|streamer'), ('anime', r'anime|manga|crunchyroll')],
}
ALT_RX = {a: [(k, re.compile(v, re.I)) for k, v in L] for a, L in ALT.items()}
ALT_AD = {**T.TELEFON_AD, 'seyhan': 'Seyhan', 'cukurova': 'Çukurova', 'yuregir': 'Yüreğir', 'saricam': 'Sarıçam', 'ceyhan': 'Ceyhan', 'kozan': 'Kozan', 'imamoglu': 'İmamoğlu', 'karatas': 'Karataş', 'karaisali': 'Karaisalı', 'pozanti': 'Pozantı', 'yumurtalik': 'Yumurtalık', 'kuzey-ilceler': 'Kuzey ilçeler', 'asayis': 'Asayiş', 'belediye': 'Belediye ve kent', 'ekonomi-adana': 'Tarım ve ekonomi', 'spor-adana': 'Spor',
          'apple': 'Apple', 'samsung': 'Samsung', 'android': 'Android', 'google': 'Google', 'microsoft': 'Microsoft', 'yz': 'Yapay zekâ', 'bilgisayar': 'Bilgisayar', 'cip': 'Çip', 'siber': 'Siber', 'sosyal': 'Sosyal medya', 'uygulama': 'Uygulama', 'yazilim': 'Yazılım', 'oyun': 'Oyun', 'oto-tekno': 'Otomobil teknolojisi', 'robotik': 'Robotik', 'giyilebilir': 'Giyilebilir', 'ev': 'Elektrikli araç/batarya',
          'tr-siyaset': 'Türkiye siyaseti', 'abd': 'ABD', 'avrupa': 'Avrupa', 'cin': 'Çin', 'rusya': 'Rusya-Ukrayna', 'orta-dogu': 'Orta Doğu', 'israil-filistin': 'İsrail-Filistin', 'nato': 'NATO', 'bm': 'BM', 'secim': 'Seçimler', 'kriz': 'Diplomatik kriz', 'yaptirim': 'Yaptırım ve ticaret', 'savunma': 'Savunma',
          'futbol': 'Futbol', 'basketbol': 'Basketbol', 'tenis': 'Tenis', 'f1': 'Formula 1', 'motor': 'Motor sporları', 'voleybol': 'Voleybol', 'olimpiyat': 'Olimpiyat', 'dovus': 'Dövüş sporları', 'espor': 'E-spor', 'transfer': 'Transfer', 'kulup': 'Kulüp', 'milli': 'Milli takımlar',
          'doviz': 'Döviz', 'altin': 'Altın', 'borsa': 'Borsa', 'enflasyon': 'Enflasyon', 'faiz': 'Faiz ve merkez bankaları', 'kripto': 'Kripto', 'enerji': 'Enerji', 'istihdam': 'Maaş ve istihdam', 'sirket': 'Şirket haberleri', 'ticaret': 'Dış ticaret', 'konut': 'Konut',
          'uzay': 'Uzay', 'saglik': 'Sağlık', 'iklim': 'İklim', 'fizik': 'Fizik', 'biyoloji': 'Biyoloji', 'yz-arastirma': 'Yapay zekâ araştırmaları', 'acik': 'Güvenlik açığı', 'fidye': 'Fidye yazılımı', 'veri-ihlali': 'Veri ihlali', 'oltalama': 'Dolandırıcılık/oltalama', 'devlet-aktoru': 'Devlet destekli', 'zararli': 'Zararlı yazılım',
          'elektrikli': 'Elektrikli', 'marka': 'Markalar', 'otonom': 'Otonom sürüş', 'ulasim': 'Ulaşım', 'yeni-model': 'Yeni model', 'motorsporu': 'Motor sporu', 'film-dizi': 'Film ve dizi', 'muzik': 'Müzik', 'kultur': 'Kültür-sanat', 'internet': 'İnternet fenomenleri', 'anime': 'Anime',
          'sohbet': 'Sohbet botları', 'yz-sirket': 'Yapay zekâ şirketleri', 'model': 'Modeller', 'gorsel-video': 'Görsel ve video üretimi', 'duzenleme': 'Hukuk ve düzenleme', 'donanim-yz': 'Çip ve veri merkezi', 'is-hayati': 'İş hayatı', 'ajan': 'Yapay zekâ ajanları',
          'yerli': 'Yerli projeler', 'hava': 'Hava', 'deniz': 'Deniz', 'kara': 'Kara', 'fuze-hava-savunma': 'Füze ve hava savunma', 'iha': 'İHA/SİHA', 'ihracat-anlasma': 'İhracat ve anlaşmalar', 'uluslararasi': 'Uluslararası',
          'konsol': 'Konsol', 'pc-oyun': 'PC', 'mobil-oyun': 'Mobil oyun', 'gta': 'GTA 6', 'cikis': 'Çıkış ve duyuru', 'ucretsiz': 'Ücretsiz ve abonelik', 'sektor': 'Sektör', 'espor-oyun': 'E-spor'}
GUNDEM_ALT = [('turkiye', 'Türkiye'), ('dunya', 'Dünya'), ('siyaset', 'Siyaset'), ('diplomasi', 'Diplomasi'), ('savas', 'Savaş ve güvenlik'), ('ekonomi', 'Ekonomi'), ('toplum', 'Toplum'), ('hukuk', 'Hukuk'), ('afet', 'Afet'), ('saglik', 'Sağlık'), ('egitim', 'Eğitim')]
RE_DIPLO = re.compile(r"diplomasi|diplomat|büyükelçi|zirve|müzakere|görüşme|dışişleri|ateşkes|anlaşma imza|summit|ambassador|talks|negotiat|treaty|foreign minister", re.I)

# ------------------------------------------------------------------ Reels puan kuralları (v2)
CARPICI = M.CARPICI
ETKI = re.compile(r"özellik|feature|geliyor|geldi|rolling out|gizli|hidden|ipucu|nasıl|ücretsiz|free\b|bedava|kapat|silin|dikkat|uyarı|warning|dolandır|scam|phishing|oltalama|güvenlik açığı|vulnerab|sızdı|sızıntı|leak|fiyat|zam\b|indirim|vergi|maaş|emekli|asgari ücret|kira|faiz|yasak|yasa\b|karar|düzenleme|zorunlu|erişim|çöktü|outage|kesinti|deprem|sel\b|uyarısı|alarm|kota|ceza|ehliyet|sınav|okul|tatil|akaryakıt|benzin|elektrik|doğalgaz|ban\b|law\b|rule|tax|price|salary|recall|geri çağır|cuts|layoff|işten çıkar|ücret\w*|harç\w*|tarife\w*|komisyon\w*|\bmtv\b|kredi kartı|pasaport|ehliyet|ikramiye\w*|ödenek\w*|hibe\w*", re.I)
TURKIYE = re.compile(r"türkiye|türk\b|türkiye'|togg|btk|imei|\btl\b|istanbul|ankara|izmir|baykar|aselsan|turkcell|vodafone tr|türk telekom|erdoğan|tbmm|\bmeb\b|yks|tcmb|bist|galatasaray|fenerbahçe|beşiktaş|trabzonspor|milli takım|turkey|turkish|türkiye'nin", re.I)
HIKAYE = re.compile(r"neden|nasıl|iddia|sızdı|kaçtı|çöktü|yıkıldı|karşı karşıya|kapışma|çatışma|istifa|tutuklan|yasaklandı|iflas|dönüş|sürpriz|beklenmedik|ilk kez|rekor|krizi|skandal|perde arkası|gerçek yüzü|revealed|why|how|fired|resign|banned|collapse|scandal|comeback|surprise|rivalry|feud|crackdown|ousted|secret", re.I)
IDDIA = re.compile(r"iddia|söylentiler?|sızıntı|sızdı|rumor|leak|reportedly|allegedly|claims?\b|unconfirmed|doğrulanmadı|kulis", re.I)
# Viral/iddialı: tuhaf, tartışmalı, "nasıl olur" dedirten konu. Yalnız Reels puanında; masa.py (TechTurco paneli) ortak kalıplarına dokunmaz.
VIRAL = re.compile(r"tuhaf|garip|gizemli|esrarengiz|viral oldu|sosyal medyada|tepki çekti|tepki yağdı|olay yarattı|tartışma yarattı|gündem oldu|dava açtı|milyarder|yapay zek[aâ]|robot|deepfake|uzaylı|ufo\b|antik|arkeolog|keşfedildi|dünyada ilk|ilk kez|yıl sonra|şaşırtan|şaşırtıcı|rekor|yasakladı|yasaklandı|para cezası|hackl|ifşa|itiraf|şaşkına|bilim insanları|araştırma(ya)? göre|"
                   r"\bweird|bizarre|strange|odd\b|mysterious|mystery|went viral|goes viral|viral\b|backlash|outrage|sparks? (anger|debate|fury)|controvers|conspiracy|lawsuit|\bsues?\b|sued\b|fined\b|billionaire|\bai\b|artificial intelligence|chatbot|robot|deepfake|alien|\bufo|ancient|archaeolog|discovered|scientists|study (finds|shows)|researchers|world'?s first|first[- ]ever|record[- ]breaking|banned|bans\b|hacked|exposed|caught|secretly|admits?\b|leaked|"
                   r"seltsam|kurios|verboten|erstmals|rekord|étrange|insolite|interdit|record\b|extraño|insólito|prohib", re.I)
# Hizmet/SEO sayfaları: her gün aynı kalıpla yazılan liste ve ilanlar. Gerçek deprem/sel haberi bu kalıplara girmez (yalnız "liste", "il il", "ne zaman" sayfaları).
SERVIS = re.compile(r"hava durumu (tahmin|il il)|saatlik hava durumu|bugün hava durumu|hava durumu (bugün|yarın|\d+ günlük)|il il hava|(hafta sonu|yarın) hava nasıl|namaz vakit|nöbetçi eczane|altın fiyatları (bugün|canlı)|döviz kurları bugün|(son )?depremler listesi|deprem(ler)? (listesi|canlı)|okul(lar)?(ın)? (açılış tarihi|ne zaman açıl)|ara tatil(i)? ne zaman|"
                    r"mahkemesinden\s*/?\s*başkanlığından|\bilan(ı)? ?:|kura sonuçları|tercih sonuçları (açıklandı|ne zaman)|"
                    r"weather forecast for|lottery (numbers|results)|powerball numbers|mega millions numbers|wordle (hint|answer)|connections hints?|crossword (answers|clue)|strands hints?|"
                    r"(?:süper loto|say[ıiI]sal loto|ç[ıiI]lg[ıiI]n say[ıiI]sal|şans topu|on numara)\b|m[iİ]ll[iİ] p[iİ]yango.{0,35}(?:sonuç|çek[iİ]l[iİ]ş|numara|b[iİ]let|sorgula)|\bsorgulama ekran[ıiI]\b|sonuç(?:lar[ıiI])?\s+sorgulama\b", re.I)
HASSAS = re.compile(r"ölü|öldü|hayatını kaybet|cenaze|katliam|saldırı|bombalı|savaş|terör|tecavüz|taciz|istismar|intihar|killed|dead|massacre|attack|war\b|terror|rape|abuse|suicide", re.I)
RUTIN = M.RUTIN
ZAYIF = M.ZAYIF
# Büyük maç (derbi, Avrupa kupası, milli maç, final) ve skandal: rutin maç/transfer kuralları bunlara uygulanmaz.
BUYUK_MAC = re.compile(r"\b(derbi\w*|derby|el clasico|el clásico|şampiyonlar ligi|champions league|avrupa ligi|europa league|konferans ligi|conference league|\buefa\b|avrupa kupa\w*|"
                       r"milli (takım|maç)\w*|a milli|ay-yıldızlı\w*|national team|dünya kupası|world cup|\beuro 20\d\d|avrupa şampiyonası|\bfinal(i|de|e|inde)?\b|kupa finali|süper kupa)", re.I)
SKANDAL = re.compile(r"\b(skandal\w*|scandal\w*|olay (çıktı|yarattı)|kavga\w*|arbede\w*|saldırı\w*|şike\w*|bahis soruşturma\w*|soruşturma\w*|tepki\w*|istifa\w*|kırmızı kart\w*|hakem (hatası|skandalı|tepkisi)\w*|var (kararı|tartışma)\w*|tarihi (fark|yenilgi|galibiyet|zafer|skor)\w*|fined|banned|ban\b|protest\w*)", re.I)   # 'rekor' yok: maç özeti künyelerinde rutin ("Aslan rekor kırdı")
# Reels'e HİÇ girmeyenler (yalnız bunlar). Haber türü değil, içerik niteliği: spam/alışveriş/yayın rehberi ve özel kişilerin acısı.
ELE = [
 ('servis/SEO sayfasi', SERVIS),
 ('alisveris/indirim', re.compile(r"\b(deals?|coupon|promo code|black friday|prime day|\bsave \$?\d|\d+% off|indirim kodu|kupon|fırsat ürünleri)\b", re.I)),
 ('yayin rehberi', re.compile(r"canlı izle|nereden izlenir|hangi kanalda|şifresiz|how to watch|live stream|watch .{3,40} (for )?\W?(free|online)|ways? to watch|maç kadrosu|muhtemel 11|"
                             r"\b(ücretsiz|bedava) ve canlı\b|\bcanlı ve (ücretsiz|bedava)\b|\b(ücretsiz|bedava) izle\w*|\b(ücretsiz|canlı) yayınlan\w*|nerede yayınlan\w*|hangi kanal\w*|\btv'?(de|da) (ücretsiz|canlı)\b|\bstream(ing)? (for )?free\b|\bfree to (stream|watch)\b|where to stream|how to stream|\bstream .{3,50}\bfor free\b", re.I)),
 ('burc/kumar', re.compile(r"burç yorum|günlük burç|horoscope|bahis|casino|jackpot|iddaa tahmin|kesin kupon", re.I)),
 ('ozel kisi trajedisi', re.compile(r"tecavüz|cinsel istismar|taciz|çocuk istismarı|intihar etti|kadın cinayeti|cinayete kurban|cesedi bulundu|rape\b|child abuse|murdered (his|her) (wife|girlfriend|child)", re.I)),
 ('sponsorlu', re.compile(r"\bsponsored\b|işbirliğiyle|advertorial|ücretli içerik", re.I)),
 # 2026-11-18: Reels'e hiç uygun olmayan sayfa türleri (gerçek haber değil, rehber/ilan/canlı akış)
 ('resmi ilan', re.compile(r"mahkemesi(nden|ne)? (ilan|/)|icra (müdürlüğü|dairesi)(nden)? ilan|ihale ilanı|satış ilanı|satış icra dairesi|icra dairesi$|\bilan(ı)? (olunur|edilir)\b|t\.c\. .{0,40}(müdürlüğü|başkanlığı)ndan\b|\bverg[iİ] da[iİ]res[iİ] müdürlüğü\b(?!.{0,45}\b(?:bask[ıiI]n|yolsuzluk|soruşturma|gözalt[ıiI]|tutuklan|yang[ıiI]n|patlama|protesto|grev|rüşvet|operasyon)\b)|\b\d+\.\s*(?:asl[iİ]ye|sulh|ağ[ıiI]r)\s+(?:hukuk|ceza)\s+mahkemes[iİ]\s*$", re.I)),
 ('soru/SEO sayfasi', re.compile(r"nasıl (yapılır|iptal edilir|alınır|başvurulur|öğrenilir|sorgulanır|izlenir|açılır|kullanılır|indirilir|yüklenir)|ne zaman (yatacak|yatırılacak|açıklanacak|ödenecek|başlıyor|çıkacak)\??|ne kadar (?:\w+\s+){0,2}(?:olacak|oldu|yap[ıiI]lacak|gelecek|artacak|ver[iİ]lecek|ödenecek|kesilecek|kalacak|al[ıiI]nacak)\??|kaç (tl|lira)( olacak| oldu)?\??|saat kaçta|hangi gün|\bk[iİ]md[iİ]r\b(?:[,?! ]|$)|\bkaç yaş[ıiI]nda(?:yd[ıiI])?\b|\bnerel[iİ]\??\b|\bk[iİ]m k[iİ]md[iİ]r\b|\bb[iİ]yograf[iİ]s[iİ]\b|nerede oynanacak|how to (play|watch|get|download|fix|cancel)|what time (does|is)|release time|where to (buy|watch|preorder)|everything we know|all we know so far|kaç kaç bitti|kim yendi\??|maç sonucu|(yayınlandı|çıktı|başladı) mı\??|neden yok\??|yeni bölüm (ne zaman|fragman)|çöktü mü\b|neden aç[ıiI]lm[ıiI]yor\b|er[iİ]ş[iİ]m sorunu nas[ıiI]l çözülür", re.I)),
 # 2026-11-21 (tasarım-7 Reels kararı): rutin maç özeti/sonucu, tanıtım-fiyat sayfası, yerel kurs/deneme sınavı duyurusu girmez.
 # İstisna kalıbın başındaki (?!...) içinde: derbi, Avrupa kupası, milli maç, final ve skandal elenmez.
 ('rutin mac ozeti/sonucu', re.compile(r"^(?!.*" + BUYUK_MAC.pattern + r"|.*" + SKANDAL.pattern + r")"
                                      r".*(maç(ın)? özeti|geniş özet|\bhighlights\b|\bmaç sonucu\b|\bmaçı? (sona erdi|tamamlandı)\b|"
                                      r"\b\d{1,2}\s?[-–]\s?\d{1,2}\b.{0,50}\b(yendi|kazandı|mağlup|yenildi|berabere|geçti|devirdi|galip|beat|beats|defeat\w*|wins?|won|draw|drew|sinks?|edges?)\b|"
                                      r"\b(yendi|mağlup etti|yenildi|berabere kaldı|kazandı|beat|beats|defeated|won|drew)\b.{0,50}\b\d{1,2}\s?[-–]\s?\d{1,2}\b|"
                                      r"\b[A-ZÇĞİÖŞÜ][\wçğıöşüÇĞİÖŞÜ.']+\s\d{1,2}\s?[-–]\s?\d{1,2}\s[A-ZÇĞİÖŞÜ])", re.I | re.S)),
 ('urun tanitim/fiyat sayfasi', re.compile(r"^(?!.*" + SKANDAL.pattern + r"|.*\b(rekor\w*|record|en pahalı|most expensive|zam\w*|uçtu|el yakan|cep yakan|dudak uçuklat\w*|tepki\w*|backlash|outrage)\b)"
                                          r".*(özellikleri,? ve fiyatı|fiyatı ve özellikleri|özellikleri,? fiyatı|fiyatı belli oldu|(türkiye|tr) fiyatı (belli oldu|açıklandı)|"
                                          r"tanıtıldı[:!,]?\s*(işte )?(özellikleri|fiyatı|teknik)|(satışa|piyasaya) (sunuldu|çıktı)[:!,]?\s*(işte )?(fiyatı|özellikleri)|teknik özellikleri|"
                                          r"\bprice,? (and )?(specs|specifications|availability|release date)\b|\bspecs,? (and )?price\b|\bfull specs?\b|\bspecs and features\b|launch(es|ed)? with .{0,40}\bprice\b)", re.I | re.S)),
 ('yerel duyuru/kurs', re.compile(r"deneme sınav\w*|\bkurs(u|lar\w*|una|a)?\b.{0,40}\b(başladı|açıldı|kayıt\w*|başvuru\w*)|\b(ücretsiz|yeni) kurs\w*|\bkurs kayıt\w*|halk eğitim\w*|meslek edindirme|etüt merkez\w*|\beğitim desteği\b.{0,30}\bücretsiz|\bücretsiz\b.{0,30}\beğitim desteği", re.I)),
 ('mac skoru', re.compile(r"^(?!.*" + BUYUK_MAC.pattern + r"|.*" + SKANDAL.pattern + r").*(?:\bmaç sonucu\b|\bmaç(ın)? özeti\b|\b\d{1,3}\s?[-–]\s?\d{1,3}\s*(?:mağlup etti|yendi|yenildi|berabere kaldı))", re.I | re.S)),
 ('canlı blog', re.compile(r"^[^\wÇĞİÖŞÜçğıöşü]*(?:live|canl[ıiI]|watch|izle)\s*[:|\-–—]|live updates|liveblog|live blog|canlı (anlatım|blog)|son dakika gelişmeleri|minute[- ]by[- ]minute", re.I)),
]
ELE_ALAN = {'rutin mac ozeti/sonucu': {'spor'}, 'urun tanitim/fiyat sayfasi': {'tekno', 'oto', 'oyun', 'yz'}}
# Puan CEZASI (eleme değil): yalnız gerçekten düşük potansiyelli kalıplar. Siyaset bu listede değildir.
# 2026-11-21: spor için yalnız iki dar ceza var (sıradan transfer söylentisi, maç önü/hazırlık); derbi, büyük maç ve skandal CEZA_ISTISNA ile muaftır.
CEZA = [
 ('rutin sürüm/yama notu', RUTIN, 8, ('tekno', 'siber')),
 ('kurumsal finans dili', re.compile(r"\b(earnings|quarterly|funding round|raises \$|series [abc]\b|valuation|market cap|analyst|bilanço|piyasa değeri|hisse geri alım)\b", re.I), 10, ('tekno',)),
 ('ürün incelemesi/liste', re.compile(r"\breview:|incelemesi|\binceleme\b|\bbest .{0,30} (of|for)\b|en iyi \d+|haftanın|weekly roundup|podcast|newsletter", re.I), 8, ('tekno', 'oto', 'eglence')),
 ('sıradan hava/ulaşım duyurusu', re.compile(r"(sağanak|kuvvetli yağış|yağış|kar yağışı|kar|fırtına|rüzgar|don|sis) (uyarısı|alarmı|geliyor)|sarı kod|turuncu kod|meteoroloji(den)? uyar|hava durumu|sefer(ler)?(i)? iptal|seferleri durdur|vapur seferleri|uçuşlar(ı)? iptal|yollar kapandı|okullar tatil mi", re.I), 30, ('gundem', 'tekno', 'oto')),
 ('küçük deprem', re.compile(r"\b[1-4][.,]\d+ büyüklüğünde|magnitude[- ][1-4]\.\d|\bm[1-4]\.\d\b", re.I), 30, ('gundem',)),
 ('rutin adli süreç', re.compile(r"tutuklama talebiyle|hakimliğe sevk|adliyeye sevk|gözaltına alındı|gözaltı kararı|iddianame kabul|duruşma ertelendi|ifade verdi|kayyum atandı|kayyum atanan", re.I), 18, ('gundem', 'ekonomi')),
 ('magazin/dizi tanıtımı', re.compile(r"başrolde|kadrosuna katıldı|dizisi (geri dönüyor|başlıyor)|kırmızı halı|stil(i)?yle|kombin|premiere look|red carpet|casting", re.I), 14, ('gundem', 'eglence')),
 ('yalnızca yerel olay', re.compile(r"\b(mahallesinde|köyünde|ilçesinde|sokakta)\b.*\b(yaralandı|çarpıştı|kavga)\b|işçi servisi|servis aracı kaza", re.I), 10, ('gundem',)),
 ('sıradan transfer söylentisi', re.compile(r"\btransfer\w*\b.{0,50}\b(iddia\w*|söylenti\w*|gündem\w*|ilgileniyor|masada|radar\w*|listesi\w*|teklif\w*|görüşme\w*|bombası|sıcak gelişme)|"
                                           r"\b(ilgileniyor|gözünü dikti|radarına (aldı|girdi)|listesine (aldı|ekledi)|kancayı taktı|peşine düştü|transfer bombası|transferinde sıcak gelişme)\b|"
                                           r"\b(linked with|eyeing|monitoring|keen on|interested in signing|transfer (target|rumou?rs?|talks)|in talks to sign|set to sign|close to signing)\b", re.I), 15, ('spor',)),
 ('maç önü/hazırlık haberi', re.compile(r"maç hazırlık\w*|hazırlıklar\w* (sürdürdü|tamamladı|başladı)|\bantrenman\w*|kamp kadrosu|maçın hakemi|hakemleri açıklandı|ilk 11'?(i|leri)? belli oldu|kadro(su)? (açıklandı|belli oldu)|"
                                       r"\bmaç öncesi\b|\bpreview\b|predicted line-?ups?|team news|injury update", re.I), 15, ('spor',)),
 ('magazin dedikodusu', re.compile(r"aşk (yaşıyor|iddia\w*|bombası)|yeni sevgili\w*|sevgilisiyle|\bayrıldı(lar)?\b.{0,20}(ünlü|şarkıcı|oyuncu)|boşan(dı|ıyor|ma davası)\w*|dudak uçuklatan|tatilde görüntülen\w*|bikinili|paparazzi|imaj değişikliği|"
                                  r"estetik(li)? (operasyon|yaptırdı)|\bdating\b|split from|engaged to|baby bump|spotted with|\bburç\w*\b.{0,30}\b(özellikleri|uyumu)", re.I), 14, ('gundem', 'eglence')),
 ('rutin asayiş operasyonu', re.compile(r"\boperasyon\w*\b.{0,60}\b(gözaltı\w*|tutuklan\w*|yakalan\w*)|\bşüpheli\w*\b.{0,30}\b(yakalan\w*|tutuklan\w*|gözaltına)|\b\d+ (kişi|şüpheli|zanlı)\b.{0,30}\b(yakalan\w*|tutuklan\w*|gözaltına)", re.I), 12, ('gundem', 'tekno', 'siber')),
 # 2026-11-21: tekil trafik/kaza/asayiş haberi (bir sürücüye ceza, bir işçi göçük altında) gündem kotasını doldurmasın
 ('tekil trafik/kaza/asayiş', re.compile(r"\b(trafik|şerit|makas|drift|alkollü|ehliyetsiz|hız sınırı|yol verme|sürücü\w*|şoför\w*)\b.{0,70}\bceza\w*|\bceza\w*\b.{0,40}\b(sürücü\w*|şoför\w*)\b|"
                                         r"\bkaza(da|sında|yı|yla|ya)?\b.{0,40}\b(yaralandı|öldü|hayatını kaybetti|ceza\w*)|\bkaza yap(an|tı)\b|göçük altında|toprak kayması\w*.{0,20}\bişçi|"
                                         r"\b(kavga\w*|bıçakl\w*|silahl\w*|darp\w*)\b.{0,50}\b(yaralandı|gözaltı\w*|ceza\w*|tutuklan\w*)", re.I), 20, ('gundem', 'tekno')),
 ('magazin itirafi/polemik', re.compile(r"\b(itiraf[ıiI]|kapıcı muamelesi|dizi seti|oyuncusundan|şarkıcıdan|ünlü oyuncunun|set arkası|yıllar sonra itiraf)\b", re.I), 18, ('gundem', 'eglence')),
 ('rutin siyasi demeç/polemik', re.compile(r"^(?!.*\b(zam\w*|vergi\w*|indirim\w*|yasak\w*|yasa\w*|karar\w*|dava\w*|ceza\w*|maaş\w*|emekli\w*|kira\w*|asgari ücret|kredi\w*|faiz\w*|enflasyon\w*|siber|hack\w*|güvenlik açığ)\b).*(\b(çıkışı|eleştirisi|tepkisi|veda ziyareti|ziyareti)\b|basınından .{0,30}itiraf)", re.I | re.S), 16, ('gundem',)),
 ('yalnız ABD pazarı', re.compile(r"\b(us-only|only in the us|yalnızca abd|sadece abd|verizon|t-mobile|at&t|walmart|costco|best buy)\b", re.I), 8, ('tekno',)),
]
CEZA_ISTISNA = {'sıradan transfer söylentisi': re.compile(r"\b(rekor\w*|record|tarihi|en pahalı|most expensive|bedava|free transfer)\b|" + BUYUK_MAC.pattern, re.I),
                'maç önü/hazırlık haberi': re.compile(BUYUK_MAC.pattern + '|' + SKANDAL.pattern, re.I),
                'magazin dedikodusu': re.compile(r"\b(dava\w*|soruşturma\w*|tutuklan\w*|gözaltı\w*|lawsuit|sued|arrested)\b", re.I)}
# Ağırlıklar (toplam 100). Viral ve özgünlük (Türkçede henüz anlatılmamış yabancı konu) öne; Türkçe kaynak sayısı geri planda.
# 2026-11-21: 'iddiali' (14) eklendi; özgünlük, görsel, ilk 3 sn, güncellik, haber değeri, doğrulama ve hikâyeden alındı. Türkçe uygunluk ve hayata etki korunur
# (okangulesofficial verisi: cüzdan/gündem/Türkiye konuları kazandırıyor, yabancı şirket haberleri 1-2 B'de kalıyor).
KRITER = [('guncellik', 8, 'Güncellik'), ('haber', 8, 'Haber değeri'), ('etki', 10, 'Hayata etki'), ('ozgun', 5, 'Özgünlük'), ('saskin', 8, 'Şaşırtıcılık'), ('hikaye', 9, 'Hikâye potansiyeli'),
           ('gorsel', 4, 'Görsel malzeme'), ('dogrulama', 8, 'Çok kaynakta doğrulanma'), ('turk', 10, 'Türkçe izleyiciye uygunluk'), ('ilk3', 4, 'İlk 3 saniyede anlatılabilirlik'), ('viral', 12, 'Viral potansiyel'),
           ('iddiali', 14, 'İddialı konu')]

_CUMLE_WIRE = re.compile(
    r"^(?:(?:son dak[iİ]ka|flaş|flas|haber merkez[iİ]|özel haber|ihlas haber ajans[ıiI]|anadolu ajans[ıiI]|aa|iha|İha|dha|anka|reuters|afp|ap)\s*[:|\-–—]+\s*|"
    r"[A-ZÇĞİÖŞÜ]{3,}\s*\((?:aa|iha|İha|dha|anka)\)\s*[-–—]\s*)",
    re.I,
)
_CUMLE_KISALT = re.compile(r"\b(?:dr|prof|mr|mrs|ms|st|vs|vb|vd|bkz|no|av|gen|alb|yrd|doç|t\.c|u\.s)$", re.I)

def cumle(s):
    s = re.sub(r'\s+', ' ', s or '').strip()
    ham_len = len(s)
    for _ in range(2):
        s = _CUMLE_WIRE.sub('', s).strip()
    for m in re.finditer(r'([.!?])(?:\s+([A-ZÇĞİÖŞÜ0-9"\'“«(])|\s*$)', s):
        pos = m.start()
        if not (25 <= pos <= 220):
            continue
        onc = s[:pos]
        if m.group(1) == '.' and re.search(r'\b\d{1,2}$', onc) and m.group(2):
            continue
        if m.group(1) == '.' and _CUMLE_KISALT.search(onc) and m.group(2):
            continue
        return s[:pos + 1]
    if len(s) > 200:
        return s[:200].rsplit(' ', 1)[0].rstrip(' ,;:-–')
    if (ham_len >= 195 or len(s) >= 180) and s and s[-1] not in '.!?"\'”’)':
        return s.rsplit(' ', 1)[0].rstrip(' ,;:-–') if ' ' in s else s
    return s

# ------------------------------------------------------------------ gösterim temizliği
# "SON DAKİKA!", "SON DAKİKA |", "Son dakika haberi:" önekleri. Ardında ayraç şarttır: "Son dakika golü", "Son dakikada" başlığın parçasıdır.
_BAS_ONEK = re.compile(
    r"""^[^\w"'“‘(]*(?:son\s+dak[iİı]ka(?:(?:\s+[^\W\d_]{2,15})?\s+haberler[iİı]|\s+haber[iİı]?)?|fla[sş](?:\s+haber)?(?=\s*[!:|]))"""
    r"""(?:\s*(?:[!:|…]+|\.{2,})|\s+[-–—]+(?=\s)|(?-i:\s+[Il](?=\s+[\dA-ZÇĞİÖŞÜ"“'‘])))[\s!:|….\-–—]*""", re.I)
_BAS_SONEK = re.compile(r"\s*(?:[|›»]|\s[-–—])\s*son\s+dak[iİı]ka(?:(?:\s+[^\W\d_]{2,20}){0,2}\s+haber(?:ler[iİı]|[iİı])\b[^|›»]*|\s*!?\s*)$", re.I)
_BAS_YEREL = re.compile(r"\s*(?:[|›»]|\s[-–—])\s*yerel\s+haberler\s*$", re.I)
_BAS_BOLGE = re.compile(r"^[^-–—|:]{2,30}?\s+haberler[iİı]\s*[-–—|]\s+", re.I)

# "... - Yozgat Haber - Yozgat Haberleri", "... - TREND", "... - CNBC-e": yayıncı/bölüm kuyruğu
_BAS_KUNYE = re.compile(r"(?:\s+[-–|]\s+(?:[^-–|]{0,28}\b(?:haber|haberler[iİı]?|gazetesi)\b[^-–|]{0,20}|trend|cnbc-e|mynet[^-–|]{0,15}))+$", re.I)

def baslik_temiz(t):
    """Gösterim başlığı: son dakika öneki ve site künyesi atılır; sözcük eklenmez, harfler küçültülmez. Geriye anlamlı başlık kalmazsa özgün başlık döner."""
    t = re.sub(r'\s+', ' ', t or '').strip()
    s = re.sub(r'^Haberi Yapay Zeka ile Özetinden Okuyun\s*[-–:]*\s*', '', t, flags=re.I)
    for _ in range(2): s = _BAS_ONEK.sub('', s)
    onek = s != t
    if _BAS_YEREL.search(s): s = _BAS_BOLGE.sub('', _BAS_YEREL.sub('', s))
    s = _BAS_SONEK.sub('', s).strip()
    kisa = _BAS_KUNYE.sub('', s).strip()
    if len(kisa) >= 25: s = kisa
    if s == t or len(s) < 12 or len(s.split()) < 2: return t
    if onek and s[0].islower() and not any(ch.isupper() for ch in s[1:3]): s = _tr_ilk_buyuk(s)     # iPhone, eSIM olduğu gibi kalır
    return s

def metin_temiz(s):
    """HTML etiketi ve (çift kaçışlı olanlar dahil) entity, video kısa kodu, 'devamı için tıklayınız' kuyruğu."""
    s = s or ''
    for _ in range(2): s = html.unescape(s)
    s = re.sub(r'<!--.*?(?:-->|$)|</?[A-Za-z][^<>]*(?:>|$)', ' ', s, flags=re.S)
    s = re.sub(r'\{\w+\|[^{}]*(?:\}|$)', ' ', s)
    s = re.sub(r'\s*\bThe post\b.*\bappeared first on\b.*$', '', s, flags=re.S)
    s = re.sub(r'\s*\b(?:devamı için tıklayınız|haberin devamı için tıklayınız|devamını okumak için tıklayınız)\b\.?', '', s, flags=re.I)
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r'(?<=\w) (?=[,;.](?:\s|$))', '', s)                    # "OpenAI , kullanıcının"
    s = re.sub(r'(?<=\w) (?=[’](?:n?[ıiuü]n|y?[ae]|d[ae]n?|t[ae]n?|y?[ıiuü])\b)', '', s)   # "dots ’un"
    return s.strip()

def ozet_temiz(s, baslik='', kaynak=''):
    """Akış özeti: metin_temiz + bazı akışların özete yapıştırdığı 'başlık [tarih] kaynak adı' künyesi."""
    s = metin_temiz(s)
    b = re.sub(r'\s+', ' ', baslik or '').strip()
    k = (kaynak or '').strip()
    if b and s[:len(b)].lower() == b.lower():
        kalan = s[len(b):].lstrip(' -–—|:')
        tarih = re.match(r'\d{1,2}[./]\d{1,2}[./]\d{4}(?:\s+\d{1,2}:\d{2})?\s*', kalan)
        if tarih: kalan = kalan[tarih.end():]
        kunye = bool(k) and kalan.lower().startswith(k.lower()) and (len(kalan) == len(k) or kalan[len(k):].lstrip(' .-–—|:')[:1].isupper())
        if kunye: kalan = kalan[len(k):].lstrip(' .-–—|:')
        if tarih or kunye:
            s = re.sub(r'\s*\bThe post\s+' + re.escape(b[:20]) + r'.*$', '', kalan, flags=re.S).strip()
    return _BAS_ONEK.sub('', s).strip()

def kisa_ozet(s, n):
    """Gösterim özeti. Akıştan (200 karakterde) ya da burada kesilen özet yarım sözcükle bitmez: son tam cümlede, yoksa son sözcükte '…' ile durur."""
    s = (s or '').strip()
    kesik = len(s) > n or len(s) >= 190
    s = s[:n].rstrip()
    if not kesik or re.search(r'(?:[.!?…]["”’)\]]*)$', s): return s
    son = None
    for m in re.finditer(r'(?<=[^\W\d_]{3})[.!?]["”’)]*(?=\s)', s): son = m.end()
    if son and son >= len(s) * .6: return s[:son]
    s = s[:n - 1]
    return (s.rsplit(' ', 1)[0] if ' ' in s else s).rstrip(' ,;:-–\'"“‘(') + '…'

# Arama motoru için yazılmış başlık/cümle: soru yığını, "ne zaman açıklanacak", sorgulama ve liste sayfası dili.
SEO_METIN = re.compile(r"ne zaman (?:açıklan\w*|yatacak|yatırılacak|ödenecek|belli olacak|başlayacak|yapılacak)|\b(?:m[ıiuü]) (?:oldu|olacak)\s*\?|merak (?:ediliyor|konusu)|merakla araştır\w*|"
                       r"arama motorlar\w*|sorgulama ekran\w*|depremler listesi|deprem haberler[iİ]|\btatil mi\b|hangi kanalda|tıklayın|haberin devamı|işte (?:detaylar|ayrıntılar|o liste)", re.I)
def anahtar_yigini(s):
    """Anahtar kelime yığını: virgüllerle dizilen cümlede aynı kök üç ve daha çok kez geçer."""
    if (s or '').count(',') < 2: return False
    say = Counter(M.kok(w) for w in M.sozcuk(s) if len(w) >= 4 and not w[0].isdigit())
    return any(n >= 3 for n in say.values())
def seo_derece(t):
    """Temsilci başlık seçimi: 0 düz başlık, 1 soru ya da çok uzun başlık, 2 soru/SEO yığını."""
    if t.count('?') >= 2 or SEO_METIN.search(t) or anahtar_yigini(t): return 2
    return 1 if '?' in t or len(t) > 150 else 0

# Sözcük sonunda çekimli fiil (bir parçanın/başlığın tam cümle olduğunun belirtisi). Ad tamlaması ekleriyle ("hayatı", "adı") karışmayan sonlar.
_CUMLE_SONU = re.compile(r"(?:[lr]d[ıiİuü]|[ae]nd[ıiİuü]|[ıiİuü]nd[ıiİuü]|[tpkşçfh]t[ıiİuü]|l[ae]d[ıiİuü]|[ae]m[ae]d[ıiİuü]|[yz]d[ıiİuü]|[ıiİuü]yor|[ae]c[ae]k|m[ıiİuü]ş)(?:l[ae]r)?[.!\"'”’)]*$", re.I)

# haber vermeyen kaynak cümlesi: ayrıntı ya da açılış olmaz
BOS_CUMLE = re.compile(r'\b(?:önemli|yeni|dikkat çeken) bir (?:gelişme|açıklama) (?:yaşandı|geldi)\b|\bdetaylar (?:belli oldu|netleşti)\b|\bişte (?:o )?(?:detaylar|ayrıntılar)\b', re.I)

def tam_cumle(s):
    """Noktayla/ünlemle biten, yarıda kesilmemiş, en az 5 sözcüklük, soru olmayan cümle."""
    s = (s or '').strip()
    return (len(s.split()) >= 5 and bool(re.search(r'[.!]["\'”’)]*$', s)) and '?' not in s
            and not re.search(r'(?:\.\.\.|…)\s*["\'”’)\]]*$|\[(?:\.\.\.|…)\]', s))

# ------------------------------------------------------------------ kümeleme
def kumele2(ogeler):
    """Haberleri olay kümelerine ayırır.
    Aynı dil: kelime benzerliği j>=.5, ya da j>=.3 ve ortak seyrek özel ad. Farklı dil: ortak varlık/sayı + zaman yakınlığı.
    Yeni haber kümenin ilk haberiyle karşılaştırılır (kayma olmasın)."""
    df = Counter(v for o in ogeler for v in o['var'])
    seyrek = {v for v, n in df.items() if n <= 25}
    ogeler.sort(key=lambda x: x['z'])
    kumeler, dizin = [], defaultdict(list)
    for o in ogeler:
        aday = Counter()
        for tk in o['tok'] | o['ent']:
            for c in dizin[tk][-40:]: aday[c] += 1
        en, enb = None, 0.0
        ov = o['var'] & seyrek
        # Eşitlikte en yeni küme önce: Counter sırası küme (set) dolaşımına bağlıydı, aynı veri her turda farklı kümeleniyordu
        for c, _ in sorted(aday.items(), key=lambda x: (-x[1], -x[0]))[:30]:
            k = kumeler[c]
            if o['z'] - k['son'] > 36 * 3600: continue
            j = len(o['tok'] & k['ilk']) / max(1, len(o['tok'] | k['ilk']))
            ent = len(ov & k['ilkvar'])
            if (j >= .3 and ent >= 1) or j >= .5:
                skor = j + .15 * ent        # kelime benzerliği yeterli: dil etiketinden bağımsız (etiket yanlış olabilir)
            elif o['dil'] != k['ilkdil']:
                # çok dilli: ortak varlık sözlüğü + ortak sayı ya da çok seyrek ortak özel ad (df<=8).
                # Ülke/lider adları tek başına yetmez (Gazze haberlerinin hepsi eşleşirdi).
                ortak = o['ent'] & k['ilkent']
                sayi = {t for t in (o['tok'] & k['ilk']) if t.startswith('n:')}
                cok_seyrek = {v for v in (o['var'] & k['ilkvarall']) if not v.startswith('@') and df[v] <= 8}
                if abs(o['z'] - k['ilkz']) > 12 * 3600: continue
                if not (len(ortak) >= 2 and (sayi or len(cok_seyrek) >= 2)): continue
                skor = .2 * len(ortak) + .15 * len(cok_seyrek) + .3 * len(sayi)
            else:
                continue
            if skor > enb: en, enb = c, skor
        if en is None:
            en = len(kumeler)
            kumeler.append(dict(ogeler=[], tok=set(), son=o['z'], ilk=set(o['tok']), ilkvar=set(ov), ilkvarall=set(o['var']), ilkent=set(o['ent']), ilkdil=o['dil'], ilkz=o['z']))
            for tk in o['tok'] | o['ent']: dizin[tk].append(en)
        k = kumeler[en]
        k['ogeler'].append(o); k['tok'] |= o['tok']; k['son'] = max(k['son'], o['z'])
    return kumeler

def kumele_tam(ogeler):
    """kumele2 + ikinci geçiş: aynı olayı farklı başlıkla anlatan kümeler ortak SEYREK özel adlarla birleşir
    (masa.birlestir: zincirleme yok; üç ortak seyrek ad ya da kelime benzerliği ≥.35 ve ortak seyrek ad)."""
    ks = kumele2(ogeler)
    for o in ogeler: o['var_tam'] = o['var']; o['var'] = {v for v in o['var'] if not v.startswith('@')}   # sözlük jetonları (ülke/lider) ikinci geçişte sayılmaz
    try: return M.birlestir(ks)
    finally:
        for o in ogeler: o['var'] = o.pop('var_tam')

# ------------------------------------------------------------------ Akış'a özel üçüncü geçiş (2026-11-20)
# Büyük olaylar bölünüyordu: 'anthropic' 178 haberde geçince "seyrek" sayılmıyor, olayın onlarca kümesi birleşemiyordu.
# Tek ad yerine AD ÇİFTİ ayırt edicidir: anthropic+ipo, myanmar+rohingya. masa.birlestir (TechTurco paneli) değişmez.
KAVRAM = [('#ipo', re.compile(r"\bipo\b|halka arz|halka açıl|börsengang|introduction en bourse|public offering|goes public|went public|first day of trading|首次公开|上市", re.I)),
          ('#ipo', re.compile(r"stock market debut|nasdaq debut|market debut|wall street (listing|debut)|debut(s|ed)?\b.{0,20}(wall street|nasdaq|nyse)|goes to wall street|borsaya açıl|borsada işlem görmeye", re.I)),
          ('#maket', re.compile(r"\bdumm(?:y|ies)\b(?! (?:text|data|variable))|\bmaket", re.I)),        # telefon maketi sızıntısı: aynı fotoğraf onlarca başlıkla yazılıyor
          ('#soykirim', re.compile(r"soykırım|genocide|génocide|völkermord|genocidio|种族灭绝", re.I)),
          ('#ateskes', re.compile(r"ateşkes|ceasefire|cessez-le-feu|waffenruhe|停火", re.I))]
AD_GENEL = {'son dakika', 'breaking', 'video', 'canli', 'live', 'update', 'report', 'new', 'yeni', 'exclusive', 'ozel', 'haber', 'news', 'photo', 'foto', 'galeri', 'watch', 'izle',
            'ocak', 'subat', 'mart', 'nisan', 'mayis', 'haziran', 'temmuz', 'agustos', 'eylul', 'ekim', 'kasim', 'aralik', 'january', 'february', 'march', 'april', 'may', 'june', 'july',
            'august', 'september', 'october', 'november', 'december', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'pazartesi', 'sali', 'carsamba',
            'persembe', 'cuma', 'cumartesi', 'pazar', 'the', 'and', 'for', 'with', 'how', 'why', 'what', 'who', 'this', 'that', 'here', 'after', 'over', 'from', 'are', 'is', 'its', 'his', 'her',
            'ceo', 'cfo', 'cto', 'coo', 'ai', 'yz', 'ipo', 'us', 'uk', 'eu', 'tv', 'pc', 'app', 'apps', 'says', 'dr', 'prof', 'mr', 'mrs', 'sir', 'inc', 'ltd', 'co', 'corp',
            'baskan', 'bakan', 'genel', 'cumhurbaskani', 'president', 'minister', 'chief', 'lideri', 'sozcusu',
            'haberleri', 'haberler', 'gundem', 'spor', 'belediye', 'belediyesi', 'festival', 'festivali', 'universitesi', 'bakanligi', 'komisyonu', 'meclisi',
            'kupa', 'kupasi', 'lig', 'ligi', 'one', 'ultra', 'pro', 'max', 'plus', 'mini', 'air', 'edition', 'series', 'live', 'canli', 'son', 'dakika'}
SOZ_RX = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÀ-ÿ][\w\-\.]*", re.U)
ASCII_TR = str.maketrans('çğıöşüâîû', 'cgiosuaiu')
def _ad_kok(w):
    w = re.split(r"['’]", w)[0].strip('.-')
    return w.translate(M.TR).lower().translate(ASCII_TR) if w else ''
def baslik_bicimi(t):
    """'cumle' (yalnız özel adlar büyük harfli), 'baslik' (Title Case ya da TÜMÜ BÜYÜK). Title Case başlıkta sıradan kelimeler de büyük harfle başlar."""
    w = [x for x in SOZ_RX.findall(t) if len(x) >= 4]
    if not w: return 'cumle'
    buyuk = sum(1 for x in w if x[0].isupper())
    return 'baslik' if buyuk >= .6 * len(w) and len(w) >= 3 else 'cumle'
def ozel_ad_havuzu(basliklar):
    """Cümle biçimli başlıklarda cümle ortasında büyük harfle yazılan sözcükler: gerçek özel adlar (Title Case başlıklar için sözlük)."""
    say = Counter()
    for t in basliklar:
        if baslik_bicimi(t) != 'cumle': continue
        for i, w in enumerate(SOZ_RX.findall(t)):
            if i and w[0].isupper() and len(w) >= 3: say[_ad_kok(w)] += 1
    return {k for k, n in say.items() if n >= 2 and k not in AD_GENEL}
def adlar(t, havuz):
    """Başlıktaki özel adlar; ardışık büyük harfli sözcükler tek ad olur ('real madrid', 'iphone 20', 'dana white'). Kavramlar (#ipo) eklenir."""
    bic = baslik_bicimi(t)
    out = set()
    # noktalama (virgül, iki nokta, tire…) adı böler: "UAD, Myanmar'ı" iki ayrı ad; parçanın ilk sözcüğü cümle başı sayılır
    for parca in re.split(r"[,:;!?\"“”()\[\]|–—]+|\s-\s|\.\s", t):
        out |= _parca_adlari(parca, bic, havuz)
    out = {x for x in out if len(x) >= 3 and not x.isdigit() and x not in AD_GENEL and x not in M.STOP}
    for ad, rx in KAVRAM:
        if rx.search(t): out.add(ad)
    return out

def _parca_adlari(parca, bic, havuz):
    sozler = parca.split()
    out, cur = set(), []
    for i, w in enumerate(sozler):
        w = w.strip("'‘’`«»„.")
        if re.fullmatch(r"[^\W\d_]{3,}-[^\W\d_]{3,}(['’]\w+)?", w):     # Anthropic-Börsengang: iki ayrı sözcük
            out |= _parca_adlari(w.replace('-', ' '), bic, havuz) if not cur else set(); continue
        if not w: continue
        k = _ad_kok(w); temiz = re.sub(r"[^\w]", '', w)
        ad_mi = False
        if temiz and len(temiz) >= 2:
            if temiz.isdigit(): ad_mi = bool(cur) and len(temiz) <= 4         # 'iPhone 20', 'S27': yalnız adın devamı
            elif re.fullmatch(r'\d+(st|nd|rd|th|inci|ıncı|uncu|üncü|nci|ncı|ncu|ncü)', temiz.lower()): ad_mi = False   # 20th: sıra sayısı
            elif re.search(r'\d', temiz) and re.search(r'[A-Za-z]', temiz): ad_mi = True        # S27, GPT-6, F-35
            elif temiz.isupper() and len(temiz) >= 2 and bic == 'cumle': ad_mi = True           # IPO, NASA, KAAN
            elif w[0].islower() and any(ch.isupper() for ch in w[1:3]): ad_mi = True        # iPhone, eSIM
            elif w[0].isupper():
                ad_mi = (k in havuz) if (bic == 'baslik' or i == 0) else True
        if ad_mi and k not in AD_GENEL: cur.append(k)
        else:
            if cur: out.add(' '.join(cur)); cur = []
        if "'" in w or '’' in w:
            if cur: out.add(' '.join(cur)); cur = []
    if cur: out.add(' '.join(cur))
    # cümlede bitişik yazılan iki ad ('Adalet Divanı Myanmar'ı'): uçtaki sözcük tek başına bilinen bir adsa o da ayrıca sayılır
    for x in list(out):
        p = x.split()
        if len(p) >= 3: out |= {w for w in (p[0], p[-1]) if w in havuz}
    return out
def ad_ciftleri(ad):
    """Olay anahtarı: iki ad birlikte. İki ülke/lider/kavram çifti (trump+putin, abd+çin) olayı ayırt etmez, sayılmaz."""
    out = set()
    cok = [set(x.split()) for x in ad if ' ' in x]
    L = sorted(ad)
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            a, b = L[i], L[j]
            ca, cb = canon_bul(a), canon_bul(b)
            if ca and ca == cb: continue                                          # 'apple' + 'iphone': aynı varlık
            sa, sb = set(a.split()), set(b.split())
            if any((sa | sb) <= g for g in cok): continue                        # 'real' + 'madrid' / 'real madrid': tek ad
            genel = lambda x, c: x.startswith('#') or (c and c <= (ULKE | LIDER | {'ab', 'bm', 'nato'}))
            if genel(a, ca) and genel(b, cb): continue
            if ca and cb: continue                                                # iki sözlük varlığı (chatgpt+claude, trump+çin): karşılaştırma/konu, olay değil
            out.add((a, b))
    return out

def birlestir_akis(kumeler, havuz, pencere=36):
    """Üçüncü geçiş: ortak ad çifti olan kümeler (36 saat içinde) birleşir. Zincirleme yok: büyükten küçüğe, her küme en çok bir çapaya.
    Ek tanık şart: aynı dilde başlık benzerliği (j>=.3) ya da iki ayrı ortak çift; diller arası: ortak sayı (sürüm/yıl değil) ya da iki ortak çift;
    her iki durumda olay kavramı çifti (anthropic+#ipo) tek başına yeter."""
    for k in kumeler:
        k['_ad'] = [adlar(o['t'], havuz) for o in k['ogeler'][:30]]
        k['_tc'] = [ad_ciftleri(a) for a in k['_ad']]
        k['_cift'] = set().union(*k['_tc']) if k['_tc'] else set()
        # ortak sayı tanığı: yıl ve sürüm numarası gibi sayılar (One UI 9.5, iOS 27.3) sayılmaz; yoksa bir ürünün tüm haberleri birleşirdi
        k['_sayi'] = {t for o in k['ogeler'][:12] for t in o['tok'] if t.startswith('n:') and len(t) >= 5 and not re.match(r'n:(20\d\d|\d{1,2}\.\d)$', t)}
        k['_dil'] = Counter(o['dil'] for o in k['ogeler']).most_common(1)[0][0]
    # aşırı yaygın çift (ör. bir haftalık savaşın iki tarafı) aday dizinini şişirmesin; olay çiftleri bunun çok altında kalır
    df = Counter(c for k in kumeler for c in k['_cift'])
    tavan = max(60, len(kumeler) // 25)
    sirali = sorted(range(len(kumeler)), key=lambda i: (-len(kumeler[i]['ogeler']), kumeler[i]['son']))
    capalar, dizin = [], defaultdict(list)
    def benzer(a, b, ortak):
        # benzer başlık çifti ortak ad çiftini de taşımalı (aynı kalıplı farklı ürün sayfaları birleşmesin)
        for x, cx in zip(a['ogeler'][:30], a['_tc']):
            if not cx & ortak: continue
            for y, cy in zip(b['ogeler'][:30], b['_tc']):
                if not cx & cy & ortak: continue
                u = len(x['tok'] | y['tok'])
                if u and len(x['tok'] & y['tok']) / u >= .3: return True
        return False
    for i in sirali:
        k = kumeler[i]; hedef = None
        ciftler = {c for c in k['_cift'] if df[c] <= tavan}
        aday = Counter(ci for c in ciftler for ci in dizin[c])
        for ci, n in sorted(aday.items(), key=lambda x: (-x[1], x[0]))[:20]:
            capa = capalar[ci][0]
            if abs(capa['son'] - k['son']) > pencere * 3600: continue
            ortak = capa['_cift'] & ciftler
            sayi = capa['_sayi'] & k['_sayi']
            ortak_ad = set().union(*(set(x) for x in ortak))
            iki = len(ortak_ad) >= 3                                               # en az üç farklı ad iki çiftte buluşuyor
            # olay kavramı + özel ad çifti (anthropic+#ipo, myanmar+#soykirim) dilden bağımsız yeterli tanıktır
            kavram = any(x.startswith('#') != y.startswith('#') for x, y in ortak)
            if capa['_dil'] == k['_dil']: ok = benzer(capa, k, ortak) or iki or kavram
            else: ok = sayi or iki or kavram
            if ok: hedef = ci; break
        if hedef is None:
            capalar.append((k, [k]))
            for c in ciftler: dizin[c].append(len(capalar) - 1)
        else:
            capalar[hedef][1].append(k)
    sonuc = []
    for capa, uyeler in capalar:
        ana = dict(capa)
        if len(uyeler) > 1:
            g, og = set(), []
            for u in uyeler:
                for o in u['ogeler']:
                    if o['l'] not in g: g.add(o['l']); og.append(o)
            ana['ogeler'] = og
            ana['tok'] = set().union(*(u['tok'] for u in uyeler))
            ana['son'] = max(u['son'] for u in uyeler)
        for x in ('_ad', '_tc', '_cift', '_sayi', '_dil'): ana.pop(x, None)
        sonuc.append(ana)
    return sonuc

# Sürüm notu akışlarının başlıkları birbirine çok benzer ("Stable Channel Update for Desktop" / "Chrome Beta for iOS Update") ama her biri ayrı duyurudur.
SURUM_NOTU_AKIS = {'chrome-releases', 'apple-dev-releases'}
def surum_notu_ayir(kumeler):
    """Aynı kümeye düşen birden çok resmî sürüm notundan yalnız biri (diğer haberlere en yakın, yoksa en yeni) kalır; ötekiler tek başına konu olur."""
    out = []
    for k in kumeler:
        notlar = [o for o in k['ogeler'] if o.get('sid') in SURUM_NOTU_AKIS]
        if len(notlar) < 2: out.append(k); continue
        diger = [o for o in k['ogeler'] if o.get('sid') not in SURUM_NOTU_AKIS]
        kalan = max(notlar, key=lambda o: (max((len(o['tok'] & q['tok']) for q in diger), default=0), o['z']))
        for og in [diger + [kalan]] + [[o] for o in notlar if o is not kalan]:
            out.append(dict(k, ogeler=og, tok=set().union(*(o['tok'] for o in og)), son=max(o['z'] for o in og)))
    return out

def kumele_akis(ogeler, havuz=None):
    """Akış kümelemesi: kumele_tam (masa ile ortak iki geçiş) + ad çifti geçişi + Türkçe-İngilizce köprüsü; sürüm notları birbirine karışmaz."""
    if havuz is None: havuz = ozel_ad_havuzu([o['t'] for o in ogeler])
    return surum_notu_ayir(D.birlestir(birlestir_akis(kumele_tam(ogeler), havuz), lambda t: adlar(t, havuz)))

def bagimsiz_say(og):
    """Bağımsız doğrulama sayısı: kurum başına 1; ajans kopyaları ve aynı bültenden türeyenler ilk yayıncıyla bir sayılır.
    Dönüş: (sayı, {öğe_id: kopya_oldugu_kurum})"""
    gor, grup, kopya = {}, {}, {}
    og = sorted(og, key=lambda o: o['z'])
    for o in og:
        k = o['org']
        ajans = k in AJANS_KURUM or bool(AJANS_ISARET.search(o['t'] + ' ' + o['s'][:80])) or 'ajans' in o['nit']
        kok_ = None
        for q in og:
            if q is o or q['z'] > o['z'] or q['org'] == k: continue
            if o['z'] - q['z'] > 6 * 3600: continue
            jj = len(o['tok'] & q['tok']) / max(1, len(o['tok'] | q['tok']))
            if jj >= .85 and len(o['tok']) >= 5:   # neredeyse aynı başlık: aynı bülten
                kok_ = q['org']; break
        if k in gor: continue
        if kok_ and (ajans or True) and kok_ in grup.values():
            kopya[o['id']] = kok_; gor[k] = True; continue
        gor[k] = True; grup[k] = k
    return len(grup), kopya

TEKNO_URUN = re.compile(
    r"\b(?:iphone|ipad|macbook|android|hyperos|miui|one ui|windows|macos|linux|chromebook|samsung|xiaomi|redmi|poco|"
    r"pixel\s?\d|chatgpt|claude|\bgemini\b|grok|openai|anthropic|whatsapp|instagram|tiktok|youtube|spotify|"
    r"nvidia|intel|amd|qualcomm|snapdragon|işlemci|ekran kartı|çip|akıllı telefon|smartphone|"
    r"li-ion|firmware|yazılım güncellemesi|security patch|güvenlik yaması|konsol güncellemesi|system update)\b", re.I)
UYGULAMA_SOZU = re.compile(r"\buygulama\w*", re.I)
MOBIL_UYGULAMA = re.compile(r"mobil uygulama|uygulama mağaza|app store|play store", re.I)

TEKNO_BOLUM = ('tekno', 'yz', 'siber', 'oyun', 'bilim', 'oto')
def teknoloji_tanigi_zayif(og):
    """Başlıkların dörtte birinden azında teknoloji sözü var mı? Tek başına 'uygulama' sayılmaz (vergi uygulaması)."""
    basliklar = [o['t'] for o in og[:12]]
    if len(basliklar) < 3: return False
    # Hiçbir teknoloji/bilim/oyun kaynağı yazmadıysa yan söz ("AI uyarısı") yetmez: başlıkların en az üçte biri teknolojiden söz etmeli
    esik = .25 if any(o.get('cal') in TEKNO_BOLUM for o in og) else .34
    n = 0
    for t in basliklar:
        yalin = UYGULAMA_SOZU.sub(' ', t)
        if MOBIL_UYGULAMA.search(t) or TEKNO_URUN.search(t) or TEKNO_COK.search(yalin) or KURAL['tekno_guclu'].search(yalin): n += 1
    return n < esik * len(basliklar)

TELEFON_GORUSMESI = re.compile(r"telefonla\b|telefon(?:da)? (?:görüş|konuş)|phone (?:call|conversation)|(?:call|spoke) on the phone", re.I)
YAPIM_HABERI = re.compile(r"senaryo|script\b|cast\b|filmin|filmi\b|movie\b|yönetmen|director\b|gişe|box office", re.I)
YAPIM_ARACI = re.compile(r"\b(?:wrote|writing|write)\b.{0,55}\bscript\b.{0,45}\busing (?:ai|artificial intelligence)\b|\bsenaryo\w*\b.{0,45}yapay zek.{0,35}\byaz", re.I)
OYUN_HABERI = re.compile(r"remake\b|game awards|gta\s?\d|game pass|dlc\b|oyunu|game (?:trailer|release)|pc gaming", re.I)
GOK_OLAY = re.compile(r"meteor yağmuru|meteor shower|güneş tutulması|ay tutulması|(?:solar|lunar) eclipse", re.I)
SIBER_OLAY = re.compile(r"siber saldır|veri ihlal|fidye saldır|veri sız|cyber[ -]?attack|data breach|ransomware attack", re.I)


def alan_bul(og, bas_metin, say_cal, baslik=None):
    """Bir kümenin çalışma alanları: kaynak türü + içerik kuralı. Dönüş: sıralı alan listesi."""
    a = set()
    m = bas_metin
    kay = say_cal
    if baslik is None: baslik = og[0]['t'] if og else ''
    yapim_araci = bool(YAPIM_ARACI.search(baslik))
    if GOK_OLAY.search(baslik): a.add('bilim')
    if yapim_araci: a.add('eglence')
    zh_basliklar = [o['t'] for o in og[:12] if o.get('dil') == 'zh' and o.get('cal') in ('tekno', 'yz', 'siber', 'bilim', 'oto', 'oyun', 'eglence')]
    a.update(alan for alan, rx in ZH_ALAN.items() if any(rx.search(t) for t in zh_basliklar))
    if a & {'siber', 'oyun'} and kay.get('tekno'): a.add('tekno')
    # kaynak odaklı alanlar (haber sitesinin bölümü / uzman kaynak)
    for k, rx in (('tekno', 'tekno_guclu'), ('bilim', 'bilim_guclu'), ('ekonomi', 'ekonomi_guclu'), ('spor', 'spor_guclu'), ('oto', 'oto_guclu'), ('eglence', 'eglence_guclu'), ('oyun', 'oyun_guclu'), ('yz', 'yz_guclu')):
        # YZ ve oyun yalnız başlıklardan sayılır (özet metnindeki tek 'AI'/'game' kelimesi alan açmasın)
        n_rx = len(KURAL[rx].findall(m if k not in ('yz', 'oyun') else ' '.join(o['t'] for o in og[:12]))); n_k = kay.get(k, 0)
        # YZ ve oyun haberini çoğunlukla genel teknoloji/eğlence siteleri verir: o bölümler de tanık sayılır
        if k == 'yz': n_k += kay.get('tekno', 0) + kay.get('bilim', 0)
        if k == 'oyun': n_k += kay.get('tekno', 0) + kay.get('eglence', 0)
        # kaynak bölümü ve içerik birlikte tanık olmalı: bölüm tek başına ya da tek bir kelime yetmez
        kabul = (n_k >= 2 and n_rx >= 1) or (n_k >= 1 and n_rx >= 2) or n_rx >= 3 or (n_k >= 1 and n_rx >= 1 and k in ('spor', 'oto', 'bilim', 'eglence', 'oyun', 'yz'))
        # Teknoloji'yi yalnız içerik sözcükleri açıyorsa (teknoloji bölümü tanığı yok) ve haber savaş/suç/dava ya da futbol bağlamındaysa
        # ('drone', 'robot', 'siber' tek başına yetmez) Teknoloji'ye alınmaz
        if kabul and k == 'tekno' and n_k == 0 and (SUC_BAGLAM.search(m) or KURAL['spor_guclu'].search(m) or KURAL['eglence_guclu'].search(m)): kabul = False
        if kabul: a.add(k)
    # YZ ve oyun ek katmandır: Gündem kuralını ve boş-alan yedeğini etkilemesin diye burada ayrılır, sonda geri eklenir
    # Savunma sanayi (yz gibi katman): özel terim tek başına; genel terim iki tane ya da savunma kaynağıyla. Saldırı/ölüm haberi genel
    # terimle (füze saldırısı, drone strike) savunmaya girmez; savunma kaynağı ya da özel terim (şirket/ürün) gerekir.
    bas_t = ' '.join(o['t'] for o in og[:12])
    sv_o = len(KURAL['savunma_guclu'].findall(bas_t))
    sv_g = len({mm.group(0).lower() for mm in KURAL['savunma_genel'].finditer(bas_t)}) + len({mm.group(0).lower() for mm in KURAL['savunma_platform'].finditer(bas_t)})
    sv_p = bool(KURAL['savunma_platform'].search(bas_t))
    sv_k = kay.get('savunma', 0)
    saldiri = bool(KURAL['savunma_saldiri'].search(bas_t))
    # Yanlış birleşmiş büyük kümede (ör. iki bakanlığın bütçe görüşmesi) tek savunma başlığı tüm kümeyi Savunma'ya taşımasın
    sv_bas = sum(1 for o in og if KURAL['savunma_guclu'].search(o['t']) or KURAL['savunma_genel'].search(o['t']) or KURAL['savunma_platform'].search(o['t']))
    azinlik = len(og) >= 6 and max(sv_bas, sv_k) < .25 * len(og)
    if not azinlik and (sv_o >= 1 or (sv_k >= 1 and sv_g >= 1) or ((sv_g >= 2 or sv_p) and not saldiri)): a.add('savunma')
    # Spor bölümü baskın küme (en az 3 spor kaynağı, kaynakların %60'ı): içerik kelimesi aranmaz; teknoloji/oyun/eğlence de
    # yalnız kendi kaynak bölümüyle açılır (futbol metnindeki 'oyun', 'akıllı', 'uygulama' Teknoloji'ye düşürmesin)
    n_kay = sum(kay.values()) or 1
    if kay.get('spor', 0) >= 3 and kay.get('spor', 0) >= .6 * n_kay:
        a.add('spor')
        for k in ('tekno', 'oyun', 'eglence'):
            if k in a and not kay.get(k, 0): a.discard(k)
    katman = a & {'yz', 'oyun', 'savunma'}; a -= katman
    # Adana: metninde Adana (il, ilçe, kurum, kulüp) geçen haber. Yerel kaynak tek başına yetmez (yerel siteler ulusal haber de verir);
    # yerel kaynakta ayrıca başka anlamı olan ilçe adları da (Seyhan, Ceyhan, Kozan…) kabul edilir. Hava durumu/servis sayfaları girmez.
    if not SERVIS.search(m) and (KURAL['adana'].search(m) or (kay.get('adana') and KURAL['adana_ilce'].search(m))): a.add('adana')
    if KURAL['siber'].search(m) and not ((SUC_BAGLAM.search(bas_t) or KURAL['savas'].search(bas_t)) and not re.search(r"siber|hacker|fidye|ransomware|malware|zero-?day|cve-\d|phishing|güvenlik açığ|ddos", bas_t, re.I)):
        a.add('siber')
    if KURAL['siyaset'].search(m) and (kay.get('siyaset') or kay.get('gundem') or len(KURAL['siyaset'].findall(m)) >= 2): a.add('siyaset')
    # Gündem: genel haber akışı (teknoloji/spor/magazin dışı kalanlar dahil siyaset, toplum, hukuk...)
    gundem_kay = kay.get('gundem', 0) + kay.get('siyaset', 0)
    if gundem_kay and (a - {'siyaset', 'ekonomi', 'siber'} == set() or 'siyaset' in a or KURAL['gundem_guclu'].search(m) or KURAL['savas'].search(m)):
        a.add('gundem')
    if 'siyaset' in a and not (a & {'gundem'}) and gundem_kay: a.add('gundem')
    if not a and not ('savunma' in katman and kay.get('savunma')):   # savunma kaynağının savunma haberi yalnız Savunma'da kalabilir
        top = max(kay, key=kay.get) if kay else 'gundem'
        # Adana içerik kuralıyla girer; yerel sitenin Adana'yla ilgisiz haberi varsayılan olarak Gündem'e düşer
        # savunma kaynağının (ör. Google Haberler sorgusu) savunmayla ilgisiz haberi de Gündem'e düşer
        a.add('gundem' if top in ('adana', 'savunma') else top)
    a |= katman
    if 'yz' in a and not a & {'tekno', 'bilim'}: a.add('tekno')   # yapay zekâ haberi Teknoloji'de de görünür
    if 'oyun' in a and a == {'oyun', 'eglence'} and not KURAL['eglence_guclu'].search(m): a.discard('eglence')
    # Başka bir masanın haberi, özetindeki 'telefon/AI/Windows' gibi yan terimlerle Teknoloji'ye taşınmasın.
    # Somut cihaz, işletim sistemi veya yazılım başlığı varsa gerçek konu örtüşmesi korunur.
    if yapim_araci: a.difference_update({'tekno', 'yz'})
    if 'tekno' in a and a - {'tekno'} and not TEKNO_URUN.search(baslik):
        if a & {'gundem', 'siyaset'} and TELEFON_GORUSMESI.search(baslik):
            a.discard('tekno')
        if 'oyun' in a and OYUN_HABERI.search(baslik):
            a.discard('tekno')
        if 'eglence' in a and YAPIM_HABERI.search(baslik):
            a.difference_update({'tekno', 'yz'})
        if 'bilim' in a and GOK_OLAY.search(baslik):
            a.discard('tekno')
        if 'siber' in a and SIBER_OLAY.search(baslik):
            a.discard('tekno')
    # Başka masanın kümesi, başlıklarında teknoloji sözü neredeyse yokken özet ya da 'uygulama' sözcüğüyle Teknoloji'ye girmesin.
    tekno_kaynak = any(kay.get(b) for b in TEKNO_BOLUM)
    if 'tekno' in a and ('yz' not in a or not tekno_kaynak) and (a & {'gundem', 'siyaset', 'ekonomi', 'eglence', 'spor'} or not tekno_kaynak) and teknoloji_tanigi_zayif(og):
        a.difference_update({'tekno', 'yz'} if not tekno_kaynak else {'tekno'})
    if 'tekno' in a and not tekno_kaynak and TELEFON_GORUSMESI.search(baslik) and not TEKNO_URUN.search(baslik):
        a.discard('tekno')
    if 'tekno' in a and T.PERSONEL_ILANI.search(baslik):
        a.discard('tekno')
        if not a: a.add('gundem')
    # Özet veya kopya başlıklarda tekrarlanan yan konu ayrı bir masa açmasın.
    for alan in a & {'spor', 'ekonomi', 'oto', 'bilim', 'eglence', 'oyun', 'siyaset', 'siber', 'yz'}:
        if kay.get(alan, 0) > n_kay / 2:
            continue
        if (alan == 'bilim' and GOK_OLAY.search(baslik)) or (alan == 'eglence' and yapim_araci):
            continue
        kural = KURAL[alan if alan in ('siber', 'siyaset') else alan + '_guclu']
        cince = ZH_ALAN.get(alan)
        konu = baslik
        if alan == 'siyaset' and re.search(r'\breyting', baslik, re.I):
            konu = re.sub(r'\bAB\b', '', baslik)
        if not kural.search(konu) and not (cince and cince.search(konu)):
            a.discard(alan)
    if not a:
        a.add('gundem')
    return [x for x in ALANLAR if x in a]

def alt_etiket(alan, m):
    etiket = [k for k, rx in ALT_RX.get(alan, []) if rx.search(m)]
    if alan == 'tekno':
        if 'oyun' in etiket and re.search(r'dolandırıcı|sahte icra|oltalama', m, re.I):
            etiket.remove('oyun')
        return T.telefon_etiketleri(m) + etiket
    return etiket

def gundem_alt(m, ulkeler, dil_tr):
    out = []
    if KURAL['siyaset'].search(m): out.append('siyaset')
    if RE_DIPLO.search(m): out.append('diplomasi')
    if KURAL['savas'].search(m): out.append('savas')
    if KURAL['ekonomi_guclu'].search(m): out.append('ekonomi')
    if RE_HUKUK.search(m): out.append('hukuk')
    if RE_AFET.search(m): out.append('afet')
    if RE_SAGLIK.search(m): out.append('saglik')
    if RE_EGITIM.search(m): out.append('egitim')
    if RE_TOPLUM.search(m): out.append('toplum')
    out.append('turkiye' if (TURKIYE.search(m) or 'turkiye' in ulkeler) else 'dunya')
    return out

def zaman_pencere(og, simdi, saat):
    """(son `saat` saatteki haber sayısı, bağımsız kurum sayısı, önceki aynı uzunluktaki pencerede haber sayısı)"""
    s = simdi - saat * 3600; p = simdi - 2 * saat * 3600
    ic = [o for o in og if o['z'] >= s]; onc = [o for o in og if p <= o['z'] < s]
    return len(ic), len({o['org'] for o in ic}), len(onc)

def kanit_etiketi(og):
    n = set()
    for o in og: n |= set(o['nit'])
    if 'on-calisma' in n: return 'on-calisma'
    if 'hakemli-dergi' in n or 'hakemli' in n: return 'hakemli'
    if 'basin-bulteni' in n: return 'basin-bulteni'
    return 'haber'

# ------------------------------------------------------------------ Reels
CARPICI_ZAYIF = re.compile(r"^(leak\w*|finally|surpris\w*|sızdı|sızıntı\w*)$", re.I)
def carpici_gercek(t):
    """Başlıkta 'leak', 'finally', 'surprise' dışında gerçek bir şaşırtıcılık kelimesi var mı (rutin sürüm cezası muafiyeti ve içerik kapısı için)."""
    return any(not CARPICI_ZAYIF.match(m.group(0)) for m in CARPICI.finditer(t))

# 2026-11-21: "iddialı" konu ölçütü. Yalnız BAŞLIĞA bakılır (özet/kaynak metni kategori açmaz). Kelime sınırlıdır: "zaman" zam, "çıkış tarihi" tarihi,
# "ceza sahası" ceza, "recorded" record, "band" ban sayılmaz. Sıra = `aci` şablon önceliği (cüzdan, hukuk, güvenlik önce; Türkiye en son, yalnız güçlendirici).
IDDIALI = [
 ('cep', 'Cebinize dokunuyor', 7, re.compile(
    r"\bzam(lar\w*|lı\w*|land\w*|mı|m[ıa])?\b|\bzamm\w*|\bvergi\w*|\bkdv\b|\bötv\b|\bharç(lar\w*|ı)?\b|\bmaaş\w*|\bemekli(ler|lere|ye|nin|lerin)?\b.{0,25}\b(maaş|zam|ikramiye|bayram|promosyon|artış|ödeme)\w*|\bemeklilik\w*|asgari ücret\w*|\bfaiz\w*|\bkira(sı|ları|lar|ya|da|nın)?\b|"
    r"\bakaryakıt\w*|\bbenzin\w*|\bmotorin\w*|doğal ?gaz\w*|\belektri(k|ğ)\w*\s+(zam|fatura|tarife)\w*|\benflasyon\w*|\bfatura\w*|\bcezası\b.{0,20}\b(tl|lira)\b|"
    r"\b(?<!halka arz )(?<!hisse )fiyat\w*\b.{0,30}\b(art\w*|yüksel\w*|düş\w*|zam\w*|uçtu|ucuzla\w*|pahalılaş\w*|el yakıyor|cep yakıyor|rekor\w*|katına)|\b(art\w*|zam\w*|indirim\w*)\b.{0,20}\bfiyat\w*|\bfiyat\w*\b.{0,15}\b(sızdı|sızdırıldı|sızıntı\w*)|\b(akaryakıt|benzin|motorin|mazot|lpg|doğal ?gaz|elektri\w*)\b.{0,40}\b(indirim\w*|zam\w*|geriledi|düştü|ucuzla\w*)|\bindirim\w*\b.{0,30}\b(benzin|motorin|akaryakıt|doğal ?gaz|elektri\w*)|\bfiyat\w*\b.{0,40}\b\d[\d.,]*\s*(bin |milyon )?(tl|lira)\b|"
    r"\b(?:kayıt|pasaport|ehliyet|kimlik|vize|köprü|otoyol|abonelik|üyelik|kargo|servis|okul|kreş|yurt|telefon|otomobil)\s+ücret\w*|"
    r"\b(?:ücret|harç)\w*\b.{0,25}\b(?:belli oldu|açıklandı|netleşti|arttı|yükseldi|düştü|zam)\b|"
    r"\b(?:telefon|araç|otomobil|elektrik|doğal ?gaz|su|internet|abonelik|fatura|pasaport|ehliyet|yurt dışı\w*)\b.{0,35}\b(?:maliyet(?:i|leri)|tarife(?:si|ler\w*))\b|"
    r"\b(?:mtv|ikramiye\w*|ödenek\w*|kota\w*|ihracat sınırı)\b|"
    r"\b(?:kredi kartı|kmh|konut kredisi|taşıt kredisi|ihtiyaç kredisi)\b.{0,30}\b(?:faiz|oran\w*|limit\w*|aidat\w*|indirim|artış|düzenleme)\b|"
    r"\b(?:yüzde\s+|%\s?)\d[\d.,]*\s*(?:indirim|hibe|destek|zam|artış)\b|"
    r"\bprice (hikes?|increases?|rises?|jumps?|cuts?)\b|\bprices? (rise|rises|rose|jump\w*|soar\w*|surge\w*|hike\w*|double\w*)\b|\btax(es|ed)?\b|\btariffs?\b|\bsalar(y|ies)\b|\bwages?\b|\binterest rates?\b|\binflation\b|\brent (hike|increase)s?\b", re.I)),
 ('hukuk', 'Yasak ve dava gündemi', 7, re.compile(
    r"\byasa(k|ğ)\w*|\byasakla\w*|\bdava(sı|lar\w*|yı|ya|da|cı)?\b|\bdava aç\w*|\bsoruşturma\w*|\bkovuşturma\w*|\btutuklan\w*|\bhapis\w*|\bmahk[uû]m\w*|\biddianame\w*|"
    r"(?<!asliye )(?<!ağır )\bceza(?!\s*(sahas|mahkeme|alan|vuruş|puan))\w*|\bmühür\w*|\berişim engeli\w*|\bkapatıl(dı|acak)\b|"
    r"(?<![-\w])ban(s|ned|ning)?\b|\bsue[sd]?\b|\blawsuits?\b|\bfined\b|\bfines?\b(?= of| for)|\bprobe[sd]?\b|\binvestigation\w*|\bindict\w*|\bantitrust\b|\bconvicted\b|\bsentenced\b|\bjail\w*|\barrested\b", re.I)),
 ('guvenlik', 'Güvenlik uyarısı', 7, re.compile(
    r"\bhack(?!athon)\w*|siber saldırı\w*|veri sızıntı\w*|\bveriler\w*\b.{0,25}\b(sızdı|sızdırıldı|çalındı|ele geçirildi|satışa)|\bgüvenlik açığı\w*|\boltalama\w*|\bfidye\w*|"
    r"(?:siber|dijital|internet|online|yapay zek[aâ]|kripto|iban|kart|hesap|whatsapp|sms|oltalama|yeni|telefon.{0,25}(?:uygulama|yazılım|link|sms|casus|hack)).{0,25}dolandırıc\w*|dolandırıc\w*.{0,25}(?:yazılım|uygulama|site|link|bağlantı|yapay zek|siber|hesap|kart|kripto|uyarı|tuzağ|yöntem)|"
    r"\bcasus\w*|\bgizlilik\w*|\bkvkk\b|zararlı yazılım\w*|"
    r"\bdata breach\w*|\bbreach(es|ed)?\b|\bvulnerabilit\w*|\bzero[- ]day\b|\bransomware\b|\bmalware\b|\bspyware\b|\bphishing\b|\bscam\w*|\bprivacy\b|\bsurveillance\b|\bexploit(s|ed)?\b|\bcyber ?attack\w*", re.I)),
 ('tartisma', 'Tartışma büyüyor', 7, re.compile(
    r"\btepki\w*|\btartışma\w*|\bpolemik\w*|\bkriz\w*|\bskandal\w*|\bistifa\w*|\bkarşı çıktı\w*|\bsert (çıktı|yanıt|sözler)\w*|\bisyan\w*|\bboykot\w*|\bprotesto\w*|\byalanla\w*|\bsuçla\w*|\bifşa\w*|\bitiraf\w*|"
    r"\bbacklash\b|\boutrage\b|\bcontrovers\w*|\bslam(s|med)?\b|\bfury\b|\bscandal\w*|\bresign\w*|\bboycott\w*|\bprotest\w*|\bcritici[sz]\w*|\bfeud\b|\bclash\w*|\bdenies\b|\baccus\w*", re.I)),
 ('rekor', 'Rekor', 7, re.compile(
    r"\brekor\w*|\brecord(-breaking)?\b|\ball-time high\b|tarihi zirve\w*|\d[\d.,]*\s*(milyar|trilyon)\s*(dolar|tl|lira|euro|avro)\w*|\$\s?\d[\d.,]*\s*(billion|trillion|bn)\b|\b(billion|trillion)-dollar\b|"
    r"\btarihin(in)? en büyü\w*|\ben büyük (halka arz|yatırım|ihale|satın alma|anlaşma|zarar|ceza)\w*|\ben pahalı\b|\bbiggest ever\b|\blargest ever\b|\bmost expensive\b", re.I)),
 ('ilk', 'İlk kez', 7, re.compile(
    r"\bilk kez\b|\bilk defa\b|dünyada (bir )?ilk\b|\bbir ilk\b|\btarih(e|i) geçti\w*|\btarih yazdı\w*|\btarihi (karar|an|zafer|adım|anlaşma|zirve|gün|başarı|ilk|değişiklik|dönem)\w*|\btarihte (ilk|bir ilk)\b|"
    r"\beşi benzeri görülmemiş\b|\bfirst[- ]ever\b|\bworld'?s first\b|\bfor the first time\b|\bhistoric\b|\bunprecedented\b", re.I)),
 ('bilim', 'Şaşırtan gelişme', 6, re.compile(
    r"\b(bilim insanları|araştırmacılar)\b.{0,60}\b(buldu|keşfetti|şaşırt\w*|ortaya çıkardı|başardı)|\bkeşfedil\w*|\bkeşfetti\b|\bhipotez\w*|\bkuantum\w*|\bkara delik\w*|\bnükleer füzyon\w*|"
    r"\bscientists (discover\w*|find|found|reveal\w*)\b|\bdiscover(ed|y)\b|\bbreakthrough\b|\bstudy (finds|shows|reveals)\b|\bresearchers (find|found|discover\w*)\b|\bquantum\b|\bfusion\b|\bblack hole\b|\bexoplanet\w*", re.I)),
 ('buyuk_mac', 'Büyük maç', 6, BUYUK_MAC),      # yalnız spor alanında sayılır (iddiali_bul): "sezon finali", "Final Fantasy" maç değildir
 ('turkiye', "Türkiye'yi doğrudan ilgilendiriyor", 4, re.compile(
    r"\btürkiye\w*|\bturkey\b|\bturkish\b|\btürk (vatandaş|lirası|halkı|kullanıcı|öğrenci)\w*|\bbtk\b|\bimei\b|resm[iî] gazete\w*|rekabet kurul\w*|\btcmb\b|merkez bankası\w*|\bbddk\b|\bspk\b|\bepdk\b|\bsgk\b|\bmeb\b", re.I)),
]
IDDIALI_RX = {ad: rx for ad, _, _, rx in IDDIALI}
DEV_CATISMA = re.compile(r"\b(vs\.?|versus|karşı|rakib\w*|rakip\w*|savaş\w*|kapışma\w*|rekabet\w*|dava\w*|suçla\w*|tahtını|geride bıraktı|rival\w*|battle|war\b|feud|takes on|sues|against|beats|overtakes?|challenge\w*)\b", re.I)

def iddiali_bul(t, alanlar=(), ent=None):
    """Başlıktaki iddialı konu kategorileri (sıra IDDIALI ile aynı) ve 0-10 puan. Devlerin çatışması: 2+ büyük marka + çatışma kelimesi.
    Yalnız spor alanındaki 'ilk kez'/'rekor' istatistik dilidir (Süper Lig'de ilk kez Çoklu Top Sistemi): düşük puan alır."""
    t = t or ''
    kat = [(ad, p) for ad, _, p, rx in IDDIALI if rx.search(t)]
    ent = canon_bul(t) if ent is None else ent
    if len(ent & MARKA) >= 2 and DEV_CATISMA.search(t): kat.insert(0, ('devler', 7))
    if 'spor' not in alanlar: kat = [(ad, p) for ad, p in kat if ad != 'buyuk_mac']
    if (SUC_BAGLAM.search(t) or KURAL['savas'].search(t)) and not re.search(r"siber|hacker|fidye|ransomware|malware|zero-?day|cve-\d|phishing|güvenlik açığ|ddos|hesap|şifre|kart", t, re.I):
        kat = [(ad, p) for ad, p in kat if ad != 'guvenlik']
    kat = [(ad, 9 if ad == 'cep' and ACI_GUCLU['cep'].search(t) else p) for ad, p in kat]      # Türkiye'de cebe dokunan (TL, akaryakıt, maaş, kira…) en güçlü konu
    sadece_spor = set(alanlar) and set(alanlar) <= {'spor'}
    if sadece_spor: kat = [(ad, 3 if ad in ('ilk', 'rekor', 'bilim', 'turkiye') else p) for ad, p in kat]
    if not kat: return [], 0
    pu = sorted((p for _, p in kat), reverse=True)
    return [ad for ad, _ in kat], min(10, pu[0] + sum(1.5 for x in pu[1:] if x >= 6) + sum(.5 for x in pu[1:] if x < 6))

def icerik_kapisi(c):
    """Reels içerik kapısı (2026-11-21, "daha az ve daha iddialı"): başlıkta iddialı konu (puan >= 6) şart.
    Hayata etki/viral/hikâye tek başına yetmez: bu ölçütler 'fiyat', 'ücretsiz', 'sınav', 'ilk kez' gibi rutin kelimelerle de açılıyor.
    İstisna (büyük olay): 4+ bağımsız kaynaklı siyaset/savunma/savaş/afet/diplomasi olayı ('dünya' tek başına değil: yabancı teknoloji haberleri de 'dunya' alır) ya da 10+ bağımsız kaynaklı her konu. Spor istisnası yok (derbi/büyük maç iddialı sayılır)."""
    if iddiali_bul(c['t'], c.get('alanlar') or ())[1] >= 6: return True
    a = set(c.get('alanlar') or ()); ga = set(c.get('gundem_alt') or ())
    if c['kb'] >= 4 and (a & {'siyaset', 'savunma'} or ga & {'savas', 'afet', 'diplomasi'}): return True
    kr = c.get('_kr') or {}
    etki = kr['etki'] if 'etki' in kr else (9 if ETKI.search(c.get('t', '')) else 0)
    turk = kr['turk'] if 'turk' in kr else min(10, (6 if TURKIYE.search(c.get('t', '')) or 'turkiye' in ga else 0) + min(3, c.get('n_tr', 0) * 1.2))
    gorsel = kr['gorsel'] if 'gorsel' in kr else ((5 if c.get('i') else 0) + (2 if c.get('resmi') else 0) + (1 if re.search(r'\d', c.get('t', '')) or c.get('markalar') else 0))
    if c['kb'] >= 3 and etki >= 8 and turk >= 5 and gorsel >= 6 and not (a <= {'spor'}): return True
    if c['kb'] >= 2 and gorsel >= 6 and kr.get('viral', 0) >= 6 and kr.get('ilk3', 0) >= 5 and not IDDIA.search(c['t']):
        return True
    return c['kb'] >= 10

KURUMSAL_B2B = re.compile(r"\b(ceo|cfo|cto|yönetim kurulu|board|shareholders?|hissedar\w*|h[iİ]sseler[iİ]|stock|shares|market cap|p[iİ]yasa değeri|valuation|funding|raises \$|halka arz|ipo\b|sat[ıiI]n almayı planlıyor|acquisition|merger|reinstat\w*|göreve döndü|anal[iİ]st\w*|analyst|fitch|moody'?s|s&p|data center|veri merkezi|b2b|enterprise)\b", re.I)
TUKETICI_ETKI = re.compile(r"\b((?<!halka arz )(?<!hisse )fiyat\w*|zam\w*|indirim\w*|ücret\w*|harç\w*|vergi\w*|maaş\w*|emekli\w*|kira\w*|benzin\w*|motorin\w*|elektrik\w*|yasak\w*|erişim|çöktü|güvenlik açığ|veri ihlali|sızdırıldı|hack\w*|dolandır\w*|iphone|galaxy|whatsapp|instagram|tiktok|youtube|chatgpt|gta)\b", re.I)

def reels_puanla(c, og, bas, metin, simdi, kay_ad):
    """c: küme özeti. Dönüş: (puan, kriter dict 0-10, gerekçe listesi, elenme nedeni|None, cezalar)"""
    t = bas['t']; yas = (simdi - c['son']) / 3600
    kr = {}
    kr['guncellik'] = 10 if yas <= 3 else 8.5 if yas <= 6 else 7 if yas <= 12 else 5 if yas <= 24 else 3 if yas <= 48 else 1.5
    kr['haber'] = min(10, c['h6'] * 1.6 + c['h24'] * .25 + (3 if c['kb'] >= 4 else 0) + (2 if c['resmi'] else 0))
    kr['etki'] = min(10, (6 if ETKI.search(t) else 0) + (3 if ETKI.search(metin) else 0) + (2 if 'turkiye' in c['gundem_alt'] and KURAL['gundem_guclu'].search(t) else 0))
    kr['ozgun'] = 5 + (1.5 if c['n_tr'] <= 2 and c['kb'] >= 3 else 0) - (3 if RUTIN.search(t) else 0) - (1.5 if c['kb'] >= 8 else 0) + (1 if c['farkli'] else 0)
    vur = CARPICI.findall(metin)
    kr['saskin'] = min(10, (6 if CARPICI.search(t) else 0) + min(4, len(vur)) + (1 if re.search(r'\d{2,}', t) else 0))
    kr['hikaye'] = min(10, (5 if HIKAYE.search(t) else 0) + (2 if HIKAYE.search(metin) else 0) + min(3, len(og) / 3.0))
    kr['gorsel'] = (5 if c['i'] else 0) + (2 if any(o['plat'] == 'youtube' for o in og) else 0) + (2 if c['resmi'] or len([o for o in og if o['i']]) >= 3 else 0) + (1 if re.search(r'\d', t) or c['markalar'] else 0)
    kr['dogrulama'] = 9.5 if c['kb'] >= 4 else 8 if c['kb'] == 3 else 6 if c['kb'] == 2 else (4.5 if c['resmi'] else 1.5)
    kr['turk'] = min(10, (6 if TURKIYE.search(metin) else 0) + min(3, c['n_tr'] * 1.2) + (2 if c['alanlar'] and set(c['alanlar']) & {'tekno', 'ekonomi'} and c['n_tr'] else 0))
    kr['iddiali'] = iddiali_bul(t, c['alanlar'])[1]
    kr['ilk3'] = min(10, (3 if re.search(r'\d', t) else 0) + (3 if CARPICI.search(t) else 0) + (2 if 25 <= len(t) <= 95 else 0) + (2 if len(M.varlik(t)) >= 2 else 0))
    # Viral: yalnız en az 2 bağımsız kaynakta doğrulanan konu (tek kaynaklı sızıntı/iddia öne çıkmaz); ölüm/savaş dili viral sayılmaz.
    if c['kb'] >= 2 and not HASSAS.search(t):
        kat = set(c.get('kategoriler') or [])
        kr['viral'] = (5 if VIRAL.search(t) else 0) + min(2, len(VIRAL.findall(metin)) * .5) + (2 if kat & {'viral', 'cool', 'sci'} else 0) + (1 if CARPICI.search(t) else 0)
    else:
        kr['viral'] = 0
    for a in kr: kr[a] = round(max(0, min(10, kr[a])), 1)
    p = sum(kr[k] * w for k, w, _ in KRITER) / 10.0
    # 2026-11-21: Türkiye'de cebe dokunan konu (akaryakıt, zam, indirim, vergi, maaş, faiz, kira, enerji fiyatı) Okan'ın en çok izlenen türü: ek +8
    id_kat = iddiali_bul(t, c['alanlar'])[0]
    if kr['iddiali'] >= 9 and 'cep' in id_kat: p += CEP_EK
    # 2026-11-29: 4+ bağımsız kaynakta doğrulanmış tüketici/cebe dokunan viral olaylar öne; 2 kaynaklı zayıf gündem geriye
    if c['kb'] >= 4 and TUKETICI_ETKI.search(t) and not HASSAS.search(t): p += 5
    ceza = []
    if c['kb'] == 2 and not (set(id_kat) & {'cep', 'guvenlik', 'hukuk'}) and 'siyaset' not in c['alanlar']: p -= 5; ceza.append('düşük kaynaklı zayıf konu')
    for ad, rx, d, alanlar in CEZA:
        if set(c['alanlar']) & set(alanlar) and rx.search(t) and not (ad.startswith('rutin') and carpici_gercek(t)) and not (ad in CEZA_ISTISNA and CEZA_ISTISNA[ad].search(t)):
            p -= d; ceza.append(ad)
    # Yalnız yabancı kaynaklı sızıntı/söylenti, Türkçe kaynağı olan eşdeğer konunun önüne geçmesin (hafif ceza; siyaset/spor rutinine ceza yok)
    if c['sadece_yabanci'] and IDDIA.search(t): p -= 4; ceza.append('yalnız yabancı kaynaklı sızıntı/söylenti')
    if c['kb'] < 2 and not c['resmi'] and c['plat_topluluk']: p -= 6; ceza.append('yalnız topluluk kaynağı (erken sinyal)')
    if c['kb'] < 2 and not c['resmi'] and not c['plat_topluluk']: p -= 12; ceza.append('tek bağımsız kaynak')
    # Türkiye izleyicisine uzak yabancı yerel haber: Türkçe kaynak yok, Türkiye geçmiyor, büyük ülke/lider/marka da yok
    genel = set(c['alanlar']) & {'tekno', 'yz', 'bilim', 'oyun', 'eglence', 'oto', 'siber'}
    if c['sadece_yabanci'] and not TURKIYE.search(metin) and not (c['ulkeler'] or c['liderler'] or c['markalar']) and not genel:
        p -= 15; ceza.append('Türkiye izleyicisine uzak yabancı yerel haber')
    if len(re.findall(r"\b[A-ZÇĞİÖŞÜ]{3,}\b", t)) >= 4 and len(re.findall(r"\b[A-ZÇĞİÖŞÜ]{3,}\b", t)) * 2 >= len(t.split()):
        p -= 10; ceza.append('büyük harfli tık tuzağı başlık')
    if '?' in t:
        p -= 18 + (6 if re.search(r'[:\-–—]\s*(?:peki\s+)?(?:nasıl|neden|ne\s+olacak|ne\s+oldu|kim)\s*\?\s*$', t, re.I) else 0)
        ceza.append('soru başlığı')
    if KURUMSAL_B2B.search(t) and not TURKIYE.search(t) and not TUKETICI_ETKI.search(t):
        p -= 12; ceza.append('kurumsal yönetici/B2B haberi')
    elif KURUMSAL_B2B.search(t) and re.search(r"\b(fitch|moody'?s|s&p|anal[iİ]st\w*|analyst)\b", t, re.I):
        p -= 8; ceza.append('kurumsal analiz/not tahmini')
    elen = None
    for ad, rx in ELE:
        if ad in ELE_ALAN and not set(c['alanlar']) & ELE_ALAN[ad]: continue      # maç sonucu yalnız sporda, tanıtım sayfası yalnız teknolojide elenir
        if rx.search(t): elen = ad; break
    return round(max(0, p), 1), kr, ceza, elen

REELS_ESIK = 52        # 2026-11-29: 48'den yükseltildi (alakasız/vasat gündem haberleri girmesin)
REELS_TOPLAM = 40      # 2026-11-21 (tasarım-7): daha az, daha iddialı; liste dolmazsa doldurulmaz
REELS_PROFIL = 15      # kesin sınır: bir kart dolu profile sayılmaz (kartın profil listesinden düşer)
REELS_GUC3, REELS_GUC2 = 65, 56
CEP_EK = 8
REELS_GENEL = {'apple', 'google', 'samsung', 'microsoft', 'yeni', 'new', 'turkiye', 'abd', 'trump', 'update', 'guncelleme', 'pro', 'max', 'ultra', 'son', 'dakika',
               'rusya', 'russia', 'cin', 'china', 'dunya', 'world', 'yapay', 'zeka', 'leak', 'design', 'report', 'first', 'erdogan', 'avrupa', 'europe', 'istanbul', 'ankara'}
def reels_anahtar(og, havuz=frozenset(), bas_t=''):
    """Kümenin hikâye anahtarı (2026-11-20): başlıklardaki özel adlar (Title Case ve TÜMÜ BÜYÜK başlıkların sıradan kelimeleri değil)
    ve ad çiftleri. Dönüş: (adlar, ad çiftleri). Tek ortak ad tekrar sayılmaz; ortak ad ÇİFTİ ya da ortak ad + benzer başlık sayılır."""
    ad, cift = set(), set()
    for t in ([bas_t] if bas_t else []) + [o['t'] for o in og[:8]]:
        a = {x for x in adlar(t, havuz) if x not in REELS_GENEL and not x.startswith('#')}
        a_k = a | {x for x in adlar(t, havuz) if x.startswith('#')}
        ad |= a; cift |= ad_ciftleri(a_k)
    return ad, cift

TURKIYE_SAVUNMA = re.compile(r"aselsan|roketsan|tusaş|havelsan|baykar|bayraktar|kızılelma|kizilelma|\bkaan\b|hürjet|hurjet|altay|\btcg\b|milgem|akıncı|\bsiha\b|\bİHA|(?<!tonluk )çelik kubbe(?!.{0,40}(vinç|cami))|\bssb\b|savunma sanayi|türk|turkish|turkey", re.I)
def profil_bul(c, m):
    pr = []
    a = set(c['alanlar'])
    # profil başlıkla doğrulanır: kaynağın bölümü tek başına profil açmaz
    tekno_m = (KURAL['tekno_guclu'].search(m) or KURAL['siber'].search(m) or KURAL['yz_guclu'].search(m)
               or KURAL['oyun_guclu'].search(m) or (TEKNO_COK.search(m) and not (SUC_BAGLAM.search(m) and not KURAL['siber'].search(m))))
    if a & {'tekno', 'siber', 'yz', 'oyun'} and tekno_m: pr.append('teknoloji')
    if 'gundem' in a or ('ekonomi' in a and ('teknoloji' not in pr or TURKIYE.search(m))): pr.append('gundem')
    if 'siyaset' in a and KURAL['siyaset'].search(m): pr.append('siyaset')
    if 'spor' in a and KURAL['spor_guclu'].search(m): pr.append('spor')
    alt = []
    if 'bilim' in a: alt.append('bilim')
    if 'siber' in a: alt.append('siber')
    if 'yz' in a: alt.append('yz')
    if 'oyun' in a: alt.append('oyun')
    if 'oto' in a: alt.append('oto'); pr = pr or ['teknoloji']
    # savunma: yerli şirket/ürün haberi teknoloji, diğerleri (tedarik, uluslararası) gündem profiline
    if 'savunma' in a:
        alt.append('savunma')
        if not pr: pr = ['teknoloji'] if KURAL['savunma_guclu'].search(m) and TURKIYE_SAVUNMA.search(m) else ['gundem']
    if 'ekonomi' in a: alt.append('ekonomi')
    if 'eglence' in a and not pr: pr.append('gundem')
    if c['_kr']['saskin'] >= 7 and ('bilim' in a or 'eglence' in a or 'oto' in a or c['kb'] >= 3): alt.append('ilginc')
    if not pr: pr.append('gundem')
    return pr, alt

ACI = [
 (lambda c, m: 'siber' in c['alanlar'], 'Uyarı odaklı: ne oldu → kim etkileniyor → şimdi ne yapmalı (3 adım)'),
 (lambda c, m: bool(re.search(r'fiyat|zam\b|maaş|vergi|faiz|kira|akaryakıt|price|tax|salary', m, re.I)), 'Cebe etkisi: sayıyı ver → kimin cebini ne kadar etkiliyor → ne yapılabilir'),
 (lambda c, m: 'spor' in c['alanlar'], 'Anın hikâyesi: sonuç/karar önce → perde arkası → kimin kaybettiği/kazandığı'),
 (lambda c, m: 'siyaset' in c['alanlar'], 'Tarafsız özet: kim ne dedi → ne değişiyor → Türkiye için sonucu (yorumsuz, kaynaklı)'),
 (lambda c, m: 'tekno' in c['alanlar'] and 'yz' in c['alt'].get('tekno', []), 'Yapay zekâ neden önemli: tek çarpıcı örnek → gündelik hayata etkisi → riskler'),
 (lambda c, m: 'bilim' in c['alanlar'], 'Merak anlatısı: şaşırtıcı bulgu → nasıl bulundu → hâlâ bilinmeyenler'),
 (lambda c, m: bool(IDDIA.search(m)), 'Doğrulama odaklı: iddia → neyin kanıtlandığı → neyin henüz belli olmadığı'),
 (lambda c, m: True, 'Ters köşe: herkesin bildiği → şaşırtan ayrıntı → ne anlama geliyor'),
]
def kisa_baslik(t, n=62):
    t = re.sub(r'\s+', ' ', t).strip(' .')
    return t if len(t) <= n else t[:n - 1].rsplit(' ', 1)[0] + '…'

ACI_ON = {ad: on for ad, on, _, _ in IDDIALI}
ACI_ON['devler'] = 'Devler karşı karşıya'
# Başlık zaten aynı kelimeyi söylüyorsa ("Rekor: … rekor") ikinci önek kullanılır.
ACI_KELIME = {'rekor': re.compile(r"\brekor", re.I), 'ilk': re.compile(r"\bilk (kez|defa)\b", re.I), 'tartisma': re.compile(r"\btartışma", re.I), 'hukuk': re.compile(r"\byasa(k|ğ)|\bdava", re.I)}
ACI_ON2 = {'rekor': 'Kırılan eşik', 'ilk': 'Tarihî adım', 'tartisma': 'Gerilim yükseliyor', 'hukuk': 'Hukuki düğüm'}
# Güçlü önek yalnız kendi kelime sınıfı eşleşirse; yoksa daha yumuşak (başlıktan fazlasını iddia etmeyen) önek.
ACI_GUCLU = {'cep': re.compile(r"\b(tl|lira\w*|türkiye\w*|emekli\w*|asgari|memur\w*|sgk|akaryakıt\w*|benzin\w*|motorin\w*|mazot|lpg|doğal ?gaz\w*|elektri\w*|kira\w*|maaş\w*|zam\w*|kdv|ötv|harç\w*|fatura\w*|ücret\w*|kredi kartı|pasaport|ehliyet|mtv|tarife\w*|indirim\w*|hibe\w*)\b", re.I),
             'tartisma': re.compile(r"\b(tepki\w*|tartışma\w*|polemik\w*|skandal\w*|boykot\w*|protesto\w*|backlash|outrage|controvers\w*|fury|boycott\w*|protest\w*|slam(s|med)?)\b", re.I),
             'rekor': re.compile(r"\b(rekor\w*|record(-breaking)?|all-time high|tarihi zirve\w*|tarihin(in)? en büyü\w*|biggest ever|largest ever)\b", re.I)}
ACI_YUMUSAK = {'cep': 'Para gündemi', 'tartisma': 'Gerilimli gündem', 'rekor': 'Büyük para'}
ACI_SIRA = ['cep', 'hukuk', 'guvenlik', 'devler', 'tartisma', 'rekor', 'ilk', 'bilim', 'buyuk_mac', 'turkiye']
ACI_BAS = re.compile(r"^\s*(son dakika|flaş|flas|breaking|rekor|ilk kez|şok|sok|resmen|müjde|dikkat|uyarı)\s*[:!|\-–]+\s*", re.I)
ACI_SINIR = 90
def aci_temiz(t, kaynaklar=()):
    """Başlığı açı cümlesine hazırlar: kaynak eki (' - GSMArena.com news'), boru ile ayrılmış künye ve baştaki 'SON DAKİKA:' gibi etiket atılır. Yeni kelime/sayı eklenmez."""
    t = re.sub(r'\s+', ' ', t or '').strip()
    parca = re.split(r'\s+[|]\s+', t)
    t = parca[0] if len(parca[0]) >= 25 else ' | '.join(parca[:2])
    m = re.search(r'\s[-–—]\s([^-–—]{2,45})$', t)
    if m and (re.search(r'\.(com|net|org|tr)\b|\bnews\b|\bhaber', m.group(1), re.I) or any(k and k.lower() in m.group(1).lower() for k in kaynaklar)): t = t[:m.start()]
    for _ in range(2): t = ACI_BAS.sub('', t)
    t = re.sub(r'\s*[:\-–—]\s*(?:peki\s+)?(?:nasıl|neden|ne\s+olacak|ne\s+oldu|kim)\s*\??\s*$', '', t, flags=re.I)
    t = t.replace('?', '')
    return t.strip(' .:;,-–')

ACI_YETIM = re.compile(r"^(\d[\d.,]*%?|%\d[\d.,]*|yüzde|bin|milyon|milyar|trilyon|ve|ile|ama|için|da|de|ki|bir|the|and|of|to|a|an|in|on|for|with|after|as|by)$", re.I)
def aci_kisalt(t, n):
    """n karakteri aşan başlığı önce ':' / ',' / ' – ' sınırında keser (en az 30 karakter kalıyorsa), olmazsa kelimede; sonda sayı, birim ya da bağlaç yetim kalmaz."""
    for m in reversed(list(re.finditer(r'\s*[:;,–—]\s+|[.!?]\s+', t[:n + 1]))):
        if 30 <= m.start() <= n: return t[:m.start()].rstrip(' .:;,-–')
    w = t[:n - 1].split(' ')
    if len(w) > 1: w = w[:-1]
    while len(w) > 3 and ACI_YETIM.match(w[-1].strip('.,:;')): w.pop()
    return ' '.join(w).rstrip(' .:;,-–') + '…'

def aci_etiket_bul(c, bas):
    """Açının yalnız öneki (ör. 'Kırılan eşik', 'Cebinize dokunuyor'); kartta `aci_etiket` olarak da yazılır."""
    kat, _ = iddiali_bul(bas['t'], c['alanlar'])
    ad = next((a for a in ACI_SIRA if a in kat), None)
    if 'spor' in c['alanlar'] and 'buyuk_mac' in kat: ad = 'buyuk_mac'
    if ad in ACI_GUCLU and not ACI_GUCLU[ad].search(bas['t']): on = ACI_YUMUSAK[ad]
    elif ad: on = ACI_ON2[ad] if ad in ACI_ON2 and ACI_KELIME[ad].search(bas['t']) else ACI_ON[ad]
    elif c['kb'] >= 8: on = 'Neden herkes bunu konuşuyor'
    else: on = 'Gündemde'
    return on

def aci_konu(c):
    """Türkçe başlığı olmayan kart için kısa Türkçe konu adı: alt etiket adı (ALT_AD) ya da alan adı; varsa en çok 2 marka/kişi adı."""
    ad = next((ALT_AD[x] for a in c['alanlar'] for x in (c.get('alt') or {}).get(a, []) if x in ALT_AD), None) or next((ALAN_AD[a] for a in c['alanlar'] if a in ALAN_AD), 'Dünya gündemi')
    ozel = [x.title() for x in (c.get('markalar') or []) + (c.get('liderler') or [])][:2]
    return ad + (' (%s)' % ', '.join(ozel) if ozel else '')

def aci_uret(c, bas):
    """Tek, kısa, iddialı açı cümlesi (2026-11-21). Kategori ve metin yalnız kartın BAŞLIĞINDAN gelir; etiket + kısaltılmış başlık.
    Başlık Türkçe değilse (Türkçe kaynak yoksa baş haber de yabancıdır) gövde çevrilmez: etiket + Türkçe konu adı (aci_konu).
    Sayı uydurmaz: başlıkta olmayan sayı yazılmaz, kaynak sayısı gibi hesaplanan değerler de eklenmez. En çok ACI_SINIR karakter."""
    on = aci_etiket_bul(c, bas)
    if bas.get('dil', 'tr') != 'tr': return ('%s: %s' % (on, aci_konu(c)))[:ACI_SINIR]
    govde = aci_temiz(bas['t'], c.get('kaynaklar') or ())
    n = ACI_SINIR - len(on) - 2
    if len(govde) > n: govde = aci_kisalt(govde, n)
    return '%s: %s' % (on, govde)

def guc_bul(p):
    """Puan dilimi -> 1-3 (3 = en güçlü). Dilimler 21.11.2026 canlı veri dağılımına göre seçildi."""
    return 3 if p >= REELS_GUC3 else 2 if p >= REELS_GUC2 else 1

_HOOK_AYLAR = r"(?:ocak|şubat|mart|nisan|may[ıiI]s|haz[ıiI]ran|temmuz|ağustos|eylül|ek[ıiI]m|kas[ıiI]m|aral[ıiI]k|january|february|march|april|may|june|july|august|september|october|november|december)"
_HOOK_SAYI_RX = re.compile(
    r"(?:\d[\d.,]*\s+(?:trilyon|milyar|milyon)\s+\d[\d.,]*\s+bin(?:\s+(?:tl|lira\w*|dolar\w*|euro\w*|avro\w*|sterlin\w*))?|"
    r"\d[\d.,]*\s+bin\s+\d+(?:\s+(?:tl|lira\w*|dolar\w*|kişi\w*|araç\w*|cihaz\w*))?|"
    r"yüzde\s+\d[\d.,]*|%\s?\d[\d.,]*|\d[\d.,]*\s?%|"
    r"[\$€£]\s?\d[\d.,]*(?:\s?(?:trillion|billion|million|thousand|bn|m))?\b|"
    r"\d[\d.,]*\s?(?:(?:trilyon\w*|milyar\w*|milyon\w*|bin(?:[iıuü]n?|e|de|den|lik)?\b)(?:\s+(?:tl|lira\w*|dolar\w*|euro\w*|avro\w*|sterlin\w*))?|tl\b|lira\w*|dolar\w*|euro\w*|avro\w*|sterlin\w*|tümen\w*|kişi\w*|yaralı\w*|şehit\w*|ölü\b|öğretmen\w*|asker\w*|şüpheli\w*|gözaltı\w*|tutuklu\w*|saat\w*|gün\w*|yıl\w*|ilde?\b|ilçe\w*|km\b|gb\b|tb\b|ghz\b|mhz\b|puan\w*|gol\b|percent\b|trillion\b|billion\b|million\b|tracks?\b|hours?\b|days?\b|years?\b)|"
    r"\d[\d.,]*\s+(?!" + _HOOK_AYLAR + r"\b)[A-Za-zÇĞİÖŞÜçğıöşü]{2,15}\s+(?:asker\w*|kişi\w*|öğretmen\w*|öğrenci\w*|çalışan\w*|vatandaş\w*|yaralı\w*|şüpheli\w*|araç\w*|uçak\w*))",
    re.I,
)
_HOOK_SAYI_EK = [
    (re.compile(r'\blira(?:yı|ya|nın|lık|dan|da)\b', re.I), 'lira'),
    (re.compile(r'\bdolar(?:ı|a|ın|lık|dan|da)\b', re.I), 'dolar'),
    (re.compile(r'\beuro(?:yu|ya|nun|luk|dan|da)\b', re.I), 'euro'),
    (re.compile(r'\bavro\w*\b', re.I), 'euro'),
    (re.compile(r'\bsterlin(?:i|e|in|lik|den|de)\b', re.I), 'sterlin'),
    (re.compile(r'\btrilyon(?:u|a|un|luk)\b', re.I), 'trilyon'),
    (re.compile(r'\bmilyar(?:ı|a|ın|lık)\b', re.I), 'milyar'),
    (re.compile(r'\bmilyon(?:u|a|un|luk)\b', re.I), 'milyon'),
    (re.compile(r'\bbin(?:[iıuü]n?|e|de|den|lik)\b', re.I), 'bin'),
    (re.compile(r'\bsaat(?:lik|e|ten|i)\b', re.I), 'saat'),
    (re.compile(r'\bgün(?:lük|e|de|den)\b', re.I), 'gün'),
    (re.compile(r'\byıl(?:lık|ı|a|da)\b', re.I), 'yıl'),
    (re.compile(r'\baraçlık\b', re.I), 'araç'),
    (re.compile(r'\btrillion\b', re.I), 'trilyon'),
    (re.compile(r'\bbillion\b|\bbn\b', re.I), 'milyar'),
    (re.compile(r'\bmillion\b', re.I), 'milyon'),
    (re.compile(r'\bthousand\b', re.I), 'bin'),
    (re.compile(r'\bpercent\b', re.I), 'yüzde'),
    (re.compile(r'\bhours?\b', re.I), 'saat'),
    (re.compile(r'\bdays?\b', re.I), 'gün'),
    (re.compile(r'\byears?\b', re.I), 'yıl'),
    (re.compile(r'\btracks?\b', re.I), 'parça'),
]
_HOOK_EMOJI = re.compile(r'[\U00010000-\U0010ffff\u2600-\u27bf]+')
_HOOK_YASAK = re.compile(r'\b(?:son dak[iİ]ka(?:\s+haber(?:ler)?[iİ]?)?(?=\s*[:!|,….\-–—])|flaş(?=\s*[:!|])|flas(?=\s*[:!|])|şok|inanamayacaks[ıiI]n[ıiI]z|arkadaşlar|beğenmey[iİ] unutmay[ıiI]n)\b[:!|,….\s\-–—]*', re.I)
_HOOK_DOLGU = re.compile(r'^(?:işte\s+(?:detaylar|o\s+\w+|yeni\s+rakam|ayrıntılar)|peki\s+(?:nasıl|neden|ne\s+olacak))[\s.!]*$', re.I)
# Soru kipi: başlıktaki '?' düşse bile soru cümlesi düz cümleye çevrilip açılış yapılmaz.
_HOOK_SORU = re.compile(r'\bne (?:kadar|zaman)\b|\bnasıl\b|\bneden\b|\bm[ıiİuü](?:y[dm][ıiuü])?\b', re.I)
# Açılış cümlesine alınmayan ifadeler: cümle düzeltilmez, tümüyle atlanır (haberin sözü değiştirilmez).
_HOOK_RED = re.compile(r'\bşok|\bsana\b|son dak[iİ]ka|\bfla[sş]\b|inanamayacaks|arkadaşlar|beğenmey', re.I)

def _hook_sayi_bul(s):
    if not s: return None
    for m in _HOOK_SAYI_RX.finditer(s):
        raw = re.sub(r'\s+', ' ', m.group(0)).strip(' .,;:')
        if re.fullmatch(r'(?:19|20)\d\d\s+(?:yıl\w*|years?)', raw, re.I): continue
        if re.fullmatch(r'\d+\s*' + _HOOK_AYLAR + r'\w*', raw, re.I): continue
        if raw.startswith('$'):
            raw = raw[1:].strip() + ' dolar'
        elif raw.startswith('€'):
            raw = raw[1:].strip() + ' euro'
        elif raw.startswith('£'):
            raw = raw[1:].strip() + ' sterlin'
        elif raw.startswith('%'):
            raw = 'yüzde ' + raw[1:].strip()
        elif raw.endswith('%'):
            raw = 'yüzde ' + raw[:-1].strip()
        for rx, rep in _HOOK_SAYI_EK:
            raw = rx.sub(rep, raw)
        raw = re.sub(r'\s+', ' ', raw).strip()
        if len(raw.split()) <= 5:
            return raw
    return None

def _hook_temiz(t, kaynaklar=()):
    s = _HOOK_EMOJI.sub(' ', t or '')
    s = aci_temiz(s, kaynaklar)
    for _ in range(2):
        s = re.sub(r'\s*[-–|]\s*(?:ihlas haber ajans[ıiI]|anadolu ajans[ıiI]|spor haberleri|aa|iha|İha|dha|anka|galatasaray|fenerbahçe|beşiktaş|trabzonspor)\s*$', '', s, flags=re.I)
    s = _HOOK_YASAK.sub('', s)
    s = re.sub(r'^\s*(?:işte|peki)\s+', '', s, flags=re.I)
    s = re.sub(r'([:!—–|]\s*)(?:işte|peki)\s+', r'\1', s, flags=re.I)
    return re.sub(r'\s+', ' ', s).strip(' .:;,-–|')

_HOOK_FIILLER = (r"oldu|olacak|geldi|geliyor|gelecek|başladı|başlıyor|bitti|bitiyor|arttı|artıyor|düştü|düşüyor|yükseldi|yükseliyor|"
    r"verildi|verilecek|yapıldı|yapılacak|alındı|alınacak|edildi|edilecek|açıklandı|netleşti|belirlendi|görüşülecek|"
    r"yasaklandı|yasakladı|kapatıldı|kapatılacak|sızdı|sızdırıldı|tanıtıldı|duyuruldu|çıktı|girdi|görüldü|gördü|"
    r"kırdı|kazandı|kaybetti|yenildi|yendi|geçti|bildirdi|paylaştı|yayınlandı|değişti|bekleniyor|planlanıyor|etkiliyor|"
    r"sürüyor|girebiliyor|yapacağız|edecek|ediyor|kalacak|ödenecek|kesilecek|yapmıştı|sakatlan\w*|edemedi|amadı|bıraktı|itiraf etti|karar aldı")
_HOOK_FIIL = re.compile(r"\b(?:" + _HOOK_FIILLER + r")\b", re.I)
_HOOK_FIIL_VAR = re.compile(
    r"\b(?:" + _HOOK_FIILLER + r")\b|"
    r"\b(?:açıklama\w*|karar\w*|tepki\w*|yasak\w*|zam\w*|indirim\w*|kota\w*|rekor\w*|ceza\w*|işlem\w*|soruşturma\w*|tartışma\w*|"
    r"operasyon\w*|dava\w*|kriz\w*|uyarı\w*|sızıntı\w*|katılım\w*|ihracat\w*|maliyet\w*|ücret\w*|fiyat\w*|vergi\w*|"
    r"maaş\w*|destek\w*|hibe\w*|gelişme\w*|duyuru\w*|jest\w*|tasarrufu\w*)\b",
    re.I,
)
_HOOK_BIRIM = re.compile(r'\b\d+(?:[.,]\d+)?\s*(?:%|tl|lira|dolar|euro|avro|sterlin|bin|milyon|milyar|trilyon)\b', re.I)

def _fiilli(p):
    return bool(_HOOK_FIIL.search(p) or _CUMLE_SONU.search(p))

def _hook_parcalar(temiz_t):
    """Başlıktan tek başına söylenebilecek cümleler. Bölünen başlıkta yalnız fiilli parçalar alınır; konuşanı ya da
    'iddia' kaydını düşürecek bölme yapılmaz. Uygun parça yoksa başlığın tamamı (olay/rakam bildiriyorsa) tek adaydır."""
    out = []
    bol = re.split(r'(\s*(?::\s+|!\s+|\s+\|\s+|\s+[–—]\s+|\.\.\.\s*))', temiz_t)
    parcalar, ayraclar = bol[0::2], [''] + bol[1::2]
    if len(parcalar) > 1 and not IDDIA.search(temiz_t):
        for i, (p, ayrac) in enumerate(zip(parcalar, ayraclar)):
            p = re.sub(r'^\s*(?:işte|peki)\s+', '', p, flags=re.I).strip(' .:;,-–|')
            if not p or '?' in p or _HOOK_DOLGU.match(p) or not _fiilli(p): continue
            if p[0] in '"“\'‘«': continue                                                    # bağlamsız alıntı
            if ':' in ayrac and len(parcalar[i - 1].split()) <= 3 and not _fiilli(parcalar[i - 1].strip()): continue   # "Ad Soyad: ..." konuşanı düşürmez
            if i == 0 and ':' in temiz_t and len(p.split()) <= 4 and re.search(r'(?:m[ıiuü]şt[ıiuü]|yordu)$', p, re.I): continue
            if len(p.split()) >= 3: out.append(p)
    if not out:
        t = temiz_t.strip(' .:;,-–|')
        if '?' not in t and not _HOOK_DOLGU.match(t) and not re.search(r'\s\|\s', t) and (_HOOK_FIIL_VAR.search(t) or _HOOK_BIRIM.search(t) or _CUMLE_SONU.search(t)):
            out.append(t)
    return out

def _turkce_mi(s):
    if not s: return False
    tr_harf = bool(re.search(r'[çğıöşüÇĞİÖŞÜ]', s))
    yab_stop = len(re.findall(r'\b(?:the|and|with|from|that|this|which|would|could|should|und|der|die|das|mit|für|von|ein|eine|para|con|los|las|una|que|por|een|het|van)\b', s, re.I))
    if not tr_harf and yab_stop >= 2: return False
    return tr_harf or bool(re.search(r'\b(?:ve|ile|için|bir|olan|oldu|göre|kadar|yüzde|lira|milyon|milyar|bin|tl)\b', s, re.I))

_SOK_EK = {'u': 'gelişmesi', 'un': 'gelişmenin', 'unu': 'gelişmeyi', 'una': 'gelişmeye', 'unda': 'gelişmede', 'undan': 'gelişmeden', 'ları': 'gelişmeleri', 'ların': 'gelişmelerin', 'lara': 'gelişmelere', 'lardan': 'gelişmelerden', 'a': 'gelişmeye', 'ta': 'gelişmede', 'tan': 'gelişmeden', 'lar': 'gelişmeler'}
def _tr_ilk_buyuk(s):
    if not s: return s
    if s[0] in '"\'“«(' and len(s) > 1 and s[1].islower():
        return s[0] + _tr_ilk_buyuk(s[1:])
    if not s[0].islower(): return s
    if s[0] == 'i': return 'İ' + s[1:]
    if s[0] == 'ı': return 'I' + s[1:]
    return s[0].upper() + s[1:]

def _hook_noktala(s):
    s = re.sub(r'[?…]+|\.{2,}', '', s or '')
    s = _HOOK_YASAK.sub('', s)
    s = re.sub(r'\bşok(u|un|unu|una|unda|undan|ları|ların|lara|lardan|a|ta|tan|lar)\b', lambda m: _SOK_EK.get(m.group(1).translate(M.TR).lower(), 'gelişme'), s, flags=re.I)
    s = re.sub(r'\bşok\w*\b', 'gelişme', s, flags=re.I)
    s = re.sub(r'\bsana\b', 'size', s, flags=re.I)
    s = re.sub(r'\s+', ' ', s).strip(' ,;:-–|')
    s = _tr_ilk_buyuk(s)
    if s and s[-1] not in '.!': s += '.'
    return s

def hook_uret(c, bas, ayrinti):
    """En çok 3 açılış cümlesi (3-10 sözcük, soru yok). Her biri haberin başlığından ya da özet cümlesinden alınır;
    şablon dolgu, uydurma sayı/iddia yoktur. Uygun cümle yoksa liste kısa ya da boştur. Yabancı başlığa açılış üretilmez."""
    if bas.get('dil', 'tr') != 'tr': return []
    temiz_t = _hook_temiz(bas['t'], c.get('kaynaklar') or ())
    adaylar = _hook_parcalar(temiz_t)
    s_t = _hook_sayi_bul(temiz_t)
    if s_t:                                                      # somut rakam taşıyan parça öne
        rakam = re.findall(r'\d+', s_t)
        adaylar.sort(key=lambda p: not all(d in p for d in rakam))
    if ayrinti and _turkce_mi(ayrinti):
        ay = ayrinti.strip()
        kes = [0] + [m.start() + 1 for m in re.finditer(r'([.!])\s+(?=[A-ZÇĞİÖŞÜ0-9"\'“«(])', ay)
                     if not (m.group(1) == '.' and re.search(r'\b(?:\d{1,2}|Dr|Prof|Doç|Av)$', ay[:m.start()]))] + [len(ay)]
        adaylar += [p for p in (ay[a:b].strip() for a, b in zip(kes, kes[1:])) if re.search(r'[.!]["\'”’)]*$', p)]
    h = []
    anahtar = lambda x: ' '.join(re.findall(r'\w+', x.translate(M.TR).lower()))
    sorular = [anahtar(q) for q in re.findall(r'[^.!?:|]+\?', bas['t'])]
    for p in adaylar:
        if '?' in p or '…' in p or '...' in p or _HOOK_RED.search(p) or _HOOK_SORU.search(p) or SEO_METIN.search(p) or anahtar_yigini(p) or BOS_CUMLE.search(p): continue
        if any(q and (q in anahtar(p) or anahtar(p) in q) for q in sorular): continue
        x = _hook_noktala(p)
        if not 3 <= len(x.split()) <= 10 or any(anahtar(x) in anahtar(y) or anahtar(y) in anahtar(x) for y in h): continue
        h.append(x)
        if len(h) == 3: break
    return h

def reels_cekimi(c, bas, hook, metin):
    """Yayına yönelik olgu üretmeden konuya uygun bir dikey video planı verir."""
    t = _hook_temiz(bas['t'], c.get('kaynaklar') or ())
    alan = set(c['alanlar'])
    konular = set(iddiali_bul(t, alan)[0])
    hassas = bool(HASSAS.search(t)) and not ('siber' in alan and 'guvenlik' in konular)
    iddia = bool(IDDIA.search(metin)) or c['kanit'] == 'iddia'
    arastirma = c['kanit'] == 'on-calisma'
    teyit = iddia or arastirma or (c['kb'] < 2 and not c['resmi']) or c['plat_topluluk']
    baglam_gerekli = ':' in t or '?' in t
    if hassas:
        format_ad = 'Kaynaklı zaman çizelgesi'
        sahne = 'Olay yerini sade bir haritada gösterin. Tarihi ve gelişmeleri kaynak adıyla sıraya dizin.'
        kapanis = 'Kaynağın doğruladığı son bilgiyi tarih ve saatle verin.'
    elif 'cep' in konular:
        format_ad = 'Cebe etkisi'
        sahne = 'Haberde iki karşılaştırılabilir tutar varsa yan yana gösterin. Tutarın birimini ve hangi dönem için geçerli olduğunu ekrana yazın.'
        kapanis = 'Değişiklik kimleri kapsıyorsa o grubu ve yürürlük tarihini verin.'
    elif 'hukuk' in konular:
        format_ad = 'Karar ve kapsamı'
        sahne = 'Kararın veya teklifin ilgili satırını işaretleyin. Belgenin durumunu, tarihini ve kapsamını ekranda gösterin.'
        kapanis = 'Uygulamanın başlayacağı tarih veya sıradaki resmî adımı kaynakla gösterin.'
    elif 'guvenlik' in konular and alan & {'tekno', 'yz', 'siber'}:
        format_ad = 'Kim etkileniyor?'
        sahne = 'Etkilenen ürünü ve sürümü duyurudan gösterin. Varsa üreticinin yayımladığı güncelleme veya koruma adımını ekrana alın.'
        kapanis = 'İzleyicinin kendi cihazında hangi ayarı veya sürümü kontrol edebileceğini söyleyin.'
    elif alan & {'tekno', 'yz', 'oto', 'oyun', 'siber'}:
        format_ad = 'Ekranda göster'
        sahne = 'Özelliğe erişiminiz varsa kendi ekran kaydınızla farkı gösterin. Kaynağa dayanıyorsanız duyurunun ilgili satırını işaretleyin.'
        kapanis = 'Hangi cihaz, sürüm veya pazarı kapsadığını kaynakta yer aldığı ölçüde söyleyin.'
    elif 'spor' in alan:
        format_ad = 'Kırılma anı'
        sahne = 'Haberin anlattığı anı saha şeması veya zaman çizelgesiyle gösterin. Yayın görüntüsü kullanacaksanız izin durumunu kontrol edin.'
        kapanis = 'Haberde açıklanan sonucu veya sonraki karşılaşmayı kaynakla verin.'
    elif 'bilim' in alan:
        format_ad = 'Bulgu ve sınırı'
        sahne = 'Çalışmada neyin ölçüldüğünü tek bir grafikle gösterin. Örneklem ve ölçüm koşullarını ekrana yazın.'
        kapanis = 'Araştırmacıların belirttiği kapsam ve sınırlardan birini söyleyin.'
    elif konular & {'rekor', 'ilk'} or c['_kr'].get('viral', 0) >= 6:
        format_ad = 'Görüntüyle aç'
        sahne = 'Gelişmeyi en iyi anlatan izinli kareyle açın. Rekor söz konusuysa ölçütün ne olduğunu ve önceki değeri kaynağından gösterin.'
        kapanis = 'İzleyicinin gördüğü ayrıntının hangi koşullarda geçerli olduğunu söyleyin.'
    else:
        format_ad = 'Ne değişti?'
        sahne = 'Kaynakta yer alan önceki durum ile yeni gelişmeyi iki kısa ekran yazısıyla gösterin.'
        kapanis = 'Haberde yer alan bir sonucu veya takip edilecek sonraki adımı verin.'

    yabanci = bas.get('dil', 'tr') != 'tr'
    if teyit:
        acilis = ('Haberde aktarılanlar için hangi kanıt gösteriliyor?' if hassas else
                  'Bu iddianın dayanağı ne?' if iddia else
                  'Bu ön çalışma tam olarak neyi ölçtü?' if arastirma else
                  'Kaynak bu gelişme hakkında ne bildiriyor?')
        kapanis = 'Kaynakla desteklenen ayrıntıyı ve açık kalan noktayı ayrı cümlelerle verin.'
    elif baglam_gerekli:
        # Konuşmacı veya ihtimal belirten önek düşerse açılışın anlamı değişebilir.
        acilis = t
    else:
        acilis = hook or ''
    if yabanci: acilis = ''                      # Türkçe başlık yoksa açılış uydurulmaz; arayüz boş alanı gizler
    if yabanci:
        asamalar = [dict(baslik='Kaynak başlığı', metin=t),
                    dict(baslik='Açılış', metin=acilis),
                    dict(baslik='Türkçe anlatım', metin='Kaynak başlığındaki kapsamı ve ihtimal dilini koruyun.')]
    else:
        asamalar = [dict(baslik='Açılış', metin=acilis)]
    asamalar.extend([dict(baslik='Görüntü', metin=sahne), dict(baslik='Kapanış', metin=kapanis)])
    return dict(format=format_ad, teyit=teyit, alternatif=not (teyit or baglam_gerekli), asamalar=asamalar)

def ayrinti_cumle(o):
    """Bir haberin özetinden ilk cümle: HTML, künye (başlık/tarih/kaynak adı) ve baştaki tarih temizlenir."""
    x = cumle(ozet_temiz(o['s'], o.get('t', ''), o.get('kaynak', '')))
    x = re.sub(r'^\s*\d{1,2}[./]\d{1,2}[./]\d{4}\s*', '', x).strip(' -–·')
    # kesilmemiş (kısa) özetin noktası unutulmuş yüklemle biten cümlesi tam sayılır
    if x and len(o['s']) < 195 and o['s'].rstrip().endswith(x) and _CUMLE_SONU.search(x) and x[-1] not in '.!?"\'”’)': x += '.'
    return x

def reels_kart(c, og, bas, simdi):
    metin = ' '.join(o['t'] + ' ' + o['s'][:100] for o in og)
    kr = c['_kr']; p = c['r']
    yas_saat = (simdi - c['ilk']) / 3600
    k_ad = lambda: ', '.join(c['kaynaklar'][:3])
    # çarpıcı ayrıntı: sayı/rekor/ilk içeren cümle; Türkçe başlıkta önce Türkçe özetler aranır ve ortak kök şartı aranır
    bt = {M.kok(w) for w in M.sozcuk(bas['t'])}
    tr_dil = bas.get('dil', 'tr') == 'tr'
    bas_kulupler = canon_bul(bas['t']) & {'galatasaray', 'fenerbahce', 'besiktas', 'trabzonspor', 'real', 'barcelona'}
    def yeni_mi(x):
        if not x or len(x) < 25: return False
        if not tam_cumle(x) or not _turkce_mi(x) or SEO_METIN.search(x) or anahtar_yigini(x) or BOS_CUMLE.search(x): return False
        if re.match(r'^işte\b', x, re.I) and len(x) < 45 and not re.search(r'\d', x): return False
        if bas_kulupler and not (canon_bul(x) & bas_kulupler): return False
        xt = {M.kok(w) for w in M.sozcuk(x)}
        if not xt: return False
        ort = len(xt & bt)
        if tr_dil:
            # Tarih, fiyat ve ölçü birimleri bağımsız bir konu eşleşmesi değildir.
            genel = {M.kok(w) for w in M.sozcuk('ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık güncel fiyatları lira milyon yeni bugün geldi son')}
            if not any(k not in genel and len(k) >= 3 and k.isalpha() for k in xt & bt): return False
        return ort / max(1, len(xt | bt)) < .5          # başlığı tekrarlayan cümle ayrıntı değildir
    # yalnız Türkçe haberlerin özet cümlesi; yoksa tam cümle biçimindeki farklı bir Türkçe başlık; o da yoksa boş (dolgu metni yazılmaz)
    ozetler = [(o, ayrinti_cumle(o)) for o in og if o.get('dil', 'tr') == 'tr' and o['s']]
    # başlıkla en çok örtüşen cümle öne (kümenin kıyısındaki başka olayın cümlesi seçilmesin); rakam/rekor ve temsilci haber artı puan
    def skor(p):
        o, x = p
        return (len({M.kok(w) for w in M.sozcuk(x)} & bt) + (1.5 if CARPICI.search(x) or re.search(r'\d{2,}', x) else 0)
                + (2 if o.get('l') == bas.get('l') else 0))
    aday = [x for _, x in sorted((p for p in ozetler if yeni_mi(p[1])), key=skor, reverse=True)]
    if not aday:
        for f in c['farkli']:
            t = baslik_temiz(metin_temiz(f['t'])).strip(' -–·|')
            if not _CUMLE_SONU.search(t): continue
            x = t if t[-1] in '.!"\'”’)' else t + '.'
            if x[-1] not in '.!': x += '.'
            if yeni_mi(x): aday.append(x); break
    ayrinti = aday[0] if aday else ''
    neden = []
    neden.append('%d bağımsız kaynak yazdı' % c['kb'] if c['kb'] >= 2 else 'şu an tek kaynak var')
    if c['h6'] >= 2: neden.append('son 6 saatte %d haber' % c['h6'])
    if c['yog'] > 0: neden.append('yoğunluk önceki döneme göre +%d%%' % c['yog'])
    neden.append('ilk haber %s önce' % ('%d dk' % int(yas_saat * 60) if yas_saat < 1 else '%d saat' % yas_saat if yas_saat < 48 else '%d gün' % (yas_saat // 24)))
    tr = 'Haber Türkiye bağlantısı içeriyor' if TURKIYE.search(metin) else ('Türkçe kaynaklar da yazıyor (%d)' % c['n_tr'] if c['n_tr'] else 'Akış henüz Türkçe kaynak bulmadı')
    if c['kb'] >= 2:
        dog = '%d bağımsız kaynak yazdı (%s%s)' % (c['kb'], ', '.join(c['kaynaklar'][:4]), '…' if len(c['kaynaklar']) > 4 else '')
    elif c['resmi']:
        dog = 'Resmî kaynaktan; ikinci bağımsız haber bekleniyor'
    else:
        dog = 'DOĞRULANMADI: tek kaynak (%s)' % k_ad()
    gor = []
    if c['i']: gor.append('haber görseli var')
    yt = [o for o in og if o['plat'] == 'youtube']
    if yt: gor.append('YouTube videosu: %s' % yt[0]['kaynak'])
    if c['resmi']: gor.append('resmî kaynak görsel/video paylaşmış olabilir (lisansı kontrol edin)')
    if not gor: gor.append('hazır görsel yok; ekran kaydı, grafik veya stok malzeme gerekir')
    if re.search(r'\d', bas['t']): gor.append('ekran yazısı için somut rakam var')
    if c['markalar'] or (set(c['alanlar']) & {'tekno', 'oto', 'oyun', 'yz'}): gor.append('ürün/ekran görüntüsü uygun')
    risk = []
    if c['kb'] < 2: risk.append('Tek kaynak: yayından önce ikinci kaynak bulun')
    if IDDIA.search(metin): risk.append('İddia/sızıntı dili: "iddia ediliyor" çerçevesi kullanın')
    if HASSAS.search(metin): risk.append('Hassas içerik (şiddet/ölüm): şiddet görüntüsü kullanmayın, mağdur kimliği vermeyin')
    if c['kanit'] == 'on-calisma': risk.append('Ön çalışma (hakem denetimi yok): kesin bulgu gibi sunmayın')
    if c['kanit'] == 'basin-bulteni': risk.append('Basın bülteni: kurumun kendi anlatımı, bağımsız doğrulama değil')
    if c['plat_topluluk']: risk.append('Topluluk kaynağı: doğrulanmış haber sayılmaz, erken sinyaldir')
    if c['sadece_yabanci'] and not TURKIYE.search(metin): risk.append('Türkiye bağlantısı zayıf: izleyiciye "neden önemli" bağını kurun')
    if not risk: risk.append('Belirgin risk yok; yine de yayından önce kaynak bağlantılarını açıp kontrol edin')
    anlatim = next(t for f, t in ACI if f(c, metin))      # eski 'aci' (anlatım kalıbı); 'aci' artık tek cümlelik iddialı açı
    oz = cumle(ozet_temiz(bas['s'], bas['t'], bas.get('kaynak', ''))) or bas['t']
    onerilen = bas['t'] if len(bas['t']) <= 72 else bas['t'][:69].rsplit(' ', 1)[0] + '…'
    en_iyi = sorted(kr.items(), key=lambda kv: -kv[1] * dict((k, w) for k, w, _ in KRITER)[kv[0]])[:3]
    gerekce = '%s: %s/10' % (', '.join(a for a in [dict((k, a) for k, _, a in KRITER)[k] for k, _ in en_iyi]), ' · '.join('%.0f' % v for _, v in en_iyi))
    hooklar = hook_uret(c, bas, ayrinti)
    return dict(oneri_baslik=onerilen, ozet=oz, neden_gundemde='; '.join(neden), carpici_ayrinti=ayrinti,
                turk_onemi=tr, dogrulama=dog, gorsel_potansiyel='; '.join(gor), hooklar=hooklar, aci=aci_uret(c, bas), aci_etiket=aci_etiket_bul(c, bas), anlatim=anlatim, guc=guc_bul(p),
                cekim=reels_cekimi(c, bas, hooklar[0] if hooklar else '', metin), puan_gerekce=gerekce, risk=risk)

# ---- Reels v3 (07.12.2026): hesap uyumu + kovalar. Eski eşik (52) tek kaynaklı yerli konuyu tümüyle eliyordu (tavan 51,0).
REELS_TOPLAM = 150
REELS_KOVA_KOTA = {'yerli_cep': 70, 'panik': 25, 'yabanci': 45, 'gundem': 35}
REELS_ALT_PUAN = 25      # editoryal puan tabanı (çöp haber girmesin)
REELS_OKAN_ESIK = 50     # Okan puanı (hesap uyumu + editoryal) alt sınırı
REELS_POT_ALT = 45       # video potansiyeli bunun altındaki konu listeye girmez (liste kısa kalabilir)
SECILMIS_OMUR = 14       # gün: elle seçilmiş konular bu süreden sonra listeden düşer
_HESAP = None
def hesap():
    global _HESAP
    if _HESAP is None:
        try: _HESAP = HU.Hesap()
        except Exception as e: print('hesap verisi okunamadı:', e); _HESAP = False
    return _HESAP or None

def okan_puan(ed, uyum_puan):
    """Okan puanı 0-100: hesabın geçmişine uyum (%60) + editoryal puan (%40; 80 puan = 100)."""
    return int(round(.6 * uyum_puan + .4 * min(100, ed / .8)))

ACILIS_PARA = re.compile(r"(\d[\d.,]*)\s*(bin|milyon|milyar)?\s*(TL|lira|₺|dolar|euro|\$|€|%|yüzde|gün|saat|kişi|uçak|milyon)", re.I)
ACILIS_KAYIP = re.compile(r"kapan\w*|iptal\w*|ceza\w*|yasak\w*|kesil\w*|sona er\w*|son gün|haciz|bloke|zorunlu\w*|zam\w*|vergi\w*|artıyor|ödeme", re.I)
ACILIS_CELISKI = re.compile(r"\bama\b|rağmen|buna karşın|iddia|yalanla\w*|çelişk\w*|aksine|peki|dediler|açıkladı.{0,40}\b(ancak|fakat)\b", re.I)
def acilis_turleri(baslik, uyum_kt=()):
    """SENARYO.md §3: açılış TÜRÜ önerisi (metin değil). Başlıkta rakam/kayıp/çelişki varsa o türler önde; en çok 3 tür, her biri somut ipucu."""
    out = []
    m = ACILIS_PARA.search(baslik)
    if m: out.append(dict(tur='Cebindeki rakam', ipucu='İlk cümle “%s” ile başlasın; rakamı kimin cebine/telefonuna bağladığını 9 kelimede söyle.' % m.group(0).strip()))
    if ACILIS_KAYIP.search(baslik): out.append(dict(tur='Kayıp riski', ipucu='“Bir sabah … olabilir” kalıbı: izleyici neyi kaybedebilir, hangi gün?'))
    if ACILIS_CELISKI.search(baslik): out.append(dict(tur='Çelişki', ipucu='İki zıt cümleyi art arda koy (söylenen ↔ gerçekleşen); haberi özetleme.'))
    if len(out) < 3: out.append(dict(tur='Yaşanan an', ipucu='Olayı izleyicinin yaşadığı anla aç (“Parayı ödüyorsun… sonra …”); özne belli, haber dili yok.'))
    if len(out) < 3 and ('tekno' in uyum_kt or 'yz' in uyum_kt): out.append(dict(tur='Ben denedim', ipucu='Yalnız gerçekten denersen: “Bunu kendi telefonumda denedim.” Denemediysen kullanma.'))
    return out[:3]

YABANCI_ISARET = re.compile(r"\b(abd|trump|biden|harris|fed\b|nsa\b|nato|gazprom|rusya|putin|ukrayna|çin\b|çinli|israil|netanyahu|gazze|iran|i̇ran|avrupa|\bab\b|almanya|fransa|ingiltere|japonya|hindistan|suudi|venezuela|nvidia|apple|google|microsoft|tesla|openai|meta\b|amazon|samsung|xiaomi|intel|amd\b|sony|netflix|spotify|byd|boeing|airbus)", re.I)
def reels_kova(c, sk, yerli):
    s = set(sk)
    if yerli and s & {'para', 'yasa', 'telefon', 'guvenlik'}: return 'yerli_cep'
    if s & {'panik'}: return 'panik'
    if not yerli: return 'yabanci'
    return 'gundem'

# Başlıktaki somut izleyici etkisi. Özetlerdeki ilgisiz etiketler tek başına kapıyı açmaz.
REELS_ACILAR = [
    ('Veri ve hesap güvenliği', r'kimlik av|veri (?:ihlal|siz|cal)|kaydi .*siz|sifre|casus yazilim|hesap.*calin|sahte (?:mesaj|site|uygulama)|dolandiricilik (?:yontem|tuzag)|data breach|scam|spyware|phishing'),
    ('Telefonda gösterilebilir', r'\b(?:ime[iı]|btk|5g|esim|sim kart|whatsapp|instagram|iphone|android|ios \d|telefon|galaxy|tiktok|youtube|app store|google play|e-devlet|turkcell|vodafone|turk telekom)'),
    ('Yapay zekâ ve günlük kullanım', r'\b(?:chatgpt|\bgemini\b|claude|yapay zeka|deepfake|gpt-\d)'),
    ('Bütçeye etkisi', r'\b(?:akaryakit|benzin|motorin|asgari ucret|emekli|maas|kredi kart|vergi|otv|fatura|hgs|mtv|harc\b|kira |iban|abonelik|tazminat|elektri[kg]\w* .{0,28}(?:zam|tarife|fiyat|indirim)|dolar/tl.{0,36}rekor|dogal gaz|dogalgaz)'),
    ('Yeni kural veya hak', r'\b(?:zorunlu|yasak|yonetmelik|yururlu|resmi gazete|iade hak|ehliyet|tuketici|pasaport|vize muaf)'),
    ('İş ve başvuru', r'\b(?:surekli isci|personel al|memur al|isci al)'),
    ('Enerji anlaşması', r'\benerji anlasma'),
    ('Derbi', r'\bderbi'),
    ('Hava uyarısı', r'\b(?:sari|turuncu|kirmizi) kod'),
    ('Görsel keşif', r'\b(?:robot|uzay|astronot|meteor\b|rekor kir|ilk kez goruntulen|kesfedil|kameraya yansi|timelapse|footage|caught on camera|first (?:image|images|footage)|telescope captures)'),
]
REELS_ACILAR = [(ad, re.compile(rx)) for ad, rx in REELS_ACILAR]
REELS_RUTIN = re.compile(r'\b(?:gozalti|tutuklan|firari|hapis|yakalandi|fet[oö]|operasyon|sorusturmasi|trafik cezas[ıi] kesildi|ceza kesildi|ceza aldi|ceza yazildi|makas atan|motosikletliye|transfer|mac sonucu|burc yorum|gunluk burc|sorgulama|sonuclari aciklandi|haberleri son dakika|canli izle|indirim kod|kupon|en ucuz|best deals|black friday|sponsored|gift guide|how to buy)')
# Kurum başarısı, yatırım turu, kulüp dosyası, parti polemiği: videoda izleyicinin eline geçecek bir şey yok (22.12.2026 listesi)
REELS_ILGISIZ = re.compile(r"\b(?:tohum fon|yatirim turu|yatirimi .{0,25}(?:asti|yukseldi)|\d+ yil: yatirim|ornek gosterildi|ile bulustur|ogrenciyi|programini baslatti|kodlarin yuzde|kodlarinin yuzde|fikstur|"
                           r"(?:fifa|uefa|\w+spor)\w*\b.{0,60}\b(?:alacak|borc|dosya|lisans|tahkim)\w*|guinness|badminton|hisse\w*|borsa istanbul|is birligi|isbirligi|egitimleriyle)\b")
REELS_DEGISIM = re.compile(r'\b(?:zam\b|zammi|indirim|degis|kalk|kapan|acil|getir|basl|artik|yeni |ucretsiz|yasak|zorunlu|son gun|sildi|kaldir|sizi|uyari|iptal|tehlike|risk|calin|sizdi|ilk kez|hack|ban\b|rolls out|launch|free\b|warning|leak)')

def reels_donanim_aci(t):
    return (bool(re.search(r'\b(?:smartphone|telefon\w*)\b', t))
            and bool(re.search(r'\b(?:ultra[- ]?(?:slim|thin)|ince\w* govde\w*|widescreen|rear display|arka ekran|e-paper)\b', t))
            and len(re.findall(r'\d\s*(?:mah|mp|mm|inch|inc)\b', t)) >= 2)


def reels_kuresel_aci(c):
    """Türkiye adı geçmese de uygulamalı anlatılabilen özellik veya kaynaklı yeni görüntü."""
    if c['kb'] < 2:
        return False
    t = HU.kat(c['t'])
    urun = re.search(r'\b(?:whatsapp|instagram|iphone|android|ios|tiktok|youtube|chatgpt|gemini|claude)\b', t)
    degisim = re.search(r'\b(?:rolls out|adds|now lets|brings back|removes|changes|gets a new|starts showing)\b', t)
    goruntu = re.search(r'\b(?:first (?:image|images|footage)|telescope captures|first time captured)\b', t)
    return bool((urun and degisim) or reels_donanim_aci(t) or (goruntu and c.get('i') and set(c['alanlar']) & {'bilim', 'tekno'}))


def reels_potansiyel(c, op, simdi):
    """Kısa video için göreli öncelik. İzlenme ya da olasılık tahmini değildir."""
    t = HU.kat(c['t'])
    if REELS_RUTIN.search(t) or REELS_ILGISIZ.search(t) or KURUMSAL_B2B.search(c['t']): return None
    aci = 'Cihaz tasarımı' if reels_donanim_aci(t) else next((ad for ad, rx in REELS_ACILAR if rx.search(t)), '')
    kr = c.get('_kr', {})
    kanit = c['kb'] >= 2 or c.get('resmi')
    if not aci: return None
    if re.search(r'\b(sponsor\w*|en cok indirilen|most downloaded|istifa etti|odul\w*|mkyk|beta \d|qpr\d|game launches|via steam|gameplay|trailer|oyunu|oyun duyuru|en iyi telefon|fiyat listesi|hediye rehberi|buying guide|satin alma rehberi|ilcesine|ilcesinde)\b', t): return None
    if c.get('sadece_yabanci') and not TURKIYE.search(c['t']):
        # Yerel yabancı gündem ve ürün tanıtımı yerine doğrudan kullanılabilecek özellikler.
        if not re.search(r'privacy|security|breach|recording|settings|feature|phishing|spyware|scam|password|accounts|rolls out|subscription', t) and not reels_kuresel_aci(c): return None
    degisim = bool(REELS_DEGISIM.search(t))
    yas = max(0, (simdi - c['son']) / 3600)
    neden = [aci]
    puan = op * .46 + min(10, kr.get('ilk3', 0)) + kr.get('gorsel', 0) * .7
    puan += min(10, kr.get('viral', 0) + kr.get('saskin', 0) * .5)
    if degisim: puan += 7; neden.append('Değişim veya uyarı')
    if kanit:
        puan += min(9, 3 + c['kb'] * 1.5)
        if c['kb'] >= 2: neden.append('%d bağımsız kaynak' % c['kb'])
        else: neden.append('Resmî kaynak')
    else: puan -= 9
    if yas <= 6 and c.get('h6', 0) >= 2:
        puan += min(8, c['h6'] * 2); neden.append('Son 6 saatte %d haber' % c['h6'])
    puan += max(0, 10 - yas / 3)
    if IDDIA.search(c['t']) or HASSAS.search(c['t']) or re.search(r'gelebilir|olabilir|soylenti|bekleniyor|rumou?r|\bmay\b|could|202[89]', t): puan -= 12
    if aci == 'Telefonda gösterilebilir': puan += 6
    if aci == 'Veri ve hesap güvenliği': puan += 10
    if aci == 'Bütçeye etkisi': puan += 6
    if fikir_bul(c['t']): puan += 8; neden.append('Hazır çekim planı var')
    return dict(puan=max(0, min(100, round(puan))), neden=neden)

def reels_olay(t):
    t = HU.kat(t)
    if re.search(r'\b(benzin|motorin|akaryakit)', t):
        if re.search(r'\bzam|\bartis', t): return 'yakit-artis'
        if 'indirim' in t: return 'yakit-indirim'
    return ''

def reels_sec(cikti, havuz, simdi):
    """Son 72 saatin video adaylarını konu tekrarı ve kategori kotasıyla sınırla."""
    H = hesap()
    reels_son = []
    gorulen = []; konu_say = Counter(); reels_disi = Counter(); kova_say = Counter(); huni = Counter()
    adaylar = []
    for c, og, bas in cikti:
        huni['kume'] += 1
        if c['elen']: huni['ele'] += 1; continue
        if c['kb'] < 1 or (simdi - c['son']) > 72 * 3600: continue
        huni['72sa'] += 1
        if c['r'] < REELS_ALT_PUAN: reels_disi['editoryal puan tabani'] += 1; continue
        metin = bas['t'] + ' ' + ' '.join(o['t'] for o in og[:4])
        u = H.uyum(bas['t'] + ' ' + (bas.get('s') or '')[:160]) if H else dict(puan=50, siniflar=[], sk=[], benzer=[], neden=[], z=0)
        yerli = bool(TURKIYE.search(bas['t'])) or (c.get('n_tr', 0) >= 2 and not YABANCI_ISARET.search(bas['t']))   # yabancı kökenli konu Türk basınında çıksa da yerli sayılmaz
        if (c['sadece_yabanci'] and not TURKIYE.search(metin)
                and not (set(u['sk']) & {'telefon', 'para', 'yasa', 'guvenlik', 'panik'}) and not reels_kuresel_aci(c)):
            reels_disi['yabanci Turkiye baglantisiz'] += 1; continue
        pot = reels_potansiyel(c, okan_puan(c['r'], u['puan']), simdi)
        if not pot: reels_disi['video acisi yok'] += 1; continue
        if pot['puan'] < REELS_POT_ALT: reels_disi['video potansiyeli dusuk'] += 1; continue
        kesif = pot['puan'] >= 60 and c['kb'] >= 2
        if not (icerik_kapisi(c) or u['puan'] >= 62 or kesif): reels_disi['icerik kapisi'] += 1; continue
        op = okan_puan(c['r'], u['puan'])
        if op < REELS_OKAN_ESIK and not kesif: reels_disi['okan puani'] += 1; continue
        c['_uyum'] = u; c['_okan'] = op; c['_yerli'] = yerli
        c['_pot'] = pot
        adaylar.append((pot['puan'], c, og, bas))
    huni['aday'] = len(adaylar)
    olaylar = set()
    for _, c, og, bas in sorted(adaylar, key=lambda x: (-x[0], -x[1]['son'])):
        kova = reels_kova(c, c['_uyum']['sk'], c['_yerli'])
        if kova_say[kova] >= REELS_KOVA_KOTA[kova]: reels_disi['kova dolu'] += 1; continue
        toks = [{M.kok(w) for w in M.sozcuk(o['t'])} for o in og[:6]]
        ad, cift = reels_anahtar(og, havuz, c['t'])
        lider = set().union(*(canon_bul(t) for t in [c['t']] + [o['t'] for o in og[:4]])) & LIDER
        def ayni(q):
            qt, qad, qcift, qlider = q
            jmax = max((len(x & y) / max(1, len(x | y)) for x in toks for y in qt), default=0)
            oc = cift & qcift
            kavram = any(x.startswith('#') or y.startswith('#') for x, y in oc)
            return (jmax >= .4 or kavram or (bool(oc) and jmax >= .2) or (bool(ad & qad) and jmax >= .25)
                    or (len(lider & qlider) >= 2 and (bool(ad & qad) or jmax >= .2)))
        olay = reels_olay(c['t'])
        if olay in olaylar or any(ayni(q) for q in gorulen): reels_disi['tekrar'] += 1; continue
        modeller = {v for v in ad if re.search(r'\d', v) or ' ' in v}
        if any(konu_say[v] >= 2 for v in modeller): reels_disi['konu siniri'] += 1; continue
        if olay: olaylar.add(olay)
        gorulen.append((toks, ad, cift, lider))
        for v in modeller: konu_say[v] += 1
        c['_reels_profil'] = c['profil']; c['_kova'] = kova; kova_say[kova] += 1
        reels_son.append((c, og, bas))
        if len(reels_son) >= REELS_TOPLAM: break
    reels_disi.update({'_huni_' + k: v for k, v in huni.items()})
    return reels_son, reels_disi

def secilmis_konular(simdi):
    """hesap/secilmis-konular.json: elle (ajanla) araştırılmış, kaynak bağlantılı konu önerileri. Tarihi SECILMIS_OMUR günden eskiyse listeden düşer; sayı/olgu uydurulmaz, her öğede kaynak_url ve risk vardır."""
    yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hesap', 'secilmis-konular.json')
    if not os.path.exists(yol): return []
    H = hesap(); out = []
    with open(yol, encoding='utf-8') as f: konular = json.load(f).get('konular', [])
    for x in konular:
        try: z = int(datetime.fromisoformat(x['tarih']).replace(tzinfo=timezone.utc).timestamp())
        except Exception: continue
        if not 0 <= simdi - z <= SECILMIS_OMUR * 86400: continue
        metin = x['baslik'] + ' ' + x.get('neden', x.get('tr_baglanti', ''))
        u = H.uyum(metin) if H else dict(puan=50, siniflar=[], sk=[], benzer=[], neden=[], z=0)
        ajan = max(0, min(10, x.get('uyum', 6)))
        op = okan_puan(ajan * 8, u['puan'])   # ajan puanı 0-10 → editoryal 0-100 ölçeğine (ed/.8 ≤ 100), formül tüm kartlarda aynı
        yerli = x.get('yerli', True)
        out.append(dict(id='sk' + hashlib.md5(x['baslik'].encode()).hexdigest()[:8], t=x['baslik'], l=x.get('kaynak_url', ''), i='', son=z, ilk=z, secilmis=True,
                        profil=[], alanlar=[], alt=[], kb=1, ks=1, h6=0, puan=op, kriter={}, yabanci=not yerli, ceza=[], diller=[], kanit='', og=[],
                        yerli=yerli, kova=x.get('kova') or reels_kova({}, u['sk'], yerli), kategori=x.get('kategori', ''), neden=x.get('neden') or x.get('tr_baglanti', ''),
                        risk=x.get('risk', ''), acilis=x.get('acilis_onerisi', ''), orijinal=x.get('orijinal_baslik', ''), okan_puan=op, uyum=u, ajan_uyum=ajan,
                        acilis_turleri=acilis_turleri(x['baslik'], ()), sinyal=x.get('skor_sinyali', ''),
                        teyit=bool(re.search(r'tek kaynak|doğrulanmad|teyit|doğrulanamad', x.get('risk', ''), re.I))))
    return out


# Reels radarı, üretim kararı için basın ilgisini ve çekim açısını ayrı değerlendirir.
RADAR_PENCERE = 6 * 3600
RADAR_IZLE = re.compile(r'\b(?:ihtimal\w*|tahmin\w*|bekleniyor|gundemde|olabilir|gelebilir|olas\w*|kulislere|may|might|could|expected|reportedly)\b')
RADAR_ASAYIS = re.compile(r'\b(?:zanli\w*|tutuklan\w*|gozalti\w*|cinayet\w*|katil\w*|ifadesinde|supheli\w*|arrest\w*|suspect\w*|murder\w*)\b')
RADAR_KORUNMA = re.compile(r'\b(?:uyari\w*|korun\w*|tuzag\w*|yontem\w*|guvenlik acig\w*|phishing|scam alert)\b')
RADAR_TRAFIK_VAKA = re.compile(r'\b(?:surucunun|surucusunun|soforun|soforunun)\b.{0,35}\b(?:ehliyeti iptal edildi|ehliyetine el konuldu|cezasi kesildi)\b|\b(?:makas atan|alkollu|drift yapan|plakasini gizleyen)\b.{0,50}\b(?:surucuye|sofore)\b.{0,25}\bceza\w*')
RADAR_BASIN = {'ana akim', 'uzman teknoloji', 'ajans', 'spor', 'dogrulama'}
RADAR_DIS_KURUM = {'bbc': 'GB', 'dw': 'DE', 'euronews': 'EU', 'aljazeera': 'QA', 'france24': 'FR'}
RADAR_EKRAN = re.compile(r'\b(izleme geçmişi|arama geçmişi|sohbet geçmişi|bildirim geçmişi|geçici sohbet|mesaj istekleri|pil sağlığı|uygulama kilidi|hesap kurtarma|arka ekran|piksel ekran|eSIM)(?:n[ei]|nin|[ıiuü])?\b', re.I)
RADAR_URUN = re.compile(r'\b(?:ChatGPT|Gemini|Claude|WhatsApp|Instagram|TikTok|YouTube|Android|iPhone|HyperOS|One UI|Windows)\b', re.I)
RADAR_OLCU = re.compile(r'\b\d[\d.,]*\s*(?:mAh|MP|mm|W|GB|TB|Hz|kWh|TL)\b', re.I)


def reels_radar_kanit(og, simdi):
    """Yayın ülkesi doğrudan basın kaydından gelir. Bir RSS toplayıcısının ülkesi, yayıncının ülkesi değildir."""
    og = [o for o in og if simdi - 72 * 3600 <= o['z'] <= simdi]
    yayinlar = [o for o in og if o['plat'] == 'web' and o['tip'] in RADAR_BASIN
                and o.get('ulke')]
    _, kopya = bagimsiz_say(yayinlar)
    kopya_kurum = {o['org'] for o in yayinlar if o['id'] in kopya}
    gruplar = {'tr': {}, 'dis': {}}
    son6, once6, kurum_grup = set(), set(), {}
    for o in sorted(yayinlar, key=lambda x: -x['z']):
        if o['org'] in kopya_kurum:
            continue
        ulke = RADAR_DIS_KURUM.get(o['org'], o['ulke'])
        grup = kurum_grup.setdefault(o['org'], 'tr' if ulke == 'TR' else 'dis')
        gruplar[grup].setdefault(o['org'], dict(ad=o['kaynak'], url=o['l']))
        if simdi - o['z'] < RADAR_PENCERE:
            son6.add(o['org'])
        elif simdi - o['z'] < 2 * RADAR_PENCERE:
            once6.add(o['org'])
    resmi = next((dict(ad=o['kaynak'], url=o['l']) for o in og if 'resmi' in o['nit']), None)
    baglar = {k: list(v.values())[:2] for k, v in gruplar.items()}
    if resmi:
        baglar['resmi'] = [resmi]
    return dict(tr=len(gruplar['tr']), dis=len(gruplar['dis']), toplam=len(kurum_grup), son6=len(son6), once6=len(once6), kaynaklar=baglar)


def reels_radar_risk(c, aday, kanit):
    metin = aday['t']
    if RADAR_IZLE.search(HU.kat(metin)):
        return 'İhtimal veya beklenti. Resmî karar ya da duyuru çıktığında yeniden değerlendir.'
    if c['kanit'] == 'on-calisma':
        return 'Ön çalışma. Araştırmanın örneklemini ve hakem değerlendirmesinin durumunu kontrol et.'
    if c['kanit'] == 'basin-bulteni' and kanit['toplam'] < 3:
        return 'Kurum duyurusu. Kaynağın açıkladığı ayrıntıyı basının bağımsız olarak doğruladığı bilgiden ayır.'
    if c['plat_topluluk'] or (aday['cekim']['teyit'] and c['kb'] >= 2):
        return 'İlk bilgi, iddia veya topluluk paylaşımı. Doğrudan kaynağı teyit et.'
    if HASSAS.search(metin) and not ('siber' in aday['alanlar'] and IDDIALI_RX['guvenlik'].search(metin)):
        return 'Hassas olay. Görüntü yerine doğrulanmış, saatli gelişmeleri kullan.'
    if kanit['toplam'] < 2:
        return 'Bağımsız basın takibi sınırlı. İkinci bağımsız yayını veya doğrudan duyuruyu kontrol et.'
    if aday['cekim']['teyit']:
        return 'Açılıştaki iddiayı kaynaklarla teyit et.'
    return ''


def reels_radar_acilis(aday):
    """Önce gösterilecek kanıt, ardından izleyiciye etkisi. Yabancı kaynakta çevrilmiş olgu üretilmez."""
    if aday.get('fikir'):
        f = aday['fikir']
        return dict(ilk=f['ilk'], acilis=f['acilis'], ayrinti=f['dene'] + ' ' + f['sonuc'])
    plan = {a['baslik']: a['metin'] for a in aday['cekim']['asamalar']}
    ilk = plan['Görüntü'].split('. ', 1)[0].rstrip('.') + '.'
    format_ad = aday['cekim']['format']
    baslik = aday['t']
    ayrinti = aday['carpici_ayrinti']
    metin = baslik + ' ' + ayrinti
    rakam = _hook_sayi_bul(baslik) if format_ad == 'Cebe etkisi' else None
    olcu = RADAR_OLCU.search(metin)
    if format_ad in ('Ekranda göster', 'Kim etkileniyor?'):
        ekran = RADAR_EKRAN.search(metin)
        urun = RADAR_URUN.search(baslik)
        if ekran:
            ilk = '“%s” bölümünü kendi ekran kaydında veya kaynak görselinde göster.' % ekran.group(1)
        elif olcu:
            ilk = '“%s” bilgisini kaynak duyuruda işaretleyip ürünü aynı karede göster.' % olcu.group()
        elif urun:
            ilk = '“%s” için değişen ayrıntıyı kendi ekran kaydında veya kaynak duyuruda işaretle.' % urun.group()
    elif rakam:
        ilk = 'Kaynakta verilen “%s” rakamını, kimin için geçerli olduğunu belirterek ekrana al.' % rakam
    acilis = plan.get('Açılış') or ''
    if '?' in acilis:
        acilis = ''
    return dict(ilk=ilk, acilis=acilis, ayrinti=ayrinti or plan['Kapanış'])


def cekim_fikirleri(reels_son, adaylar, simdi):
    """Kanıt ve uygulanabilir çekim birlikte varsa, her deney için tek bir kart seç."""
    indeks = {x['id']: x for x in adaylar if not x.get('secilmis')}
    hazir = {}
    for satir in sorted(reels_son, key=lambda x: -indeks[x[0]['id']]['potansiyel']['puan']):
        c, og, _ = satir
        a = indeks[c['id']]
        if a['teyit'] or a['cekim']['teyit'] or not 0 <= simdi - c['son'] <= 72 * 3600:
            continue
        f = fikir_bul(a['t'])
        if not f or f['baslik'] in hazir or reels_radar_risk(c, a, reels_radar_kanit(og, simdi)):
            continue
        a['fikir'] = f
        a['cekim'].update(format=f['tur'], alternatif=False, asamalar=[
            dict(baslik='Açılış', metin=f['acilis']),
            dict(baslik='Görüntü', metin=f['ilk'] + ' ' + f['dene']),
            dict(baslik='Kapanış', metin=f['sonuc'])])
        hazir[f['baslik']] = satir
    return list(hazir.values())


def reels_radari(reels_son, adaylar, trend, simdi, hesap_var):
    indeks = {c['id']: c for c in adaylar if not c.get('secilmis')}
    trendler = {}
    for geo, ulke in trend['ulkeler'].items():
        for t in ulke['trendler']:
            if t['aktif'] and t.get('kume') and t.get('eslesme', 0) >= 1.18:
                trendler.setdefault(t['kume']['id'], []).append(dict(ad=t['t'], ulke=geo, url=t['l']))
    havuz = []
    for c, og, _ in reels_son:
        if not 0 <= simdi - c['son'] <= 24 * 3600:
            continue
        aday = indeks[c['id']]
        baslik = HU.kat(aday['t'])
        if RADAR_TRAFIK_VAKA.search(baslik) or (RADAR_ASAYIS.search(baslik) and not RADAR_KORUNMA.search(baslik)):
            continue
        kanit = reels_radar_kanit(og, simdi)
        if not kanit['toplam'] and not kanit['kaynaklar'].get('resmi'):
            continue
        eslesmeler = trendler.get(c['id'], [])[:2]
        yas = (simdi - c['son']) / 3600
        nabiz = ('Yükseliyor' if kanit['son6'] >= 2 and kanit['once6'] and kanit['son6'] > kanit['once6']
                 else 'Son 6 saatte yayılıyor' if kanit['son6'] >= 2
                 else 'Basında izleniyor' if kanit['toplam'] >= 2
                 else 'Erken sinyal')
        puan = min(6, kanit['toplam']) * 2 + min(4, kanit['son6']) * 3 + (3 if eslesmeler else 0) + (24 - yas) / 6
        aci = aday['fikir']['tur'] if aday.get('fikir') else aday['potansiyel']['neden'][0]
        uyum = aday['uyum']['puan'] if hesap_var else None
        kr = aday['kriter']
        cekim = (kr.get('ilk3', 0) + kr.get('gorsel', 0) + kr.get('etki', 0)) * .6 + (uyum or 0) / 10
        risk = reels_radar_risk(c, aday, kanit)
        if not risk and cekim < 17 and not aday.get('fikir'):
            continue
        havuz.append((puan + cekim, dict(id=c['id'], aci=aci, nabiz=nabiz, uyum=uyum, kanit=kanit,
                                       eslesmeler=eslesmeler, risk=risk, plan=reels_radar_acilis(aday) if not risk else None)))
    havuz.sort(key=lambda x: -x[0])

    def kisaliste(sec, risk, sinir):
        acilar = set()
        sonuc = []
        for _, r in havuz:
            if not sec(r['kanit']) or bool(r['risk']) != risk or r['aci'] in acilar:
                continue
            acilar.add(r['aci'])
            sonuc.append(r)
            if len(sonuc) == sinir:
                break
        return sonuc

    bolumler = (
        ('hepsi', 'Tümü', lambda k: True),
        ('tr', 'Türkiye basını', lambda k: k['tr'] > 0),
        ('dis', 'Dış basın', lambda k: k['dis'] > 0),
        ('ortak', 'Her iki basında', lambda k: k['tr'] > 0 and k['dis'] > 0 and k['toplam'] >= 2),
    )
    return [dict(k=k, ad=ad, hazir=kisaliste(sec, False, 4), takip=kisaliste(sec, True, 3)) for k, ad, sec in bolumler]

# ------------------------------------------------------------------ ana akış
SESSIZ_GUN = 14   # etkin kaynak bu kadar gündür yeni öğe getirmiyorsa 'sessiz'


def https_yap(u):
    """Görsel adresi: http:// ve // ile başlayanlar https:// olur (karışık içerik uyarısı, F9). Boş/başka değer aynen döner."""
    if not u or not isinstance(u, str): return u
    if u.startswith('http://'): return 'https://' + u[7:]
    if u.startswith('//'): return 'https:' + u
    return u


def durum_hesapla(s, d, simdi_iso, simdi, n72):
    """Kaynak durum etiketi: aktif | yavas | sessiz | hata | guncellenmiyor | erisim-engelli | devre-disi | beklemede | bekliyor
    sessiz (2026-12-10, K-3): akış okunuyor ama en yeni öğesi SESSIZ_GUN günden eski ('guncellenmiyor' eşiğine henüz varmamış).
    Gün bilgisi kaynak-durum.json 'son_haber'dan (akıştaki en yeni öğe tarihi) gelir; son_haber yoksa sessizlik ölçülemez, durum değişmez.
    Google Trends kaynakları (trends-*) haber değil arama sinyali olduğu için sessiz sayılmaz."""
    if s.get('aktif') is False: return 'devre-disi'
    dog = (s.get('dogrulama') or {}).get('durum')
    if not d or (not d.get('son_basari') and not d.get('son_kod')):
        return 'bekliyor' if dog == 'bekliyor' else 'beklemede'
    if d.get('bekle_kadar', '') > simdi_iso: return 'beklemede' if d.get('son_kod') == 429 else ('erisim-engelli' if d.get('son_kod') in (401, 403, 451) else 'hata')
    n = d.get('ardisik_basarisiz', 0)
    if n >= 3: return 'erisim-engelli' if d.get('son_kod') in (401, 403, 451) else 'hata'
    if n >= 1 and not d.get('son_basari'): return 'hata'
    sh = d.get('son_haber') or ''
    if sh:
        try:
            gun = (simdi - datetime.fromisoformat(sh).timestamp()) / 86400
            if gun > (14 if s.get('plat') in ('web', 'gnews') and s.get('oncelik', 2) <= 2 else 30): return 'guncellenmiyor'
            if gun > SESSIZ_GUN and not str(s.get('id', '')).startswith('trends-'): return 'sessiz'
        except Exception: pass
    if (d.get('ms') or 0) > 3000: return 'yavas'
    return 'aktif'

# Geliştirici/kod haberleri akışa girmez (kullanıcı isteği, 2026-11-18). Tüketiciyi ilgilendiren sürüm/beta haberleri (iOS beta, Chrome sürümü) dışarıda kalmaz.
GELISTIRICI = re.compile(r"\b(github|gitlab|stack ?overflow|npm\b|pypi|rustlang|\brust (\d|dili|language|compiler)|golang|\bgo \d\.\d|python \d|typescript|javascript|kotlin \d|swift \d|\.net \d|node\.?js|\bdeno\b|vue\.?js|react (\d|native)|webassembly|wasm\b|kubernetes|docker|devops|ci/cd|compiler|derleyici|codebase|kod taban|source code|kaynak kod|pull request|open[- ]source (library|framework|tool)|açık kaynak(lı)? (kütüphane|araç|yazılım projesi)|\bsdk\b|\bapi\b.{0,20}(deprecat|update|güncelle)|programlama|programming language|programmers?\b|yazılımcı|coding|kodlama|developer (tool|conference|preview)s?|geliştirici(ler)? (aracı|araçları|konferans|önizleme)|vs ?code|visual studio|xcode|android studio|linux (kernel|çekirde)|\bkernel \d|\bllvm\b|\bgcc\b|copilot (for|in) (vs|visual|github)|claude code|codex (cli|agent|app)|cursor (ai|ide|editor)|vibe[- ]cod|kotlin|flutter|unity engine|unreal engine \d|\bphp \d|\bcli\b|developer kit)", re.I)

# Kod terimi geçse de asıl konusu tüketici ürünü olan başlık kalır (ör. 'ChatGPT ve Codex yeni modelle güncellendi', telefonda yapay zekâyla uygulama).
TUKETICI = re.compile(r"chatgpt|\bgpt-\d|gemini (app|uygulama)|iphone|ipad|galaxy|xiaomi|pixel \d|playstation|xbox|nintendo|\bgta\b|whatsapp|instagram", re.I)

# Loto sonuç/sorgulama sayfaları, çıplak vergi dairesi/mahkeme/icra ilanları, SEO biyografi/tık tuzağı ve yabancı rehber spamı kümelere de girmez.
AKIS_COP = re.compile(
    r"(?:süper loto|say[ıiI]sal loto|ç[ıiI]lg[ıiI]n say[ıiI]sal|şans topu|on numara|lotof[aá]cil)\b|"
    r"m[iİ]ll[iİ] p[iİ]yango.{0,35}(?:sonuç|çek[iİ]l[iİ]ş|numara|b[iİ]let|sorgula)|"
    r"\bsorgulama ekran[ıiI]\b|sonuç(?:lar[ıiI])?\s+sorgulama\b|"
    r"\bverg[iİ] da[iİ]res[iİ] müdürlüğü\b(?!.{0,45}\b(?:bask[ıiI]n|yolsuzluk|soruşturma|gözalt[ıiI]|tutuklan|yang[ıiI]n|patlama|protesto|grev|rüşvet|operasyon)\b)|"
    r"\b\d+\.\s*(?:asl[iİ]ye|sulh|ağ[ıiI]r)\s+(?:hukuk|ceza)\s+mahkemes[iİ]\s*$|"
    r"\bt\.c\.\s+[\wçğıöşüÇĞİÖŞÜ\s]{2,35}(?:sulh|asl[iİ]ye)\s+(?:hukuk|ceza)\b|"
    r"\bicra (?:müdürlüğü|dairesi)(?:nden)? ilan\b|"
    r"\bk[iİ]md[iİ]r,\s*kaç yaş[ıiI]nda\b|"
    r"okullar tatil mi|yarın okullar tatil|hangi kanalda\??\s*$|saat kaçta\??\s*$|ne zaman yatacak|"
    r"\bcheat codes?\b|all working cheats|\bprice,\s*specifications?\b|\bfull specifications?\b|\bwalkthrough\b|\btier list\b",
    re.I,
)

# Google Haberler'den gelen, kimsenin izlemediği yayıncılar: otomatik çeviri, forum ve içerik çiftliği (22.12.2026 örneklemi)
ISTENMEYEN_YAYINCI = re.compile(r"^(?:vietnam\.vn|unite\.ai|howl\.link|r10(?:\.net)?|quantum zeitgeist|egw\.news|pasquale pillitteri|meteora web)$", re.I)
# Haber olmayan sayfa türleri: bahis promosyonu, yayın/maç rehberi, "deprem mi oldu", biyografi ve bulmaca ipucu
SPAM_BASLIK = re.compile(
    r"\b(?:promo code|bonus bets?|odds,? .{0,40}prediction)\b|"
    r"\bhow to watch\b|\bwhere to stream\b|canl[ıiI] [iİ]zle|nereden izlen[iı]r|(?:hangi kanalda|saat kaçta)\b|yay[ıiI]n ak[ıiI]ş[ıiI]|"
    r"bugünkü maçlar|günün maçlar[ıiI]|deprem m[iİ] oldu|"
    r"\bk[iİ]md[iİ]r\b.{0,60}\b(?:kaç yaş|nerel[iİ]|evl[iİ] m[iİ]|ne iş)|\bkaç yaş[ıiI]nda,? .{0,20}nerel[iİ]|"
    r"\b(?:wordle|strands|connections|crossword)\b.{0,30}\b(?:hints?|answers?|clues?)\b|"
    r"\b(?:günlük|haftal[ıiI]k) burç|burç yorum|\bdaily horoscope\b|\bpower rankings\b|\b(?:scores|results),? recaps\b|"
    r"^\W*(?:[\w-]+\s+){0,4}haberler[iİ](?:\s+haberler[iİ])?\W*$|^msn(?: hava durumu)?$|"      # Bing/MSN'in haber diye verdiği bölüm sayfaları
    r"ilçe ilçe hava durumu|hisse(?:lerinden|si|sini|leri)? .{0,40}(?:satış yaptı|satın aldı|sattı)\s*$|"      # yabancı şirket yöneticisinin hisse işlemi
    r"\bgift guide\b|\bbest (?:black friday|cyber monday|christmas) deals\b", re.I)

# Mahkeme/icra/satış memurluğu ilanları haber değildir: hiçbir listeye ve kümelemeye girmez ('resmi ilan' elemesi + başlığı yalnız merci adı olan ilanlar).
ILAN_RX = next(rx for ad, rx in ELE if ad == 'resmi ilan')
ILAN_MERCI = re.compile(
    r"^\s*t\.\s?c\.?\s.{0,90}?(?:mahkeme|\bmah\.|hak[iİ]ml[iİ][ğk]|sat[ıI]ş memurlu|icra (?:da[iİ]res|müdürlü)|başkanl[ıI]ğ[ıI]ndan|müdürlüğünden)|"
    r"^\s*(?:[^\W\d_.]+\s+){0,4}\d{1,3}\.\s*(?:asl[iİ]ye|sulh|ağ[ıI]r|a[iİ]le|[iİ]ş|[iİ]cra|t[iİ]caret|tüket[iİ]c[iİ]|kadastro)(?:\s+(?:hukuk|ceza|t[iİ]caret))?\s+mahkemes[iİ](?:nden|\s+(?:hak[iİ]ml[iİ]ğ[iİ]|başkanl[ıI]ğ[ıI])(?:nden)?)?\s*$", re.I)
def ilan_mi(t):
    return bool(ILAN_MERCI.search(t) or ILAN_RX.search(t))

def ogeler_kur(j, src, simdi):
    """feeds.json -> tekilleştirilmiş haber öğeleri (kümelemeye girer). Dönüş: (ogeler, kaynak başına 72 sa sayaç)"""
    ogeler, gor = [], set()
    n72 = Counter()
    for sid, f in j['feeds'].items():
        s = src.get(sid, {})
        if sid.startswith('trends-'): continue
        if s.get('aktif') is False: continue   # kapatılan kaynağın eski kayıtları (feeds.json bir tur geriden gelir) akışa girmez   # Google Trends haber değil, arama sinyali: ayrı işlenir (ekler.trendler_uret)
        for it in f['items']:
            l = it.get('l'); t = baslik_temiz(metin_temiz(it.get('t')))
            if not l or not t or not it.get('d'): continue
            if GELISTIRICI.search(t) and not TUKETICI.search(t): continue
            try: z = datetime.fromisoformat(it['d']).timestamp()
            except Exception: continue
            if simdi - z <= 72 * 3600 and z <= simdi + 300: n72[sid] += 1   # gerçekten son 72 saat (önce akıştaki tüm öğeler sayılıyordu)
            if AKIS_COP.search(t) or SPAM_BASLIK.search(t) or ilan_mi(t): continue
            if ISTENMEYEN_YAYINCI.search((it.get('p') or '').strip()): continue
            if E.TECHTURCO.search((it.get('p') or '') + ' ' + urllib.parse.urlsplit(l).netloc): continue
            if simdi - z > SAAT * 3600 or z > simdi + 300: continue
            kl = kanonik(l) if 'news.google.com' not in l else l
            anahtar = kl if 'news.google.com' not in l else (re.sub(r'\W+', '', t.lower())[:60] + (it.get('p') or ''))
            if anahtar in gor: continue
            gor.add(anahtar)
            p = (it.get('p') or '').strip()
            if not p or p.startswith('http'): p = f['name']
            if sid == 'cnbeta' and p.lower() == 'cnbeta.com': p = f['name']
            org = kurum(p, sid)
            # aynı kurumun aynı başlığı farklı adreslerle (bölüm/sürüm akışları) tek haber sayılır
            tek = (org, re.sub(r'\W+', '', t.lower())[:80])
            if tek in gor: continue
            gor.add(tek)
            cat = it.get('c') or f['cat']
            ozet = ozet_temiz(it.get('s'), metin_temiz(it.get('t')), p)
            metin = t + ' ' + ozet[:120]
            o = dict(id=hashlib.md5(l.encode()).hexdigest()[:10], t=t, l=l, z=z, s=ozet[:220], i=https_yap(it.get('i')), cat=cat, dil=f['lang'], kaynak=p, sid=sid, org=org,
                     plat=f.get('plat', 'web'), n=it.get('n'), tip=s.get('tip', 'ana akim'), nit=set(s.get('nitelik') or []), cal=s.get('calisma') or 'gundem', ulke=s.get('ulke', ''))
            o['tok'] = tok2(t); o['ent'] = canon_bul(t); o['var'] = M.varlik(t) | {'@' + e for e in o['ent']}
            if o['cal'] == 'tekno' and (o['plat'] == 'gnews' or s.get('platform')):
                # Google Haberler akışları (özellikle gnt-* konu akışları) teknoloji dışı haber de verir: başlıkta teknoloji belirtisi yoksa
                # ya da haber suç/savaş/dava bağlamındaysa (ör. 'robot süpürge ... hapis') teknoloji tanığı sayılmaz
                tanik = TEKNO_COK.search(metin) or KURAL['tekno_guclu'].search(metin) or KURAL['yz_guclu'].search(metin) or KURAL['oyun_guclu'].search(metin)
                if not tanik or (SUC_BAGLAM.search(t) and not KURAL['siber'].search(t)): o['cal'] = 'gundem'
            ogeler.append(o)
    return ogeler, n72

def temsilci_sec(adaylar, og):
    """Kümenin başlığı/bağlantısı: diğer haberlerle en çok ortak sözcüğü olan başlık; soru/SEO yığını başlık geriye atılır
    (yeterince temsil eden, en az en iyinin dörtte biri kadar ortak sözcüklü düz başlık varsa o seçilir)."""
    ortak = {id(o): sum(len(o['tok'] & q['tok']) for q in og) for o in adaylar}
    en = max(ortak.values())
    return min(adaylar, key=lambda o: (seo_derece(o['t']) if ortak[id(o)] >= .25 * en else 3, -ortak[id(o)], o['z']))

def kumeler_kur(kumeler, simdi):
    """kumele_tam çıktısı -> (küme sözlüğü, öğeler, baş haber) listesi; puanlar dahil."""
    cikti = []
    for k in kumeler:
        og = sorted(k['ogeler'], key=lambda x: -x['z'])
        if len(og) > 40: og = og[:40]
        kb, kopya = bagimsiz_say(og)
        say_cal = Counter(o['cal'] for o in og)
        tr_og = [o for o in og if o['dil'] == 'tr']
        adaylar = tr_og or og
        bas = temsilci_sec(adaylar, og)
        # arayüz satırda kaynaklar[0]'ı yazar: başlığı ve bağlantısı gösterilen yayıncı listenin başında
        kaynaklar = list(dict.fromkeys([bas['kaynak']] + [o['kaynak'] for o in og]))
        metin_bas = bas['t'] + ' ' + bas['s']
        m_tum = ' '.join(o['t'] for o in og[:12]) + ' ' + bas['s']
        alanlar = alan_bul(og, m_tum, say_cal, bas['t'])
        ent_tum = set().union(*(o['ent'] for o in og))
        h1 = zaman_pencere(og, simdi, 1); h6 = zaman_pencere(og, simdi, 6); h24 = zaman_pencere(og, simdi, 24); h72 = zaman_pencere(og, simdi, 72)
        yog = int(round(100 * (h6[0] - h6[2]) / max(1, h6[2]))) if (h6[0] or h6[2]) else 0
        yog = max(-100, min(900, yog))
        yog24 = int(round(100 * (h24[0] - h24[2]) / max(1, h24[2]))) if (h24[0] or h24[2]) else 0
        resmi = any('resmi' in o['nit'] for o in og)
        alt = {a: alt_etiket(a, bas['t'] if a == 'tekno' else metin_bas if a == 'adana' else m_tum) for a in alanlar if a in ALT_RX}
        og_sirali = sorted(og, key=lambda o: -len(o['tok'] & bas['tok']))
        bas_i = bas.get('i') or ''
        gimg = (
            (bas_i if bas_i.startswith('https://') else None)
            or next((o['i'] for o in og_sirali if (o.get('i') or '').startswith('https://')), None)
            or (bas_i or None)
            or next((o['i'] for o in og_sirali if o.get('i')), None)
        )
        # farklı anlatılan ayrıntılar: ana başlıkla benzerliği düşük başlıklar
        farkli = []
        for o in og:
            if o is bas: continue
            jj = len(o['tok'] & bas['tok']) / max(1, len(o['tok'] | bas['tok']))
            if jj < .55 and len(farkli) < 4 and o['id'] not in kopya: farkli.append(dict(t=o['t'], p=o['kaynak']))
        c = dict(id=hashlib.md5(bas['l'].encode()).hexdigest()[:10], t=bas['t'], s=bas['s'], i=gimg, l=bas['l'], dil=bas['dil'],
                 diller=sorted({o['dil'] for o in og}), cat=bas['cat'], alanlar=alanlar, alt=alt, ks=len(kaynaklar), kb=kb,
                 ilk=int(min(o['z'] for o in og)), son=int(k['son']), h1=h1[0], h6=h6[0], h24=h24[0], k6=h6[1], k24=h24[1], yog=yog, yog24=yog24, h6o=h6[2], h24o=h24[2],
                 kaynaklar=kaynaklar, resmi=resmi, kanit=kanit_etiketi(og), farkli=farkli, n_tr=len(tr_og), sadece_yabanci=not tr_og,
                 plat_topluluk=all(o['plat'] in ('reddit', 'hn') or 'topluluk' in o['nit'] or 'erken-sinyal' in o['nit'] for o in og),
                 ulkeler=sorted(ent_tum & ULKE), liderler=sorted(ent_tum & LIDER), markalar=sorted(ent_tum & MARKA),
                 gundem_alt=gundem_alt(m_tum, ent_tum, bool(tr_og)), kategoriler=sorted({o['cat'] for o in og}))
        c['og'] = [dict(t=o['t'][:140], l=o['l'], p=o['kaynak'], z=int(o['z']), d=o['dil'], **({'kp': kopya[o['id']]} if o['id'] in kopya else {}))
                   for o in og[:10]]
        # Reels puanı
        p, kr, ceza, elen = reels_puanla(c, og, bas, m_tum, simdi, None)
        c['r'] = p; c['_kr'] = kr; c['_ceza'] = ceza; c['elen'] = elen
        # sıcaklık: yalnız çok kaynaklı konular "sıcak" sayılır
        for w, hh in (('1', h1), ('6', h6), ('24', h24), ('72', h72)):
            c['sicak' + w] = round(hh[1] * 3 + hh[0] * .7, 1) if (kb >= 2 and hh[1] >= 1) else 0
        c['_uzman'] = any(o.get('tip') in ('uzman teknoloji', 'sirket duyurusu') for o in og)
        # Bugün Öne Çıkanlar: rutin maç sonuçları ve tekil yerel trafik kazaları tepeyi işgal etmesin
        if any(rx.search(bas['t']) for ad, rx in ELE if ad == 'rutin mac ozeti/sonucu') or any(rx.search(bas['t']) for ad, rx, _, _ in CEZA if ad == 'tekil trafik/kaza/asayiş'):
            for w in ('1', '6', '24', '72'): c['sicak' + w] = round(c['sicak' + w] * .45, 1)
        # yükselen: yoğunluk x çeşitlilik x ivme (hesap kullanıcıya gösterilir)
        yog_s = h6[0]; cesit = h6[1]; ivme = (h6[0] + 1) / (h6[2] + 1)
        c['yuk'] = dict(yogunluk=yog_s, cesit=cesit, ivme=round(ivme, 2), puan=round(math.log2(1 + yog_s) * math.log2(1 + cesit) * min(ivme, 6), 2) if (kb >= 2 and yog_s >= 2) else 0,
                        ilk_saat=round((simdi - c['ilk']) / 3600, 1))
        cikti.append((c, og, bas))
    return cikti

# ------------------------------------------------------------------ Bugün ekranı listeleri
KESINTI = re.compile(r'(?:elektrik|su) kesinti', re.I)
ONE_CIKAN_DIL = ('tr', 'en')
MARKA_TANITIM = re.compile(r"^Red Bull (?!Racing|Leipzig|Salzburg)", re.I)      # sponsor bülteni; Formula 1 ve futbol takımları haberdir
def one_cikanlar(sirali, n=12):
    """Sıcak/yükselen listesi (sıralı girdi): Türkçe arayüzde yalnız Türkçe ve İngilizce başlık; manşet (ilk sıra) varsa Türkçe."""
    uygun = [c for c in sirali if video_dil(c['t'], c['dil']) in ONE_CIKAN_DIL]
    # İlanlar kategori akışında kalır. Aynı alan ve kaynak manşetleri doldurmasın.
    uygun = [c for c in uygun if not T.PERSONEL_ILANI.search(c['t']) and not MARKA_TANITIM.search(c['t'])]
    # Ana sayfaya girmeyenler kendi kategorisinde kalır: soru/SEO ve canlı blog sayfası, kesinti listesi, Türkçe basının yazmadığı yabancı yerel haber.
    uygun = [c for c in uygun if c.get('elen') in (None, '', 'burc/kumar') and not KESINTI.search(c['t'])]
    uygun = [c for c in uygun if c['dil'] == 'tr' or TURKIYE.search(c['t']) or not c.get('alanlar') or c.get('kb', 3) >= 8
             or (c.get('kb', 3) >= 3 and not set(c['alanlar']) <= {'gundem', 'siyaset', 'spor', 'eglence', 'ekonomi'})]
    alan, kaynak, lst, kalan = Counter(), Counter(), [], []
    # İlk üç sıra ülke/dünya/teknoloji gündemidir: spor, magazin ve yalnız Adana'yı ilgilendiren haber dördüncü sıradan başlar.
    ilk3 = [i for i, c in enumerate(uygun) if (c.get('alanlar') or [''])[0] not in ('spor', 'eglence', 'adana') and c.get('kb', 9) >= 4][:3]
    uygun = [uygun[i] for i in ilk3] + [c for i, c in enumerate(uygun) if i not in ilk3]
    for c in uygun:
        a = (c.get('alanlar') or [''])[0]
        k = (c.get('kaynaklar') or [''])[0]
        if a in ('spor', 'eglence') and alan[a] >= 2: continue
        if any(sosyal_ayni(c['t'], x['t']) for x in lst): continue
        if (a and alan[a] >= 3) or (k and kaynak[k] >= 2) or c.get('kb', 9) < 4:
            kalan.append(c)
            continue
        alan[a] += 1
        kaynak[k] += 1
        lst.append(c)
        if len(lst) == n: break
    lst.extend(kalan[:n-len(lst)])
    if lst and lst[0]['dil'] != 'tr':
        ilk = next((c for c in uygun if c['dil'] == 'tr'), None)
        if ilk is not None: lst = [ilk] + [c for c in lst if c is not ilk][:n - 1]
    return lst

SON_SINIR, SON_KAYNAK, SON_EN = 40, 2, 8
DERGI_KUNYE = re.compile(r"\b\d{1,4},\s*\d{3,6}\s*\(\d{4}\)\s*$")        # "The Lancet 408, 10571 (2026)": sayı içindekiler akışı
def dergi_icindekiler(c, bas):
    """Hakemli derginin sayı içeriği (anma/kişi yazısı, yazar yanıtı, makale künyesi): başka basın yazmadıysa 'son gelen haber' değildir."""
    if c['kb'] >= 2: return False
    return bool(DERGI_KUNYE.search(bas['kaynak'])) or ('hakemli-dergi' in bas['nit'] and 'news' not in bas['kaynak'].lower())

def son_gelenler(cikti):
    """En yeni konular: kaynak başına en çok SON_KAYNAK, Türkçe öncelikli (İngilizce en çok SON_EN), diğer diller ve dergi içindekileri girmez."""
    out, kaynak, en = [], Counter(), 0
    for c, _, bas in sorted(cikti, key=lambda x: -x[0]['son']):
        d = video_dil(c['t'], c['dil'])
        if d not in ONE_CIKAN_DIL or dergi_icindekiler(c, bas) or kaynak[bas['org']] >= SON_KAYNAK: continue
        if d == 'en':
            if en >= SON_EN: continue
            en += 1
        kaynak[bas['org']] += 1; out.append(c)
        if len(out) == SON_SINIR: break
    return out

# ------------------------------------------------------------------ Videolar
VIDEO_SAAT = 72
VIDEO_SINIR = 150          # tür başına (tekno/turkiye/dunya/diger): yoğun haber kanalları teknolojiyi dışarı itmesin
VIDEO_SPOR = re.compile(r"maç özeti|geniş özet|\bgol(ler)?\b|uefa|süper lig|premier league|highlights|\bvs\.? ", re.I)
VIDEO_TEKNO = {'tech', 'samsung', 'ios', 'mac', 'mobil', 'win', 'auto', 'sci'}
def video_tur(o, c):
    """tekno | turkiye | dunya | diger. Kanal kategorisi önce; Türkçe gündem kanalı ya da Türkiye geçen konu 'turkiye'."""
    if VIDEO_SPOR.search(o['t']): return 'diger'
    if o['cat'] in VIDEO_TEKNO or set(c['alanlar']) & {'tekno', 'siber', 'bilim'} and o['cat'] not in ('sport', 'ent'): return 'tekno'
    if o['dil'] == 'tr' and o['cat'] in ('tr', 'eco', 'world') or TURKIYE.search(o['t']) and o['cat'] not in ('sport', 'ent'): return 'turkiye'
    if o['cat'] in ('world', 'eco'): return 'dunya'
    return 'diger'

def video_dil(t, dil):
    """Kanal dili yerine başlığın yazısı: Al Jazeera English gibi kanallar Arapça video da yükler."""
    for rx, d in ((r'[\u0600-\u06ff]', 'ar'), (r'[\u0400-\u04ff]', 'ru'), (r'[\u3040-\u30ff]', 'ja'), (r'[\uac00-\ud7af]', 'ko'), (r'[\u4e00-\u9fff]', 'zh')):
        if len(re.findall(rx, t)) >= 4: return d
    return dil

def video_saglik(src, dur, simdi):
    """Videolar başlığı için: etkin YouTube kanallarından kaçı son 3 saatte başarıyla çekildi."""
    yt = [s for s in src.values() if s.get('plat') == 'youtube' and 'youtube.com/feeds/' in s.get('url', '') and s.get('aktif') is not False]
    def zt(x):
        try: return datetime.fromisoformat(x).timestamp()
        except Exception: return 0
    guncel = sum(1 for s in yt if simdi - zt((dur.get(s['id']) or {}).get('son_basari', '')) <= 3 * 3600)
    son = max((zt((dur.get(s['id']) or {}).get('son_kontrol', '')) for s in yt), default=0)
    return dict(toplam=len(yt), guncel=guncel, son_deneme=int(son) or None)

def videolar_uret(cikti, simdi, generated, saglik=None):
    """YouTube kanallarının son 72 saatteki videoları. Video, ait olduğu haber kümesine bağlanır: kümede 2+ bağımsız kaynak
    varsa 'konu' alanı gündemdeki haberi gösterir (videonun konusu başka basında da yazılıyor)."""
    out = []
    for c, og, _ in cikti:
        for o in og:
            if o['plat'] != 'youtube' or simdi - o['z'] > VIDEO_SAAT * 3600: continue
            m = re.search(r'(?:[?&]v=|/shorts/)([\w-]{6,})', o['l'])
            d = dict(id='yt:' + (m.group(1) if m else o['id']), t=o['t'], l=o['l'], i=o['i'] or (m and 'https://i.ytimg.com/vi/%s/hqdefault.jpg' % m.group(1)), kanal=o['kaynak'], sid=o['sid'], dil=video_dil(o['t'], o['dil']), son=int(o['z']), tur=video_tur(o, c))
            if re.search(r'#shorts?\b|/shorts/', o['t'] + ' ' + o['l'], re.I): d['kisa'] = True
            if c['kb'] >= 2: d['konu'] = dict(id=c['id'], t=c['t'], kb=c['kb'])
            out.append(d)
    out.sort(key=lambda x: -x['son'])
    say = Counter(); sec = []
    for v in out:
        if say[v['tur']] < VIDEO_SINIR: say[v['tur']] += 1; sec.append(v)
    out = sec
    return dict(generated=generated, videolar=out, saglik=saglik or {}, kanallar=sorted({(v['sid'], v['kanal']) for v in out}),
                not_='Videolar kanalların kendi YouTube sayfasına bağlanır; içerik hakları kanallara aittir.')

SOSYAL_SINIR = 24
MASA_N = 6
# Paylaşım adayı olmayanlar: soru/SEO sayfası, günlük kesinti listesi, tekil borsa hissesi, spor kulübü işleri, taziye/ziyaret
SOSYAL_RED = re.compile(r"\?\s*$|\b(?:çıkacak|geldi|oldu|var|yatacak|açıklandı) m[ıiuü]\b|elektrik kesinti|su kesinti|\bhisse(?:ye|si|de|ler\w*)?\b|borsası?\b|borsa istanbul|"
                        r"maç(?:ın)? (?:sonucu|özeti)|mağlup etti|\byendi\b|kapıcı muamelesi|dizi seti|veda ziyareti|trafik kazas|kafa kafaya|şarampole|gözaltına alındı|tutuklama talebiyle|"
                        r"\b(?:cheat|walkthrough|tier list|review:|inceleme(?:si)?)\b|power rankings|yasaklı madde|uyuşturucu|sorgulama|sonuçları açıklandı|resm[iî] gazete'de", re.I)
SOSYAL_SPOR = re.compile(r"\b(?:tff|uefa|fifa|euroleague|süper lig|galatasaray|fenerbahçe|beşiktaş|trabzonspor|\w+spor(?:'\w+)?|hakem\w*|derbi\w*|teknik direktör|nba|dört büyük\w*)\b", re.I)
SOSYAL_CEP = re.compile(r"\b(?:motorin\w*|benzin\w*|akaryakıt\w*|asgari ücret\w*|emekli\w*|maaş\w*|gram altın|altın fiyat\w*|kira (?:artış\w*|zam\w*|yardım\w*)|kiracı\w*|vergi\w*|ötv\w*|mtv|fatura\w*|doğal ?gaz\w*|"
                        r"elektriğe|ilaç fiyat\w*|kredi kart\w*|ek ödeme\w*|zam(?:mı|lı|landı|lar)?|indirim\w*|sürekli işçi|personel al\w*|enflasyon\w*|market\w* fiyat\w*)\b", re.I)
SOSYAL_ACIL = re.compile(r"deprem|çöktü|patlama|yangın|\bsel\b|fırtına|kod(?:lu)? uyarı|salgın|\bmers\b|virüs", re.I)
SOSYAL_ETKI = re.compile(r"iphone|ipad|ios\b|android|galaxy|samsung|xiaomi|hyperos|one ui|pixel|telefon|whatsapp|instagram|tiktok|youtube|chatgpt|claude|gemini|playstation|\bps5\b|xbox|\bgta\b|epic games|steam|togg|windows|"
                         r"güvenlik (?:açığ|güncelle)|veri (?:sızıntı|ihlal)|ücretsiz|dolandır", re.I)
SOSYAL_KURUMSAL = re.compile(r"export|ihracat kontrol|çip (?:yasa|kısıt)|\bcongress\b|house passes|programını başlattı|öğrenciyi .{0,40}buluştur|tohum fon|yatırım (?:aldı|turu)|\bosd\b|gümrük birliği|taziye|asırlık|örnek göster|kahve sohbeti|yerli malı haftası|belediye.{0,40}togg|tanıtım videosu|yatırımı .{0,25}aştı", re.I)

SOSYAL_URUN = [(ad, re.compile(rx, re.I)) for ad, rx in (
    ('Hesap ve veri güvenliği', r'güvenlik (?:açığ|güncelle)|veri (?:sızıntı|ihlal)|dolandır|\bflaw\b|breach'), ('Ücretsiz sunuluyor', r'\bücretsiz (?!değil)'),
    ('WhatsApp kullananları ilgilendiriyor', r'whatsapp'), ('Instagram kullananları ilgilendiriyor', r'instagram'), ('YouTube kullananları ilgilendiriyor', r'youtube'),
    ('TikTok kullananları ilgilendiriyor', r'tiktok'), ('iPhone kullananları ilgilendiriyor', r'iphone|\bios\b'), ('Samsung kullananları ilgilendiriyor', r'samsung|galaxy|one ui'),
    ('Xiaomi kullananları ilgilendiriyor', r'xiaomi|hyperos|redmi|\bpoco\b'), ('Android kullananları ilgilendiriyor', r'android|pixel'), ('Windows kullananları ilgilendiriyor', r'windows'),
    ('ChatGPT kullananları ilgilendiriyor', r'chatgpt'), ('Claude kullananları ilgilendiriyor', r'claude'), ('Gemini kullananları ilgilendiriyor', r'gemini'),
    ('Oyuncuları ilgilendiriyor', r'playstation|\bps5\b|xbox|\bgta\b|epic games|\bsteam\b'), ('Togg’u olanları ilgilendiriyor', r'\btogg\b'))]

# Konuyu tek başına belirleyen büyük harfli adlar (KAAN, BILGE). Kurum, ülke ve genel teknoloji kısaltmaları konu sayılmaz.
KISALTMA = re.compile(r"(?<![A-ZÇĞİÖŞÜa-zçğıöşü])[A-ZÇĞİÖŞÜ]{4,}(?![A-ZÇĞİÖŞÜa-zçğıöşü])")
GENEL_KISALTMA = {'TBMM', 'NATO', 'AFAD', 'TÜİK', 'OPEC', 'UEFA', 'FIFA', 'NASA', 'TCMB', 'BDDK', 'EPDK', 'TOKİ', 'MASAK', 'OLED', 'NVME', 'LEAD', 'LIVE', 'UPDATE', 'CANLI', 'SGK', 'ÖSYM', 'KOSGEB', 'TÜBİTAK', 'ASELSAN',
                  'TUSAŞ', 'ROKETSAN', 'BOTAŞ', 'TOGG', 'YOUTUBE', 'BAYKAR', 'HAVELSAN', 'VIDEO', 'EXCLUSIVE', 'BREAKING', 'WATCH', 'SPOR', 'TRNC', 'ISIS', 'DEAŞ'}
def kisaltmalar(t):
    harf = [ch for ch in t if ch.isalpha()]
    if harf and sum(ch.isupper() for ch in harf) > .5 * len(harf): return set()      # tamamı büyük harfli başlık
    return set(KISALTMA.findall(t)) - GENEL_KISALTMA

# Geniş akışta ulaşım da yer alır. Paylaşım için başlığın ürünü veya yeniliği anlatmasını ara.
SOSYAL_YEREL = re.compile(r'\bsiber (?:denetim|devriye)|\bşantaj|siber suç\w* operasyon|faturayla çıktı|faturasıyla (?:çıktı|gündem)', re.I)
SOSYAL_SOYLEM = re.compile(r'\b(?:cumhurbaşkanı|başbakan|bakan|milletvekili|genel başkanı|muhalefet)\b', re.I)
SOSYAL_EYLEM = re.compile(r'\b(?:güvenlik (?:açığ|yama)|güncelleme|veri ihlal|erişim sorunu|ücretsiz|kullanıma açıldı|uygulama mağaza|uyumlu cihaz|ime[iİ]|btk|şarj (?:tüketim|istasyon)|başvuru|indirim|ödeme tarih|süre uzatı|son gün|yürürlüğe girdi)', re.I)
SOSYAL_ULASIM = re.compile(r'^(?:yeni model|raylı sistem|metro hattı|hızlı tren|havalimanı|thy|pegasus|ulaşım|trafik|köprü|otoyol|airlines?|flights?|cancel|delay|passenger|commercial)', re.I)
SOSYAL_SOMUT = re.compile(r'teslim|üretim|sözleşme|ihracat|test (?:uçuş|edil)|güvenlik (?:açığ|yama)|veri ihlal|yürürlüğe|yasalaştı|yayımlandı|kullanıma açıldı|tanıtıldı|çıkış tarih|erişime açıldı', re.I)
SOSYAL_TAHMIN = re.compile(r'\b(?:iddia\w*|söylenti\w*|kulis\w*|sızdırıldı|sızdı|sızıntı\w*|bekleniyor|öngörülüyor|\w+[ae]bilir|rumou?rs?|leaked?|leaks?|could|might|allegedly|reportedly|unconfirmed)\b', re.I)
SOSYAL_IHLAL = re.compile(r'(?:veri\w*|bilgi\w*|şifre\w*|parola\w*)\s+sız(?:dırıldı|dı|ıntı\w*)|\bdata leak\w*', re.I)
SOSYAL_ISLETIM = re.compile(r'\b(?:windows|linux|macos|office|edge|chrome|firefox)\b', re.I)
SOSYAL_MOBIL = re.compile(r'iphone|ipad|\bios\b|android|galaxy|xiaomi|redmi|hyperos|one ui|pixel|telefon|whatsapp|instagram|tiktok|youtube|\bimei\b|akıllı saat', re.I)


SOSYAL_SAYI = re.compile(r'(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d{1,3}\s+bin(?:\s+\d{1,3})?|\d+)\s*(personel|kontenjan|işçi|araç|mAh|GB|TB|TL)\b', re.I)


def sosyal_rakam_farki(t, diger):
    """Tek bir miktarı veren başlıkları aynı birimde kıyasla. Fark teyit gerektirir, yanlışlık kanıtı değildir."""
    def miktar(baslik):
        es = list(SOSYAL_SAYI.finditer(baslik))
        if len(es) != 1: return None
        m = es[0]
        n = HU.kat(m[1]).replace('.', '').split('bin')
        deger = int(n[0]) if len(n) == 1 else int(n[0]) * 1000 + int(n[1].strip() or 0)
        return m[2].lower(), deger, m[0]
    a = miktar(t)
    if not a: return None
    for haber in diger:
        if haber.get('kp'): continue
        b = miktar(haber['t'])
        if b and a[0] == b[0] and a[1] != b[1]: return [a[2], b[2]]
    return None


def sosyal_belirsiz(t):
    """Başlıktaki olasılık veya sızıntı dili teyit sayılmaz. Veri ihlali ayrı bir konu."""
    return bool(SOSYAL_TAHMIN.search(SOSYAL_IHLAL.sub('', t)))


def sosyal_cep(t):
    if re.search(r'\basgari ücret tarifesi|faturayla çıktı|faturasıyla (?:çıktı|gündem)|faturayı (?:kesti|ödetti)', t, re.I): return False
    return bool(SOSYAL_CEP.search(t))


def sosyal_teknoloji(t, al, uzman=False):
    if SOSYAL_YEREL.search(t) and not SOSYAL_SOMUT.search(t): return ''
    if 'siyaset' in al and SOSYAL_SOYLEM.search(t) and not SOSYAL_SOMUT.search(t): return ''
    if KURAL['siber'].search(t) or re.search(r'güvenlik yama|security patch', t, re.I): return 'Güvenlik'
    if KURAL['savunma_guclu'].search(t): return 'Savunma'
    if 'oto' in al and any(not SOSYAL_ULASIM.match(m.group()) for m in KURAL['oto_guclu'].finditer(t)): return 'Otomobil'
    if 'oyun' in al and KURAL['oyun_guclu'].search(t): return 'Oyun'
    if KURAL['yz_guclu'].search(t): return 'Yapay zekâ'
    if SOSYAL_ISLETIM.search(t): return 'Yazılım'
    if SOSYAL_MOBIL.search(t): return 'Telefon ve uygulama'
    if 'bilim' in al and (uzman or KURAL['bilim_guclu'].search(t)): return 'Bilim'
    if 'tekno' in al and (TEKNO_URUN.search(t) or KURAL['tekno_guclu'].search(t)): return 'Teknoloji'
    return ''


def sosyal_ayni(a, b):
    """İki başlık aynı gelişmeyi mi anlatıyor? Gün içinde tekrarlanan akaryakıt/altın/ücret haberleri tek konu sayılır."""
    ga, gb = sosyal_konu(a), sosyal_konu(b)
    if ga and ga == gb: return True
    if (kisaltmalar(a) & kisaltmalar(b)) - {'IMEI'}: return True
    x, y = ({M.kok(w) for w in M.sozcuk(t)} for t in (a, b))
    return len(x & y) >= 3 and len(x & y) / max(1, min(len(x), len(y))) >= .5

def sosyal_konu(t):
    t = HU.kat(t)
    if re.search(r'\bimei\b|\bbtk\b', t) and re.search(r'\b(?:bir|1) yil|365 gun|sebeke baglantisi|kullanilmayan|yedek tut', t): return 'imei-inaktif'
    if re.search(r'\basgari ucret tarifesi', t): return ''
    for ad, rx in (('akaryakit', r'\b(?:motorin|benzin|akaryakit)'), ('altin', r'\bgram altin|\baltin fiyat'), ('asgari', r'\basgari ucret'), ('emekli', r'\bemekli'), ('cokme', r'\benkaz|\bbina\w* .{0,20}cok|\bcoken bina'), ('deprem', r'\bdeprem')):
        if re.search(rx, t): return ad
    return ''

def sosyal_neden(c, t, cep, simdi):
    """Kartta görünen gerekçe: yalnız ölçülen ya da başlıkta görülen şeyler."""
    out = []
    if cep: out.append('Cebe dokunuyor')
    elif SOSYAL_ACIL.search(t): out.append('Can ve mal güvenliği')
    else:
        for ad, rx in SOSYAL_URUN:
            if rx.search(t): out.append(ad); break
    if TURKIYE.search(t): out.append('Türkiye’yi ilgilendiriyor')
    if c['h6'] >= 3: out.append('Son 6 saatte %d haber' % c['h6'])
    return ' · '.join((out + ['%d bağımsız kaynak' % c['kb']])[:3])

def sosyal_sec(adaylar, sinir=SOSYAL_SINIR):
    """İlk altıda aynı başlığa veya markaya yığılmadan uygun kalanları puan sırasıyla ekle."""
    out, marka, alan = [], Counter(), Counter()
    kalan = sorted(adaylar, key=lambda x: (-x[0], -x[1]['son'], x[1]['id']))
    # Gündem seçkisinde "cebe dokunuyor" farklı alanları kapsar, bu rozete konu kotası uygulama.
    for sira, kota in ((3, 1), (MASA_N, 2), (sinir, sinir)):
        sonra = []
        for i, (_, c, k) in enumerate(kalan):
            if len(out) >= sira:
                sonra.extend(kalan[i:]); break
            et = k['etiket']
            if alan[et] >= kota and et != 'Cebe dokunuyor':
                sonra.append(kalan[i]); continue
            mk = canon_bul(c['t']) & MARKA
            if any(sosyal_ayni(c['t'], x['t']) for x in out) or any(marka[m] >= 2 for m in mk): continue
            marka.update(mk); alan[et] += 1; out.append(k)
            if len(out) == sinir: return out
        kalan = sonra
    return out

def sosyal_uret(cikti, simdi, generated):
    """Paylaşım masası: TechTurco (teknoloji) ve Okan Gündem (Türkiye gündemi, cebe dokunan konular). Bir konu yalnız bir listede yer alır."""
    TT_ALAN = {'tekno', 'yz', 'siber', 'oto', 'bilim', 'oyun', 'savunma'}
    OG_ALAN = {'gundem', 'ekonomi', 'siyaset', 'adana'}
    def kart(c, etiket, neden, hassas):
        d = dict(id=c['id'], t=c['t'], s=kisa_ozet(c['s'], 180), i=c['i'], l=c['l'], dil=c['dil'], diller=c['diller'],
                 ks=c['ks'], kb=c['kb'], ilk=c['ilk'], son=c['son'], alanlar=c['alanlar'],
                 kaynaklar=c['kaynaklar'][:6], kanit=c['kanit'], etiket=etiket, neden=neden, og=c['og'][:6], farkli=c['farkli'][:3])
        if hassas: d['hassas'] = 1
        if sosyal_belirsiz(c['t']): d['belirsiz'] = 1
        rakam = sosyal_rakam_farki(c['t'], d['og'])
        if rakam: d['rakam_farki'] = rakam
        return d
    tt_aday, og_aday = [], []
    for c, og, bas in cikti:
        t = bas['t']
        if c['elen'] or c['kb'] < 2 or (simdi - c['son']) > 48 * 3600 or c['dil'] not in ('tr', 'en') or SOSYAL_RED.search(t): continue
        al = set(c['alanlar']); id_kat, id_p = iddiali_bul(t, c['alanlar'])
        taze = math.exp(-(simdi - c['son']) / 3600 / 16)
        spor = bool(SOSYAL_SPOR.search(t)); cep = sosyal_cep(t); hassas = bool(HASSAS.search(t))
        kapsam = 9 * math.log2(1 + min(c['kb'], 24)) + 1.5 * min(c['h6'], 12)     # 36 site ile 12 site arasındaki fark konuyu tek başına belirlemesin
        et = sosyal_teknoloji(t, al, c.get('_uzman')) if al & TT_ALAN else ''
        etki = 14 if SOSYAL_EYLEM.search(t) else 0
        if et and not spor and not hassas:
            if KURUMSAL_B2B.search(t) and not SOSYAL_ETKI.search(t) and not TURKIYE.search(t): continue
            p = (kapsam + etki + (14 if SOSYAL_ETKI.search(t) else 0) + (8 if TURKIYE.search(t) else 0) + (6 if c['n_tr'] else 0)
                 + (4 if c.get('_uzman') else 0) + id_p * .8 - (16 if SOSYAL_KURUMSAL.search(t) else 0)) * taze
            if c['dil'] != 'tr': p *= .8
            if sosyal_belirsiz(t): p *= .72
            tt_aday.append((p, c, kart(c, et, sosyal_neden(c, t, False, simdi), hassas)))
            continue
        if (al & OG_ALAN) and c['dil'] == 'tr' and not spor:
            if SOSYAL_YEREL.search(t) and not SOSYAL_SOMUT.search(t): continue
            if 'siyaset' in al and SOSYAL_SOYLEM.search(t) and not (cep or SOSYAL_SOMUT.search(t) or etki or SOSYAL_ACIL.search(t)): continue
            huk = 'hukuk' in id_kat; acil = bool(SOSYAL_ACIL.search(t))
            if c['kb'] < (2 if cep or huk or acil else 5): continue
            if any(ad in c.get('_ceza', ()) for ad in ('magazin itirafi/polemik', 'rutin siyasi demeç/polemik', 'tekil trafik/kaza/asayiş', 'magazin dedikodusu')): continue
            if KURAL['eglence_guclu'].search(t) and not cep: continue
            dis = bool(YABANCI_ISARET.search(t)) and not TURKIYE.search(t)
            p = (kapsam + etki + (18 if cep else 0) + (6 if huk else 0) + (10 if acil else 0) + id_p * .8 - (10 if dis else 0) - (12 if SOSYAL_KURUMSAL.search(t) else 0)) * taze
            et = 'Cebe dokunuyor' if cep else 'Afet ve sağlık' if acil else 'Dünya' if dis else 'Hukuk' if huk else 'Ekonomi' if 'ekonomi' in al and 'siyaset' not in al else 'Türkiye'
            if sosyal_belirsiz(t): p *= .82
            og_aday.append((p, c, kart(c, et, sosyal_neden(c, t, cep, simdi), hassas)))
    return dict(generated=generated, techturco=sosyal_sec(tt_aday), okangundem=sosyal_sec(og_aday))

def paylasim_kapaklari(cikti):
    """Paylaşım penceresinde isteğe bağlı açılan kaynak fotoğraflarını konu kimliğine göre böl."""
    parcalar = {k: {} for k in '0123456789abcdef'}
    for c, og, _ in cikti:
        gorulen = set()
        kapaklar = []
        for o in og:
            url = o.get('i') or ''
            if not url.startswith('https://') or len(url) > 600 or url in gorulen:
                continue
            gorulen.add(url)
            kapaklar.append(dict(i=url, p=o['kaynak']))
            if len(kapaklar) == 4:
                break
        if any(k['i'] != c['i'] for k in kapaklar):
            parcalar[c['id'][0]][c['id']] = kapaklar
    return parcalar


def haber_izi(og, simdi):
    """Konuyu yazan her haberin kaç dakika önce yayımlandığı (yeniden eskiye). Arayüz bunu zaman çizgisinde nokta olarak çizer."""
    return sorted(max(0, int((simdi - o['z']) // 60)) for o in og)

def masa_uret(sosyal, reels):
    """Bugün'ün üst bölümü: iki hesap için paylaşılacak haberler ve çekilecek Reels konuları. Seçim sosyal.json ile reels.json'daki sıranın kendisidir."""
    cek = []
    for r in sorted(reels, key=lambda r: -r.get('okan_puan', 0)):
        c = r.get('cekim') or {}
        ac = next((x['metin'] for x in c.get('asamalar', []) if x['baslik'] == 'Açılış'), '') or (r.get('hooklar') or [''])[0]
        if not ac or any(sosyal_ayni(r['t'], x['t']) for x in cek): continue
        cek.append(dict(id=r['id'], t=r['t'], i=r.get('i'), kb=r['kb'], son=r['son'], puan=r['okan_puan'], bicim=c.get('format', ''), acilis=ac, **({'teyit': 1} if r.get('teyit') else {})))
        if len(cek) == 4: break
    return dict(tt=sosyal['techturco'][:MASA_N], og=sosyal['okangundem'][:MASA_N], cek=cek)

def gunc_hafif(gunc):
    """Güncellemeler > Yeniler için küçük dosya: sürüm satırları ve yalnız onların haberleri (kaynak listesi `og` haber açılınca iner)."""
    ids = {i for g in gunc['surumler'] for i in g['ids']}
    og = {x['id']: {k: v for k, v in x.items() if k != 'og'} for u in gunc['urunler'] for x in u['ogeler'] if x['id'] in ids}
    return dict(hafif=1, gun=gunc['gun'], turler=gunc['turler'], urunler=[dict(k=u['k'], ad=u['ad']) for u in gunc['urunler']],
                surumler=gunc['surumler'], ogeler=list(og.values()))

GUNC_SAAT = 48
def gunc_yeni(gunc, simdi, n=10):
    """Bugün ekranının güncelleme kutusu: son 48 saatte ilk kez görülen sürümler; telefonlar önde, her ürün en çok 3 kez."""
    oge = {x['id']: x for u in gunc['urunler'] for x in u['ogeler']}
    aday = [g for g in gunc['surumler'] if simdi - g['ilk'] < GUNC_SAAT * 3600 and oge[g['ids'][0]]['dil'] in ('tr', 'en')]
    aday.sort(key=lambda g: -((g['k'] in E.TELEFON_URUNLERI) * 6 + min(g['n'], 12) + (oge[g['ids'][0]]['dil'] == 'tr') * 2 - (simdi - g['ilk']) / 3600 / 6))
    say, out = Counter(), []
    for g in aday:
        if say[g['k']] >= 3: continue
        say[g['k']] += 1; x = oge[g['ids'][0]]
        out.append(dict(ad=g['ad'], k=g['k'], urun=g['urun'], tur=g['tur'], ilk=g['ilk'], n=g['n'], id=x['id'], t=x['t'], x={k: v for k, v in x.items() if k != 'og'}))
    return sorted(out[:n], key=lambda g: -g['ilk'])

def main():
    j = json.load(open('site/feeds.json', encoding='utf-8'))
    src = {s['id']: s for s in json.load(open('sources.json', encoding='utf-8'))}
    try: dur = json.load(open('site/kaynak-durum.json', encoding='utf-8'))
    except Exception: dur = {}
    simdi_dt = datetime.fromisoformat(j['generated']) if j.get('generated') else datetime.now(timezone.utc)
    simdi = simdi_dt.timestamp(); simdi_iso = simdi_dt.isoformat()
    ogeler, n72 = ogeler_kur(j, src, simdi)
    havuz = ozel_ad_havuzu([o['t'] for o in ogeler])
    kumeler = kumele_akis(ogeler, havuz)
    cikti = kumeler_kur(kumeler, simdi)
    # Reels alanı
    for c, og, bas in cikti:
        pr, alt = profil_bul(c, bas['t'])
        c['profil'] = pr; c['reels_alt'] = alt
    reels_son, reels_disi = reels_sec(cikti, havuz, simdi)
    elenen_say = Counter(c['elen'] for c, _, _ in cikti if c['elen'])
    reels_json = []
    for c, og, bas in reels_son:
        d = reels_kart(c, og, bas, simdi)
        u = c['_uyum']
        reels_json.append(dict(id=c['id'], t=c['t'], i=c['i'], l=c['l'], profil=c.get('_reels_profil', c['profil']), alt=c['reels_alt'], alanlar=c['alanlar'], kb=c['kb'], ks=c['ks'], son=c['son'], ilk=c['ilk'], h6=c['h6'],
                               puan=c['r'], kriter=c['_kr'], yabanci=c['sadece_yabanci'], ceza=c['_ceza'], diller=c['diller'], kanit=c['kanit'], **d,
                               kova=c['_kova'], yerli=c['_yerli'], okan_puan=c['_okan'], potansiyel=c['_pot'], teyit=(c['kb'] < 2 and not c['resmi']),
                               uyum=dict(puan=u['puan'], siniflar=u['siniflar'], benzer=u['benzer'], neden=u['neden']),
                               acilis_turleri=acilis_turleri(c['t'], c['alanlar']),
                               og=[dict(t=o['t'], l=o['l'], p=o['p'], z=o['z'], d=o['d']) for o in c['og'][:8]]))
    cekimler = cekim_fikirleri(reels_son, reels_json, simdi)
    secilmis = secilmis_konular(simdi)
    for x in secilmis:
        yas = max(0, (simdi - x['son']) / 86400)
        x['potansiyel'] = dict(puan=max(0, round(.65*x['okan_puan'] + 2*x['ajan_uyum'] + max(0, 12-2*yas) - 2*yas - 10*x['teyit'])),
                               neden=['Editör seçimi', 'Hesap uyumu ve araştırma tarihi'])
    reels_json = sorted(reels_json + [dict(x, secilmis=True) for x in secilmis], key=lambda r: -r.get('okan_puan', 0))
    for r in reels_json:
        if (r.get('cekim') or {}).get('teyit') and not r['teyit']:
            r['potansiyel']['puan'] = max(0, r['potansiyel']['puan'] - 8)
    kova_ad = [('yerli_cep', 'Yerli · cebe dokunan', 'Para, telefon, yasa, güvenlik: hesabının en çok izlenen damarı'),
               ('panik', 'Panik · gizem', 'Kriz, tehlike, gizem: yüksek tavan, yüksek risk (teyit şart)'),
               ('yabanci', 'Yabancı · Türkiye bağlantılı', 'Dünyada konuşulan, Türkiye izleyicisinin hayatına bağlanan'),
               ('gundem', 'Gündem', 'Diğer yerli konular')]
    kovalar = [dict(k=k, ad=ad, aciklama=ac, say=sum(1 for r in reels_json if r.get('kova') == k)) for k, ad, ac in kova_ad]
    H = hesap()
    # kümeleri alanlara dağıt
    os.makedirs(CIKTI, exist_ok=True)
    # Arayüzün (index.tpl.html) okumadığı alanlar dosyalara yazılmaz (2026-11-20, hız raporu madde 7; grep ile doğrulandı).
    # Bellekteki küme (ekler.py, kisisel.py) bu alanları kullanmaya devam eder.
    OKUNMAYAN = {'cat', 'h1', 'h6', 'h24', 'h6o', 'h24o', 'k6', 'k24', 'sicak1', 'sicak6', 'sicak24', 'sicak72', 'yog', 'yog24', 'resmi', 'reels_alt'}
    def sade(c):
        d = {k: v for k, v in c.items() if not k.startswith('_') and k not in OKUNMAYAN and k not in ('yuk', 'r', 'elen', 'kategoriler', 'plat_topluluk', 'sadece_yabanci', 'n_tr', 'ulkeler', 'liderler', 'markalar')}
        if d.get('s'): d['s'] = kisa_ozet(d['s'], 220)
        return d
    alan_json = {}
    _tekno_oyun_rehber = re.compile(r"\b(inceleme|review:|cheat|walkthrough|guide|fps test)\b", re.I)
    def alan_skor(c, a):
        baz = (min(c['kb'], 10) * 2 + c['h6'] * 1.5 + c['h24'] * .3)
        if a in ('tekno', 'yz', 'siber'):
            if c.get('_uzman'): baz += 5.0
            if c.get('dil') not in ('tr', 'en'): baz *= .55
            if a == 'tekno' and _tekno_oyun_rehber.search(c.get('t', '')): baz *= .35
        if T.PERSONEL_ILANI.search(c['t']): baz *= .08
        return baz * math.exp(-(simdi - c['son']) / 3600 / 14)
    for a in ALANLAR:
        lst = [c for c, _, _ in cikti if a in c['alanlar']]
        # alan içi sıralama: yakın zamanda güncellenen, çok kaynaklı ve (teknolojide) birinci el uzman kaynaklı öne
        lst.sort(key=lambda c: -alan_skor(c, a))
        sec = lst[:KUME_ALAN_SINIR]
        ayrilan = Counter()
        # Yabancı dil kontenjanına bir yayınevinin peş peşe gelen haberleri hâkim olmasın.
        # Önce her dilde farklı yayıncıların son haberlerine, sonra kalan sıralamalı adaylara yer ver.
        ek_adaylar = [c for c in lst[KUME_ALAN_SINIR:] if c['dil'] not in ('tr', 'en')]
        kaynak_goruldu = set()
        secilen = set()
        for c in sorted(ek_adaylar, key=lambda c: -c['son']):
            d = c['dil']; k = (d, c['kaynaklar'][0])
            if ayrilan[d] >= DIL_AYRILAN or k in kaynak_goruldu: continue
            ayrilan[d] += 1; kaynak_goruldu.add(k); secilen.add(c['id'])
        for c in ek_adaylar:
            d = c['dil']
            if ayrilan[d] >= DIL_AYRILAN or c['id'] in secilen: continue
            ayrilan[d] += 1; secilen.add(c['id'])
        sec.extend(c for c in ek_adaylar if c['id'] in secilen)
        alan_json[a] = sec
    def kisa_kume(c, og_say=4):
        d = sade(c)
        d['og'] = (d.get('og') or [])[:og_say]
        if d.get('farkli'): d['farkli'] = d['farkli'][:2]
        return d
    def eski_bantlar(a):
        """Ana dosyada olmayan konular: yaş bantlarına bölünür, bant içinde kaynak sayısı ve tazelik puanıyla seçilir, yeniden eskiye sıralanır."""
        ana = {c['id'] for c in alan_json[a]}
        aday = [c for c, _, _ in cikti if a in c['alanlar'] and c['id'] not in ana]
        sonuc = {}
        for ad, en_az, en_cok, sinir in ESKI_BANT:
            band = [c for c in aday if en_az <= (simdi - c['son']) / 3600 < en_cok]
            band.sort(key=lambda c: -(min(c['kb'], 10) * 2 + c['ks'] * .4 + (c['h6'] * 1.5 + c['h24'] * .3 if ad == 'a' else 0) + (c['dil'] == 'tr') * 1.5 - (simdi - c['son']) / 3600 / 24))
            sec_b = sorted(band[:sinir], key=lambda c: -c['son'])
            sonuc[ad] = (sec_b, len(band))
        return sonuc
    def pencere_sayim(a, lst, eski_say):
        """F1 (2026-12-10): arayüz 'gösterilen / toplam' yazabilsin. Pencere (24/72/168 sa) başına
        n = ana dosyada + ilgili bant dosyalarında gerçekten bulunan konu, toplam = alandaki tüm konu (bant sınırından önce).
        Bant sınırları değişmez; yalnız sayı dürüstleşir. Yaş, üretim anına (simdi) göre."""
        out = {}
        for saat, bantlar in ((24, 'a'), (72, 'ab'), (168, 'abc')):
            ana_n = sum(1 for c in lst if simdi - c['son'] < saat * 3600)
            out[str(saat)] = dict(n=ana_n + sum(eski_say.get(b, {}).get('n', 0) for b in bantlar),
                                  toplam=sum(1 for c, _, _ in cikti if a in c['alanlar'] and simdi - c['son'] < saat * 3600))
        return out
    def yaz(ad, nesne):
        with open(os.path.join(CIKTI, ad), 'w', encoding='utf-8') as f: json.dump(nesne, f, ensure_ascii=False, separators=(',', ':'))
    for basamak, kapaklar in paylasim_kapaklari(cikti).items():
        yaz('paylasim-kapak-%s.json' % basamak, dict(generated=j['generated'], kumeler=kapaklar))
    for a, lst in alan_json.items():
        eski_say = {}
        for ad, (sec_b, toplam_b) in eski_bantlar(a).items():
            kl = [kisa_kume(c, 3 if ad == 'a' else 4) for c in sec_b]
            while kl and len(json.dumps(kl, ensure_ascii=False, separators=(',', ':')).encode('utf-8')) > ESKI_BAYT: kl = kl[:int(len(kl) * .9)]
            yaz('eski-%s-%s.json' % (a, ad), dict(generated=j['generated'], alan=a, bant=ad, toplam=toplam_b, kumeler=kl))
            eski_say[ad] = dict(n=len(kl), toplam=toplam_b)
        yaz('kume-%s.json' % a, dict(generated=j['generated'], alan=a, ad=ALAN_AD[a], toplam=sum(1 for c, _, _ in cikti if a in c['alanlar']), eski=eski_say,
                                     pencere=pencere_sayim(a, lst, eski_say), kumeler=[sade(c) for c in lst]))
    sosyal = sosyal_uret(cikti, simdi, j['generated'])
    yaz('sosyal.json', sosyal)
    yaz('kesfet.json', dict(generated=j['generated'], **K.uret(cikti, j, src, simdi, kanonik, sosyal_ayni, lambda t: canon_bul(t) & MARKA, kisa_ozet)))
    yaz('surum.json', dict(generated=j['generated']))   # arayüz tazelik yoklaması için (ozet.json 300 KB yerine birkaç bayt)
    yaz('videolar.json', videolar_uret(cikti, simdi, j['generated'], video_saglik(src, dur, simdi)))
    # ana ekran
    tum = [c for c, _, _ in cikti]
    def ozet_kume(c, w=None):
        d = dict(id=c['id'], t=c['t'], s=kisa_ozet(c['s'], 160), i=c['i'], l=c['l'], dil=c['dil'], ks=c['ks'], kb=c['kb'], ilk=c['ilk'], son=c['son'],
                 alanlar=c['alanlar'], gundem_alt=c['gundem_alt'], kaynaklar=c['kaynaklar'][:6], kanit=c['kanit'], diller=c['diller'])
        return d
    def tam(c, **ek):
        d = ozet_kume(c); d.update(og=c['og'], farkli=c['farkli'], s=kisa_ozet(c['s'], 220)); d.update(ek); return d
    # Bugün'ün üst bölümünde (masa) duran konu, altındaki gündem listesinde başka başlıkla yinelenmesin
    masa = masa_uret(sosyal, reels_json)
    masa_baslik = [x['t'] for x in masa['tt'] + masa['og']]
    izler = {c['id']: haber_izi(og, simdi) for c, og, _ in cikti}
    kart = {}
    def karta(c):
        if c['id'] not in kart:
            kart[c['id']] = tam(c, iz=izler[c['id']], **({'masada': 1} if any(sosyal_ayni(c['t'], t) for t in masa_baslik) else {}))
        return {k: c[k] for k in ('id', 't', 'kb', 'dil', 'son')}
    sicak = {}
    for w in ('1', '6', '24', '72'):
        lst = one_cikanlar(sorted([c for c in tum if c['sicak' + w] > 0], key=lambda c: -c['sicak' + w]), 18)
        sicak[w] = [dict(karta(c), puan=c['sicak' + w]) for c in lst]
    yuk = [karta(c) for c in one_cikanlar(sorted([c for c in tum if c['yuk']['puan'] > 0 and c['yuk']['ilk_saat'] <= 48], key=lambda c: -c['yuk']['puan']))]
    son = [ozet_kume(c) for c in son_gelenler(cikti)]   # Bugün ekranı 24 gösterir; arama indeksi tüm konuları zaten içerir
    # sayılar
    sayim = {a: dict(toplam=sum(1 for c in tum if a in c['alanlar']), son6=sum(1 for c in tum if a in c['alanlar'] and simdi - c['son'] < 6 * 3600), son24=sum(1 for c in tum if a in c['alanlar'] and simdi - c['son'] < 24 * 3600), cok_kaynakli=sum(1 for c in tum if a in c['alanlar'] and c['kb'] >= 3)) for a in ALANLAR}
    # kaynaklar
    # Kaynak görünümü genel önem/dil sınırından önceki kümeleri kullanır. Kartın başlığı ve bağlantısı seçili kurumundur.
    kaynak_akisi = defaultdict(list)
    for c, og, _ in cikti:
        son_yayinlar = {}
        for o in og: son_yayinlar.setdefault(o['sid'], o)
        for sid, o in son_yayinlar.items():
            if sid in src: kaynak_akisi[sid].append((c, o))
    os.makedirs(os.path.join(CIKTI, 'kaynak'), exist_ok=True)
    kay = []
    for sid, s in src.items():
        d = dur.get(sid) or {}
        durum = durum_hesapla(s, d, simdi_iso, simdi, n72)
        sb = d.get('son_basari')
        sessiz = int(simdi - datetime.fromisoformat(sb).timestamp()) if sb else None
        son_yayinlar = sorted(kaynak_akisi.get(sid, ()), key=lambda co: -co[1]['z'])[:KAYNAK_DOSYA_SINIR]
        kaynak_kumeleri = []
        for c, o in son_yayinlar:
            sonuc = sade(c)
            kaynak_oge = next((x for x in c['og'] if x['l'] == o['l']), None)
            if kaynak_oge is None:
                kaynak_oge = dict(t=o['t'][:140], l=o['l'], p=o['kaynak'], z=int(o['z']), d=o['dil'])
            kaynaklar = [o['kaynak']] + [p for p in c['kaynaklar'] if p != o['kaynak']]
            haberler = [kaynak_oge] + [x for x in c['og'] if x['l'] != o['l']][:9]
            sonuc.update(t=o['t'], l=o['l'], s=o['s'], i=o.get('i'), dil=o['dil'], son=int(o['z']), kaynaklar=kaynaklar, og=haberler)
            kaynak_kumeleri.append(sonuc)
        akis_alanlar = Counter(a for c in kaynak_kumeleri for a in c['alanlar'])
        yaz('kaynak/%s.json' % sid, dict(generated=j['generated'], kaynak=sid, kumeler=kaynak_kumeleri))
        kay.append(dict(id=sid, ad=s['name'], calisma=s.get('calisma'), cat=s['cat'], dil=s['lang'], ulke=s.get('ulke'), tip=s.get('tip'), plat=s.get('plat'), url=s['url'], oncelik=s.get('oncelik'),
                        nitelik=s.get('nitelik', []), aktif=s.get('aktif', True), dogrulama=s.get('dogrulama'), pasif_neden=s.get('pasif_neden'),
                        son_kontrol=d.get('son_kontrol'), son_basari=sb, son_haber=d.get('son_haber'), son_hata=d.get('son_hata'), hata=d.get('hata'), kod=d.get('son_kod'),
                        ardisik=d.get('ardisik_basarisiz', 0), ms=d.get('ms'), haber72=n72.get(sid, 0), akis_alanlar=dict(akis_alanlar), sessiz_sn=sessiz, durum=durum, bekle_kadar=d.get('bekle_kadar')))
    durum_say = Counter(k['durum'] for k in kay)
    yaz('kaynaklar.json', dict(generated=j['generated'], saglik=j.get('saglik', {}), kaynaklar=kay, durum_say=dict(durum_say)))
    # arama dizini
    idx = [dict(id=c['id'], t=c['t'], s=c['s'][:70], son=c['son'], kb=c['kb'], a=c['alanlar'], d=c['diller'], k=c['kaynaklar'][:5], e=sorted(set(c['liderler']) | set(c['markalar']) | set(c['ulkeler']))) for c in sorted(tum, key=lambda c: -c['son'])[:2600]]
    yaz('indeks.json', dict(generated=j['generated'], kayitlar=idx))
    # Akış 4: dil başına dosya (Dünya ekranı) ve dil özeti
    kay_dil = Counter(k['dil'] for k in kay if k['aktif'] and not k['id'].startswith('trends-'))
    dil_say = Counter(c['dil'] for c in tum)
    dil_ozet = []
    for d, n in dil_say.most_common():
        lst = sorted([c for c in tum if c['dil'] == d], key=lambda c: -(min(c['kb'], 10) * 2 + c['h6'] * 1.5 + c['h24'] * .3 + 1) * math.exp(-(simdi - c['son']) / 3600 / 10))[:DIL_DOSYA_SINIR]
        ad, tr_ad = DIL_AD.get(d, (d.upper(), d.upper()))
        alan_n = Counter(a for c in tum if c['dil'] == d for a in c['alanlar'])
        dil_ozet.append(dict(k=d, ad=ad, tr=tr_ad, n=n, n24=sum(1 for c in tum if c['dil'] == d and simdi - c['son'] < 86400), kaynak=kay_dil.get(d, 0),
                             alanlar=dict(alan_n), ilk=[dict(id=c['id'], t=c['t'], kb=c['kb'], son=c['son']) for c in lst[:3]]))
        yaz('dil-%s.json' % d, dict(generated=j['generated'], dil=d, ad=ad, tr=tr_ad, kumeler=[sade(c) for c in lst]))
    yaz('diller.json', dict(generated=j['generated'], diller=dil_ozet))
    # Akış 3 ekleri: Google Trends ve Güncelleme Radarı
    trend = E.trendler_uret(j['feeds'], tum, simdi, temizle=lambda t: baslik_temiz(metin_temiz(t)))
    yaz('trendler.json', dict(generated=j['generated'], **trend))
    yaz('reels.json', dict(generated=j['generated'], adaylar=reels_json, elenen=dict(elenen_say),
                           radar=reels_radari(cekimler, reels_json, trend, simdi, bool(H)),
                           kovalar=kovalar, hesap=(H.ozet() if H else None),
                           huni={k[6:]: v for k, v in reels_disi.items() if k.startswith('_huni_')},
                           reels_disi={k: v for k, v in reels_disi.items() if not k.startswith('_huni_')},
                           kriterler=[dict(k=k, w=w, ad=a) for k, w, a in KRITER],
                           not_='Okan puanı: hesabının ölçülmüş geçmişine benzerlik (%60) + editoryal puan (%40). Tahmindir, viral garantisi değildir.'))
    gunc = G.gecmisle_birlestir(E.guncellemeler_uret(tum, simdi), simdi)
    yaz('guncellemeler.json', dict(generated=j['generated'], **gunc))
    yaz('guncelleme-yeni.json', dict(generated=j['generated'], **gunc_hafif(gunc)))
    tr_tr = (trend['ulkeler'].get('TR') or {}).get('trendler', [])
    tam_og = {c['id']: c['og'] for c in tum}      # sosyal kartı 6 kaynak taşır; Bugün'den açılan ayrıntı bütün listeyi göstermeli
    for x in masa['tt'] + masa['og']: x['iz'] = izler[x['id']]; x['og'] = tam_og[x['id']]
    ozet = dict(generated=j['generated'], masa=masa, kart=list(kart.values()), uretim=datetime.now(timezone.utc).isoformat(), saglik=j.get('saglik', {}), kaynak_durum=dict(durum_say),
                sicak=sicak, yukselen=yuk, son=son, sayim=sayim, alanlar=[dict(k=a, ad=ALAN_AD[a]) for a in ALANLAR],
                alt_ad=dict(ALT_AD, **dict(GUNDEM_ALT)),
                trend_tr=[{k: v for k, v in x.items() if k not in ('hn', 'i')} | dict(hn=x['hn'][:1]) for x in tr_tr if x['aktif']][:15],
                guncelleme_ozet=[dict(k=u['k'], ad=u['ad'], n=u['n'], n24=u['n24'], son=u['son'], ilk=next((x['t'] for x in u['ogeler'] if x['dil'] in ('tr', 'en')), u['ogeler'][0]['t'])) for u in sorted(gunc['urunler'], key=lambda u: u['k'] not in E.TELEFON_URUNLERI)[:12]],
                gunc_yeni=gunc_yeni(gunc, simdi), gunc_say=sum(1 for g in gunc['surumler'] if simdi - g['ilk'] < GUNC_SAAT * 3600),
                diller=[{k: v for k, v in x.items() if k != 'alanlar'} for x in dil_ozet],
                reels_ilk=[dict(id=r['id'], t=r['fikir']['baslik'], puan=r.get('okan_puan', r['puan']), profil=r['profil'], kb=r['kb']) for r in sorted((x for x in reels_json if x.get('fikir')), key=lambda x: -x['potansiyel']['puan'])[:6]],
                toplam=dict(haber=len(ogeler), kume=len(cikti), cok_kaynakli=sum(1 for c in tum if c['kb'] >= 3)),
                yontem=dict(
                    sicak='Sıcak konu: son 1/6/24 saatte haber yazan bağımsız kurum sayısı × 3 + o penceredeki haber sayısı × 0,7. En az 2 bağımsız kaynak şart; tek haberle konu sıcak sayılmaz. Ajans kopyaları ve aynı bültenden türeyen haberler tek kaynak sayılır.',
                    yukselen='Yükselen konu: log₂(1+haber yoğunluğu 6 sa) × log₂(1+bağımsız kurum 6 sa) × ivme (son 6 saatteki haber+1 / önceki 6 saatteki haber+1, en çok 6). En az 2 bağımsız kaynak, son 6 saatte en az 2 haber ve ilk haberi 48 saatten yeni olan konular girer.',
                    yogunluk='Yoğunluk değişimi: son penceredeki haber sayısı, bir önceki aynı uzunluktaki pencereyle karşılaştırılır.',
                    kume='Aynı olay: başlık/içerik kelime benzerliği ve ortak seyrek özel ad; farklı dillerde ortak varlık (ülke, lider, şirket) ve sayılar, 18 saat içinde. Yalnız başlık benzerliğiyle farklı olaylar birleştirilmez.'))
    yaz('ozet.json', ozet)
    boy = {f: os.path.getsize(os.path.join(CIKTI, f)) for f in sorted(os.listdir(CIKTI)) if f.endswith('.json')}
    print('oge', len(ogeler), 'kume', len(cikti), 'cok kaynakli(>=3 bagimsiz)', sum(1 for c in tum if c['kb'] >= 3), 'reels', len(reels_json), 'elenen', dict(elenen_say), 'reels disi', dict(reels_disi))
    print({a: v['toplam'] for a, v in sayim.items()})
    print({k: '%dKB' % (v / 1024) for k, v in boy.items()})

if __name__ == '__main__':
    main()
