# Akış

Haber merkezi + Google Trends + güncelleme radarı + Reels konu keşfi. GitHub Actions kaynakları çeker, GitHub Pages yayınlar. Arayüz canlı değildir: üstteki saat **son başarılı veri üretimini** gösterir.

## Ekranlar (Akış 3, 2026-11-10)
- **Bugün:** Okan'ın masası. TechTurco ve Okan Gündem için paylaşılacak haberler, yeni güncellemeler (48 saat), çekilecek Reels konuları ve Google'da yükselen aramalar; altında gündem (1/6/24 sa, 3 gün) ve her haberin izi (hangi anda kaç haber yazıldı). Masaüstünde üç sütun, telefonda hesap seçici. Pırıl profilinde hesaplar ve Reels görünmez.
- **Akış:** 13 çalışma alanı. Zaman, dil, kaynak, bağımsız kaynak sayısı ve alt konu süzgeçleri. Önemli / En yeni sıralama. Satırdaki özet düğmesi metni yerinde açar. Ayrıntılar ve kaynak bağlantısı bu alandan erişilebilir.
- **Trendler:** Google Trends (TR, ABD, BK, Almanya, Fransa, Japonya, Kore). Hacim, başlangıç saati, hacim seyri, Google'ın gösterdiği haberler, Akış'taki eşleşen konu, "Bizde yok / az" süzgeci, son 48 saatte sönenler.
- **Güncellemeler:** iOS, Android, One UI, HyperOS, Windows, WhatsApp, Instagram, Chrome, ChatGPT, Gemini, Claude… ürün bazında; tür: Yayında / Yeni özellik / Arayüz / Beta / Güvenlik / Sızıntı.
- **Keşfet:** gündemin dışında kalan sıra dışı haberler (`kesfet.py`) ve MSN, Yahoo, Bing, Flipboard, Google Haberler üzerinden gelen haberler.
- **Videolar:** TechTurco ve Okan Güleş Gündem için YouTube (72 saat) ve Bluesky (7 gün) akışı. Dil, platform ve yayıncı süzgeçleri, kaynak gönderisi ve kaydetme. Okan modunda doğru markayla Reels şablonunu açar. Bluesky hesapları `sosyal_video.py` içinde düzenlenir.
- **Reels:** son 24 saat için çekim radarı, hesap karnesi (@okangulesofficial ölçülmüş geçmişi), Okan puanı, elle araştırılmış konular, açılış ve çekim planı. Radarda Türkiye ve dış basın doğrudan yayıncı üzerinden sayılır. Son 6 saat önceki 6 saatle karşılaştırılır. Eşleşen etkin Google Trends terimleri kaynaklarıyla gösterilir. Hesap uyumu ayrı görünür. Çekim önceliği en fazla dört farklı açı içerir. Tek kaynak, söylenti ve hassas haberler teyit listesinde kalır.
- **Kayıtlı:** iş akışı durumu (Yeni konu … Yayınlandı), notlar, JSON dışa/içe aktarma. **Kaynaklar:** durum, süzgeç, yeni kaynak taslağı.
- **Ayarlar:** sistem/açık/koyu tema, yüzey paleti ve vurgu rengi, liste görünümü, görseller ve takip kelimeleri. Görünüm menüsünden tema da değiştirilebilir.
- Kişisel her şey tarayıcıda (localStorage); eski anahtarlar korunur (`akis-kayit/okundu/gizli/ziyaret`, `akis2-not/durum/ayar`).

Haber satırı, özet ve ayrıntıdan X veya Facebook taslağı açılır. Okan modu, TechTurco Business Suite ve otomatik X taslaklarına erişim sağlar. Pırıl profilinde paylaşım taslağı gizlidir. X taslağına haber fotoğrafı, ilişkili kaynak görselleri ve cihazdan seçilen fotoğraflar eklenebilir. Bir taslak en çok dört fotoğraf alır. X metni hazır açar. Fotoğraflar Akış’tan kopyalanıp X’in gönderi kutusuna yapıştırılır veya X’in medya seçicisinde eklenir.

## Dosyalar
| Dosya | İş |
|---|---|
| `sources.json` | Kaynak listesi. Eski alanlar (`id,name,lang,cat,url,plat`) + `calisma, tip, ulke, oncelik, nitelik, aktif, dogrulama`. |
| `fetch_feeds.py` | Kaynakları çeker: ETag/Last-Modified (304), zaman aşımı, devre kesici, spam ve ShiftDelete süzgeci, yanıt süresi. → `site/feeds.json`, `site/kaynak-durum.json` |
| `tools/durum.py` | Turdan tura taşınan durum dosyaları: Actions önbelleği eksik ya da eskiyse canlı siteden tamamlar. `site/` git'te tutulmaz. |
| `masa.py` | **Eski** kümeleme/Reels çıktısı (`site/masa.json`). TechTurco paneli okur; davranışı değişmedi. |
| `ekler.py` | Google Trends (ht: alanları, `site/trend-gecmis.json` ile ilk görülme/tepe/seri, haber kümesiyle eşleştirme, "bizde yok") ve Güncelleme Radarı (ürün + güncelleme ifadesi aynı başlıkta yakın geçmeli). → `site/data/trendler.json`, `guncellemeler.json` |
| `guncelleme.py` | Güncellemeleri sürüm başına toplar, 14 günlük geçmişi tutar (`site/guncelleme-gecmis.json`); tek başına çalışınca Xiaomi paketi, App Store ve Windows sürüm kayıtlarını okur → `site/data/surumler.json` |
| `akis2.py` | **Yeni** hat: çok dilli kümeleme, bağımsız kaynak sayımı, çalışma alanları, sıcak/yükselen, Reels v2, kaynak durumları. → `site/data/*.json` |
| `hesap_uyum.py` + `hesap/` | Reels hesap uyumu: `okangulesofficial-reels.json` (ölçülmüş 68 Reels) ve `secilmis-konular.json` (araştırılmış konular, 14 gün ömürlü). |
| `index.tpl.html`, `build.py` | Arayüz. `site/index.html` içindeki `id="snap"` bloğu **yalnız TechTurco paneli içindir**; arayüz onu okumaz, `data/*.json` dosyalarını yükler. |
| `tools/kaynak_test.py` | Aday kaynağı gerçekten sınar (HTTP, RSS/Atom ayrıştırma, ≥3 tarihli kayıt, ≤45 gün, mevcutlarla kopya oranı). |
| `tools/kaynak_birlestir.py`, `tools/adaylar*.py` | Test sonucuna göre `sources.json`'a ekleme. |
| `tools/yerel_sunucu.py`, `tools/ekran.mjs` | gzip'li yerel önizleme; ekran görüntüsü ve performans ölçümü (Chrome DevTools Protocol). |
| `tests/` | `python3 -m unittest discover -s tests -t .` |

## Veri akışı (parçalı)
İlk açılış: `index.html` + `data/ozet.json` (+ arkadan `data/trendler.json`). Diğerleri tembel: `data/guncelleme-yeni.json` (Güncellemeler > Yeniler), `data/guncellemeler.json` (yalnız Tüm haberler), `data/kume-<alan>.json`, `data/reels.json`, `data/kaynaklar.json`, `data/indeks.json` (ilk aramada). `site/data/` git'e girmez (`.gitignore`); her turda üretilir ve yayın paketine girer.

Akış’ta bir kaynak seçilince `data/kaynak/<id>.json` açılır. Bu dosya genel alan sıralamasında kaçıncı olduğuna bakmadan kaynağın son 25 konu kümesini, kaynağın kendi başlığı ve bağlantısıyla gösterir.

## Kalıcı kaynak değişikliği
Statik sayfada “kaydet” yoktur. Yeni kaynak: `tools/kaynak_test.py` → `sources.json` → ana dala gönder → Actions çeker. Kaynak ShiftDelete kullanılmaz (çekim aşamasında süzülür).

## Kural ve sınırlar
- Aynı olayı anlatan haberler tek konuda; **bağımsız kaynak** sayısı kurum başınadır, ajans kopyaları ve aynı bültenden türeyenler bire iner.
- Farklı dillerdeki haberler ortak varlık sözlüğü (ülke, lider, şirket) **ve** ortak sayı/çok seyrek özel adla birleşir; yalnız başlık benzerliğiyle farklı olay birleştirilmez.
- Reddit/topluluk/trend kaynakları doğrulanmış haber sayılmaz, yalnız erken sinyaldir.
- Reels puanı tahmini editoryal değerlendirmedir (kural tabanlı), viral garantisi değildir.
- Güncelleme sıklığı: zincirleme yeniden başlatma ile ölçülen aralık ≈ 9 dk (cron `*/30` yedektir). Daha sık çekim için önce Actions süre/limit ölçümü gerekir; yapılmadı.
