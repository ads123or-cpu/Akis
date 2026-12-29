"""Aynı olayın Türkçe ve İngilizce haberleri tek konu olur, başlık Türkçe seçilir (25 ve 29.12.2026 gerçek başlıkları)."""
import unittest

import akis2 as A
from tests.test_akis2 import oge


# Canlıda binlerce başlıktan çıkan özel ad havuzunun bu başlıklara düşen bölümü (Title Case başlıkta adları ayırır)
HAVUZ = set('google gemini kaan havelsan tusas sony playstation airpods iphone apple windows microsoft roblox ftc samsung galaxy android openai erdogan citrix meta'.split())


def konular(*basliklar):
    """(dil, başlık) listesi -> başlık listelerine ayrılmış konular."""
    og = [oge(t, dil, org='k%d' % i, dk=10 + i) for i, (dil, t) in enumerate(basliklar)]
    return [{o['t'] for o in k['ogeler']} for k in A.kumele_akis(og, HAVUZ)]


GEMINI_TR = ["Google'a siber saldırı: İki Gemini modelinin kodları ele geçirildi", "Google'da siber güvenlik alarmı: İki Gemini modelinin kodları çalındı"]
GEMINI_EN = ['Google hackers steal code linked to Gemini AI in cyber attack', 'Cyber-attackers steal code linked to Google’s Gemini AI models']


class DilKoprusu(unittest.TestCase):
    def birlesir(self, tr, en):
        with self.subTest(en): self.assertEqual(len(konular(('tr', tr), ('en', en))), 1, tr)

    def ayri(self, tr, en):
        with self.subTest(en): self.assertEqual(len(konular(('tr', tr), ('en', en))), 2, tr)

    def test_ayni_olay_iki_dilde_tek_konu(self):
        for tr, en in [
            ("Google'a siber saldırı: İki Gemini modelinin kodları ele geçirildi", 'Hackers Steal Code from Google’s Gemini Models'),
            ('KAAN’da kritik eşik aşıldı: P1 prototipi ilk uçuşunu yaptı', "Turkey's KAAN fighter flies its first production-standard prototype"),
            ('KAAN’IN YENİ PROTOTİPİ KAAN-1 İLK UÇUŞUNU GERÇEKLEŞTİRDİ', 'Turkish Kaan Fighter’s Second Prototype Completes Maiden Flight'),
            ('Sony’den Tartışma Yaratan PlayStation Kararı: Oyuncu Verileri Yapay Zeka Eğitiminde Kullanılacak',
             'PlayStation Privacy Policy Lets Sony Train AI on Player Data, and There Is No Opt-Out Setting'),
            ("AirPods Pro 3’teki güncelleme hatası iPhone’un depolama alanını doldurabiliyor", 'AirPods Pro 3 Firmware Bug Can Fill Up iPhone Storage'),
            ('Microsoft, Windows 11\'deki Fotoğraflar uygulamasının "Galeri" bölümünü büyük ölçüde yapay zekaya yazdırmış',
             "Windows 11 Photos Gallery Was Written Mostly by AI Agents, Microsoft's Photos Team Says"),
        ]: self.birlesir(tr, en)

    def test_farkli_olaylar_ayri_kalir(self):
        for tr, en in [
            # aynı ürün, başka gelişme
            ('HAVELSAN’ın geliştirdiği millî grafik kütüphanesi KAAN P1’in ilk uçuşunda kullanıldı', 'Turkish Kaan Fighter’s Second Prototype Completes Maiden Flight'),
            ('Google, Gemini’nin çocuklar için oluşturabileceği riskler konusunda önceden uyarılmış', 'Hackers Steal Code from Google’s Gemini Models'),
            ('Cumhurbaşkanı Erdoğan KAAN’ın ilk prototip uçuşunun yıl dönümü hakkında açıklama yaptı', 'Second KAAN-1 Fighter Prototype Completes Maiden Flight'),
            # dava açıldı / davada uzlaşıldı
            ('Roblox, Çocuk Güvenliği Davasında 75 Milyon Dolar Ödemeyi Kabul Etti!', "FTC sues Roblox and its CEO for 'empty promises' over child safety claims"),
            # başka model ya da sürüm
            ('Apple’ın son güvenlik güncellemelerinde iPhone için iOS 26 paketi yok', "iOS 27.4 public beta gets a revised build right after Apple's iPhone security update"),
            ('Samsung Galaxy S27 Serisinin Özellikleri Sızdırıldı: Dört Model Geliyor!', 'Samsung Galaxy Fit 4 price and full specs leak through early retail listing'),
            # yalnız genel sözcükler ortak
            ("Android kullanıcıları dikkat: 2027'de bu telefonların güncelleme desteği sona eriyor!", 'Free app update lets Android phones run 64-bit Windows programs made for Intel and AMD PCs'),
            ('OpenAI, sanal düğün düzenleyen yapay zeka modelini yeniden devreye aldı', 'OpenAI resumes experimental AI model use after safety breach'),
        ]: self.ayri(tr, en)

    def test_techturco_turkcesi_olan_konuyu_ingilizce_gostermez(self):
        yabanci = ['Galaxy Buds 4 Pro Get FDA-Cleared Hearing Aid Feature in the US Today', 'Samsung Galaxy Buds 4 Pro get FDA-cleared hearing aid feature']
        og = [oge(t, dil, org='%s%d' % (dil, i), dk=10 + i, cal='tekno') for dil, L in (('tr', GEMINI_TR), ('en', GEMINI_EN + yabanci)) for i, t in enumerate(L)]
        simdi = max(o['z'] for o in og) + 600
        cikti = A.kumeler_kur(A.kumele_akis(og, HAVUZ), simdi)
        tt = A.sosyal_uret(cikti, simdi, 'x')['techturco']
        gemini = [k for k in tt if 'Gemini' in k['t']]
        self.assertEqual([k['dil'] for k in gemini], ['tr'])
        self.assertIn('en', gemini[0]['diller'])
        self.assertEqual([k['dil'] for k in tt if 'Buds' in k['t']], ['en'])      # yalnız yabancı basında: İngilizce kalır

    def test_uc_haberli_yabanci_konu_tek_uyan_baslikla_tasinmaz(self):
        import dil_koprusu as D
        kume = lambda *og: dict(ogeler=list(og), tok=set().union(*(o['tok'] for o in og)), son=max(o['z'] for o in og))
        tr = kume(oge('Hollanda, Meta\'nın Kameralı Gözlüklerini Yasakladı!', 'tr', 'a'))
        en = kume(oge('Dutch court bans Meta camera glasses', 'en', 'b'), oge('Citrix customers told to rotate credentials', 'en', 'c'), oge('Storm closes Lisbon airport', 'en', 'd'))
        ad = lambda t: A.adlar(t, {'meta', 'citrix', 'lisbon'})
        self.assertEqual(len(D.birlestir([tr, en], ad)), 2)
        self.assertEqual(len(D.birlestir([tr, kume(en['ogeler'][0])], ad)), 1)


if __name__ == '__main__': unittest.main()
