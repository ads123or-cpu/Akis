"""Paylaşım taslağı herkese açık (Okan, 04.12.2026); Okan araçları yalnız Okan modunda, Pırıl'a hiçbiri görünmez, sitede X anahtarı yok. Ağ gerekmez."""
import os
import re
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sablon():
    return open(os.path.join(KOK, 'index.tpl.html'), encoding='utf-8').read()


class OkanXTest(unittest.TestCase):
    def test_kod_yerine_yalniz_hash_var(self):
        s = sablon()
        m = re.search(r"var OKX_HASH='([0-9a-f]+)'", s)
        self.assertIsNotNone(m)
        self.assertEqual(len(m.group(1)), 64)
        self.assertIn('crypto.subtle.digest', s)
        self.assertIn("k==='kapat'", s)

    def test_varsayilan_kapali_ve_pirila_hic_gorunmez(self):
        s = sablon()
        self.assertIn("var okxAcik=oku('akis2-okx',0)===1", s)
        fn = re.search(r"function okx\(c\)\{(.*?)\}\n", s).group(1)
        for parca in ("okxAcik", "ayar.profil!=='piril'", "S.sayfa!=='piril'", "'pc:'"):
            self.assertIn(parca, fn)

    def test_paylasim_girisleri_ve_okan_ayarlari_ayri(self):
        s = sablon()
        self.assertRegex(s, r"\(sosyalPaylasim\(c\)\?'<button[^']*data-act=\"okxAc\"")
        self.assertIn("if(sosyalPaylasim(c))it.push('<button type=\"button\" data-act=\"mOkx\"", s)
        # ayar nesnesinde iz bırakmaz (Pırıl ayarlara bakabilir); bayrak ayrı anahtarda
        self.assertNotIn('ayar.okx', s)
        self.assertIn("if(!okx())return 'akis-sosyal-'+p+'-'+ad", s)

    def test_sitede_x_anahtari_ve_api_yok(self):
        s = sablon()
        for yasak in ('api.x.com', 'api.twitter.com', 'Bearer ', 'oauth_consumer', 'client_secret'):
            self.assertNotIn(yasak, s)

    def test_x_acilisi_niyet_adresiyle_ve_acilir_pencere_dogru(self):
        s = sablon()
        self.assertIn("https://x.com/intent/post?text='+encodeURIComponent(m)", s)
        # 'noopener' özelliği window.open'ı her zaman null döndürür: engellendi sanılır
        self.assertNotIn("'_blank','noopener');\n  if(w){try{w.opener=null}", s)
        gov = re.search(r"function okxGit\(\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertNotIn("'noopener'", gov)
        self.assertIn('w.opener=null', gov)

    def test_taslak_olgu_katmaz_iddia_ve_kaynak_sablondan_gelir(self):
        s = sablon()
        veri = re.search(r"function okxVeri\(c,a,p\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertIn("c.kanit==='iddia'", veri)
        self.assertIn("kaynakBicim", veri)
        # özet yalnız haberin kendi özetidir; kod metin uydurmaz
        self.assertIn("ozetTemiz(c.s)", s)
        self.assertIn("function okxTaslak(c,a,p)", s)

    def test_kural_denetimi_hata_ve_uyarilari_var(self):
        s = sablon()
        den = re.search(r"function okxDenetle\(m,c,hay,p\)\{(.*?)\n\}", s, re.S).group(1)
        for parca in ("yer tutucu", "Doldurulmamış şablon", "Ana gönderide bağlantı", "Etkileşim tuzağı", "bulunmayan sayı", "iddia olarak işaretli", "Metinde doğrudan alıntı var", "bağlamı değiştiren bir kesme"):
            self.assertIn(parca, den)
        self.assertIn("s==='hata'", re.search(r"function okxHata\(m\)\{(.*?)\n", s, re.S).group(1))
        # hata varsa X, Facebook sayfası ve Facebook profili açılmaz
        for ad in ("okxGit", "okxFbSayfa", "okxFbProfil"):
            gov = re.search(r"function " + ad + r"\(\)\{(.*?)\n\}", s, re.S).group(1)
            self.assertIn("okxHata(m)", gov, ad)
            self.assertLess(gov.index("okxHata(m)"), gov.index("window.open"), ad)

    def test_ayarlar_ayri_anahtarda_ve_varsayilana_donulur(self):
        s = sablon()
        self.assertIn("oku(okxAnahtar(p,'ayar'),{})", s)
        self.assertIn("yaz(okxAnahtar(okxP(),'ayar'),{})", s)
        # X ve Facebook ayrı anahtarlarda: X eski adı korur, Facebook "-fb-" alır
        self.assertIn("(p==='fb'?'akis2-okx-fb-':p==='en'?'akis2-okx-en-':'akis2-okx-')+ad", s)
        self.assertNotIn('ayar.okx', s)
        for sb in ("sade", "ozetli", "kanca", "ozel"):
            self.assertRegex(s, sb + r":\['")

    def test_reels_baglantilari_yalniz_okx_ile(self):
        s = sablon()
        self.assertEqual(len(re.findall(r"\(okx\(c\)\?'<(?:a|div)[^']*(?:href|class)=\"[^\"]*\"[^']*'\+esc\(okxReelsUrl\(c\)\)", s)), 3)
        self.assertIn("reels-sablonu.html?marka='", s)

    def test_taslaklar_yerel_ve_sinirli(self):
        s = sablon()
        self.assertIn("yaz(okxAnahtar(d.p,'taslak'),tl.slice(0,50))", s)

class OkanFacebookTest(unittest.TestCase):
    def test_facebook_sablonlari_ve_varsayilani(self):
        s = sablon()
        self.assertIn("var OKF_SABLON={", s)
        self.assertIn("link:['Facebook: açılış, haber ve okur sorusu'", s)
        self.assertIn("sablon:'link'", s)
        for sb in ("sade", "kanca", "ozetli"):
            self.assertRegex(s, rf"{sb}:\['[^']+','[^']*\{{soru\}}")

    def test_facebook_denetimi_madde_listesi_ve_kisalik(self):
        s = sablon()
        den = re.search(r"function okxDenetle\(m,c,hay,p\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertIn("p==='fb'", den)
        for parca in ("Madde listesi var", "450 karakteri aşıyor", "Birden fazla emoji"):
            self.assertIn(parca, den)
        # ana gönderide bağlantı uyarısı yalnız X için
        self.assertIn("(p==='x'||p==='en')&&/https?:", den)

    def test_facebook_hedefleri_dogru_adrese_gider(self):
        s = sablon()
        self.assertIn("https://business.facebook.com/latest/posts/published_posts", s)
        self.assertIn("https://www.facebook.com/sharer/sharer.php?u='+encodeURIComponent(pl)", s)
        self.assertIn("utm_source',p==='fb'?'facebook':'x'", s)
        prof = re.search(r"function okxFbProfil\(\)\{(.*?)\n\}", s, re.S).group(1)
        # kişisel profilde bağlantı satırı metinden çıkarılır (kart pencereden gelir)
        self.assertIn("split(pl).join('')", prof)
        for ad in ("okxFbSayfa", "okxFbProfil"):
            gov = re.search(r"function " + ad + r"\(\)\{(.*?)\n\}", s, re.S).group(1)
            self.assertIn("d.p!=='fb'", gov)

    def test_facebook_taslagina_yalniz_techturco_baglantisi_girer(self):
        s = sablon()
        veri = re.search(r"function okxVeri\(c,a,p\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertIn("p==='fb'&&!okxTechturcoMu(c.l)", veri)
        self.assertIn("?'':okxLink(c,a,p)", veri)

    def test_platform_degisince_metin_yenilenir_ve_son_secim_saklanir(self):
        s = sablon()
        pl = re.search(r"function okxPl\(v\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertIn("d.m=null", pl)
        self.assertIn("yaz(okx()?'akis2-okx-son':'akis-sosyal-son',v)", pl)
        self.assertIn("window.confirm", pl)


class OkanFotografTest(unittest.TestCase):
    def test_fotograf_dogrudan_olmazsa_gorsel_servisine_duser_ve_kapatilabilir(self):
        s = sablon()
        al = re.search(r"function okxGorselAl\(u,tur\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertIn("mode:'cors'", al)
        self.assertIn("https://wsrv.nl/?url='+encodeURIComponent(u)", al)
        self.assertIn("a.gorselVekil===false", al)
        self.assertIn("gorselVekil:true", s)
        # ayarlarda açık ve anlaşılır bir onay kutusu
        self.assertIn("ck('gorselVekil'", s)

    def test_fotograf_kopyalama_vaadi_kullanici_hareketini_korur_ve_indirme_var(self):
        s = sablon()
        kop = re.search(r"function okxFotografPanoya\(u,dosya\)\{(.*?)\n\}", s, re.S).group(1)
        # ClipboardItem'a söz verilir: tıklama izni uzun indirmede kaybolmaz
        self.assertIn("new ClipboardItem({'image/png':png})", kop)
        self.assertIn("data-act=\"okxGorInd\"", s)
        self.assertIn("case'okxGorInd':okxGorselIndir(v)", s)

    def test_x_fotograf_ve_metin_ayni_kullanici_hareketinde_hazirlanir(self):
        s = sablon()
        ac = re.search(r"function okxGitFotograf\(\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertIn("!sosyalPaylasim(d.c)", ac)
        self.assertLess(ac.index("okxHata(okxMetin())"), ac.index("okxFotografPanoya"))
        self.assertLess(ac.index("okxFotografPanoya"), ac.index("okxGit()"))

    def test_cihaz_fotografi_dis_servise_gitmez(self):
        s = sablon()
        kop = re.search(r"function okxFotografPanoya\(u,dosya\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertIn("dosya?Promise.resolve(dosya):okxGorselAl", kop)
        self.assertIn("URL.revokeObjectURL(f.url)", s)
        self.assertIn("OKX_FOTOGRAF_SINIR=4", s)


class OkanIngilizceTest(unittest.TestCase):
    def test_ingilizce_sablonlar_ve_etiketler(self):
        s = sablon()
        self.assertIn("var OKE_SABLON={", s)
        # çevrilmemiş başlık yer tutucu kalır: denetim hata verir, gönderilmez
        self.assertIn("[Çevir: {baslik}]", s)
        for parca in ("kaynakBicim:'Source: {kaynaklar}'", "iddiaOn:'Claim: '", "yanit:'Full story: {link}'", "utmIcerik:'okan-xen'"):
            self.assertIn(parca, s)
        self.assertIn("p==='en'?'akis2-okx-en-'", s)
        self.assertIn("['en','X (English)']", s)

    def test_ingilizce_denetim_kurallari(self):
        s = sablon()
        den = re.search(r"function okxDenetle\(m,c,hay,p\)\{(.*?)\n\}", s, re.S).group(1)
        for parca in ("Metinde Türkçe karakter var", "like and (share|retweet)", "claim|reportedly|alleged", "p==='en'?null:t.match(OKX_TUZAK)"):
            self.assertIn(parca, den)

    def test_ingilizce_x_olarak_acilir_facebook_gibi_degil(self):
        s = sablon()
        git = re.search(r"function okxGit\(\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertIn("d.p==='fb'", git)
        self.assertIn("okxKayit(d.id,d.p)", git)
        self.assertIn("translate.google.com/?sl=tr", s)

    def test_ingilizce_haber_zaten_ingilizceyse_cevir_yer_tutucusu_olmaz(self):
        s = sablon()
        self.assertIn("if(p==='en'&&c.dil==='en')sb=sb.replace('[Çevir: {baslik}]','{baslik}')", s)


class OkanOtomatikTaslakTest(unittest.TestCase):
    def test_aday_secimi_kurallari(self):
        s = sablon()
        ad = re.search(r"function okxAdaylar\(\)\{(.*?)\n\}", s, re.S).group(1)
        for parca in ("!gizli[c.id]", "!yabanci(c)", "!log[c.id]", "!atla[c.id]", ">=2", "<86400", "okx(c)", "slice(0,10)"):
            self.assertIn(parca, ad)

    def test_yapay_zeka_ya_da_dis_servis_yok_olgu_katmaz(self):
        s = sablon()
        blok = s[s.index("/* ---------- Otomatik X taslakları"):s.index("$('okxD').addEventListener('change'")]
        for yasak in ("anthropic", "openai", "api.", "fetch("):
            self.assertNotIn(yasak, blok.lower())
        self.assertIn("yapay zekâ kullanılmaz", blok)
        # taslak şablondan gelir, kod metin uydurmaz
        self.assertIn("okxTaslak(c,a,'x')", blok)

    def test_giris_dugmesi_ve_islemler_okx_ile_korunur(self):
        s = sablon()
        self.assertIn("'+(okx()?'<button type=\"button\" class=\"dg\" data-act=\"okxOto\">", s)
        self.assertIn("function okxOto(){if(!okx())return;", s)
        self.assertIn("function okxOAc(id){if(!okx())return;", s)
        self.assertIn("var c=bul(id);if(!c||!okx(c))return;okxOKaydet(c)", s)

    def test_olum_ve_siddet_haberleri_hassas_diye_etiketlenir(self):
        s = sablon()
        self.assertIn("var OKX_HASSAS=['şehit','hayatını kaybet'", s)
        self.assertIn("hassas konu: özenli dil kullan", s)

    def test_taslaklar_x_listesine_yazilir_ve_sinirlidir(self):
        s = sablon()
        kay = re.search(r"function okxOKaydet\(c\)\{(.*?)\n\}", s, re.S).group(1)
        self.assertIn("okxAnahtar('x','taslak')", kay)
        self.assertIn("slice(0,50)", kay)


class ReelsSablonuTest(unittest.TestCase):
    def sab(self):
        return open(os.path.join(KOK, 'araclar', 'reels-sablonu.html'), encoding='utf-8').read()

    def test_uyari_ve_dizinleme_kapali(self):
        s = self.sab()
        self.assertIn('X\'te ödeme uyarısı', s)
        self.assertIn('Orijinal İçerik Ödülleri', s)
        self.assertIn('noindex', s)

    def test_baglanti_parametreleri_ve_indirme_yedegi(self):
        s = self.sab()
        for k in ('"yazi"', '"marka"', '"kicker"', '"tasarim"'):
            self.assertIn('q.get(' + k + ')', s)
        self.assertIn('a.download = ad', s)

    def test_build_siteye_tasir(self):
        b = open(os.path.join(KOK, 'build.py'), encoding='utf-8').read()
        self.assertIn("'reels-sablonu.html'", b)
        self.assertIn("'araclar'", b)


if __name__ == '__main__':
    unittest.main()
