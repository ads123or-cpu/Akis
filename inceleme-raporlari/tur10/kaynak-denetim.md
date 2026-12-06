# Kaynak denetimi - tur 10 (06.12.2026)

Kapsam: `sources.json` (972 kayıt, 879 aktif, 93 pasif), canlı `site/data/kaynaklar.json` (üretim 06.12.2026 17:06 UTC). Salt okunur denetim; `sources.json` değiştirilmedi.

## 1. Alan bazında kapsam (aktif kaynaklar)

Sağlıklı = durum "aktif" ve son haber en çok 7 gün önce. TR web = Türkçe, doğrudan RSS (Google Haberler ve YouTube hariç). TR alan adı = o alanda farklı Türkçe site sayısı. Birinci el = resmi kurum, şirket duyurusu, ajans, uluslararası kurum, bilimsel, kamu yayıncısı, yerel. Aday: bu turda test edilen yeni kaynak (içinde TR).

| Alan | Aktif | Sağlıklı | TR toplam | TR web | TR alan adı | Google Haberler | YouTube | Birinci el | TR birinci el | 72 sa haber | Aday (TR) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tekno | 309 | 298 | 68 | 21 | 21 | 83 | 18 | 17 | 2 | 3853 | +18 (+9) |
| gundem | 169 | 167 | 93 | 55 | 35 | 32 | 23 | 19 | 4 | 3207 | +18 (+6) |
| eglence | 55 | 51 | 19 | 9 | 7 | 8 | 6 | 3 | 1 | 796 | +25 (+12) |
| bilim | 51 | 49 | 20 | 13 | 13 | 6 | 8 | 29 | 6 | 421 | +28 (+3) |
| ekonomi | 41 | 39 | 23 | 19 | 19 | 3 | 3 | 5 | 1 | 607 | +26 (+11) |
| spor | 39 | 39 | 24 | 10 | 10 | 12 | 6 | 4 | 1 | 684 | +22 (+7) |
| siber | 38 | 36 | 10 | 3 | 3 | 7 | 1 | 8 | 0 | 204 | +16 (+1) |
| savunma | 35 | 34 | 14 | 4 | 4 | 13 | 0 | 1 | 0 | 368 | +18 (+6) |
| yz | 34 | 32 | 8 | 2 | 2 | 8 | 6 | 9 | 0 | 282 | +7 (+0) |
| oyun | 33 | 30 | 11 | 4 | 4 | 3 | 8 | 3 | 0 | 411 | +21 (+8) |
| siyaset | 32 | 31 | 13 | 2 | 2 | 13 | 0 | 10 | 0 | 465 | +12 (+1) |
| oto | 31 | 27 | 16 | 8 | 8 | 4 | 5 | 0 | 0 | 332 | +10 (+1) |
| adana | 12 | 12 | 12 | 9 | 9 | 2 | 1 | 7 | 7 | 198 | +7 (+7) |

## 2. Bulgular

- **Genel sağlık:** 859 kayıt "aktif", 6 "güncellenmiyor", 5 "yavaş", 5 "erişim engelli", 2 "beklemede", 2 "hata", 93 pasif. Aktif 879 kaynağın 23'ü sorunlu (bölüm 3).
- **Türkçe doğrudan RSS en zayıf alanlar:** yz (2 site: turkiye.ai, teknoblog-yz), siyaset (2), siber (3), savunma (4), oyun (4), adana (9 ama çoğu ulusal akış). Bu alanların Türkçe kaynaklarının çoğu Google Haberler sorgusu; yani tek tek siteler değil, aracı katman.
- **Türkçe birinci el (resmi kurum / şirket duyurusu) neredeyse yok:** siber, savunma, yz, oyun, oto, siyaset alanlarında 0. Resmi kurum sitelerinin çoğunun (AFAD, TCMB, TÜİK, SPK, BDDK, MEB, bakanlıklar, Seyhan/Çukurova/Ceyhan belediyeleri, Adana Valiliği, Çukurova Üni.) RSS'i ya yok ya da 404 / boş ("3 kayıttan az") döndürüyor; bu turda doğrulanabilen resmi RSS bulunamadı (TÜBİTAK hariç). Google Haberler `site:` sorguları sayfa başlığı döndürüp haber üretmediği için önerilmedi.
- **Adana:** 12 aktif kaynak, resmi kurum/belediye/valilik yok. `gunaydin-adana` ulusal Günaydın akışı (Adana'ya özgü değil). `adanahaber-net` 72 saatte 2 haber, `yt-adana-bb` 72 saatte 0. Bölge (Hatay, Osmaniye, Kozan) yerel haberi yok. Bu turda 7 gerçek yerel aday bulundu (bölüm 4); Mersin/Antalya/ulusal akış yayınlayan "yerel" siteler (mersinhaber, cukurovagazetesi, dokuz8haber, yesilafsin vb.) içerik yerel olmadığı için elendi.
- **Tekil/ulusal ajans bağımlılığı:** gündem alanında 55 TR web kaynağı var ama büyük kısmı aynı ajans akışını (AA/İHA/DHA) kopyalıyor; kümeleme bağımsız kaynağı bire indiriyor. Yeni gündem adayları (haber7, Türkiye Gazetesi, Aydınlık, Haber1, TGRT, Artı Gerçek, Sputnik Türkçe) bağımsız sayım için mevcut kümelere katkı verir. İHA, DHA, ANKA RSS'i yok/403/404.
- **Bölge dışı alanlar iyi:** tekno (298 sağlıklı), gündem (167). Okan'ın "az" dediği alanlar en çok eglence/oyun/oto/savunma/siber/yz/bilim/ekonomi/spor (Türkçe doğrudan) ve adana.
- **Erişim engeli riski:** 20 kayıtta 403, 16'sında 429 geçmişi var (Reddit/GitHub vb. pasif). Yerelde çalışan bir adres Actions IP'sinden 403 verebilir (kapatılan 18 kayıt böyle: technopat, teknoseyir, halktv, t24...). Aday testleri yerel makineden yapıldı; ilk Actions turundan sonra `kaynaklar.json` ile yeniden doğrulanmalı.
- **Sessiz ama aktif (7-30 gün):** goodnews (10 gün), gzt-ent (8), yt-mkbhd (8), yt-cnnturk (9), tumblr-staff (29, 429), ms-blog (18), y-welivesecurity (17), crisisgroup (15), mandiant (17), googleblog-pixel (25), mobidictum-tr (9), otopark (16), yt-oyungezer (17), yt-togg (11), yt-anthropic (16), yt-ai-explained (16), gn-site-baykar (10), oneplus-community (9), gn-tr-xiaomi (9).

## 3. Ölü / sorunlu aktif kaynaklar (23)

| id | Ad | Alan | Dil | Durum | HTTP | Son haber (gün) | Ardışık hata | Not | Önerilen eylem |
|---|---|---|---|---|---|---|---|---|---|
| gelecekbilimde | Gelecek Bilimde | bilim | tr | aktif | 200 | None | 0 | - | Hiç haber üretmedi: adres/ayrıştırıcıyı kontrol et ya da pasifleştir |
| macobserver | Mac Observer | tekno | en | aktif | 403 | 0 | 1 | HTTP Error 403: Forbidden | Actions 403 (durum aktif ama haber72=0); pasifleştir |
| win-neowin | Neowin | tekno | en | aktif | 403 | 0 | 1 | HTTP Error 403: Forbidden | Actions 403 (durum aktif ama haber72=0); pasifleştir |
| coindesk | CoinDesk | ekonomi | en | beklemede | 429 | 2 | 7 | HTTP Error 429: Too Many Requests | İzle (429 süresi dolunca yeniden denenir); coindesk/tumblr-staff pasifleştirilebilir |
| tumblr-staff | Tumblr Staff | eglence | en | beklemede | 429 | 29 | 1 | HTTP Error 429: Too Many Requests | İzle (429 süresi dolunca yeniden denenir); coindesk/tumblr-staff pasifleştirilebilir |
| arabam-blog | Arabam.com Blog | oto | tr | erisim-engelli | 403 | None | 16 | HTTP Error 403: Forbidden | Pasifleştir (aktif:false, pasif_neden: Actions 403) |
| br-macmagazine | MacMagazine | tekno | pt | erisim-engelli | 403 | 3 | 9 | HTTP Error 403: Forbidden | Pasifleştir (aktif:false, pasif_neden: Actions 403) |
| fr-01net | 01net | tekno | fr | erisim-engelli | 403 | 2 | 7 | HTTP Error 403: Forbidden | Pasifleştir (aktif:false, pasif_neden: Actions 403) |
| pureinfotech | Pureinfotech | tekno | en | erisim-engelli | 403 | 2 | 7 | HTTP Error 403: Forbidden | Pasifleştir (aktif:false, pasif_neden: Actions 403) |
| sammobile | SamMobile | tekno | en | erisim-engelli | 403 | 5 | 10 | HTTP Error 403: Forbidden | Pasifleştir (aktif:false, pasif_neden: Actions 403) |
| crisisgroup | International Crisis Group | siyaset | en | guncellenmiyor | 304 | 15 | 0 | - | Pasifleştir ya da 1 hafta izle |
| mandiant | Google Cloud Threat Intelligence | siber | en | guncellenmiyor | 200 | 17 | 0 | - | Pasifleştir ya da 1 hafta izle |
| ms-blog | Microsoft Blog | tekno | en | guncellenmiyor | 304 | 18 | 0 | - | Pasifleştir ya da 1 hafta izle |
| otopark | Otopark.com | oto | tr | guncellenmiyor | 200 | 16 | 0 | - | Pasifleştir ya da 1 hafta izle |
| y-welivesecurity | ESET WeLiveSecurity | siber | en | guncellenmiyor | 200 | 17 | 0 | - | Pasifleştir ya da 1 hafta izle |
| yt-dave2d | Dave2D | tekno | en | guncellenmiyor | 200 | 31 | 0 | - | 31 gün video yok; pasifleştir |
| fintechtime | Fintechtime | ekonomi | tr | hata | None | 1 | 5 | <urlopen error [Errno 101] Network is unreachable> | Ağa erişilemedi (geçici olabilir); 3 turda düzelmezse pasifleştir |
| gercekbilim | Gerçek Bilim | bilim | tr | hata | 415 | 2 | 5 | HTTP Error 415: Unsupported Media Type | 415: istemci başlığı sorunu; adresi dene (feed/ yerine /rss) ya da pasifleştir |
| auto-teslarati | Teslarati | oto | en | yavas | 304 | 0 | 0 | - | İzle; haber akıyorsa bırak |
| cn-geekpark | 极客公园 | tekno | zh | yavas | 200 | 0 | 0 | - | İzle; haber akıyorsa bırak |
| dailymail | Daily Mail | eglence | en | yavas | 200 | 0 | 0 | - | İzle; haber akıyorsa bırak |
| oyungezer | Oyungezer | oyun | tr | yavas | 200 | 2 | 0 | - | İzle; haber akıyorsa bırak |
| wapo | Washington Post | gundem | en | yavas | 200 | 0 | 0 | - | İzle; haber akıyorsa bırak |

Özet: erişim-engelli 5 (sammobile, fr-01net, br-macmagazine, arabam-blog, pureinfotech), güncellenmiyor 6 (ms-blog, y-welivesecurity, crisisgroup, mandiant, otopark, yt-dave2d), hata 2 (gercekbilim, fintechtime), beklemede 2 (coindesk, tumblr-staff), yavaş 5 (wapo, dailymail, auto-teslarati, oyungezer, cn-geekpark), durum aktif ama 403 / hiç haber yok 3 (win-neowin, macobserver, gelecekbilimde). Ayrıca 87 aktif kaynakta son 72 saatte 0 haber var; çoğu düşük sıklıklı kurum/YouTube/Google Trends kaynağı olduğundan ölü sayılmadı.

## 4. Yeni kaynak adayları

Dosya: `inceleme-raporlari/tur10/kaynak-adaylari.json` (sources.json şeması + `test`). **228 aday**, hepsi `tools/kaynak_test.py` ile geçti (>=3 kayıt, >=3 tarihli, başlıklı, son haber en çok 7 gün, mevcut akışlarla ortak bağlantı <%60) ve `sources.json` ile id/URL (kanonik) çakışması yok. ShiftDelete, X/Reddit, geliştirici/kod kaynağı yok; `cat` değerleri mevcutlardan (tr, world, tech, sci, eco, sport, auto, ent).

| Alan | Aday | Türkçe |
|---|---|---|
| bilim | 28 | 3 |
| ekonomi | 26 | 11 |
| eglence | 25 | 12 |
| spor | 22 | 7 |
| oyun | 21 | 8 |
| gundem | 18 | 6 |
| tekno | 18 | 9 |
| savunma | 18 | 6 |
| siber | 16 | 1 |
| siyaset | 12 | 1 |
| oto | 10 | 1 |
| adana | 7 | 7 |
| yz | 7 | 0 |

Aday sayısı yöntem: 556 aday (Google Haberler kaynak alan adlarından keşif + bilinen RSS yolları + sayfa içi `<link rel=alternate>` keşfi) tek tek denendi; çalışan 305 içinden konu dışı, ulusal akışı "yerel" diye sunan, sayfa başlığı döndüren, geliştirici yönelimli ve kopya olanlar elendi.

### Alanlara etkisi

- **Adana (+7):** Objektif Adana, Kozan Ekspres, Yüreğir Belediyesi (resmi), Akdeniz Gazetesi (Osmaniye), 8 Gün Haber ve Son Dakika Hatay (Hatay), Adana ekonomi (GN). Yerel/resmi kapsam 12 -> 19.
- **Savunma (+18, TR +6):** SSBülten, Envanter Medya, Savunma Hattı, Tabya Dijital, EHA Medya, Hava Sosyal Medya; ayrıca Army/Airforce/Naval Technology, USNI, Defense Daily, Defence24, Task & Purpose vb. TR doğrudan site 4 -> 10.
- **Oyun (+21, TR +8):** Oyun Günlüğü, Konsol Köşesi, Atarita, TurkMMO, Gamereactor TR, Gamer.com.tr, Google Haberler espor/PS5. TR doğrudan 4 -> 10.
- **Ekonomi (+26, TR +11):** CNBC-e, Ekonomi Gazetesi, Forbes Türkiye, Ekonomist, HBR Türkiye, Doviz.com, FXStreet TR, Enerji Günlüğü, Bitcoin Sistemi, Koinmedya, Euronews TR; BIS, WTO, The Block, OilPrice vb.
- **Tekno (+18, TR +9) / Yapay zeka (+7):** Hardware Plus, Teknoloji Turu, Teknoport, Pembe Teknoloji, Yeşil Robot, BT Haber, Girişim Haber, ÇözümPark; AI için Import AI, Last Week in AI, One Useful Thing, Exponential View, The Batch, Microsoft AI, Analytics India. Türkçe yz doğrudan kaynak hâlâ zayıf: Webrazzi/DonanımHaber/LOG yz kategori akışları 404 ya da mevcutla kopya.
- **Spor (+22, TR +7):** TRF1, Basket Dergisi, Voleybol Plus, Medya Siyah Beyaz, GN basket/voleybol/F1; Eurohoops, Cyclingnews, RaceFans, The Race, Crash.net, Kicker, AS, MMA Fighting, UFC vb. Kulüp siteleri (Fenerbahçe, Galatasaray, Beşiktaş, Trabzonspor), Sporx, Fanatik, TFF RSS vermiyor.
- **Eğlence (+25, TR +12):** Edebiyat Haber, Sinetopya, Beyazperde, Magazin Name, Ekranom, Oggusto, Dizi Doktoru, Altyazı, Arkitera, ATV; Collider, /Film, NME, Consequence, AV Club vb.
- **Bilim (+28, TR +3):** TÜBİTAK (resmi), Sağlık Aktüel, Kayıp Rıhtım; NASASpaceflight, Spaceflight Now, Planetary Society, Science News, Carbon Brief, Mongabay, STAT, BMJ, NEJM, eLife, JPL, ESO, FDA, ECDC vb. TR bilim zayıf kalıyor (Popular Science TR, Açık Bilim, Kozmik Anafor 7 günden eski ya da TLS hatası).
- **Siber (+16, TR +1):** Graham Cluley, Troy Hunt, CrowdStrike, Securelist, Proofpoint, CyberScoop, Rapid7, DataBreaches, heise Security, NCSC-NL, CERT-FR, CERT-EU; Türkçe siber (USOM, BGA, SDE, Siber Vatan) RSS yok/boş. TR GN "siber dolandırıcılık" önerildi.
- **Gündem (+18) / Siyaset (+12):** Haber7, Türkiye Gazetesi, Aydınlık, Haber1, TGRT, Artı Gerçek, Sputnik Türkçe; UPI, CGTN, CNA, Dawn, Hindustan Times, Moscow Times, Meduza, RFE/RL, RFA, Global Voices, ProPublica, PBS NewsHour, The Conversation, Bellingcat, Balkan Insight, Responsible Statecraft, Just Security, The Diplomat, Asia Times, UK MoD...
- **Oto (+10, TR +1):** Türkçe doğrudan oto RSS bulunamadı (Motor1 TR test, Otomobil Günlüğü, Oto Haber: boş/404). Yabancı: What Car, TopSpeed, CarBuzz, CarExpert, Paul Tan, CnEVPost, L'argus, Caradisiac, Motor.es; GN otomobil fiyat/ÖTV (TR).

## 5. Elenen / çalışmayan başlıca denemeler

- RSS vermeyen resmi kurumlar (404 / "3 kayıttan az"): Adana Büyükşehir, Seyhan, Çukurova, Ceyhan, Yüreğir hariç belediyeler, Adana Valiliği, Çukurova Üni., ADASO, CKA, AFAD, TCMB, TÜİK, SPK, BDDK, Hazine ve Maliye, Enerji, Sağlık, MEB, YÖK, ÖSYM, USOM, MGM, İBB/Ankara/İzmir BB, SSB, MSB.
- 403 / TLS / bağlantı hatası: İHA, Milli Gazete, Adana Toros Gazetesi, Gezginler, Fenerbahçe/Beşiktaş/Trabzonspor, Motosiklet Dergisi, RFI Türkçe, Ahval (ağ), Çukurova Flaş (sertifika), Kozmik Anafor/Bilim Fili/Yapay Zeka Türkiye (TLS).
- 404: DHA, ANKA, Sporx, Fanatik, beIN, TFF, Fotospor, Goal TR, Maçkolik, TV100, Memurlar, T24 ailesi, Gazete Oksijen.
- Elenen çalışan ama uygun olmayan: aynı AA/İHA akışını yayan "yerel" siteler, genel akışlı sanayi/ticaret siteleri, sayfa başlığı döndüren Google Haberler `site:` sorguları (Adana Bel., Valilik, ÇÜ, AFAD, MGM, SSB, TUSAŞ, ASELSAN, BTK, TÜİK, TCMB), geliştirici yönelimli (Epic/Unreal, Synced yorum akışı), mevcutla özdeş (NASA APOD, UK Gov News = MoD).

## 6. Önerilen eylem

1. Bölüm 3'teki 5 "erişim-engelli" + win-neowin, macobserver + yt-dave2d + 6 "güncellenmiyor" kaydı `aktif:false` yapılsın (pasif_neden ile). Beklemede olan coindesk/tumblr-staff izlensin. gelecekbilimde, gercekbilim, fintechtime için adres düzeltmesi dene.
2. `kaynak-adaylari.json` içinden önce Türkçe ve birinci el olanlar (adana, savunma, oyun, ekonomi, tekno, eglence, spor TR) `tools/kaynak_birlestir.py` düzeniyle eklenebilir; hepsi `dogrulama.durum=gecti` ile eklenmeli. Yabancı adaylar için tek seferde 228 eklemek yerine alan başına en fazla ~10 (örn. savunma, siber, bilim, ekonomi) önerilir; aksi hâlde yabancı kaynak payı artar ve Türkçe öncelikli kullanım gölgelenir.
3. Eklemeden sonra ilk Actions turunda `data/kaynaklar.json` ile 403/429 kontrolü yapılsın; 3 turda hata veren aday pasifleştirilsin.
4. Okan modu için ek: Türkçe yz, siber ve oto doğrudan RSS hâlâ zayıf; Okan isterse bu alanlarda Google Haberler sorgusu yerine ilgili sitelerin yerel olarak doğrulanmış alternatif akışları (kategori RSS) ya da YouTube kanalları ayrıca taranabilir.
5. `site/` ve `sources.json` bu turda değişmedi.
