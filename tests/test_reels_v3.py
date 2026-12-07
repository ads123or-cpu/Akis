"""Reels v3: hesap uyumu (ölçülmüş geçmişe göre), kova ayrımı, araştırılmış konu sözleşmesi ve 14 günlük ömür.
Hesap verisi gerçek ölçümdür (hesap/okangulesofficial-reels.json); başlıklar sentetik örneklerdir."""
import json, os, sys, unittest
from datetime import datetime, timezone, timedelta
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import akis2 as A, hesap_uyum as HU

HESAP = os.path.join(KOK, 'hesap', 'okangulesofficial-reels.json')
SECILMIS = os.path.join(KOK, 'hesap', 'secilmis-konular.json')


class HesapUyumu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.H = HU.Hesap()
        with open(HESAP, encoding='utf-8') as f: cls.ham = json.load(f)

    def test_veri_olculmus_ve_kaynakli(self):
        self.assertIn('Instagram', self.ham['kaynak']); self.assertTrue(self.ham['okuma'])
        self.assertEqual(self.H.n, len([r for r in self.ham['reels'] if r.get('izlenme')]))
        self.assertGreater(self.H.n, 50)
        self.assertEqual(self.H.tutan, sum(1 for r in self.ham['reels'] if r.get('izlenme', 0) >= HU.ESIK_VIRAL))
        self.assertAlmostEqual(self.H.taban, self.H.tutan / self.H.n)

    def test_puan_araligi_ve_tutarlilik(self):
        for t in ['', 'Hava durumu', 'BTK yeni IMEI düzenlemesi: telefonu kapanacak', 'Nvidia yeni çipini tanıttı']:
            p = self.H.uyum(t)['puan']; self.assertTrue(0 <= p <= 100, (t, p))
        self.assertEqual(self.H.uyum('BTK IMEI kararı')['puan'], self.H.uyum('BTK IMEI kararı')['puan'])

    def test_hesabin_damari_yabanci_sirket_haberinden_yuksek(self):
        yerli = self.H.uyum('BTK yeni IMEI düzenlemesi: telefonu kapanacak')['puan']
        sirket = self.H.uyum('Nvidia yeni çipini tanıttı')['puan']
        self.assertGreater(yerli, sirket + 10)

    def test_nedenler_olculmus_sayilara_dayanir(self):
        u = self.H.uyum('BTK yeni IMEI düzenlemesi: telefonu kapanacak')
        self.assertTrue(u['neden'])
        for n in u['neden']: self.assertIn('hesabında', n); self.assertIn('50 B+', n)
        for k in u['sk']:
            s = self.H.sinif[k]; self.assertLessEqual(s['tutan'], s['n'])

    def test_ozet_garanti_vermez_ve_sinif_carpani_tutarli(self):
        o = self.H.ozet()
        self.assertEqual(o['n'], self.H.n)
        for s in o['siniflar']:
            self.assertAlmostEqual(s['carpan'], s['oran'] / o['taban'], delta=0.02)
        self.assertIn('viral garantisi', HU.__doc__)

    def test_benzer_video_esigi(self):
        self.assertEqual(self.H.benzer('xyz qwv'), [])
        en = self.ham['reels'][0]['baslik']
        b = self.H.benzer(en)
        self.assertTrue(b and b[0]['b'] >= 0.5)


class KovaVeFormul(unittest.TestCase):
    def test_okan_puani_formulu(self):
        self.assertEqual(A.okan_puan(80, 100), 100); self.assertEqual(A.okan_puan(0, 0), 0)
        self.assertEqual(A.okan_puan(40, 50), int(round(.6 * 50 + .4 * 50)))
        self.assertEqual(A.okan_puan(200, 100), 100)   # editoryal tavan 100

    def test_kova_ayrimi(self):
        self.assertEqual(A.reels_kova({}, ['telefon'], True), 'yerli_cep')
        self.assertEqual(A.reels_kova({}, ['para', 'panik'], True), 'yerli_cep')
        self.assertEqual(A.reels_kova({}, ['panik'], True), 'panik')
        self.assertEqual(A.reels_kova({}, ['telefon'], False), 'yabanci')
        self.assertEqual(A.reels_kova({}, [], True), 'gundem')

    def test_yabanci_kokenli_haber_yerli_sayilmaz(self):
        self.assertTrue(A.YABANCI_ISARET.search('ABD Başkanı Trump faiz indirimi çağrısı yaptı'))
        self.assertTrue(A.YABANCI_ISARET.search('Gazprom doğal gaz depolarından çekim rekoru'))
        self.assertFalse(A.YABANCI_ISARET.search('Tek kullanımlık plastik ürünlere kademeli yasak'))

    def test_kova_kotalari_tanimli(self):
        for k in ('yerli_cep', 'panik', 'yabanci', 'gundem'): self.assertGreater(A.REELS_KOVA_KOTA[k], 0)
        self.assertLessEqual(sum(A.REELS_KOVA_KOTA.values()), A.REELS_TOPLAM + 100)


class AcilisTurleri(unittest.TestCase):
    def test_rakamli_baslik_cebindeki_rakam_onerir(self):
        t = A.acilis_turleri('Kırmızı ışık cezası 6.391 TL oldu')
        self.assertEqual(t[0]['tur'], 'Cebindeki rakam'); self.assertLessEqual(len(t), 3)

    def test_en_cok_uc_tur_ve_ipucu_var(self):
        for b in ['Hava güzel', 'Zam iddiası yalanlandı ama fatura geliyor', 'Telefon kapanabilir']:
            t = A.acilis_turleri(b, ('tekno',)); self.assertTrue(1 <= len(t) <= 3)
            for x in t: self.assertTrue(x['tur'] and x['ipucu'])


class SecilmisKonular(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(SECILMIS, encoding='utf-8') as f: cls.d = json.load(f)

    def test_her_ogede_kaynak_neden_risk_ve_tarih_var(self):
        ids = set()
        for x in self.d['konular']:
            self.assertTrue(x['baslik'].strip(), x)
            self.assertTrue(x['kaynak_url'].startswith('http'), x['baslik'])
            self.assertTrue(x.get('neden') or x.get('tr_baglanti'), x['baslik'])
            self.assertTrue(x.get('risk'), x['baslik'])
            datetime.fromisoformat(x['tarih'])
            self.assertNotIn('?', x.get('acilis_onerisi', ''), x['baslik'])   # SENARYO.md: soru ile açılış yok
            self.assertNotIn(x['baslik'], ids); ids.add(x['baslik'])

    def test_omur_14_gun(self):
        son = max(datetime.fromisoformat(x['tarih']).replace(tzinfo=timezone.utc) for x in self.d['konular'])
        icinde = A.secilmis_konular((son + timedelta(days=1)).timestamp())
        self.assertTrue(icinde)
        self.assertEqual(A.secilmis_konular((son + timedelta(days=A.SECILMIS_OMUR + 2)).timestamp()), [])

    def test_kart_alanlari_ve_okan_puani(self):
        son = max(datetime.fromisoformat(x['tarih']).replace(tzinfo=timezone.utc) for x in self.d['konular'])
        kartlar = A.secilmis_konular(son.timestamp())
        for c in kartlar:
            self.assertTrue(c['secilmis']); self.assertTrue(c['id'].startswith('sk'))
            self.assertIn(c['kova'], ('yerli_cep', 'panik', 'yabanci', 'gundem'))
            self.assertEqual(c['okan_puan'], c['puan']); self.assertTrue(0 <= c['okan_puan'] <= 100)
            self.assertEqual(c['yabanci'], not c['yerli'])
            self.assertEqual(c['okan_puan'], A.okan_puan(c['ajan_uyum'] * 8, c['uyum']['puan']))
        self.assertEqual(len({c['id'] for c in kartlar}), len(kartlar))


class ArayuzSozlesmesi(unittest.TestCase):
    """index.tpl.html: Reels sayfasının v3 parçaları duruyor (kova şeridi, karne, sıra, teyit süzgeci; viral garantisi verilmez)."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(KOK, 'index.tpl.html'), encoding='utf-8') as f: cls.t = f.read()

    def test_parcalar_var(self):
        for k in ['function reelsKarne', 'data-act="rkova"', 'data-act="rkaynak"', 'data-act="rsira"', 'data-act="rteyit"', "case'rkova'", "case'rsira'", "case'rkaynak'", "case'rteyit'",
                  'Hesabında benzeri', 'Açılış türleri', 'Teyit bekliyor', 'viral garantisi değildir']:
            self.assertIn(k, self.t, k)

    def test_eski_anahtarlar_degismedi(self):
        for k in ['akis2-ayar', "case'reelsSifirla'", 'function reelsIsaret']: self.assertIn(k, self.t, k)
        self.assertNotIn('okx', 'rkova rsira rkaynak rteyit')


if __name__ == '__main__':
    unittest.main()
