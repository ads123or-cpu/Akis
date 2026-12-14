import unittest
from akis2 import one_cikanlar


class Vitrin(unittest.TestCase):
    def test_ilan_ve_kaynak_yogunlugu(self):
        adaylar = [dict(t=t, dil='tr', kaynaklar=[k], alanlar=['gundem']) for t, k in [
            ('Başkanlık 255 personel alacak', 'a'),
            ('Birinci haber', 'b'), ('İkinci haber', 'b'), ('Üçüncü haber', 'b'),
            ('Dördüncü haber', 'c')]]
        self.assertEqual([c['t'] for c in one_cikanlar(adaylar, 3)],
                         ['Birinci haber', 'İkinci haber', 'Dördüncü haber'])
        self.assertEqual(len(one_cikanlar(adaylar)), 4)
