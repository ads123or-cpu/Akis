import unittest

from akis2 import cekim_fikirleri, reels_radar_acilis
from reels_fikir import KONULAR, fikir_bul
from tests.test_reels_radari import aday, yayin, SIMDI


class CekimFikirleri(unittest.TestCase):
    def test_haber_yogunlugu_tek_basina_yetmez(self):
        for t in ('2027 asgari ücret için gözler ikinci toplantıda', 'Bir telefon görüşmesi gerçekleştirdi',
                  'Apple Watch fiyatlarında indirim', 'Instagram arama geçmişi', 'WhatsApp’a yeni özellik',
                  'Grok CEO’su maaş zammını duyurdu', 'ChatGPT CEO’su yeni bir yönetici tanıttı'):
            self.assertIsNone(fikir_bul(t), t)

    def test_her_fikirde_uygulanabilir_plan(self):
        for _, f in KONULAR:
            self.assertEqual(set(f), {'tur', 'baslik', 'acilis', 'ilk', 'dene', 'sonuc'})
            self.assertNotIn('?', f['acilis'])
            self.assertTrue(all(f.values()))

    def test_eslesme_tekrar_ve_kanit(self):
        baslik = 'WhatsApp fotoğrafları artık orijinal kalitede gönderiyor'
        satirlar, adaylar = [], []
        for i, t in enumerate((baslik, baslik, baslik, baslik, baslik + ' olabilir', baslik)):
            c, a = aday(str(i), t)
            a['teyit'] = i == 0
            a['cekim']['teyit'] = i == 1
            a['potansiyel']['puan'] = 80 - i
            satirlar.append((c, [yayin('a', 'TR', 1), yayin('b', 'TR', 2)][:1 if i == 2 else 2], {}))
            adaylar.append(a)
        sonuc = cekim_fikirleri(satirlar, adaylar, SIMDI)
        self.assertEqual([c['id'] for c, _, _ in sonuc], ['3'])
        self.assertEqual([a['id'] for a in adaylar if a.get('fikir')], ['3'])
        self.assertIn('kitap', reels_radar_acilis(adaylar[3])['ilk'])
