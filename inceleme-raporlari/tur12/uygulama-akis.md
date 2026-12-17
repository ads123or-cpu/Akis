# Tur 12: yazı sistemi ve akış görünümü, uygulama raporu

Tarih: 18.12.2026 · Dal `tur12` (worktree `~/Developer/Akis-tur12`, taban `origin/main` 3cf0d1a) · Değişen tek dosya: `index.tpl.html` (+193 / −74). Commit ve push yok, `site/` dosyalarına dokunulmadı.
Kaynak raporlar: `~/Developer/Akis/inceleme-raporlari/tur12/yazi-stili.md`, `akis-gorunum.md`.

## Nasıl ölçüldü
- Yerel üretim `build.py`'nin aynısıyla yapıldı, ama çıktı geçici klasöre yazıldı. Sayfa küçük bir vekil sunucudan sunuldu: `index.html` yerelden, `data/*.json` canlı siteden (17.12.2026 21:17 UTC verisi). Önce/sonra aynı veriyle ölçüldü.
- Headless Chrome (CDP) kullanıldı. Ölçüler: telefon 390×844 (dokunmatik), masa 1440×900, koyu ve açık tema, 4 görünüm, ek olarak 320 px.
- Okundu işareti ve "son ziyaret" noktası görünsün diye `akis-okundu` ve `akis-ziyaret` gerçek kimliklerle dolduruldu.
- Değerler `getComputedStyle` ve `getBoundingClientRect` ile alındı.
- Ekran görüntüleri: `uygulama-akis-ekran/once/` ve `uygulama-akis-ekran/sonra/` (`m-`/`d-` = 390/1440; görünüm; tema).
- Sonra çekimlerinin hepsinde konsol hatası **0** (yaklaşık 60 sayfa yükleme).

## A. Yazı sistemi
| Madde | Ne yapıldı |
|---|---|
| Belirteçler | `:root`'a `--f-sans`, `--f-serif`, `--fs-rozet/meta/kucuk/govde` (12/13/14/16), `--lh-baslik/govde`, `--fw-*`, `--ls-baslik/iri/etiket` eklendi. Yazı yığınından yüklenmeyen `Inter` çıktı, yerine `Segoe UI Variable Text` ve `Noto Sans` girdi. Web fontu eklenmedi. |
| B1 | Her görünümün taban boyu tek belirteçte (`--t-fs`, `--t-lh`, `--o-fs`, `--u-fs`), telefonda ≤760 px ayrı değer. Kural artık ayar olsun olmasın aynı (`html:is([data-yazi],:not([data-yazi]))`, yalnız boy ve satır yüksekliği). Rozetler (`.ks b`, `.et`) de ölçekleniyor. Eski `body.g-akis{…1.44}` ve telefondaki `16px…650` kuralı silindi. |
| B2 | Masada başlık satır yüksekliği 1,44 → 1,32, Okuma'da 1,38 → 1,30. Sakin/Okuma'daki `font:` kısaltması kaldırıldı. Okunan satır her görünümde 500. |
| B3 | Üst veri her yerde 13 px (telefonda 12 idi), rozet 12 px. Rozet her sayfada gri; Akış'taki vurgu renkli kural silindi. |
| B4 | Ölü Georgia kuralı silindi. Okuma (eski Sakin) görünümü artık gerçekten tırnaklı yazıyla çıkıyor (`--f-serif`: Charter/Iowan/Georgia). "Tırnaklı" seçeneği Bugün manşetine de uygulanıyor, `letter-spacing:0`. |
| B5 | CSS'te `font-weight:650` 8 yerde, `550` 2 yerde vardı; ayrıca JS içindeki 2 satır içi stilde 650 vardı. Hepsi 600/500 oldu, kalan 650/550: 0. |
| B6 | Masada (≥761 px) başlık en çok 36em. Başlıklar görünümü hariç; satırın özeti açılınca sınır kalkıyor. |
| B7 | Telefonda Liste başlığı en çok 4 satır; özet açılınca kırpma kalkıyor. **Tam metin doğrulandı:** başlığa 60 kelime eklendi, kapalıyken 4, "Özet"e dokununca 13 satır. |
| B8 | Manşette satır yüksekliği 1,2, harf aralığı `--ls-iri` (−.022em). `.sat-t` kelime bölme ayarı `anywhere` → `break-word`. |
| B9 | Dil kodu JS'te büyük harfe çevriliyor; rozet `lang="en"` taşıyor (`İT` riski yok). |

**B1 ayar matrisi (telefon 390 / masa 1440, Liste başlığı):**

| Ayar | Önce (telefon) | Sonra (telefon) | Sonra (masa) | Üst veri / rozet |
|---|---|---|---|---|
| varsayılan | 16 / 21,76 / **650** | 16 / 21,12 / 600 | 17 / 22,44 / 600 | 13 / 12 |
| Yazı −1 | **15,98** (küçülmüyordu) | 15,04 | 15,98 | 12,22 / 12 |
| Yazı +1 | 18,7 | 17,6 | 18,7 | 14,3 / 13,2 |
| Yazı +2 | — | 19,52 | 20,74 | 15,86 / 14,64 (önce rozet 12'de kalıyordu) |
| Geniş | **17** (yazı büyüyordu) | 16 / 24,5 (yalnız satır yüksekliği) | 17 / 26,0 | 13 / 12 |
| +2 · Geniş · Tırnaklı | — | 19,52 / 29,9 Charter, ls 0 | 20,74 / 31,8 | |

Okunan başlığın ağırlığı her görünümde, her iki genişlikte 500 (önce telefonda 650'de kalıyordu).

## B. Akış görünümü
| Konu | Ne yapıldı |
|---|---|
| `26 kaynak` | `26 site` oldu. Hap yalnız 10 ve üstünde; 2–9 düz metin ve artık telefonda da görünüyor (önce ≥3 kuralı her satırı vurguluyordu). Bugün manşeti ve Dünya kartları da "site" oldu. |
| `TR +2` | Türkçe başlıkta dil rozeti yok. Yabancı başlıkta `EN`; birden çok dilde kaynak varsa `EN · 3 dil`. |
| `1.407 / 3.260 konu` | `1.404 konu · son 24 saat` (tek sayı). Yüklenmeyen konuların açıklaması `title` yerine listenin altında, "Daha fazla göster"in hemen ardından her zaman görünür: "Bu süredeki 3.247 konunun en önemli 1.404 tanesi gösteriliyor; az kaynaklı 1.843 konu sayfa hızlı açılsın diye yüklenmedi." (390'da DOM'da doğrulandı.) |
| `Önemli` / `Kaynak ↓` | `Öne çıkan` / `Çok kaynaklı`. Süzgeçteki `3+ kaynak` da `3+ site` oldu. |
| İkon düğmeleri | Masada (≥861 px, Liste ve Okuma) **Özet · Paylaş · Kaydet** yazılı, "Panele kopyala" simgesi satırdan ⋯ menüsüne alındı. Telefonda paylaş simgesi kalktı (⋯ menüsünde ilk öğe); özet düğmesi simge yerine "Özet" yazısı. |
| Açıklama şeridi | Telefonda `title` görünmediği için **tek seferlik açıklama** eklendi: "12 site = konuyu yazan site sayısı · ● son ziyaretinden sonra · ✓ okudun", "Tamam" ile kapanır. Yeni anahtar `akis2-ipucu-akis`; mevcut anahtarlara dokunulmadı. İlk haberi aşağı itmesin diye listede 3. satırdan sonra duruyor. |
| Alt konudan kategoriye giden çip | Başına görünür `Git:` eklendi, kesikli çerçeve aldı, şeridin sonuna alındı. |
| Bugün alt sekmesi `Akış` | `Haberler` oldu (alttaki ana "Akış" sekmesiyle karışmasın). |
| Mobil üst veri (A1) | Eylem sütunu 132 → 94 px; üst veri satırında yatay taşma 0 satır (ilk 12 satır ölçüldü). Gündem'de kaynak adlarının hiçbiri kesilmiyor (`.kn` scrollWidth = clientWidth, 10/10). `TR +` kesilmesi yok. Teknoloji'de önce alt konu adı varken kaynak adı tamamen gizleniyordu; artık ikisi de görünüyor, uzun olanlar "…" ile kısalıyor (`m-tekno-kn.jpg`). |
| İlk ekran (B1) | Telefonda tekrar eden "Gündem" başlığı yalnız ekran okuyucuya kaldı. "Alan kaynakları" ve "Okunmamış" Süzgeçler paneline taşındı. **İlk haber 246 → 196 px**, tam görünen haber 4 → 5. Masa: 256 px (değişmedi). |
| Süzgeçler | ≤860 px'de alttan açılan sayfa oldu; akışı 156 px aşağı itmiyor. İçinde "Bitti" düğmesi var. Kategori değişince kapanıyor (doğrulandı: Gündem'de açıp Ekonomi'ye geçince kapalı). |
| İskelet | Başlık/sıralama/şerit yer tutucusu ve gerçek satır biçimi var; görünüm başına yükseklik ayrı. Veri 4 sn geciktirilerek ölçüldü. İlk satırın üstü ve boyu: **önce** telefonda 110/76 iken yüklenince 246/119 (136 px zıplama), masada 95/76 iken 256/100 (161 px). **Sonra** Liste, Başlıklar ve Okuma'da telefonda ve masada 0 px. |
| Ayrıntı | **Birincil:** Kaynağa git · Paylaş · Kaydet · "Diğer ▾" tek satırda (390 ve masa panelinde ölçüldü). "Diğer" `<details>` değil, `aria-expanded`'li düz düğme (Safari'de `display:contents` riski olmasın). **Diğer altında:** başlığı ve bağlantıyı kopyala, telefonla paylaş, Panele kopyala, Reels fikri, (Okan modunda) Reels şablonu, Gizle; yabancı haberde Türkçe aç ve Başlığı çevir. "Nasıl gelişti" düğmelerin hemen altına alındı. Kategori satırı tek kategoriye indi. `21 kaynak · 22 yayın` yerine `25 site yazdı · 29 haber`. |
| Okundu işareti | Yalnız renk değil: başlık önünde `✓` (ekran okuyucuya "Okundu:") ve ağırlık 500. |
| Son ziyaret noktası | 5 → 8 px, arka plan halkası ve erişilebilir ad. "En yeni" sırasında "Son ziyaretinden önceki haberler" ayracı çıkıyor (doğrulandı: 8 yeni haberden sonra 1 ayraç). |

## C. Okan'ın kararları
1. **Görünüm adları:** Liste / Başlıklar / Kartlar / Okuma oldu. Anahtarlar (`akis/basliklar/kartlar/okuma`) aynı kaldı. Görünüm menüsündeki açıklamada eski ad görünür biçimde yazıyor ("eski adı: Yoğun"), geçişte kimse şaşırmasın. `tests/test_eski_okuma.py` "Yoğun" ve "Sakin" metnini aradığı için bu kelimeler şablonda gerçek, görünür metin olarak kaldı (gizli yorumla testi kandırmak yok).
2. **Panele kopyala ve Reels fikri herkese açık; Pırıl'da yok.** Satır simgesi, ⋯ menüsü (`mPano`, `mReels`), ayrıntı düğmeleri ve işleyiciler (`paneleKopyala`, `reelsIsaret`, dolayısıyla C kısayolu) `sosyalPaylasim(c)` ile korunuyor. Ölçülen sayılar:

   | Durum | Satırdaki pano düğmesi | Menüde pano / Reels | Ayrıntıda pano / Reels / Paylaş |
   |---|---|---|---|
   | Normal | 40 | 1 / 1 | 1 / 1 / 1 |
   | `profil:'piril'` | 0 | 0 / 0 | 0 / 0 / 0 |
   | `#/piril` | 0 | 0 / 0 | 0 / 0 / 0 |

   Panele kopyalama yalnız panoya veri yazar, dış istek yok.
3. **Kartlar (eski Izgara) telefonda 2 sütun**, ≤340 px'de tek sütun. Ölçüm (390): tam görünen kart 1 → 2, yarım görünenlerle 4; kart yüksekliği 365 → 298 px. Kart içi ve üst veride yatay taşma 0. Başlık 15 px, en çok 4 satır; özet gizli. Kart altında yalnız ⋯ var. Dar ekranlar dokunmatik kipte de ölçüldü, kart ve üst veri taşması her birinde 0:

   | Genişlik | Sütun | Kart genişliği |
   |---|---|---|
   | 330 | 1 | 304 |
   | 341 | 2 | 154 |
   | 360 | 2 | 163 |
   | 390, yazı +2 | 2 | 178 |

## Testler
- `python3 -m unittest discover -s tests -t .`: **276 test OK** (13 atlandı). `tests.test_sozlesme tests.test_cikti`: OK.
- `tests_e2e` tier 1–4 geçici bir kopyada koştu, çünkü `site/` yazılmıyor. Kopyada depo dosyaları + canlı `data/*.json` vardı; önce ve sonra aynı veriyle denendi.
  - E2E, son iki küçük değişiklikten önceki yapıyla koştu: "Diğer" düğmesi ve Teknoloji kaynak adı. Bu ikisi e2e kapsamında değil; ekran ve DOM ölçümüyle ayrıca doğrulandı.
  - **Önce 94/106, sonra 94/106.** Kalan 12 hata iki tarafta aynı test, aynı mesaj:
    - Eski test: `.ilk-haber` hiç basılmıyor (E1_T1_07, E3_T1_07); `rkova` (T3_10); boş-DB beklentisi (E3_T2_01).
    - Ortam: kopyada `.git` yok (E6_T1_02, E7_T1_05, T3_12); yerel `masa.json` ile canlı veri tarihi farklı (E7_T1_03, T4_05); `dil-ja` dosyası canlıda yok (E7_T1_02).
    - Veri: `DIL_AYRILAN (it, siber)` (E7_T2_03, T3_09).
  - Ara turda 2 yeni hata görüldü ve düzeltildi:
    - E2_T1_04: gizlenen başlıktaki "Alan kaynakları" bağlantısı, sıralama düğmeleriyle çakışıyordu.
    - E2_T1_06: açıklama şeridi ilk haberi 250 px sınırının altına itiyordu; şerit 3. satırdan sonraya alındı.
- Pırıl'da Bugün sayfasında da pano ve Reels düğmesi 0.
- "Diğer" düğmesi açılınca 5 ikincil eylem görünüyor, `aria-expanded=true`.
- Bugün sekmesinin adı "Haberler", manşette "25 site", Dünya sayfası hatasız. Konsol hatası 0.

## Yapılamayanlar / bilerek yapılmayanlar
- **Okuma görünümü varsayılan olarak tırnaklı.** Görev "Sakin'de Georgia kuralı çalışsın" dediği için bu uygulandı. Denetim raporu ölü kuralı silip tırnaklıyı yalnız seçeneğe bırakmayı öneriyordu. Okan istemezse tek satır: `.g-okuma #ana .gv .sat-t{font-family:var(--f-serif)…}`.
- **Kalan kesirli boyutlar** (11,5 / 12,5 / 13,5 / 14,5 / 16,5 px) belirteçlere yuvarlanmadı. Bu raporun "ikinci geçiş" maddesi; sayfa sayfa ekranla yapılmalı.
- **Masada Kartlar üst veri hizası (G2), aşağı kaydırınca üst çubuğu gizleme (B3), mobil manşet kartı (A2), hata metni "Failed to fetch"** ve §8 ürün fikirleri uygulanmadı; görev listesinde yoktu.
- **CSS katman temizliği (§7)** yapılmadı. Yeni kurallar tek blokta toplandı (`/* ===== Tur 12 … */`). Eski katmanlardan yalnız bu işi bozanlar silindi.
- **Açıklama şeridi iskelette yer tutmuyor.** İlk ziyarette, şerit görünene kadar 4. satırdan sonrası bir kez kayıyor; kapatılınca kalıcı olarak gidiyor.
- **Masada Kartlar** hâlâ yazısız simgeli (yalnız `title`). Kartlar görünümünün iskeleti genel satır iskeleti; kart biçimine uydurulmadı ve ölçülmedi.
- **Eski adlar başka yerde duruyor:** `CLAUDE.md` 50. satırda "Akış / Yoğun / Izgara / Sakin" ve `tests/test_eski_okuma.py` eski adları arıyor. Tek dosya kuralı yüzünden dokunulmadı; koordinatör güncellemeli.
- **Okuma görünümünün tırnaklı olması bir karar.** Koordinatör onaylamalı ya da geri almalı.
- **Safari/iOS'ta ölçülmedi;** ölçümler Chrome'da. "Diğer" bu yüzden düz düğme yapıldı.
- **Android/Windows ölçülmedi;** ölçümler macOS Chrome'da (SF, Charter). 650 → 600 değişikliği ara ağırlık sorununu her platformda kaldırıyor.
