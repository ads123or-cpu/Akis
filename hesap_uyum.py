"""Hesap uyumu: @okangulesofficial'in ölçülmüş Reels sonuçlarına göre bir konunun "bu hesapta tutma" olasılığını tahmin eder.

Kaynak veri: hesap/okangulesofficial-reels.json (Instagram herkese açık sayfası, 68 Reels, okuma 07.12.2026). Yalnız ölçülmüş izlenmeler kullanılır;
sayı uydurulmaz. Tahmin iki sinyalden gelir:
  1) konu sınıfı: hesabın geçmişinde o sınıftaki videoların 50 B+ izlenme oranı, genel orana göre (küçük örnek için yumuşatılmış);
  2) en yakın geçmiş video: başlık kök benzerliği (Jaccard) yüksekse o videonun izlenmesi.
Sonuç viral garantisi değil, küçük örneklemde korelasyondur (bkz. SENARYO.md §2).
"""
import json, math, os, re, statistics

KOK = os.path.dirname(os.path.abspath(__file__))
VERI = os.path.join(KOK, 'hesap', 'okangulesofficial-reels.json')
ESIK_VIRAL = 50_000      # "tuttu" sayılan izlenme
ESIK_ZAYIF = 10_000
YUMUSAT = 4              # sınıf oranına eklenen sahte gözlem sayısı (n küçükken genel orana çeker)

# Sınıf = (anahtar, ad, regex). Sınıflar çakışabilir (bir başlık birden çok sınıfa girer). Regex katlanmış (ascii, küçük harf) metinde aranır.
SINIFLAR = [
    ('telefon', 'Telefon / hat / IMEI / 5G / uygulama', r'telefon|imei|btk|\bhat\b|iphone|apple|android|\b5g\b|whatsapp|instagram|sim kart|turkcell|vodafone|turk telekom'),
    ('para', 'Cebe dokunan: para, vergi, zam, borç, kira', r'\btl\b|lira|vergi|maas|borc|\bgss\b|\bhgs\b|\bkira\b|fatura|odeme|\bzam\b|zamm|emekli|asgari|faiz|kredi|\$|dolar|ucret'),
    ('yasa', 'Yasa / yasak / zorunluluk / karar', r'yasak|yasakl|zorunlu|yururluk|\blisans\b|yasal|resmi gazete|yonetmelik|kanun|duzenleme|ceza'),
    ('panik', 'Panik / gizem / ölüm / kriz', r'\b(?:olum|vefat)|siren|mahsur|kiyamet|salgin|silah|savas|kesildi|kelepce|gizem|esrarengiz|ufo|uzayli|nukleer|alarm|tehlike|felaket'),
    ('guvenlik', 'Dolandırıcılık / gözetim / gizlilik', r'dolandir|casus|gozetim|gizlilik|kimlik|dijital guvenlik|hack|sizdi|sizinti|stalk'),
    ('savunma', 'Savunma / silah sanayii', r'tusas|savunma|aselsan|baykar|kara kartal|f-35|s-400|saha 20|\bordu\b|fuze|\bsiha\b|\bi?ha\b'),
    ('sirket', 'Yabancı şirket / ürün / teknoloji', r'nvidia|openai|anthropic|xiaomi|sony|musk|tesla|byd|samsung|google|microsoft|meta\b|zuckerberg|pokemon|gta\b|playstation|xbox|chatgpt|gemini|ios 2\d'),
    ('dis', 'Dış politika / İsrail / Rusya / Çin', r'netanyahu|israil|putin|rusya|\bcin\b|trump|\biran\b|ukrayna|gazze|suriye'),
    ('spor', 'Spor', r'\bmac\b|gol\b|lig\b|transfer|futbol|galatasaray|fenerbahce|besiktas|milli takim|olimpiyat|paralimpik'),
]
_SINIF_RE = [(k, ad, re.compile(p)) for k, ad, p in SINIFLAR]

_TR = str.maketrans('çğıöşüâîûÇĞİÖŞÜÂÎÛ', 'cgiosuaiuCGIOSUAIU')
DURAK = set('ve ile icin ama gibi daha cok bir bu su o da de mi mu ne var yok her bazi kadar sonra once artik bile ise ya hem olan oldu olarak etti edildi yapti yapildi dedi dedik iste iddia haber son dakika video'.split())


def kat(s):
    """Türkçe katlama: küçük harf + ascii (İ/ı sorunsuz)."""
    return str(s or '').replace('İ', 'i').replace('I', 'i').translate(_TR).lower()


def kokler(s):
    """Başlıktan içerik kökleri: katla, kelimeye böl, kısa/durak kelimeyi at, ilk 5 harf (ek farkını yok say)."""
    return {w[:5] for w in re.findall(r'[a-z0-9$]+', kat(s)) if len(w) >= 4 and w not in DURAK}


def sayi(s):
    return int(s) if s is not None else 0


class Hesap:
    def __init__(self, yol=VERI):
        with open(yol, encoding='utf-8') as f: d = json.load(f)
        self.kaynak = d.get('kaynak', ''); self.takipci = d.get('takipci'); self.okuma = d.get('okuma', '')
        self.rows = [r for r in d['reels'] if r.get('izlenme')]
        iz = [r['izlenme'] for r in self.rows]
        self.medyan = int(statistics.median(iz)); self.n = len(iz)
        self.tutan = sum(1 for x in iz if x >= ESIK_VIRAL)
        self.taban = self.tutan / self.n
        for r in self.rows:
            r['_kat'] = kat(r['baslik']); r['_kok'] = kokler(r['baslik'])
        self.sinif = {}
        for k, ad, rx in _SINIF_RE:
            s = [r for r in self.rows if rx.search(r['_kat'])]
            if not s: continue
            h = sum(1 for r in s if r['izlenme'] >= ESIK_VIRAL)
            oran = (h + YUMUSAT * self.taban) / (len(s) + YUMUSAT)
            self.sinif[k] = dict(k=k, ad=ad, n=len(s), tutan=h, medyan=int(statistics.median(r['izlenme'] for r in s)),
                                 oran=round(oran, 3), carpan=round(oran / self.taban, 2) if self.taban else 1.0)

    def siniflar(self, metin):
        t = kat(metin)
        return [k for k, ad, rx in _SINIF_RE if k in self.sinif and rx.search(t)]

    def benzer(self, metin, en_cok=3, esik=0.2):
        a = kokler(metin)
        if not a: return []
        out = []
        for r in self.rows:
            b = r['_kok']
            if not b: continue
            j = len(a & b) / len(a | b)
            if j >= esik: out.append((j, r))
        out.sort(key=lambda x: -x[0])
        return [dict(t=r['baslik'][:90], iz=r['izlenme'], tarih=r['tarih'], b=round(j, 2)) for j, r in out[:en_cok]]

    def uyum(self, metin):
        """-> dict(puan 0-100, siniflar [ad], carpan, benzer [...], neden str). 50 = hesabın ortalaması."""
        sk = self.siniflar(metin)
        # çarpanların log toplamı; çok sınıf aynı etkiyi sayıp şişirmesin diye en güçlü iki artı + en zayıf iki eksi
        lg = sorted((math.log(self.sinif[k]['carpan']) for k in sk), reverse=True)
        poz = [x for x in lg if x > 0][:2]; neg = [x for x in lg if x < 0][-2:]
        z = sum(poz) + sum(neg)
        bz = self.benzer(metin)
        if bz:
            en = bz[0]
            # yakın video ağırlığı benzerlikle artar; 100 B+ güçlü artı, 10 B altı eksi
            w = min(1.0, en['b'] * 2)
            z += w * (0.9 if en['iz'] >= 100_000 else 0.5 if en['iz'] >= ESIK_VIRAL else -0.5 if en['iz'] < ESIK_ZAYIF else 0.0)
        puan = int(round(100 / (1 + math.exp(-z * 1.1))))
        neden = []
        for k in sorted(sk, key=lambda x: -self.sinif[x]['carpan'])[:3]:
            s = self.sinif[k]
            neden.append('%s: hesabında %d videonun %d\'i 50 B+ (medyan %s)' % (s['ad'], s['n'], s['tutan'], fmt(s['medyan'])))
        return dict(puan=puan, siniflar=[self.sinif[k]['ad'] for k in sk], sk=sk, benzer=bz, neden=neden, z=round(z, 2))

    def ozet(self):
        en = sorted(self.rows, key=lambda r: -r['izlenme'])
        return dict(kaynak=self.kaynak, okuma=self.okuma, takipci=self.takipci, n=self.n, medyan=self.medyan,
                    tutan=self.tutan, taban=round(self.taban, 3), zayif=sum(1 for r in self.rows if r['izlenme'] < ESIK_ZAYIF),
                    siniflar=sorted(self.sinif.values(), key=lambda s: -s['carpan']),
                    en_iyi=[dict(t=r['baslik'], iz=r['izlenme'], tarih=r['tarih']) for r in en[:10]],
                    en_zayif=[dict(t=r['baslik'], iz=r['izlenme'], tarih=r['tarih']) for r in en[-8:][::-1]])


def fmt(n):
    if n >= 1_000_000: return ('%.1f Mn' % (n / 1e6)).replace('.', ',')
    if n >= 1000: return ('%d B' % round(n / 1000)) if n >= 10_000 else ('%.1f B' % (n / 1000)).replace('.', ',')
    return str(n)


if __name__ == '__main__':
    import sys
    h = Hesap()
    print(json.dumps(h.ozet(), ensure_ascii=False, indent=1)[:1800])
    for t in sys.argv[1:]:
        print(t, '->', json.dumps(h.uyum(t), ensure_ascii=False))
