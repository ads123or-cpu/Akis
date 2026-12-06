# Akış — renk ve kontrast denetimi (tur 10, 06.12.2026)

Salt okunur. Kaynak dosyalar değiştirilmedi, commit yok. Satır numaraları `index.tpl.html` içindir (`site/index.html` içindeki CSS bununla birebir aynı).

## Kapsam ve yöntem

- **48 kombinasyon** (4 palet: nötr/kâğıt/sis/orman × 6 vurgu: varsayılan "Deniz"(teal, iç adı `gul`)/kehribar/mor/klasik(Mavi)/mercan/yeşil × 2 tema) × **11 görünüm** (#/bugun, #/akis/gundem, #/reels, #/sosyal, #/guncelleme, #/kaynak, #/dunya, #/trend, ayrıntı paneli, Ayarlar, X'te paylaş) × **2 ekran** (390×844 telefon, 1440×1000 masa). Toplam 1056 ölçüm, 229 152 metin düğümü. İstenen alt kümenin (her kombinasyon bugun+akis+reels) üstü: **her kombinasyonda tüm sayfalar ölçüldü**.
- Ortam: yerel `http://127.0.0.1:8765/` (gerçek veri). Headless Chrome bu makinede açılmadı (CDP portu hiç dinlemeye geçmedi, `--remote-debugging-pipe` da yanıt vermedi; chrome-devtools MCP de bağlanamadı). Bu yüzden ölçüm, Claude tarayıcı panelinde sayfa içi sürücüyle yapıldı. Kombinasyonlar `data-tema/palet/vurgu` öznitelikleriyle değiştirildi (ayar betiğinin yaptığının aynısı); localStorage'a yazılmadı.
- Her metin düğümü için: hesaplanmış `color` (üst öğelerin opaklığı dahil), metnin noktasındaki `elementsFromPoint` katman yığını alttan üste bindirildi (yarı saydam renkler, `color-mix`, gradyanların her durağı ayrı ayrı; görsel üstündeki metin için siyah ve beyaz zemin, en kötüsü). WCAG 2.x oranı; büyük metin ≥24px ya da ≥18.66px kalın için eşik 3:1, diğerleri 4.5:1. Sayfa 5 ekran boyu, modal pencereler kendi kaydırma kabı içinde kaydırılarak tarandı.
- Ek ölçümler: form öğesi sınırı (kenar/iç gölge/zemin, ≥3:1), odak halkası (`:focus-visible` kuralları `.__fv` sınıfına kopyalanıp uygulandı; klavye kipi CDP'siz kurulamadığından), placeholder (`::placeholder`), seçili/aktif durum (seçili olmayan kardeşe göre zemin/metin farkı ve renk dışı ipucu), küçük renkli noktalar (≥3:1), koyu temada büyük açık yüzeyler, token düzeyinde vurgu/anlamsal renk çakışması (OKLab ΔE), kategori renklerinin Machado 2009 renk körlüğü benzetimi.
- Araçlar: `inceleme-raporlari/tur10/arac/` (bkz. son bölüm). Ekran görüntüleri panelde alındı ve incelendi (diske yazılmadı; CDP olmadığı için `renk-olc.mjs --ekran` bu oturumda çalıştırılamadı).

## Sonuç özeti

| Ölçüt | Sonuç |
|---|---|
| Normal/büyük metin kontrastı | **5 ihlal**, hepsi tek seçici: masaüstü #/sosyal kenar çubuğu "TechTurco" (`.kr-s-a.tt`), açık tema + klasik/kehribar vurgu, 4.31–4.48. 39 kombinasyonda ihlal yok. |
| Sınırda (4.50–4.85) | Açık tema + **klasik (Mavi)** vurguda vurgu-tonlu her zemin (`--vr-z` çipler, alt çubuk, `.et.vr` rozetler, seçili `.tg/.cip`): 4.57–4.70, 7 kombinasyon, ~1600 düğüm. `--ik2` küçük sayılar (`.seg small`, `.dil-k i`) 4.69–4.89. |
| Odak halkası (genel `:focus-visible`) | Geçti, 48 kombinasyonun hepsinde en düşük 4.40 (sis+klasik, `.seg` üstünde). **Menü öğeleri hariç** (aşağıda K7, ihlal). |
| Form sınırı | Geçti, en düşük 3.02 (`select.sec`, açık nötr, `--czg` / `--bg`): sınırda. |
| Placeholder | Geçti, en düşük 5.34. |
| Devre dışı metin | Ölçülen görünümlerde görünür devre dışı metin yok (WCAG'de muaf). |
| Renkli noktalar | **Ayarlar'daki vurgu örnek noktaları koyu temada 1.58–2.63** (24 koyu kombinasyonun hepsi). Kategori noktaları kontrastı geçiyor (≥4.47) ama birbirinden ayrışmıyor (K5). |
| Koyu tema parlaması | Dolgu düğmeleri (`.dg.ana-d`: "Haberi aç", "Fotoğrafı kopyala ve X'te aç") koyu temada parlak pastel blok: göreli parlaklık 0.37–0.60 (24 koyu kombinasyon). |
| Yalnız renkle ayrılan durum | Kesin ihlal yok: `.okx-t` (X/Facebook seçici) ve `.dil-k.on` seçili hâlde 2px vurgu halkası da alıyor. Ama vurgu = anlamsal renk çakışması (K4) ve kategori noktaları (K5) renk körlüğünde bilgi kaybettiriyor. |
| Bağlantı / visited | `a{color:inherit}`; `:visited` kuralı yok, okunmuşluk `.ok .sat-t` ile (`--ik2`, 500) veriliyor: okunmamış/okunmuş başlık farkı 2.07–2.89 + kalınlık farkı. İhlal değil, ama koyu temada okundu ayrımı zayıf. |

## İhlal tablosu

| # | Kombinasyon | Sayfa / ekran | Seçici | Ön / arka | Oran (eşik) | dosya:satır |
|---|---|---|---|---|---|---|
| 1 | açık/sis/klasik | #/sosyal masa | `a.kr-s-a.tt > span.kr-ad` ("TechTurco") | #2a5fd8 / #d4e2fb | **4.31** (4.5) | index.tpl.html:464 (`.kr-s-a.tt{color:var(--vr);background:color-mix(... 10%...)}`), :465 (aktif %17), token :26 |
| 2 | açık/kagit/klasik | #/sosyal masa | aynı | #2a5fd8 / #d9e2f3 | **4.33** | :464, :26 |
| 3 | açık/orman/klasik | #/sosyal masa | aynı | #2a5fd8 / #d6e3f6 | **4.34** | :464, :26 |
| 4 | açık/notr/klasik | #/sosyal masa | aynı | #2a5fd8 / #d9e5fb | **4.44** | :464, :26 |
| 5 | açık/kagit/kehribar | #/sosyal masa | aynı | #a34a04 / #f1dcce | **4.48** | :464, :26 |
| 6 | 24 koyu kombinasyon | Ayarlar (tel+masa) | `button.tg > i.an` (vurgu örnek noktası) | ör. #236943 / #1b2b22 | **2.24** (3, nokta) | :2294 (`style="background:'+v[2]+'"`, sabit açık-tema hex) |
| 7 | 24 koyu kombinasyon | Ayarlar | `button.tg.on > i.an` (seçili vurgu noktası) | ör. #0a625e / #283f31 | **1.58** (3) | :2294 |
| 8 | 48 kombinasyon (kodla doğrulandı; menü ölçüm anında kapalıydı) | kart "…" menüsü, Daha menüsü | `.menu :focus-visible` | odak = yalnız zemin #f4f5f8 / #ffffff | **1.09–1.26** (3, odak göstergesi) | :443 (`background:var(--yuz2);outline:0`) |
| 9 | 24 koyu kombinasyon | ayrıntı, X'te paylaş | `.dg.ana-d` dolgu | #4fd3c6 vb. (L 0.37–0.60) | sayısal ihlal değil, parlama | :166, :772 |

Ham listeler: `arac/sonuc/ozet.json` (ihlal + sınırda + kombinasyon başına en düşük), `arac/sonuc/analiz-cikti.txt`.

## Kök nedenler ve tam düzeltme önerileri

Oranlar `arac/oneri*.py` ile hesaplandı; "her yüzey" = 4 paletin `--bg/--yuz/--yuz2/--yuz3` değerleri + o vurgunun %13 (`--vr-z`) ve %17 (kenar çubuğu aktif) tonlu zeminleri.

### K1. Klasik ve kehribar vurgu, kendi tonlu zemininde eşiğin altına iniyor (ihlal 1–5, sınırda ~1600 düğüm)
Neden: `--vr` metni, yine `--vr`'den karıştırılan %10–17'lik zeminde duruyor (`.kr-s-a.tt` :464–465, `--vr-z` :22). Açık klasik #2a5fd8 ve kehribar #a34a04 ile koyu klasik #7aa2ff ve mor #a69cff, %17 zeminde 4.32–4.69'a iniyor.
Düzeltme (index.tpl.html:26), tonu koruyarak yalnız açıklık kaydırıldı:
- `:root[data-vurgu=klasik]{--vr-a:#2256ce;--vr-k:#81a9ff}`: açıkta en kötü 4.32 → **4.81**, koyuda 4.53 → **4.80**. Dolgu düğmesi metni 6.38 / 7.33.
- `:root[data-vurgu=kehribar]{--vr-a:#9d4500;...}` (`--vr-k` aynı kalır): 4.50 → **4.81**.
- `:root[data-vurgu=mor]{...;--vr-k:#a99fff}` (`--vr-a` aynı kalır): koyu 4.69 → **4.80**.
- Mercan açık #a53d34 en kötü 4.76: geçiyor (K4'teki değişiklik yapılırsa zaten değişir).
- Bunun yerine ya da buna ek olarak, kenar çubuğunda zemin karışımını %10/%17'den %8/%12'ye indirmek de olur (:464–467). Etkin aktiflik ipucu zaten 3px sol çizgi (`border-left-color:var(--vr)`).

### K2. Ayarlar'daki vurgu örnek noktaları koyu temada görünmüyor (ihlal 6–7)
Neden: :2294 noktaya `background:<açık tema hex>` yazıyor. Koyu temada bu koyu renkler koyu düğme zemininde kayboluyor (1.58–2.63). Ekran görüntüsünde "Deniz" noktası neredeyse görünmüyor.
Düzeltme: dizideki her öğeye koyu değeri ekleyip `style="background:light-dark('+v[2]+','+v[3]+')"` yazmak. Değerler :22/:26/:579/:580 ile aynı: Deniz `light-dark(#0a625e,#4fd3c6)`, Kehribar `(#a34a04,#f5a524)`, Mor `(#5546d6,#a69cff)`, Mavi `(#2a5fd8,#7aa2ff)`, Mercan `(#a53d34,#ff9c8a)`, Yeşil `(#236943,#8cdda3)`. Koyu temada en kötü değer (`--yuz` ve seçili `--vr-z`) **4.85** (Mavi), diğerleri 5.04–7.03. K1 ve K4 değişirse buradaki değerler de aynı şekilde güncellenmeli. En iyisi noktaya `data-v` ile kendi `data-vurgu` kapsamını verip `var(--vr)` kullanmak, böylece değerler iki yerde tutulmaz.
Aynı satırın bir üstündeki paletler (:2293) örnekte **vurgu olmayan** bir üçüncü renk gösteriyor (Kâğıt #9c4330, Sis #166390, Orman #326a4c). Palet seçilince vurgu değişmiyor, bu yüzden örnek kullanıcıyı yanıltıyor ("seçtim ama turuncu gelmedi"). `--p3` yerine o anki `var(--vr)` kullanılmalı.

### K3. Koyu temada dolgu düğmeleri parlıyor (madde 9; "yapay/şeker" görünüm)
Neden: `.dg.ana-d{background:var(--vr)}` (:166, :772). Koyu temada `--vr` = `--vr-k`, yani açık pastel (göreli parlaklık 0.37–0.60). Koyu zeminde en parlak yüzey bu oluyor; ayrıntı panelinde ve X penceresinde göz oraya çekiliyor.
Düzeltme: yeni token ekle: `--vr-d:light-dark(var(--vr-a),<koyu dolgu>)`, kural `.dg.ana-d{background:var(--vr-d);color:#fff}`. Açık temada `--vr-y` zaten #fff. Koyu dolgu değerleri, `--vr-k` tonu korunup karartıldı:
| vurgu | koyu dolgu | beyaz metin | parlaklık (eski → yeni) | `--yuz`'dan ayrışma (en kötü palet) |
|---|---|---|---|---|
| Deniz | `#008479` | 4.61 | 0.52 → 0.18 | 3.22 |
| Kehribar | `#aa6500` | 4.61 | 0.46 → 0.18 | 3.22 |
| Mor | `#746abf` | 4.63 | 0.39 → 0.18 | 3.21 |
| Mavi | `#5072c3` | 4.64 | 0.37 → 0.18 | 3.20 |
| Mercan | `#b15d4e` | 4.62 | 0.47 → 0.18 | 3.21 |
| Yeşil | `#3a8353` | 4.62 | 0.60 → 0.18 | 3.21 |
(Tek bir `color-mix(var(--vr-k) N%, var(--yuz))` formülü işe yaramıyor: %72'de mor ve mavide koyu metin 3.97'ye düşüyor, %82'de parlaklık yine 0.41.)

### K4. Vurgu rengi anlamsal renklerle karışıyor (renk körlüğü + "her şey aynı renk")
Neden: Mercan ≈ `--sc` (hata/"haber yok") ΔE açık 4.2 / koyu 2.6. Yeşil ≈ `--ye` (başarı/canlı) ΔE 1.1 / 3.9. Kehribar ≈ `--sa`/`--sc` ΔE 7.0–8.1. Varsayılan Deniz ≈ `--ye` ΔE 5.7–6.6. Kenar çubuğunda "TechTurco" (`--vr`) ile "Okan Gündem" (`--sc`, :466) mercan ve kehribarda aynı kırmızı-turuncu tonlu kutuya dönüşüyor. Bunu kâğıt+mercan koyu ve kâğıt+kehribar açık ekran görüntülerinde gördüm.
Düzeltme (:579–580):
- Mercan → "Ahududu": `:root[data-vurgu=mercan]{--vr-a:#963f7d;--vr-k:#ef9bd3}`. Anlamsal renklerden en az ΔE 13.8 / 11.1. Her yüzeyde en kötü kontrast 4.79 / 5.33. Etiketi (:2294) "Ahududu" yapılabilir.
- Yeşil: ton ±40° içinde `--ye`'den yeterince ayrışan güzel bir yeşil yok (en iyisi zeytin `#586017` / `#b9d47f`, ΔE yalnız 7.5 / 8.6). Önerim: **Yeşil seçeneğini kaldırmak** ya da zeytine çevirmek. Kalacaksa `--ye` hiçbir yerde tek başına (yalnız nokta) bilgi taşımamalı.
- "Okan Gündem" kenar çubuğu öğesi (:466–467) `--sc` yerine vurgudan bağımsız sabit bir kimlik rengi almalı, ör. `--a-siyaset` (`light-dark(#be123c,#ff7d95)`). Hata kırmızısı kimlik rengi olarak kullanılmamalı.

### K5. Kategori renkleri (13 ton) birbirinden ayrışmıyor
Neden: `--a-*` (:24). Normal görüşte bile karışan çiftler: adana/ekonomi ΔE 4.3, spor/siber 4.5, gündem/adana 5.3, tekno/bilim 5.3, siyaset/eğlence 5.9, bilim/oto 6.0, ekonomi/savunma 6.5. Döteranopide gündem/adana 2.5, adana/ekonomi 0.7, siber/savunma 2.1. Kenar çubuğu ve alan sekmelerinde Gündem ile Adana noktaları ekranda ayırt edilemiyor; 13 renk göz yoruyor. Etiket hep yazılı olduğundan WCAG ihlali değil, ama renk bilgi taşımıyor, yalnız gürültü ekliyor.
Düzeltme: kenar çubuğundaki 4 grup için tek ton. GÜNDEM (gündem, siyaset, adana) = `light-dark(#b53c0a,#fb8a4c)`. TEKNOLOJİ (tekno, yz, siber, oyun) = `light-dark(#0369a1,#4cb3e8)`. EKONOMİ & SAVUNMA = `light-dark(#6d28d9,#ac8cff)`. SPOR, BİLİM & YAŞAM = `light-dark(#13703a,#4cc978)`. En zayıf çift skoru (normal / döteranopi / protanopi en kötüsü) açıkta 0.8 → **9.5**, koyuda 1.1 → **6.3**. Hepsi mevcut değer, kontrastları zaten ölçüldü (≥4.47). Uygulama :24'te 13 token'ı 4 değere eşlemek; `an()` (:1023) değişmez. (Algoritmik olarak 13 ayrı ton arandı, sonuç mor/pembe yığılması oldu; önermiyorum.)

### K6. Koyu temada segment seçili hâli ters (Önemli/En yeni, saat, görünüm)
Neden: `.seg` izi `--yuz3`, seçili düğme `--yuz` (:777, :780). Koyu temada seçili düğme izden **daha koyu** (L 0.011 ve 0.029). Ekranda seçili seçenek "çukur" görünüyor. Vurgu rengi ve halka sayesinde ihlal yok, ama doğal değil.
Düzeltme: koyu tema için `@media` yerine `light-dark` ile: `.seg{background:light-dark(var(--yuz3),var(--bg))}` ve `.seg button.on{background:light-dark(var(--yuz),var(--yuz2))}`. Seçili düğme izden açık olur (zemin farkı 1.26–1.37). Vurgu metni en kötü **4.95** (orman), diğer metin `--ik` iz üstünde ≥8.26.

### K7. Menü odak göstergesi yalnız zemin değişimi (ihlal 8)
Neden: :443 `.menu :focus-visible{background:var(--yuz2);outline:0}`. `--yuz2`/`--yuz` oranı 1.09–1.26; klavyeyle menüde nerede olunduğu görünmüyor.
Düzeltme: `.menu :focus-visible{background:var(--yuz2);outline:2px solid var(--vr);outline-offset:-2px}`. `--yuz2` üstünde en kötü **4.34** (kâğıt açık), diğerleri 4.59–6.18. Benzer biçimde arama kutusu `.ara-u input{outline:0}` (:379) odakta yalnız imleç gösteriyor: kabın alt çizgisine `.ara-u:focus-within{border-bottom-color:var(--vr)}` eklenebilir.

### K8. Form sınırı `--czg` sınırda (3.02)
Neden: :19 açık nötr `#828a98`, `--bg` #edeff3 üstünde 3.02 (select'ler akış çubuğunda doğrudan `--bg` üstünde).
Düzeltme: açık değeri `#767e8c` → bg **3.55**, yuz 4.09, yuz2 3.75 (koyu değer değişmez). Paletlerde `--czg` `--ik2`'den türetildiği için (≥3.22) değişiklik gerekmiyor.

### K9. "Bizde yok / haber yok" kırmızı rozetler (yorgunluk, yanlış anlam)
Neden: Trend listesi ve "Aranıyor, haberi az" kutusunda fırsat bilgisi `.et.sc` (hata kırmızısı) ile veriliyor (:828, :1669 civarı). Üst üste 6–8 kırmızı rozet sayfayı alarm gibi gösteriyor. Mercan/kehribar vurguyla da karışıyor (K4).
Düzeltme: `et.sc` yerine `et.sa` (kehribar/uyarı). Oran açık 6.56, koyu 8.50 (şimdiki `sc` 5.74 / 6.97). İsteğe bağlı olarak dolgu yerine yalnız çerçeve.

### K10. Koyu temada metin parlaması ve paletlerin koyu hâllerinin birbirine benzemesi (öznel)
- `--yaz` koyu `#eceef2` / `--bg` #0b0d11 = 16.7:1. Uzun liste okurken parlama yapıyor. Öneri: `#e3e6ec` → bg 15.55, yuz 13.81, yuz3 10.6. Paletlerde `--yaz` koyu değerleri (#fbede0, #eef7ff, #f0f8ed) de aynı oranda kısılabilir.
- Koyu paletler (kâğıt #1c1816, sis #101b27, orman #122019) ekran görüntüsünde nötrden zor ayrılıyor, yalnız seçili öğelerin tonu değişiyor. Bu bir ihlal değil, bir tasarım kararı: palet farkı isteniyorsa koyu `--yuz`/`--yuz2` tonları biraz daha doymuş olabilir.
- Reels kartlarındaki 12–13px gri "Ayrıntı" paragrafları (`--ik2`) kontrastı geçiyor (≥5.3), ama yoğunluk yüzünden yorucu. Satır aralığı ya da boyut ayarı tipografi işidir, renk değişikliği önermiyorum.

### Bilgi: geçen / zayıf ama ihlal olmayanlar
- `.okx-t .dg[aria-selected=true]` (:402) ve `.dil-k.on` (:298): seçili hâlde 2px `--vr` halkası var (renk dışı ipucu olarak kalınlık). Halka ≥3:1. Seçili olmayan sekme 1px `--cz` ile ayrılıyor. Kabul edilebilir.
- Okundu/okunmamış başlık (`.ok .sat-t`, :111, :792): renk farkı 2.07–2.89 + kalınlık 500/600. Koyu temada fark zayıf (orman 2.07). İsteğe bağlı: okunmuşta kalınlığı 400'e indirmek.
- `button > small.num` / `.seg small` (`--ik2`, :781) en düşük 4.80 (sis açık), `.dil-k.on i` 4.69 (kâğıt koyu, yeşil vurgu). Sınırda ama geçiyor.

## Uygulama sırası (öneri)
1. K2 + K7 (gerçek ihlaller, tek satırlık değişiklikler).
2. K1 (vurgu hex'leri, :26) ve K3 (`--vr-d`, :22/:166/:772).
3. K4 + K9 (vurgu/anlamsal ayrımı; Okan'ın kararı: Mercan→Ahududu, Yeşil kalsın mı).
4. K5, K6, K8, K10 (görsel sakinleştirme).
Her adımdan sonra `arac/` betikleri yeniden çalıştırılmalı (aşağıda).

## Araçlar (tekrar çalıştırma)
`inceleme-raporlari/tur10/arac/`:
- `olcum-sayfa.js`: sayfa içi ölçücü (`__RO.hazirla/olc/odakOlc/tokenlar`).
- `surucu-sayfa.js`: tarayıcı içi sürücü (11 görünüm × 48 kombinasyon). `toplayici.py` (127.0.0.1:8799) betikleri sunar ve sonucu `sonuc/<ekran>.json`'a yazar. Kullanım: `python3 toplayici.py &`, sonra Akış sekmesinin konsolunda `eval(await (await fetch('http://127.0.0.1:8799/surucu-sayfa.js')).text()); __SURUCU.basla('tel390')`. Ekranı 1440 yapıp `basla('masa1440')` ile tekrarla. Bu oturumdaki ölçüm bu yolla yapıldı.
- `renk-olc.mjs`: aynı işin CDP sürümü (`node renk-olc.mjs [--hizli] [--ekran]`). Bu makinede headless Chrome açılmadığı için **bu oturumda çalıştırılamadı, doğrulanmadı**.
- `analiz.py`: `sonuc/*.json` dosyalarından `sonuc/ozet.json` ve özet çıktısı üretir.
- `oneri.py`, `oneri_ara.py`, `oneri_seg.py`, `oneri_son.py`, `oneri_ton.py`, `oneri_kategori.py`: token düzeyi hesaplar ve bu rapordaki öneri değerlerinin oranları (tarayıcısız; değerleri `index.tpl.html`'den okur).
