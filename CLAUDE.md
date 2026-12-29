# Akış — çalışma notu

Ayrıntılı dosya haritası: `README.md`. Bu dosya kural ve gerekçe içindir; eskiyen tasarım kararı silinir, üstüne not eklenmez.

## Okan nasıl kullanıyor (25.12.2026)
- **En çok masaüstünde.** Tasarım önce 1440 px ve üstü için kurulur ve orada bakılır; telefon (390 px) bozulmaz ama belirleyici değildir.
- Akış'ı iş için açar: TechTurco'da ve Okan Gündem'de ne paylaşayım, hangi güncelleme çıktı, ne çekeyim. Genel gündem bunlardan sonra gelir.
- Eski tasarım kararları bağlayıcı değildir; gerekirse baştan kurulur. Verisi, kayıtları, yayın onayı ve gizlilik kuralları ise bağlayıcıdır.

## Ne
Okan'ın haber merkezi: ~770 RSS kaynağı, çok dilli kümeleme, 12 çalışma alanı, Google Trends, güncelleme radarı, Reels konu önerisi. Statik site: https://ads123or-cpu.github.io/Akis/ (depo `ads123or-cpu/Akis`, dal `main`).

## Hat
`fetch_feeds.py` → `masa.py` (eski çıktı, TechTurco paneli okur) → `akis2.py` (`site/data/*.json`) → `build.py` (`index.tpl.html` → `site/index.html`) → `kisisel.py`. GitHub Actions `refresh.yml` yapar; "tekrar" işi ~8 dk bekleyip kendini yeniden başlatır, cron `*/30` yedektir.

## Çalıştırma ve test
- Testler: `python3 -m unittest discover -s tests -t .` (ağsız, birkaç saniye). Kapı testleri: `tests.test_sozlesme tests.test_cikti`.
- Yerel üretim: önce `python3 tools/durum.py` (önceki durumu canlıdan indirir), sonra yukarıdaki sırayla betikleri çalıştır, sonra `python3 tools/yerel_sunucu.py` (port 8765).
- Ekran/ölçüm: `node tools/ekran.mjs ekran <klasör> '<iş-json>'`, `node tools/ekran.mjs olcum`. Canlı için `TABAN=https://ads123or-cpu.github.io/Akis`. Masa 1440 px (asıl), telefon 390 px.
- Yeni kaynak: `tools/kaynak_test.py` ile sına, sonra `sources.json`.

## Yayın
`main`'e push = canlı (push, workflow'u tetikler). **Push Okan'a sorulmadan yapılmaz.** Push'tan önce `git pull --ff-only`.

## Turlar arası durum (29.12.2026)
- `site/` git'te tutulmaz: bot her tur commit atarken depo 4,1 GB'a çıktı. Bot artık normal turda commit atmaz.
- Önceki turun durumu (feeds, ETag, görsel, trend ve güncelleme geçmişi) Actions önbelleğinde taşınır; önbellek yoksa ya da eskiyse `tools/durum.py` canlı siteden alır. İkisi de yoksa tur bilerek durur, geçmiş boşla ezilmez. Bilerek sıfırdan başlamak: Actions'tan elle çalıştır, `sifirdan` işaretle.
- Turdan tura saklanacak yeni dosya üç yere yazılır: `tools/durum.py` `DOSYALAR` ve `refresh.yml`'deki iki `path` listesi (`test_durum` denetler). Dosya canlıda henüz yoksa ilk tur "DURUM YOK" der: önce dosyayı üreten kodu yayınla, bir tur sonra listeye ekle.
- Yayın paketi (`site/`) bu dosyaları içermeye devam eder; TechTurco paneli `/`, `masa.json`, `data/ozet.json`, `data/videolar.json`'u Pages adresinden okur, git'ten okumaz.

## Ortam gerçekleri
- Yerel `site/` eski olabilir (git'e girmez); güncel veri canlı `data/*.json`.
- Yerelde erişilen kaynak Actions'tan erişilemeyebilir (403/429); kaynak durumu ilk turdan sonra canlı `data/kaynaklar.json`'da görülür.
- `kume-<alan>.json` sınırı 1100 KB (test_cikti).
- Kişisel ayarlar tarayıcıda (`akis2-ayar` vb. localStorage); anahtar adları değiştirilmez.

## Yapılmayacaklar
- `site/` dosyaları commitlenmez (`.gitignore`'da).
- Kaynakların `cat` alanı yeniden adlandırılmaz (TechTurco paneli kullanır); `masa.py` davranışı ve `site/index.html` içindeki `id="snap"` bloğu bozulmaz.
- ShiftDelete kaynak olarak kullanılmaz.
- Geliştirici/kod haberi eklenmez (Okan istemiyor; kaynaklar `aktif:false`, başlık süzgeci `GELISTIRICI`).
- Reels puanı viral garantisi gibi sunulmaz; sahte sayı yazılmaz.

## Paylaşım taslağı ve Okan modu (22.11.2026, güncelleme 04.12.2026)
- **Paylaşım herkese açık** (Okan 04.12.2026: "Açık kalsın"): haber satırı, özet, ayrıntı ve kart menüsünden X / X (English) / Facebook taslağı: metin + fotoğrafı kopyala + `x.com/intent/post`. Gönderiyi kullanıcının kendi tıklaması yayınlar.
- **Pırıl profilinde/masasında (`pc:` kimlikleri dahil) paylaşım da Okan araçları da hiçbir koşulda görünmez** (`sosyalPaylasim`, `okx`).
- **Okan modu varsayılan kapalı**, yalnız ek araçları açar: @okangules13 / TechTurco etiketi, Facebook sayfası (Business Suite), Reels şablonu bağlantıları, otomatik X taslakları. Ayar ve taslaklar Okan modunda `akis2-okx*`, dışında `akis-sosyal-*` anahtarlarında. Bayrak ayrı anahtarda (`akis2-okx`), Ayarlar ekranına ya da ayar nesnesine eklenmez. Açmak: cihazda bir kez `…/Akis/?okan=<kod>`; kapatmak: `?okan=kapat`. Depoda yalnız kodun SHA-256'sı (`OKX_HASH`) var; kod Okan'da. Kod kaybolursa yeni kod üret, hash'i değiştir (`python3 -c "import secrets,hashlib;k=secrets.token_urlsafe(9);print(k,hashlib.sha256(k.encode()).hexdigest())"`) ve kodu yalnız Okan'a söyle, depoya yazma.
- Site statik ve herkese açık: **X anahtarı/API belirteci sitede ve depoda tutulmaz** (`tests/test_okan_x.py` denetler). Otomatik gönderim gerekiyorsa ayrı, kapalı bir arka uç gerekir; Okan karar verir.
- Taslak şablondan gelir (`okxTaslak`): sade / özetli / kanca (yer tutuculu) / özel; olgu eklenmez, iddia ise öntakı (`İddia: `) eklenir. Bağlantı ana gönderide değil ilk yanıtta (`okxYanit`).
- Pencerede 3 sekme: Taslak, Taslaklarım (en çok 50, `akis2-okx-taslak`), Ayarlar (`akis2-okx-ayar`: şablon, kaynak biçimi/sayısı, öntak, yanıt metni, UTM). Hepsi bu cihazda; Pırıl'a görünmez.
- Platform seçici X | Facebook (son seçim `akis2-okx-son`). Facebook'un ayarı, taslakları ve kaydı ayrı anahtarlarda (`akis2-okx-fb-*`). Varsayılan Facebook şablonu "Bağlantılı" (başlık + kaynak + bağlantı); bağlantı yalnız TechTurco haberlerinde otomatik eklenir (Google Haberler yönlendirmesi eklenmez). Hedefler: Sayfa = metin panoya + Business Suite `posts/published_posts` (Facebook sayfaya web niyeti sunmuyor); kişisel profil = `sharer.php` + metin panoda (bağlantı satırı çıkarılır). Facebook denetimi ek olarak: madde listesi (TechTurco 20.11.2026 ölçümü: madde listeli 300-600, kancalı kısa 6-32 bin görüntüleme), 450+ karakter, birden fazla emoji.
- "X (English)" platformu (`p==='en'`, anahtarlar `akis2-okx-en-*`): İngilizce şablonlar (`OKE_SABLON`), varsayılan `Source: …`, `Claim: …`, `Full story: {link}`. Taslakta başlık `[Çevir: …]` yer tutucusuyla gelir: çevrilmeden gönderilemez (kırmızı hata); "Başlığı İngilizceye çevir" Google Çeviri'yi açar. Haber zaten İngilizceyse yer tutucu yok. Ek denetim: Türkçe karakter, İngilizce tuzak kalıpları, `claim/reportedly/alleged` ifadesi.
- Otomatik X taslakları (Bugün sayfası, "X taslakları"): kural tabanlı, yapay zekâ ve dış servis yok. Aday: son 24 saat, ≥2 bağımsız kaynak, yabancı dil değil, X için daha önce açılmamış, atlanmamış; "cebe dokunan" anahtar kelimeler öne çıkar; ölüm/şiddet haberleri "hassas konu" etiketi alır. Taslak yalnız başlık + kaynak adı; "Taslaklarıma ekle", "Hepsini ekle", "Aç ve düzenle", "Atla" (`akis2-okx-atla`).
- Kural denetimi (`okxDenetle`): kırmızı hata (yer tutucu, doldurulmamış `{alan}`) varsa "X'te aç" çalışmaz; sarı uyarılar: ana gönderide bağlantı, abartı/etkileşim tuzağı kalıbı, haberin başlık/özetinde olmayan sayı, iddia haberde "iddia" ifadesi yok, tırnak içinde doğrudan alıntı (22.11.2026: "Savaş bizim işimiz" gönderisi "karar yok" bağlamı olmadan çıktı; sözün öncesini/sonrasını kaynaktan oku).
- Fotoğraf: önce doğrudan alınır; haber siteleri CORS'a izin vermezse görsel servisi wsrv.nl denenir (Ayarlar'dan kapatılır; yalnız görselin adresi gider). "Fotoğrafı kopyala" panoya PNG, "Fotoğrafı indir" dosya olarak verir.
- Reels şablonu (`araclar/reels-sablonu.html` → `build.py` → `site/reels-sablonu.html`, noindex) Akış'tan yalnız Okan modunda bağlanır; `?yazi=&marka=&kicker=&tasarim=&rakam=&etiket=&rakam2=&etiket2=&kaynak=&soru=` ile ön dolar.

## Bugün: Okan'ın masası (25.12.2026)
- Yerleşim (masaüstü, üç sütun): TechTurco | Okan Gündem | Yeni güncellemeler + Çek + Google'da şimdi; hesapların altında gündem. Aynı haber sayfada bir kez görünür. Pırıl profilinde hesaplar ve Çek çizilmez.
- Seçim burada yapılmaz: `ozet.masa.tt/og` = `sosyal.json` sırası, `ozet.masa.cek` = `reels.json` (`masa_uret`). Seçim yanlışsa kaynağında düzelt.
- `ozet.sicak[w]` ve `yukselen` yalnız kimlik taşır; tam kart `ozet.kart`'tadır (`test_bugun_masasi`). `masada:1` = o konu masada zaten var.
- **Haberin izi** (`iz`): haberlerin kaç dakika önce yayımlandığı. Saatlik haber hacmi grafiği yapılmaz: akışlar eski haberi düşürdüğü için son saatler yapay olarak şişkin çıkar.
- `one_cikanlar`: ilk üç sıra spor, eğlence ve yalnız Adana haberi olmaz; az kaynaklı konu sona kalır.

## Seçim kuralları
- **Yanlış giren ya da kaçan bir haber görülürse önce gerçek başlığı teste yaz, sonra kuralı değiştir** (`test_akis2`, `test_guncelleme`, `test_kesfet`, `test_ekler`).
- **Kümeleme belirlenimcidir:** aday sıralarında eşitlik açıkça bozulur; `Counter.most_common` küme (set) dolaşımına bağlı kalır ve aynı veri her turda farklı kümelenir (`test_kumeleme_tohumdan_bagimsiz`).
- Kaynak temizliği: `ISTENMEYEN_YAYINCI` ve `SPAM_BASLIK` (`akis2.py`), kümelemeden önce düşer. Yeni kaynakta `dogrulama` zorunlu; pasif kaynağa `pasif_neden` yazılır.
- **Sosyal:** iki liste ayrık, en çok 24'er, marka başına en çok 2, aynı gelişme bir kez (`sosyal_ayni`). Gerekçe (`neden`) yalnız ölçülen ya da başlıkta görülen şeyi söyler; ölüm/saldırı `hassas:1`.
- Zaman penceresi 168 saat (`SAAT`). `kume-<alan>.json` en önemli ~360 konu; eskiler `eski-<alan>-<a|b|c>.json` bantlarında, arayüz tembel yükler.

## Güncellemeler
- **Amaç (Okan): "her güncellemeyi görmem gerek."** Görünümler: Yeniler (sürüm başına tek satır, ilk görülme zamanına göre, 14 gün), Tüm haberler, Resmî sürümler. Yeniler küçük `guncelleme-yeni.json`'dan açılır; `guncellemeler.json` yalnız Tüm haberler'de iner.
- `ekler.py` ürün/tür tanır (`URUN`, `GUNC_DEGIL`, `KULLANIM`); ürün başına sınır yok. `guncelleme.py` kesin sürüm adını birleştirir, sürüm adı yazmayan aynı gelişmeyi `ayni_gelisme` ile toplar; One UI/HyperOS/aylık yama yalnız cihazlar örtüşürse birleşir.
- `site/guncelleme-gecmis.json`: 14 günlük geçmiş ve sürümün ilk görülme anı (180 gün); eski sürüm yeni yazıyla "yeni" görünmez, sızıntı yazısı bu anı öne çekmez.
- Resmî kayıtlar (`python guncelleme.py`): XiaomiFirmwareUpdater, App Store TR, Windows 11 tablosu → `site/surumler.json`. **feeds.json'a yazılmaz** (TechTurco paneline sızar). Xiaomi için "paket sunucuda" denir, "dağıtım başladı" denmez.
- `gnu-*` kaynakları Google Haberler sorgusudur; `baslik_deseni` şarttır.
- **TechTurco kaynak değildir**; toplayıcıdan geleni de `E.TECHTURCO` eler. "Sosyal > TechTurco" paylaşım hedefidir, kalır.

## Keşfet ve platformlar
- `kesfet.py` → `data/kesfet.json`: "Sıra dışı" (72 saat, en çok 60) + platform sekmeleri. Google Keşfet tahmini değildir, puan gösterilmez. "Türkçe haberiyle eşleşmedi" = eşleme bulunamadı, "Türkçesi yok" değil.
- `sources.json` `platform` alanı: MSN (Bing Haberler RSS'inde `site:msn.com`), Yahoo, Bing, Flipboard, Google Haberler. `platform_coz` gerçek yayıncıyı yazar; yoksa kopya haber bağımsız kaynak sayılır. Bu kaynakların `cat` değeri `tech` yapılmaz (TechTurco paneline düşer).

## Reels
- **Okan puanı** = hesap uyumu (%60) + editoryal puan (%40). Hesap uyumu `hesap/okangulesofficial-reels.json`'daki ölçülmüş 68 Reels'ten (okuma 07.12.2026) gelir. Tahmindir, viral garantisi değildir; veri yenilenmedikçe eskir.
- Aday: son 72 sa, editoryal ≥25, içerik kapısı ya da uyum ≥62, Okan puanı ≥50, `REELS_POT_ALT`/`REELS_ILGISIZ` elemesi. Tek kaynaklı yerli konu `teyit` etiketi alır. Kotalar `REELS_KOVA_KOTA`.
- `hesap/secilmis-konular.json`: elle araştırılmış konular; 14 günden eskisi düşer. `acilis_onerisi` soru olamaz.
- **Şablon** (`araclar/reels-sablonu.html`): 3 hesap kimliği, 7 düzen (varsayılan Üç bant). Videoda başlık en çok 104 px ve 2 satır, yüzün üstünde (y≥300); perde yalnız yazının arkasında; rakam ve birim bölünmez; altyazı merkezi y %74,5. Derinlik kapağında başlık sığmazsa görüntü yalnız o kapakta aşağı alınır (`kaydirSiniri`); poz kaydırıcısı değişmez, baş kesikse kapak açılmaz. Yazı alanı ≤%20 bizim eşiğimizdir, Instagram ölçüsü değil. İki kopya (bu ve Claude'da yayınlanan) birlikte güncellenir.

## Arayüz
- Görünümler: Liste / Başlıklar / Kartlar / Okuma; okuma ayarları `akis2-ayar` içinde. Yeni ayar adlarında `okx` geçmez. Yeşil vurgu başarı yeşiline çok yakın (Okan kararı bekliyor). `.liste` `overflow:hidden` olduğundan `.zgrup` sticky yapılmaz.
- Yazı ağırlıkları 400/500/600/700. Dolgu düğmesi `--vr-d`/`--vr-dy`. Renkler token'dan gelir; açık ve koyu temada bakılır. Telefonda dokunma hedefi ≥44 px.
- Kaynak: yerelden erişilen Actions'tan 403 verebilir; ilk turdan sonra canlı `data/kaynaklar.json`'a bak.
- 'Panele kopyala' ve 'Reels fikri' herkese açık, Pırıl'da gizli.

## Dersler
- 25.12.2026: Okan aynı memnuniyetsizliği birkaç kez söyledi ("halen memnun değilim"). Üst üste küçük ekleme yerine sayfanın ne işe yaradığından başla.
