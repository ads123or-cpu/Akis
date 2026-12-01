import json, os, shutil
j=json.load(open('site/feeds.json',encoding='utf-8'))
# Gomulu kopya (sayfa ve panel ayni listeyi okur). Teknoloji ve genel ayri kotada:
# tek kotada genel haber hacmi teknolojiyi 30 habere dusuruyordu.
TEKNO = {'tech', 'samsung', 'ios', 'mac', 'mobil', 'win', 'auto'}
KOTA = 400
PANEL_ALAN = {'l', 'd', 't', 's', 'i', 'p', 'c', 'n'}
# Cince gibi kucuk dillerin haberleri teknoloji kotasinda yeni Turkce/Ingilizce haberin altinda kalip
# hic girmiyordu; kendi kotalari var.
KOTA_YABANCI = 240       # Turkce/Ingilizce disi toplam
KOTA_DIL = 24            # dil basina: cok kaynakli Cince digerlerini bogmasin
tum = []
for k, f in j['feeds'].items():
    for it in f.get('items', []):
        tum.append((it.get('d') or '', k, it))
tum.sort(key=lambda x: x[0], reverse=True)
secili = {}
say = {True: 0, False: 0}
yabanci = 0
dil_say = {}
for _, k, it in tum:
    dl = j['feeds'][k].get('lang')
    if dl not in ('tr', 'en'):
        if yabanci >= KOTA_YABANCI or dil_say.get(dl, 0) >= KOTA_DIL: continue
        yabanci += 1; dil_say[dl] = dil_say.get(dl, 0) + 1
    else:
        tek = (it.get('c') or j['feeds'][k]['cat']) in TEKNO
        if say[tek] >= KOTA: continue
        say[tek] += 1
    # Panel sozlesmesi: haber kaydinda yalniz bu alanlar (Google Trends'in 'tr' ve 'hn' alanlari panele gitmez)
    it = {a: b for a, b in it.items() if a in PANEL_ALAN and not (a == 'n' and k.startswith('trends-'))}   # trend hacmi 'n' (HN puani) sanilmasin
    secili.setdefault(k, {**{a: b for a, b in j['feeds'][k].items() if a != 'items'}, 'items': []})['items'].append(it)
snap={'generated':j['generated'],'saglik':j.get('saglik',{}),'feeds':secili}
s=json.dumps(snap,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
t=open('index.tpl.html',encoding='utf-8').read()
open('site/index.html','w',encoding='utf-8').write(t.replace('/*SNAP*/',s))
print(len(t),len(s), sum(len(v['items']) for v in secili.values()), 'haber')
# Okan'a ozel araclar (araclar/ -> site/): Reels sablonu. Akis'tan yalniz gizli "Okan modu"nda baglanir; arama motorlarina kapali (noindex).
for ad in ('reels-sablonu.html', 'fitplan.html', 'arkaplan-sil.html'):
    kaynak = os.path.join('araclar', ad)
    if os.path.exists(kaynak): shutil.copyfile(kaynak, os.path.join('site', ad))
