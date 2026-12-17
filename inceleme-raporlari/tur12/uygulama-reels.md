# Reels şablonu: v2 tasarım + Okan'ın yeni özellikleri birleşimi (18.12.2026)

Dosya: `araclar/reels-sablonu.html` (worktree `Akis-tur12-reels`, dal `tur12-reels`). Commit/push yok. `site/`, `index.tpl.html` dokunulmadı.

## Yöntem
v2, `746b0c7cd` sürümünden türetilmişti (bayt bayt aynı). Üç yönlü birleştirme: `git merge-file yeni base HEAD` → 18 çakışma, her biri elle çözüldü, ardından küçük düzeltmeler.

## Birleşen
- **v2'nin tamamı:** 3 adım (Konu → Kapak → Video), 3 hesap kimliği (TEMA), 7 düzen, katlı Gelişmiş ayarlar, Erişim kontrolü, hazır etiket çipleri, videoda başlığın üste yaslanması, üç bantta foto+video.
- **Okan'ın eklediklerinin hepsi:** `#kareSec` (videodan kare seçme, kesit içinde), `kapakAl` (PNG seçilen kareden), `#kapakPencere` Kapak kontrolü (Tam/3:4/4:5/1:1, kadraj sürgüsü, Ortala, kadrajlı PNG, "Başlık kesilebilir" uyarısı, kırpma başlığa göre kayar), alt çubukta "Video seç" düğmesi (video yüklenince "Videoyu hazırla"ya döner), Dalga logosu (yeni SVG, #3E7EC3, koyu zeminde #10243D ayırma kutusu), hesap başına logo tercihi (`rs-imza-<hesap>`, TechTurco'da açık başlar), Instagram alt 360 px, güvenli alan rehberi `pf()` değerleriyle, `canliDurdur()` çağrıları, `kareYaz()` kayıt/zamanlama sonrası.

## Çakışmada seçimler
| Konu | Seçim |
|---|---|
| v2'nin 3:4/4:5/1:1 kırpım küçük resimleri ↔ Kapak kontrolü | **Okan'ınki kalır.** Kırpım üçlüsü (HTML/CSS/JS) kaldırıldı. Yan panelde yalnız "telefonda gerçek ızgara boyu" ve Erişim kontrolü kalır, metin Kapak kontrolü'ne yönlendirir. Pencere, düğmeler ve sürgüler v2 renklerine (`--accent`, yüzey) uyarlandı. Telefonda (<900 px) "Kapak kontrolü" düğmesi görünür kalır (v2 o satırı gizliyordu). |
| `#baslikSure` iki yerde aynı kimlikle eklenmiş (Okan: altyazıyla 2/3/5 sn; v2: 3 sn / video boyunca) | Tek seçim kutusu: **2 / 3 (önerilen) / 5 sn / Video boyunca (altyazı açıksa 3 sn)**. v2'nin varsayılanı korunur: başlık altyazı olmasa da seçilen sürede çekilir. `rs-baslikSure` saklanır. 2/3/5/tüm çizimde ölçülerek doğrulandı. |
| Açılış hareketi (`#giris`) | **Okan kaldırmıştı, kaldırıldı** (ilk kare tam ve yerinde; ayar da silindi). |
| Açılış rakamı katmanı | Okan'ın sade hâli (büyüme/solma yok, sonda solar). |
| Rakam düzeni | **Okan'ın kuralı:** değer yalnız "Rakam" alanından ya da başlıkta `*yıldızlı*` kısımdan; ikisi yoksa Manşet. Başlıktaki ilk sayının kendiliğinden alınması kaldırıldı. Düzenin adı Okan'ınki: **Veri odağı**; İnce şerit adı **Görüntü odaklı**. Karşılaştırma'da (v2) başlıktaki iki rakam yedeği duruyor. |
| Dalga logosu | Logo çizimi Okan'ın. v2'nin "logo uydurulmadı" bıraktığı yer: TechTurco hesap kartında Dalga logosu gösteriliyor, TechTurco kapaklarında imza varsayılan açık (Okan). Erişim kontrolünde logo artık sarı uyarı değil, gri hatırlatma. Hesap kartı mavisi #3E7EC3. |
| Video yüklenince fotoğrafı kapatma | v2'ninki: fotoğraf açık kalır (Üç bant foto+video ister). Kare seçerken Üç bant dışındaki düzenlerde fotoğraf kapanır (Okan'ın amacı: seçilen kare kapak olsun). |
| Okan'ın eski sekme betiği (`groups/cards`), 4 düzenli CIZIM, eski Ayarlar/Katmanlar kartları, enjekte foto kartı | v2'ninki (sekmesiz 3 adım). Okan bunlarda yalnız küçük değişiklik yapmıştı, işlevleri taşındı. |
| `ikiye` ("Yatay görüntü") | v2 gibi `bant`'a yönlenir; fotoğraf yoksa Manşet çizilir ve yatay video başlığın üstünde tam görünür (kadraj otomatik). Okan bu düzeni 17.12'de yeniden adlandırmıştı: ayrı bir düzen isterse geri eklenmeli. **Karar Okan'da.** |
| Durum metni / Reels platform notu | Okan'ın metni; v2'nin güvenli alan notuna "alt 360 px, sağ 150 px" eklendi. |

## Kanıt
- Sistem Chrome + CDP (headless), sunucu 127.0.0.1:8793. Bütün koşularda (masaüstü 1440, telefon 390, video, kapak penceresi, mp4 dışa aktarma, 3×7 kapak) **konsol hatası/uyarısı 0**.
- URL parametreleri: `?marka=okan&yazi&kicker&tasarim=ikiye&rakam&etiket&rakam2&etiket2&kaynak&soru` → gundem, bant, kaAc/kyAc/soAc açık, alanlar dolu.
- Kare seçme: video yüklenince sürgü görünür ("1,00 / 6,00 sn"), 4,2 sn'ye çekince video oraya gidiyor; Video seç gizlenip Videoyu hazırla görünüyor.
- Kapak kontrolü: pencere açılıyor, 3:4 → 1080×1440, 1:1 → 1080×1080; kadrajlı PNG adı `…-1080x1080.png`; ana PNG `Pil ömrü 2 gün uzadı.png`. Kapat çalışıyor.
- MP4: 6 sn test videosu, Üç bant + foto → h264 1080×1920 30 fps + aac, 8,7 sn'de; 0,1/2,5 sn'de bant, 3,6 sn'de yazısız tam video (`reels-kapaklar-v2/_video-kareler.png`).
- Kapaklar: `inceleme-raporlari/tur12/reels-kapaklar-v2/` 3 hesap × 7 düzen = 21 PNG + `_ozet-tum.png` (gözle bakıldı: yazılar kartta, 3:4 ızgara içinde, logo yalnız TechTurco'da), ekran görüntüleri `_masa.png`, `_mob-video.png`, `_mob-pencere.png`, `_pencere-34.png`, `_kirp-34.png`.
- `python3 -m unittest discover -s tests -t .` → 276 test OK (13 atlandı), `tests.test_okan_x` (Reels şablonu testleri dahil) OK.

## Doğrulanamayanlar
- Gerçek iPhone/Instagram uygulama içi tarayıcıda denenmedi; pano kopyalama ve "Kaydet → paylaş" başsız tarayıcıda sınanmadı.
- Test görselleri eski oturumdakiler (Ayasofya fotoğrafı; test videosunda kendi "TRAFİĞİ SİZ" yazısı var, şablonun değil). Kapaklardaki başlık ve sayılar örnektir.
- Erişim/izlenme etkisi ölçülmedi. Akış `CLAUDE.md`'deki Reels şablonu satırı (4 tasarım, `manset` varsayılan) artık eski; ana oturum güncellemeli. Claude'daki yayınlanmış kopya güncellenmedi.
