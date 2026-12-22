"""Tur 13: spam süzgeci, sosyal seçim ve Reels planları (başlıklar 22.12.2026 örnekleminden)."""
import unittest

import akis2 as A
from reels_fikir import fikir_bul


class SpamSuzgeci(unittest.TestCase):
    def test_haber_olmayan_sayfalar_duser(self):
        for t in ('Best Kalshi promo code CBSSPORTS55: Claim $55 bonus', 'How to Watch This Weekend\'s Premier League Matches, Even for Free',
                  'TRT Spor Yıldız 22 Aralık 2026 tarihli Yayın Akışı', 'Son dakika Hatay\'da deprem mi oldu? Az önce deprem Hatay\'da nerede oldu?',
                  'Ogeday kimdir, 2027 Survivor Ogeday kaç yaşında nereli', 'NYT Strands hints and answers for Tuesday',
                  'Concentra yöneticisi 272.659 dolarlık hisse sattı'):
            self.assertTrue(A.SPAM_BASLIK.search(t), t)

    def test_gercek_haber_kalir(self):
        for t in ('California sues DraftKings for allegedly running illegal sports betting platform', 'Van Muradiye’de 5,4 büyüklüğünde deprem: 7 yapı yıkıldı',
                  'Yasa dışı bahis operasyonu: 38 tutuklama', 'Gece yarısı motorine zam geliyor', 'YouTube live stream feature changes on Android',
                  'Elon Musk 9 milyon çocuğa SpaceX hissesi dağıttı'):
            self.assertFalse(A.SPAM_BASLIK.search(t), t)

    def test_istenmeyen_yayinci_tam_ad(self):
        self.assertTrue(A.ISTENMEYEN_YAYINCI.search('Vietnam.vn'))
        self.assertFalse(A.ISTENMEYEN_YAYINCI.search('Vietnam News Agency'))

    def test_site_kunyesi(self):
        self.assertEqual(A.baslik_temiz('Sağlık Bakanlığı 8 bin 939 sürekli işçi alacak - Mynet Yaşam'), 'Sağlık Bakanlığı 8 bin 939 sürekli işçi alacak')
        self.assertEqual(A.baslik_temiz('Zam kapıda! - Bartın Halk Gazetesi'), 'Zam kapıda! - Bartın Halk Gazetesi')


class SosyalSecim(unittest.TestCase):
    def test_ayni_gelisme(self):
        self.assertTrue(A.sosyal_ayni('Gece yarısı motorine zam geliyor!', 'Akaryakıtta tabelalar bir kez daha değişti'))
        self.assertTrue(A.sosyal_ayni('Google Antigravity iPhone ve Android\'e geldi', 'Google Antigravity Android ve iOS uygulaması dağıtıma çıktı'))
        self.assertFalse(A.sosyal_ayni('Hrant Dink cinayetinde yeni soruşturma', 'Çukurova Belediyesine rüşvet operasyonu'))

    def test_paylasim_disi(self):
        for t in ('Ceyhan elektrik kesintisi — 22 Aralık 2026', 'Emeklilikte kademe çıkacak mı? Son durum', 'Borsa İstanbul\'dan yeni tedbir kararı: Bir hisseye iki yasak'):
            self.assertTrue(A.SOSYAL_RED.search(t), t)
        self.assertFalse(A.SOSYAL_RED.search('İlaç fiyatlandırmasında "en düşük fiyat" kuralı gevşedi'))
        self.assertFalse(A.SOSYAL_ACIL.search('Parsel Sorgu uygulaması yenilendi'))


class ReelsPlan(unittest.TestCase):
    def test_cebe_dokunan_konunun_plani_var(self):
        for t in ('Gece yarısı motorine zam geliyor!', 'Sağlık Bakanlığı 8 bin 939 sürekli işçi alacak', 'Irak\'ın ardından İran da GTA 6\'yı yasakladı',
                  'Apple iOS 27.3.1 güncellemesini üç güvenlik açığını kapatarak yayımladı'):
            self.assertTrue(fikir_bul(t), t)

    def test_ilgisiz_konu(self):
        for t in ('FIFA’dan Kayserispor’a alacak dosyalarında 1,8 milyon euroluk fatura', 'Vodafone Türkiye’de 20 Yıl: Yatırımı 630 Milyar TL’yi Aştı',
                  'Desert Ant Labs yapay zeka için 21 milyon euro tohum fon sağladı'):
            self.assertTrue(A.REELS_ILGISIZ.search(A.HU.kat(t)), t)

    def test_kisi_adi_ya_da_derbi_tek_basina_elemez(self):
        for t in ('İmamoğlu davasında karar açıklandı', 'Kılıçdaroğlu açıklama yaptı', 'Galatasaray Fenerbahçe’yi 3-1 yendi: derbide gol yağmuru',
                  'Erdoğan yeni kararı duyurdu', 'Konyaspor kupada finale çıktı'):
            self.assertFalse(A.REELS_ILGISIZ.search(A.HU.kat(t)), t)


if __name__ == '__main__': unittest.main()
