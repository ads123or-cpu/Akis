import unittest
from datetime import datetime

from sosyal_video import bluesky_videolari


class SosyalVideo(unittest.TestCase):
    kaynak = ('example.com', 'Example', 'en', 'tekno')
    simdi = datetime.fromisoformat('2026-12-13T12:00:00+00:00').timestamp()

    def gonderi(self, tip='app.bsky.embed.video#view', tarih='2026-12-13T09:00:00Z'):
        return {'post': {
            'uri': 'at://did:plc:example/app.bsky.feed.post/clip1',
            'author': {'handle': 'example.com', 'did': 'did:plc:example'},
            'record': {'text': 'Telefon demosu https://example.com', 'createdAt': tarih, 'langs': ['tr']},
            'embed': {'$type': tip, 'thumbnail': 'https://cdn.bsky.app/img/feed_thumbnail/example'},
        }}

    def test_dogrudan_video_tekil_kaynak_baglantisi(self):
        gonderi = self.gonderi()
        [video] = bluesky_videolari([gonderi, gonderi], self.kaynak, self.simdi)
        self.assertEqual(video['l'], 'https://bsky.app/profile/example.com/post/clip1')
        self.assertEqual(video['t'], 'Telefon demosu')
        self.assertEqual((video['dil'], video['platform'], video['tur']), ('tr', 'bluesky', 'tekno'))

    def test_harici_eski_ve_yeniden_paylasilan_gonderiler_disarida(self):
        tekrar = dict(self.gonderi(), reason={'$type': 'app.bsky.feed.defs#reasonRepost'})
        eski = self.gonderi(tarih='2026-12-05T13:00:00Z')
        harici = self.gonderi(tip='app.bsky.embed.external#view')
        sakli = self.gonderi()
        sakli['post']['author']['labels'] = [{'val': '!no-unauthenticated'}]
        self.assertEqual(bluesky_videolari([tekrar, eski, harici, sakli], self.kaynak, self.simdi), [])
