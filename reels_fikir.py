"""Haber, çekim için çıkış noktasıdır. Sonucu izleyiciye deney veya belge gösterir.

Kuralın her desenini başlıkta ara. Yayıncı, özet veya kümedeki başka haberler
konuyu değiştirmesin. Eşleşme yoksa sıradan bir manşetten çekim planı üretme.
"""
import re

from hesap_uyum import kat


def konu(desenler, tur, baslik, acilis, ilk, dene, sonuc):
    return ([re.compile(r'\b(?:' + d + ')') for d in desenler],
            dict(tur=tur, baslik=baslik, acilis=acilis, ilk=ilk, dene=dene, sonuc=sonuc))


KONULAR = [
    konu(['whatsapp', 'fotograf|video|photo|media', 'kalite|orijinal|sikistir|quality|compression|hd\\b'],
         'Karşılaştırma', 'WhatsApp’ta fotoğrafın neresi bozuluyor?',
         'Bu küçücük yazıyı WhatsApp’tan iki farklı şekilde göndereceğim.',
         'Bir kitap kapağının en küçük yazısına yakınlaş.',
         'Aynı fotoğrafı iki farklı kalite seçeneğiyle gönder. Alıcı telefonda aynı harfleri eşit ölçüde büyüt.',
         'Hangi yazının okunabildiğini göster. Dosya boyutlarını yan yana koy.'),
    konu(['avukat|icra|haciz', 'sahte|dolandir|tuzak|tuzag', 'whatsapp|sms|mesaj'],
         'Mesaj incelemesi', 'Gerçek avukat adıyla gelen sahte icra mesajı',
         'Avukatın adı gerçek, icra mesajı sahte.',
         'Temsilî sohbet ekranında avukat adını ve ödeme talebini ayrı ayrı işaretle.',
         'Kaynakta anlatılan vakada hangi bilgilerin kopyalandığını göster. Gerçek isim, IBAN veya bağlantı kullanma.',
         'Mesajı kapat. Bağımsız olarak açtığın resmî sorgu ekranını kişisel veriler görünmeden göster.'),
    konu(['whatsapp', 'scam alert|dolandiricilik uyari|dolandirici uyari'],
         'Ekran kaydı', 'WhatsApp’ın dolandırıcılık uyarısı ne zaman çıkıyor?',
         'WhatsApp’ın bu uyarısındaki tek bir satıra dikkat edin.',
         'Önce uygulamanın kendi uyarı örneğini tam ekran göster.',
         'Duyurudan uyarının hangi durumda çıktığını bul. Uyarı metniyle o satırı eşleştir.',
         'Kendi sürümünde özelliğin görünüp görünmediğini göster. Uyarı gelmeyen mesajı güvenli sayma.'),
    konu(['apple watch|akilli saat', 'grok|claude|chatgpt|gemini|yapay zeka'],
         'Sesli deney', 'Bilekteki asistan pazar listesini doğru yazacak mı?',
         'Bir kilo elma, yarım kilo armut… Vazgeçtim, elmayı çıkar.',
         'Saat mikrofonuna konuşurken masada iki meyve dursun. Elmayı kadrajdan çıkar.',
         'Haberdeki uygulamayı saatte aç. Listeyi düzeltmeyle birlikte tek nefeste söyle. Arada kaydı kesme.',
         'Ekrandaki son listeyi göster. Sadece yarım kilo armut kaldıysa iki talimatı da anlamış demektir.'),
    konu(['gpt-?\\d|chatgpt|gemini|claude|grok', 'yeni model|modeli|new model|yeni surum|new version'],
         'Kör test', 'Yapay zekâ indirimli fişteki hatayı bulacak mı?',
         'Bu fişte bir ürün iki kere geçmiş. Kasadaki hatayı yapay zekâya bulduracağım.',
         'Üç ürünü ve üzerinde indirim satırı da olan temsili fişi masaya koy.',
         'Fişi ve ürünleri metin olarak gir. Modelden fazla satırı bulmasını ve düzeltilmiş toplamı hesaplamasını iste. Model adını göster.',
         'Fazla satırı çizip kendi hesabınla yanıtı karşılaştır. Tek örneğin sonucunu göster.'),
    konu(['whatsapp|instagram|youtube|tiktok|android|iphone', 'izleme gecmis|watch history'],
         'Ekran kaydı', 'Kaydetmeden geçtiğim videoyu yeniden buluyorum',
         'Bu videoyu beğenmeden, kaydetmeden geçiyorum.',
         'Kendi test videonu kaydırıp uygulamayı kapat.',
         'Uygulamayı yeniden aç. Geçmiş bölümünde önce az önce gördüğün videoyu ara. Özel kayıtları gizle.',
         'Bulduysan aynı karede durdurup izlediğin yolu göster. Eksikse hangi geçmiş ayarının açık olduğunu göster.'),
    konu(['iphone|android|telefon|galaxy|pixel', 'pil sagli|pil omru|sarj tuket|battery life|battery health|battery drain'],
         'Ekran kaydı', 'Şarjı en çok yiyen uygulamayı tahmin et',
         'En uzun kullandığım uygulamayla en çok pil harcayanı yan yana koyuyorum.',
         'Telefonun ekran süresi sıralamasında birinci uygulamayı göster.',
         'Pil kullanımını aynı tarih aralığında aç. İki listenin ilk üç sırasını eşleştir.',
         'Hangi sıranın değiştiğini göster. Varsa arka plan süresini de aynı kareye getir.'),
    konu(['iphone|android|telefon|google maps|instagram|whatsapp', 'konum|location sharing|precise location'],
         'Gizlilik testi', 'Telefonun konumunu ne kadar dar bir alanda gösteriyor?',
         'Aynı noktada duruyorum. Sadece konum iznini değiştireceğim.',
         'Kişisel adreslerden uzakta, haritadaki konum çemberini göster.',
         'Uygulama destekliyorsa yaklaşık ve kesin konumu aynı ölçekte kaydet. Sonra eski izni geri yükle.',
         'İki kaydı üst üste getir. Harita ölçeğini ve çemberin sınırını işaretle.'),
    konu(['iphone|android|telefon|whatsapp', 'bildirim|notification', 'kilit|gizli|lock screen|privacy'],
         'Gizlilik testi', 'Kilitli telefonda mesajın ne kadarı okunuyor?',
         'Telefon kilitli. Şimdi kendime dört kelimelik bir mesaj göndereceğim.',
         'Test hesabından dört kelimelik bir mesaj gönder. Kilit ekranını yüz tanıma devreye girmeden kaydet.',
         'Bildirim önizlemesini değiştirip telefonu yeniden kilitle. Aynı mesajı tekrar gönder.',
         'İki ekranı dondur. İsim ve mesaj metninden hangilerinin hâlâ göründüğünü işaretle.'),
    konu(['chatgpt|gemini|claude', 'hafiza|gecici sohbet|memory|temporary chat'],
         'Kör test', 'Yeni sohbette uydurma ismimi hatırlayacak mı?',
         'Bu sohbetin başında kendime Mor Mandalina adını verdim.',
         'Test hesabında uydurma adı yaz. Gerçek kişisel bilgi kullanma.',
         'Hafıza durumunu göster. Yeni sohbet başlatıp adı ipucu vermeden sor. Geçici sohbet varsa aynı soruyu orada da dene.',
         'Yanıtları yan yana göster. Hatırlamamasından verilerin silindiği sonucunu çıkarma.'),
    konu(['iphone|android|telefon|pixel|galaxy', 'depolama|storage', 'alan|yer ac|free up|space'],
         'Önce ve sonra', 'Bir videoyu silince kaç MB geri geliyor?',
         'Bu videoyu sileceğim, boş alan sayacından gözünüzü ayırmayın.',
         'Yeni çektiğin test videosunun boyutunu ve cihazdaki boş alanı göster.',
         'Yalnızca bu test videosunu sil. Boş alanı tekrar kaydet. Son silinenler klasöründe dosyanın durumunu göster.',
         'İlk ve son sayacı yan yana koy. Bulut kotası ile telefon belleğini ayrı tut.'),
    konu(['whatsapp|instagram', 'mesaj duzenle|mesaji duzenle|edit messages|edit sent'],
         'İki ekran', 'Mesajı düzelttiğimde karşı tarafta ne görünüyor?',
         'Saat üçte buluşalım yazıyorum. Sonra üçü beş yapacağım.',
         'İki test telefonunu yan yana koy. İlk mesaj her ikisinde de görünsün.',
         'Gönderen ekranda saati değiştir. Alıcıdaki bildirimi ve açık sohbeti ayrı ayrı kaydet.',
         'İki saatin nerede kaldığını ve düzenleme ibaresini yakın planda göster.'),
    konu(['whatsapp|instagram', 'bir kez goruntule|view once'],
         'İki ekran', 'Tek seferlik fotoğrafı ikinci kez açmayı deniyorum',
         'Bu fotoğrafı açıp kapatacağım. Sonra aynı mesaja tekrar dokunacağım.',
         'İki test hesabı arasında renkli bir kâğıdın fotoğrafını tek seferlik gönder.',
         'Alıcının ekranını dışarıdan çek. Fotoğrafı aç, kapat ve sohbete geri dön.',
         'İkinci dokunuştaki sonucu ve gönderenin ekranındaki işareti aynı anda göster.'),
    konu(['imei', 'kayit ucret|harc|zam|yeniden degerleme'],
         'Hesap makinesi', 'Yurt dışından telefon getirince fiyat farkı kalıyor mu?',
         'İki etikette aynı telefon var. Birine kayıt ücretini ekleyeceğim.',
         'Aynı hafıza ve modelin iki güncel satış fiyatını tarihleriyle göster.',
         'Kurun tarihini ve geçerli kayıt ücretini resmî kaynaktan teyit et. Yurt dışı fiyatını liraya çevirip harcı ekle.',
         'İki tutar arasındaki farkı göster. Yol masrafı gibi hesaba girmeyen kalemleri belirt.'),
    konu(['youtube|spotify|netflix|icloud|google one|chatgpt', 'abonelik|premium|uyelik', 'zam|fiyat artis|price hike|raises prices'],
         'Hesap makinesi', 'Abonelik zammının bir yıllık karşılığı',
         'Bu aboneliğin aynı paket için iki ayrı fiyatı var. Aradaki farkı on ikiyle çarpıyorum.',
         'Eski ve yeni aylık tutarı aynı ülke ve aynı paketin bildiriminden göster.',
         'Tarihleri işaretle. Yeni aylık ücretten eskisini çıkar ve farkı on ikiyle çarp.',
         'Aylık farkı ve fiyat sabit kalırsa on iki ayda oluşacak farkı ayrı göster.'),
    konu(['robot kopek|robot dog', 'yuk tasi|payload|carrying capacity'],
         'Ölçek deneyi', 'Robot köpeğin sırtındaki yük kaç şişe su ediyor?',
         'Bu robotun taşıdığı söylenen ağırlığı su şişeleriyle göstereceğim.',
         'Bir şişeyi tart. Tartıdaki değeri ve üreticinin yük iddiasını yan yana koy.',
         'Teknik belgede cihaz ağırlığı ile yük kapasitesini ayır. Kapasiteyi dolu şişenin tartılan ağırlığına böl.',
         'Şişe sayısını görsel olarak çoğalt. Bunun üretici beyanına dayanan bir benzetme olduğunu belirt.'),
]


def fikir_bul(baslik):
    t = kat(baslik)
    for desenler, fikir in KONULAR:
        if all(rx.search(t) for rx in desenler):
            return fikir.copy()
    return None
