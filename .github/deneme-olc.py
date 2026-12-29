import json, os, sys
def j(a): return json.load(open('site/' + a))
def ozet():
    g = j('guncelleme-gecmis.json'); t = j('trend-gecmis.json'); f = j('feeds.json')
    return dict(generated=f['generated'], kaynak=len(f['feeds']), haber=sum(len(x['items']) for x in f['feeds'].values()), etag=sum(1 for d in j('kaynak-durum.json').values() if d.get('etag') or d.get('lm')),
                gunc=len(g['ogeler']), surum=len(g['surum']), trend=sum(len(x) for x in t.values()), gorsel=len(j('gorsel.json')))
o = ozet(); print(sys.argv[1], o)
if sys.argv[1] == 'once': json.dump(dict(o, _s=j('guncelleme-gecmis.json')['surum'], _t={g: {k: h.get('ilk') for k, h in x.items()} for g, x in j('trend-gecmis.json').items()}), open('/tmp/once.json', 'w'))
else:
    e = json.load(open('/tmp/once.json')); s = j('guncelleme-gecmis.json')['surum']; t = j('trend-gecmis.json')
    ileri = [k for k, v in e['_s'].items() if k in s and s[k] > v]; kayip = [k for k in e['_s'] if k not in s]
    tg = [(g, k) for g, x in e['_t'].items() for k, v in x.items() if k in t.get(g, {}) and t[g][k].get('ilk') != v]
    d = json.load(open('site/kaynak-durum.json')); print('304 alan kaynak', sum(1 for x in d.values() if x.get('son_kod') == 304))
    print('ilk görülme ileri kayan sürüm', len(ileri), 'kaybolan sürüm', len(kayip), 'ilk anı değişen trend', len(tg))
