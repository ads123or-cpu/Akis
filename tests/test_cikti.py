"""Üretilmiş site/ çıktısı: YALNIZ belirlenimci denetimler (iş akışında yayın kapısıdır).
Haber akışına bağlı dağılım denetimleri (profil sayısı, sıcak konu varlığı) tests/test_dagilim.py'de ve kapı değildir:
sakin bir gece yarısı bir profilde aday bulunamaması yayını durdurmamalı."""
import json, os, re, unittest
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(KOK, 'site', 'data')
VAR = os.path.exists(os.path.join(D, 'ozet.json'))
def j(a): return json.load(open(os.path.join(D, a), encoding='utf-8'))
ALANLAR = ['gundem', 'tekno', 'yz', 'siyaset', 'spor', 'ekonomi', 'bilim', 'siber', 'savunma', 'oto', 'oyun', 'eglence']
# Savunma Sanayi 2026-11-20'de eklendi: eski akis2.py ile üretilmiş yerel site/data'da dosyası yoksa denetlenmez;
# veriyi üreten sürüm alanı ozet.json'da listeliyorsa dosyası şarttır.
if VAR and 'savunma' not in {a['k'] for a in json.load(open(os.path.join(D, 'ozet.json'), encoding='utf-8')).get('alanlar', [])}:
    ALANLAR.remove('savunma')
YASAK = re.compile(r'shift\s*delete', re.I)
KIMLIK_ALANLARI = {'p', 'kaynak', 'ad', 'l', 'url', 'name', 'id'}   # yayıncı adı, bağlantı, kaynak adı: özet metni DEĞİL

def yasak_ara(n, yol=''):
    """Yalnız yayıncı/bağlantı/kaynak alanlarında ShiftDelete arar (bir Windows rehberinin özeti 'shift delete' diyebilir)."""
    if isinstance(n, dict):
        for k, v in n.items():
            if k in KIMLIK_ALANLARI and isinstance(v, str) and YASAK.search(v): yield yol + '/' + k
            elif k in ('kaynaklar', 'k') and isinstance(v, list):
                for x in v:
                    if isinstance(x, str) and YASAK.search(x): yield yol + '/' + k
            else:
                for r in yasak_ara(v, yol + '/' + k): yield r
    elif isinstance(n, list):
        for i, v in enumerate(n): 
            for r in yasak_ara(v, yol + '[]'): yield r

@unittest.skipUnless(VAR, 'site/data üretilmemiş')
class Cikti(unittest.TestCase):
    def test_json_gecerli(self):
        for a in ['ozet', 'reels', 'kaynaklar', 'indeks', 'trendler', 'guncellemeler'] + ['kume-' + x for x in ALANLAR]: j(a + '.json')
        o = j('ozet.json')
        for k in ('generated', 'sicak', 'yukselen', 'son', 'sayim', 'yontem', 'kaynak_durum', 'toplam'): self.assertIn(k, o)

    def test_trend_ve_guncelleme(self):
        t = j('trendler.json'); g = j('guncellemeler.json')
        for geo in t['sira']:
            for x in t['ulkeler'][geo]['trendler']:
                self.assertTrue(x['t']); self.assertIn(x['firsat'], (True, False) if geo in ('TR', 'US', 'GB') else (None,))
                if x['kume']: self.assertTrue(x['kume']['id'])
        for u in g['urunler']:
            self.assertTrue(u['ogeler'])
            for x in u['ogeler']: self.assertIn(x['tur'], {k['k'] for k in g['turler']})
        o = j('ozet.json'); self.assertIn('trend_tr', o); self.assertIn('guncelleme_ozet', o)

    def test_guncelleme_surumleri(self):
        g = j('guncellemeler.json'); ids = {x['id'] for u in g['urunler'] for x in u['ogeler']}
        for s in g['surumler']:
            self.assertTrue(s['ids'] and set(s['ids']) <= ids); self.assertIn(s['tur'], {k['k'] for k in g['turler']}); self.assertLessEqual(s['ilk'], s['son'])
        self.assertEqual([s['ilk'] for s in g['surumler']], sorted((s['ilk'] for s in g['surumler']), reverse=True))
        self.assertLess(os.path.getsize(os.path.join(D, 'guncellemeler.json')), 1500 * 1024)
        for x in j('ozet.json')['gunc_yeni']: self.assertIn(x['id'], ids)

    def test_yeniler_dosyasi(self):
        # Güncellemeler > Yeniler yalnız bu küçük dosyayla çizilir: her sürüm satırının haberi içinde olmalı.
        y = j('guncelleme-yeni.json'); g = j('guncellemeler.json'); ids = {x['id'] for x in y['ogeler']}
        self.assertEqual(y['surumler'], g['surumler']); self.assertEqual([u['k'] for u in y['urunler']], [u['k'] for u in g['urunler']])
        for s in y['surumler']: self.assertLessEqual(set(s['ids']), ids)
        self.assertLess(os.path.getsize(os.path.join(D, 'guncelleme-yeni.json')), 600 * 1024)

    def test_bugun_masasi(self):
        o = j('ozet.json'); m = o['masa']; tam = {c['id'] for c in o['kart']} | {c['id'] for c in m['tt'] + m['og']}
        so = j('sosyal.json')
        self.assertEqual([c['id'] for c in m['tt']], [c['id'] for c in so['techturco'][:len(m['tt'])]])
        self.assertEqual([c['id'] for c in m['og']], [c['id'] for c in so['okangundem'][:len(m['og'])]])
        for w in o['sicak']:                                              # liste yalnız kimlik taşır; kartı bulunamayan satır boş çizilirdi
            for c in o['sicak'][w]: self.assertIn(c['id'], tam, w)
        for c in o['yukselen']: self.assertIn(c['id'], tam)
        for c in o['kart'] + m['tt'] + m['og']: self.assertEqual(c['iz'], sorted(c['iz'])); self.assertTrue(c['iz'] and c['iz'][0] >= 0)
        for x in m['cek']: self.assertTrue(x['acilis'] and x['t'])
        tam_og = {c['id']: len(c['og']) for a in ALANLAR for c in j('kume-%s.json' % a)['kumeler']}
        for c in o['kart'] + m['tt'] + m['og']:                           # ayrıntı bu karttan açılır: kaynak listesi kırpılmış olamaz
            self.assertGreaterEqual(len(c['og']), tam_og.get(c['id'], 0), c['t'])
        self.assertLess(os.path.getsize(os.path.join(D, 'ozet.json')), 450 * 1024)

    def test_techturco_kaynak_degil(self):
        # 23.12.2026 (Okan): TechTurco kendi sitesi; haber kaynağı olarak görünmez. sosyal.json'daki 'techturco' paylaşım hedefidir.
        rx = re.compile(r'tech\s?turco', re.I)
        def ara(n):
            if isinstance(n, list): return any(map(ara, n))
            if isinstance(n, dict): return any(ara(v) if isinstance(v, (dict, list)) else k in ('l', 'p') and rx.search(str(v)) for k, v in n.items()) or any(rx.search(str(x)) for k in ('kaynaklar', 'k') if isinstance(n.get(k), list) for x in n[k] if isinstance(x, str))
            return False
        for ad in ['ozet', 'indeks', 'reels', 'trendler', 'guncellemeler', 'guncelleme-yeni'] + ['kume-' + a for a in ALANLAR]: self.assertFalse(ara(j(ad + '.json')), ad)
        self.assertFalse([k['id'] for k in j('kaynaklar.json')['kaynaklar'] if rx.search(k['id'] + k['ad'])])

    def test_kesfet(self):
        k = j('kesfet.json')
        self.assertLessEqual(len(k['siradisi']), 60)
        self.assertEqual(len({c['id'] for c in k['siradisi']}), len(k['siradisi']))
        for c in k['siradisi']:
            self.assertIn(c['dil'], ('tr', 'en')); self.assertTrue(c['tur'] and c['neden'] or c['kb'] > 1, c['t'])
            self.assertEqual(bool(c.get('teyit')), c['kb'] == 1, c['t'])
            self.assertFalse({'puan', 'skor', 'potansiyel', 'elen'} & set(c), c['t'])
        for p in k['platformlar']: self.assertLessEqual(len(p['kumeler']), 40, p['ad'])

    def test_diller(self):
        # Akış 4: dil başına dosya; Türkçe/İngilizce dışı diller alan dosyalarında da yer bulur (dil süzgeci boş kalmasın)
        dl = j('diller.json')['diller']; o = j('ozet.json')
        self.assertTrue(dl); self.assertEqual([x['k'] for x in o['diller']], [x['k'] for x in dl])
        alan = {a: j('kume-%s.json' % a)['kumeler'] for a in ALANLAR}
        for x in dl:
            f = j('dil-%s.json' % x['k']); self.assertLessEqual(len(f['kumeler']), 150)
            self.assertLess(os.path.getsize(os.path.join(D, 'dil-%s.json' % x['k'])), 700 * 1024)
            self.assertTrue(all(c['dil'] == x['k'] for c in f['kumeler']), x['k'])
            if x['k'] in ('tr', 'en'): continue
            for a in ALANLAR:
                m = sum(1 for c in f['kumeler'] if a in c['alanlar'])
                self.assertGreaterEqual(sum(1 for c in alan[a] if c['dil'] == x['k']), min(6, m), (x['k'], a))   # DIL_AYRILAN 12 -> 6 (2026-11-20)

    def test_ilk_yukleme_kucuk(self):
        self.assertLess(os.path.getsize(os.path.join(D, 'ozet.json')), 450 * 1024)
        for x in ALANLAR: self.assertLess(os.path.getsize(os.path.join(D, 'kume-%s.json' % x)), 1100 * 1024)

    def test_shiftdelete_kimlik_alanlarinda_yok(self):
        for f in os.listdir(D):
            if f.endswith('.json'): self.assertEqual(list(yasak_ara(j(f))), [], f)
        for f in ('masa.json', 'feeds.json'):
            yol = os.path.join(KOK, 'site', f)
            if os.path.exists(yol): self.assertEqual(list(yasak_ara(json.load(open(yol, encoding='utf-8')))), [], f)

    def test_sicak_ve_yukselen_en_az_iki_bagimsiz(self):
        o = j('ozet.json')
        for w in o['sicak'].values():
            for c in w: self.assertGreaterEqual(c['kb'], 2)
        for c in o['yukselen']: self.assertGreaterEqual(c['kb'], 2)

    def test_kume_yapisi(self):
        for a in ALANLAR:
            for c in j('kume-%s.json' % a)['kumeler'][:60]:
                self.assertIn(a, c['alanlar']); self.assertTrue(c['t']); self.assertTrue(c['og'])

    def test_kaynak_durumu_tutarli(self):
        k = j('kaynaklar.json'); self.assertEqual(sum(k['durum_say'].values()), len(k['kaynaklar']))
        for s in k['kaynaklar']:
            if s['durum'] == 'devre-disi': self.assertFalse(s['aktif'])
            self.assertTrue(s['url'].startswith('http'))

if __name__ == '__main__': unittest.main()


P = os.path.join(D, 'kisisel', 'piril.json')
@unittest.skipUnless(os.path.exists(P), 'kişisel masa üretilmemiş')
class KisiselCikti(unittest.TestCase):
    def test_piril_yalniz_yabanci_ve_ayri(self):
        o = json.load(open(P, encoding='utf-8'))
        self.assertLess(os.path.getsize(P), 1100 * 1024)
        for c in o['kumeler']:
            self.assertNotEqual(c['dil'], 'tr', c['t'])
            for x in c['og']: self.assertNotEqual(x['d'], 'tr', x['t'])
        self.assertEqual(list(yasak_ara(o)), [])
        if VAR:
            self.assertFalse([k['id'] for k in j('kaynaklar.json')['kaynaklar'] if k['id'].startswith('pc-')])
