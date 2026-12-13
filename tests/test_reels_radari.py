import unittest

import akis2 as A


SIMDI = 100 * 86400


def yayin(org, ulke, saat, *, plat='web', tok=()):
    return dict(id=org + str(saat), org=org, ulke=ulke, z=SIMDI - saat * 3600,
                plat=plat, tip='ana akim', kaynak=org, l='https://example.com/' + org,
                t=org, s='', nit=set(), tok=set(tok))


def aday(id_, baslik, aci='Telefonda gösterilebilir'):
    c = dict(id=id_, son=SIMDI - 900, kanit='haber', kb=2, plat_topluluk=False)
    r = dict(id=id_, t=baslik, alanlar=['tekno'], potansiyel=dict(neden=[aci]),
             cekim=dict(format='Ekranda göster', teyit=False, asamalar=[
                 dict(baslik='Açılış', metin=''),
                 dict(baslik='Görüntü', metin='Değişen ekranı gösterin.'),
                 dict(baslik='Kapanış', metin='Etkilenen sürümü açıklayın.'),
             ]),
             uyum=dict(puan=70), kriter=dict(ilk3=8, gorsel=9, etki=9), carpici_ayrinti='')
    return c, r


class ReelsRadari(unittest.TestCase):
    def test_dogrudan_basin_kapsami_ve_alti_saat_pencereleri(self):
        ajans = {'ayni', 'bes', 'sozcu', 'kullan', 'metin'}
        og = [yayin('yerel', 'TR', 4, tok=ajans), yayin('ajans-kopyasi', 'DE', 3, tok=ajans),
              yayin('bbc', 'TR', 1), yayin('yerel', 'TR', 7), yayin('toplayici', 'US', 1, plat='gnews'),
              yayin('gelecek', 'US', -1)]
        k = A.reels_radar_kanit(og, SIMDI)
        self.assertEqual((k['tr'], k['dis'], k['toplam'], k['son6'], k['once6']), (1, 1, 2, 2, 1))
        self.assertEqual(k['kaynaklar']['dis'][0]['ad'], 'bbc')

    def test_kapsam_aci_cesitliligi_ve_teyit(self):
        r1 = aday('tr', 'Instagram izleme geçmişini açtı')
        r2 = aday('dis', 'YouTube arama geçmişini değiştirdi')
        r3 = aday('ortak', 'ChatGPT kullanıcılarına yeni bir ayar açtı', 'Yapay zekâ ve günlük kullanım')
        r4 = aday('iddia', 'Emekli maaşına zam ihtimali gündemde', 'Bütçeye etkisi')
        r5 = aday('asayis', 'TikTok zanlısı ifadesinde konuştu')
        r6 = aday('tek', 'iPhone pil sağlığı ekranı değişti')
        ulkeler = [('TR','TR'), ('US','GB'), ('TR','US'), ('TR','TR'), ('TR','TR'), ('TR',)]
        satirlar = (r1, r2, r3, r4, r5, r6)
        reels_son = [(c, [yayin(str(i), u, 2 + i) for i, u in enumerate(b)], {})
                    for (c, _), b in zip(satirlar, ulkeler)]
        e = dict(aktif=True, kume=dict(id='ortak'), eslesme=1.3, t='ChatGPT', l='https://trends.google.com/')
        g = dict(ulkeler={'TR': dict(trendler=[e])})
        sonuc = {x['k']: x for x in A.reels_radari(reels_son, [r for _, r in satirlar], g, SIMDI, True)}
        self.assertEqual([r['id'] for r in sonuc['ortak']['hazir']], ['ortak'])
        self.assertEqual([r['id'] for r in sonuc['dis']['hazir']], ['ortak', 'dis'])
        self.assertEqual(len(sonuc['hepsi']['hazir']), 2)
        self.assertEqual(sonuc['ortak']['hazir'][0]['eslesmeler'][0]['ad'], 'ChatGPT')
        self.assertIn('izleme geçmişi', next(r for r in sonuc['tr']['hazir'] if r['id'] == 'tr')['plan']['ilk'])
        takip = {r['id']: r for r in sonuc['hepsi']['takip']}
        self.assertEqual(set(takip), {'iddia', 'tek'})
        self.assertTrue(takip['iddia']['risk'].startswith('İhtimal'))
        self.assertTrue(takip['tek']['risk'].startswith('Bağımsız basın'))

    def test_kuresel_gecis_soylentiyi_ve_rutin_lansmani_acmaz(self):
        self.assertTrue(A.reels_kuresel_aci(dict(kb=2, t='ChatGPT adds new privacy controls')))
        self.assertFalse(A.reels_kuresel_aci(dict(kb=1, t='ChatGPT adds new privacy controls')))
        self.assertFalse(A.reels_kuresel_aci(dict(kb=4, t='ChatGPT launches developer event')))
        t = 'Ultra-slim smartphone revealed with 6.35-inch widescreen, 200MP camera and 7,000mAh battery'
        self.assertTrue(A.reels_kuresel_aci(dict(kb=2, t=t)))
        self.assertFalse(A.reels_kuresel_aci(dict(kb=1, t=t)))

    def test_tekil_surucu_cezasini_almaz_yeni_kurali_alir(self):
        r1 = aday('vaka', 'Plakasını gizleyip trafiği tehlikeye düşüren aday sürücünün ehliyeti iptal edildi', 'Yeni kural veya hak')
        r2 = aday('kural', 'Trafik cezalarında yeni düzenleme yürürlüğe girdi', 'Yeni kural veya hak')
        basin = [yayin('a', 'TR', 2), yayin('b', 'TR', 3)]
        sonuc = A.reels_radari([(c, basin, {}) for c, _ in (r1, r2)], [r1[1], r2[1]], {'ulkeler': {}}, SIMDI, True)
        self.assertEqual([r['id'] for r in sonuc[0]['hazir']], ['kural'])
        self.assertFalse(sonuc[0]['takip'])
