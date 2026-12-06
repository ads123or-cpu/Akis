"""Yaş bantları (eski-<alan>-<a|b|c>.json), kaynak sayısı ve okuma seçenekleri sözleşmesi."""
import json, os, re, unittest
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(KOK, 'site', 'data')
VAR = os.path.exists(os.path.join(D, 'ozet.json'))
TPL = open(os.path.join(KOK, 'index.tpl.html'), encoding='utf-8').read()
BANT = {'a': (0, 24), 'b': (24, 72), 'c': (72, 168)}
BAYT = 1000 * 1024


def j(a): return json.load(open(os.path.join(D, a), encoding='utf-8'))


@unittest.skipUnless(VAR, 'site/data üretilmemiş')
class EskiBantlar(unittest.TestCase):
    def test_bant_dosyalari_ve_sinir(self):
        alanlar = [a['k'] for a in j('ozet.json')['alanlar']]
        for a in alanlar:
            ana = j('kume-%s.json' % a)
            if 'eski' not in ana: continue   # eski akis2.py çıktısı: denetlenmez
            ana_id = {c['id'] for c in ana['kumeler']}
            for b in BANT:
                ad = 'eski-%s-%s.json' % (a, b)
                self.assertTrue(os.path.exists(os.path.join(D, ad)), ad)
                self.assertLessEqual(os.path.getsize(os.path.join(D, ad)), BAYT, ad)
                f = j(ad)
                self.assertIsInstance(f['kumeler'], list)
                self.assertFalse(ana_id & {c['id'] for c in f['kumeler']}, ad + ' ana dosyayla çakışıyor')
            self.assertLessEqual(os.path.getsize(os.path.join(D, 'kume-%s.json' % a)), 1100 * 1024)

    def test_sicak_72(self):
        # sıcak pencereler akis2.py'de sabit; çıktı sürümden bağımsız (fixture/eski veri) olabilir, bu yüzden kaynaktan denetlenir
        src = open(os.path.join(KOK, 'akis2.py'), encoding='utf-8').read()
        self.assertIn("for w in ('1', '6', '24', '72'):", src)
        self.assertIn("'sicak72'", src)


class Kaynaklar(unittest.TestCase):
    def test_kaynak_sayisi_ve_alanlar(self):
        s = json.load(open(os.path.join(KOK, 'sources.json'), encoding='utf-8'))
        s = s if isinstance(s, list) else s.get('kaynaklar', s)
        self.assertGreaterEqual(len(s), 1100)
        ids = [x['id'] for x in s]
        self.assertEqual(len(ids), len(set(ids)), 'yinelenen kaynak kimliği')
        self.assertFalse([x for x in s if re.search(r'shift\s*delete', json.dumps(x), re.I) and x.get('aktif', True)])


class OkumaSecenekleri(unittest.TestCase):
    def test_gorunum_etiketleri(self):
        self.assertIn('Yoğun', TPL)
        self.assertIn('Sakin', TPL)

    def test_okuma_eylemleri_var(self):
        for k in ('yazi', 'satirAra', 'genislik', 'ozet', 'yaziTipi', 'hareket', 'rozetSade', 'grupla', 'okSoluk', 'gorselSec', 'okumaSifirla'):
            self.assertIn("case'%s'" % k, TPL, k)

    def test_ayar_adlari_okx_icermez(self):
        for k in ('yazi', 'satirAra', 'genislik', 'ozet', 'yaziTipi', 'hareket', 'rozetSade', 'grupla', 'okSoluk'):
            self.assertNotIn('okx', k.lower())

    def test_grup_basligi_sticky_degil(self):
        # .liste overflow:hidden olduğu için sticky + top çakışma üretir (Yoğun görünümde başlık satırın üstüne biniyordu)
        m = re.search(r'\.zgrup\{([^}]*)\}', TPL)
        self.assertTrue(m)
        self.assertNotIn('sticky', m.group(1))

    def test_dolgu_dugmesi_koyu_token(self):
        self.assertIn('--vr-d:', TPL)
        self.assertRegex(TPL, r'\.dg\.ana-d\{background:var\(--vr-d\)')


if __name__ == '__main__':
    unittest.main()
