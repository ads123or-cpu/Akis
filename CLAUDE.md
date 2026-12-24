# Akış — çalışma notu

Genel düzen: `~/Developer/CALISMA-DUZENI.md` (üst model karar verir, alt modeller ayrı dosyalarda uygular, kanıtsız "bitti" yok). Ayrıntılı dosya haritası: `README.md`.

## Ne
Okan'ın haber merkezi: ~770 RSS kaynağı, çok dilli kümeleme, 12 çalışma alanı, Google Trends, güncelleme radarı, Reels konu önerisi. Statik site: https://ads123or-cpu.github.io/Akis/ (depo `ads123or-cpu/Akis`, dal `main`).

## Hat
`fetch_feeds.py` → `masa.py` (eski çıktı, TechTurco paneli okur) → `akis2.py` (`site/data/*.json`) → `build.py` (`index.tpl.html` → `site/index.html`) → `kisisel.py`. GitHub Actions `refresh.yml` yapar; "tekrar" işi ~8 dk bekleyip kendini yeniden başlatır, cron `*/30` yedektir.

## Çalıştırma ve test
- Testler: `python3 -m unittest discover -s tests -t .` (ağsız, birkaç saniye). Kapı testleri: `tests.test_sozlesme tests.test_cikti`.
- Yerel üretim: yukarıdaki sırayla betikleri çalıştır, sonra `python3 tools/yerel_sunucu.py` (port 8765).
- Ekran/ölçüm: `node tools/ekran.mjs ekran <klasör> '<iş-json>'`, `node tools/ekran.mjs olcum`. Canlı için `TABAN=https://ads123or-cpu.github.io/Akis`. Telefon 390px, masa 1440px.
- Yeni kaynak: `tools/kaynak_test.py` ile sına, sonra `sources.json`.

## Yayın
`main`'e push = canlı (push, workflow'u tetikler). **Push Okan'a sorulmadan yapılmaz.** Bot her turda `site/` altına commit atar; push'tan önce `git pull --ff-only`.

## Ortam gerçekleri
- Yerel `site/data/` eski olabilir (git'e girmez); güncel veri canlı `data/*.json`.
- Yerelde erişilen kaynak Actions'tan erişilemeyebilir (403/429); kaynak durumu ilk turdan sonra canlı `data/kaynaklar.json`'da görülür.
- `kume-<alan>.json` sınırı 1100 KB (test_cikti).
- Kişisel ayarlar tarayıcıda (`akis2-ayar` vb. localStorage); anahtar adları değiştirilmez.

## Yapılmayacaklar
- `site/` dosyaları stage edilmez/commitlenmez (bota ait).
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
- Reels şablonu: `araclar/reels-sablonu.html` (kurgu-kit/reels-artifact kopyası, noindex, X ödeme uyarılı); `build.py` onu `site/reels-sablonu.html` yapar (Actions). Akış'tan yalnız Okan modunda bağlanır (haber ayrıntısı, X penceresi, Reels kartı); `?yazi=&marka=&kicker=&tasarim=&rakam=&etiket=&rakam2=&etiket2=&kaynak=&soru=` ile ön dolar. Kapalı başlayan 4 katman: açılış rakamı (tek ya da ikili karşılaştırma), kaynak şeridi, kapanış sorusu, yavaş yakınlaştırma (≤%7); rapor: `inceleme-raporlari/reels-sablon-katmanlar.md`. Hiçbiri açık değilken çıktı kareleri eskisiyle aynı kalmalı. İki kopya (bu ve Claude'daki yayınlanmış sürüm) ayrışabilir: değişikliği ikisine de taşı. **10.12.2026:** 13 eski tasarım kaldırıldı; yenisi `manset` (varsayılan), `ikiye`, `rakam`, `serit`. Çerçeve ve kalıcı marka logosu yok (logo yalnız onay kutusuyla). Altyazı açıkken manşet 3. sn'de çekilir. İzlenmeye etkisi ölçülmedi.

## Zaman penceresi, kaynaklar ve okuma seçenekleri (06.12.2026)
- **Eski haberler:** `kume-<alan>.json` yalnız en önemli ~360 kümeyi tutar (ağırlık sıralaması 14 saat sönümlü); eskiler `eski-<alan>-<a|b|c>.json` yaş bantlarına yazılır (a 0-24 sa, b 24-72 sa, c 72-168 sa; bant başına küme ve 1000 KB sınırı, `ESKI_BANT`/`ESKI_BAYT` `akis2.py`). `kume-<alan>.json` içinde `eski` sayımı vardır; arayüz bantları tembel yükler (`eskiYukle`, 3 gün / 7 gün seçenekleri). Bugün sayfasında 1 sa / 6 sa / 24 sa / 3 gün (`sicak72`). Pencere 168 saattir (`SAAT`).
- **Kaynaklar:** 06.12.2026'da 167 kaynak eklendi, 8 ölü kaynak `aktif:false` + `pasif_neden` oldu (yeni kayıtlarda `dogrulama` zorunlu, bkz. `tests/test_kaynaklar.py`). Yerelden erişilen kaynak Actions IP'sinden 403 verebilir: ilk turdan sonra canlı `data/kaynaklar.json`'a bak.
- **Okuma seçenekleri (Ayarlar > Okuma):** görünüm (12.2026'da yeniden adlandırıldı; anahtarlar aynı) Liste / Başlıklar (`basliklar`, eski ad Yoğun) / Kartlar (`kartlar`, eski ad Izgara; mobilde 2 sütun) / Okuma (`okuma`, eski ad Sakin), yazı boyu (`yazi`), satır aralığı (`satirAra`), okuma genişliği (`genislik`), yazı tipi (`yaziTipi`), özet (`ozet`), görsel boyu, hareketi azalt (`hareket`), rozetleri sadeleştir (`rozetSade`), zamana göre gruplama (`grupla`), okunanları soluklaştırma (`okSoluk`). Hepsi `akis2-ayar` içinde; yeni alan adlarında `okx` geçmez. `.liste` `overflow:hidden` olduğundan grup başlığı (`.zgrup`) sticky yapılmaz.
- **Renk:** dolgu düğmeleri `--vr-d`/`--vr-dy` (koyu temada koyu dolgu + beyaz metin), vurgu "Mercan" artık "Ahududu" (`data-vurgu=mercan` anahtarı aynı). Kontrast ölçümü: `inceleme-raporlari/tur10/renk-denetim.md`. Yeşil vurgu başarı yeşiline çok yakın (Okan kararı bekliyor).

## Reels v3 (07.12.2026)
- **Okan puanı** = hesap uyumu (%60) + editoryal puan (%40) (`okan_puan` `akis2.py`). Hesap uyumu `hesap_uyum.py`: `hesap/okangulesofficial-reels.json` (Instagram herkese açık profilden 68 Reels, okuma 07.12.2026) sınıf bazlı "50 B+ oranı" çarpanı + en yakın geçmiş video benzerliği. **Tahmindir, viral garantisi değildir**; örneklem küçük, korelasyon. Sayı uydurulmaz: yalnız ölçülmüş izlenme kullanılır. Hesap verisi yenilenmedikçe eskir (Instagram'dan yeniden okuyup `hesap/` güncelle).
- Eski kapı (REELS_ESIK=52) adayların %99,7'sini eliyordu; v3'te aday = son 72 sa, ele takılmayan, editoryal ≥25, içerik kapısı ya da uyum ≥62, Okan puanı ≥50. Tek kaynaklı yerli konu `teyit` etiketiyle girer. Kovalar: `yerli_cep`, `panik`, `yabanci`, `gundem` (kota `REELS_KOVA_KOTA`, toplam 150). Yabancı kökenli konu Türk basınında çıksa da yerli sayılmaz (`YABANCI_ISARET`).
- **Araştırılmış konular** `hesap/secilmis-konular.json` (ajanla, kaynak bağlantılı; her öğede `kaynak_url`, `risk`, tarih). Tarihi 14 günden eski (`SECILMIS_OMUR`) ya da tarihi doğrulanamayan öğe listeden düşer; liste elle yenilenir. `acilis_onerisi` soru olamaz (SENARYO.md).
- Arayüz: Reels sayfasında hesap karnesi, kova şeridi, kaynak (Hepsi/Araştırılmış/Haber kümeleri), sıra (Okan puanı/En yeni), "tek kaynaklıyı gizle". Durum anahtarları `S.rkova/rkaynak/rsira/rteyit` (kalıcı değil). `reels.json` ~650 KB (yalnız Reels sayfasında yüklenir).
- Testler: `tests/test_reels_v3.py`, `tests/test_akis2.py` (v3 sözleşmesi), e2e E8 + T3_10.

## Tur 13 (22.12.2026): seçim kalitesi
- **Kaynak temizliği:** 27 kaynak `aktif:false` (ABD magazini/sporu, akademik makale, okunmayan Japonca/İspanyolca). Google Haberler'den gelen çeviri/forum siteleri `ISTENMEYEN_YAYINCI`, haber olmayan sayfa türleri `SPAM_BASLIK` ile kümelemeden önce düşer (`akis2.py`). Yeni spam görülürse önce bu iki listeye bak.
- **Sosyal:** iki liste ayrık, en çok 24'er; aynı gelişme tek kez (`sosyal_konu`, `sosyal_ayni`), marka başına en çok 2. Gerekçe (`neden`) yalnız ölçülen ya da başlıkta görülen şeyi söyler; ölüm/saldırı `hassas:1`.
- **Reels:** `REELS_ILGISIZ` (kulüp dosyası, yatırım turu, parti polemiği) ve `REELS_POT_ALT` elemesi; `reels_fikir.py`'de tekrar eden cebe dokunan konular için hazır planlar. Kartta tek puan "Çekim önceliği"; Okan puanı ayrıntıda.
- **Bugün:** Türkçe basının yazmadığı yabancı yerel haber, soru/SEO ve kesinti listesi tepeye çıkmaz; spor ve eğlence en çok 2'şer.

## Tur 14: Güncellemeler (23.12.2026)
- **Amaç (Okan): "her güncellemeyi görmem gerek."** Güncellemeler sayfası üç görünümdür: **Yeniler** (sürüm başına tek satır, ilk görülme zamanına göre, 14 gün), **Tüm haberler** (özellik ve sızıntı dahil), **Resmî sürümler**. Varsayılan ürün "Tüm ürünler". Bugün'de "Yeni güncellemeler" kutusu manşetin altındadır (`ozet.gunc_yeni`, 48 saat).
- `ekler.py` ürün/tür tanır (`URUN`, `GUNC_DEGIL` dışlar, `KULLANIM` kullanım yazısını yeni sürüm saymaz); ürün başına sınır yok. `guncelleme.py`: `surum_bul`/`surumlere_ayir` (kesin sürüm adı birleşir; One UI/HyperOS/aylık yama yalnız cihazlar örtüşürse birleşir, yeni model dağıtımı gömülmez), `gecmisle_birlestir` → `site/guncelleme-gecmis.json` (14 gün, bot commitler). Sürümün ilk görülme anı aynı dosyada 180 gün saklanır (`surum`): eski sürüm yeni yazıyla "yeni" görünmez; beklenti/sızıntı yazısı bu anı öne çekmez.
- Kural değişince önce gerçek başlığı `tests/test_guncelleme.py`'ye ekle (kaçan ya da yanlış giren).
- **Resmî kayıtlar** (`python guncelleme.py`, Actions'ta `continue-on-error`): XiaomiFirmwareUpdater listesi, App Store TR, Windows 11 tablosu → `site/surumler.json` (son iyi kopya) + `site/data/surumler.json`. **feeds.json'a yazılmaz** (masa.json üzerinden TechTurco paneline sızar). Xiaomi için "paket sunucuda" denir, "dağıtım başladı" denmez.
- `gnu-*` kaynakları Google Haberler sorgusudur; `baslik_deseni` olmadan alakasız haber getirir.
- **TechTurco kaynak değildir**: kayıt silindi, `E.TECHTURCO` toplayıcıdan geleni de eler (`ogeler_kur`, trend haberleri), `test_techturco_kaynak_degil` denetler. "Sosyal > TechTurco" ve paylaşım ayarları paylaşım hedefidir, kalır.

## Tur 15: Keşfet ve platform akışları (24.12.2026)
- **Keşfet sayfası** (`#/kesfet`, `kesfet.py` → `data/kesfet.json`): "Sıra dışı" (başlıkta alışılmadık olgu, 72 saat, en çok 60) + platform sekmeleri. Google Keşfet tahmini değildir, puan gösterilmez; gerekçe yalnız ölçüleni söyler. "Türkçe haberiyle eşleşmedi" = eşleme bulunamadı, "Türkçesi yok" demek değildir. Yeni gürültü görülürse önce gerçek başlığı `tests/test_kesfet.py`'ye ekle, sonra `RED`/`RED2`.
- **Platform kaynakları:** `sources.json`'da `platform` alanı (MSN, Yahoo, Bing, Flipboard, Google Haberler). MSN'in açık akışı yok; Bing Haberler RSS'inde `site:msn.com` sorgusuyla gelir. `platform_coz` (`fetch_feeds.py`) sarmalanmış bağlantıyı açar ve gerçek yayıncıyı yazar: yoksa kopya haber ikinci bağımsız kaynak sayılır, TechTurco/ShiftDelete toplayıcı adıyla geri gelir. Pırıl profilinde sayfa sıradan haber olarak açıktır, paylaşım ve Okan araçları görünmez (E5_T1_08). Bu kaynakların `cat` değeri `tech` yapılmaz (TechTurco paneline doğrudan düşer).

## Dersler
(Okan aynı hatayı ikinci kez söylerse kural buraya eklenir.)

## Tur 12 (18.12.2026)
- Reels şablonu baştan tasarlandı: 3 adımlı akış, 3 hesap kimliği (TechTurco/Gündem/Adana Nabzı), 7 düzen (Üç bant varsayılan, Manşet, Büyük rakam, Karşılaştırma, Haber kartı, Söz, İnce şerit); `ikiye`→Üç bant. Yukarıdaki 10.12 satırı (varsayılan `manset`, 4 katman) eskidi. Raporlar: `inceleme-raporlari/tur12/`.
- Reels şablonu, 22.12.2026 (Okan: "yazılar videonun temelini çok kapatmasın"): videoda başlık en çok 104 px ve 2 satır, yüzün üstünde (y≥300); koyu perde yalnız yazının arkasında. Kapak yazısı büyük kalır; videodan alınan kapakta o da üstte. Rakam+birim ("42.999 TL") bölünmez. Altyazı merkezi y %74,5 (çene altı). Gelişmiş: "Videodaki yazı boyu", "Başlığın yeri". Kontrol listesi yazı alanını ölçer: ≤%20 iyi (bizim eşiğimiz, Instagram ölçüsü değil).
- Yazı sistemi: tek ölçek token'ı, ağırlıklar 400/500/600/700 (650/550 yok). 'Panele kopyala' ve 'Reels fikri' herkese açık, Pırıl'da gizli.
