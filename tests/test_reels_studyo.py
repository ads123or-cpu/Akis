"""Reels Stüdyosu: sayfaya dokunmayan işlevler (SAF bloğu) ve güvenlik/yükleme kuralları."""
import io
import json
import re
import shutil
import subprocess
import unittest
import zipfile
from pathlib import Path

SAYFA = (Path(__file__).resolve().parent.parent / "araclar" / "reels-sablonu.html").read_text(encoding="utf-8")
SAF = SAYFA[SAYFA.index("/* SAF:BASLA"):SAYFA.index("/* SAF:BITIS */")]


@unittest.skipUnless(shutil.which("node"), "node kurulu değil")
class SafIslevTest(unittest.TestCase):
    def js(self, ifade, ham=False):
        yaz = "process.stdout.write(Buffer.concat((%s).map(function(p){return Buffer.from(p)})))" if ham else "process.stdout.write(JSON.stringify(%s))"
        s = subprocess.run(["node", "-"], input=(SAF + "\n" + yaz % ifade).encode(), capture_output=True, timeout=60)
        self.assertEqual(s.returncode, 0, s.stderr.decode())
        return s.stdout if ham else json.loads(s.stdout)

    def rakam(self, metin):
        r = self.js("SAF.rakamBul(%s)" % json.dumps(metin))
        return r and (r["rakam"], r["etiket"])

    def test_rakam_bolunmez_ve_uydurulmaz(self):
        self.assertEqual(self.rakam("net 36 bin 521 lira olarak"), ("36.521 lira", ""))
        self.assertEqual(self.rakam("motorin 4 bin 475 TL oldu"), ("4.475 TL", ""))
        self.assertEqual(self.rakam("39,5 milyar metreküp"), ("39,5 milyar", "metreküp"))
        for metin in ("iPhone 18 tanıtıldı", "15 Ocak'ta başlıyor", "1999-2008 sigortalılar", "sayı yok"):
            self.assertIsNone(self.rakam(metin), metin)

    def test_haber_onerisi_yalniz_haberdeki_sozcukler(self):
        haber = {"t": "Asgari ücret belli oldu: Net 36 bin 521 lira | Örnek Site", "l": "javascript:alert(1)",
                 "i": "http://ornek.test/a.jpg", "alanlar": ["ekonomi"], "kaynaklar": ["TRT Haber Gündem"], "kanit": "iddia", "og": []}
        o = self.js("SAF.haberOnerisi(%s)" % json.dumps(haber))
        kaynak = haber["t"].lower()
        for t in [o["yazi"], *o["kisa"]]:
            self.assertIn(t.lower(), kaynak)
        self.assertEqual(o["rakam"]["rakam"], "36.521 lira")
        self.assertEqual((o["etiket"], o["kaynak"]), ("İddia", "Kaynak: TRT Haber"))
        self.assertEqual((o["link"], o["gorsel"]), ("", ""), "http(s) olmayan bağlantı ve güvensiz görsel alınmaz")

    def test_net_kare_bulanigin_onunde(self):
        r = self.js("""(function(){var w=32,h=32,k=new Float32Array(w*h),b;
          for(var i=0;i<k.length;i++){k[i]=((i%w>>2)+((i/w|0)>>2))%2?190:50}
          b=SAF.kutu(k,w,h,3);
          var P=SAF.karePuanla([k,b,k,b].map(function(g,i){return Object.assign({t:i},SAF.kareOlc(g,w,h))}));
          return {p:P.map(function(x){return x.puan}),s:SAF.kareSec(P,2,1.5).map(function(x){return x.t})}})()""")
        self.assertGreater(min(r["p"][0], r["p"][2]), max(r["p"][1], r["p"][3]))
        self.assertEqual(r["s"], [0, 2])

    def test_derinlik_uygun_olmayani_reddeder(self):
        iyi = {"alan": 0.35, "tepe": 0.3, "ustDolu": 0, "tek": 1, "kenar": 6}
        self.assertEqual(self.js("SAF.derinlikKarar(%s)" % json.dumps(iyi)), "")
        for kotu in ({"alan": 0.01}, {"tepe": 0}, {"ustDolu": 0.2}, {"alan": 0.8}, {"tek": 0.5}, {"kenar": 40}):
            self.assertTrue(self.js("SAF.derinlikKarar(%s)" % json.dumps({**iyi, **kotu})), kotu)
        self.assertEqual(self.js("SAF.derinlikKarar(%s)" % json.dumps({**iyi, "tepe": 0.05})), "", "baş yukarıda ama kesik değilse görüntü aşağı alınır")

    def test_derinlik_kaydirma_siniri(self):
        # saç tepesi karenin %36'sını (691 px), çene yazı alanının altını (1570 px) geçmez; sınırdaysa hiç kaymaz
        self.assertEqual(self.js("[[.05,.4],[.2,.6],[.05,.75],[.4,.7],[.2,.9]].map(function(x){return SAF.kaydirSiniri(x[0],x[1],1920,1570)})"), [595, 307, 130, 0, 0])

    def test_derinlik_harf_ortme_siniri_korunur(self):
        self.assertIn("toplam < 0.03 || toplam > 0.2 || enK > 0.34", SAYFA)

    def test_hareket_belirlenimci_ve_sicramasiz(self):
        r = self.js("""(function(){var a=[];for(var i=0;i<SAF.kareSayisi(3,60);i++){a.push(SAF.acilma(i/60,3,0,'tam'))}return a})()""")
        self.assertEqual(len(r), 180)
        g = [x["g"] for x in r]
        self.assertEqual(g, sorted(g))
        self.assertLessEqual(max(g), 1)
        self.assertEqual((r[90]["g"], r[90]["c"]), (1, 0))
        self.assertAlmostEqual(r[-1]["c"], 1)

    def test_sayac_yazilan_rakamda_biter(self):
        self.assertEqual(self.js("[0,1].map(function(o){return SAF.sayiYaz(SAF.sayiCoz('36.521 lira'),o)})"), ["0 lira", "36.521 lira"])
        self.assertIsNone(self.js("SAF.sayiCoz('1999-2008')"))
        self.assertIsNone(self.js("SAF.oranlar('10 TL','5 kişi')"), "farklı birimler çubukla karşılaştırılmaz")

    def test_zip_acilir(self):
        ham = self.js("SAF.zipYap([{ad:'şerit/0000.png',veri:new Uint8Array([1,2,3])},{ad:'b.txt',veri:new Uint8Array(0)}])", ham=True)
        with zipfile.ZipFile(io.BytesIO(ham)) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist(), ["şerit/0000.png", "b.txt"])
            self.assertEqual(z.read("şerit/0000.png"), b"\x01\x02\x03")


class SayfaKuralTest(unittest.TestCase):
    def test_metin_html_olarak_yazilmaz(self):
        for yasak in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(yasak, SAYFA)

    def test_kitapliklar_sabit_surumlu(self):
        adresler = re.findall(r"https://cdn\.jsdelivr\.net/[^\"'\s)]+", SAYFA)
        self.assertTrue(adresler)
        for a in adresler:
            self.assertRegex(a, r"@\d+\.\d+\.\d+")
        self.assertNotIn("/latest/", SAYFA)

    def test_acilista_kitaplik_yuklenmez(self):
        for etiket in re.findall(r"<script\b[^>]*>", SAYFA):
            self.assertNotIn("src=", etiket)


if __name__ == "__main__":
    unittest.main()
