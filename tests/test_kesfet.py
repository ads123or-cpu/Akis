"""Keşfet: sıra dışı haber seçimi ve platform akışlarının çözümü (başlıklar 24.12.2026 örnekleminden)."""
import unittest
import akis2 as A, fetch_feeds as F, kesfet as K

BING = """<rss xmlns:News="https://www.bing.com/news/search"><channel>%s</channel></rss>"""
def oge(t, url, kaynak): return ("<item><title>%s</title><link>http://www.bing.com/news/apiclick.aspx?ref=FexRss&amp;aid=&amp;url=%s&amp;c=1</link>"
    "<pubDate>Wed, 23 Dec 2026 11:24:00 GMT</pubDate><News:Source>%s</News:Source><News:Image>http://www.bing.com/th?id=x&amp;pid=News</News:Image></item>") % (t, url, kaynak)

class Platform(unittest.TestCase):
    def test_bing_msn_gercek_yayinci_ve_adres(self):
        x = F.parse((BING % oge('Bilim insanları yıldız keşfetti', 'https%3a%2f%2fwww.msn.com%2ftr-tr%2fa', 'Anadolu Ajansı on MSN')).encode())[0]
        self.assertEqual((x['l'], x['p'], x['i'][:20]), ('https://www.msn.com/tr-tr/a', 'Anadolu Ajansı', 'https://www.bing.com'))

    def test_yasakli_yayincilar_bingden_geri_gelmez(self):
        it = F.parse((BING % (oge('Nothing katlanabilir telefon', 'https%3a%2f%2fshiftdelete.net%2fx', 'SDN') + oge('One UI 10 takvimi', 'https%3a%2f%2fwww.techturco.com%2fx', 'Haber'))).encode())
        it = [i for i in it if not F.yasak_mi(i)]
        self.assertEqual(it, [])   # feeds.json'a da girmez: masa.json üzerinden TechTurco paneline sızardı

    def test_flipboard_yayinci_alan_adindan(self):
        x = '<rss><channel><item><title>Owl crashes into parked car</title><link>https://www.upi.com/Odd/1?utm_source=flipboard</link><source url="u">Weird</source></item><item><title>Bir video sayfası</title><link>https://flipboard.com/video/a/b</link></item></channel></rss>'
        self.assertEqual([i['p'] for i in F.parse(x.encode(), 'https://flipboard.com/topic/weird.rss')], ['upi.com'])

    def test_bolum_sayfasi_haber_degil(self):
        for t in ('Teknoloji Haberleri', 'Son Dakika Teknoloji Haberleri', 'EKONOMİ HABERLERİ', 'MSN', 'msn hava durumu'): self.assertTrue(A.SPAM_BASLIK.search(t), t)
        self.assertFalse(A.SPAM_BASLIK.search('Apple sahte haberleri yapay zekâyla ayıklayacak'))

class SiraDisi(unittest.TestCase):
    def test_girer(self):
        for t, k in (('İngilterede 12 yaşındaki çocuk sahilde 700 bin yıllık mamut dişi buldu', 'kesif'), ("Beypazarı'nda cami bahçesinde geyik görüntülendi", 'doga'),
                     ('GTA 6, 35 Yıllık Super Nintendo Konsolunda Çalıştırıldı', 'tekno'), ('Deaf White Cat Sets Guinness World Record for Loudest Meow', 'ilk'),
                     ('Sadece 13 kişinin yaşadığı kasabaya turist çekmek için sıra dışı bir adım attılar', 'tuhaf'), ('Voyager 1 comes back to life thanks to a 45-year-old fix', 'tekno')):
            self.assertIn(k, [x[0] for x in K.uygun(t)], t)

    def test_girmez(self):
        # İlk altısı: 24.12.2026 ilk canlı turda sızanlar
        for t in ('Hatay’da pes dedirten hırsızlık olayı: Canlarını hiçe sayıp 16 mahalleyi elektriksiz bıraktı', 'Elon Musk: 2027 yılı çok tuhaf geçecek', '2027 Parfüm Trendleri: Sıra Dışı Koku Notaları',
                  'Strange Tale of Stranded Tanker is a Metaphor for Rudderless Bulgaria', "Aslıhan Doğan Turan'ın ilginç alışkanlığı şaşırttı! Banka hesabında bile küsurat istemiyor", '20 yıl sonra özgürlüğüne kavuştu! Kararı açıklayan yargıç bile ağladı',
                  'What was the Christmas star? Science and mystery', 'Washington woman and her dogs rescued from car stuck in snow for 2 days', 'Anne ve babası uyurken evi ateşe verdi! İfadesi şaşkına çevirdi', 'Bir garip olay: Misafirliğe gittiği evde bıçaklandı', 'Baba Vanga’nın 2027 kehanetleri: gizemli hastalık ve yeni dünya',
                  "SAÜ’de 2025 Yılı Bilim Ödülleri: “Hedefimiz Dünyada İlk 500”", 'Ankara İl Sağlık Müdürü Kurtcebe, Beypazarı\'nda incelemelerde bulundu', 'Xiaomi 18 Pro İlk Kez Görüntülendi! Arka Tasarımı İlgi Çekti',
                  'Epic Games Store’un 8. gizemli ücretsiz oyunu Fortune Seller oldu', 'Drone attacks target three oil tankers near Basra, Iraq halts oil exports', 'Yapay zekayla artan siber saldırılar Avrupa\'nın güvenliğini tehdit ediyor'):
            self.assertEqual(K.uygun(t), [], t)

    def test_iki_dildeki_ayni_olay(self):
        self.assertTrue(K.kavramlar('A Dark Matter Detector Has Picked Up a Mysterious Signal') & K.kavramlar('Karanlık madde dedektöründe gizemli sinyal'))
        self.assertEqual(K.sayilar('94 billion DNA letters in 2026'), {'94'})

if __name__ == '__main__': unittest.main()
