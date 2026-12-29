"""29 Aralık canlı Bugün ekranındaki başlıklarla seçim ve tekrar regresyonları."""
import unittest

import akis2 as A


class MasaSecimi(unittest.TestCase):
    def test_ayni_sirketin_yerel_akislarini_tek_kurum_say(self):
        for adlar in (('Samsung Newsroom', 'Samsung Türkiye Haber Merkezi', 'Samsung Newsroom Deutschland'),
                      ('PlayStation Blog', 'PlayStation.Blog Deutschland', 'PlayStation.Blog France')):
            self.assertEqual(len({A.kurum(ad,'k') for ad in adlar}), 1)
        self.assertNotEqual(A.kurum('Samsung Newsroom', 'a'), A.kurum('Samsung Community', 'b'))

    def test_basliklarda_farkli_sayilar_ikinci_bakisi_gerektirir(self):
        bas = 'Sağlık Bakanlığı 38 bin personel alıyor! ÖSYM kılavuzu yayımladı'
        diger = dict(t='Sağlık Bakanlığı 29 bin 61 personel alacak', p='Manşet Haber', l='https://example.org/b')
        self.assertEqual(A.sosyal_rakam_farki(bas, [diger]), ['38 bin personel', '29 bin 61 personel'])
        self.assertFalse(A.sosyal_rakam_farki('Sağlık Bakanlığı 29.061 personel alacak', [diger]))
        self.assertFalse(A.sosyal_rakam_farki('29 BİN 61 PERSONEL ALINACAK', [diger]))
        self.assertFalse(A.sosyal_rakam_farki('Sağlık Bakanlığı 39 bin ziyaretçi kabul etti', [diger]))
        self.assertFalse(A.sosyal_rakam_farki('Aylık 34,99 TL', [dict(t='Aylık 99 TL')]))
        self.assertFalse(A.sosyal_rakam_farki('128 GB ve 256 GB arasında seçim', [dict(t='512 GB')]))
        self.assertFalse(A.sosyal_rakam_farki(bas, [dict(diger,kp='ajans')]))
        self.assertTrue(A.sosyal_rakam_farki('Telefon 5.000 mAh pil taşıyor', [dict(t='Telefon 5500 mAh pil taşıyor')]))

    def test_ulasim_otomobil_degil(self):
        for t in ['İGA İstanbul Havalimanı 2026’yı Yaklaşık 86 Milyon Yolcuyla Kapatıyor',
                  'İMO Adana’dan 2. Etap Hafif Raylı Sistem Uyarısı', 'Yeni model geliyor',
                  'Trafik cezaları artacak']:
            self.assertFalse(A.sosyal_teknoloji(t, {'gundem', 'oto'}), t)
        for t in ['Türkiye’de elektrikli araç sayısı 520 bini aştı', 'Togg için yeni şarj istasyonları',
                  'Havalimanına sürücüsüz otomobil geliyor']:
            self.assertEqual(A.sosyal_teknoloji(t, {'gundem', 'oto'}), 'Otomobil')

    def test_soylem_ve_asayis_urun_haberi_degil(self):
        for t in ["Ankara'da jandarmadan siber denetim! 395 internet sitesine erişim engeli getirildi",
                  'Cumhurbaşkanı Erdoğan: Yapay zekanın sınırları tüm yönleriyle ele alınmalıdır',
                  '3 gün boyunca yapay zeka şantajına maruz kalmış! Okul müdürünün eşi isyan etti',
                  'Cumhurbaşkanı Erdoğan: Türkiye’nin potansiyelini küçümseyenlere cevabı KAAN ile verdik']:
            self.assertFalse(A.sosyal_teknoloji(t, {'siber','gundem','savunma','siyaset','yz','tekno'}), t)
        self.assertEqual(A.sosyal_teknoloji('Cumhurbaşkanı Erdoğan duyurdu: KAAN ilk test uçuşunu yaptı', {'savunma', 'siyaset'}), 'Savunma')
        self.assertEqual(A.sosyal_teknoloji('Windows için yeni güvenlik yaması', {'tekno', 'siber'}), 'Güvenlik')
        self.assertEqual(A.sosyal_teknoloji('Windows 11 güncellemesi geldi', {'tekno'}), 'Yazılım')
        self.assertEqual(A.sosyal_teknoloji('Epic Games Store’un yeni oyunu ücretsiz', {'oyun'}), 'Oyun')

    def test_ayni_duzenleme_baska_bir_imei_haberini_gizlemez(self):
        k = "Eski telefonunu yedek tutanlar için BTK'nın bir yıl kuralı devrede"
        self.assertTrue(A.sosyal_ayni(k, "IMEI düzenlemesi 2027'de de devam ediyor: Milyonlarca telefonun şebeke bağlantısı kesilebilir!"))
        self.assertFalse(A.sosyal_ayni(k, 'IMEI kayıt ücretine zam geldi'))
        self.assertFalse(A.sosyal_ayni('IMEI kayıt ücreti değişti', 'IMEI şebeke bağlantısı kesilecek telefonlar açıklandı'))

    def test_fatura_ve_tarife(self):
        self.assertFalse(A.sosyal_cep('Hastaneden 11 bin 679 TL’lik faturayla çıktı! Testo Taylan isyan etti'))
        self.assertFalse(A.sosyal_cep('2027 yılı arabuluculuk asgari ücret tarifesi açıklandı'))
        self.assertTrue(A.sosyal_cep('Öğrencilere su faturalarında yüzde 50 indirim'))
        self.assertTrue(A.sosyal_cep('Asgari ücrete yeni zam'))

    def test_belirsizlik_ihlalle_karismasin(self):
        for t in ['Galaxy S27 Ultra, S26 Ultra’nın gerisinde kalabilir', 'iPhone 18 tarihi sızdı',
                  'iPhone 18 için 10 Mart iddiası', 'Akaryakıta zam bekleniyor', 'Galaxy S27 could ship in May']:
            self.assertTrue(A.sosyal_belirsiz(t), t)
        for t in ['Veri sızıntısı bildirildi', 'Kullanıcı verileri sızdı', 'Windows güvenlik güncellemesi yayımlandı']:
            self.assertFalse(A.sosyal_belirsiz(t), t)

    def test_ilk_altilida_tek_konu_yigilmasin_ve_sira_tekrarlanabilsin(self):
        a = [(99-i,dict(id=str(i),t=t,son=i),dict(id=str(i),t=t,etiket='Teknoloji' if i<5 else 'Oyun')) for i,t in
             enumerate(['MacBook Air','Android 17','Windows 11','Yeni QR kod','Yazıcı fiyatları','Epic Games','Steam çıkışı'])]
        l=A.sosyal_sec(a)
        self.assertIn('5', [x['id'] for x in l[:4]])
        self.assertEqual(len(l), len(a))
        a=[(1,c,k) for _,c,k in a]
        self.assertEqual(A.sosyal_sec(a), A.sosyal_sec(reversed(a)))
