"""Güncelleme kapsaması, sürüm gruplama, geçmiş ve resmî kayıt okuma (ağsız). Başlıklar 14-23.12.2026 akışından gerçek örneklerdir."""
import json, os, tempfile, time, unittest
from datetime import datetime, timezone
import akis2 as A
import ekler as E
import guncelleme as G

SIMDI = int(time.time())


def kume(i, t, kb=1, l=None, dil='en', once=0, og=()):
    return dict(id=i, t=t, l=l or 'https://x.com/' + i, son=SIMDI - once, ilk=SIMDI - once, kb=kb, ks=kb, dil=dil, kaynaklar=['K' + i], alanlar=['tekno'], og=list(og))


def tek(t, **k):
    r = E.guncellemeler_uret([kume('a', t, **k)], SIMDI)['urunler']
    return (r[0]['k'], r[0]['ogeler'][0]['tur']) if r else None


class Kapsama(unittest.TestCase):
    def test_kacan_guncellemeler_yakalanir(self):
        for t, k in [("Apple'dan Mac'lere Kritik Güncelleme! İki Güvenlik Açığı Kapatıldı", 'macos'),
                     ('Samsung, Galaxy Watch 7 LTE ve Watch Ultra için One UI 9 betasını bitirdi', 'oneui'),
                     ('Xiaomi Confirms HyperOS 4 India Rollout: Eligible Phone List', 'hyperos'),
                     ('New Galaxy Z Fold 6, Z Flip 6 updates bring December 2026 security patch', 'oneui'),
                     ('Apple Seeds Revised First Betas of iOS 27.4 and More', 'ios'),
                     ('Galaxy A57, A56, A54 get December 2026 security update', 'oneui'),
                     ('Galaxy S23 FE aralık güncellemesini alıyor', 'oneui'),
                     ('WhatsApp introduces instant photos and videos on Android', 'whatsapp'),
                     ('WhatsApp, Android betasında mesaj zamanlama kısayolunu açtı', 'whatsapp'),
                     ('Apple eski saatler için watchOS 26.6.2’yi çıkardı', 'watchos'),
                     ('OnePlus Rolls Out December C30P01 Update With 3 Upgrades', 'oxygenos'),
                     ('Google System Updates December 2026: Latest Info and What’s New', 'android'),
                     ('SteamOS 3.10 Update Enables NVIDIA Support', 'oyun'),
                     ('Vivo just opened OriginOS 7 beta recruitment for 14 flagship devices', 'digertel'),
                     ('Galaxy Buds 3 Pro yeni yazılım alıyor, Buds 4 Pro güncellemesi yayılıyor', 'giyilebilir'),
                     ('Tesla 2026.44.25.3 Rolls Out With Grok Messaging and Blind Spot Camera Updates', 'arac'),
                     ('iPhone kullanıcıları dikkat: Apple’dan acil güncelleme çağrısı', 'ios')]:
            with self.subTest(t): self.assertEqual((tek(t) or [None])[0], k)

    def test_chrome_bulteni(self):
        self.assertEqual(tek('Stable Channel Update for Desktop', l='https://chromereleases.googleblog.com/2026/12/a.html'), ('chrome', 'yayinda'))

    def test_guncelleme_olmayanlar(self):
        for t in ('WhatsApp scammers exploit stolen Hostelworld booking details', "WhatsApp'ta depolama alanı nasıl boşaltılır?", 'Meta’s WhatsApp AI rival block faces India antitrust review',
                  'Budget Android 17 tablet launches with 10.1-inch display, Wi-Fi 6 and expandable storage', 'Philips A18, Android 17 Go ile kutudan çıkıyor',
                  'Vampire Survivors "Final Update" DLC Terraria collab announced with another free update out now', 'Xbox was down — latest updates after thousands unable to connect',
                  'PHP Security Update Fixes 5 Critical Flaws, Including mod_php RCE', 'Weekly Update 535: Live From Oslo With Stefán',
                  'Price cut: Get Microsoft Office 2024 Pro Plus and Windows 11 Pro for just $44', "Persona 5: The Phantom X adds P3R's Elizabeth as a new playable character"):
            with self.subTest(t): self.assertIsNone(tek(t))

    def test_kilavuz_ve_beklenti_yazisi_yeni_surum_degil(self):
        """25.12.2026: Bugün'deki 'Yeni güncellemeler' kutusunda sürüm haberi gibi duran yazılar."""
        for t in ("Can't Get The Latest iOS Update On Your iPhone? Try These Fixes", 'Android 18 early preview: What to expect for the next update',
                  '4 Google Maps desktop features the phone app hides', 'Google Keep has a hidden feature to recover lost files',
                  'Microsoft, iOS 27 Kullanıcıları İçin Defender Güvenlik Uyarısı Yayınladı',
                  'iOS 26 İçin Güvenlik Güncellemeleri Durdu mu? Apple’dan iPhone Kullanıcılarını İlgilendiren Değişiklik'):
            with self.subTest(t):
                r = E.guncellemeler_uret([kume('a', t)], SIMDI)['urunler']
                self.assertEqual([x for x in r if G.yayin_mi(x['k'], x['ogeler'][0])], [])
        for t in ("(LEAD) Fitch maintains S. Korea's rating at 'AA-' with stable outlook", "Apple's TikTok Account Apparently Hacked [Update: Fixed]", 'PS5 jailbreak reaches firmware 14.23'):
            with self.subTest(t): self.assertIsNone(tek(t))

    def test_soru_isaretli_gercek_surum_kalir(self):
        for t in ('Apple, macOS 27.3 sürümünü yayınladı! Neler geldi?', 'Missing Arc? Brave’s frameless Focus Mode is now rolling out on Stable',
                  'WhatsApp SIM Binding Feature Starts Rolling Out Ahead of January 1 Deadline: What Users Should Know',
                  "WhatsApp Testing New Message Scheduling Shortcut on Android: Here's How it Works"):
            with self.subTest(t):
                r = E.guncellemeler_uret([kume('a', t)], SIMDI)['urunler'][0]
                self.assertTrue(G.yayin_mi(r['k'], r['ogeler'][0]))

    def test_urun_basina_sinir_yok(self):
        r = E.guncellemeler_uret([kume(str(i), 'iOS 27.%d update released' % i) for i in range(45)], SIMDI)
        self.assertEqual(r['urunler'][0]['n'], 45); self.assertEqual(len(r['urunler'][0]['ogeler']), 45)


class TechTurcoKaynakDegil(unittest.TestCase):
    def test_toplayicidan_ve_dogrudan_gelen_elenir(self):
        d = datetime.fromtimestamp(SIMDI - 60, timezone.utc).isoformat()
        def o(t, l, p=''): return dict(t=t, l=l, p=p, d=d)
        f = dict(feeds=dict(gn=dict(name='Google Haberler', lang='tr', cat='tech', items=[
            o('Galaxy S26 için aralık güncellemesi dağıtılıyor', 'https://news.google.com/rss/articles/a', 'TechTurco'),
            o('Redmi Note 17 HyperOS 4 güncellemesini aldı', 'https://www.techturco.com/redmi', 'Başka Site'),
            o('iOS 27.4 beta sürümü geliştiricilere açıldı', 'https://news.google.com/rss/articles/b', 'Webtekno')])))
        ogeler, _ = A.ogeler_kur(f, dict(gn=dict(id='gn', name='Google Haberler', cat='tech')), SIMDI)
        self.assertEqual([x['l'] for x in ogeler], ['https://news.google.com/rss/articles/b'])


class Surum(unittest.TestCase):
    def test_surum_adi(self):
        for t, ad in [('iOS 27.3.1 Yayınlandı', 'iOS 27.3.1'), ('Apple rolls out updated iOS 27.4 beta 2 to developers', 'iOS 27.4 beta 2'),
                      ('Apple, iOS 27.4’ün ilk geliştirici betasını 22 Aralık’ta yeniledi', 'iOS 27.4 beta (yenilendi)'), ('iOS 27.4 beta 1 v2 (24D5036l)', 'iOS 27.4 beta (yenilendi)'),
                      ('Windows 11 KB5135566 released', 'KB5135566'), ('Galaxy S23 FE aralık güncellemesini alıyor', 'Aralık güncellemesi'),
                      ('One UI 9 Watch güncellemesi Galaxy Watch6 için yayınlandı', 'One UI 9 Watch'), ('Android 17 QPR3 Beta 6 rolls out', 'Android 17 QPR3 beta 6'),
                      ('WhatsApp introduces instant photos', '')]:
            with self.subTest(t): self.assertEqual(G.surum_bul(t)[0], ad)

    def grup(self, *ks): return G.surumlere_ayir(E.guncellemeler_uret(list(ks), SIMDI)['urunler'])

    def test_ayni_surum_tek_satir_turkce_baslik(self):
        g = self.grup(kume('a', 'Apple releases iOS 27.3.1 for iPhone', kb=5, once=7200), kume('b', 'iOS 27.3.1 yayınlandı', dil='tr', once=3600), kume('c', 'iOS 27.4 beta 1 released', once=60))
        self.assertEqual([x['ad'] for x in g], ['iOS 27.4 beta', 'iOS 27.3.1']); self.assertEqual(g[1]['ids'], ['b', 'a']); self.assertEqual(g[1]['ilk'], SIMDI - 7200)

    def test_yeni_cihaz_dagitimi_gomulmez(self):
        g = self.grup(kume('a', 'Galaxy S24 December 2026 security update released'), kume('b', 'Galaxy A56 gets December 2026 security update'), kume('c', 'Samsung Galaxy S24 December security patch rolls out'))
        self.assertEqual(sorted(len(x['ids']) for x in g), [1, 2])

    def test_surum_adsiz_ayni_gelisme_tek_satir(self):
        g = self.grup(kume('a', 'YouTube Music gets Library pins, but fullscreen art looks Premium-only'), kume('b', 'YouTube Music rolling out fullscreen cover art, Library pinning'),
                      kume('c', 'WhatsApp Rolls Out Quantum-Resistant Encryption'), kume('d', 'WhatsApp is rolling out a feature to loop short videos on Android'))
        self.assertEqual(sorted(len(x['ids']) for x in g), [1, 1, 2])

    def test_farkli_kanal_ve_cihaz_ayri_kalir(self):
        g = self.grup(kume('a', 'Dev Channel Update for ChromeOS / ChromeOS Flex', l='https://chromereleases.googleblog.com/1'), kume('b', 'Stable Channel Update for ChromeOS / ChromeOS Flex', l='https://chromereleases.googleblog.com/2'),
                      kume('c', 'Galaxy S25 için kilit ekranı saat hatasını düzelten güncelleme çıktı', dil='tr'), kume('d', 'Galaxy A56 için kilit ekranı saat hatasını düzelten güncelleme çıktı', dil='tr'))
        self.assertEqual(sorted(len(x['ids']) for x in g), [1, 1, 1, 1])

    def test_ozellik_yazisi_yeni_guncelleme_sayilmaz(self):
        g = self.grup(kume('a', 'iOS 27.3.1 released', once=90000), kume('b', '10 new iOS 27.3.1 features to try'))
        self.assertEqual(len(g), 1); self.assertEqual(g[0]['son'], SIMDI - 90000); self.assertEqual(g[0]['ids'], ['a', 'b'])


class Gecmis(unittest.TestCase):
    def test_kaynaktan_dusen_guncelleme_saklanir_eskiyen_silinir(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, 'g.json')
            G.gecmisle_birlestir(E.guncellemeler_uret([kume('a', 'iOS 27.3.1 released')], SIMDI), SIMDI, yol)
            r = G.gecmisle_birlestir(E.guncellemeler_uret([kume('b', 'iOS 27.4 beta released')], SIMDI), SIMDI + 3 * 86400, yol)
            self.assertEqual({x['id'] for x in r['urunler'][0]['ogeler']}, {'a', 'b'})
            r = G.gecmisle_birlestir(E.guncellemeler_uret([kume('z', 'iOS 27.3.1 released', l='https://x.com/a')], SIMDI), SIMDI, yol)
            self.assertEqual(sorted(x['id'] for x in r['urunler'][0]['ogeler']), ['b', 'z'])      # aynı bağlantı yinelenmez
            r = G.gecmisle_birlestir(dict(urunler=[]), SIMDI + (G.GUN + 1) * 86400, yol); self.assertEqual(r['urunler'], [])


class EskiSurum(unittest.TestCase):
    def uret(self, yol, simdi, *ks): return G.gecmisle_birlestir(E.guncellemeler_uret(list(ks), simdi), simdi, yol)['surumler']

    def test_eski_surum_yeni_yaziyla_yeni_gorunmez(self):
        # canlıda görüldü: çıkış haberi pencereden düştü, 17 saatlik yazı iOS 27.3'ü yeni gösterdi
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, 'g.json')
            s = self.uret(yol, SIMDI, kume('a', 'iOS 27.3 released with a security update', once=3600), kume('b', 'iOS 27.3 just gave StandBy a huge upgrade', once=6 * 86400))
            self.assertEqual(s[0]['ilk'], SIMDI - 6 * 86400)
            s = self.uret(yol, SIMDI + 30 * 86400, dict(kume('c', 'iOS 27.3 released: update now'), son=SIMDI + 30 * 86400, ilk=SIMDI + 30 * 86400))
            self.assertEqual((s[0]['ilk'], s[0]['ids']), (SIMDI - 6 * 86400, ['c']))

    def test_beklenti_yazisi_cikisi_eskitmez(self):
        with tempfile.TemporaryDirectory() as d:
            s = self.uret(os.path.join(d, 'g.json'), SIMDI, kume('a', 'iOS 27.3.1 released'), kume('b', 'iOS 27.3.1 update expected to arrive soon', once=4 * 86400))
            self.assertEqual(s[0]['ilk'], SIMDI)

    def test_kume_saati_ileri_kaymaz_ve_eski_bicim_okunur(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, 'g.json')
            with open(yol, 'w') as f: json.dump([dict(k='oneui', ad='Samsung One UI', grup='x', x=dict(kume('a', 'Galaxy S24 gets One UI 9 update', once=5 * 86400), tur='yayinda'))], f)
            s = self.uret(yol, SIMDI, kume('a', 'Galaxy S24 gets One UI 9 update', once=60))
            self.assertEqual(s[0]['ilk'], SIMDI - 5 * 86400)

    def test_eleme_kurali_gecmise_de_uygulanir(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, 'g.json')
            with open(yol, 'w') as f: json.dump(dict(surum={}, ogeler=[dict(k='windows', ad='Windows', grup='x', x=dict(kume('a', 'WhatsApp Beta for Windows 11 Added Emoji Search in 2022'), tur='beta'))]), f)
            self.assertEqual(self.uret(yol, SIMDI, kume('b', 'iOS 27.3 released'))[0]['ids'], ['b'])
            self.assertNotIn('2022', open(yol).read())

    def test_gecmis_yil_yazisi_girmez(self):
        self.assertIsNone(tek('WhatsApp Beta for Windows 10 and 11 Added Colon-Based Emoji Search in 2022'))
        self.assertIsNotNone(tek('Galaxy A56 gets last security update in %d' % time.localtime(SIMDI).tm_year))


class Resmi(unittest.TestCase):
    def test_xiaomi(self):
        gun = time.strftime('%Y-%m-%d', time.gmtime(SIMDI))
        b = "- android: '17.0'\n  branch: %s\n  codename: dew_tr_global\n  date: '%s'\n  method: %s\n  name: Redmi 14C Turkey\n  version: OS3.0.303.0.WGTTRXM"
        l = G.xiaomi_oku('\n'.join([b % ('Stable', gun, 'Recovery'), b % ('Stable', gun, 'Fastboot'), b % ('Beta', gun, 'Recovery'), b % ('Stable', '2020-01-01', 'Recovery')]), SIMDI)
        self.assertEqual(l, [dict(ad='Redmi 14C', bolge='Türkiye', surum='OS3.0.303.0.WGTTRXM', android='17', tarih=gun)])

    def test_windows_ve_uygulama(self):
        h = '<table><tr><td>26H2</td><td>2026-12 B</td><td>2026-12-08</td><td>28000.1</td><td><a href="x">KB5135566</a></td></tr></table>'
        self.assertEqual(G.windows_oku(h)[0]['kb'], 'KB5135566')
        u = G.uygulama_oku(json.dumps(dict(results=[dict(trackId=310633997, version='26.49.75', currentVersionReleaseDate='2026-12-22T00:00:00Z', releaseNotes='a\n b'), dict(trackId=1, version='1')])))
        self.assertEqual([(x['ad'], x['surum'], x['not_']) for x in u], [('WhatsApp', '26.49.75', 'a b')])

    def test_hata_olursa_son_iyi_kopya(self):
        eski = G.RESMI
        with tempfile.TemporaryDirectory() as d:
            G.RESMI = os.path.join(d, 's.json'); json.dump(dict(xiaomi=[1], alindi=dict(xiaomi=5)), open(G.RESMI, 'w'))
            def al(u): raise OSError('403')
            try: j = G.resmi_uret(SIMDI, al)
            finally: G.RESMI = eski
        self.assertEqual((j['xiaomi'], j['alindi'], j['uygulama'], sorted(j['hata'])), ([1], {'xiaomi': 5}, [], ['uygulama', 'windows', 'xiaomi']))


if __name__ == '__main__': unittest.main()
