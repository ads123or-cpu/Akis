# Okuma seçenekleri denetimi ve "Yoğun / Sakin" tasarımı (tur10)

Salt okunur denetim. Dosya değiştirilmedi, commit yok. Tarih: 06.12.2026.
Kaynak: `index.tpl.html` (çalışma ağacı, başka ajanın kaydedilmemiş değişiklikleriyle birlikte; satır numaraları bu hâle göre).
Ölçüm: yerel site `http://127.0.0.1:8765/` (gerçek veri), headless Chrome + CDP, 390x844 (dpr 2, mobil) ve 1440x1000.
Betikler ve ekran görüntüleri (proje dışında, geçici):
`/private/tmp/claude-501/s/682081816491/scratchpad/okuma-olc/` (`olc.mjs` ölçüm, `proto.mjs` taslak CSS enjeksiyonu, `taslak.css`, `ekran/*.png`, `ekran/olcum.json`).

---

## 1. Kısa sonuç

- Bugün 4 düzen var (`ayar.gorunum`: akis / basliklar "Kompakt" / kartlar "Izgara" / okuma "Okuma") ve 2 görsel anahtarı (`gorsel`, `mobGorsel`). Yazı boyu, satır aralığı, okuma genişliği, özet, rozet, gruplama, okundu soluklaştırma, hareket ve yazı tipi için **hiç ayar yok**.
- "Kompakt" gerçekten yoğun değil: masaüstünde başlık + alt satır (51 px), telefonda 92 px satır; Akış'a göre telefonda yalnız +1 haber (6 yerine 7) gösteriyor.
- "Okuma" masaüstünde satırı çok uzun bırakıyor: başlık 1010 px tek satır (Georgia 24 px), özet 726 px ≈ 85-95 karakter/satır. Hedef 60-70.
- Taslak CSS ile (dosyaya yazmadan, sayfaya enjekte ederek) ölçüldü:
  - **Yoğun:** 1440'ta ekranda tam görünen haber 14 → **25**; 390'da 6 → **11**. Dokunma hedefi 44 px korunuyor.
  - **Sakin:** tek sütun 655 px içerik, başlık 22 px, özet 17 px/1.65, rozet/renk yok. (Sütunu 600 px'e indirme önerisi aşağıda.)
- Önerilen tüm yeni alanlar `akis2-ayar` içine eklenir; mevcut anahtar ve değerler (`gorunum:'basliklar'|'okuma'`, `yogun`, `gorsel`, `mobGorsel`) aynen kalır. Alan tanımsızken görünüm bugünküyle birebir aynı kalır.

---

## 2. Mevcut okuma ayarları (envanter)

| Ayar | Anahtar | Nerede | Etkisi | Sorun |
|---|---|---|---|---|
| Haber düzeni | `ayar.gorunum` | `index.tpl.html:1042` (GORUNUM), `:1487-1496` (temaUygula: `body.g-*`), menü `:2124-2131`, Ayarlar `:2295` | Yalnız `.liste.gv` olan sayfalar: Bugün, Akış, Dünya, Pırıl, Güncellemeler, Sosyal (`GORUNUM_VAR` `:1043`) | Reels, Kaynaklar, Kayıtlar, Trendler, Videolar'da yok; Görünüm düğmesi orada gizleniyor (`:2086`) ama kullanıcıya nedeni söylenmiyor |
| Yoğun bayrağı | `ayar.yogun` | `:1052-1053`, `:2474` | Yalnız `gorunum==='basliklar'` türevi; CSS/JS'te okunmuyor | Ölü alan (geriye uyum için tutulmalı, silinmemeli) |
| Görseller | `ayar.gorsel` | `:1492` `body.gorselsiz`, manşet `:1640`, panel `:2015` | Liste, manşet ve ayrıntı görselini birlikte kapatır | Ayarlar'da "Görseller" etiketi neyi kapattığını söylemiyor; "küçük" seçeneği yok |
| Telefonda liste görselleri | `ayar.mobGorsel` | `:1492` `body.mob-gs`, CSS `:515`, `:691`, `:702` | Yalnız telefonda ve yalnız `g-akis` düzeninde | Masaüstünde de görünüyor, orada etkisi yok; Kompakt/Okuma'da da etkisiz |
| Zaman penceresi (Akış) | `ayar.zaman` | `:1058-1059`, `:2414` | Kalıcı | — |
| Zaman (Bugün "Öne çıkanlar") | `S.pen` | `:1548` (`pen:'6'`), `:2412` | Oturumluk | Kalıcı değil; sayfa yenilenince 6 saate döner (Akış'taki `ayar.zaman` kalıcıyken tutarsız) |
| Sıra, 3+ kaynak, dil | `ayar.sira`, `ayar.cok`, `ayar.dilSuz` | `:1060`, `:2417-2418`, `:2499` | Kalıcı | — |
| Hareket | yok | `prefers-reduced-motion` yalnız iskelet `:174`, panel `:346`, geçişler `:844` | Sistem ayarına bağlı | Kullanıcı düğmesi yok; bazı geçişler koşulsuz (bkz. hatalar) |

Ölçülen değerler (ilk haber satırı, `ekran/olcum.json`):

| Sayfa/düzen | Genişlik | Ekranda tam haber | Satır yük. | Başlık | Özet | Görsel |
|---|---|---|---|---|---|---|
| Akış / akis | 390 | 5 | 118 px | 16 px, 3 satır | gizli | 72x54 |
| Akış / Kompakt | 390 | 6 | 92 px | 14.5 px, 2 satır | gizli | yok |
| Akış / Izgara | 390 | 1 | 434 px | 18 px | 3 satır 14 px | 338x190 |
| Akış / Okuma | 390 | 2 | 256 px | 19 px Georgia | açık 16 px | yok |
| Bugün / akis | 390 | 1 (manşet 324 px; ilk liste satırı 630. pikselde) | 118 px | 16 px | gizli | 72x54 |
| Akış / akis | 1440 | 11 | 64 px | 16 px, 1 satır (882 px) | gizli | 70x48 |
| Akış / Kompakt | 1440 | 14 | 51 px | 14.5 px (972 px) | gizli | yok |
| Akış / Izgara | 1440 | 4 | 396 px | 18 px | 3 satır | 242x136 |
| Akış / Okuma | 1440 | 3 | 198 px | 24 px Georgia, 1010 px | 16 px, 726 px | yok |
| Reels | 390 / 1440 | kart 411 / 338 px, ekranda 2 / 6 | | 18 px | | |
| Kaynaklar | 390 / 1440 | kart 182 / 175 px, ekranda 3 / 6 | | ad 15 px, 3 rozet | | |

12 px altı yazı: ölçülen sayfalarda bulunmadı (en küçük 12 px; `font-size` dağılımı 12 px ×21, 12.5 px ×27).

---

## 3. Bulgular: yetersiz, gizli, anlaşılmaz

1. **Yoğunluk ayarı yanıltıcı.** "Kompakt" telefonda üst veriyi 44 px'lik eylem satırına koyuyor (`:733-740` + `:484-496`), satır 92 px. Akış'a göre kazanç 1 haber. Masaüstünde başlık + alt satır düzeni (`:711-716`) 51 px; tek satıra inse 34-36 px olur.
2. **"Okuma" düzeni satır uzunluğunu sınırlamıyor.** `max-width:60ch` (`:728`) Georgia 24 px'te ~1000 px'e denk geliyor; özet `72ch` (`:730`) 16 px'te 726 px. Okuma için 60-70 karakter hedefi aşılıyor. Başlık yazı tipi zorla Georgia (kullanıcı seçemiyor).
3. **Okuma düzeninde eylem satırı boşluk bırakıyor** ve özet zaten açıkken "Özeti göster" düğmesi (`hizliOzet`) aynı özeti ikinci kez açıyor (`:727` yalnız gizliyor). Izgara'da da aynı ikilik (`:687`).
4. **Yazı boyu ayarı yok.** Başlık boyu beş ayrı global kuralda birbirini eziyor: `:109` 14.5 px → `:512` 15 px → `:789` 16.5 px → `:861` 16.5 px → `:867` 16 px; görsel boyu altı yerde (`:101` 56x38, `:511` 56x40, `:795` 80x54, `:869` 70x48, `:881` 72x54, `:699` 54x34). Tek bir ölçek değişkeni olmadan A-/A+ eklemek kırılgan olur; bu yüzden taslak her düzenin taban boyunu değişkene alıyor.
5. **Özet görünürlüğü düzene gömülü.** Akış/Kompakt'ta özet her zaman gizli, Izgara/Okuma'da her zaman açık. "Akış düzeni ama özetli" seçilemiyor.
6. **Rozetler sadeleştirilemiyor.** Satır başına renkli öğe: alan noktası (`.an`), "N kaynak" hapı (`.ks b`), dil kutusu (`.et.dl`), "Çeviri" (`.et.vr`), durum (`.sd`). Bugün'de 4 görünür üst veri öğesinden 2'si renkli.
7. **Zaman grubu yok.** "En yeni" sıralamada ve Bugün "Son gelenler"de (veri `son` listesi zamana göre sıralı, doğrulandı: 40/40) "Son 1 saat / Bugün / Dün" ayracı yok; yalnız her satırda "34 dk" yazıyor.
8. **Okunan haber çok az ayrışıyor.** Yalnız başlık rengi `--ik2` ve kalınlık 500 (`:792`); görsel ve üst veri aynı kalıyor. Soluklaştırma seçeneği yok.
9. **Ayarlar penceresinde okuma ayarları gömülü.** 390 px'te "Liste görünümü" başlığı 530. pikselde, tema+palet+vurgu (11 düğme) altında. Düzenlerin açıklaması yalnız üstteki Görünüm menüsünde var (`:2127`), Ayarlar'da yok. Aynı şeye üç ad: "Görünüm" (düğme), "Haber düzeni" (menü), "Liste görünümü" (Ayarlar).
10. **Görünüm düğmesi yalnız 6 sayfada.** Reels/Kaynaklar/Kayıtlar'da yok; Kayıtlar `liste` sınıfı kullanıp `gv` kullanmadığı için (`sayfaKayit`, `:1916+`) düzen ayarı orada uygulanmıyor.
11. **Telefonda Izgara** 434 px kart, ekranda 1 haber; Bugün'de manşet 324 px ve ilk liste haberi 630. pikselde (390x844'te ekranda 1 tam haber).
12. **Reels ve Kaynaklar kartları okuma ayarlarına bağlı değil.** Reels kart 411 px (2/ekran), Kaynak kartında "Akışta göster" altında ~60 px boşluk (`:612-613` min-height 44 + gap). Yazı boyu ölçeği bu kartlara da uygulanmalı (aşağıda `--oku-olcek`).

---

## 4. Mevcut hatalar (dosya:satır)

1. `tests/test_ui_sozlesme.py:83` şu an **KALIYOR**: `assertIn('Tüm zamanlar', gov)`; çalışma ağacındaki kaydedilmemiş değişiklik `index.tpl.html:1734` etiketi "Son 7 gün" yaptı (ZAD `:1717`). Değişikliği yapan ajan testi de güncellemeli (`'Son 7 gün'`). Benim alanım değil, yalnız not.
2. `index.tpl.html:1049` yorum "eski 6 görünüm -> yeni 3" diyor; GORUNUM 4 öğeli (`:1042`). Yorum eskimiş.
3. `index.tpl.html:96` `.sat{…transition:background .1s}` ve `:326` `.k-item{…transition:background .1s}` `prefers-reduced-motion` koşulu dışında; `:844`'teki koşullu kural bunları kapatmıyor (sistemde "hareketi azalt" açıkken de geçiş var).
4. `index.tpl.html:1548` `pen:'6'` kalıcı değil; Bugün zaman seçimi yenilemede kayboluyor (Akış'ın `ayar.zaman`'ı kalıcı).
5. `index.tpl.html:2295` "Telefonda liste görselleri" düğmesi masaüstünde de gösteriliyor, orada etkisi yok; ayrıca yalnız `g-akis`te çalışıyor (`:515`, `:702`) ama bu yazılmıyor.
6. `index.tpl.html:727` + `hizliOzet` (`:1574`): Okuma düzeninde özet zaten görünürken "Özeti göster" düğmesi duruyor; tıklanınca satır içi özet ikinci kez açılıyor. Izgara'da `:687` aynı.
7. `index.tpl.html:728` `.g-okuma … .sat-t{max-width:60ch}` başlığın kendi yazı tipinde (Georgia 24 px) ölçülüyor, okuma genişliğini sınırlamıyor (ölçülen 1010 px).
8. `index.tpl.html:884` `#ana .sat-u .kn{min-width:min(7ch,100%)}` kısa kaynak adlarından sonra boşluk bırakıyor ("Milliyet   29 dk", "GZT        2 sa"; ekran `akis-basliklar-390.png`).
9. `index.tpl.html:1053` `ayar.yogun` yazılıyor ama hiçbir yerde okunmuyor (zararsız; geriye uyum için kalsın, kod yorumuyla belirtilsin).

---

## 5. Tasarım

### 5.1 İlke
- Düzen ekseni (`ayar.gorunum`) aynı kalır; yalnız iki **etiket** değişir: `basliklar` "Kompakt" → **"Yoğun"**, `okuma` "Okuma" → **"Sakin"**. Değerler aynı olduğu için `GESKI`, e2e testleri (`tests_e2e/tier1_features.py:104-127`, `tier3_pairwise.py:39-41`) ve kayıtlı ayarlar bozulmaz.
- İnce ayarlar ayrı, düzenden bağımsız alanlardır. Tanımsız/boşken bugünkü görünüm birebir aynıdır (CSS kuralları `html[data-…]` ve `body.oku-…` varken devreye girer).
- `okx` içeren anahtar adı kullanılmaz (`tests_e2e/tier2_boundaries.py:424-434`).

### 5.2 Yeni alanlar (`akis2-ayar` içinde)

| Alan | Değerler (varsayılan önce) | DOM'a yansıması | Etki alanı |
|---|---|---|---|
| `yazi` | `0`, `-1`, `1`, `2` | `html[data-yazi]` → `--oku-olcek` .94/1.1/1.22 | `.liste.gv` başlık/özet/üst veri; önerilen 2. adımda `.rk-t`, `.k-item-u a`, `.p-t`, `.p-o` |
| `satirAra` | `''`, `'sik'`, `'genis'` | `html[data-satir]` → `--oku-sa` .92/1.16 + satır dolgusu | `.liste.gv` |
| `genislik` | `''` (tam), `'orta'`, `'dar'` | `html[data-gen]` → liste `max-width` 85ch/65ch | `.liste.gv`, masaüstü |
| `ozet` | `''` (düzene göre), `'acik'`, `'kapali'` | `body.oku-ozet` / `body.oku-ozetsiz` | `.sat-o` |
| `gorselBoy` | `''`, `'kucuk'` | `body.oku-gorsel-kucuk` | liste küçük resmi 48x36 (Izgara hariç) |
| `rozetSade` | `false`, `true` | `body.oku-rozet-sade` | alan noktası, dil kutusu, "Çeviri" gizli; "N kaynak" düz yazı |
| `grupla` | `false`, `true` | JS: `liste()` ara başlık | yalnız zamana göre sıralı listeler |
| `okSoluk` | `false`, `true` | `body.oku-soluk` | `.sat.ok` %55 opaklık, görsel gri |
| `hareket` | `''` (sistem), `'az'` | `html.hareket-az` | tüm geçiş/animasyon |
| `yaziTipi` | `''` (sistem sans), `'serif'` | `html[data-yazi-tipi="serif"]` | liste başlık/özet, ayrıntı paneli |

"Görseller" Ayarlar'da üç seçenekli tek denetime dönüşür, mevcut anahtar korunarak:
Yok = `gorsel:false` · Küçük = `gorsel:true, gorselBoy:'kucuk'` · Normal = `gorsel:true, gorselBoy:''`.

### 5.3 "Yoğun" stili (`gorunum:'basliklar'`)
- Masaüstü (≥861 px ve fare): **tek satır** — başlık (tek satır, üç nokta) solda; kaynak · saat · "N kaynak" (düz yazı, 12.5 px, `--ik2`) sağda; özet yok; görsel yok; eylemler mevcut gibi üzerine gelince. Satır 34-36 px.
- Telefon (≤860 px): tek satır başlıkların çoğunu yarıda kesiyor (390 px'te ~38 karakter; Türkçe başlıklar 60-90 karakter). Bu yüzden: başlık en çok 2 satır 15 px, altında tek satır kaynak · saat, sağda iki satırı kaplayan 44 px "⋯" düğmesi; "Özet" ve "Paylaş" düğmeleri satırdan kalkar (⋯ menüsünde zaten var). Satır 70 px.
- Ölçülen (taslak CSS enjekte edilerek): 1440'ta ekranda tam haber **25** (bugün Kompakt 14, Akış 11); 390'da **11** (Kompakt 6, Akış 5). Ekran: `ekran/taslak-yogun-1440.png`, `ekran/taslak-yogun-390.png`.

### 5.4 "Sakin" stili (`gorunum:'okuma'`)
- Tek sütun, ortalı, içerik ~600 px (17 px özet için ≈ 65 karakter/satır); liste kutusunun gölgesi/çerçevesi yok, sayfa zemini üzerinde.
- Başlık 22 px/1.38 (telefonda 20 px), özet her zaman açık 17 px/1.65 (telefonda 16.5 px), haberler arası 26 px dolgu.
- Üst veri yalnız kaynak · N kaynak · saat, tek renk `--ik2`; alan noktası, dil/Çeviri rozeti, durum etiketi, "yeni" noktası gizli.
- Görsel varsayılan yok (bugünkü Okuma gibi); kullanıcı "Küçük/Normal" seçerse gösterilebilir (2. adım).
- Hover arka planı ve geçiş yok; eylemler masaüstünde yalnız üzerine gelince ve akış dışında (boşluk bırakmaz); "Özeti göster" düğmesi gizli (özet zaten açık).
- Yazı tipi varsayılan sistem sans; "Tırnaklı" seçilirse Charter/Iowan/Georgia. **Karar:** bugünkü Okuma Georgia başlık kullanıyor; Sakin'de sans'a geçmek görünür bir değişiklik — Okan'a sorulmalı (öneri: sans varsayılan + serif seçeneği).
- Ölçülen (taslak): 1440'ta içerik 655 px, ekranda 3 haber; 390'da 2 haber. Ekran: `ekran/taslak-sakin-1440.png`. Taslakta sütun biraz geniş kaldı (özet ≈ 70-77 karakter); aşağıdaki son CSS'te `38em` (17 px'te ≈ 600 px içerik) kullanıldı.

### 5.5 CSS taslağı (stil bloğunun en sonuna, `</style>` öncesine)
Enjekte edilerek denendi (`okuma-olc/taslak.css`); aşağıdaki sürümde Sakin sütunu ve eylem boşluğu düzeltildi.

```css
/* ===== Okuma ayarları (tur10) ===== */
:root{--oku-olcek:1;--oku-sa:1}
html[data-yazi="-1"]{--oku-olcek:.94}
html[data-yazi="1"]{--oku-olcek:1.1}
html[data-yazi="2"]{--oku-olcek:1.22}
html[data-satir="sik"]{--oku-sa:.92}
html[data-satir="genis"]{--oku-sa:1.16}
/* her düzenin taban boyu (bugünkü ölçülen değerler) */
body{--t-fs:16px;--t-lh:1.34;--o-fs:13px}
body.g-basliklar{--t-fs:14.5px;--t-lh:1.3}
body.g-kartlar{--t-fs:18px;--o-fs:14px}
body.g-okuma{--t-fs:22px;--t-lh:1.38;--o-fs:17px}
@media (max-width:860px){body.g-basliklar{--t-fs:15px}body.g-okuma{--t-fs:20px;--o-fs:16.5px}}
/* yalnız ayar varken; özgüllük (1,4,1) mevcut düzen kurallarını (en çok 1,3,0) geçer */
html[data-yazi] body #ana .liste.gv .sat .sat-t,
html[data-satir] body #ana .liste.gv .sat .sat-t{font-size:max(12px,calc(var(--t-fs)*var(--oku-olcek)));line-height:calc(var(--t-lh)*var(--oku-sa))}
html[data-yazi] body #ana .liste.gv .sat .sat-o,
html[data-satir] body #ana .liste.gv .sat .sat-o{font-size:max(12px,calc(var(--o-fs)*var(--oku-olcek)));line-height:calc(1.55*var(--oku-sa))}
html[data-yazi] body #ana .liste.gv .sat .sat-u{font-size:max(12px,calc(13px*var(--oku-olcek)))}
html[data-satir="sik"] body #ana .liste.gv .sat{padding-block:5px}
html[data-satir="genis"] body #ana .liste.gv .sat{padding-block:14px}
html[data-gen="orta"] body:not(.g-kartlar) #ana .liste.gv{max-width:calc(85ch + 48px);margin-inline:auto}
html[data-gen="dar"] body:not(.g-kartlar) #ana .liste.gv{max-width:calc(65ch + 48px);margin-inline:auto}
/* her düzende özet satır genişliği sınırı (A+ ile Akış'ta özet 882 px'e çıkıyordu) */
#ana .gv .sat-o{max-width:72ch}

/* YOĞUN */
@media (min-width:861px) and (hover:hover){
 .g-basliklar #ana .gv .sat{display:flex;align-items:center;gap:12px;padding:0 12px;min-height:34px;contain-intrinsic-size:auto 34px}
 .g-basliklar #ana .gv .sat-m{display:flex;flex-direction:row;align-items:baseline;gap:12px;flex:1 1 auto;min-width:0}
 .g-basliklar #ana .gv .sat-t{order:0;flex:1 1 auto;min-width:0}
 .g-basliklar #ana .gv .sat-t a{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 .g-basliklar #ana .gv .sat-u{order:1;flex:0 0 auto;max-width:36%;margin:0;font-size:12.5px;color:var(--ik2)}
 .g-basliklar #ana .gv .sat-u .ks b{background:none;padding:0;color:inherit;font-weight:500}
 .g-basliklar #ana .gv .sat.ozet-acik{flex-wrap:wrap}
 .g-basliklar #ana .gv .sat.ozet-acik .sat-t a{white-space:normal}
 .g-basliklar #ana .gv .hizli-icerik{flex:1 0 100%}
 .g-basliklar #ana .gv .yeni-n{left:3px}
}
@media (max-width:860px){
 .g-basliklar #ana .gv.liste .sat:has(.sat-e){grid-template-columns:minmax(0,1fr) 44px;grid-template-areas:"t e" "u e";gap:0 4px;padding:6px 4px 6px 12px;align-items:center}
 .g-basliklar #ana .gv .sat-m{display:contents}
 .g-basliklar #ana .gv .sat-t{grid-area:t;font-size:15px;line-height:1.3}
 .g-basliklar #ana .gv .sat-t a{-webkit-line-clamp:2}
 .g-basliklar #ana .gv .sat-u{grid-area:u;margin:2px 0 0;font-size:12.5px;overflow:hidden;flex-wrap:nowrap}
 .g-basliklar #ana .gv .sat-e .hizli-ozet,.g-basliklar #ana .gv .sat-e .hizli-paylas{display:none}
 .g-basliklar #ana .gv.liste .sat:has(.sat-e)>.sat-e{grid-area:e;align-self:center}
}

/* SAKİN */
.g-okuma #ana .gv.liste{background:none;box-shadow:none;padding-inline:0;font-size:17px;max-width:min(100%,38em);margin-inline:auto}
.g-okuma #ana .gv .sat{padding:26px 24px;row-gap:10px;background:none;transition:none}
.g-okuma #ana .gv .sat:hover,.g-okuma #ana .gv .sat.imlec{background:none}
.g-okuma #ana .gv .sat+.sat:before{inset-inline:24px}
.g-okuma #ana .gv .sat-t{font:600 22px/1.38 system-ui,-apple-system,"Segoe UI",sans-serif;letter-spacing:-.01em;max-width:none}
.g-okuma #ana .gv .sat-o{font-size:17px;line-height:1.65;max-width:none;color:var(--ik)}
.g-okuma #ana .gv .sat-u{font-size:13px;color:var(--ik2);gap:8px}
.g-okuma #ana .gv .sat-u .an,.g-okuma #ana .gv .sat-u .et,.g-okuma #ana .gv .sat-u .sd,.g-okuma #ana .gv .yeni-n,.g-okuma #ana .gv .sat-e .hizli-ozet{display:none}
.g-okuma #ana .gv .sat-u .ks b{background:none;padding:0;color:inherit;font-weight:500}
@media (min-width:861px) and (hover:hover){
 .g-okuma #ana .gv .sat-e{position:absolute;top:20px;right:16px;opacity:0}
 .g-okuma #ana .gv .sat:hover .sat-e,.g-okuma #ana .gv .sat:focus-within .sat-e{opacity:1}
}
@media (max-width:860px){.g-okuma #ana .gv .sat{padding:22px 16px}.g-okuma #ana .gv .sat-t{font-size:20px}.g-okuma #ana .gv .sat-o{font-size:16.5px}}

/* ek ayarlar */
html[data-yazi-tipi="serif"] #ana .gv .sat-t,html[data-yazi-tipi="serif"] #ana .gv .sat-o,html[data-yazi-tipi="serif"] .p-t,html[data-yazi-tipi="serif"] .p-o{font-family:Charter,"Iowan Old Style",Georgia,serif}
body.oku-ozet #ana .gv .sat-o{display:-webkit-box;-webkit-line-clamp:3}
body.oku-ozetsiz #ana .gv .sat-o{display:none}
body.oku-gorsel-kucuk:not(.g-kartlar) #ana .gv .sat>.sat-g{width:48px;height:36px}
body.oku-rozet-sade #ana .sat-u .an,body.oku-rozet-sade #ana .sat-u .et.dl,body.oku-rozet-sade #ana .sat-u .et.vr{display:none}
body.oku-rozet-sade #ana .sat-u .ks b{background:none;padding:0;color:inherit;font-weight:500}
body.oku-soluk #ana .sat.ok:not(.secili,:hover,:focus-within){opacity:.55}
body.oku-soluk #ana .sat.ok .sat-g{filter:grayscale(1)}
html.hareket-az *,html.hareket-az *::before,html.hareket-az *::after{animation:none!important;transition:none!important;scroll-behavior:auto!important}
.zgrup{position:sticky;top:var(--ust,56px);z-index:1;margin:0;padding:8px 12px 6px;font-size:12.5px;font-weight:700;letter-spacing:.02em;color:var(--ik2);background:var(--yuz);border-bottom:1px solid var(--cz)}
.zgrup+.sat:before{display:none}
```

Not: Izgara'da genişlik sınırı uygulanmaz (`body:not(.g-kartlar)`).

### 5.6 JS taslağı

**a) Ayar okuma/normalleştirme** — `index.tpl.html:1060` sonrasına:
```js
/* okuma ayarları (tur10): boş = bugünkü görünüm */
ayar.yazi=[-1,1,2].indexOf(+ayar.yazi)>=0?+ayar.yazi:0;
if(ayar.satirAra!=='sik'&&ayar.satirAra!=='genis')ayar.satirAra='';
if(ayar.genislik!=='dar'&&ayar.genislik!=='orta')ayar.genislik='';
if(ayar.ozet!=='acik'&&ayar.ozet!=='kapali')ayar.ozet='';
if(ayar.gorselBoy!=='kucuk')ayar.gorselBoy='';
if(ayar.yaziTipi!=='serif')ayar.yaziTipi='';
if(ayar.hareket!=='az')ayar.hareket='';
ayar.rozetSade=!!ayar.rozetSade;ayar.grupla=!!ayar.grupla;ayar.okSoluk=!!ayar.okSoluk;
```
Bozuk JSON/eski kayıt durumunda da güvenli (`tier2_boundaries.py:254` senaryosu).

**b) `temaUygula()`** (`:1487`) içine, `b.classList.toggle('gorselsiz'…)` satırından sonra:
```js
  var da=function(k,v){if(v)r.dataset[k]=v;else delete r.dataset[k]};
  da('yazi',ayar.yazi?String(ayar.yazi):'');da('satir',ayar.satirAra);da('gen',ayar.genislik);da('yaziTipi',ayar.yaziTipi);
  r.classList.toggle('hareket-az',ayar.hareket==='az');
  b.classList.toggle('oku-ozet',ayar.ozet==='acik');b.classList.toggle('oku-ozetsiz',ayar.ozet==='kapali');
  b.classList.toggle('oku-gorsel-kucuk',ayar.gorselBoy==='kucuk');b.classList.toggle('oku-rozet-sade',ayar.rozetSade);
  b.classList.toggle('oku-soluk',ayar.okSoluk);
```
`temaUygula()` gövde içinde ilk boyamadan önce çağrıldığı için (`:1499`) titreme olmaz.

**c) Etiketler** — `:1042`:
```js
var GORUNUM=[['akis','Akış','küçük resimli liste'],['basliklar','Yoğun','tek satırda en çok haber'],['kartlar','Izgara','görsel kartlar'],['okuma','Sakin','geniş boşluk, özet açık, az renk']];
```
`:1049` yorumunu "eski 6 görünüm -> bugünkü 4" yap.

**d) Zaman grubu** — `satir()` (`:1600`) yanına:
```js
function zGrup(ts){if(simdi()-ts<3600)return'Son 1 saat';var b=new Date();b.setHours(0,0,0,0);var t=ts*1000;
  if(t>=b.getTime())return'Bugün';if(t>=b.getTime()-864e5)return'Dün';
  return new Date(t).toLocaleDateString('tr',{day:'numeric',month:'long',weekday:'long'})}
function satirHtml(arr,o,onceki){var son=onceki||'',h='';arr.forEach(function(c){var s=satir(c,o);if(!s)return;
  if(o.grupla){var g=zGrup(c.son);if(g!==son){h+='<div class="zgrup" role="heading" aria-level="3">'+g+'</div>';son=g}}h+=s});return h}
```
`liste()` (`:1614`): `var h=satirHtml(arr,o,'');`.
`dahaEkle()` (`:2194-2196`): `ls.insertAdjacentHTML('beforeend',satirHtml(L.l.slice(eski,S.adet),L.o,L.o.grupla&&eski?zGrup(L.l[eski-1].son):''))`.
Açılacak yerler (yalnız zamana göre sıralı listeler):
- `sayfaAkis` `:1738`: `o:{alanYok:true,bos:bosHtml,grupla:ayar.grupla&&S.sira==='yeni'}`
- `sayfaBugun` `:1645` "Son gelenler": `liste(son,{grupla:ayar.grupla},'gv')` (veri sıralı, doğrulandı).
- Dünya/Güncellemeler: sıralama "yeni" iken aynı bayrak.
"Önemli" sıralamada gruplama kapalı kalır; Ayarlar'da düğmenin altına "Yalnız En yeni sıralamada" notu yazılır.
Klavye J/K (`SATIR_SECICI` `:2506`) `.zgrup`'u seçmez; sorun yok.

**e) Ayarlar ekranı** — `ayarCiz()` (`:2285+`). "Okuma" bölümü **Tema'nın üstüne** taşınır (en sık kullanılan), "Liste görünümü" başlığı kalkar:
```
Okuma
 Düzen        [Akış][Yoğun][Izgara][Sakin]        ← data-act="gorunum" (mevcut)
              <p class="bilgi">seçili düzenin açıklaması (GORUNUM[i][2])</p>
 Yazı boyu    [A−] %100 [A+]                      ← data-act="yazi" data-v="-1|+1" (44 px)
 Satır aralığı[Sık][Normal][Geniş]                ← data-act="satirAra"
 Okuma genişliği [Tam][Orta][Dar]                 ← data-act="genislik"; telefonda gizli (.yalniz-genis)
 Yazı tipi    [Sistem][Tırnaklı]                  ← data-act="yaziTipi"
 Özet         [Düzene göre][Hep göster][Gizle]    ← data-act="ozet"
 Görseller    [Yok][Küçük][Normal]                ← data-act="gorselSec" (gorsel+gorselBoy)
              [Telefonda liste görselleri]        ← mevcut; yalnız ≤860 px'te göster, "Akış düzeninde" notu
 [Rozetleri sadeleştir] [Zamana göre grupla] [Okunanları soluklaştır] [Hareketi azalt]   ← tg düğmeleri
 Önizleme: ilk haberin satir() çıktısı, <div class="liste gv"> içinde (canlı)
 [Okuma ayarlarını sıfırla]                        ← data-act="okumaSifirla"
Tema / Palet / Vurgu (mevcut)
Diller ve çeviri …
```
Eylem işleyicisi (`:2474` civarı, mevcut `case'gorunum'` yanına):
```js
  case'yazi':ayar.yazi=Math.max(-1,Math.min(2,(ayar.yazi||0)+(+v)));ayarYaz();temaUygula();ayarTazele();break;
  case'satirAra':case'genislik':case'ozet':case'yaziTipi':case'hareket':ayar[a]=v;ayarYaz();temaUygula();ayarTazele();break;
  case'rozetSade':case'grupla':case'okSoluk':ayar[a]=!ayar[a];ayarYaz();temaUygula();ayarTazele();if(a==='grupla')sayfaCiz();break;
  case'gorselSec':ayar.gorsel=v!=='yok';ayar.gorselBoy=v==='kucuk'?'kucuk':'';ayarYaz();temaUygula();ayarTazele();sayfaCiz();if(S.sec)panelYenile(S.sec);break;
  case'okumaSifirla':['yazi','satirAra','genislik','ozet','gorselBoy','yaziTipi','hareket','rozetSade','grupla','okSoluk'].forEach(function(k){delete ayar[k]});ayar.yazi=0;ayarYaz();temaUygula();ayarTazele();sayfaCiz();toast('Okuma ayarları sıfırlandı');break;
```
`hareket` değerleri: `''` ve `'az'` (düğme: "Hareketi azalt", `data-v` açık/kapalı geçişi `ayar.hareket==='az'?'':'az'` ile verilir).

**f) Üstteki Görünüm menüsü** (`:2124-2131`): "Haber düzeni"nin altına tek satır `[A−] [A+]` ekle (en sık değiştirilecek iki şey: düzen ve yazı boyu). Menü başlığını "Görünüm" ile aynı ada çek; Ayarlar düğmesi "Tüm okuma ayarları" olsun.

### 5.7 Sıralı uygulama önerisi (tek dosya: `index.tpl.html`, tek uygulama ajanı)
1. CSS değişkenleri + Yoğun + Sakin (etiket değişikliği dahil). Hata 6, 7 burada kapanır.
2. Ayar alanları + temaUygula + Ayarlar "Okuma" bölümü + menüde A−/A+.
3. Zaman grubu (JS) + okundu soluklaştırma + rozet sadeleştirme + hareket.
4. Ölçek değişkenini Reels (`.rk-t`, `.rk-neden`), Kaynak kartı (`.k-item-u a`) ve ayrıntı paneline (`.p-t`, `.p-o`) yay.
Ayrı küçük düzeltmeler (ayrı commit): hata 2, 3, 4, 5, 8.

---

## 6. Test riski

| Konu | Risk | Önlem |
|---|---|---|
| `test_ui_sozlesme.py:117` `@media (max-width:1100px)` yasak | Taslak yalnız 860/861 px kırılımı kullanıyor | Yeni kırılım eklerken 1099/1100 kuralına uy |
| `:55-72` dokunma hedefi 44 px | Yoğun-telefon 44 px ⋯ düğmesini koruyor; A−/A+ düğmeleri 44 px olmalı; `--oku-olcek:.94` yalnız yazıya uygulanır (zoom kullanılmaz, hedefler küçülmez) | `(max-width:860px),(pointer:coarse)` bloğuna `.ayar-yazi .dg{min-width:44px;min-height:44px}` ekle |
| En küçük yazı 12 px (sözleşme) | A− ile 12.5 px üst veri 11.75 px'e inerdi | Taslakta tüm ölçekli boylar `max(12px,…)` ile sınırlı |
| `:37-53` localStorage anahtarları, `GESKI` | Anahtar adı değişmiyor, yalnız yeni alan | — |
| e2e `tier1_features.py:104-127` (gorSec kartlar/basliklar/akis) | Değerler aynı, yalnız etiket değişiyor | Test etiket metni okumuyor; değişiklik gerekmez |
| e2e `tier3_pairwise.py` (gorunum × tema × 390/1440) | Yoğun-telefon düzeni değişiyor (grid alanları) | Pairwise'ı çalıştır; satır taşması, `.sat-e` görünürlüğü kontrol |
| e2e `tier2_boundaries.py:424` `okx` anahtarı | Yeni alanlarda `okx` yok | — |
| `test_bugun_masaustu_panel_ve_rtl` `unicode-bidi:isolate` | `.zgrup` metni sabit Türkçe | — |
| Özgüllük | Yeni kurallar en sonda ve (1,4,1) özgüllükte; `:874-882` telefon kuralları `font-size` vermiyor | Uygulamadan sonra 4 düzen × 2 genişlik ekran görüntüsü al |

Eklenecek testler (öneri, `tests/test_ui_sozlesme.py`):
- `GORUNUM` içinde `'basliklar','Yoğun'` ve `'okuma','Sakin'`.
- `temaUygula` gövdesinde `dataset` ile `yazi`, `satir`, `gen`, `yaziTipi`; `hareket-az` sınıfı.
- Stil bloğunda `max(12px,` kalıbı (ölçekli yazı 12 px altına inmesin).
- `function dahaEkle` gövdesinde `satirHtml(` (gruplama "daha fazla"da kopmasın).
- e2e: `akis2-ayar={yazi:2,satirAra:'genis',ozet:'acik',grupla:true,gorunum:'basliklar'}` ile 390/1440'ta açılış, `.zgrup` sayısı > 0 ("En yeni" sırada), yatay taşma yok.

---

## 7. Kanıt
- Mevcut durum ekranları: `okuma-olc/ekran/{bugun,akis}-{akis,basliklar,kartlar,okuma}-{390,1440}.png`, `reels-akis-*.png`, `kaynak-akis-*.png`, `ayarlar-390.png`; sayısal: `okuma-olc/ekran/olcum.json`.
- Taslak ekranları (CSS enjekte, dosya değişmedi): `okuma-olc/ekran/taslak-{yogun,sakin,akis-A+-ozet,akis-A2-genis}-{390,1440}.png`.
- Taslak ölçümleri: Yoğun 1440 → 25 tam haber, satır 36 px; Yoğun 390 → 11 tam haber, satır 70 px, ⋯ düğmesi 44 px. Sakin 1440 → 3 haber, başlık 22 px, liste 703 px (son CSS'te 38em ≈ 646 px'e iner); Sakin 390 → 2 haber. A+ (1.1) + özet açık, Akış 1440 → özet 882 px genişliğe yayılıyor: bu yüzden `#ana .gv .sat-o{max-width:72ch}` eklendi.
- Doğrulanmadı: son CSS'in (5.5) birebir hâli enjekte edilip ölçülmedi (Sakin sütun `38em`, eylem konumu, `oku-*` sınıfları, gruplama JS'i); uygulama sonrası ekran ve e2e ile doğrulanmalı.
