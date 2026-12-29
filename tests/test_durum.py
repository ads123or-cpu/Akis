"""Turlar arası durum: önbellek kaybolunca geçmiş silinmemeli, site/ git'e girmemeli."""
import contextlib, io, json, os, re, subprocess, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock
from tools import durum as D
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Y = open(os.path.join(KOK, '.github', 'workflows', 'refresh.yml'), encoding='utf-8').read()


def icerik(ad, saat): return json.dumps({'generated': '2026-12-29T%02d:00:00+00:00' % saat, 'ad': ad, 'feeds': {}}).encode()


class Durum(unittest.TestCase):
    def setUp(self):
        self.canli = {ad: icerik(ad, 12) for ad in D.DOSYALAR + ['data/surum.json']}; canli = self.canli
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                ham = canli.get(self.path[1:].split('?')[0])
                self.send_response(200 if ham is not None else 404); self.end_headers(); self.wfile.write(ham or b'')
            def log_message(self, *a): pass
        s = HTTPServer(('127.0.0.1', 0), H); threading.Thread(target=s.serve_forever, args=(.02,), daemon=True).start()
        self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        for p in (mock.patch.object(D, 'KOK', t.name), mock.patch.object(D, 'TABAN', 'http://127.0.0.1:%d' % s.server_port), mock.patch.object(D.time, 'sleep'),
                  mock.patch.dict(os.environ, no_proxy='127.0.0.1')): p.start(); self.addCleanup(p.stop)
        c = contextlib.redirect_stdout(io.StringIO()); c.__enter__(); self.addCleanup(c.__exit__, None, None, None)

    def yaz(self, saat, haric=()):
        for ad in D.DOSYALAR:
            if ad in haric: continue
            yol = os.path.join(D.KOK, ad); os.makedirs(os.path.dirname(yol), exist_ok=True)
            with open(yol, 'wb') as f: f.write(icerik(ad, saat))

    def saatler(self): return {json.loads(h)['generated'][11:13] for h in D.eldeki().values()}

    def test_onbellek_guncelse_dokunulmaz(self): self.yaz(13); self.assertEqual(D.yukle(), 'eldeki'); self.assertEqual(self.saatler(), {'13'})
    def test_bos_onbellek_canlidan_dolar(self): self.assertEqual(D.yukle(), 'canli'); self.assertEqual(set(D.eldeki()), set(D.DOSYALAR))
    def test_eski_onbellek_canlidan_yenilenir(self): self.yaz(9); self.assertEqual(D.yukle(), 'canli'); self.assertEqual(self.saatler(), {'12'})
    def test_tek_dosya_eksikse_takim_yenilenir(self): self.yaz(13, ['trend-gecmis.json']); D.yukle(); self.assertEqual(self.saatler(), {'12'})
    def test_canli_yoksa_guncel_onbellek_yeter(self): self.yaz(13); self.canli.clear(); self.assertEqual(D.yukle(), 'eldeki')
    def test_ikisi_de_yoksa_durur(self):
        self.canli.clear()
        with self.assertRaises(RuntimeError): D.yukle()
    def test_yarim_ya_da_bozuk_canli_diske_yazilmaz(self):
        for bozuk in (b'{}', b'<html>', None):
            if bozuk is None: self.canli.pop('trend-gecmis.json')
            else: self.canli['trend-gecmis.json'] = bozuk
            with self.assertRaises(RuntimeError): D.yukle()
            self.assertEqual(D.eldeki(), {})
    def test_bos_gorsel_onbellegi_zinciri_durdurmaz(self):
        self.canli['gorsel.json'] = b'{}'; self.assertEqual(D.yukle(), 'canli'); self.assertEqual(D.yukle(), 'eldeki')
    def test_yanlis_yapi_reddedilir(self):
        for ad, ham in (('feeds.json', b'{}'), ('kisisel/piril/feeds.json', b'{"feeds":[]}'), ('gorsel.json', b'[]'), ('kaynak-durum.json', b'{}')): self.assertFalse(D.saglam(ad, ham), ad)
    def test_komut_cikis_kodu(self):
        def cagir(*ek): return subprocess.run([sys.executable, os.path.join(KOK, 'tools', 'durum.py'), *ek], cwd=D.KOK, capture_output=True, text=True, env=dict(os.environ, AKIS_TABAN=D.TABAN))
        self.canli.pop('gorsel.json'); r = cagir(); self.assertEqual(r.returncode, 1); self.assertIn('DURUM YOK', r.stderr)
        self.assertEqual(cagir('--sifirdan').returncode, 0)


class IsAkisi(unittest.TestCase):
    def test_onbellek_listesi_ayni(self):
        listeler = [re.findall(r'site/(\S+\.json)', b) for b in re.findall(r'path: \|\n((?: {12}site/\S+\n)+)', Y)]
        self.assertEqual(listeler, [D.DOSYALAR, D.DOSYALAR])      # geri yükleme ve kaydetme: liste farklıysa önbellek hiç bulunmaz
    def test_sira(self):
        sira = ['actions/cache/restore', 'python tools/durum.py', 'run: python fetch_feeds.py', 'tests.test_cikti', 'actions/cache/save', 'upload-pages-artifact', 'git rm -r -q --cached site']
        konum = [Y.index(x) for x in sira]; self.assertEqual(konum, sorted(konum))
    def test_site_gitte_degil(self):
        self.assertIn('site/', open(os.path.join(KOK, '.gitignore'), encoding='utf-8').read().split('\n')); self.assertNotIn('git add site', Y)


if __name__ == '__main__': unittest.main()
