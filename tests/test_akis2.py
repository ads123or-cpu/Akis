"""Akış 2.0 veri hattı: kümeleme doğruluğu, çok dilli birleştirme, ajans kopyaları, Reels adaleti, uçtan uca çıktı biçimi.
Veri SENTETİKTİR (testlere özel); gerçek yayın verisi gibi gösterilmez."""
import json, os, re, shutil, sys, tempfile, unittest
from datetime import datetime, timezone, timedelta
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import akis2 as A, masa as M

Z0 = datetime.now(timezone.utc).timestamp()
def oge(t, dil='tr', org='x', dk=10, s='', nit=(), plat='web', cal='gundem'):
    o = dict(id='%08x' % (abs(hash((t, org))) % 16 ** 8), t=t, l='http://%s.test/%d' % (org, abs(hash(t)) % 99999), z=Z0 - dk * 60, s=s, i=None, cat='tr', dil=dil, kaynak=org, sid=org, org=org,
             plat=plat, n=None, tip='ana akim', nit=set(nit), cal=cal, ulke='')
    o['tok'] = A.tok2(t); o['ent'] = A.canon_bul(t); o['var'] = M.varlik(t) | {'@' + e for e in o['ent']}
    return o
def kume_say(ogeler): return sorted(len(k['ogeler']) for k in A.kumele_tam(ogeler))

class PaylasimKapaklari(unittest.TestCase):
    def test_kapaklar_kume_kimligi_ile_bolunur_ve_listeler_sinirlanir(self):
        c = dict(id='a001234567', i='https://example.test/0.jpg')
        ayni = dict(i=c['i'], kaynak='A')
        diger = [dict(i='https://example.test/%d.jpg' % n, kaynak='B') for n in range(1, 7)]
        guvensiz = dict(i='http://example.test/x.jpg', kaynak='C')
        tek = dict(id='b001234567', i=c['i'])
        sonuc = A.paylasim_kapaklari([(c, [ayni, ayni, guvensiz] + diger, ayni), (tek, [ayni], ayni)])
        self.assertEqual(len(sonuc), 16)
        self.assertEqual(sonuc['a'][c['id']], [dict(i=ayni['i'], p='A')] + [dict(i=k['i'], p='B') for k in diger[:3]])
        self.assertEqual(sonuc['b'], {})

class Kumeleme(unittest.TestCase):
    def test_ayni_olay_farkli_basliklar(self):
        k = A.kumele2([oge("Samsung Galaxy S26 Ultra'nın fiyatı sızdı", org='a'), oge("Galaxy S26 Ultra fiyatı ortaya çıktı: Samsung planı sızdırıldı", org='b', dk=20),
                       oge("Samsung Galaxy S26 Ultra fiyat sızıntısı", org='c', dk=30)])
        self.assertEqual(len(k), 1)

    def test_farkli_olaylar_birlesmez(self):
        # Aynı kişi, farklı olay: yalnız ortak ad ve 'Trump' ile birleşmemeli
        a = [oge('Trump Kongre’de bütçe teklifini imzaladı', org='a'), oge('Trump Çin ile ticaret anlaşması için Pekin’e gidiyor', org='b'),
             oge('Trump UFC patronuna Beyaz Saray sözcülüğü teklif etti', org='c')]
        self.assertEqual(kume_say(a), [1, 1, 1])

    def test_cok_dilli_sayi_ve_varlik(self):
        k = A.kumele2([oge("Japonya'da 5,7 büyüklüğünde deprem: 20'den fazla yaralı", 'tr', 'a'), oge('5.7-magnitude earthquake hits central Japan, injuring at least 20', 'en', 'b', 20),
                       oge('Erdbeben der Stärke 5,7 erschüttert Japan: mindestens 20 Verletzte', 'de', 'c', 25)])
        self.assertEqual(len(k), 1, [len(x['ogeler']) for x in k])

    def test_genel_gazze_haberleri_dil_ortak_diye_birlesmez(self):
        a = [oge("İsrail Gazze'de iki Filistinliyi öldürdü", 'tr', 'a'), oge('Israel deports journalist among 14 on Palestinian solidarity flotilla to Gaza', 'en', 'b'),
             oge('Israel to release body of Palestinian teen who died in prison', 'en', 'c')]
        self.assertEqual(kume_say(a), [1, 1, 1])

    def test_ayni_olay_farkli_anlatim_ikinci_gecis(self):
        a = [oge("Trump offers UFC boss White House press secretary role: 'Dana, please take the job!'", 'en', 'a'), oge("Will Dana White Take Trump's Job Offer? UFC Chief Keeps Reporters Guessing", 'en', 'b', 20),
             oge("Trump asks UFC boss Dana White to be White House press secretary", 'en', 'c', 30)]
        self.assertEqual(kume_say(a), [3])

    def test_etiketi_yanlis_dil_ayni_baslik(self):
        k = A.kumele2([oge('Israël : Eisenkot, opposant à Netanyahu, au défi de former une coalition', 'fr', 'a'), oge('Israël : Eisenkot, opposant à Netanyahu, au défi de former une coalition', 'en', 'b', 12)])
        self.assertEqual(len(k), 1)

    def test_uzak_zaman_birlesmez(self):
        self.assertEqual(kume_say([oge("Galatasaray Fenerbahçe derbisinde gol sesi", org='a', dk=10), oge("Galatasaray Fenerbahçe derbisinde gol sesi", org='b', dk=60 * 50)]), [1, 1])

    def test_cjk_arapca_jeton(self):
        self.assertTrue(any(t.startswith('cj:') for t in A.tok2('日本发生5.7级地震')))
        self.assertTrue(any(t.startswith('ar:') for t in A.tok2('زلزال في اليابان')))

class Bagimsizlik(unittest.TestCase):
    def test_ajans_kopyasi_tek_sayilir(self):
        og = [oge('Merkez Bankası faizi yüzde 40 olarak sabit tuttu', org='aa', dk=30), oge('Merkez Bankası faizi yüzde 40 olarak sabit tuttu', org='sabah', dk=25), oge('Merkez Bankası faizi yüzde 40 olarak sabit tuttu', org='ntv', dk=20)]
        kb, kopya = A.bagimsiz_say(og)
        self.assertEqual(kb, 1); self.assertEqual(len(kopya), 2)

    def test_bagimsiz_farkli_anlatim(self):
        og = [oge('Merkez Bankası faizi yüzde 40 olarak sabit tuttu', org='aa', dk=30), oge('TCMB politika faizini değiştirmedi; piyasalar karışık seyretti', org='bbc', dk=25),
              oge('Faiz kararı sonrası dolar ve borsa nasıl hareket etti', org='dw', dk=20)]
        self.assertEqual(A.bagimsiz_say(og)[0], 3)

    def test_kurum_takma_adlari(self):
        self.assertEqual(A.kurum('NTV Spor', 'x'), A.kurum('NTV', 'y')); self.assertEqual(A.kurum('DW.com', 'x'), A.kurum('DW Türkçe', 'y'))
        self.assertEqual(A.kurum('BirGün', 'a'), A.kurum('birgun.net', 'b'))

    def test_latin_disi_yayinci_adlari_ayri_kurum(self):
        self.assertNotEqual(A.kurum('الجزيرة', 'gn-ar'), A.kurum('الشرق الأوسط', 'gn-ar'))
        self.assertEqual(A.kurum('الجزيرة', 'gn-ar'), A.kurum('الجزيرة', 'bbc-ar'))
        self.assertNotEqual(A.kurum('朝日新聞', 'gn-ja'), A.kurum('読売新聞', 'gn-ja'))
        self.assertNotEqual(A.kurum('Kyiv Independent', 'a'), A.kurum('The Independent', 'b'))

    def test_kanonik_url(self):
        self.assertEqual(A.kanonik('https://www.example.com/a/b/?utm_source=x&id=3#frag'), A.kanonik('http://example.com/a/b?id=3&fbclid=zz'))
        self.assertEqual(A.kanonik('https://m.site.com/haber/amp'), A.kanonik('https://site.com/haber'))

class ReelsAdalet(unittest.TestCase):
    """Siyaset, spor ve gündem konuları teknoloji kuralına uymadığı için elenmemeli; elenenler dar ve gerekçeli olmalı."""
    def test_elenmeyenler(self):
        for t in ['Erdoğan Bakü’de Aliyev ile görüştü, enerji anlaşması imzalandı', 'Galatasaray Fenerbahçe’yi 3-1 yendi, derbide gol yağmuru', 'Meteoroloji’den 18 il için sarı kod uyarısı',
                  'NATO zirvesinde Ukrayna için yeni yaptırım paketi', 'Merkez Bankası faiz kararını açıkladı', 'Avrupa Birliği Rusya’ya yeni yaptırımlar getirdi',
                  'Trump says new tariffs on China will start Monday', 'Milli takım Euro 2028 elemelerinde Galler’i mağlup etti', 'İşçi servisi kaza yaptı 5 yaralı']:
            self.assertFalse(any(rx.search(t) for _, rx in A.ELE), t)

    def test_elenenler(self):
        for t, neden in [('Black Friday deals: the best coupon codes', 'alisveris/indirim'), ('Galatasaray maçı nereden izlenir, hangi kanalda?', 'yayin rehberi'),
                         ('Günlük burç yorumları 8 Kasım', 'burc/kumar'), ('Kadın cinayeti: cesedi bulundu', 'ozel kisi trajedisi')]:
            self.assertEqual(next((a for a, rx in A.ELE if rx.search(t)), None), neden, t)

    def test_ceza_siyaset_yok_spor_dar(self):
        # 2026-11-21: Okan "daha az, daha iddialı" istedi. Siyasete ceza yok; sporda yalnız iki dar ceza var ve derbi/büyük maç/skandal muaftır.
        for ad, rx, d, alanlar in A.CEZA:
            self.assertNotIn('siyaset', alanlar, ad)
            if 'spor' in alanlar: self.assertIn(ad, SPOR_CEZA, ad)
        for t in ['Galatasaray Fenerbahçe derbisi öncesi son antrenman', "Şampiyonlar Ligi'nde Galatasaray maç öncesi hazırlıklarını tamamladı", 'Milli takım kamp kadrosu açıklandı',
                  "Fenerbahçe'den rekor transfer teklifi", 'Derbi öncesi hakem skandalı: maçın hakemi değişti', 'CHP ile AKP arasında asgari ücret tartışması büyüyor',
                  'Erdoğan Bakü’de Aliyev ile görüştü, enerji anlaşması imzalandı']:
            self.assertEqual(ceza_bul(t, ['spor', 'siyaset', 'gundem']), [], t)
        self.assertIn('maç önü/hazırlık haberi', ceza_bul('Fenerbahçe maç hazırlıklarını sürdürdü', ['spor']))
        self.assertIn('sıradan transfer söylentisi', ceza_bul("Beşiktaş Brezilyalı forvetle ilgileniyor, transfer iddiası", ['spor']))

    def test_rutin_mac_ve_yayin_rehberi_elenir_buyuk_mac_kalir(self):
        for t in ['Galatasaray 2-1 Samsunspor | Maç Özeti | Aslan, Başakşehir\'de rekor kırdı!', 'Konyaspor 1-0 Kasımpaşa maç özeti', 'Kayserispor, Antalyaspor\'u 2-0 yendi',
                  'Alanyaspor - Göztepe maç sonucu', "F1 Las Vegas Grand Prix'si Apple TV'de Ücretsiz ve Canlı", 'Dünya Kupası elemeleri hangi kanalda yayınlanacak?',
                  'Arsenal beat Chelsea 2-1 to go top', 'How to stream the Las Vegas Grand Prix for free']:
            self.assertIn(ele_bul(t), ('rutin mac ozeti/sonucu', 'yayin rehberi', 'soru/SEO sayfasi'), t)
        for t in ['Galatasaray Fenerbahçe’yi 3-1 yendi, derbide gol yağmuru', "Şampiyonlar Ligi: Galatasaray 2-1 Juventus maç özeti", 'Milli takım Galler’i 2-0 yendi',
                  'Beşiktaş 0-3 Trabzonspor: maçta hakem skandalı', 'TBMM’de bütçe tartışması: muhalefet sert tepki gösterdi', 'Avrupa Ligi finalinde Fenerbahçe 1-0 kazandı',
                  "Netflix Türkiye'de fiyatlara yüzde 40 zam yaptı"]:
            self.assertIsNone(ele_bul(t), t)

SPOR_CEZA = {'sıradan transfer söylentisi', 'maç önü/hazırlık haberi'}
def ele_bul(t): return next((a for a, rx in A.ELE if rx.search(t)), None)
def ceza_bul(t, alanlar):
    return [ad for ad, rx, d, al in A.CEZA if set(al) & set(alanlar) and rx.search(t) and not (ad in A.CEZA_ISTISNA and A.CEZA_ISTISNA[ad].search(t))]

class ReelsIddiali(unittest.TestCase):
    """2026-11-21 (tasarım-7 Reels kararı): daha az ve daha iddialı kart; yeni elemeler, iddialı ölçütü, tek cümlelik açı ('aci') ve güç ('guc')."""
    def test_canli_zayif_ornekler_elenir(self):
        for t, neden in [("Bursa'da YKS'ye hazırlanan öğrencilere müjde! 12 deneme sınavı ve eğitim desteği ücretsiz", 'yerel duyuru/kurs'),
                         ('Huawei OSTA O1 Pro tanıtıldı: İşte özellikleri ve fiyatı', 'urun tanitim/fiyat sayfasi'), ('Galaxy A58 price, specs and availability', 'urun tanitim/fiyat sayfasi'),
                         ('Galatasaray 2-1 Samsunspor | Maç Özeti', 'rutin mac ozeti/sonucu'), ("F1 Las Vegas Grand Prix'si Apple TV'de Ücretsiz ve Canlı", 'yayin rehberi'),
                         ('Belediyenin ücretsiz kurs kayıtları başladı', 'yerel duyuru/kurs')]:
            self.assertEqual(ele_bul(t), neden, t)
        # fiyat skandalı/rekor ve sızıntı tanıtım sayfası sayılmaz
        for t in ['iPhone 20 Pro Türkiye fiyatı belli oldu: rekor fiyat tepki çekti', 'GTA 6 Türkiye Fiyatı Belli Oldu! PlayStation ve Xbox Sürümleri Dudak Uçuklattı', 'Samsung Galaxy S26 Ultra’nın fiyatı sızdı: 70 bin TL', 'Galaxy S26 Ultra Türkiye fiyatı ortaya çıktı sızıntı']:
            self.assertIsNone(ele_bul(t), t)
        # maç sonucu kalıbı yalnız sporda, tanıtım sayfası yalnız teknolojide eler (spor dışı "10-15" aralıkları, "Ekmek fiyatı belli oldu")
        def elen(t, al):
            c = dict(son=Z0, h6=1, h24=1, kb=2, resmi=False, gundem_alt=['turkiye'], sadece_yabanci=False, n_tr=2, farkli=[], i=None, alanlar=al, kategoriler=['tr'], ulkeler=[], liderler=[], markalar=[], plat_topluluk=False)
            return A.reels_puanla(c, [oge(t)], oge(t), t, Z0, None)[3]
        self.assertIsNone(elen('Memura yüzde 10-15 zam bekleniyor, sendika masada kazandı', ['gundem', 'ekonomi']))
        # tekil trafik/asayiş haberi ağır ceza alır, cebe dokunan akaryakıt indirimi en güçlü iddialı konu
        self.assertIn('tekil trafik/kaza/asayiş', ceza_bul("İstanbul Beykoz'da tehlikeli şerit değiştirerek kaza yapan sürücüye 90 bin TL ceza verildi", ['gundem']))
        self.assertIn('tekil trafik/kaza/asayiş', ceza_bul("Güngören'de temel kazısında toprak kayması: 1 işçi göçük altında kaldı", ['gundem']))
        self.assertEqual(ceza_bul('Benzin 70 liranın altına düştü: 2,95 TL indirim geldi', ['gundem']), [])
        self.assertEqual(A.iddiali_bul('Benzin 70 liranın altına düştü: 2,95 TL indirim geldi', ['gundem']), (['cep'], 9))
        self.assertIsNone(elen('Supreme Court rules 6-3 as Apple wins', ['gundem', 'tekno'])); self.assertIsNone(elen('Ekmek fiyatı belli oldu', ['gundem']))
        self.assertEqual(elen('Konyaspor 1-0 Kasımpaşa maç özeti', ['spor']), 'rutin mac ozeti/sonucu')
        self.assertEqual(elen('Huawei OSTA O1 Pro tanıtıldı: İşte özellikleri ve fiyatı', ['tekno']), 'urun tanitim/fiyat sayfasi')
        self.assertNotIn('buyuk_mac', A.iddiali_bul('Dizinin sezon finali yayınlandı', ['eglence'])[0])
        self.assertNotIn('buyuk_mac', A.iddiali_bul('Final Fantasy remake geliyor', ['oyun'])[0])
        # spor istatistiği 'ilk kez' kapıdan geçmez
        self.assertFalse(A.icerik_kapisi(dict(t='Süper Lig\'de ilk kez "Çoklu Top Sistemi" uygulandı', kb=3, alanlar=['spor'], gundem_alt=[], _kr={})))

    def test_iddiali_kategoriler(self):
        k = lambda t, al=('gundem',): A.iddiali_bul(t, al)[0]
        for t, ad in [('Elektriğe yüzde 25 zam geldi', 'cep'), ('Emekli maaşına yeni düzenleme', 'cep'), ('Fed cuts interest rates again', 'cep'), ('Akaryakıt fiyatları yükseldi', 'cep'),
                      ('Instagram Türkiye’de yasaklandı', 'hukuk'), ('Apple sued over Siri privacy', 'hukuk'), ('Rekabet Kurulu Sony hakkında soruşturma açtı', 'hukuk'),
                      ('Milyonlarca kullanıcının verileri sızdırıldı', 'guvenlik'), ('Hackers breach Visa contractor', 'guvenlik'),
                      ('Bakanın sözleri tepki çekti', 'tartisma'), ('CEO resigns after backlash', 'tartisma'), ('Anthropic halka arzı rekor kırdı', 'rekor'),
                      ('OpenAI raises $40 billion', 'rekor'), ('Dünyada ilk kez insansız savaş uçağı envantere girdi', 'ilk'), ('First-ever image of a black hole jet', 'ilk'),
                      ('Bilim insanları okyanus dibinde yeni tür keşfetti', 'bilim'), ('Apple vs Google: arama anlaşması davası', 'devler'),
                      ('OpenAI ile Anthropic arasında yapay zekâ savaşı kızışıyor', 'devler'), ('Galatasaray Fenerbahçe derbisinde gergin anlar', 'buyuk_mac'),
                      ("Türkiye'de yeni dönem başlıyor", 'turkiye')]:
            self.assertIn(ad, k(t, ('spor',) if ad == 'buyuk_mac' else ('gundem',)), t)
        # kelime sınırı ve çok anlamlı kelimeler: yanlış pozitif yok
        for t, ad in [('Zaman yönetimi için 5 öneri', 'cep'), ('Nizamettin konuştu', 'cep'), ('GTA 6 çıkış tarihi açıklandı', 'ilk'), ('YKS tarihi Haziran ayında', 'ilk'),
                      ('Penaltı ceza sahası içinde verildi', 'hukuk'), ('İstanbul Asliye Ceza Mahkemesi duruşması', 'hukuk'), ('Concert was recorded live', 'rekor'),
                      ('New band releases album', 'hukuk'), ('Galaxy S27 leak shows new design', 'guvenlik'), ('İki şirket ortaklık kurdu: Apple ve Google', 'devler'),
                      ('Yeni iPhone fiyatı', 'cep'), ('Huawei yeni telefonunu tanıttı', 'rekor')]:
            self.assertNotIn(ad, k(t), t)
        self.assertEqual(A.iddiali_bul('Hava güzel, park dolu', ('gundem',)), ([], 0))
        # yalnız spor alanında 'ilk kez/rekor' istatistik dilidir: kapıyı açmaz
        self.assertLess(A.iddiali_bul("Süper Lig'de ilk kez Çoklu Top Sistemi uygulandı", ['spor'])[1], 6)
        self.assertGreaterEqual(A.iddiali_bul("Türkiye'nin ihracatında rekor", ['gundem'])[1], 6)

    def test_aci_sayi_uydurmaz_ve_kisa(self):
        c = dict(alanlar=['gundem'], kb=2, kaynaklar=['GSMArena.com'])
        for t in ["Türkiye'nin makine ihracatında rekor: 10 ayda 23,7 milyar dolara ulaştı", 'Elektriğe yüzde 25 zam geldi, yeni tarife 1 Aralık’ta başlıyor',
                  'SON DAKİKA: Instagram Türkiye’de yasaklandı', 'iPhone Air 2 shows off its dual-camera design in another dummy unit leak - GSMArena.com news',
                  'Bakanın 2026 bütçesi sözleri tepki çekti ve muhalefet milletvekilleri meclis kürsüsünde uzun uzun konuştu, oturum 3 kez ertelendi', 'Hava güzel',
                  "Türk Telekom'dan COP31'de tarihi rekor: Mavi Bölge'de aynı anda 27 bin 794 cihaz bağlandı ve ağ hiç kesilmedi diye açıklandı"]:
            a = A.aci_uret(c, dict(t=t))
            self.assertLessEqual(len(a), A.ACI_SINIR, a)
            for n in re.findall(r'\d+', a): self.assertIn(n, t, a)
            self.assertNotIn('GSMArena', a); self.assertNotIn('SON DAKİKA', a)
            self.assertFalse(re.search(r'\b(\d[\d.,]*|yüzde|bin|milyon|milyar)…$', a), a)      # sonda yetim sayı/birim yok
        self.assertTrue(A.aci_uret(c, dict(t='Elektriğe yüzde 25 zam geldi')).startswith('Cebinize dokunuyor: '))
        self.assertEqual(A.aci_etiket_bul(c, dict(t='Elektriğe yüzde 25 zam geldi')), 'Cebinize dokunuyor')
        # yabancı başlık çevrilmez: etiket + Türkçe konu adı
        y = A.aci_uret(dict(c, alanlar=['tekno', 'siber'], alt={'tekno': ['siber']}, markalar=['apple']), dict(t='Hackers breach Apple iCloud in 2026 attack', dil='en'))
        self.assertEqual(y, 'Güvenlik uyarısı: Siber (Apple)')
        # yabancı gümrük vergisi 'cebinize dokunuyor' denmez; yalanlama 'tartışma büyüyor' denmez (başlıktan fazlası iddia edilmez)
        self.assertTrue(A.aci_uret(c, dict(t='AB ve Endonezya anlaşması: gümrük vergileri kalkıyor')).startswith('Para gündemi: '))
        self.assertTrue(A.aci_uret(c, dict(t='Bakanlık iddiayı yalanladı')).startswith('Gerilimli gündem: '))
        self.assertTrue(A.aci_uret(c, dict(t='TikTok için 25 milyar euroluk satın alma planı')).startswith('Büyük para: '))
        self.assertTrue(A.aci_uret(c, dict(t='Instagram Türkiye’de yasaklandı')).startswith('Hukuki düğüm: '))
        self.assertTrue(A.aci_uret(dict(c, kb=3), dict(t='Hava güzel')).startswith('Gündemde: '))
        self.assertTrue(A.aci_uret(dict(c, kb=9), dict(t='Hava güzel')).startswith('Neden herkes bunu konuşuyor: '))
        self.assertTrue(A.aci_uret(dict(c, alanlar=['spor']), dict(t='Galatasaray derbide kırmızı kart cezası aldı')).startswith('Büyük maç: '))
        self.assertEqual([A.guc_bul(p) for p in (90, A.REELS_GUC3, A.REELS_GUC2, A.REELS_GUC2 - .1, 0)], [3, 3, 2, 1, 1])

    def test_kova_ve_toplam_siniri_kesin(self):
        import random
        rnd = random.Random(7); cikti = []
        for i in range(60):
            t = 'Yasak ' + ' '.join(''.join(rnd.choice('bcdfghklmnprstvz') + rnd.choice('aeiou') for _ in range(4)) for _ in range(5))   # birbirine benzemeyen sentetik başlıklar
            pr = ['gundem', 'siyaset'] if i < 25 else ['siyaset', 'spor']
            c = dict(id=str(i), t=t, r=90 - i * .5, elen=None, kb=3, son=Z0, alanlar=['gundem'], gundem_alt=[], profil=pr, _kr={}, sadece_yabanci=False, n_tr=3)
            cikti.append((c, [oge(t, org='o%d' % i)], dict(t=t)))
        son, disi = A.reels_sec(cikti, frozenset(), Z0)
        say = {}
        for c, _, _ in son: say[c['_kova']] = say.get(c['_kova'], 0) + 1
        # Reels v3: profil kotası yok; kova kotası ve genel toplam kesin sınırdır
        self.assertLessEqual(len(son), A.REELS_TOPLAM); self.assertTrue(son)
        for k, n in say.items(): self.assertLessEqual(n, A.REELS_KOVA_KOTA[k], say)
        self.assertEqual(A.REELS_TOPLAM, 150)

class UcUca(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(); cls.eski = os.getcwd(); os.chdir(cls.dir); os.makedirs('site')
        now = datetime.now(timezone.utc)
        def it(t, dk, s='', i=None): return dict(t=t, l='https://x.test/%s' % abs(hash(t + str(dk))), d=(now - timedelta(minutes=dk)).isoformat(), s=s, **({'i': i} if i else {}))
        hikayeler = [
            ('siyaset', 'tr', 'tr', ['Erdoğan Bakü’de Aliyev ile görüştü: enerji anlaşması imzalandı', 'Cumhurbaşkanı Erdoğan, Aliyev ile Bakü’de enerji anlaşması imzaladı', 'Erdoğan ve Aliyev Bakü’de bir araya geldi, enerji anlaşması imzalandı', 'Erdoğan Azerbaycan’da: enerji anlaşmasını Aliyev ile imzaladı']),
            ('spor', 'sport', 'tr', ['Galatasaray Fenerbahçe’yi 3-1 yendi: derbide gol yağmuru', 'Derbide Galatasaray Fenerbahçe’yi 3-1 geçti', 'Galatasaray, Fenerbahçe karşısında 3-1 kazandı derbi sonrası açıklamalar', 'Fenerbahçe derbide Galatasaray’a 3-1 yenildi']),
            ('gundem', 'tr', 'tr', ['Meteoroloji’den 18 il için sarı kod uyarısı: sağanak ve kar', 'Meteoroloji 18 il için sarı kodlu uyarı yaptı sağanak kar bekleniyor', '18 ilde sarı kod: Meteoroloji sağanak ve kar uyarısı verdi', 'Sarı kodlu uyarı 18 ilde: Meteoroloji yağış uyarısı']),
            ('tech', 'tech', 'tr', ['Samsung Galaxy S26 Ultra’nın fiyatı sızdı: 70 bin TL', 'Galaxy S26 Ultra fiyatı sızdırıldı Samsung 70 bin TL', 'Samsung Galaxy S26 Ultra Türkiye fiyatı ortaya çıktı sızıntı']),
            ('alisveris', 'tech', 'en', ['Black Friday deals: best coupon codes for every gadget', 'Black Friday deals and coupons you should know', 'Amazon Black Friday deals coupon list']),
        ]
        src, feeds, n = [], {}, 0
        for ad, cat, dil, basliklar in hikayeler:
            for j, t in enumerate(basliklar):
                sid = '%s%d' % (ad, j); n += 1
                src.append(dict(id=sid, name='Kaynak %s %d' % (ad, j), lang=dil, cat=cat, url='https://%s%d.test/rss' % (ad, j), plat='web', calisma={'siyaset': 'siyaset', 'spor': 'spor', 'gundem': 'gundem', 'tech': 'tekno', 'alisveris': 'tekno'}[ad], tip='ana akim', ulke='TR', oncelik=2, nitelik=[], aktif=True))
                feeds[sid] = dict(name='Kaynak %s %d' % (ad, j), lang=dil, cat=cat, plat='web', url='x', items=[it(t, 15 + j * 7, 'Ayrıntılar için haberin devamına bakın. 70 bin TL rekor.', 'https://img.test/a.jpg')])
        src.insert(-1, dict(id='cnbeta', name='cnBeta', lang='zh', cat='tech', url='https://rss.cnbeta.com.tw/',
                            plat='web', calisma='tekno', tip='ana akim', ulke='CN', oncelik=2, nitelik=[], aktif=True))
        feeds['cnbeta'] = dict(name='cnBeta', lang='zh', cat='tech', plat='web', items=[
            {**it('ASML CEO：新款EUV光刻机正式发布', 25), 'p': 'cnBeta.COM'},
            {**it('中国电影票房断崖式下跌 观众为啥不愿进电影院了', 29), 'p': 'cnBeta.COM'},
            {**it('11 月成为有记录以来首个升温突破 2℃ 的月份', 32), 'p': 'cnBeta.COM'},
            {**it('AMD发布七款锐龙8000系列APU 整合Zen 4核心', 48), 'p': 'cnBeta.COM'},
        ])
        json.dump(dict(generated=now.isoformat(), saglik={'kaynak': len(feeds)}, feeds=feeds), open('site/feeds.json', 'w'))
        json.dump(src, open('sources.json', 'w'))
        json.dump({s['id']: {'son_basari': now.isoformat(), 'ardisik_basarisiz': 0, 'son_kod': 200, 'ms': 300, 'son_haber': now.isoformat()} for s in src[:-1]}, open('site/kaynak-durum.json', 'w'))
        shutil.copy(os.path.join(KOK, 'masa.py'), 'masa.py') if False else None
        A.main()
        cls.O = json.load(open('site/data/ozet.json')); cls.R = json.load(open('site/data/reels.json')); cls.K = json.load(open('site/data/kaynaklar.json'))
    @classmethod
    def tearDownClass(cls): os.chdir(cls.eski); shutil.rmtree(cls.dir, ignore_errors=True)

    def test_dosyalar(self):
        for f in ['ozet', 'reels', 'kaynaklar', 'indeks'] + ['kume-' + a for a in A.ALANLAR]: self.assertTrue(os.path.exists('site/data/%s.json' % f), f)

    def test_kume_sayilari(self):
        top = self.O['sicak']['24']; self.assertGreaterEqual(len(top), 3)
        for c in top: self.assertGreaterEqual(c['kb'], 2)      # tek haberle sıcak konu yok

    def test_reels_profilleri_dengeli(self):
        pr = {p for r in self.R['adaylar'] for p in r['profil']}
        self.assertTrue({'siyaset', 'spor', 'gundem', 'teknoloji'} <= pr, pr)

    def test_reels_alisveris_elenir_ama_siyaset_spor_kalir(self):
        basliklar = ' '.join(r['t'] for r in self.R['adaylar'])
        self.assertNotIn('Black Friday', basliklar); self.assertIn('Erdoğan', basliklar); self.assertIn('Galatasaray', basliklar)
        self.assertGreaterEqual(self.R['elenen'].get('alisveris/indirim', 0), 1)

    def test_reels_alanlari(self):
        r = [x for x in self.R['adaylar'] if not x.get('secilmis')][0]
        for k in ['oneri_baslik', 'ozet', 'neden_gundemde', 'carpici_ayrinti', 'turk_onemi', 'dogrulama', 'gorsel_potansiyel', 'hooklar', 'aci', 'guc', 'anlatim', 'puan', 'puan_gerekce', 'risk', 'kriter']: self.assertIn(k, r)
        self.assertLessEqual(len(r['hooklar']), 3); self.assertEqual(sum(w for _, w, _ in A.KRITER), 100); self.assertIn('viral garantisi', self.R['not_'])

    def test_reels_v3_sozlesme(self):
        R = self.R
        self.assertEqual([k['k'] for k in R['kovalar']], ['yerli_cep', 'panik', 'yabanci', 'gundem'])
        self.assertEqual(sum(k['say'] for k in R['kovalar']), len(R['adaylar']))
        self.assertTrue(R['hesap']['n'] > 50); self.assertIn('Instagram', R['hesap']['kaynak']); self.assertIn('garantisi değildir', R['not_'])
        self.assertEqual({'kume', '72sa', 'ele', 'aday'}, set(R['huni']))
        kova = {k['k'] for k in R['kovalar']}
        for c in R['adaylar']:
            self.assertIn(c['kova'], kova); self.assertTrue(0 <= c['okan_puan'] <= 100); self.assertIn('uyum', c); self.assertIsInstance(c['acilis_turleri'], list)
            self.assertIsInstance(c['yerli'], bool); self.assertIsInstance(c['teyit'], bool)
            if c.get('secilmis'): self.assertTrue(c['l'].startswith('http') and c['risk'] and c['neden'])
            elif c['kb'] < 2: self.assertTrue(c['teyit'], c['t'])   # tek kaynaklı küme "teyit bekliyor" etiketi taşır
        ops = [c['okan_puan'] for c in R['adaylar']]
        self.assertEqual(ops, sorted(ops, reverse=True))

    def test_reels_aci_ve_guc(self):
        # her kartın açısı kısa ve yalnız başlık/özetteki sayıları içerir (özetler '70 bin TL rekor' dese de başlıkta yoksa 'Rekor' öneki gelmez)
        for r in [x for x in self.R['adaylar'] if not x.get('secilmis')]:
            self.assertLessEqual(len(r['aci']), A.ACI_SINIR, r['aci']); self.assertIn(r['guc'], (1, 2, 3)); self.assertTrue(r['aci'].startswith(r['aci_etiket'] + ': '), r['aci'])
            for n in re.findall(r'\d+', r['aci']): self.assertIn(n, r['t'] + ' ' + r['ozet'], r['aci'])
            if 'rekor' not in r['t'].lower(): self.assertFalse(r['aci'].startswith(('Rekor', 'Kırılan eşik')), r['aci'])
        self.assertLessEqual(len(self.R['adaylar']), A.REELS_TOPLAM)

    def test_sayim_son24(self):
        # F2: ray sayısı Akış'ın varsayılan penceresiyle (24 sa) aynı olsun; son6 geriye uyum için kalır
        for a, v in self.O['sayim'].items():
            self.assertIn('son24', v, a); self.assertIn('son6', v, a)
            self.assertLessEqual(v['son6'], v['son24']); self.assertLessEqual(v['son24'], v['toplam'])
        self.assertTrue(any(v['son24'] for v in self.O['sayim'].values()))

    def test_kume_pencere_sayilari(self):
        # F1: 'gösterilen / toplam' için pencere başına n (dosyalarda bulunan) ve toplam (alandaki tüm konu)
        for a in A.ALANLAR:
            k = json.load(open('site/data/kume-%s.json' % a))
            p = k['pencere']; self.assertEqual(set(p), {'24', '72', '168'}, a)
            for w in ('24', '72', '168'): self.assertLessEqual(p[w]['n'], p[w]['toplam'], (a, w))
            self.assertLessEqual(p['24']['toplam'], p['72']['toplam']); self.assertLessEqual(p['72']['toplam'], p['168']['toplam'])
            self.assertEqual(p['168']['toplam'], k['toplam'], a)
            self.assertEqual(p['24']['toplam'], self.O['sayim'][a]['son24'], a)

    def test_kaynak_durumlari(self):
        d = {k['id']: k['durum'] for k in self.K['kaynaklar']}
        self.assertEqual(d[self.K['kaynaklar'][0]['id']], 'aktif')
        self.assertEqual(d[self.K['kaynaklar'][-1]['id']], 'beklemede')     # durum kaydı yok: beklemede

    def test_cnbeta_kaynak_akisi_ve_alanlar(self):
        with open('site/data/kaynak/cnbeta.json', encoding='utf-8') as f:
            kaynak = json.load(f)
        self.assertEqual(kaynak['kaynak'], 'cnbeta')
        self.assertEqual(kaynak['generated'], self.O['generated'])
        kumeler = kaynak['kumeler']
        self.assertEqual([c['son'] for c in kumeler], sorted((c['son'] for c in kumeler), reverse=True))
        self.assertEqual([c['alanlar'] for c in kumeler], [['tekno'], ['eglence'], ['bilim'], ['tekno']])
        self.assertIn('cip', kumeler[0]['alt']['tekno'])
        for c in kumeler:
            self.assertEqual((c['l'], c['dil'], c['kaynaklar'][0]), (c['og'][0]['l'], 'zh', 'cnBeta'))
        katalog = next(k for k in self.K['kaynaklar'] if k['id'] == 'cnbeta')
        self.assertEqual(katalog['akis_alanlar'], {'tekno': 2, 'eglence': 1, 'bilim': 1})

    def test_okunmayan_alanlar_yazilmaz(self):
        k = json.load(open('site/data/kume-gundem.json'))['kumeler'][0]
        for f in ('cat', 'h1', 'h6', 'h24', 'h6o', 'h24o', 'k6', 'k24', 'sicak1', 'sicak24', 'yog', 'yog24', 'resmi', 'reels_alt', 'ul', 'ld', 'mk', 'yuk'): self.assertNotIn(f, k, f)
        self.assertNotIn('tp', k['og'][0]); self.assertLessEqual(len(self.O['son']), 40)
        self.assertNotIn('cat', json.load(open('site/data/indeks.json'))['kayitlar'][0])
        for f in ('t', 'kb', 'son', 'og', 'alanlar', 'alt', 'kaynaklar', 'gundem_alt'): self.assertIn(f, k, f)

    def test_kume_alanlari(self):
        sp = json.load(open('site/data/kume-spor.json'))['kumeler']; self.assertTrue(any('Galatasaray' in c['t'] for c in sp))
        sy = json.load(open('site/data/kume-siyaset.json'))['kumeler']; self.assertTrue(any('Erdoğan' in c['t'] for c in sy))

class KaynakDurumu(unittest.TestCase):
    def d(self, s, d): return A.durum_hesapla(s, d, '2026-11-08T12:00:00+00:00', datetime(2026, 11, 8, 12, tzinfo=timezone.utc).timestamp(), {})
    def test_durumlar(self):
        ok = {'son_basari': 'x', 'ardisik_basarisiz': 0, 'son_kod': 200, 'ms': 400, 'son_haber': '2026-11-08T10:00:00+00:00'}
        s = {'plat': 'web', 'oncelik': 2}
        self.assertEqual(self.d(s, ok), 'aktif')
        self.assertEqual(self.d(s, dict(ok, ms=4500)), 'yavas')
        self.assertEqual(self.d(s, dict(ok, ardisik_basarisiz=5, son_kod=403)), 'erisim-engelli')
        self.assertEqual(self.d(s, dict(ok, ardisik_basarisiz=5, son_kod=500)), 'hata')
        self.assertEqual(self.d(s, dict(ok, son_haber='2026-10-01T00:00:00+00:00')), 'guncellenmiyor')
        self.assertEqual(self.d(dict(s, aktif=False), ok), 'devre-disi')
        self.assertEqual(self.d(s, dict(ok, ardisik_basarisiz=1, son_kod=429, bekle_kadar='2027-01-01')), 'beklemede')

    def test_sessiz(self):
        # K-3: etkin ve okunuyor ama 14 günden uzun süredir yeni öğe yok -> 'sessiz' ('guncellenmiyor' eşiği 30 gün olan kaynakta)
        ok = {'son_basari': 'x', 'ardisik_basarisiz': 0, 'son_kod': 200, 'ms': 400}
        yt = {'id': 'yt-x', 'plat': 'youtube', 'oncelik': 2}
        self.assertEqual(self.d(yt, dict(ok, son_haber='2026-10-20T00:00:00+00:00')), 'sessiz')         # 19 gün
        self.assertEqual(self.d(yt, dict(ok, son_haber='2026-10-01T00:00:00+00:00')), 'guncellenmiyor')  # 38 gün
        self.assertEqual(self.d(yt, dict(ok, son_haber='2026-10-30T00:00:00+00:00')), 'aktif')           # 9 gün
        self.assertEqual(self.d(yt, dict(ok, son_haber='2026-10-20T00:00:00+00:00', ms=4500)), 'sessiz')
        self.assertEqual(self.d(dict(plat='web', oncelik=3, id='w'), dict(ok, son_haber='2026-10-20T00:00:00+00:00')), 'sessiz')
        # önceliği yüksek web/gnews: 14 gün eşiği zaten 'guncellenmiyor'
        self.assertEqual(self.d(dict(plat='web', oncelik=2, id='w'), dict(ok, son_haber='2026-10-20T00:00:00+00:00')), 'guncellenmiyor')
        # Google Trends hiçbir zaman sessiz sayılmaz; son_haber yoksa sessizlik ölçülemez
        self.assertEqual(self.d(dict(plat='web', oncelik=3, id='trends-tr'), dict(ok, son_haber='2026-10-20T00:00:00+00:00')), 'aktif')
        self.assertEqual(self.d(yt, ok), 'aktif')
        # hata durumu sessizden önce gelir
        self.assertEqual(self.d(yt, dict(ok, ardisik_basarisiz=5, son_kod=500, son_haber='2026-10-20T00:00:00+00:00')), 'hata')


class GorselHttps(unittest.TestCase):
    def test_https_yap(self):
        self.assertEqual(A.https_yap('http://a.test/x.jpg'), 'https://a.test/x.jpg')
        self.assertEqual(A.https_yap('//a.test/x.jpg'), 'https://a.test/x.jpg')
        self.assertEqual(A.https_yap('https://a.test/x.jpg'), 'https://a.test/x.jpg')
        self.assertIsNone(A.https_yap(None)); self.assertEqual(A.https_yap(''), '')

    def test_ogeler_kur_http_gorseli_cevirir(self):
        simdi = datetime(2026, 11, 8, 12, tzinfo=timezone.utc)
        it = dict(t='Belediye yeni otobüs hattını hizmete açtı', l='https://h.test/1', d=(simdi - timedelta(hours=2)).isoformat(), i='http://img.test/a.jpg', s='Ayrıntı')
        j = dict(feeds={'k1': dict(name='Kaynak', lang='tr', cat='gundem', plat='web', items=[it])})
        og, _ = A.ogeler_kur(j, {'k1': dict(id='k1', name='Kaynak', lang='tr', cat='gundem', plat='web')}, simdi.timestamp())
        self.assertEqual([o['i'] for o in og], ['https://img.test/a.jpg'])


class ReelsViralVeServis(unittest.TestCase):
    """Reels: hizmet/SEO sayfaları elenir, gerçek afet haberi elenmez; viral puanı tek kaynaklı ya da ölüm/savaş içerikli konuya verilmez."""
    def test_servis_sayfasi_elenir_gercek_haber_kalir(self):
        for t in ('Son Depremler Listesi (13 Kasım 2026): En Son Nerede Deprem Oldu?', 'HAVA DURUMU TAHMİNLERİ İL İL 14 KASIM', 'T.C. İSTANBUL 54. ASLİYE CEZA MAHKEMESİNDEN /BAŞKANLIĞINDAN', 'Kırıkkale Namaz Vakitleri (14 Kasım)'):
            self.assertTrue(A.SERVIS.search(t), t)
        for t in ('Malatya’da 5,2 büyüklüğünde deprem', 'Sel felaketi: 3 ilde okullar tatil edildi', 'Mahkeme kararını verdi: tahliye'):
            self.assertFalse(A.SERVIS.search(t), t)
    def test_viral_kosullari(self):
        self.assertTrue(A.VIRAL.search('Influencer banned from marathon after bizarre stunt'))
        self.assertEqual(sum(w for _, w, _ in A.KRITER), 100)
        self.assertIn('viral', [k for k, _, _ in A.KRITER])


class ReelsSikilik(unittest.TestCase):
    """2026-11-18: ilan, soru/SEO sayfası ve canlı blog Reels'e girmez; hava/sefer duyurusu ve küçük deprem ağır ceza alır."""
    def test_yeni_elemeler(self):
        for t, neden in [('T.C. Bakırköy 11. Asliye Hukuk Mahkemesinden İlan', 'resmi ilan'), ('HBO Max üyelik iptali nasıl yapılır?', 'soru/SEO sayfasi'),
                         ('EN DÜŞÜK EMEKLİ MAAŞI NE KADAR OLACAK 2027', 'soru/SEO sayfasi'), ('GTA 6 New Zealand time trick: How to play hours early', 'soru/SEO sayfasi'),
                         ('Dubai - Anadolu Efes maçı kaç kaç bitti, kim yendi?', 'soru/SEO sayfasi'), ('WATCH: Pope Leo leaves Peru', 'canlı blog')]:
            self.assertEqual(next((a for a, rx in A.ELE if rx.search(t)), None), neden, t)
    def test_servis_cezasi(self):
        rx = dict((ad, r) for ad, r, _, _ in A.CEZA)
        for t in ("18 Kasım Hava Durumu: İstanbul'da fırtına", "BUDO'nun yarınki 12 seferi iptal edildi"): self.assertTrue(rx['sıradan hava/ulaşım duyurusu'].search(t), t)
        self.assertTrue(rx['küçük deprem'].search("Van Gölü'nde 4,3 büyüklüğünde deprem")); self.assertFalse(rx['küçük deprem'].search('Malatya’da 5,2 büyüklüğünde deprem'))
    def test_siberia_siber_degil(self):
        self.assertFalse(A.KURAL['siber'].search('Plane crash in Siberia kills 19'))
    def test_yz_katman_gundemi_bastirmaz(self):
        a = A.alan_bul([dict(t='NSA iç ağı çöktü, yapay zekâ şüphesi')], 'NSA iç ağı çöktü, yapay zekâ şüphesi', {'gundem': 3, 'tekno': 1})
        self.assertIn('gundem', a); self.assertIn('yz', a)
        a = A.alan_bul([dict(t='OpenAI yeni GPT-6.2 modelini duyurdu')], 'OpenAI yeni GPT-6.2 modelini duyurdu', {'yz': 1})
        self.assertIn('tekno', a)
    def test_gelistirici_yanlis_pozitif(self):
        self.assertFalse(A.GELISTIRICI.search('Skydance cable shakeup: new executives to oversee programming'))
        self.assertFalse(A.KURAL['yz_guclu'].search('Biliyorum ki bu iş zor'))


class Gelistirici(unittest.TestCase):
    """Kod/geliştirici haberleri akışa girmez; tüketici sürüm ve oyun haberleri girer."""
    def test_kod_haberi_elenir(self):
        for t in ('GitHub Copilot artık ücretsiz', 'Python 3.15 released with JIT', 'Claude Code gets new agent mode', 'Linux kernel 7.2 lands', 'VS Code update adds AI'):
            self.assertTrue(A.GELISTIRICI.search(t), t)
    def test_tuketici_haberi_kalir(self):
        for t in ('iOS 27 developer beta 2 is out', 'Chrome 140 güncellemesi yayında', 'Developers of GTA 6 confirm delay', 'Galaxy S27 Ultra sızdı'):
            self.assertFalse(A.GELISTIRICI.search(t), t)


def ab(t, kay, s=''):
    """alan_bul kısayolu: tek başlıklı küme, kaynak bölümü sayacı."""
    return A.alan_bul([dict(t=t)], t + ' ' + s, kay)

class SavunmaAlani(unittest.TestCase):
    """2026-11-20: Savunma Sanayi alanı. Katmandır (yz gibi): Gündem/Siyaset'i bastırmaz. 'savunma' kelimesi tek başına sayılmaz."""
    def test_alan_listesi_ve_adlar(self):
        self.assertEqual(A.ALANLAR[A.ALANLAR.index('siber') + 1], 'savunma')
        self.assertEqual(A.ALAN_AD['savunma'], 'Savunma Sanayi')
        for k, _ in A.ALT['savunma']: self.assertIn(k, A.ALT_AD, k)
        self.assertEqual([k for k, _ in A.ALT['savunma']], ['yerli', 'hava', 'deniz', 'kara', 'fuze-hava-savunma', 'iha', 'ihracat-anlasma', 'uluslararasi'])
    def test_savunma_haberi(self):
        for t, kay in [('KIZILELMA envantere girdi, Baykar teslimatı tamamladı', {'gundem': 3}), ('ASELSAN yeni hava savunma sözleşmesi imzaladı', {'ekonomi': 2}),
                       ('Lockheed Martin wins $2B F-35 contract', {'tekno': 1}), ('Yunanistan yeni fırkateyn ve denizaltı alımını onayladı', {'gundem': 2}),
                       ('Çelik Kubbe için SİPER teslimatı başladı', {'gundem': 1}), ('TCG Anadolu tatbikata katıldı', {'savunma': 1}),
                       ('Army tests new missile launcher', {'savunma': 1}), ('Defense industry stocks rally in Europe', {'ekonomi': 2})]:
            self.assertIn('savunma', ab(t, kay), t)
    def test_cami_kubbesi_savunma_degil(self):
        for t in ('Körfez Mehmet Akif Ersoy Camii’nde 40 Tonluk Çelik Kubbe 400 Tonluk Vinçle Yerine Yerleştirildi!', '40 Tonluk Çelik Kubbe 400 Toluk vinçle yerleştirildi'):
            self.assertNotIn('savunma', ab(t, {'gundem': 2}), t)
        self.assertIn('savunma', ab("Çelik Kubbe'ye EJDERHA gücü: tek atışla dronlar bertaraf", {'gundem': 1}))
    def test_yanlis_birlesmis_kumede_tek_savunma_basligi(self):
        og = [dict(t='Dışişleri Bakanlığı 2027 bütçesi komisyonda görüşüldü %d' % i) for i in range(8)] + [dict(t='Milli Savunma Bakanlığı bütçesi görüşüldü')]
        m = ' '.join(o['t'] for o in og)
        self.assertNotIn('savunma', A.alan_bul(og, m, {'gundem': 5}))
    def test_katman_gundemi_bastirmaz(self):
        a = ab('KIZILELMA envantere girdi, Erdoğan tören düzenledi', {'gundem': 3})
        self.assertIn('gundem', a); self.assertIn('savunma', a)
    def test_saldiri_haberi_savunma_degil(self):
        for t in ('Şehit ailesine İHA saldırısı', "İsrail SİHA ile Gazze'yi vurdu: 4 ölü", 'Drone strike kills 5 in Kharkiv'):
            self.assertNotIn('savunma', ab(t, {'gundem': 3}), t)
        for t in ('Ukrayna İHA tedarikini iki katına çıkaracak', 'Polonya F-35 teslim aldı'): self.assertIn('savunma', ab(t, {'gundem': 1}), t)
        for t, k in (('Korkut Özal açıklama yaptı', {'gundem': 2}), ('Otokar yeni otobüsünü tanıttı', {'oto': 2}), ('Saab 9-3 classic car review', {'oto': 2})):
            self.assertNotIn('savunma', ab(t, k), t)
        self.assertTrue(A.TURKIYE_SAVUNMA.search('KAAN ilk uçuşunu yaptı'))
    def test_savunma_kelimesi_tek_basina_yetmez(self):
        for t, kay in [('Fenerbahçe savunmada hata yaptı, maç 2-2 bitti', {'spor': 3}), ('Sanığın savunması alındı, mahkeme kararını verdi', {'gundem': 2}),
                       ('Galatasaray savunma oyuncusu transferi için görüşüyor', {'spor': 2}), ('Kaan Ayhan gol attı', {'spor': 2}),
                       ("Rusya Kiev'e füze saldırısı düzenledi: 5 ölü", {'gundem': 3}), ('Israeli drone strike kills 3 in Gaza', {'gundem': 2}),
                       ('WIXOSS TCG to End New Production in February 2027', {'eglence': 1}), ('Nvidia RTX 5080 gaming PC discount', {'tekno': 2})]:
            self.assertNotIn('savunma', ab(t, kay), t)
    def test_savunma_kaynagi_ilgisiz_haber_gundeme(self):
        self.assertEqual(ab('Cevdet Yılmaz Özbekistan Cumhurbaşkanı ile görüştü', {'savunma': 1}), ['gundem'])
        self.assertEqual(ab('KAAN için yeni teslimat takvimi', {'savunma': 1}), ['savunma'])
    def test_alt_etiketler(self):
        self.assertIn('yerli', A.alt_etiket('savunma', 'ROKETSAN Tayfun füzesini test etti'))
        self.assertIn('fuze-hava-savunma', A.alt_etiket('savunma', 'ROKETSAN Tayfun füzesini test etti'))
        self.assertIn('deniz', A.alt_etiket('savunma', 'TCG Anadolu yeni görev için limandan ayrıldı'))
        self.assertIn('uluslararasi', A.alt_etiket('savunma', 'Rheinmetall wins Ukraine ammunition contract'))
    def test_reels_profili(self):
        c = dict(alanlar=['savunma'], kb=3, _kr=dict(saskin=0))
        pr, alt = A.profil_bul(c, 'Baykar KIZILELMA teslimatı tamamladı')
        self.assertEqual(pr, ['teknoloji']); self.assertIn('savunma', alt)
        pr, alt = A.profil_bul(c, 'Pentagon approves new frigate procurement plan')
        self.assertEqual(pr, ['gundem']); self.assertIn('savunma', alt)


class BuyukOlay(unittest.TestCase):
    """2026-11-20: büyük olaylar onlarca kümeye bölünmesin (ad çifti geçişi); farklı olaylar yine birleşmesin."""
    def test_anthropic_halka_arzi_toplanir(self):
        ipo_en = ['Anthropic IPO raises record $81.3 billion', 'Anthropic shares close 17% higher on first day of trading', 'Anthropic starts trading on Nasdaq after largest IPO in history',
                  'Anthropic sets share price at $83 for stock market debut', 'Investors cheer Anthropic IPO as AI demand surges', 'What the Anthropic IPO means for OpenAI',
                  'Anthropic IPO: employees become millionaires overnight', 'Anthropic market debut beats SpaceX record', 'Analysts split on Anthropic valuation after IPO',
                  'Anthropic IPO lifts Nvidia and Amazon shares', 'Anthropic pulled off the biggest IPO ever', 'How the Anthropic IPO was priced', 'Anthropic IPO day protest outside office',
                  'Anthropic debuts on Nasdaq with $2 trillion valuation', 'Anthropic IPO: retail investors face allocation limits', 'Dario Amodei rings Nasdaq bell as Anthropic goes public',
                  'Anthropic IPO oversubscribed 20 times', 'After Anthropic IPO, what comes next for Claude', 'Anthropic first day of trading ends up 17%', 'Anthropic IPO tops Saudi Aramco record']
        ipo_tr = ['Anthropic halka arzla 81 milyar dolar topladı', "Anthropic'in halka arzı rekor kırdı", 'Anthropic hisseleri Nasdaq’ta ilk işlem gününde yükseldi',
                  'Yapay zekâ devi Anthropic halka arz oldu', 'Anthropic halka arzında hisse fiyatı 83 dolar', "Anthropic halka arzı sonrası Nvidia yükseldi",
                  'Anthropic halka arzı: çalışanlar milyoner oldu', "Claude'un sahibi Anthropic halka arzla borsada", 'Anthropic halka arzına yoğun talep', 'Anthropic halka arzı SpaceX rekorunu geçti']
        ipo_de = ['Anthropic Börsengang bringt 81 Milliarden Dollar', 'Rekord-Börsengang: Anthropic startet an der Nasdaq', 'Anthropic Börsengang übertrifft Erwartungen',
                  'Was der Anthropic Börsengang für Anleger bedeutet', 'Anthropic Aktie nach Börsengang 17 Prozent im Plus', 'Anthropic Börsengang: Mitarbeiter werden Millionäre',
                  'Anthropic Börsengang lässt Nvidia steigen', 'Anthropic Börsengang mit Rekordbewertung', 'Analysten zum Anthropic Börsengang', 'Anthropic Börsengang: Kleinanleger leer ausgegangen']
        diger = ['Anthropic releases Claude Opus %d.%d with longer memory' % (5, i) for i in range(10)] + \
                ['Anthropic opens new office in city number %d' % i for i in range(10, 30)] + \
                ['Anthropic researchers publish safety paper %d on interpretability' % i for i in range(30, 50)] + \
                ["Anthropic'ten yeni Claude özelliği %d" % i for i in range(50, 60)]
        ipo = [oge(t, 'en', 'e%d' % i, dk=5 + i * 7) for i, t in enumerate(ipo_en)] + [oge(t, 'tr', 't%d' % i, dk=8 + i * 9) for i, t in enumerate(ipo_tr)] + \
              [oge(t, 'de', 'd%d' % i, dk=11 + i * 11) for i, t in enumerate(ipo_de)]
        ilgisiz = [oge(t, 'en' if i < 50 else 'tr', 'x%d' % i, dk=3 + i * 6) for i, t in enumerate(diger)]
        ks = A.kumele_akis(ipo + ilgisiz)
        ipo_id = {o['id'] for o in ipo}
        ipo_kume = [k for k in ks if any(o['id'] in ipo_id for o in k['ogeler'])]
        self.assertLessEqual(len(ipo_kume), 3, [len(k['ogeler']) for k in ipo_kume])
        for k in ipo_kume: self.assertFalse([o['t'] for o in k['ogeler'] if o['id'] not in ipo_id])
    def test_myanmar_iki_dilde_toplanir(self):
        en = ['ICJ rules Myanmar committed genocide against Rohingya', 'Myanmar committed genocide against its Rohingya minority, UN court rules', 'World court finds Myanmar guilty of Rohingya genocide',
              'Rohingya refugees celebrate genocide ruling against Myanmar', 'What the Myanmar genocide verdict means for the Rohingya', 'Myanmar junta rejects genocide ruling',
              'Tears in court as Rohingya vindicated in Myanmar genocide case', 'Gambia hails ICJ verdict on Myanmar genocide', 'Myanmar genocide ruling sets precedent for other cases',
              'Rohingya genocide: what was said in court', 'Inside a Rohingya camp after the Myanmar genocide ruling', 'Myanmar must pay reparations to Rohingya, court says',
              'Aung San Suu Kyi era army found responsible for Rohingya genocide', 'Myanmar genocide case: key moments', 'UN chief welcomes Myanmar genocide ruling']
        tr = ["UAD: Myanmar Arakanlı Müslümanlara soykırım yaptı", "Uluslararası Adalet Divanı Myanmar'ı soykırımdan sorumlu tuttu", "Myanmar soykırım kararı: Arakanlılar sevindi",
              "Myanmar'a soykırım kararı", "Arakanlı Müslümanlar için tarihi soykırım kararı: Myanmar suçlu bulundu", "Myanmar soykırım davasında karar açıklandı",
              "Türkiye'den Myanmar soykırım kararına destek", "Myanmar ordusu soykırım kararını reddetti", "Myanmar soykırımı kararı İsrail davasına emsal olabilir", "Gambiya Myanmar soykırım kararını memnuniyetle karşıladı"]
        og = [oge(t, 'en', 'm%d' % i, dk=10 + i * 20) for i, t in enumerate(en)] + [oge(t, 'tr', 'n%d' % i, dk=15 + i * 25) for i, t in enumerate(tr)]
        # Önce 25 başlık 8 kümeye bölünüyordu. Kavramı olmayan, başlığı da benzemeyen yan haber ('tazminat ödemeli') ayrı kalabilir.
        ks = A.kumele_akis(og)
        self.assertLessEqual(len(ks), 3, [len(k['ogeler']) for k in ks]); self.assertGreaterEqual(max(len(k['ogeler']) for k in ks), 20)
    def test_ayni_kulup_farkli_oyuncu_birlesmez(self):
        # üçüncü geçiş ortak kulüp adıyla (tek ad, ad çifti değil) farklı oyuncu haberlerini birleştirmez.
        # Not: iki başlık neredeyse aynıysa (j>=.5) ilk geçiş zaten birleştirir; o davranış bu düzeltmenin kapsamı dışında.
        og = [oge('Real Madrid extends Tchouaméni contract until 2032', 'en', 'a'), oge('Arda Güler signs new long-term deal with Real Madrid', 'en', 'b', dk=40),
              oge('Real Madrid confirm Mbappé injury before derby', 'en', 'c', dk=80)]
        self.assertEqual(sorted(len(k['ogeler']) for k in A.kumele_akis(og)), [1, 1, 1])
    def test_iki_lider_cifti_olay_sayilmaz(self):
        self.assertFalse(A.ad_ciftleri({'trump', 'putin'})); self.assertFalse(A.ad_ciftleri({'chatgpt', 'claude'}))
        self.assertIn(('#ipo', 'anthropic'), A.ad_ciftleri(A.adlar('Anthropic IPO raises record sum', {'anthropic'})))
    def test_title_case_siradan_kelime_ad_degil(self):
        h = A.ozel_ad_havuzu(['Samsung yeni Galaxy Buds tanıttı', 'Apple yeni iPhone için çalışıyor', 'Bugün Apple ve Samsung açıklama yaptı'])
        self.assertFalse(A.adlar('Galaxy Buds Active Leak Shows Workout Design', h) & {'leak', 'shows', 'design', 'workout'})


class ReelsTekrarVeKapi(unittest.TestCase):
    """2026-11-20: tekrar süzgeci ortak ad ÇİFTİne bakar (Title Case kelimeleri değil); içerik kapısı rutin haberi dışarıda bırakır."""
    def test_farkli_sizintilar_tekrar_degil(self):
        h = A.ozel_ad_havuzu(['Apple yeni iPhone için çalışıyor', 'Samsung yeni Galaxy Buds tanıttı', 'Bugün Apple açıklama yaptı'])
        a1, c1 = A.reels_anahtar([oge('Galaxy Buds Active Leak Shows Workout Design')], h)
        a2, c2 = A.reels_anahtar([oge('Leak Says Apple Is Developing Two Designs')], h)
        self.assertFalse(c1 & c2); self.assertFalse(a1 & a2)
    def test_kizilelma_ve_robot_dansi_ayri(self):
        h = A.ozel_ad_havuzu(['Türkiye KIZILELMA teslim aldı', "Çin'de robotlar dans etti"])
        a1, c1 = A.reels_anahtar([oge('KIZILELMA envantere girdi: dünyada bir ilk')], h)
        a2, c2 = A.reels_anahtar([oge("Çin'de 151 insansı robot aynı anda dans ederek dünya rekoru kırdı")], h)
        self.assertFalse(c1 & c2)
    def test_ayni_olay_farkli_dil_tekrar(self):
        _, c1 = A.reels_anahtar([oge('Anthropic shares jump after record IPO', 'en')], {'anthropic'})
        _, c2 = A.reels_anahtar([oge("Anthropic halka arzda 81 milyar dolar topladı")], {'anthropic'})
        self.assertTrue(c1 & c2)
    def kart(self, **k):
        kr = dict(etki=0, saskin=0, viral=0, hikaye=0); kr.update(k.pop('kr', {}))
        c = dict(t=k.pop('t', 'x'), kb=3, alanlar=['gundem'], gundem_alt=['turkiye'], _kr=kr); c.update(k); return c
    def test_icerik_kapisi(self):
        self.assertFalse(A.icerik_kapisi(self.kart(t='Fenerbahçe maç hazırlıklarını sürdürdü', alanlar=['spor'], kb=3)))
        self.assertFalse(A.icerik_kapisi(self.kart(t='Borsa günü düşüşle tamamladı', alanlar=['ekonomi', 'gundem'], kb=3)))
        self.assertTrue(A.icerik_kapisi(self.kart(t="Hürmüz'de tanker mayına çarptı", kb=4, gundem_alt=['dunya', 'savas'])))
        self.assertTrue(A.icerik_kapisi(self.kart(t='Yeni vergi düzenlemesi', kr=dict(etki=6))))
        self.assertTrue(A.icerik_kapisi(self.kart(t='HONOR Türkiye’de üretime başladı', alanlar=['tekno'], kb=11)))
        # 'leak' tek başına gerçek şaşırtıcılık değil
        self.assertFalse(A.icerik_kapisi(self.kart(t='Latest leak showcases Motorola Razr Flex colors', alanlar=['tekno'], kr=dict(saskin=6))))
    def test_yabanci_sizinti_hafif_ceza(self):
        og = [oge('Galaxy S27 Ultra design leaks in new renders', 'en', 'a'), oge('Galaxy S27 Ultra leak shows new camera', 'en', 'b')]
        def c(yab): return dict(son=Z0, h6=2, h24=2, kb=2, resmi=False, gundem_alt=['dunya'], sadece_yabanci=yab, n_tr=0 if yab else 2, farkli=[], i=None,
                                alanlar=['tekno'], kategoriler=['tech'], ulkeler=[], liderler=[], markalar=['samsung'], plat_topluluk=False)
        for yab in (True, False):
            _, _, ceza, _ = A.reels_puanla(c(yab), og, og[0], ' '.join(o['t'] for o in og), Z0, None)
            self.assertEqual('yalnız yabancı kaynaklı sızıntı/söylenti' in ceza, yab)
        # siyasete ceza yok; sporda yalnız iki dar ceza (2026-11-21, ReelsAdalet.test_ceza_siyaset_yok_spor_dar)
        for ad, rx, d, alanlar in A.CEZA: self.assertNotIn('siyaset', alanlar, ad); self.assertTrue('spor' not in alanlar or ad in SPOR_CEZA, ad)

    def test_leak_finally_rutin_muafiyeti_yok(self):
        t = 'Motorola Razr Fold finally receives Android 17 stable update'
        self.assertFalse(A.carpici_gercek(t)); self.assertTrue(A.RUTIN.search(t))
        self.assertTrue(A.carpici_gercek('Dünyada ilk kez: insansız savaş uçağı envantere girdi'))


class YanlisAlan(unittest.TestCase):
    """2026-11-20: kelime içi ve çok anlamlı eşleşmeler (kumeleme-reels raporu bulgu 5)."""
    def test_iran_kelime_siniri(self):
        for t in ("Real Madrid, Tchouaméni'nin sözleşmesini 30 Haziran 2032'ye uzattı", 'Trafiği artıran yol çalışması başladı', 'YKS tarihi Haziran ayında'):
            self.assertFalse(A.KURAL['siyaset'].search(t), t)
        for t in ("İran'ın dışişleri bakanı konuştu", 'Iran rejects new sanctions', 'İranlı yetkililer açıkladı'):
            self.assertTrue(A.KURAL['siyaset'].search(t), t)
    def test_turkce_ev_oto_degil(self):
        self.assertNotIn('oto', ab('Ev gençlerinin lideri seçildi', {'gundem': 2}))
        self.assertFalse(A.KURAL['oto_guclu'].search('Ev gençlerinin lideri seçildi'))
        self.assertTrue(A.KURAL['oto_guclu'].search('EV sales jump in Europe as EVs get cheaper'))
    def test_samsung_galaxy_bilim_degil(self):
        for t in ('Galaxy S27 Ultra kamerası sızdı', 'Samsung Galaxy Buds Active leak', 'Galaxy Z Fold 8 update'):
            self.assertFalse(A.KURAL['bilim_guclu'].search(t), t); self.assertNotIn('bilim', ab(t, {'tekno': 3}))
        self.assertTrue(A.KURAL['bilim_guclu'].search('Astronomers find a galaxy older than expected'))
    def test_euro_2028_ve_altin_madalya_ekonomi_degil(self):
        for t in ('EURO 2028 kurası çekildi', 'Milli sporcumuz altın madalya kazandı', 'Altın top ödülü sahibini buldu'):
            self.assertFalse(A.KURAL['ekonomi_guclu'].search(t), t); self.assertNotIn('ekonomi', ab(t, {'spor': 2, 'gundem': 1}))
        for t in ('Euro rekor kırdı', 'Gram altın 3 bin lirayı aştı'): self.assertTrue(A.KURAL['ekonomi_guclu'].search(t), t)
    def test_genel_haber_telefon_sozcugu_ile_teknolojiye_girmez(self):
        t = "Trump, Zelenski ile telefon görüşmesinde Moskova'ya gitmesini istedi"
        alanlar = ab(t, {'gundem': 8, 'tekno': 1}, "Telefon konuşmasının ardından başkan tekrar telefon görüşmesi yaptı.")
        self.assertIn('siyaset', alanlar)
        self.assertNotIn('tekno', alanlar)

    def test_yapim_haberi_teknolojide_tekrarlanmaz(self):
        t = 'Joe Carnahan Says He Wrote a Bad Boys 5 Script in Three Weeks Using AI'
        alanlar = ab(t, {'tekno': 2}, 'He wrote the Bad Boys 5 script with AI.')
        self.assertIn('eglence', alanlar)
        self.assertNotIn('tekno', alanlar)
        self.assertNotIn('yz', alanlar)

    def test_geminid_google_gemini_degil(self):
        t = 'Geminid meteor yağmuru Türkiye’den izlenebilecek'
        alanlar = ab(t, {'gundem': 3, 'tekno': 1}, 'Geminid meteor yağmuru Türkiye’den izlenebilecek.')
        self.assertIn('bilim', alanlar)
        self.assertNotIn('tekno', alanlar)
        self.assertFalse(A.KURAL['yz_guclu'].search(t))

    def test_urun_ve_diger_alanin_gercek_kesisimi_kalir(self):
        alanlar = ab('Google, Android telefonlar için güvenlik yaması yayınladı', {'tekno': 2, 'siber': 1})
        self.assertIn('tekno', alanlar)
        self.assertIn('tekno', ab('Türkiye’nin yapay zekâ modeli BİLGE erişime açıldı', {'tekno': 2, 'yz': 2}))

    def test_spor_kaynakli_real_madrid(self):
        t = "Real Madrid, Tchouaméni'nin sözleşmesini 30 Haziran 2032'ye uzattı"
        s = 'Oyun kurucu akıllı oyunu ve uygulama gücüyle öne çıktı. Apple TV yayınında maçın oyun planı konuşuldu.'
        a = ab(t, {'spor': 8}, s)
        self.assertIn('spor', a); self.assertNotIn('tekno', a); self.assertNotIn('siyaset', a)


class KaynakDuzeltmeleri(unittest.TestCase):
    """2026-11-20: kaynak-kalitesi raporu (kurum adı, 72 saat sayacı, geliştirici süzgeci)."""
    def test_konuyla_ilgisiz_alanlar(self):
        self.assertNotIn('oto', ab('Saudi Arabia and Saudi Arabia sign Saudi defense deal', {'gundem': 2}))
        self.assertNotIn('siyaset', ab('Reyting sonuçları AB grubunda açıklandı', {'gundem': 1}))
        self.assertNotIn('ekonomi', ab('Trabzonspor transferi duyurdu', {'spor': 4, 'ekonomi': 1}, 'euro dolar bütçe'))
        self.assertIn('oto', ab('Audi yeni elektrikli otomobilini duyurdu', {'oto': 1}))

    def test_kurum_alt_dize_eslesmez(self):
        sabah = A.kurum('Sabah', 'x')
        for p in ('Adana Haber', 'Odatv', 'Dosya Haber', 'Afyon Ana Haber', 'Küçük Saat (Adana Haberleri)', 'Gazeta Spor'): self.assertNotEqual(A.kurum(p, 'x'), sabah, p)
        for p in ('A Haber', 'atv', 'ATV Haber', 'A Spor', 'Fanatik'): self.assertEqual(A.kurum(p, 'x'), sabah, p)
        self.assertNotEqual(A.kurum('Kayseri Anadolu Haber', 'x'), A.kurum('AA', 'y')); self.assertEqual(A.kurum('Anadolu Ajansı', 'x'), A.kurum('AA', 'y'))
        self.assertNotEqual(A.kurum('Haber Hürriyeti', 'x'), A.kurum('Hürriyet', 'y')); self.assertNotEqual(A.kurum('CNBC-e', 'x'), A.kurum('CNBC', 'y'))
    def test_72_saat_sayaci(self):
        now = datetime.now(timezone.utc)
        it = lambda t, saat: dict(t=t, l='https://k.test/%d' % saat, d=(now - timedelta(hours=saat)).isoformat())
        j = dict(feeds={'k': dict(name='K', lang='tr', cat='tr', items=[it('Bir', 2), it('İki', 50), it('Üç', 100), it('Dört', 300)])})
        _, n72 = A.ogeler_kur(j, {'k': {'id': 'k'}}, now.timestamp())
        self.assertEqual(n72['k'], 2)
    def test_gelistirici_kacaklari(self):
        for t in ('PHP 8.6 正式发布 新增部分函数应用与流监测 API', "Snapchat'ten yapay zeka asistanlarıyla AR Lens geliştirme aracı: Easy Lens CLI", 'Frames CLI Updated',
                  'NVIDIA DGX Spark Developer Kit Turns a Desk Into a Supercomputing Lab'):
            self.assertTrue(A.GELISTIRICI.search(t) and not A.TUKETICI.search(t), t)
        for t in ('Mercedes CLA yeni kasa tanıtıldı', 'iOS 27 developer beta 2 is out', 'Galaxy S27 Ultra sızdı', 'Clinic opens in Adana'):
            self.assertFalse(A.GELISTIRICI.search(t), t)


class Videolar(unittest.TestCase):
    def test_dil_yazidan_ve_tur(self):
        self.assertEqual(A.video_dil('الرئيس الأمريكي: لا حاجة لواشنطن', 'en'), 'ar')
        self.assertEqual(A.video_dil('Starship Flight 15 launch', 'en'), 'en')
        c = dict(alanlar=['gundem'], gundem_alt=['turkiye'])
        self.assertEqual(A.video_tur(dict(t='Portekiz - Danimarka | MAÇ ÖZETİ', cat='tr', dil='tr'), c), 'diger')
        self.assertEqual(A.video_tur(dict(t='Pope Leo returns to Peru', cat='world', dil='en'), c), 'dunya')
        self.assertEqual(A.video_tur(dict(t='Fon dosyasında yeni gelişme', cat='tr', dil='tr'), c), 'turkiye')

    def test_youtube_gecici_hata_uzun_beklemeye_alinmaz(self):
        import fetch_feeds as F
        from datetime import datetime, timezone
        d = {}
        for _ in range(4): F.durum_guncelle(d, 'yt-x', False, 404, 'HTTP Error 404', None, datetime.now(timezone.utc))
        self.assertNotIn('bekle_kadar', d['yt-x'])
        for _ in range(3): F.durum_guncelle(d, 'web-x', False, 404, 'HTTP Error 404', None, datetime.now(timezone.utc))
        self.assertIn('bekle_kadar', d['web-x'])
        self.assertTrue(F.youtube_mu('https://www.youtube.com/feeds/videos.xml?channel_id=UC1'))
        self.assertEqual(d['yt-x']['ardisik_basarisiz'], 0)          # geçici YouTube hatası sayacı şişirmez

    def test_youtube_429_kisa_bekleme_ve_tavan(self):
        import fetch_feeds as F
        from datetime import datetime, timezone, timedelta
        simdi = datetime.now(timezone.utc); d = {'yt-y': {'ardisik_basarisiz': 40}}
        F.durum_guncelle(d, 'yt-y', False, 429, 'HTTP Error 429', None, simdi)
        bk = datetime.fromisoformat(d['yt-y']['bekle_kadar'])
        self.assertLessEqual(bk - simdi, timedelta(minutes=91))
        for n in (1, 5, 40, 200): self.assertLessEqual(F.bekleme_suresi(n, None), F.TAVAN_SN)

class TeknolojiIlgisiz(unittest.TestCase):
    """2026-11-21: Google konu akışlarından ve 'drone/robot/siber' sözcüklerinden gelen teknoloji dışı haber Teknoloji'ye girmesin."""
    def test_savas_suc_futbol_teknoloji_degil(self):
        for t, kay in [("Russian cargo ship hit by drones in Gulf of Finland", {'gundem': 3}), ('Aldatan eşini robot süpürgeyle kaydeden kocaya hapis cezası', {'gundem': 2}),
                       ('Galatasaray maçı öncesi AEK siber saldırı açıklaması: hackerları suçladı', {'gundem': 3, 'eglence': 1}),
                       ("MasterChef'te oyun heyecanı: oyun sonrası oyun ödülü kazandı", {'gundem': 1, 'eglence': 1})]:
            self.assertNotIn('tekno', ab(t, kay), t)
    def test_gercek_teknoloji_kalir(self):
        for t, kay in [('Samsung Galaxy Z Fold7 fiyatı düştü', {'tekno': 2}), ('Intel Nova Lake işlemci özellikleri sızdı', {'tekno': 1}),
                       ('Attackers AI Agents found a zero-day in medical imaging software', {'tekno': 2, 'siber': 1})]:
            self.assertIn('tekno', ab(t, kay), t)
    def test_konu_akisi_kaynagi_tanik_ister(self):
        self.assertIsNotNone(A.TEKNO_COK.search('华为首款鸿蒙AI手机5699元'))
        self.assertIsNotNone(A.TEKNO_COK.search('Philosoph Dieter Mersch: Warum KI niemals Bewusstsein entwickeln wird'))
        self.assertIsNone(A.TEKNO_COK.search('Guerra Ucraina-Russia, le notizie in diretta'))
        self.assertIsNone(A.TEKNO_COK.search('Ayudar al camarero a recoger la mesa parece un gesto amable'))


class ReelsHookKalite(unittest.TestCase):
    """F4: İlk 3 saniye hookları <=10 sözcük, sorusuz ve yalnız haberin kendi cümlelerinden; uygun cümle ya da Türkçe başlık yoksa boş."""
    def _c(self, **kw):
        d = dict(id='h1', t='', s='', i='https://img.test/x.jpg', l='https://x.test/1', dil='tr', diller=['tr'],
                 alanlar=['gundem'], alt={}, kb=4, ks=4, ilk=Z0 - 3600, son=Z0 - 600, h6=2, yog=0,
                 kaynaklar=['Kaynak A', 'Kaynak B'], resmi=False, kanit='haber', farkli=[], n_tr=4,
                 sadece_yabanci=False, plat_topluluk=False, ulkeler=[], liderler=[], markalar=[],
                 gundem_alt=['turkiye'], kategoriler=['tr'], _kr={k: 6 for k, _, _ in A.KRITER}, r=65.0)
        d.update(kw)
        return d

    def _denetle_hook(self, h, kaynak_metin):
        self.assertLessEqual(len(h), 3, h)
        self.assertEqual(len(set(h)), len(h), h)
        duz = lambda x: ' '.join(re.findall(r'\w+', x.translate(M.TR).lower()))
        for x in h:                                   # şablon dolgu yok: her açılış haber metninde aynen geçer
            self.assertIn(duz(x), duz(kaynak_metin), (x, kaynak_metin))
        yasak = ('?', '…', '3 saniyede özet', 'başlıkta yazmayan', 'rakam bu', 'farklı kaynak', 'bağımsız kaynak', 'son dakika', 'flaş', 'şok', 'inanamayacaksınız')
        for x in h:
            self.assertLessEqual(len(x.split()), 10, x)
            self.assertGreaterEqual(len(x.split()), 3, x)
            xl = x.lower()
            for y in yasak:
                self.assertNotIn(y, xl, x)
            self.assertIsNone(re.search(r'\bsana\b', xl), x)
            for d in re.findall(r'\d+', x):
                self.assertIn(d, kaynak_metin, (x, d))

    def test_soru_yasak_ve_uzunluk_siniri(self):
        ornekler = [
            (self._c(kb=1, n_tr=1, alanlar=['ekonomi', 'gundem']), dict(t='Emekli Maaşlarına Ne Kadar Zam Yapılacak? | A Haber', s='', dil='tr'), ''),
            (self._c(kb=1, n_tr=1), dict(t='Bakanlık yeni düzenlemeyi açıkladı: İşte detaylar', s='', dil='tr'), ''),
            (self._c(kb=6, alanlar=['tekno'], sadece_yabanci=True, n_tr=0, diller=['de'], markalar=['meta']),
             dict(t='Nicht legal nutzbar: Verbraucherzentrale verklagt Meta und Ray-Ban wegen Smart Glasses', s='', dil='de'),
             'Die Verbraucherzentrale geht gerichtlich gegen die Anbieter der Ray-Ban Meta Smart Glasses vor.'),
            (self._c(kb=10, alanlar=['siyaset', 'gundem']), dict(t='TBMM eski Başkanı Hikmet Çetin 89 yaşında hayatını kaybetti', s='', dil='tr'), ''),
        ]
        for c, bas, ayr in ornekler:
            h = A.hook_uret(c, bas, ayr)
            self._denetle_hook(h, bas['t'] + ' ' + bas.get('s', '') + ' ' + ayr)

    def test_rakam_ve_birim_cikarma_ve_tarih_korumasi(self):
        vakalar = [
            ("Dolar/TL'den bir rekor daha geldi: 50,62 lirayı gördü", '', '50,62 lira'),
            ('Kartlı ödemelerde rekor! Ekim ayında 2,9 trilyon liralık harcama yapıldı', '', '2,9 trilyon lira'),
            ('2027 Pasaport Ücretleri Netleşti: Harçlara Zam Geliyor', 'Yeniden değerleme oranı yüzde 27,83 olarak tespit edildi.', 'yüzde 27,83'),
            ("Anthropic halka arz fiyatının altına düştü, ANT 83 doların altında", '', '83 dolar'),
            ('Amazon, Decart’ı 7,5 milyar dolara satın almayı planlıyor', '', '7,5 milyar dolar'),
            ('2026 Dubai Koşusu’na rekor düzeyde 310 bini aşkın katılım', '', '310 bin'),
        ]
        for t, ayr, beklenen in vakalar:
            h = A.hook_uret(self._c(n_tr=3), dict(t=t, s='', dil='tr'), ayr)
            self._denetle_hook(h, t + ' ' + ayr)
            self.assertIn(beklenen.lower(), ' '.join(h).lower(), (t, h))
        # 24 Kasım Öğretmenler Günü'nden "24 öğretmen" üretilmemeli; 2026 yılı takvim yılıdır
        self.assertIsNone(A._hook_sayi_bul('24 Kasım Öğretmenler Günü kutlandı: 2026 yılı mesajları'))
        h_gun = A.hook_uret(self._c(), dict(t='24 Kasım Öğretmenler Günü kutlandı: yeni mesajlar yayınlandı', s='', dil='tr'), '')
        self._denetle_hook(h_gun, '24 Kasım Öğretmenler Günü kutlandı: yeni mesajlar yayınlandı')
        self.assertNotIn('24 öğretmen', ' '.join(h_gun).lower())

    def test_cumle_ve_carpici_ayrinti_kalitesi(self):
        self.assertEqual(
            A.cumle("HABER MERKEZİ - Aston Villa ile karşılaşan Galatasaray'da Mario Lemina, 73. dakikada sakatlandı."),
            "Aston Villa ile karşılaşan Galatasaray'da Mario Lemina, 73. dakikada sakatlandı."
        )
        uzun = ' '.join(['kelime'] * 45)
        kesilen = A.cumle(uzun)
        self.assertLessEqual(len(kesilen), 200)
        self.assertTrue(all(w == 'kelime' for w in kesilen.split()))
        # Türkçe kartta yabancı özet ve alakasız maç/kulüp özeti çarpıcı ayrıntı olmaz
        bas = oge("Fenerbahçe Medicana - Vasas Obuda | Kadınlar CEV Şampiyonlar Ligi", dil='tr', org='trt')
        og = [
            bas,
            oge("Fenerbahçe Medicana CEV Şampiyonlar Ligi maçında", dil='tr', org='aa',
                s="CEV Kadınlar Şampiyonlar Ligi D Grubu'nda Eczacıbaşı sahasında 3-0 kazandı."),
            oge("Fenerbahçe Medicana Vasas Obuda", dil='es', org='es1',
                s="Puede que el pasado 13 de noviembre tuvieras problemas de conexión."),
        ]
        kart = A.reels_kart(self._c(t=bas['t'], alanlar=['spor']), og, bas, Z0)
        self.assertNotIn('Eczacıbaşı', kart['carpici_ayrinti'])
        self.assertNotIn('noviembre', kart['carpici_ayrinti'])

    def test_cekim_acilisi_iddia_ve_alinti_baglamini_korur(self):
        c = self._c(kb=3, alanlar=['ekonomi'])
        baslik = 'Ali Babacan’dan iddia: Merkez Bankası gizli faiz artışı yaptı'
        plan = A.reels_cekimi(c, dict(t=baslik, dil='tr'), 'Merkez Bankası faizi artırdı.', baslik)
        self.assertTrue(plan['teyit'])
        self.assertFalse(plan['alternatif'])
        self.assertIn('iddia', plan['asamalar'][0]['metin'])
        self.assertNotIn('faiz artışı yaptı', plan['asamalar'][0]['metin'])
        baslik = 'Destici asgari ücret önerisini açıkladı: En az 42 bin TL olmalı'
        plan = A.reels_cekimi(c, dict(t=baslik, dil='tr'), 'En az 42 bin TL olmalı.', baslik)
        self.assertFalse(plan['teyit'])
        self.assertFalse(plan['alternatif'])
        self.assertEqual(plan['asamalar'][0]['metin'], baslik)

    def test_yabanci_haberde_cekim_plani_kaynak_basligini_saklar(self):
        c = self._c(kb=1, alanlar=['tekno'], sadece_yabanci=True)
        baslik = '新功能即將登陸手機'
        plan = A.reels_cekimi(c, dict(t=baslik, dil='zh'), 'Teknoloji gündeminde yeni gelişme.', baslik)
        self.assertEqual(plan['asamalar'][0], dict(baslik='Kaynak başlığı', metin=baslik))
        self.assertEqual(plan['format'], 'Ekranda göster')
        self.assertTrue(plan['teyit'])


class ReelsKaliteVeAdalet(unittest.TestCase):
    """F5, F6, F14: Loto/SEO/ilan elemesi, siber/alan koruması, kb=1 ve kurumsal/soru puan adaleti, profil kotası."""
    def test_gorsel_viral_konuda_ilk_kare_ve_kaynak_kosullari(self):
        c = dict(t='Kameraya yakalanan bulutlar okyanus dalgasına benziyor', kb=2, alanlar=['bilim'],
                 _kr=dict(gorsel=6, viral=7, ilk3=5))
        self.assertTrue(A.icerik_kapisi(c))
        self.assertFalse(A.icerik_kapisi(dict(c, kb=1)))
        self.assertFalse(A.icerik_kapisi(dict(c, t=c['t'] + ' iddiası')))
        self.assertFalse(A.icerik_kapisi(dict(c, _kr=dict(c['_kr'], ilk3=4))))

    def test_f6_junk_elemesi_ve_korunanlar(self):
        elenenler = [
            '24 Kasım Süper Loto Sonuçları Sorgulama Ekranı 2026',
            'Sayısal Loto çekiliş sonuçları belli oldu',
            'Şans Topu sonuçları açıklandı',
            'On Numara kazandıran numaralar',
            'Milli Piyango yılbaşı çekilişi sonuçları sorgulama',
            'Hayati Yazıcı istifa mı etti, neden istifa etti? Hayati Yazıcı kimdir, kaç yaşında, nereli?',
            'HİKMET ÇETİN KİMDİR? Öldü Mü, Kaç Yaşındaydı?',
            'ANTALYA KURUMLAR VERGİ DAİRESİ MÜDÜRLÜĞÜ',
            'BARTIN 2. ASLİYE HUKUK MAHKEMESİ',
            'Emekli Maaşlarına Ne Kadar Zam Yapılacak? | A Haber',
            'TikTok çöktü mü, neden açılmıyor ve erişim sorunu nasıl çözülür?',
        ]
        for t in elenenler:
            self.assertIsNotNone(ele_bul(t), t)
        korunanlar = [
            '2027 IMEI kayıt ücreti belli oldu: İşte yurt dışından telefon getirmenin maliyeti',
            '2027 Pasaport Ücretleri Netleşti: Yüzde 27,83 Zam Geliyor',
            'Vergi Dairesi Müdürlüğüne rüşvet operasyonu: 5 gözaltı',
        ]
        for t in korunanlar:
            self.assertIsNone(ele_bul(t), t)

    def test_f6_siber_ve_profil_siniflandirmasi(self):
        self.assertNotIn('siber', ab("Rosstat veri sızıntısı: Ukrayna'da en az 490.000 Rus askeri öldü", {'gundem': 2}))
        self.assertNotIn('guvenlik', A.iddiali_bul("Rosstat veri sızıntısı: Ukrayna'da en az 490.000 Rus askeri öldü", ['gundem'])[0])
        self.assertNotEqual(A.aci_etiket_bul(dict(alanlar=['gundem'], kb=2), dict(t="Rosstat veri sızıntısı: Ukrayna'da en az 490.000 Rus askeri öldü")), 'Güvenlik uyarısı')
        self.assertNotIn('siber', ab('Late Seinfeld actor Steven Hack shared dreams', {'eglence': 2}))
        self.assertNotIn('siber', ab('Zonguldak Belediye Meclis Üyesi Dolandırıcılık suçlamasıyla tutuklandı', {'gundem': 2}))
        # Almanca akıllı gözlük davası teknoloji profiline girmeli
        c_de = dict(alanlar=['tekno'], _kr=dict(saskin=4))
        pr_de, _ = A.profil_bul(c_de, 'Nicht legal nutzbar: Verbraucherzentrale verklagt Meta und Ray-Ban wegen Smart Glasses')
        self.assertIn('teknoloji', pr_de)
        # Yabancı teknoloji satın alması gündem kotasını doldurmamalı
        c_ma = dict(alanlar=['tekno', 'yz', 'ekonomi'], _kr=dict(saskin=4))
        pr_ma, _ = A.profil_bul(c_ma, 'Amazon, yapay zeka girişimi Decart’ı 7,5 milyar dolara satın almayı planlıyor')
        self.assertEqual(pr_ma, ['teknoloji'])

    def test_f5_puan_ve_icerik_kapisi(self):
        def puanla(t, kb, alanlar, dil='tr', gundem_alt=('turkiye',), i='https://img.test/a.jpg'):
            og = [oge(t, dil=dil, org='o%d' % k) for k in range(kb)]
            c = dict(son=Z0 - 3600, h6=kb, h24=kb, kb=kb, resmi=False, gundem_alt=list(gundem_alt),
                     sadece_yabanci=(dil != 'tr'), n_tr=kb if dil == 'tr' else 0, farkli=[], i=i,
                     alanlar=list(alanlar), kategoriler=['tr'], ulkeler=[], liderler=[], markalar=[], plat_topluluk=False)
            return A.reels_puanla(c, og, og[0], t, Z0, None)

        p_imei, _, c_imei, el_imei = puanla('2027 IMEI kayıt ücreti belli oldu: İşte yurt dışından telefon getirmenin maliyeti', 20, ['gundem', 'tekno'])
        p_ceo, _, c_ceo, _ = puanla("Nvidia CEO'su Huang, Trump'ın baskısıyla göreve döndüğü iddiasını reddetti", 14, ['siyaset', 'tekno'])
        p_fitch, _, c_fitch, _ = puanla("Fitch'ten Türkiye ekonomisine mercek: yıl sonu faiz tahmini", 1, ['ekonomi', 'gundem'])
        p_soru, _, c_soru, _ = puanla('Bu karar kimleri etkileyecek?', 4, ['gundem'])
        self.assertIsNone(el_imei)
        self.assertIn('tek bağımsız kaynak', c_fitch)
        self.assertIn('kurumsal analiz/not tahmini', c_fitch)
        self.assertIn('kurumsal yönetici/B2B haberi', c_ceo)
        self.assertIn('soru başlığı', c_soru)
        self.assertGreater(p_imei, p_ceo + 15)
        self.assertGreater(p_imei, p_fitch + 15)
        self.assertLess(p_fitch, A.REELS_ESIK)
        # Bağımsız icerik_kapisi çağrısı (_kr verilmeden) çekilebilir TR tüketici konularını geçirmeli
        self.assertTrue(A.icerik_kapisi(dict(t='Sanayide insansı robot geliştiren projelere yüzde 50 hibe geliyor', kb=4, alanlar=['tekno'], gundem_alt=['turkiye'], i='https://img.test/a.jpg', n_tr=4)))
        self.assertTrue(A.icerik_kapisi(dict(t="THY'den öğretmenlere büyük jest! İç hat uçuşlarında yüzde 20 indirim", kb=3, alanlar=['oto'], gundem_alt=['turkiye'], i='https://img.test/a.jpg', n_tr=3)))
        self.assertFalse(A.icerik_kapisi(dict(t='Borsa günü düşüşle tamamladı', kb=3, alanlar=['ekonomi', 'gundem'], gundem_alt=['turkiye'], i='https://img.test/a.jpg', n_tr=3)))
        # Sözleşme: A.CEZA ve kota sabitleri değişmez
        for ad, _, _, alanlar in A.CEZA:
            self.assertNotIn('siyaset', alanlar, ad)
            if 'spor' in alanlar:
                self.assertIn(ad, SPOR_CEZA, ad)
        self.assertEqual(A.REELS_TOPLAM, 150)


class ReelsR2Gerileme(unittest.TestCase):
    """M2 İterasyon 2 gerileme testleri: özne, s_ay tekrarı, nötr şablonlar, zayıf parçalar, cumle kırpma, F6 canlı/soru/siber."""
    def _c(self, **kw):
        d = dict(id='r2', t='', s='', i='https://img.test/x.jpg', l='https://x.test/1', dil='tr', diller=['tr'],
                 alanlar=['gundem'], alt={}, kb=4, ks=4, ilk=Z0 - 3600, son=Z0 - 600, h6=2, yog=0,
                 kaynaklar=['Kaynak A', 'Kaynak B'], resmi=False, kanit='haber', farkli=[], n_tr=4,
                 sadece_yabanci=False, plat_topluluk=False, ulkeler=[], liderler=[], markalar=[],
                 gundem_alt=['turkiye'], kategoriler=['tr'], _kr={k: 6 for k, _, _ in A.KRITER}, r=65.0)
        d.update(kw)
        return d

    def test_yabanci_basliga_acilis_uydurulmaz(self):
        for t, dil, ayr in [
            ('Tidal to ban and remove millions of AI-generated tracks', 'en', 'The company expects to purge 29 million tracks starting on December 9.'),
            ('New York Bans Car Subscriptions For Features Your Car Already Has', 'en', 'Violators will face civil penalties of up to $250 per violation.'),
            ("La nouvelle loi française sur l'intelligence artificielle suscite des débats", 'fr', ''),
            ('EU Says Meta Is Failing to Stop Scam Ads on Facebook and Instagram', 'en', ''),
        ]:
            c = self._c(alanlar=['tekno', 'yz'], sadece_yabanci=True, n_tr=0)
            h = A.hook_uret(c, dict(t=t, s='', dil=dil), ayr)
            self.assertEqual(h, [], t)
            plan = A.reels_cekimi(c, dict(t=t, dil=dil), '', t)
            acilis = [a for a in plan['asamalar'] if a['baslik'] == 'Açılış']
            self.assertEqual(acilis, [dict(baslik='Açılış', metin='')], t)

    def test_sablon_dolgu_yok_ve_tek_ya_da_bos(self):
        kalip = ('doğrudan bütçeyi', 'gündeminde öne çıkan', 'başlığında dikkat çeken', 'cebinizdeki', 'yeni ayrıntı', 'birlikte bakalım',
                 'cephesinde', 'yaptırım kararı', 'henüz iddia', 'yabancı basında', 'henüz anlatılmayan')
        for t, ayr, beklenen in [
            ('Aralık ayı kira artış oranı belli oldu: TÜİK kasım ayı enflasyon verilerini açıkladı', '',
             ['Aralık ayı kira artış oranı belli oldu.', 'TÜİK kasım ayı enflasyon verilerini açıkladı.']),
            ('PFDK’den 7 Süper Lig kulübüne para cezası', '', ['PFDK’den 7 Süper Lig kulübüne para cezası.']),
            ('Instagram’da Yapay Zekâ İçeriklerine Yeni Kural: Etiketlemeyenlerin Erişimi Büyük Ölçüde Kısıtlanacak!', '', ['Etiketlemeyenlerin Erişimi Büyük Ölçüde Kısıtlanacak!']),
            ('Ali Babacan’dan iddia: Merkez Bankası gizli faiz artışı yaptı', '', ['Ali Babacan’dan iddia: Merkez Bankası gizli faiz artışı yaptı.']),
            ('Yeni Parti’den asgari ücret çağrısı: "50 bin 500 TL olması gerekiyor"', '', []),
            ('VERGİ BORCU YAPILANDIRMA 2026: Yeni Taksitlendirme Ne Zaman? Hangi Borçlar Kapsamda Olacak?', '', []),
        ]:
            h = A.hook_uret(self._c(alanlar=['ekonomi', 'gundem']), dict(t=t, s='', dil='tr'), ayr)
            self.assertEqual(h, beklenen, t)
            for x in h:
                for k in kalip: self.assertNotIn(k, x.lower(), x)

    def test_son_dakika_artigi_ve_bos_acilis(self):
        c = self._c(alanlar=['spor'])
        t = 'Son dakika haberi: Başkent derbisinde kazanan Gençlerbirliği! Ankaragücü kupaya veda etti…'
        h = A.hook_uret(c, dict(t=t, s='', dil='tr'), '')
        plan = A.reels_cekimi(c, dict(t=t, dil='tr'), h[0] if h else '', t)
        acilis = next(a['metin'] for a in plan['asamalar'] if a['baslik'] == 'Açılış')
        self.assertTrue(A._hook_temiz(t).startswith('Başkent derbisinde'), A._hook_temiz(t))
        for x in h + [acilis]:
            self.assertNotRegex(x, r'(?i)son dakika|^haberi')
        self.assertEqual(A._hook_temiz('Son dakika golüyle Galatasaray kazandı'), 'Son dakika golüyle Galatasaray kazandı')
        plan = A.reels_cekimi(c, dict(t='Fenerbahçe antrenmanı', dil='tr'), '', 'Fenerbahçe antrenmanı')
        self.assertEqual(plan['asamalar'][0], dict(baslik='Açılış', metin=''))

    def test_s_ay_tekrarsiz_ve_notr_sablonlar(self):
        # Tersine çeviren 'hakkında yeni dava ve yaptırım süreci' ve erken 'kararı doğrudan bütçenizi etkiliyor' üretilmez
        for t in [
            'Kadınlar çağrı yapmıştı: Beyoğlu Kaymakamlığı 25 Kasım Kadına Yönelik Şiddete Karşı Mücadele Günü yürüyüşünü yasakladı',
            "Türkiye'nin Yasaklı Ormanına Tek Bir Meslek Grubu Girebiliyor: Düşen Ağaçlara Bile Dokunulmuyor",
            "Ticaret Bakanlığı'ndan Şişli'deki otomotiv servisine cezai işlem",
            'Emeklilere refah artışı düzenlemesi TBMM Genel Kurulu’nda 20 Aralık’tan sonra görüşülecek',
        ]:
            h = A.hook_uret(self._c(alanlar=['gundem', 'siyaset']), dict(t=t, s='', dil='tr'), '')
            tum = ' '.join(h)
            self.assertNotIn('hakkında yeni dava ve yaptırım süreci', tum, (t, h))
            self.assertNotIn('TBMM kararı doğrudan bütçenizi etkiliyor', tum, (t, h))

    def test_zayif_parca_buyuk_harf_ve_sok_kok(self):
        # Zayıf açılış parçaları h[0] olmaz
        h_by = A.hook_uret(self._c(), dict(t='Kadınlar çağrı yapmıştı: Beyoğlu Kaymakamlığı yürüyüşü yasakladı', s='', dil='tr'), '')
        self.assertNotEqual(h_by[0], 'Kadınlar çağrı yapmıştı.')
        h_tb = A.hook_uret(self._c(alanlar=['siyaset']), dict(t="TBMM Plan ve Bütçe Komisyonu... Bakan Uraloğlu'ndan HGS açıklaması: Usulüne uygun yapılmamış ödemeler iade edilecek", s='', dil='tr'), '')
        self.assertNotEqual(h_tb[0], 'TBMM Plan ve Bütçe Komisyonu.')
        h_fb = A.hook_uret(self._c(alanlar=['spor']), dict(t='🔵 Fenerbahçe Medicana - Vasas Obuda | Kadınlar CEV Şampiyonlar Ligi 1. Hafta', s='', dil='tr'), '')
        self.assertNotIn('Fenerbahçe Medicana - Vasas Obuda', ' '.join(h_fb))

        # Türkçe ilk harf büyütme ve \bşok\w*\b temizliği
        self.assertEqual(A._hook_noktala('yüzde 27,83. Öne çıkan yeni ayrıntı'), 'Yüzde 27,83. Öne çıkan yeni ayrıntı.')
        self.assertEqual(A._hook_noktala('işte yeni karar'), 'İşte yeni karar.')
        self.assertEqual(A._hook_noktala('ısparta gelişmesi'), 'Isparta gelişmesi.')
        self.assertEqual(A._hook_noktala('bu detayı mutlaka izleyin!'), 'Bu detayı mutlaka izleyin!')
        self.assertEqual(A._hook_noktala('Şok gelişme! İnanamayacaksınız, arkadaşlar bu detayı mutlaka izleyin!'), 'Gelişme! bu detayı mutlaka izleyin!')
        sok_temiz = A._hook_noktala('Şokun etkisi sürüyor')
        self.assertIsNone(re.search(r'\bşok\w*\b', sok_temiz, re.I), sok_temiz)

    def test_cumle_onceden_kesilmis_ozet_kirpar(self):
        ham_200 = (
            "Beyoğlu Kaymakamlığı, 25 Kasım Kadına Yönelik Şiddete Karşı Uluslararası Mücadele Günü "
            "kapsamında ilçe sınırları içerisinde düzenlenmesi planlanan yürüyüş, toplantı ve benzeri etkinliklerin 24 saat sü"
        )
        c1 = A.cumle(ham_200)
        self.assertTrue(c1.endswith('24 saat'), repr(c1))
        self.assertFalse(c1.endswith('sü'), repr(c1))
        ham_196 = (
            "Türkiye siyasetinin önemli isimlerinden, eski Cumhuriyet Halk Partisi (CHP) Genel Başkanı, "
            "Başbakan Yardımcısı, TBMM Başkanı ve Dışişleri Bakanı Hikmet Çetin, tedavi gördüğü hastanede 89 yaşında yaşam"
        )
        c2 = A.cumle(ham_196)
        self.assertFalse(c2.endswith('yaşam'), repr(c2))
        self.assertTrue(c2.endswith('89 yaşında'), repr(c2))
        self.assertEqual(A.cumle('Kısa özet metni burada yer alıyor'), 'Kısa özet metni burada yer alıyor')

    def test_f6_canli_soru_siber_ve_aci_soru_isareti(self):
        # Emoji/sembol önekli canlı blog elenir; normal 'Canlı...' korunur
        self.assertEqual(ele_bul('🔴CANLI | Galatasaray - Aston Villa Maç Önü | Nihat Kahveci, Nebil Evren'), 'canlı blog')
        self.assertEqual(ele_bul('#CANLI | Emekli zammı görüşülüyor'), 'canlı blog')
        self.assertIsNone(ele_bul('Canlı yayında önemli ekonomik karar açıklandı'))

        # Genişletilmiş soru/SEO fiilleri
        self.assertEqual(ele_bul('NE KADAR VERGİ ÖDENECEK? YENİ DÜZENLEME'), 'soru/SEO sayfasi')

        # Savaş kaybı ve klasik telefon dolandırıcılığı siber/güvenlik olmaz
        for t in [
            "Rosstat veri sızıntısı: Ukrayna cephesinde en az 490.000 Rus askeri hayatını kaybetti",
            "Pentagon veri sızıntısı: savaşta 120 bin asker yaşamını yitirdi",
            "Telefon dolandırıcıları 75 yaşındaki vatandaşı 2 milyon lira dolandırdı",
        ]:
            self.assertNotIn('siber', ab(t, {'gundem': 2}), t)
            self.assertNotIn('guvenlik', A.iddiali_bul(t, ['gundem'])[0], t)
        self.assertIn('siber', ab("Samsung One UI 9.5 ile WhatsApp Dolandırıcılığını Tespit Edecek", {'tekno': 2}))

        # aci_uret '?' bırakmaz ve kb=2 tıklama tuzağı soru başlığı eşiğin altında kalır
        aci = A.aci_uret(self._c(alanlar=['tekno', 'oyun']), dict(t="GTA 6, Çıkışından Günler Sonra İlk Kez PC'de Çalıştırıldı: Peki Nasıl?", dil='tr'))
        self.assertNotIn('?', aci)
        og_q = [oge("GTA 6, Çıkışından Günler Sonra İlk Kez PC'de Çalıştırıldı: Peki Nasıl?", org='o%d' % k) for k in range(2)]
        c_q = dict(son=Z0 - 3600, h6=2, h24=2, kb=2, resmi=False, gundem_alt=['dunya'], sadece_yabanci=False, n_tr=2,
                   farkli=[], i='https://img.test/a.jpg', alanlar=['tekno', 'oyun'], kategoriler=['tech'],
                   ulkeler=[], liderler=[], markalar=[], plat_topluluk=False)
        p_q, _, ceza_q, _ = A.reels_puanla(c_q, og_q, og_q[0], og_q[0]['t'], Z0, None)
        self.assertIn('soru başlığı', ceza_q)
        self.assertLess(p_q, A.REELS_ESIK)

    def test_ogeler_kur_cop_basliklari_eler_gercek_haberi_korur(self):
        from datetime import datetime, timezone
        simdi = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
        d_str = simdi.isoformat()
        j = {'feeds': {'test': {'name': 'Test', 'cat': 'tr', 'lang': 'tr', 'plat': 'web', 'items': [
            {'t': '24 Kasım Süper Loto Sonuçları Sorgulama Ekranı 2026', 'l': 'https://t.test/1', 'd': d_str},
            {'t': 'ANTALYA KURUMLAR VERGİ DAİRESİ MÜDÜRLÜĞÜ', 'l': 'https://t.test/2', 'd': d_str},
            {'t': 'AFAD BAŞKANI ÖNDER BOZKURT KİMDİR, KAÇ YAŞINDA, NERELİ?', 'l': 'https://t.test/3', 'd': d_str},
            {'t': 'Vergi Dairesi Müdürlüğüne rüşvet operasyonu: 5 gözaltı', 'l': 'https://t.test/4', 'd': d_str},
        ]}}}
        ogeler, n72 = A.ogeler_kur(j, {'test': {'id': 'test', 'calisma': 'gundem', 'tip': 'ana akim'}}, simdi.timestamp())
        self.assertEqual(n72['test'], 4)
        self.assertEqual([o['t'] for o in ogeler], ['Vergi Dairesi Müdürlüğüne rüşvet operasyonu: 5 gözaltı'])


class CarpiciAyrinti(unittest.TestCase):
    def _kart(self, t, ozet, dil='tr', kaynak='diken', farkli=()):
        c = ReelsHookKalite()._c(t=t, dil=dil, alanlar=['ekonomi', 'gundem'], farkli=[dict(t=x, p='B') for x in farkli])
        bas = oge(t, dil=dil, org=kaynak, s=ozet)
        return A.reels_kart(c, [bas], bas, Z0)

    def test_bos_cumle_nokta_ve_basliga_yakin_ozet(self):
        self.assertEqual(self._kart('Xiaomi 18 kamera özellikleri tanıtıldı', "Xiaomi'nin yeni amiral gemisine dair önemli bir gelişme yaşandı.")['carpici_ayrinti'], '')
        k = self._kart('Elektrikli otomobil satışı benzinliyi geçti', 'Birlikte elektrikli otomobil satışı 2,6 milyonla ilk kez benzinli araçlardan fazla satıldı')
        self.assertEqual(k['carpici_ayrinti'], 'Birlikte elektrikli otomobil satışı 2,6 milyonla ilk kez benzinli araçlardan fazla satıldı.')
        t = 'Suç örgütü lideri Mehmet Ali Bahçeci Türkiye’ye getirildi'
        c = ReelsHookKalite()._c(t=t, alanlar=['gundem'], farkli=[])
        bas = oge(t, org='a', s='')
        yakin = oge(t, org='b', s='Mehmet Ali Bahçeci adlı suç örgütü lideri Lazkiye kentinde düzenlenen operasyonla yakalandı.')
        uzak = oge('Suç örgütü elebaşı Türkiye’ye getirildi', org='c', s='Hakkında 11 yakalama kaydı bulunan suç örgütü elebaşı Alaettin Onur Çavuşoğlu Sırbistan’da yakalandı.')
        self.assertIn('Bahçeci', A.reels_kart(c, [bas, uzak, yakin], bas, Z0)['carpici_ayrinti'])

    def test_ayrinti_tarih_fiyat_tek_basina_yetmez(self):
        k = self._kart('Benzine 2 lira zam geldi 11 Aralık 2026 güncel benzin fiyatları',
                       '10 Aralık 2026 Perşembe güncel altın fiyatları ve piyasa verileri netleşti.')
        self.assertEqual(k['carpici_ayrinti'], '')

    def test_html_ve_entity_temizlenir(self):
        ham = '<p>MindsEye&#39;ın geliştiricisi Build a Rocket Boy, bir YouTuber&#39;a 200 milyon dolarlık dava açtı.</p> <p>Bir'
        for s in (ham, ham.replace('<', '&lt;').replace('>', '&gt;')):
            k = self._kart('MindsEye Geliştiricisinden YouTuber hakkında büyük hamle', s)
            for alan in ('carpici_ayrinti', 'ozet'):
                self.assertNotRegex(k[alan], r'<|&#|&lt;', k[alan])
            self.assertIn("MindsEye'ın geliştiricisi", k['carpici_ayrinti'])
        self.assertEqual(A.metin_temiz('<p>Fragman geldi.</p> <p>{ogzvideo|type:ytb|id:fUBD}</p>'), 'Fragman geldi.')
        self.assertEqual(A.metin_temiz('OpenAI , asistanı dots ’un kapsamını genişletti .'), 'OpenAI, asistanı dots’un kapsamını genişletti.')

    def test_yapisik_kunye_ayrilir(self):
        t = 'Michelin Rehberi 2027 seçkisi açıklandı'
        s = t + ' 04.12.2026 Diken Dünyanın restoran değerlendirme sistemi Türkiye seçkisini duyurdu. The post ' + t + ' appeared first on Diken.'
        self.assertEqual(A.ozet_temiz(s, t, 'Diken'), 'Dünyanın restoran değerlendirme sistemi Türkiye seçkisini duyurdu.')
        self.assertEqual(A.ozet_temiz('Emekliye zam açıklandı\xa0\xa0 Karar', 'Emekliye zam açıklandı', 'Karar'), '')
        # başlıkla başlayan gerçek cümle kesilmez
        s = 'Merkez Bankası faizi indirdi ve piyasalar yükseldi.'
        self.assertEqual(A.ozet_temiz(s, 'Merkez Bankası faizi indirdi', 'AA'), s)

    def test_seo_yarim_ve_yabanci_metin_yerine_bos(self):
        t = 'Aralık ayı kira artış oranı belli oldu'
        for ozet, dil in [
            ('Kasım 2026 enflasyon rakamları, TÜİK enflasyon verileri, enflasyon ne zaman açıklanacak, kasım ayı TÜFE oranı ve enflasyon beklentisi merak ediliyor.', 'tr'),
            ('Milyonlarca kiracı ve ev sahibi için açıklanacak yeni oran hesaplamasında yaşam', 'tr'),
            ('Dışişleri Bakanlığı kazada hayatını kaybeden askeri personel için ...', 'tr'),
            ('The standard plan is increasing from $82.99 to $89.99 per month.', 'en'),
            ('', 'tr'),
        ]:
            self.assertEqual(self._kart(t, ozet, dil=dil)['carpici_ayrinti'], '', ozet)
        k = self._kart(t, '', farkli=['Tokat Emniyetinden SMS Dolandırıcılık Uyarısı'])
        self.assertEqual(k['carpici_ayrinti'], '')
        k = self._kart(t, '', farkli=['Yeni kira tavanı yüzde 31 olarak açıklandı'])
        self.assertEqual(k['carpici_ayrinti'], 'Yeni kira tavanı yüzde 31 olarak açıklandı.')


class BaslikTemizligi(unittest.TestCase):
    def test_son_dakika_onekleri(self):
        for ham, temiz in [
            ("SON DAKİKA! Kanun teklifi TBMM'de kabul edildi! GSS prim borçları siliniyor", "Kanun teklifi TBMM'de kabul edildi! GSS prim borçları siliniyor"),
            ("SON DAKİKA | MİT'ten sınır ötesinde operasyon", "MİT'ten sınır ötesinde operasyon"),
            ('Son dakika haberi: Başkent derbisinde kazanan Gençlerbirliği', 'Başkent derbisinde kazanan Gençlerbirliği'),
            ('Son dakika... Aralık ayı kira zam oranı belli oldu', 'Aralık ayı kira zam oranı belli oldu'),
            ('Son Dakika… Akdeniz Açıklarında 3.5 büyüklüğünde sarsıntı', 'Akdeniz Açıklarında 3.5 büyüklüğünde sarsıntı'),
            ('SON DAKİKA I 11 ayrı yakalama kaydı bulunuyordu', '11 ayrı yakalama kaydı bulunuyordu'),
            ('🔴 SON DAKİKA HABERİ: iPhone 20 tanıtıldı', 'iPhone 20 tanıtıldı'),
            ('Edirne Haberleri - Edirne Emniyetinden WhatsApp dolandırıcılığı uyarısı - Yerel Haberler', 'Edirne Emniyetinden WhatsApp dolandırıcılığı uyarısı'),
            ("Amasya'da damperin trafik lambalarına çarptığı kaza görüntülendi › Son Dakika Haberleri - Türkiye ve Dünya Gündemi", "Amasya'da damperin trafik lambalarına çarptığı kaza görüntülendi"),
        ]:
            self.assertEqual(A.baslik_temiz(ham), temiz, ham)

    def test_basligin_parcasi_olan_ifade_kalir(self):
        for t in ['Son dakika golüyle Galatasaray kazandı', 'Son dakikada gelen karar piyasayı salladı', 'Flaş bellek fiyatları yükseldi',
                  'ABD Başkanı son dakika kararını açıkladı', 'Yağış uyarısı: 10 ilde okullar tatil', 'SON DAKİKA!']:
            self.assertEqual(A.baslik_temiz(t), t)

    def test_temsilci_seo_basligini_geriye_atar(self):
        seo = "DEPREM HABERLERİ: Çorum'da deprem mi oldu? Ankara'da deprem mi oldu? Çorum 5,5 büyüklüğünde deprem AFAD listesi"
        duz = "Çorum'da 5,5 büyüklüğünde deprem: Ankara'da da hissedildi"
        og = [oge(seo, org='a'), oge(duz, org='b', dk=20), oge("Çorum'da 5,5 büyüklüğünde deprem", org='c', dk=30)]
        self.assertEqual(A.temsilci_sec(og, og)['t'], duz)
        self.assertEqual(A.temsilci_sec(og[:1], og)['t'], seo)       # başka aday yoksa kalır

    def test_resmi_ilan_kumelemeye_girmez(self):
        simdi = datetime(2026, 12, 4, tzinfo=timezone.utc)
        ilanlar = ['T.C. BİRECİK 3. ASLİYE HUKUK MAHKEMESİ HAKİMLİĞİ', 'T.C. Küçükçekmece 5. (Sulh Hukuk Mah.) Satış Memurluğu', 'T.C. Ankara Batı 2. Aile Mahkemesinden', 'BAKIRKÖY 9. AİLE MAHKEMESİ']
        gercek = ['İstanbul 26. Asliye Hukuk Mahkemesi kurultay davasında kararını açıkladı', 'Anayasa Mahkemesi başvuruyu reddetti']
        j = {'feeds': {'x': dict(name='X', lang='tr', cat='tr', items=[dict(t=t, l='https://x.test/%d' % i, d=simdi.isoformat()) for i, t in enumerate(ilanlar + gercek)])}}
        og, _ = A.ogeler_kur(j, {}, simdi.timestamp())
        self.assertEqual([o['t'] for o in og], gercek)


class TemsilciKaynakVeListeler(unittest.TestCase):
    def test_temsilci_yayinci_kaynaklarin_basinda(self):
        og = [oge('Galatasaray açıklama yaptı', org='yeni', dk=1),
              oge("Merkez Bankası politika faizini yüzde 40'ta sabit tuttu", org='temsilci', dk=40),
              oge("Merkez Bankası politika faizini yüzde 40 seviyesinde tuttu", org='diger', dk=20)]
        c, _, bas = A.kumeler_kur([dict(ogeler=og, tok=set(), son=max(o['z'] for o in og))], Z0)[0]
        self.assertEqual(bas['kaynak'], 'temsilci')
        self.assertEqual(c['kaynaklar'][0], 'temsilci')
        self.assertEqual(c['l'], bas['l'])
        self.assertEqual(sorted(c['kaynaklar']), ['diger', 'temsilci', 'yeni'])

    def _k(self, t, dil='tr', org='a', son=0, kb=2, nit=(), kaynak=None):
        bas = dict(oge(t, dil=dil, org=org, nit=nit), kaynak=kaynak or org)
        return dict(t=t, dil=dil, kb=kb, son=Z0 - son), [bas], bas

    def test_son_gelenler(self):
        girdi = [self._k('Konu %d' % i, org='aa', son=i) for i in range(5)]
        girdi += [self._k('Story %d' % i, dil='en', org='en%d' % i, son=10 + i) for i in range(12)]
        girdi += [self._k('조선 뉴스', dil='ko', org='ko'), self._k('Neues aus Berlin', dil='de', org='de'),
                  self._k('Felton James Earls', dil='en', org='lancet', kb=1, nit=['hakemli-dergi'], kaynak='The Lancet 408, 10571 (2026)'),
                  self._k('Yerli haber', org='bb', son=100)]
        t = [c['t'] for c in A.son_gelenler(girdi)]
        self.assertEqual([x for x in t if x.startswith('Konu')], ['Konu 0', 'Konu 1'])
        self.assertEqual(len([x for x in t if x.startswith('Story')]), A.SON_EN)
        self.assertIn('Yerli haber', t)
        for x in ('조선 뉴스', 'Neues aus Berlin', 'Felton James Earls'): self.assertNotIn(x, t)

    def test_yan_sozcuk_yanlis_alan_acmaz(self):
        """25.12.2026 canlı veri: Papa'nın mesajı ve enkaz haberi Teknoloji'de, KAAN ve uçak seferi Otomobil'de çıkmıştı."""
        def alan(basliklar, cal): return A.alan_bul([dict(t=t, cal=cal) for t in basliklar], ' '.join(basliklar), {cal: len(basliklar)}, basliklar[0])
        papa = ['Pope Leo XIV laments suffering of children in Ukraine, Gaza and Sudan in Christmas message', 'Pope Leo XIV marks Christmas with AI warning, hope for peace',
                "Pope Leo's Christmas message: World must 'wake up' to AI risks and suffering in Ukraine, Gaza", 'Pope Leo XIV highlights challenges of AI in Christmas appeal for human dignity',
                'LIVE: Pope delivers Christmas Day message from Vatican', 'Pope Leo XIV prays for Gaza, Sudan, Ukraine in traditional Christmas blessing', 'Pope Leo XIV denounces wars, injustice, disregard for human dignity',
                'Pope Leo XIV calls for peace around the world at Christmas mass', 'Pope Leo XIV urges global peace as Ukraine observes Christmas truce']
        self.assertEqual(alan(papa, 'gundem'), ['gundem'])
        enkaz = ['Enkaz altındayken telefonla 112 ekiplerini yönlendiren 7 yaşındaki çocuk yaşadıklarını anlattı'] * 3 + ["Konya'da enkaz altında kaldı: Telefonuyla 112 ekiplerini yönlendirdi"]
        self.assertEqual(alan(enkaz, 'gundem'), ['gundem'])
        for t in ("Türkiye’s KAAN Fighter Jet Completes First Flight of Production-Standard Prototype", "Antalya'dan Cidde'ye direkt uçuş başlıyor! Corendon Airlines tarih verdi",
                  "İzmir, Manisa ve Uşak'ta Galata Köprüsü'nde düzenlenecek Gazze yürüyüşüne katılım çağrısı"):
            with self.subTest(t): self.assertNotIn('oto', alan([t] * 3, 'gundem'))
        self.assertIn('ekonomi', alan(['Altın fiyatları rekor kırdı'] * 3, 'ekonomi'))

    def test_one_cikanlar_ilk_uc_ve_yineleme(self):
        k = lambda t, a, kb=9, s='x': dict(id=t, t=t, dil='tr', alanlar=[a], kb=kb, kaynaklar=[s])
        L = [k('Galatasaray kupada turladı', 'spor', s='a'), k('Ünlü oyuncu evlendi', 'eglence', s='b'), k('Seyhan barajında su seviyesi yükseldi', 'adana', s='c'),
             k('Merkez Bankası faiz kararını açıkladı', 'ekonomi', s='d'), k('Tek sitenin haberi', 'gundem', 2, 'e'), k('Meclis bütçeyi onayladı', 'siyaset', s='f'),
             k('Windows 11 için acil yama yayınlandı', 'tekno', s='g')]
        s = [c['t'] for c in A.one_cikanlar(L)]
        self.assertEqual({c['alanlar'][0] for c in A.one_cikanlar(L)[:3]} & {'spor', 'eglence', 'adana'}, set())
        self.assertEqual(s[-1], 'Tek sitenin haberi')                      # az kaynaklı konu sona kalır, kaybolmaz
        self.assertEqual(len(s), len(L))
        ikiz = [k('KAAN ilk uçuşunu tamamladı', 'savunma', s='a'), k("KAAN'ın ilk uçuşundan görüntüler geldi", 'savunma', s='b')]
        self.assertEqual(len(A.one_cikanlar(ikiz)), 1)

    def test_marka_tanitimi_one_cikmaz(self):
        k = lambda t: dict(id=t, t=t, dil='tr', alanlar=['tekno'], kb=7, kaynaklar=[t])
        L = [k('Red Bull Sporcusu Mete Gazoz Okçuluk Becerilerini Oyun Dünyasıyla Birleştirdi'), k("Red Bull Racing'de Verstappen'in yeni takım arkadaşı belli oldu")]
        self.assertEqual([c['t'] for c in A.one_cikanlar(L)], [L[1]['t']])

    def test_telefon_maketi_tek_konu(self):
        T = [("iPhone 18, 18e ve Air 2'nin tasarımları maketlerle ortaya çıktı", 'tr'), ('iPhone 18 ve iPhone Air 2 maketleri kamera farkını gösterdi', 'tr'),
             ('Best dummy units yet show off iPhone 18 & iPhone Air 2 better', 'en'), ("iPhone 18 dummy leak shows a flat back and the Air 2 Apple should've built", 'en'),
             ("Apple'ın iPhone Air 2 ve iPhone 18 için sevkiyat hedefleri ortaya çıktı", 'tr'),
             ('Üniversite öğrencileri Ayasofya maketini lego ile yaptı', 'tr'), ("Selimiye Camii'nin maketi İstanbul'da sergileniyor", 'tr'), ('Lorem ipsum dummy text generator gets iPhone app', 'en')]
        havuz = {'iphone', 'air', 'apple', 'ayasofya', 'selimiye', 'istanbul'}
        ks = [dict(ogeler=[dict(t=t, l=str(i), z=i, dil=d, tok={'w%d' % i}, var=set(), ent=set())], tok={'w%d' % i}, son=i) for i, (t, d) in enumerate(T)]
        b = sorted((sorted(int(o['l']) for o in k['ogeler']) for k in A.birlestir_akis(ks, havuz)), key=lambda x: -len(x))
        self.assertEqual(b[0], [0, 1, 2, 3]); self.assertEqual(len(b), 5)

    def test_haber_izi_ve_masa(self):
        self.assertEqual(A.haber_izi([dict(z=1000), dict(z=4000), dict(z=9999)], 4600), [0, 10, 60])
        r = lambda i, t, p, ac: dict(id=i, t=t, kb=3, son=1, okan_puan=p, hooklar=[ac] if ac else [])
        m = A.masa_uret(dict(techturco=[{'id': str(i)} for i in range(9)], okangundem=[]),
                        [r('a', 'Asgari ücret açıklandı', 60, 'Zam belli oldu.'), r('b', 'Elektrikli otomobile ÖTV geldi', 90, 'Vergi değişti.'), r('c', 'Açılışı olmayan konu', 99, '')])
        self.assertEqual(len(m['tt']), A.MASA_N); self.assertEqual([x['id'] for x in m['cek']], ['b', 'a'])

    def test_kumeleme_tohumdan_bagimsiz(self):
        # Aynı veri her turda aynı kümeyi vermeli: aday sırası küme (set) dolaşımına bağlı kalırsa konu sayfaları turdan tura değişir.
        import subprocess, sys
        kod = ("import akis2 as A,json,random\n"
               "r=random.Random(3);S=['yama','pil','kamera','ekran','satis','rapor','fiyat','model','test','beta','cip','bant','lens','kasa']\n"
               "O=[dict(t='x',l=str(i),z=1000+i*60,dil='tr',tok=set(r.sample(S,5)),var=set(r.sample(S,2)),ent=set()) for i in range(160)]\n"
               "H={'xiaomi','samsung','apple','google','tesla','intel','nvidia','sony'};B=[' '.join(r.sample(['Xiaomi','Samsung','Apple','Google','Tesla','Intel','Nvidia','Sony'],3)+r.sample(S,3)) for _ in O]\n"
               "K=[dict(ogeler=[dict(o,t=b)],tok=o['tok'],son=o['z']) for o,b in zip(O,B)]\n"
               "print(json.dumps([[[o['l'] for o in k['ogeler']] for k in L] for L in (A.birlestir_akis(K,H),A.kumele_tam(O))]))")
        cik = {subprocess.run([sys.executable, '-W', 'ignore', '-c', kod], cwd=A.os.path.dirname(A.os.path.abspath(A.__file__)), env=dict(A.os.environ, PYTHONHASHSEED=h),
                              capture_output=True, text=True, check=True).stdout for h in '0123'}
        self.assertEqual(len(cik), 1)

    def test_one_cikanlar_dil_ve_manset(self):
        L = [dict(t=t, dil=d) for t, d in [('삼성전자 갤럭시 행사', 'ko'), ('Nvidia chief testifies', 'en'), ('Neues Gesetz', 'de'), ('Kanun teklifi kabul edildi', 'tr'), ('Second story', 'en')]]
        self.assertEqual([c['t'] for c in A.one_cikanlar(L)], ['Kanun teklifi kabul edildi', 'Nvidia chief testifies', 'Second story'])
        self.assertEqual([c['t'] for c in A.one_cikanlar(L, 1)], ['Kanun teklifi kabul edildi'])
        self.assertEqual([c['t'] for c in A.one_cikanlar([L[0], L[1]])], ['Nvidia chief testifies'])

    def test_chrome_surum_notlari_ayri_konu(self):
        adlar = ['Stable Channel Update for ChromeOS / ChromeOS Flex', 'Beta Channel Update for ChromeOS / ChromeOS Flex', 'Dev Channel Update for ChromeOS / ChromeOS Flex', 'Chrome Stable for iOS Update']
        og = [dict(oge(t, dil='en', org='chrome', dk=10 + i), sid='chrome-releases') for i, t in enumerate(adlar)]
        k = A.kumele_akis(og)
        self.assertEqual(sorted(len(x['ogeler']) for x in k), [1, 1, 1, 1])
        haber = oge('Google ships ChromeOS Flex stable channel update', dil='en', org='verge')
        ayri = A.surum_notu_ayir([dict(ogeler=og + [haber], tok=set(), son=Z0)])
        self.assertEqual(sorted(len(x['ogeler']) for x in ayri), [1, 1, 1, 2])


class KisaOzet(unittest.TestCase):
    def test_tam_cumlede_durur(self):
        s = ("Hakimler ve Savcilar Kurulu tarafindan adli ve idari yargi hakimleri ile Cumhuriyet savcisi adaylarinin atanmalarina "
             "iliskin kararlar Resmi Gazete'de yayimlandi. 1 Aralik'")
        self.assertTrue(A.kisa_ozet(s + ' ' * 40, 160).endswith('…'))
        uzun = s.replace('iliskin', 'iliskin bugunku ve gecen haftaki')
        self.assertTrue(A.kisa_ozet(uzun, 220).endswith("yayimlandi."))

    def test_yarim_sozcuk_kalmaz(self):
        s = ('sozcuk ' * 40)[:200]
        k = A.kisa_ozet(s, 220)
        self.assertTrue(k.endswith('sozcuk…'))
        self.assertLessEqual(len(k), 220)
        self.assertLessEqual(len(A.kisa_ozet(s, 160)), 160)

    def test_kisa_ya_da_bitmis_ozet_degismez(self):
        for s in ('', 'Kisa ozet', 'Tamam cumle. ' * 15 + 'Son.'):
            self.assertEqual(A.kisa_ozet(s, 220), s.strip())


if __name__ == '__main__': unittest.main()
