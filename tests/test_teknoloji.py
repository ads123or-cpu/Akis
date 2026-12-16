import unittest

import akis2 as A
from tests.test_akis2 import ab, oge, Z0


class Teknoloji(unittest.TestCase):
    def test_model_ve_surum(self):
        for t, beklenen in (
            ('iPhone 21 ekranı sızdı', ['tel-iphone']),
            ('Apple’ın katlanabilir telefonu görüntülendi', ['tel-iphone']),
            ('Galaxy S26 FE ve Galaxy Z Fold8 karşı karşıya', ['tel-samsung']),
            ('Xiaomi 18 Pro Türkiye’ye geldi', ['tel-xiaomi']),
            ('POCO F8 Pro tanıtıldı', ['tel-xiaomi']),
            ('Redmi Note 17 için HyperOS 4', ['tel-xiaomi', 'tel-guncelleme']),
            ('iOS 27.3 çıktı', ['tel-iphone', 'tel-guncelleme']),
            ('Galaxy S27 için One UI 9.5', ['tel-samsung', 'tel-guncelleme']),
            ('Android güvenlik yaması yayımlandı', ['tel-diger', 'tel-guncelleme']),
            ('Motorola Signature 27 parçalarına ayrıldı', ['tel-diger']),
            ('Pixel 11 Pro vs iPhone 21', ['tel-iphone']),
            ('iPhone 18 vs Galaxy S26 Ultra', ['tel-iphone', 'tel-samsung']),
            ('OPPO Find X20 ekranı sızdı', ['tel-diger']),
        ):
            with self.subTest(t=t):
                alt = A.alt_etiket('tekno', t)
                self.assertIn('telefon', alt)
                self.assertEqual([x for x in alt if x.startswith('tel-')], beklenen)
                self.assertTrue(set(alt) <= A.ALT_AD.keys())

    def test_telefon_disindakiler(self):
        for t in ('Samsung Galaxy Watch 9 Golf Edition', 'Galaxy Buds yeni özellik kazandı',
                  'Samsung Galaxy Tab S12 için One UI 9', 'Samsung yeni çip yatırımı planlıyor',
                  'Pixel Watch güncellendi', 'Galaxy Book 6', 'Android Auto güncellemesi geldi',
                  'Redmi Pad 3 için HyperOS güncellemesi', 'Xiaomi 14 inç laptop tanıttı',
                  'Apple TV 4K ayarları', 'Apple Watch apps', 'Wired headphones are back',
                  'Telefon görüşmesinde neler konuşuldu?', 'New phone call scam'):
            with self.subTest(t=t):
                self.assertNotIn('telefon', A.alt_etiket('tekno', t))

    def test_ozet_konu_acmaz(self):
        o = oge('Alienware gaming laptop tanıttı', cal='tekno',
                s='YouTube ve Google üzerinde yeni Galaxy S27 modelini görebilirsiniz.')
        c = A.kumeler_kur([dict(ogeler=[o], son=o['z'])], Z0)[0][0]
        self.assertEqual(c['alt']['tekno'], ['bilgisayar', 'oyun'])

    def test_baslikta_teknoloji_yoksa_alan_disi(self):
        og = [oge(t) for t in ('TCMB zorunlu karşılık uygulamalarını 2028\'e uzattı',
                               'Merkez Bankası kredi büyümesi uygulamasını uzattı',
                               'TCMB KMH uygulamasında süre uzadı')]
        self.assertTrue(A.teknoloji_tanigi_zayif(og))
        self.assertFalse(A.teknoloji_tanigi_zayif([oge(t) for t in ('Banka mobil uygulaması çöktü', 'Mobil uygulama erişime kapandı', 'Kesinti sürüyor')]))
        self.assertFalse(A.teknoloji_tanigi_zayif([oge(t) for t in ('Samsung fabrikasına yatırım', 'Yeni çip fabrikası kuruluyor', 'Yatırım kararı')]))
        self.assertFalse(A.teknoloji_tanigi_zayif(og[:2]))

    def test_ilan_ve_yanlis_eslesme(self):
        self.assertNotIn('tekno', ab('Siber Güvenlik Başkanlığı 255 sözleşmeli personel alacak', {'tekno': 2}))
        self.assertNotIn('oyun', A.alt_etiket('tekno', 'WhatsApp üzerinden dolandırıcıların yeni oyunu'))
        self.assertNotIn('ev', A.alt_etiket('tekno', 'iPhone batarya ve şarj testi'))
