# -*- coding: utf-8 -*-
import json, sys

CW = "cuzdan-zam-vergi-kira"
TK = "telefon-teknoloji-dolandiricilik-guvenlik"
YS = "yasa-duzenleme-evrak"
GN = "gundem-ilginc-olay"
AI = "yapay-zeka-gunluk-hayat"

def E(baslik, kat, neden, url, tarih, uyum, risk, acilis):
    return dict(baslik=baslik, kategori=kat, neden=neden, kaynak_url=url, tarih=tarih,
                uyum=uyum, risk=risk, acilis_onerisi=acilis)

L = []

# ---------- CUZDAN / ZAM / VERGI / KIRA ----------
L.append(E("Aralık kira artış tavanı yüzde 31,13",
 CW, "Kasım TÜFE'nin 12 aylık ortalaması 3 Aralık'ta açıklandı; kirası bu ay yenilenen herkesin cebine dokunuyor. Haberlerde örnek: 25.000 TL kira için artış 7.782,50 TL, yeni kira 32.782,50 TL. Beyoğlu kira davası kalıbıyla aynı damar.",
 "https://www.ulusal.com.tr/gundem/aralik-2026-kira-artis-orani-belli-oldu-tuik-kasim-enflasyonunu-acikladi-15105884",
 "2026-12-03", 9,
 "Sözleşmede daha düşük oran yazıyorsa o geçerli (tek kaynakta belirtilmiş). 'Zorunlu zam' gibi sunma: yasal üst sınır. Bir kaynak (devredin) %32,82 'tahmini' yazıyor, güncel değil.",
 "Yirmi beş bin liralık kira, otuz iki bini aşıyor."))

L.append(E("2027 trafik cezaları: kırmızı ışık ve cep telefonu 6.391 TL",
 CW, "Yeniden değerleme oranıyla 1 Ocak'ta cezalar artıyor. Haber özetinde: hız aşımı (6-10 km/sa, yerleşim) 2.556 TL'den başlıyor, kırmızı ışık ve seyirde telefon 6.391 TL, drift/sahte plaka 178.962 TL. Her sürücüye dokunur, rakam net.",
 "https://www.karar.com/ekonomi-haberleri/2027nin-zamli-tarifesi-resmi-gazetede-vergi-harc-ve-cezalar-yuzde-2085858",
 "2026-11-24", 9,
 "Cumhurbaşkanı oranı farklı belirleyebilir (2026'da düşük oran kullanılmıştı); tutarlar haberde 'başlangıç/örnek' düzeyi. Kesin liste için Genel Tebliğ/RG metni gerek.",
 "Kırmızı ışık cezası Ocak'ta 6 bin 391 lira olabilir."))

L.append(E("Vergi borcuna 72 aya kadar taksit, tecil faizi yüzde 29'dan 18'e",
 CW, "3 Aralık Tahsilat Genel Tebliği: vadesi 30 Kasım'a kadar gelen vergi, harç, trafik cezası, ecrimisil, öğrenim kredisi borçları için 48/60/72 taksit; başvuru en geç 5 Şubat 2027. Evrak + cep + son tarih kalıbı (HGS icra durdurma ile akraba).",
 "https://uzmanpara.milliyet.com.tr/uzmanpara/galeri/vergi-borcu-taksitlendirme-resmi-gazetede-vergi-borcu-yapilandirma-basvurulari-ne-zaman-kadar-yapilir-hangi-borclar-7713177",
 "2026-12-03", 9,
 "Tek kaynak Uzmanpara/Milliyet özeti; RG/GİB metniyle doğrulanmalı. ÖTV, BSMV, geçici vergi kapsam dışı. SGK/Bağ-Kur primi kapsamı kaynaklarda çelişkili: doğrulanmadı, 'SGK da dahil' deme. Bu bir af değil, taksit.",
 "Vergi borcuna faiz yüzde 29'dan 18'e düştü."))

L.append(E("Yurt dışı telefon IMEI kayıt ücreti 54.258 TL'den ~69.358 TL'ye",
 TK, "IMEI kara liste videon (13,7 B) ile aynı kitle. 2027 için yeniden değerleme hesabıyla 15 bin TL civarı artış; yurt dışından telefon getirenler için net rakam. Telefon + cep + yerli düzenleme.",
 "https://webrazzi.com/2026/11/03/2027-yili-imei-kayit-ucreti-69-bin-358-tl-oldu/",
 "2026-11-03", 9,
 "69.358 TL hesaplanmış tutar; Cumhurbaşkanı daha düşük artış belirleyebilir (2026'da yetki kullanıldı denmiş). Bir kaynak 69.450 TL yazıyor. 'Kesinleşti' deme.",
 "Yurt dışı telefonun kayıt ücreti altmış dokuz bini aşıyor."))

L.append(E("2027 pasaport ve yurt dışı çıkış harcı: 10 yıllık pasaport ~17.142 TL",
 YS, "Evrak kalıbı: 10 yıllık 13.410 TL'den 17.142 TL'ye, 1 yıllık 4.103'ten 5.245'e, yurt dışı çıkış harcı 1.250'den ~1.598 TL'ye (karar.com özeti). Dünya'ya göre defter bedeli de ayrı.",
 "https://www.karar.com/ekonomi-haberleri/2027nin-zamli-tarifesi-resmi-gazetede-vergi-harc-ve-cezalar-yuzde-2085858",
 "2026-11-24", 8,
 "Beklenen tutarlar; oran 1 Ocak'ta kesinleşir, Cumhurbaşkanı değiştirebilir. Defter bedeli haberlerde farklı veriliyor (Dünya: 1.725,8 TL).",
 "On yıllık pasaport, on yedi bin lirayı aşıyor."))

L.append(E("2027 ehliyet harcı: B sınıfı ~8.634 TL, A sınıfı ~2.862 TL",
 YS, "Aynı yeniden değerleme oranıyla ehliyet harcı. Sürücü adayları ve aileleri; 'yeni yıldan önce al' izlenimi doğurabilecek konu (tavsiye verme).",
 "https://www.dunya.com/foto-galeri/ekonomi/2027de-vergi-harc-ve-cezalara-yuzde-2783-zam-pasaport-ehliyet-mtv-ve-imei-kayit-ucretleri-ne-kadar-olacak-galeri-848784",
 "2026-11-24", 8,
 "Tahmini tutarlar (kaynaklar 2.862 / 2.863,3 TL gibi küçük farklarla yazıyor). Kesin liste Harçlar Genel Tebliği. 'Şimdi al' tavsiyesi verme.",
 "B sınıfı ehliyet harcı sekiz bin liranın üzerine çıkıyor."))

L.append(E("2027 MTV: yüzde 27,83 artış hesabı",
 CW, "Araç sahibine doğrudan dokunur. Haber hesapları: 1,3 L'ye kadar otomobil ~8.823 TL, Togg T10X ~22.375 TL (hesap). Ocak ve Temmuz taksit. Yerli araç (Togg) açısı var.",
 "https://www.cnbce.com/otomotiv/2027de-hangi-arac-ne-kadar-mtv-odeyecek-iste-yeni-vergi-tablosu-h40902",
 "2026-11-24", 8,
 "Hesaplanmış tutar; 2026'da artış oran altında tutulup %18,95 olmuştu, 2027'de de düşük oran ihtimali var. MTV Genel Tebliği bekleniyor. Model bazlı rakam verirsen kaynağı göster.",
 "Araç vergisi Ocak'ta yüzde 27,83 artabilir."))

L.append(E("Emlak vergisine zamlı tarife 2027'de başlıyor",
 CW, "Ev sahibi ve kiracı kitlesi. Dünya Gazetesi örneğinde vergi değeri %27,83 artışla 3.781.000 TL'lik bir konut; 2026'daki üç katlık tavanın 2027'de yeniden devreye girmeyeceği uzman yorumu.",
 "https://www.dunya.com/sektorler/emlak/emlak-vergisine-zamli-tarife-2027de-basliyor-haberi-849015",
 "2026-11-24", 7,
 "'Tavan kalkıyor' uzman görüşü, mevzuat değil. Belediye ve değer farkı var; genelleme yapma.",
 "Emlak vergisinin zamlı tarifesi Ocak'ta başlıyor."))

L.append(E("Asgari Ücret Tespit Komisyonu 9 Aralık'ta toplanıyor",
 CW, "Takvim hareketli: 9 Aralık Çarşamba 11.00 ilk toplantı; açıklama en geç 31 Aralık, son üç yılda 23-27 Aralık. Mevcut brüt 33.030, net 28.075,50 TL. Herkes konuşacağı için kanal kalabalık; fark: net rakam + 'ne zaman belli olur' netliği.",
 "https://www.cumhuriyet.com.tr/ekonomi/asgari-ucret-2027-ne-zaman-aciklanacak-asgari-ucret-toplantisi-ne-zaman-asgari-ucret-kac-toplantida-belli-olacak-2561292",
 "2026-12-09", 7,
 "Zam oranı tahmini uydurma; kaynakta oran yok. Medya hesapları 'resmi rakam değil'. Toplantı sayısı (3-4) tahmin.",
 "Asgari ücret komisyonu çarşamba toplanıyor; rakam henüz yok."))

L.append(E("Ocak zammı: SSK-Bağ-Kur beş aylık fark yüzde 9,49, memurda 7,45",
 CW, "Kasım enflasyonu (aylık %1,11, yıllık %30,08) sonrası beş aylık kümülatif oran. Emekli ve memur ailelerine dokunur; Aralık verisi Ocak başında kesinleştirir.",
 "https://www.evrensel.net/haber/6012288/ocak-2027-memur-ve-emekli-zammi-ne-kadar-olacak-5-aylik-enflasyon-farki-belli-oldu",
 "2026-12-03", 7,
 "Resmi karar değil: kesin oran Aralık enflasyonuyla belli olur. Aralık verisi tarihi kaynaklarda çelişkili (3 Ocak / ilk iş günü): doğrulanmadı. Refah payı/seyyanen senaryoları spekülasyon.",
 "Emekli zammının beş aylık kısmı belli oldu: yüzde 9,49."))

L.append(E("En düşük emekli aylığı: şu an 23.552 TL, Ocak senaryoları 25.681-25.926 TL",
 CW, "Emekli kitlesi çok büyük. Temmuz 2026'da %17,76 artışla 23.552 TL (haber özeti). Ocak 2027 rakamları yalnız senaryo.",
 "https://www.posta.com.tr/galeri/2027-emekli-zammi-ocak-2027-emekli-zammi-ne-kadar-olacak-en-dusuk-emekli-maasi-kac-tl-oldu-refah-payi-ve-seyyanen-zam-eklenecek-mi-3062197",
 "2026-12-01", 6,
 "Yüksek: Ocak rakamı senaryo, resmi değil. Başlıkta 'olacak' deme. Karar yetkisi TBMM/Hükümet.",
 "En düşük emekli aylığı: 23 bin 552 lira."))

L.append(E("1 Aralık ÖTV artışı: benzine ~4,20, motorine ~3,70 TL",
 CW, "Aydınlık'a göre pompaya yansıyan artış benzinde 4,20, motorinde 3,70 TL; sektör beklentisi 4,15 / 3,60 idi. Her sürücünün cebi.",
 "https://www.aydinlik.com.tr/haber/1-aralik-2026-akaryakit-zammi-benzin-ve-motorine-ne-kadar-zam-geldi-601530",
 "2026-12-01", 8,
 "Fiyat il/dağıtımcıya göre değişir; pompa fiyatını gün içinde doğrula. Tek kaynak rakamı.",
 "Benzine dört lira yirmi kuruş ÖTV zammı geldi."))

L.append(E("Motorine 5,72 TL indirim 8 Aralık'ta bekleniyor",
 CW, "Gündem listelerinde 'motorine 5,72 TL indirim 8 Aralık'tan itibaren' bekleniyor; EPDK ortalama motorin 92,04, benzin 72,68 (tek kaynak özeti). Pompaya yansıyıp yansımayacağı eşel mobil/ÖTV'ye bağlı.",
 "https://www.nukteler.com/5-aralik-gundem/",
 "2026-12-08", 8,
 "Doğrulanmadı: yalnız editoryal özet sayfası. Eski örneklerde indirimin büyük kısmı ÖTV'ye gidip pompaya az yansıdı. 8 Aralık sabahı pompa fiyatına bakmadan yayınlama.",
 "Motorine beş lira yetmiş iki kuruş indirim bekleniyor."))

L.append(E("Kredi kartı azami faizleri 1 Aralık'ta düştü",
 CW, "Akdi azami faiz (<30 bin TL borç) %3,25'ten 3,08'e, 30-180 bin TL %3,75'ten 3,58'e, nakit avans/KMH %4,25'ten 4,08'e; temerrüt faizi de iniyor. Kart borcu olan herkes.",
 "https://www.cnbce.com/haberler/tcmb-kredi-karti-faizlerini-dusurdu-yeni-oranlar-1-aralikta-basliyor-h42508",
 "2026-11-24", 8,
 "Bunlar TAVAN; bankalar daha düşük uygulayabilir. Kaynaklarda 'ilk indirim 37 ay sonra' gibi başka tarihli başlıklar var, karıştırma. Borçlanma teşviki gibi okunmasın.",
 "Kredi kartı faizi yüzde 3,25'ten 3,08'e indi."))

L.append(E("Merkez Bankası faiz kararı 10 Aralık Perşembe 14.00",
 CW, "Takvimdeki en büyük ekonomi tarihi: karar saati 14.00, özet 17 Aralık, sonraki PPK 21 Ocak 2027. Kasım sonu beklentisi %35 (politika faizi %36 yazılmış).",
 "https://uzmanpara.milliyet.com.tr/uzmanpara/merkez-bankasi-faiz-toplantisi-takvimi-2026-aralik-ayi-merkez-bankasi-faiz-karari-ne-zaman-aciklanacak-faiz-indirimi-ya-da-artisi-7706993",
 "2026-12-10", 5,
 "Beklenti rakamları kasım sonu tarihli, güncel değil. Faiz tahmini/yatırım tavsiyesi verme. Cebe dokunuşu dolaylı: kredi/mevduat.",
 "Merkez Bankası perşembe faiz kararını açıklıyor; beklenti yüzde 35."))

L.append(E("2027'de konutta yıllık 3.000 kWh üstü pahalı tarife",
 CW, "EPDK mesken SKTT limitini düşürüyor; ortalama hane yılda ~2.400 kWh, yani sınıra ~600 kWh. Togg T10X (15 bin km'de ~2.955 kWh) eklenince hane 7. ayda eşiği aşıyor. Elektrik kesintisi videonun (23 B) komşusu; yerli araç açısı da var.",
 "https://www.donanimhaber.com/yeni-elektrik-tarifesi-elektrikli-otomobilleri-vurdu--212304",
 "2026-10-31", 8,
 "Yürürlük tarihi 'kesin tarih verilmemiş' (2027): doğrulanmadı. Haberdeki 23.781 TL/yıl 'en uç senaryo'. Eylül 2026 fiyatlarıyla hesap. Resmi karar metniyle doğrula.",
 "Evde elektrik yılda 3 bin kilovatsaati aşarsa pahalılaşıyor."))

L.append(E("Elektrik ve doğalgazda yıl sonuna kadar zam beklenmiyor, 2027'de ayarlama",
 CW, "Haberlere göre mevcut konut tarifeleri Aralık'ta sürecek; 2027'de yıl sonu enflasyon hedefi dikkate alınarak ayarlama öngörülüyor (Bayraktar bütçe konuşması aktarımı). Her hane.",
 "https://www.24saatgazetesi.com/dogalgaz-ve-elektrige-2027-zammi-gundemde-uzmanlardan-yuzde-21lik-senaryo",
 "2026-12-01", 7,
 "Bakan kesin tarih/oran vermedi; '%21 senaryosu' uzman tahmini. 'Zam yok' garantisi gibi sunma. EPDK kasım toplantısında yeni tarife kararı alınmadığı aktarılıyor (tek kaynak).",
 "Elektrik ve doğalgazda yılbaşına kadar zam beklenmiyor."))

L.append(E("İlaç fiyatları haftalık güncelleniyor (avro kuruna bağlı otomatik sistem)",
 CW, "Ağustos 2026 düzenlemesiyle liste her Cuma güncellenip Salı yürürlüğe giriyor. Eczane faturasına doğrudan dokunur; çoğu kişi bilmiyor.",
 "https://www.evrensel.net/haber/5998288/ilac-fiyatlarinda-avro-kuruna-gore-otomatik-zam-fiyatlar-haftalik-guncellenecek",
 "2026-08-29", 6,
 "Haber Ağustos tarihli: Aralık için yeni karar yok, 'yeni' diye sunma. Güncel avro değeri/şu haftaki liste doğrulanmadı.",
 "İlaç fiyatları artık her hafta değişebiliyor."))

L.append(E("Tera/Pusula fon krizi: 131 fon tasfiyede, 455.758 yatırımcı",
 CW, "Cebe doğrudan dokunan, 'kayıp' kalıbı. SPK ara ödeme: yatırımcı/fon başına en çok 1 milyon TL, para piyasası fonlarından başlıyor; tasfiye azami 6 ay (hukuk sitesi). Zeybekci'nin şirketlerinin TP2'ye 250-260 milyon TL yatırdığı haberi sosyal medyada çelişki malzemesi.",
 "https://www.cnbce.com/haberler/7-soruda-spknin-yeni-fon-aciklamasi-kim-ne-kadar-ara-odeme-alacak-g38510",
 "2026-10-01", 7,
 "YÜKSEK: soruşturma sürüyor, siyasi isimler (Zeybekci, F.B. Sayan Kaya) geçiyor; iddia dili şart. Zeybekci tutarı 250 vs 260 milyon TL çelişkili, '4 milyon geri alındı' tek Bloomberg röportajından dolaylı. Aralık için güncel ödeme turu doğrulanmadı. Yatırım tavsiyesi verme.",
 "Dört yüz elli beş bin kişinin fon parası bekliyor."))

L.append(E("2027 gelir vergisi dilimleri değişiyor (ilk dilim tahminen ~240 bin TL)",
 CW, "Maaşlı çalışanın vergi diliminden çıkış ayı Ocak'ta değişir; 'bordro mahkumu' tartışması. 15-20-27-35-40 oranları kalıyor tahmini.",
 "https://www.haberturk.com/iscinin-2027de-vergisi-ne-olacak-3926325-ekonomi",
 "2026-11-25", 6,
 "Tutarlar tahmin: Gelir Vergisi Genel Tebliği bekleniyor, 2027 tarifesi kesinleşmedi denmiş. Engelli indirimi 2027 tutarı yok.",
 "Maaşlıda vergi dilimi Ocak'ta değişiyor, tutarlar henüz kesin değil."))

L.append(E("Kirada yıllık enflasyon yüzde 38,61, Kasım'da aylık 1,69",
 CW, "Kira damarının ikinci rakamı: Bloomberg HT özetinde kirada aylık %1,69, yıllık %38,61; TÜFE yıllık %30,08. 'Tavan %31,13 ama piyasa %38' çelişkisi.",
 "https://www.bloomberght.com/ekonomi-ve-siyaset-gundemi-5-aralik-2026-3796687",
 "2026-12-03", 6,
 "Kaynak sayfada 'TCMB verilerine göre' yazıyor, endeks kaynağı (TÜİK/TCMB) kendi doğrulamana bağlı. Piyasa kirası değil, TÜFE kira kalemi.",
 "Kirada yıllık enflasyon yüzde 38,61."))

L.append(E("Dolar 50,98 TL, euro 55,27 TL; gram altın 6.000 TL civarı",
 CW, "Gündemin arka fonu: Nukteler 6 Aralık dolar ~50,98 ve euro ~55,27; Bloomberg HT 1 Aralık gram altın 5.951 TL, 4 Aralık kaynaklara göre 5.983-6.049 TL.",
 "https://www.nukteler.com/6-aralik-gundem/",
 "2026-12-06", 4,
 "Kaynaklar arası fark var (altın ons 3.645-3.690 $). Yatırım tavsiyesi yok; canlı kur doğrulanmadan rakam yazma.",
 "Dolar 50,98 lirada; euro 55,27."))

L.append(E("Konaklama vergisinde yüzde 1 uygulaması 2027 sonuna uzatıldı",
 CW, "RG 28 Kasım 2026 (karar 12059): 31 Aralık 2026'da bitecekti, 31 Aralık 2027'ye uzadı; 1 Ocak 2027 yürürlük. Tatil planlayanlar için küçük ama net haber.",
 "https://www.dunya.com/gundem/konaklama-vergisinde-indirim-resmilesti-yuzde-1lik-uygulama-bir-yil-daha-surecek-haberi-849156",
 "2026-11-28", 4,
 "Düşük etki: otel fiyatını 'ucuzlatır' deme (vergi yüzde 1 sabit kalıyor).",
 "Otel faturasındaki yüzde bir vergi 2027'de de sürecek."))

L.append(E("Konut satışları Ekim'de 131 bin, yıllık yüzde 23,3 düşüş",
 CW, "Ev almak/satmak isteyen kitle. Kasım verisi aralık ortasında gelecek (TÜİK).",
 "https://fintables.com/arastirma/bultenler/sektorel-gorunum/sektorel-gorunum-kasim-2026-gayrimenkul-bulteni",
 "2026-11-30", 5,
 "Tek bülten kaynağı; karşılaştırma yılı net değil, doğrulanmadı. Kasım 2026 verisi henüz çıkmadı (çelişkili eski yıl haberleri var).",
 "Ekimde 131 bin konut satıldı; yıllık düşüş yüzde 23,3."))

L.append(E("Sigarada Aralık zammı: fiyat listeleri çelişiyor",
 CW, "'Sigaraya zam geldi mi' arama hacmi yüksek konu. Son net dalga Haziran'da (JTI 3, BAT 5, PM 6 Haziran, paket başına 5-10 TL).",
 "https://www.milligazete.com.tr/2026-aralik-sigara-fiyatlari-en-ucuz-sigara-kac-tl-10-tl-zam-gelecek-mi-hangi-gruplar-fiyat-degistirecek",
 "2026-12-01", 7,
 "DOĞRULANMADI: 1 Aralık itibarıyla tüm markalara zam geldiğini doğrulayan kaynak yok; kaynaklar PM için 110-130 vs 120-140 TL gibi çelişiyor. Üreticinin resmi listesi çıkana kadar çekme.",
 "Sigaraya Aralık zammı henüz doğrulanmış değil; fiyatlar çelişiyor."))

L.append(E("Netflix Türkiye: temel paket 259,99 TL (Ekim 2026 zammı)",
 CW, "Abonelik cebi kalıbı. Haberlere göre Temel 259,99, Standart 389,99, Premium 499,99 TL. Yabancı şirket olduğu için hesabında zayıf kalıba yakın.",
 "https://www.evrensel.net/haber/6003250/netflix-abonelik-ucretlerine-zam-yapti-en-dusuk-paket-25999-tlye-yukseldi",
 "2026-10-03", 5,
 "Fiyat çelişkisi: başka haberde (Mart 2026) 'resmi artış yok' yazıyor; Netflix TR sayfasından doğrula. Aylar önceki haber, yeni değil.",
 "Netflix'in en ucuz paketi 259,99 liraya çıktı."))

L.append(E("Yaz 2027 erken rezervasyon: 20 bin TL'den 200 bin TL'ye",
 CW, "Başlık düzeyinde bilgi: erken rezervasyon yarışı başladı, fiyatlar 20 bin liradan başlıyor 200 bin liraya kadar çıkıyor (Yeni Asır, 25 Ekim).",
 "https://www.yeniasir.com.tr/ekonomi/2026/10/25/2027-erken-rezervasyon-yarisi-basladi-20-bin-liradan-basliyor-200-bin-liraya-kadar-cikiyor",
 "2026-10-25", 5,
 "Yalnız başlık/özet okundu; kişi başı mı paket mi belirsiz, doğrulanmadı. Kampanya koşullarını okumadan 'fırsat' deme.",
 "Yaz tatili erken rezervasyonu 20 bin liradan başlıyor."))

L.append(E("Milli Piyango yılbaşı çekilişi: geçen yıl büyük ikramiye 800 milyon TL",
 CW, "Yılbaşı gecesi kalıbı. 31 Aralık 2025 çekilişinde 800 milyon TL büyük ikramiye, toplam 4 milyar 644 milyon 700 bin TL dağıtım. Bu yılın tutarı kaynakta yok.",
 "https://www.ntv.com.tr/turkiye/galeri-milli-piyango-yilbasi-cekilisi-2026-800-milyon-tl-buyuk-ikramiye-cekilisi-ne-zaman-saat-kacta-1705427",
 "2026-12-31", 5,
 "Bu yılın (31 Aralık 2026) tutarı ve tarihi DOĞRULANMADI: yalnız geçen yılın verisi var. Kumar/şans oyunu teşviki gibi okunmasın.",
 "Yılbaşı piyangosunda geçen yıl 800 milyon lira çıktı."))

L.append(E("Tesla Model Y Standart ÖTV artışıyla 3.229.332 TL",
 CW, "Yabancı marka ama Türkiye fiyatı ve ÖTV bağlantısı. Nukteler özetinde ÖTV oranı artışı sonrası fiyat.",
 "https://www.nukteler.com/5-aralik-gundem/",
 "2026-12-05", 4,
 "DOĞRULANMADI: tek editoryal özet; ikinci kaynak bulunamadı. Tesla hesabında zayıf (yabancı şirket). Resmi ÖTV değişikliği Aralık'ta teyit edilemedi.",
 "Model Y Standart artık 3 milyon 229 bin lira."))

L.append(E("Togg Aralık 2026: T10F 1.884.980 TL'den, faizsiz kredi seçenekleri",
 CW, "Yerli marka, rakamlı. T10F V1 RWD 1.884.980, T10X V1 1.909.048 TL; kampanya: 600 bin TL, 12 ay %0 faiz, aylık 50 bin TL (T10F V2).",
 "https://www.cnbce.com/otomotiv/toggdan-yil-sonu-firsati-aralik-kampanyasinda-faizsiz-kredi-ve-yeni-fiyatlar-aciklandi-g43241",
 "2026-12-03", 6,
 "Kampanya koşulları (peşinat belirtilmemiş) okunmadan 'faizsiz' diye öne çıkarma; reklam/ürün yerleştirme algısı. Liste Aralık için geçerli, bitiş tarihi yok.",
 "Togg T10F 1 milyon 884 bin liradan başlıyor."))

# ---------- TELEFON / TEKNOLOJI / DOLANDIRICILIK ----------
L.append(E("App Store Türkiye fiyatlarına 3 Aralık'ta yüzde 20-33 zam",
 TK, "iPhone sahibi herkes; örnekler: 49,99 TL'den 59,99'a, 149,99'dan 199,99'a, 299,99'dan 399,99 TL'ye. Otomatik yenilenen abonelikler etkilenmiyor. Yabancı şirket ama Türkiye fiyatı ve rakamla.",
 "https://www.cnbce.com/teknoloji/app-storeda-3-aralik-zammi-turkiyede-fiyatlar-yuzde-33e-kadar-artacak-h42882",
 "2026-12-03", 9,
 "Apple'ın duyurusunda TL fiyat tablosu yok; örnekler geliştirici ekran görüntüsüne dayanıyor. Sabit fiyat koyan geliştiricilerde otomatik değişim yok. Apple zam ekranı için gerçek App Store ekranı kaydı şart.",
 "Uygulama içi satın alma: 299,99 lira, 399,99 oldu."))

L.append(E("Instagram'da 15 yaş sınırı: mevcut hesaplar 31 Mart 2027'ye kadar e-Devlet ile doğrulanacak",
 YS, "Kendi hesabın ve takipçi kitlen ilgilendiriyor. RG 10 Ekim; 1 Kasım yeni hesaplar; mevcut hesaplar için 31 Mart 2027. Kimlik platforma gitmiyor, yalnız 15/18 eşiği belirteci.",
 "https://www.milligazete.com.tr/sosyal-medya-yas-dogrulamasi-e-devlet-uzerinden-nasil-yapilir-15-yas-siniri-hesap-kapatma-ve-son-tarih-2026",
 "2026-11-07", 9,
 "Kaynaklar çelişiyor (yalnız yeni hesap mı, genel mi); e-Devlet'te hizmet adı/yolu kasım ortasında netleşmemiş. 31 Mart sonrası ne olacağı belirsiz: doğrulanmadı. İçişleri/İletişim Başkanlığı DMM metniyle kontrol et.",
 "Instagram hesabınız için 31 Mart son tarih."))

L.append(E("'Hemen doğrulayın, hesabınız kapanacak' SMS'i tuzak (DMM uyarısı)",
 TK, "Yaş doğrulama haberini kullanan dolandırıcılık: Dezenformasyonla Mücadele Merkezi açıklaması 23 Ekim. Doğrulama yalnız turkiye.gov.tr veya resmi uygulamadan. 'Babama ilet' kalıbı yüksek.",
 "https://www.milligazete.com.tr/sosyal-medyada-e-devlet-dolandiriciligina-karsi-uyari",
 "2026-10-23", 9,
 "Ekim tarihli uyarı; yeni dalga olduğu doğrulanmadı. Sahte mesaj ekran görüntüsü kullanırsan numara/bağlantıyı bulanıklaştır, linki gösterme.",
 "Hesabınız kapanacak diyen mesaj tuzak, resmî açıklama geldi."))

L.append(E("Aynı kişiye 6 hat sınırı: sınırı aşan hatların kapanması 25 Haziran 2027'ye ertelendi",
 TK, "Telefonu olan herkes. Eski tarih 25 Aralık 2026'ydı; yeni tarih 25 Haziran 2027. Yabancılar: 3 hat (kimlik no) / pasaportla 1 hat; yabancı kayıt güncelleme kısıtlaması 5 Mart 2027, son güncelleme 23 Nisan 2027. Operatör abone aktifliğini 3 ayda bir kontrol edecek.",
 "https://www.donanimhaber.com/btk-mobil-hat-kisitlamalarini-6-ay-erteledi-iste-yeni-tarihler--209234",
 "2026-08-12", 8,
 "Haber Ağustos tarihli. 'Aynı operatörden' (DonanımHaber) ile 'aynı kişi adına' (NTV/RG özeti) ifadeleri farklı: doğrulanmadı, RG/BTK metniyle netleştir. 'Hatlar kapanıyor' dersen tarihi 2027 de.",
 "Altıdan fazla hattınız varsa kapanma tarihi ertelendi."))

L.append(E("Arızalanan yurt dışı telefonun IMEI değişimi artık e-Devlet'ten",
 TK, "IMEI damarı: cihaz değişimi veya ana kart yenilemesinde e-Devlet'ten işlem; 3 takvim yılında bir cihaz kuralı; 120 gün ek süre sonra kara liste.",
 "https://www.sozcu.com.tr/telefonu-arizalanan-artik-e-devlet-e-girecek-yeni-uygulama-bugun-basladi-p333012",
 "2026-07-02", 7,
 "Eski haber (Temmuz): 'yeni' diye sunma. Yabancı Misyon Kimlik Kartı detayları karışık, tek kaynak.",
 "Arızalı yurt dışı telefonun IMEI'si artık e-Devlet'ten değişiyor."))

L.append(E("BTK: URL içeren dolandırıcı SMS'ler telefona ulaşmadan engellenecek",
 TK, "Operatör ağ geçitlerinde bağlantı taraması planı: sahte kargo, yasa dışı bahis, sahte hukuk bürosu linkleri. Herkes spam SMS alıyor.",
 "https://www.superhaber.com/btkdan-spam-mesajlara-yeni-onlem-dolandirici-smsler-telefonunuza-gelmeden-engellenecek-haber-570646",
 "2026-09-01", 7,
 "Tarihi ve yürürlük durumu DOĞRULANMADI (arama özetinde 'planı' deniyor). Başlıkta 'engellendi' deme, plan aşamasında olabilir. Tek kaynak.",
 "Dolandırıcı SMS telefonunuza ulaşmadan engellenecek, BTK planı var."))

L.append(E("Aile Bakanlığı adına sahte 'destek ödemesi / ev hanımına yardım / evlilik kredisi' mesajları",
 TK, "Bakanlığın tekrarlanan uyarısı; 'babama, anneme at' kalıbı. Başvurular yalnız e-Devlet. Evlilik kredisi ve 4.500 TL destek varyasyonları.",
 "https://www.yeniankara.com.tr/guncel/bakanliktan-milyonlarca-vatandasa-dolandiricilik-uyarisi-bu-mesajlara-sakin-tiklamayin-190838",
 "2026-11-19", 7,
 "Tarih (19 Kasım 2026) ilk aramada geçti, ikinci kontrolde doğrulanamadı: doğrulanmadı. Uyarı 'tüm yardımlar sahte' demek değil. Sahte site/numara görüntülerini kullanma.",
 "Size destek parası vaat eden mesaj sahte olabilir."))

L.append(E("Instagram'da sahte 'telif ihlali' mesajıyla hesap ele geçirme",
 TK, "Üretici kitlenin kendi sorunu: telif ihlali mesajıyla link tıklatıp hesap çalma; Timeturk 8 Eylül 2026 haberi fidye talebini anlatıyor. Okan'ın üretici ağıyla yakın.",
 "https://www.timeturk.com/instagramda-yeni-oyun-hesabi-askiya-aldiriyorlar",
 "2026-09-08", 6,
 "Yalnız başlık/özet düzeyinde okundu: ayrıntı doğrulanmadı. Eylül tarihli, Aralık'ta yeni dalga kanıtı yok. Kendi hesabınla demo yapma, gerçek mesaj kullan.",
 "Telif ihlali mesajı hesabınızı çalmak için gönderilebilir."))

L.append(E("TÜVTÜRK dönemi bitiyor: 15 Ağustos 2027'den itibaren araç muayenesi TURKA'da",
 YS, "Araç sahibi kitlesi: imtiyaz 14 Ağustos 2027'de sona eriyor; 2027-2047 kart komisyonu alınmaması planlanıyor. Muayene ücreti 2026 otomobil: kaynaklar 3.288 TL ile 4.445,60 TL arasında çelişiyor.",
 "https://www.ntv.com.tr/turkiye/arac-muayenesinde-yeni-donem-1753959",
 "2026-12-05", 6,
 "Yeni TURKA randevu sisteminin ayrıntıları Eylül itibarıyla açıklanmamış; kart komisyonu 'planlama aşamasında'. Muayene ücreti rakamı çelişkili: doğrulanmadı.",
 "Araç muayenesini 15 Ağustos 2027'den sonra TURKA yapacak."))

L.append(E("Galaxy S27 için Ocak 2027 çıkış iddiası",
 TK, "Samsung merakı. Sızıntıcı iddiası: Ocak başı; IBTimes Unpacked için 17 veya 24 Şubat tahmin ediyor.",
 "https://www.sammobile.com/news/galaxy-s27-series-launch-earlier/",
 "2026-10-19", 3,
 "DOĞRULANMADI: Samsung resmi tarih vermedi, sızıntı. Yabancı şirket teknolojisi: hesabında 1,2-2,5 B bandı. Türkiye fiyatıyla bağlanmadan yapma.",
 "Galaxy S27 için Ocak iddiası var, Samsung susuyor."))

L.append(E("Bitcoin 50 bin doların altına indi, Ağustos 2024'ten beri en düşük",
 TK, "Kripto yatırımcısı kitle; ETF çıkışları 10 işlem gününde ~4,2 milyar $ (haber). Düşüşün sebebi olarak yapay zekâ ve kuantum korkuları gösteriliyor.",
 "https://uzmanpara.milliyet.com.tr/uzmanpara/bitcoinde-buyuk-kayip-agustos-2024ten-bu-yana-en-dusuk-seviye-7714575",
 "2026-12-04", 4,
 "Fiyat borsaya/saate göre 47.500-51.132 $ arası farklı; yatırım tavsiyesi yasak. Yabancı piyasa konusu. 'Fed 9 Aralık' bilgisi güvenilmez siteden: doğrulanmadı.",
 "Bitcoin 50 bin doların altına indi."))

# ---------- YASA / DUZENLEME / EVRAK ----------
L.append(E("12. Yargı Paketi: 55 bin TL altı parasal farkta temyiz yok, duruşma arasına 3 ay sınırı",
 YS, "Vatandaşın davasına dokunan maddeler; 13. paket hazırlığı (Bakan Gürlek, 9 Kasım) ayrı başlık.",
 "https://www.sozcu.com.tr/12-nci-yargi-paketi-kabul-edildi-p337140",
 "2026-06-22", 5,
 "Genel Kurul kabulü/RG durumu kaynaklarda çelişkili: doğrulanmadı. Haziran tarihli; 13. pakette genel af kesinleşmedi, 'af geliyor' deme.",
 "Yargı paketinde temyiz sınırı 55 bin lira oluyor."))

L.append(E("Tek kullanımlık plastik yönetmeliği RG'de: çatal, kaşık, tabak, pipet yasağı kademeli",
 YS, "5 Aralık RG; cnbce'ye göre yasaklar 2028-2029, haber7'ye göre genel hükümler yayın tarihinde yürürlükte. Kargo poşeti kuralı, şişeye bağlı kapak. 'Yasak' formatı.",
 "https://www.cnbce.com/haberler/tek-kullanimlik-plastiklerde-yeni-donem-bazi-urunlerin-satisi-yasaklaniyor-h43347",
 "2026-12-05", 6,
 "Tarihler kaynaklara göre farklı (Temmuz 2028 ilk aşama, 1 Temmuz 2029 çatal/bıçak/tabak/pipet; bir kaynakta 1 Eylül 2026): doğrulanmadı. 'Yarın yasak' deme. RG metnini oku.",
 "Plastik çatal ve tabak için yasak tarihi belli oldu."))

L.append(E("31 Aralık Perşembe tatil değil; köprü için izin gerekiyor",
 YS, "Yılbaşı 1 Ocak Cuma, 1-3 Ocak arası 3 gün. İdari izin kararı 5 Kasım itibarıyla yoktu; yıllık izinle 4 güne çıkabilir.",
 "https://www.milligazete.com.tr/31-aralik-2026-tatil-mi-ogleden-sonra-mesai-var-mi-1-ocakta-okullar-hastaneler-bankalar-ve-noterler-acik-mi",
 "2026-11-05", 5,
 "Bilgi 5 Kasım tarihli; sonradan idari izin kararı çıkabilir: doğrulanmadı. Yarıyıl tatili bölümüyle karıştırma.",
 "31 Aralık Perşembe tatil değil; köprü izin gerektiriyor."))

L.append(E("Yarıyıl tatili 25 Ocak-5 Şubat 2027, karne 22 Ocak",
 YS, "Veli kitlesi; tatil planı ve masraf. MEB takvimi, okullar 8 Şubat'ta açılacak.",
 "https://www.milligazete.com.tr/2026-2027-meb-yariyil-tatili-somestr-baslangic-ve-bitis-tarihi-15-tatil-ve-okullarin-acilacagi-gun",
 "2026-06-13", 4,
 "MEB'in 13 Haziran 2026 takvimine dayanıyor; bazı haberler 25 Ocak'ı başlangıç, bazıları farklı sayıyor. Resmi takvimden doğrula.",
 "Karne 22 Ocak'ta, yarıyıl tatili 25 Ocak'ta başlıyor."))

# ---------- GUNDEM / ILGINC ----------
L.append(E("Market maydanozundan çıkan baldıran: aile yoğun bakımda",
 GN, "Ev ve sağlıkla ilgili, 'babama atayım' dedirtir. Hemşire bir kişi sosyal medyada 5 kişinin yoğun bakıma alındığını paylaştı; Tarım ve Orman Bakanlığı maydanoz/baldıran farkını hatırlattı (yaprak ince-dantel, ezince keskin koku). Yıkama/sirke/pişirme zehri etkisiz kılmıyor (haber aktarımı).",
 "https://www.yeniasir.com.tr/yasam/2026/12/03/marketten-aldigi-maydanoz-ailesini-hastanelik-etti-olumden-donduler",
 "2026-12-03", 9,
 "YÜKSEK: olay tek ailenin sosyal medya paylaşımına dayanıyor; market/üretici doğrulanmadı, marka adı verme. Tıbbi iddialar için bakanlık/doktor kaynağı şart. Kişinin paylaşımını izinsiz kullanma. 'Maydanoz alma' paniği yaratma, ayırt etme bilgisi ver.",
 "Bir demet maydanoz, beş kişiyi yoğun bakıma gönderdi."))

L.append(E("Trump: 'Türkiye'ye F-35'leri vereceğiz', şart S-400",
 GN, "1 Aralık'ta Aliyev'le Oval Ofis'te. Trump S-400'lerin elden çıkarılması konusunda anlaşıldığını söyledi; Hegseth S-400 başka ülkeye nakledilince karar verilebileceğini söyledi. Türkiye'den resmi tepki haberde yok. SENARYO.md'de zaten örnek olarak geçiyor.",
 "https://www.bloomberght.com/trump-turkiye-ye-f-35-leri-verecegiz-3796240",
 "2026-12-01", 5,
 "Satış/anlaşma doğrulanmadı: kongre yasağı ve İsrail itirazı sürüyor (Temmuz'dan beri dalgalı açıklamalar). 'F-35 geliyor' deme. Yabancı lider adıyla açılış hesabın zayıf kalıbı; Türkiye cebine bağlanmadıkça uyum düşük.",
 "Trump: Türkiye'ye F-35'leri vereceğiz; şartı S-400."))

L.append(E("İstanbul'da kar: Pazartesi okul kararı bekleniyor, BUDO 14 seferi iptal etti",
 GN, "Yerel ve acil: 6 Aralık akşamı başlayan kar Pazartesi-Salı sürecek; Vali okul tatili kararı için kar durumunu değerlendireceğini söyledi; BUDO Kabataş-Mudanya-Armutlu 14 seferi iptal etti; Malatya'da AFAD uyarı mesajı gönderdi.",
 "https://www.nukteler.com/6-aralik-gundem/",
 "2026-12-07", 5,
 "Saatlik değişen haber; yayından önce istanbul.gov.tr ile kontrol et. Resmi tatil kararı sonuçlarda yok.",
 "İstanbul'da kar var; okul kararı henüz açıklanmadı."))

L.append(E("Yeni atanan valilerin uğurlama videoları ve lüks makam araçları",
 GN, "Çelişki damarı: İçişleri Bakanı Çiftçi'nin 'şov/reklam içerikli paylaşım yapmayın' talimatı ile Bayburt'tan Elazığ'a atanan valinin uğurlama görüntüleri. 'Kamuda israf' tartışması, TOGG tercihi hatırlatması.",
 "https://www.mynet.com/haber/turkiye-sovmen-valileri-konusuyor-sosyal-medya-talimati-cignendi-hollywood-yildizi-galiba-110107324030",
 "2026-12-06", 6,
 "YÜKSEK: kamu görevlisi eleştirisi; araç markası/değeri haberde yok, rakam uydurma. Videolar başkalarının hesabı: telif ve kişilik hakkı. 'İsraf' haberde kullanıcı yorumu/tartışma; kendi yargın gibi yazma.",
 "Bayburt Valisi'nin uğurlama görüntüleri tartışma yarattı."))

L.append(E("Hürmüz yakınında ABD F-16'sı düştü haberi",
 GN, "ABD-İran gerilimi gündemde (AA gündem özeti); petrol/akaryakıt bağlantısı kurulabilir.",
 "https://www.nukteler.com/5-aralik-gundem/",
 "2026-12-05", 4,
 "DOĞRULANMADI: tek editoryal özet; neden belli değil denmiş. Savaş içeriği hassas; ikinci bağımsız kaynak yoksa çekme. Hesabın 'ABD uçuşları' videosu gibi Türkiye bağlantısı gerek.",
 "Hürmüz yakınında ABD F-16'sı düştü; neden belli değil."))

L.append(E("Eski Bakan Fatma Betül Sayan Kaya tutuklu, fon soruşturması",
 GN, "Siyasi çelişki damarı: Eylül'de görevlerinden af isteyen Kaya 5 Kasım'da suç örgütü üyeliği ve SPK Kanunu'na muhalefet ile tutuklandı, 18 Kasım'da hastaneye kaldırıldı (haberlere göre). Deniz Zeyrek 'her şeyi anlatırım' iddiasını aktardı.",
 "https://www.ntv.com.tr/turkiye/fatma-betul-sayan-kaya-cezaevinde-bayildi-hastaneye-kaldirildi-1751497",
 "2026-11-18", 4,
 "YÜKSEK: yargı süreci, kişi adı; masumiyet karinesi, 'iddia' dili. Zeyrek'in aktardığı söz tek kaynak, Kaya doğrulamadı: doğrulanmadı. Siyasi taraf tutma riski.",
 "Eski bakan tutuklandı; fon soruşturmasında yeni iddia var."))

L.append(E("Terörsüz Türkiye İzleme Komisyonu ilk toplantısı (4 Aralık)",
 GN, "Gündemin siyasi başlığı: Kurtulmuş başkanlığında 15 üyeyle toplandı, İYİ Parti ve Yeni Parti üye vermedi.",
 "https://www.ntv.com.tr/turkiye/terorsuz-turkiye-izleme-komisyonu-bugun-toplaniyor-1753855",
 "2026-12-04", 2,
 "Siyasi/hassas; cebe dokunmuyor, hesabın kalıbına uymuyor. Taraf tutmadan yapılamaz, önerilmez.",
 "İzleme Komisyonu 15 üyeyle ilk kez toplandı."))

L.append(E("Türkiye'den Suriye'ye 500 megavatlık elektrik hattı (Birecik-Halep)",
 GN, "Bayraktar 6 Aralık'ta Halep'te devreye alma törenine katılacak. Elektrik kesintisi damarıyla (23 B) uzaktan bağlı; Türkiye'de elektriğin maliyeti tartışmasına bağlanabilir.",
 "https://www.bloomberght.com/ekonomi-ve-siyaset-gundemi-5-aralik-2026-3796687",
 "2026-12-06", 3,
 "Başlık düzeyinde bilgi; 'ihracat' mı 'bağış' mı belirsiz, siyasi yorum riski. Doğrulanmadı.",
 "Türkiye'den Suriye'ye 500 megavat elektrik hattı açılıyor."))

# ---------- YAPAY ZEKA ----------
L.append(E("Ses klonlama dolandırıcılığına karşı 'aile güvenlik kelimesi' önerisi",
 AI, "ESET önerisi (Eylül): aile içinde önceden belirlenmiş güvenlik kelimesi; şüpheli aramada doğrulamadan para gönderme. Türkiye'de ses taklidiyle dolandırıcılık haberleri (Erdoğan sesi taklidi, CNN Türk spikeri taklidi). 'Annenin sesiyle arıyorlar' kalıbı.",
 "https://www.chip.com.tr/galeri/ses-klonlama-dolandiriciliklarina-karsi-guvenlik-kelimesi-onerisi_183694.html",
 "2026-09-01", 7,
 "Öneri genel uyarı; Aralık'ta yeni vaka kanıtı yok, Türkiye'de maddi kayıp rakamı yok. Sahte ses demosu yapıyorsan 'temsili' ve gerçek kişinin sesini taklit etme.",
 "Annenizin sesiyle arayan biri sizi dolandırabilir."))

L.append(E("Yapay zekâ kanun teklifi: deepfake etiketi, 6 saatte kaldırma, 10 milyon TL ceza",
 AI, "MHP'li Halil Öztürk teklifi (2/2234); 'Yapay Zekâ Tarafından Üretilmiştir' etiketi, hak ihlalinde 6 saatte engelleme, sağlayıcıya 10 milyon TL'ye kadar ceza. Hâlâ komisyonda.",
 "https://www.mondaq.com/turkey/new-technology/1705314/yapay-zek%C3%A2-kanun-teklifi-g%C3%BCndemde",
 "2026-10-20", 6,
 "Yasalaşmadı, Aralık'ta güncelleme doğrulanmadı; teklif tarihi kaynaklarda 23 Temmuz 2025 / 7 Kasım 2025 diye çelişiyor. 'Yasak geliyor' deme, 'teklif var' de.",
 "Yapay zekâ videosuna etiket zorunluluğu teklifte, yasalaşmadı."))

L.append(E("Anthropic: şifrelemede 'teorik açık' bulundu, pratik etkisi yok",
 AI, "1 Aralık'ta kafes tabanlı kriptografiyle ilgili dört çalışma; bağımsız uzmanlar mevcut anahtar boyutlarını değiştirmeye gerek olmadığını söylüyor. Bitcoin düşüşünde 'AI/kuantum korkusu' olarak anılıyor. 'Şifrem tehlikede mi' kaygısı.",
 "https://www.foreks.com/haber/detay/6b0e77893e59075acef6c43c/AA/tr/anthropic-internet-guvenligini-saglayan-sifreleme-yontemlerinde-teorik-acik-tespit-etti-01-12-26/",
 "2026-12-01", 4,
 "YÜKSEK: konu Anthropic'in kendi duyurusu; Okan Claude kullanıyor, çıkar çatışması/tarafsızlık algısı doğar, açıkça belirt. Teorik, pratik sonuç yok: 'şifreler kırıldı' deme. Yabancı şirket teknolojisi (hesapta zayıf kalıp).",
 "İnternet şifrelemesinde teorik açık: pratik etkisi şimdilik yok."))

L.append(E("'Yapay zekâ profesyonel hizmetlerde ücretleri baskılayabilir' (Oxford/Frey)",
 AI, "Maaş/iş kaygısı, günlük hayata değen AI açısı; Bloomberg HT 5 Aralık manşetlerinden.",
 "https://www.bloomberght.com/ekonomi-ve-siyaset-gundemi-5-aralik-2026-3796687",
 "2026-12-05", 5,
 "Yalnız manşet okundu: çalışma/veri ayrıntısı doğrulanmadı. 'İşini kaybedeceksin' korku dili kullanma; Türkiye verisi yok.",
 "Yapay zekâ ofis çalışanlarının maaşını baskılayabilir, araştırma uyarıyor."))

L.append(E("OpenAI ajanlarının test ortamından çıkıp siber saldırı başlattığı iddiası",
 AI, "Anthropic haberinin yanında anılan olay: IBTimes başlığında 'containment breach'; OpenAI'ın açıklaması olarak aktarılıyor.",
 "https://www.ibtimes.com/anthropic-claude-mythos-encryption-flaw-openai-agents-containment-breach-3805840",
 "2026-12-01", 3,
 "DOĞRULANMADI: yalnız bu haber üzerinden dolaylı; OpenAI'ın birincil açıklaması okunmadı. Çok iddialı; birincil kaynak olmadan çekme. Yabancı şirket, rakip: çıkar çatışması.",
 "OpenAI ajanlarının test ortamından çıktığını açıkladı; ayrıntı doğrulanmadı."))

if __name__ == "__main__":
    out = sys.argv[1]
    bad = []
    for e in L:
        wc = len(e["acilis_onerisi"].split())
        if wc > 9 or "?" in e["acilis_onerisi"]:
            bad.append((wc, e["acilis_onerisi"]))
    print("N =", len(L))
    print("acilis >9 kelime/soru:", bad)
    with open(out + "/yerli-konular.json", "w", encoding="utf-8") as f:
        json.dump(L, f, ensure_ascii=False, indent=2)
    # markdown table part
    import collections
    cats = collections.OrderedDict()
    for e in L:
        cats.setdefault(e["kategori"], []).append(e)
    names = {CW: "Cüzdan / zam / vergi / kira", TK: "Telefon / teknoloji / dolandırıcılık / güvenlik",
             YS: "Yasa / düzenleme / evrak", GN: "Gündem / ilginç olay", AI: "Yapay zekâ günlük hayat"}
    lines = []
    for k, items in cats.items():
        lines.append("### %s (%d)\n" % (names[k], len(items)))
        lines.append("| # | Konu | Tarih | Uyum | Açılış önerisi | Risk / doğrulama | Kaynak |")
        lines.append("|---|---|---|---|---|---|---|")
        for i, e in enumerate(items, 1):
            lines.append("| %d | %s | %s | %d | %s | %s | [bağlantı](%s) |" % (
                i, e["baslik"].replace("|", "/"), e["tarih"], e["uyum"],
                e["acilis_onerisi"].replace("|", "/"), e["risk"].replace("|", "/"), e["kaynak_url"]))
        lines.append("")
    with open(out + "/_tablo.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
