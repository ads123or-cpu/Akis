import unittest
import akis2 as A
import hesap_uyum as HU


class VideoOncelik(unittest.TestCase):
    def pot(self, baslik, **ek):
        c = dict(t=baslik, kb=4, son=100000, h6=4, _kr=dict(ilk3=7, gorsel=6))
        c.update(ek)
        return A.reels_potansiyel(c, 65, 100000)

    def test_rutin_haberler(self):
        for t in ['Telefon dolandırıcılığı operasyonunda gözaltı', 'Android Game Launches via Steam',
                  'Turkcell iki ödül aldı', 'Turkcell sponsorluk yaptı',
                  'En çok indirilen ücretsiz iPhone uygulaması ChatGPT oldu', 'Android 17 QPR3 Beta 5.1 rolls out', 'Fenomen oldu']:
            self.assertIsNone(self.pot(t), t)

    def test_hiz_ve_kanit(self):
        t = 'WhatsApp yeni gizlilik ayarını kullanıma açtı'
        yeni = self.pot(t)
        self.assertGreater(yeni['puan'], self.pot(t, son=0)['puan'])
        self.assertGreater(yeni['puan'], self.pot(t, kb=1)['puan'])
        self.assertTrue(yeni['neden'])
        self.assertLessEqual(yeni['puan'], 100)

    def test_yurt_disi(self):
        self.assertIsNone(self.pot('First App Ahead of WhatsApp Ban', sadece_yabanci=True))
        self.assertTrue(self.pot('WhatsApp call recording feature', sadece_yabanci=True))

    def test_yakit(self):
        a = A.reels_olay('Akaryakıta yeni zam')
        self.assertTrue(a)
        self.assertEqual(a, A.reels_olay('Benzine 2 lira zam geldi'))
        self.assertNotEqual(a, A.reels_olay('Benzine indirim'))

    def test_sinif(self):
        h = HU.Hesap()
        self.assertNotIn('panik', h.siniflar('Fenomen oldu'))
        self.assertNotIn('savunma', h.siniflar('Uzmanlara sordu'))
        self.assertNotIn('para', h.siniflar('Rekor kıran film'))
