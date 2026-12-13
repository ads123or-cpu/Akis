"""Bluesky'ın herkese açık video gönderilerini Videolar çıktısına ekler."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

API = 'https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed'
KAYNAKLAR = (
    ('evrimagaci.org', 'Evrim Ağacı', 'tr', 'tekno'),
    ('ifixit.com', 'iFixit', 'en', 'tekno'),
    ('theverge.com', 'The Verge', 'en', 'tekno'),
    ('adafruit.com', 'Adafruit', 'en', 'tekno'),
    ('uploadvr.com', 'UploadVR', 'en', 'tekno'),
    ('9to5mac.com', '9to5Mac', 'en', 'tekno'),
    ('t24.com.tr', 'T24', 'tr', 'turkiye'),
    ('diken.com.tr', 'Diken', 'tr', 'turkiye'),
    ('birgun.net', 'BirGün', 'tr', 'turkiye'),
    ('apnews.com', 'Associated Press', 'en', 'dunya'),
    ('reuters.com', 'Reuters', 'en', 'dunya'),
    ('france24.com', 'France 24', 'en', 'dunya'),
    ('euronews.com', 'Euronews', 'en', 'dunya'),
)
GUN = 7
KAYNAK_SINIR = 12
POST_URI = re.compile(r'at://(did:[\w:.-]+)/app\.bsky\.feed\.post/([a-z0-9]+)')
ADULT = {'porn', 'sexual', 'nudity', 'graphic-media', 'gore', '!hide', '!no-unauthenticated'}


def bluesky_videolari(gonderiler, kaynak, simdi):
    hesap, ad, dil, tur = kaynak
    videolar = []
    for gonderi in gonderiler:
        if gonderi.get('reason') or gonderi.get('reply'):
            continue
        post = gonderi['post']
        yazar = post['author']
        uri = POST_URI.fullmatch(post['uri'])
        if yazar['handle'] != hesap or not uri or uri[1] != yazar['did']:
            continue
        video = post.get('embed', {})
        if video.get('$type') == 'app.bsky.embed.recordWithMedia#view':
            video = video.get('media', {})
        if video.get('$type') != 'app.bsky.embed.video#view':
            continue
        etiketler = post.get('labels', []) + yazar.get('labels', [])
        if any(e['val'] in ADULT for e in etiketler):
            continue
        kayit = post['record']
        try:
            tarih = datetime.fromisoformat(kayit['createdAt'].replace('Z', '+00:00'))
            if tarih.tzinfo is None:
                continue
            son = int(tarih.timestamp())
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not simdi - GUN * 86400 <= son <= simdi + 300:
            continue
        baslik = ' '.join((kayit.get('text') or video.get('alt') or '').split())
        baslik = re.sub(r'https?://\S+', '', baslik).strip()
        if not baslik:
            continue
        resim = video.get('thumbnail') or ''
        url = urlsplit(resim)
        diller = kayit.get('langs') or [dil]
        videolar.append(dict(
            id='bsky:' + uri[1] + '/' + uri[2], t=baslik,
            l=f'https://bsky.app/profile/{hesap}/post/{uri[2]}',
            i=resim if url.scheme == 'https' and url.netloc == 'cdn.bsky.app' else None,
            kanal=ad, sid='bsky-' + hesap, dil='tr' if 'tr' in diller else diller[0],
            son=son, tur=tur, platform='bluesky',
        ))
    tekil = {v['id']: v for v in videolar}
    return sorted(tekil.values(), key=lambda v: -v['son'])[:KAYNAK_SINIR]


def kaynak_cek(kaynak, simdi):
    sorgu = urlencode(dict(actor=kaynak[0], filter='posts_with_video', limit=30))
    try:
        with urlopen(f'{API}?{sorgu}', timeout=8) as yanit:
            veri = json.load(yanit)
        return bluesky_videolari(veri['feed'], kaynak, simdi), True
    except (OSError, KeyError, AttributeError, ValueError, TypeError) as hata:
        print(f'Bluesky {kaynak[0]}: {hata}')
        return [], False


def main():
    cikti = Path(__file__).resolve().parent / 'site/data/videolar.json'
    veri = json.loads(cikti.read_text(encoding='utf-8'))
    simdi = datetime.now(timezone.utc).timestamp()
    with ThreadPoolExecutor(max_workers=8) as havuz:
        sonuclar = list(havuz.map(lambda kaynak: kaynak_cek(kaynak, simdi), KAYNAKLAR))
    videolar = [v for kayitlar, _ in sonuclar for v in kayitlar]
    onceki = [v for v in veri['videolar'] if v.get('platform') != 'bluesky']
    veri['videolar'] = sorted(onceki + videolar, key=lambda v: -v['son'])
    veri['kanallar'] = sorted({(v['sid'], v['kanal']) for v in veri['videolar']})
    veri['bluesky'] = dict(gun=GUN, toplam=len(KAYNAKLAR), guncel=sum(iyi for _, iyi in sonuclar))
    gecici = cikti.with_suffix('.tmp')
    gecici.write_text(json.dumps(veri, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    gecici.replace(cikti)
    print(f"Bluesky: {veri['bluesky']['guncel']}/{len(KAYNAKLAR)} kaynak, {len(videolar)} video")


if __name__ == '__main__':
    main()
