# Reels bölümü denetimi: neden Okan'ı tatmin etmiyor (07.12.2026)

Salt okunur denetim. `ak/` içinde yalnız bu rapor yazıldı. Ölçümler `/private/tmp/claude-501/s/682081816491/scratchpad/denetim-kopya` (ak'ın `cp -R` kopyası) içinde `akis2.py`'yi çalıştırarak ve fonksiyonlarını içe aktaran geçici betiklerle (`_olc*.py`, `_sen2.py`, kopya klasöründe) yapıldı. Kopya, aynı `site/feeds.json` (generated 2026-12-07T01:23:28Z) ile canlı `reels.json`'u birebir yeniden üretti (24 kart). Aynı saatte canlı 01:35Z turunda 27 kart var; yani aday sayısı turdan tura 24-27 arası oynuyor. Canlı veri: `/private/tmp/claude-501/s/682081816491/scratchpad/canli/reels.json` (24 kart) ve `reels2.json` (27 kart). Ekran görüntüleri (tools/ekran.mjs canlı sitede çalıştı): `/private/tmp/claude-501/s/682081816491/scratchpad/ekran-reels/reels-390.png` ve `reels-1440.png`.

Satır numaraları `akis2.py` ve `index.tpl.html` için bu deponun HEAD'idir (713bbc9). Görev metnindeki 259-420/799-1420 aralığı kaymış; asıl kod 258-345 (kurallar) ve 799-1417 (puan/seçim).

## Kısa hüküm
Listeyi küçük ve yanlış tutan üç ayrı şey var; hepsi ölçüldü:
1. **Havuz yapısal olarak yalnız çok kaynaklı haberlere açık.** Tek bağımsız kaynaklı küme, içerik ne olursa olsun en çok 51,0 puan alıyor; eşik 52. Son 72 saatteki kümelerin %91,7'si tek kaynaklı.
2. **Puan formülü Okan'ın ölçülmüş kazananlarıyla ters yönde.** Yabancı kaynaklı teknoloji haberi puan bonusu alıyor; "yerli, cebe/hayata dokunan, somut rakam/kayıp" için tek bir ölçüt bile yok (yalnız dolaylı kelime kalıpları var). Sentetik denemede "ABD uçuşları durdu" benzeri başlık elenirken "Tesla robotaxi" benzeri yabancı başlık geçiyor.
3. **Arayüz ve açılış üretimi Okan'ın iş akışına (SENARYO §2-§3: konu kapısı, 3 farklı açılış) hizmet etmiyor.** Açılış cümlesi çoğunlukla haber başlığının kendisi (24 kartın 12'sinde), 8 kartta hiç yok; sıralama/süzgeç "yerli ve cebe dokunan" ayrımını sunmuyor.

---

## 1) Aday sayısı neden 24? (huni ölçümü)

Aynı feed ile ölçülen huni (kopya çalıştırma; her satır ayrı ölçüm):

| Aşama | Kod | Sayı |
|---|---|---|
| haber öğesi | `ogeler_kur` | 15.559 |
| küme | `kumele_akis` / `kumeler_kur` | 12.740 (ilk çalıştırmada 12.748: çalıştırmalar arası ±8) |
| son haberi ≤72 sa | `akis2.py:1390` | 10.293 |
| ELE kalıbıyla elenen (rutin maç, SEO, canlı blog…) | `akis2.py:1389` (`c['elen']`), `ELE` 282-307 | 133 (canlı `elenen` sayacı hep bunu gösterir, toplam 150: tüm kümeler) |
| kalan, `kb>=1` | | 10.160 |
| **puan >= 52 (`REELS_ESIK`, `akis2.py:940`)** | `akis2.py:1389` | **32** |
| içerik kapısı | `icerik_kapisi` 864-879, `akis2.py:1391` | -2 (30) |
| profil dolu (`REELS_PROFIL=15`, :942) | `akis2.py:1393` | -2 |
| tekrar (aynı olay) | `akis2.py:1407` | -4 |
| konu sınırı | `akis2.py:1410` | 0 |
| **sonuç** | | **24** (`REELS_TOPLAM=40` hiç devreye girmiyor) |

Yani 10.160 adayı eleyen asıl kapı **puan eşiği**: 10.128'i (%99,7) eşik altında kalıyor. Sayaçlar (`reels_disi`) `reels.json`'a yazılmadığı için (`akis2.py:1818` yalnız `elenen` ve `kriterler` yazar) arayüz ve Okan bunu göremiyor; `elenen` alanı yanıltıcı bir şekilde "elenenler" gibi duruyor ama yalnız ELE kalıbıdır.

### Neden eşiği geçen yalnız 32 küme var?
- Son 72 sa (ELE sonrası) kümelerin kaynak dağılımı: 1 kaynak 9.321, 2 kaynak 528, 3 kaynak 145, 4 kaynak 67, 5 kaynak 35, 6+ 65.
- **Tek kaynaklı kümenin ölçülen tavanı 51,0** (`max(r | kb==1) = 51.0`, eşik 52). Nedenleri: `kr['dogrulama']`=1,5 (`akis2.py:895`; 4+ kaynakta 9,5, ağırlık 8: 6,4 puan kayıp), `haber` değeri düşük, `-12 'tek bağımsız kaynak'` (`akis2.py:920`), `viral`=0 (`akis2.py:899-904`: yalnız `kb>=2`). Eşiği geçen 32 kümenin 32'si de `kb>=2`.
- `kb=2` için ek `-5` (`akis2.py:913`; cep/güvenlik/hukuk kategorisi ve siyaset hariç).
- Aynı olayın parçaları ayrı kümelerde kalınca kaynak sayısı bölünüyor (kumeleme-reels.md §1 sorunu sürüyor): "Motorine 5,72 lira indirim bekleniyor" (`kb=1`, 34,0 puan) ile listedeki `a0fd7ddedc` "Zam sonrası motorine dev indirim geliyor" (`kb=5`, 70,5) aynı olay; "Kabine'de emekli maaşları masaya yatırılacak" (`kb=1`, 38,7) ile #1 `8ce87cf285` (`kb=9`, 83,1) aynı olay.

### Eşikler gevşetilirse havuz kaç olur (ölçüldü, kopya, aynı feed)
`reels_sec` içindeki sabitler değiştirilerek; "kapılı" = `icerik_kapisi` açık:

| ESIK | mevcut kota (profil 15, toplam 40) | kota yok (sınırsız), kapılı | kota yok, kapısız |
|---|---|---|---|
| 52 (şimdi) | 24 | 25 | 27 |
| 48 | 30 | 35 | 40 |
| 45 | 37 | 53 | 62 |
| 40 | 40 (tavan; kapı -17, tekrar -4, profil dolu -25 eler) | 92 | 123 |
| 35 | 40 | 139 | 201 |

Yalnız eşik 40'a inip profil=40, toplam=100 yapınca 76 kart.
**Ama eşik tek başına çözmüyor:** eşik 40'ta eklenen 68 karttan örnek (başlıklara bakıldı, öznel): işe yarar ~yarısı ("Galaxy Z Fold8'e Türkiye'de 33 bin TL'ye varan zam", "Dacia Striker dünyada ilk Türkiye'de satışta", "Okullar bir gün tatil edildi", "Yunanistan vergi portalı siber saldırı"), kalan yarısı gürültü ("Spot elektrik fiyatı 06.12.2026 için 2574.34 TL" günlük SEO, "Peugeot fiyat listesi", "Chuck Schumer latest", "Le Pen Meloni ile bir araya geliyor", "Kurtlar Vadisi Emin Olcay kalp krizi"). Puanın kendisi düzelmeden eşik indirmek gürültüyü de getirir.

### Yerli + cebe dokunan haber havuzu (ölçüldü)
Son 72 sa, ELE sonrası, Türkçe kaynaklı (`n_tr>=1`), `iddiali_bul` 'cep' ve puan >=9 olan küme: **68** (kaba regex süzgeci). Bunların **57'si (%84) tek kaynaklı**, 8'i şu an listede. Tek kaynaklı olup puanı >=40 olan 13 küme hiç girmiyor; okunuşuma göre ~6-7'si Okan türü ("Galaxy Z Fold8'e Türkiye'de 33 bin TL'ye varan zam geldi" 49,0; "Sebze ve meyvede fahiş fiyat oyunu... sahte faturalarla 157 milyon" 41,3; "Maaşa zam gelmeden etiketler değişti" 41,7; "Tesla'nın o modelinin Türkiye fiyatı arttı" 40,7; "Fiat Egea 100 bin TL indirim" 42,6; "Can Holding iddianamesi" 44,0), kalanı SEO/yabancı ("Spot elektrik fiyatı", "60 Minutes Jontay Porter", "Prens William'dan kiracısına rekor zam"). Bu tek kaynaklıların gerçek doğruluğu doğrulanmadı; bu yüzden aşağıdaki öneri "reddet" değil "teyit bekleyen" ayrı kovadır.

---

## 2) Puanlama hesabın ölçülmüş kazananlarıyla uyumlu mu? Hayır.

### Ağırlıklar (`KRITER`, `akis2.py:342`; toplam 100)
iddialı 14, viral 12, etki 10, Türkçe uygunluk 10, hikâye 9, güncellik 8, haber değeri 8, şaşırtıcılık 8, doğrulama 8, özgünlük 5, görsel 4, ilk 3 sn 4. Ek: cebe dokunan +8 (`CEP_EK`, :909), 4+ kaynaklı tüketici haberi +5 (:911).
- Okan'ın ölçülmüş üç ayrımcı özelliği (yerli, cebe/hayata dokunan, somut rakam/kayıp/çelişki) için doğrudan ölçüt yok: `turk` (10) ve `etki` (10) dolaylı kelime kalıbı, `iddiali` 'cep' kategorisi (14 ağırlığın bir kısmı), `ilk3` (ağırlık 4) içinde "başlıkta rakam" 3/10. "Kayıp riski" ve "çelişki" hiçbir ölçütte yok.
- **Yabancı lehine olan terimler:** `ozgun` +4 yalnız yabancı kaynak varsa (:890); `viral` +2 yalnız yabancı ise (:902) ve `VIRAL` kalıbı (`akis2.py:266-268`) tam olarak yabancı şirket teknolojisi kelimeleri: `robot`, `\bai\b`, `chatbot`, `lawsuit`, `billionaire`, `discovered`, `scientists`, `first-ever`, `record-breaking`, `leaked`. `CARPICI` (`masa.py:31`, şaşırtıcılık +6) `robot`, `record`, `leak`, `free`, `discover`, `banned?`, `bans?` içeriyor. Ağırlık toplamı viral+şaşırtıcılık+özgünlük = 25 (hesabın "1,2-2,5 B" sınıfını besleyen terimler), yerli/cep için (turk+etki) = 20.

### Canlı 24 adayın dökümü (elle sınıflandırma, öznel)
- **Yerli ve cebe/hayata dokunan: 8** (#1 Kabine emekli/asgari ücret, #2 Tesla Model Y 755 bin TL zam, #4 motorin indirimi, #7 plastik yasağı, #11 EGM dolandırıcılık uyarısı, #13 TCMB/Fed faiz haftası, #21 İstanbul kar tatili, #23 SGK prim taksiti).
- Yerli ama cebe/hayata dokunmayan: 4 (#8 SİPER füzesi, #9 Suriye elektrik hattı, #16 EURO 2028 rakipleri, #19 Ali Baybaş).
- **Yabancı şirket teknolojisi/ürünü: 7** (#6 Galaxy S27 fiyat sızıntısı, #10 Apple/iPhone Duo, #12 Fortnite rekoru, #15 Nvidia/DOJ, #18 Ray-Ban Meta, #20 Japon geliştirici/AI sayfa, #24 OpenAI-Anthropic şifreleme).
- Yabancı olay/siyaset: 5 (#3 Gazprom, #5 Trump Fed, #14 Husiler, #17 Naomi Klein, #22 İran hakimler).
- Yani 24'ün 12'si (%50) Okan'ın ölçtüğü "zayıf" sınıf. Kural tabanlı 'Cebinize dokunuyor' etiketi 8 kartta var ama 3'ü yanlış etiket (Gazprom doğalgaz-rekor, Trump Fed, Galaxy S27 küresel fiyat). 27 kartlık 01:35Z listesinde #3 (73,3 puan) "60 Minutes: Jontay Porter, NBA bahis yasağı" (Türkçe uygunluk 0, özgünlük 10, şaşırtıcılık 10, viral 9, `banned` -> hukuk 7, açı etiketi "Basketbol (Nvidia)") 3. sırada.
- "Güçlü" (3 nokta) etiketi `guc_bul` eşiği 65 (`akis2.py:1061`, `REELS_GUC3`): Gazprom ve Galaxy S27 sızıntısı "Güçlü", İstanbul kar tatili (18 kaynak, 55,1) "Sakin". Etiket Okan'ın başarı olasılığını değil, formül çıktısını gösteriyor.

### Hesabın bilinen iyi/kötü videolarına benzer başlıklarla sentetik sıralama (SENTETİK: gerçek haber değil)
Aynı koşul: son haber 2 saat önce, görselli, aynı kaynak şablonu, tüm kural kodu (`kumeler_kur`, `icerik_kapisi`, `reels_sec` eşiği) gerçek. Kaynak çeşitliliği için `kb=3` satırlarını esas aldım (benim başlık varyantlarım `kb=5` isteyince 3'te kaldı, o satırlar yok sayılmalı).

| Benzer başlık (sentetik) | kb=2 puan | kb=3 puan | kapı | eşik 52 |
|---|---|---|---|---|
| IMEI kayıt ücreti arttı, kaydettirmeyen telefon kapanacak (iyi: 13,7 B) | 63,3 | 67,5 | geçer | **geçer** |
| Beyoğlu'nda ev sahibi kirayı 4.250 TL'den 25 bine çıkarmak için dava açtı (iyi: 106 B) | 60,8 | 65,6 | geçer | **geçer** |
| Eski bakan ayda 500 bin lira aylık iddiası (iyi: 25 B) | 46,3 | 56,1 | kb=3'te geçer | kb=2'de **elenir** |
| ABD'de tüm uçuşlar durduruldu (+ "Türkiye'den giden yolcular") (iyi: 56 B) | 32,0 | 42,6 | **geçmez** (etki 0, iddialı 4) | **elenir** (kb=3'te bile) |
| aynı, yalnız İngilizce kaynak ("US grounds all flights") | 21,6 | 30,8 | geçmez | **elenir** |
| Nvidia yeni çip (TR kaynak) (kötü: 1,2-2,5 B) | 32,4 | 42,2 | geçmez | elenir |
| Nvidia yeni çip (EN kaynak) | 28,6 | 38,4 | geçmez | elenir |
| OpenAI yeni modeli duyurdu (TR) | 27,6 | 37,4 | geçmez | elenir |
| OpenAI 100 milyar dolar yatırım (EN) | 28,6 | 39,2 | geçer | elenir (yalnız B2B/finans cezaları -22 kurtarıyor) |
| BYD yeni model (TR) | 25,8 | 39,2 | geçmez | elenir |
| **Tesla robotaxi yeni şehirlerde (EN)** | 48,4 | **59,0** | geçer | **GEÇER** (kb=3) |
| benzine zam (TR, referans, 5 kaynak) | - | 90,1 | geçer | geçer |

Sıralama hatası: "ABD uçuşları durdu" (ölçülmüş 56 B sınıfı) kb=3'te **42,6** ile Nvidia (TR) 42,2'nin yanında ve Tesla robotaxi (yabancı şirket teknolojisi sınıfı) 59,0'ın **altında**. Nedeni: ETKI/iddialı regex'leri "durduruldu/kapandı/iptal/kesinti" gibi hayat aksaması kelimelerini kapsamıyor (`etki`=0, `iddiali`=4); "robotaxi" ise hem `CARPICI` (`robot`) hem `VIRAL` içinde: şaşırtıcılık 10, viral 10 verip eşiği geçiriyor. İyi sınıfta doğru çalışanlar (IMEI, kira davası): ikisi de yerli, 'cep'/'hukuk' kalıbıyla puan alıyor ama **yalnız kb>=2 ile**.

### Kural hataları (kanıtlı, canlı veri)
- **Ray-Ban = "ban":** canlı #18 (c44e63e75e) "Ray-Ban Meta ile aramalar Android 17'de bozuldu" yalnız `\bban\b` ("Ray-Ban"deki tireli `Ban`) yüzünden `hukuk` 7 ve şaşırtıcılık 10 alıp kapıyı geçiyor ve "Yasak ve dava gündemi" etiketi alıyor (`akis2.py:822` ve `masa.py:31`). Kopyada iki kalıbı `(?<![-\w])ban` yapınca puan **55,5 -> 36,1** (eşik altı).
- **'iddia' yanlış pozitifi:** İstanbul Valisi kar tatili açıklaması (18 kaynak, resmî açıklama) `IDDIA` ("iddia" metinde) yüzünden `teyit=True`; açılış alanı "Bu iddianın dayanağı ne?" (`akis2.py:1283`). SENARYO §3 soruyla açmayı yasaklıyor.
- **Sahte "Cebinize dokunuyor":** `iddiali_bul` 'cep'i `doğal gaz`+`rekor` ile (Gazprom) ve `faiz` ile (Trump Fed) tetikliyor; `ACI_GUCLU['cep']` (`akis2.py:1004`) TL/Türkiye aramıyor.
- **Etiket bozukluğu:** #12 Fortnite açısı "Rekor: Çıkış ve duyuru", #15 "Çip (Nvidia)", #20 "Yapay zekâ", 01:35Z #3 "Basketbol (Nvidia)": konu çıkarımı (`aci_konu`) alakasız canon adı yapıştırıyor.
- **Hassas risk etiketi yanlış:** #1 Kabine toplantısı için "Hassas içerik (şiddet/ölüm)": `HASSAS` regex'i `savaş|saldırı|terör` içinde "Terörsüz Türkiye" geçince tetikleniyor.

---

## 3) Haber dışı viral kaynak var mı? Yok.

- Tüm adaylar RSS kümelerinden geliyor: `feeds.json` öğeleri web 13.791, Google Haberler 4.322, YouTube kanal RSS 532. Reels'e giren her kart `kumeler_kur` çıktısıdır (`akis2.py:1743`).
- **Reddit (13 kaynak) ve HN (2) `aktif:false`** (`sources.json`: "Reddit Actions IP'sine 429 veriyor", 18-20.11'de kapatıldı; `r/KGBTR`, `r/sorun`, `r/burdurland`, `r/memes` dahil). Wikipedia yok. Aktif 'viral' kategorisi: Onedio, BuzzFeed, Mashable, KnowYourMeme, Daily Mail, NY Post, `gn-tr-fenomen`, `gn-tr-instagram` (Google Haberler konu akışı); hepsi yine haber başlığı. Sosyal etkileşim sayısı (izlenme, paylaşım, yorum) hiçbir yerde yok; tek "popülerlik" sinyali bağımsız yayıncı sayısı (`kb`).
- **Google Trends TR/ABD/GB... çekiliyor ve hesaplanıyor** (`trends-tr` vb., `ekler.trendler_uret`, `akis2.py:1890`, `trendler.json`; ör. 07.12 TR: "antalya elektrik kesintisi", "dacia striker 4x4", "tunceli"), ama `reels_puanla`/`reels_sec` içinde "trend" geçmiyor (grep ile doğrulandı: kural bölgesinde yok). Trend eşleşmesi Reels'te kullanılmıyor.
- YouTube: 84 aktif kanal, haber gibi kümelenir; yalnız `gorsel` ölçütüne +2 verir, izlenme bilgisi yok.
- **Yabancı adayın Türkiye'ye bağlanma mantığı yok, bonus var:**
  - Ceza yalnız "Türkçe kaynak yok + Türkiye geçmiyor + büyük ülke/lider/marka da yok + genel alan değil" üçlü koşulunda -15 (`akis2.py:921-924`); Nvidia/Apple/OpenAI/Tesla gibi `MARKA` olunca ceza yok.
  - Yabancı kümeye `ozgun` +4 ve `viral` +2 bonusu (yukarıda).
  - Kartta yalnız bir uyarı metni: "Türkiye bağlantısı zayıf: izleyiciye 'neden önemli' bağını kurun" (`akis2.py:1372`); bağı kurmaz. `hook_uret` yabancı başlığa açılış üretmiyor (`akis2.py:1209`), sonuç: 8 boş açılışın 3'ü yabancı dilli başlık (Fortnite, Alice Huang, Japon geliştirici), 5'i Türkçe başlıklı (SGK prim taksiti, SİPER, Ali Baybaş, Galaxy S27, OpenAI-Anthropic). Yani "Türkiye'de fiyat/çıkış tarihi/Türk kullanıcı etkilenir mi" açısı üretilmiyor; hesap verisinde yabancı olay yerel sonuca bağlanınca (KOK-NEDEN §4: "ABD uçuşları durdu" 56 B) işe yarıyor, araç bu bağı hiç aramıyor.
- Wikimedia "en çok okunanlar" REST uç noktası bu makineden çalıştı (`https://wikimedia.org/api/rest_v1/metrics/pageviews/top/tr.wikipedia/all-access/2026/12/05`, 200 ve JSON). **GitHub Actions IP'sinden çalışacağı doğrulanmadı.**

---

## 4) Arayüz (`#/reels`, kod + 390/1440 ekran görüntüsü)

Dosyalar: `index.tpl.html:1983 sayfaReels`, `:1958 reelsKart`, `:1118-1119 PROFIL/RALT`, `:1620 reelsYukle`.

Ne gösteriyor: başlık "Reels fikirleri / Açılış metni, çekim planı ve kaynaklar", profil düğmeleri (Tümü, Teknoloji, Gündem, Siyaset, Spor), konu çipleri (Yapay zekâ, Oyun, Yabancı basında, Viral/iddialı, Bilim, Siber, Otomobil, Ekonomi, Savunma, İlginç), sonra kartlar (1440 px'te 3 sütun, 390 px'te tek sütun). Kart: güç noktaları + profil çipi + "N kaynak · saat", açı biçimi ("Cebe etkisi"...), başlık (72 karaktere kesilmiş), "Ayrıntı", açılış cümlesi + "Açılışı kopyala", kapalı üç bölme (Çekim planı, Kaynak ve teyit, Puan ayrıntısı) ve kaydet.

Karar vermeyi zorlaştıranlar:
1. **Sıralama yok, tek sıra formül puanı.** Seçenek: yok. "Yerli/cebe dokunan" ve "Çok kaynaklı", "En yeni" ayrımı çip olarak yok. `RALT` çiplerinde 'Yabancı basında' ve 'Viral / iddialı' var; 'Viral' = `kriter.viral>=6` (:1989), yani yabancı teknolojiyi öne çıkaran ölçüt süzgeç olarak sunuluyor. Okan'ın en çok işe yarayan kategorisi (cep/hukuk/güvenlik: sunucunun zaten hesapladığı `aci_etiket`) süzgeçte yok.
2. **"Güçlü/Orta/Sakin" üç nokta** formül puanıdır (eşik 65/56); yanıltıcı (yukarıda). Sayısal puan ve kriterler "Puan ayrıntısı" bölmesinde kapalı; "Neden şimdi" ve doğrulama "Kaynak ve teyit" bölmesinde kapalı. Karar için asıl bilgi (kaç bağımsız kaynak, teyit durumu) satırda yalnız "N kaynak".
3. **Açılış cümlesi kanca değil.** 24 kartın 8'inde hiç açılış yok (SGK prim taksiti dahil: yerli+rakam, kanca üretilemedi); 12'sinde açılış başlığın ön yarısı ("Açılış cümlesi başlıkla aynı" etiketi kodda var, :1968). Yalnız 5 açılışta rakam var. SENARYO §3'ün istediği 3 farklı açılış türü (cebindeki rakam / kayıp riski / yaşanan an / çelişki) üretilmiyor; üretilen yalnız başlık parçası, ve SENARYO "haberi özetlemek" açılışı yasak diyor. Çekim planı yazıları şablon: 24 kartta yalnız 7 benzersiz "Görüntü" cümlesi (8 kartta aynı "iki tutarı yan yana gösterin" cümlesi).
4. **Açı etiketleri hatalı** (Ray-Ban "Yasak ve dava", Fortnite "Rekor: Çıkış ve duyuru") ve **risk metinleri yanlış pozitif** (Kabine için "şiddet/ölüm").
5. **Sayfa neden 24 diyor?** Yok: "Neden bu kadar az/çok?" göstergesi, kaç adayın hangi kapıda elendiği, "tek kaynak teyit bekleyen N konu" bilgisi sayfada yok (sayaç yazılmıyor).
6. **Varsayılan 20 kart** (`S.radet=20`, :1646), kalanı "Daha fazla göster". 390 px'te kart başına yaklaşık 400 css px (ekran görüntüsü: ilk ekranda 1,3 kart); 27 kart ≈ 11 bin css px kaydırma; kompakt liste görünümü yok. Telefonda en kritik bilgiler (kaynak sayısı, teyit, rakam) kart başlığının üstünde küçük çip.
7. **Dışa aktarım/kopyalama:** yalnız tek açılış ya da tek çekim planı kopyalanır. Seçilen 3-5 konunun listesi (başlık + kaynak + rakam + teyit) Claude'a/prompter'a tek tuşla gönderilemez; Okan'ın SENARYO'daki konu kapısı (5 soru, 0-10) arayüzde yok, oysa 4'ü mevcut alanlardan hesaplanabilir (cebe dokunuyor: `cep` kategorisi; somut rakam: başlıkta rakam; 2 kaynak + görüntü: `kb`, `i`; taraf tutulur mu: `tartisma` kategorisi).
8. Okan modu (`okx`) yalnız Reels şablonu bağlantısı ekler; konu seçimine yardımcı değil.

---

## 5) Öneriler (öncelik sırasıyla)

| # | Öneri | Yer | Tahmini etki (ölçülene dayalı) |
|---|---|---|---|
| 1 | **Tek kaynaklı yerli+cep/hukuk/güvenlik konular için ayrı "Teyit bekleyen" kovası.** Ana listeye girmez, kartta "DOĞRULANMADI: tek kaynak" etiketiyle ayrı bölüm (en çok 8-10 kart). `kb==1` için ayrı eşik (örn. puan>=40 ve `n_tr>=1` ve 'cep'/'hukuk'/'guvenlik'), -12 cezası ana listede kalsın. | `reels_sec` (akis2.py:1384), `reels_puanla` :920, `reels_json` :1745, UI `sayfaReels` | O anki feedde +13 tek kaynaklı küme (6-7'si Okan türü). Havuzun %84'ü bu kovada. Doğrulanmadı: kaç tanesinin sonradan 2. kaynağa kavuştuğu |
| 2 | **Yabancı teknolojiyi besleyen terimleri kaldır/ters çevir:** `ozgun` +4 ve `viral` +2 yalnız yabancı bonusları (:890, :902); `VIRAL`/`CARPICI` içinden `robot`, `\bai\b`, `chatbot`, `lawsuit`, `billionaire`, `record`, `free` çıkar ya da yalnız Türkçe başlıkta say; "yabancı şirket adı + yeni ürün/model/yatırım" için (`MARKA` + Türkiye/TL/Türk kelimesi yok + `n_tr==0`) -12 ceza. | `reels_puanla` :890, :902, `VIRAL` :266, `masa.py:31` (TechTurco ortak; kopya `CARPICI_REELS` yapıp yalnız Reels'te kullan) | Sentetik: Tesla robotaxi (kb=3) 59,0'dan eşik altına iner, "ABD uçuşları" sınıfı onun üstüne çıkar. Test: 3 başlık sıralaması |
| 3 | **Yerli+cep ölçütünü açık yaz:** yeni `yerli_cep` ölçütü (TL/rakam + Türkiye kurumu + cep/hayat kelimesi) ve `kesinti/aksama` kategorisi (`uçuş.*durdur|iptal`, `kapandı`, `kesinti`, `erişim`, `yasak`) hem `ETKI` hem `IDDIALI`'ya; ağırlığı `viral`/`ozgun`'dan çekip `etki`/`iddiali`'ya ver. Ayrıca "kayıp riski" ("kapanabilir", "silinecek", "iptal", "zorunlu") ve "çelişki" ("ama", "oysa", "bir yandan… öbür yandan" + iki rakam) yalnız başlık kalıbıyla, olgu eklemeden. | `ETKI` :261, `IDDIALI` :807-842, `KRITER` :342 | Sentetik: ABD uçuşları kb=3 42,6 -> eşik üstüne beklenir (doğrulanmadı, uygulayıp yeniden ölçülmeli) |
| 4 | **Ray-Ban/ban, iddia ve etiket düzeltmeleri:** `ban` için `(?<![-\w])`; `IDDIA` yalnız başlıkta ya da `kb<3` iken teyit; `HASSAS`'ta "Terörsüz Türkiye" muaf; 'cep' kategorisi doğalgaz/faiz için Türkiye şartı; `aci_konu` canon adını yalnız başlıkta geçiyorsa yaz. | `IDDIALI` :822, `reels_cekimi` :1233-1283, `HASSAS` :274, `aci_konu` :1044 | Ölçüldü: Ray-Ban kartı 55,5 -> 36,1. Kar tatili kartı soru açılışından kurtulur |
| 5 | **Eşiği, 1-4'ten sonra 52 -> 46-48 ve profil kotasını koru.** Önce puan düzelsin; tek başına eşik indirme gürültü getirir. | `REELS_ESIK` :940; testler `test_akis2.py:222` | Mevcut formülle 48: 30 kart, 45: 37 kart (ölçüldü); gürültü oranı ~%50 (öznel) |
| 6 | **Açılış üretimi (SENARYO §3):** başlıktaki rakam+birimi (zaten `_hook_sayi_bul` var) ilk cümleye; "Çekmecendeki ... kapanabilir" gibi **kayıp**, "A. B oldu; C hâlâ yok" gibi **çelişki** için yalnız kaynaktaki iki olgu ile kalıp (yeni olgu yok); `teyit` açılışını soru yerine "Resmî açıklama geldi, ama …" biçimine al (:1283 soru yasak). Boş kalan açılışlarda ("SGK prim taksiti") rakamlı cümle üret. | `hook_uret` :1206, `reels_cekimi` :1233 | 8/24 boş açılış ve 12/24 başlık-kopya açılışı azalır; ölçüt: boş=0, rakamlı>=%50 |
| 7 | **Kümeleme: aynı olayın kb=1 parçalarını Reels için birleştir** (kumeleme-reels.md §1 öneri 1-4 hâlâ geçerli; ölçüm: motorin ve Kabine örnekleri). | `kumele_akis` / yeni Akış'a özel üçüncü geçiş (masa.py'ye dokunma) | `kb` ve doğrulama artar; tek kaynaklı havuz küçülür (doğrulanmadı) |
| 8 | **Trend/viral sinyali:** `trendler.json` TR aktif trendleriyle eşleşen kümeye +puan (zaten `hn` eşleştirmesi var); Wikimedia TR en çok okunanlar (API'si çalıştı, Actions'ta doğrulanmadı); Reddit Actions'tan 429 (sources.json), denemeye değmez. Bonus küçük (<=+6) ve kartta "Google Trends: ..." etiketi. | `reels_puanla`, `ekler.trendler_uret` bağlantısı, yeni `kaynak` | Bilinmiyor; küçük ölçekli (trend hacimleri 100-5000 arama) |
| 9 | **Arayüz:** (a) çipler: "Cebe/hayata dokunan" (`aci_etiket`/iddiali kat), "Yerli", "Teyit bekleyen", "Çok kaynaklı (4+)", sıralama: Okan uygunluğu / yeni / çok kaynak; (b) kartta "N kaynak · teyit durumu · neden şimdi" satırı açık, güç noktası yerine "Konu kapısı x/5" (cep, rakam, 2 kaynak+görüntü, taraf tutulur, yerli); (c) sayfa başında "bugün N aday; M tek kaynaklı teyit bekliyor; kapı/tekrar/kota sayaçları" (`reels.json`'a `reels_disi` yaz); (d) 390 px kompakt satır görünümü ve "Seçilenleri kopyala (başlık+kaynak+rakam+teyit)" düğmesi; (e) 20 yerine tümünü göster. | `index.tpl.html` `sayfaReels` :1983, `reelsKart` :1958, `RALT` :1119; `akis2.py:1818` | Ölçülemez (arayüz); kararı hızlandırması beklenir. Telefonda ilk ekran kart sayısı 1,3 -> ~4 satır (tasarım hedefi, doğrulanmadı) |
| 10 | **Test/sözleşme:** (1)-(4) için `tests/test_akis2.py`'ye: üç sentetik başlık sıralaması (IMEI > ABD uçuşları > Nvidia ve Tesla robotaxi eşik altı), Ray-Ban, "iddia" kar tatili. `REELS_TOPLAM==40`/`REELS_PROFIL==15` sabitlerini kilitleyen satırlar (:222) kararla birlikte güncellenmeli. | `tests/test_akis2.py` | Gerileme önleme |

Okan'dan karar gereken noktalar: (1) tek kaynaklı yerli konular ayrı kovada ("DOĞRULANMADI") gösterilsin mi; (2) yabancı şirket teknolojisi tamamen cezalansın mı, yoksa yalnız Türkiye bağı yoksa mı; (3) sıralama "formül puanı" mı "yerli+cep önce" mi.

## Ölçüm sınırları (doğrulanmadı / öznel)
- Yerli/yabancı sınıflandırması ve "işe yarar/gürültü" yorumu elle ve öznel; sayısal ölçümler (huni, eşik duyarlılığı, kb dağılımı, Ray-Ban puanı) koddan.
- Okan'ın gerçek videolarının haber kümelerindeki kaynak sayısı bilinmiyor; sentetik başlıklar (Beyoğlu kira davası, ABD uçuşları, IMEI, Eski bakan, Nvidia, OpenAI, BYD, Tesla) gerçek haber değil, canlı kümede o haberler yok. KOK-NEDEN.md sayıları (106 B, 56 B vb.) kaynaklarından alındı, yeniden doğrulanmadı.
- Sentetik "kb=5" satırları benim varyantlarım nedeniyle kb=3'te kaldı; tabloda yalnız kb=2 ve kb=3 kullanıldı.
- Eşik gevşetme senaryoları aynı tek feed anlık görüntüsüyle ölçüldü; gün içinde değişir (canlıda 24 -> 27).
- Önerilerin tahmini etkisi (öneri 3, 6, 7, 9) uygulanıp yeniden ölçülmedi.
- Wikimedia ve Google Trends'in Actions içinde kullanılabilirliği test edilmedi.
- Başka bir ajanın bıraktığı `ak/hesap/`, `ak/gen_tur11.py`, `ak/hesap_uyum.py`, `ak/inceleme-raporlari/tur11/yerli-*` dosyaları bu denetimde kullanılmadı/değiştirilmedi.
