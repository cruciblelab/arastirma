# Yılbaşı süsleme nesneleri · 1 · Yerel üretim testi

**Sürüm:** 1 · **Durum:** taslak · **Tarih:** 2026-11-27

> Bu rapor tıbbi tavsiye değildir; sağlıkla ilgisi yoktur. Üretim sürdüğü için taslaktır; bütün nesneler bitince bölümler tamamlanıp yayınlanacak.

## Soru ve kapsam

Fotoğrafı geometriyle süsleyen uygulama için gerçekçi, şeffaf arka planlı süs nesneleri ücretsiz nasıl üretilir? Ölçülenler: hangi araç kullanılabildi, nesne başına süre, gözle kalite. Kapsam dışı: uygulamanın kendisi, canlı kamera (AR) modu, ticari lisans incelemesi.

## Test günlüğü (kısa notlar)

| # | Deneme | Sonuç |
|---|---|---|
| T1 | Kodla çizilmiş süsler (prototip v1-v3, `prototip/susle.py`) | Yer seçimi kısmen doğru, görünüş yapay; fotoğrafı karartmak kasvetli yaptı. Kullanıcı beğenmedi |
| T2 | Canva görsel üretimi (fotoğraf düzenleme) | Bina süslendi ama sahne gece + karlıya çevrildi; tek nesne istenince sahne üretti. 3 görselde kredi bitti, arka plan silme ücretli (Pro) |
| T3 | Hugging Face bağdaştırıcısı | Space çalıştırma bağdaştırıcıda kapalı (`gradio=none`); anonim GPU kotası dolu |
| T4 | Meshy (3B ve 2B) | Giriş tamam, 100 kredi görünüyor ama ücretsiz planda API ile görev oluşturma kapalı (HTTP 402). Kredi harcanmadı |
| T5 | Z-Image-Turbo Q8, 768 px, CPU | Adım başına 437 sn, görsel başına ~1 saat; durduruldu |
| T6 | Aynı model, 512 px + flash attention | Adım başına ~92 sn; 8 adım ≈ 12,5-13 dk. Kabul edildi |
| T7 | 01 ışık ampulü (siyah zemin) | 786 sn. Filament, cam yansıması, yeşil duy gerçekçi |
| T8 | 02 süs topu (beyaz zemin) | 748 sn. Parlak kırmızı küre, altın kapak; gölgesiz zemin kesmeye uygun |
| T9 | 03_hediye hediye kutusu | 729 sn. Dokulu kırmızı kâğıt, saten altın kurdele, çapraz açı; gerçekçi |
| T10 | 04_sapka_on noel şapkası (önden) | 757 sn. Kadife doku ve kürk çok gerçekçi. Risk: beyaz kürk beyaz zeminde; arka plan silmede kenar kaybı olabilir |
| T11 | 05_sapka_capraz noel şapkası (çapraz) | 747 sn. BAŞARISIZ AÇI: öndekiyle neredeyse aynı kompozisyon. Aynı tohum (7) + benzer istem = aynı görüntü. Açıyı yazıyla istemek güvenilir değil; farklı tohum ya da 3B yol gerekli |
| T12 | 06_cam_celengi çam çelengi şeridi | 820 sn. İğne yaprak, kozalak, yemiş ve küçük ışıklar gerçekçi. Uçlar sivri: uzun kenarda orta kısım tekrar eden parça, uçlar başlangıç/bitiş parçası olarak kullanılmalı |
| T13 | 07_kar_seridi kar şeridi | 805 sn. Doku, mavi gölge, parıltı gerçekçi; kenardan kenara uzandığı için tekrarlı döşemeye uygun. Altta ince metal pervaz görünüyor, kesmede kırpılacak. Lacivert zemin kolay ayrılır |
| T14 | 08_sapka_yan noel şapkası (yandan) | 731 sn. BAŞARISIZ AÇI (doğrulandı): üç şapka da aynı kompozisyon. Sonuç: yön gerektiren nesnelerde açı istemle değil, farklı tohum + başka istem ya da 3B modelle sağlanmalı |
| T15 | Arka plan silme: rembg isnet-general-use (+ alpha matting) | Ampul, süs topu, hediye temiz. BAŞARISIZ: şapka ponponları kayboldu ya da gri hayalet oldu (beyaz kürk beyaz zeminde); çelengin çoğu yarı saydam kaldı |
| T16 | Arka plan silme: BiRefNet (birefnet-general) | 8/8 temiz: ponponlar ve çelengin tamamı korundu, gölge kalmadı. ~4 GB bellek; art arda çalıştırınca bellek taştı, her nesne ayrı süreçte kesilince sorun çözüldü. Beyaza uzaklık renk anahtarı çelengi korudu ama gölgeyi gri hale olarak bıraktı |
| T17 | Kar: lacivert renk anahtarı + koyu-gri piksel silme | Pervaz silindi. Küçük kusur: üst kenarda çok ince soluk çizgi |
| T18 | 09 şapka, farklı tohum (21) + açık açı tarifi ("kamera tam 90° yanda") | 832 sn. KISMEN BAŞARILI: ilk üçünden açıkça farklı (dik duruş, yatay kürk bant, ponpon sağda) ama kesin yan profil değil |
| T19 | 10 şapka, tohum 42 + "45° döndürülmüş" | 654 sn. BAŞARILI: dik, ponpon solda, kürk bant hafif yukarıdan oval. Elde artık 3 ayrı duruş var; yatay aynalama ters yönü bedavaya verir |
| T20 | 3B: TripoSR (MIT), önden şapkadan, CPU | 96 sn toplam (3B kod 7 sn, 16 görüntü 80 sn, mesh 5 sn; 39 bin köşe). Kaynak açının ±45°'sinde kabul edilebilir; yan ve arkada kürk bant kayboluyor, doku bulanık ve lekeli, görüntü 256 px. Sonuç: tek görselden 3B, görmediği tarafı uydurur. Bu kalitede yan açı için 2B üretim (T18-T19) daha iyi |
| T21 | Silüetten oyma kodu (`uretim/oyma_3b.py`), bilinen sentetik şekille doğrulama | İlk sürümde hata: her görünüş kendi kütle merkezine ortalanınca dönme ekseni kaydı. Düzeltme: görünüşlerin yatay kayması, oyulan hacmi en büyük yapacak şekilde aranıyor. Sonra ön/yan/arka kaynakla örtüştü. Yöntem sınırı: 4 açıda yuvarlak gövde 45°'de köşeli çıkıyor (silindir ile kare prizmanın silüetleri aynı); yuvarlak nesneler için 6-8 açı gerekli. 90°/270° etiketleri yer değiştirince hacim değişmiyor: hangi yanın hangisi olduğu silüetten anlaşılamaz, etiket doğru verilmeli |
| T22 | Şapka dönüş tablosu (tek görselde 4 açı, 1024×384) | 1002 sn. Stil tutarlı (aynı kadife, kürk, ponpon) ama gerçek dönüş değil: ponpon 3 görünüşte de sağda, ilk şapka kadrajdan taşmış. 3B için kullanılamaz |
| T23 | Hediye dönüş tablosu + oyma | Stil tutarlı ama 4 görünüş de çapraz köşe açısı. Oyma: kutu tanınıyor ama sekizgen (yanlış açı etiketi) ve doku çizgili/lekeli, kurdele 45°'de çift. Sonuç: oyma doğru çalışıyor, çıktı girdi kadar iyi; tutarlı ve doğru açılı görünüş üretimi (Zero123++ gibi çok açılı model) gerekli |
| T24 | Oyma koduna yükseklik açısı + dikey hizalama; sentetik şekil 6 açıdan (Zero123++ açıları) | Gövde artık yuvarlak (4 açıdaki köşelilik gitti); kol ve küre doğru tarafta. Kalan sınır: ince kolun derinliği tam oyulamıyor, hafif eğiklik |
| T25 | Zero123++ v1.2 (CPU, 36 adım), yatık şapkadan 6 açı | 630 sn üretim (adım ~16 sn; tahmin 30-60 dk idi). Stil tutarlı ama bazı görünüşlerde 2-3 ponpon; şapka sönük. Oyma: topak şekil, beyaz lekeler; TripoSR'den kötü |
| T26 | Zero123++, dik şapkadan (10) 6 açı | 695 sn. BAŞARILI: tek ponpon, dönüşle mantıklı yer değiştiriyor, kürk bant her açıda tam halka. Ders: model dik, ortalanmış nesneyle iyi çalışıyor |
| T27 | T26'nın 6 görünüşünden oyma | Şekil tanınır şapka; renk kötü: kırmızı kürke taşıyor, yamalı ve pikselli (128 ızgara, birkaç piksel hizalama hatası, tek görünüşten renk). SONUÇ: fotoğraf modu için 3B gereksiz; Zero123++'ın 6 görünüşü + orijinal = aynı şapkanın 7 açısı, kafa açısına en yakını seçilir. 3B yalnız canlı AR için; orada GPU'lu yeniden kurma (ör. InstantMesh) gerekli |
| T28 | Daha iyi 3B modeller araştırması (Hugging Face, Kasım 2026) | Güçlü açık modeller hepsi GPU istiyor: TRELLIS.2-4B (MIT, ≥24 GB), Idol (Apache 2.0, 7,2 GB, Gaussian splat), Hunyuan3D-2.1 (özel lisans). Bu makinede çalışmaz; Space'leri uzaktan çağırma yolu seçildi. Bağdaştırıcı bu oturumda hâlâ `gradio=none`; Space doğrudan Gradio istemcisiyle çağrıldı. Anonim kota dolu; hesap anahtarı Space adresine ağ katmanında eklendi |
| T29 | Idol, dik şapkadan (10) 3B splat (524 bin Gaussian) | **19 sn.** BAŞARILI: 8 açıda aynı şapka, tek ponpon dönüşle doğru yer değiştiriyor, kürk bant tam halka, arkada da kadife doku. TripoSR, Zero123++ ve oymadan açık farkla iyi |
| T30 | Idol: hediye kutusu, yatık şapka (04), dik şapka (09); 131 bin Gaussian | 15-18 sn/nesne. Kutu gerçek küp, kurdele 4 yüzde, fiyonk üstte. Yatık şapka (Zero123++'ta ponponu çoğaltan) Idol'da tutarlı. Görüntülerdeki beyaz benek ve arkadan sızan kurdele büyük ihtimalle bizim kaba işlemci çizicimizin (`splat_ciz.py`: saydamlık birleştirmesiz nokta çizimi) kusuru; kesin ayırmak için gerçek splat çizici gerekli |
| T31 | Idol splat'leri gerçek görüntüleyicide (SuperSplat, telefonda Chrome) | Kullanıcı 2 dosyayı açtı. Şapka ve kutu her açıdan gerçekçi: kadife, kürk, fiyonk hacimli; kutunun görülmeyen altında kurdele doğru biçimde çaprazlanıyor, şapkanın ağzı açık ve içi kırmızı. Kusurlar küçük: kadifede kaynaktan gelen koyu lekeler, alttan yassı ponpon, yakında kurdelede koyu noktacıklar ("tepeden incelen fiyonk" iddiası T32'de yanlış çıktı). Kullanıcı yorumu: kadifedeki koyu lekeler doğallık veriyor, kalsın. Bizim `splat_ciz.py` görüntülerindeki benek ve sızmaların çoğu çizicinin kusuruymuş. SONUÇ: Idol çıktısı uygulamada kullanılabilir kalitede |
| T32 | Düzeltme: "tepeden fiyonk inceliyor" iddiası | Kullanıcı karşılaştırma istedi. Kutu tam tepeden ve tam alttan çizildi: tepeden fiyonk dolgun, 4 halka tam. "İnce" sanılan ekran görüntüleri kutunun ALT yüzüymüş (kurdele çaprazı, kenardan arkadaki fiyonğun ucu görünüyor). İddia yanlıştı; kutuda bu kusur yok. Ders: tek ekran görüntüsünden yön çıkarmadan önce bilinen eksenle karşılaştırma yapılmalı |
| T33 | Gerçek splat çizicisi: kendi WebGL2 kodumuz (`uretim/splat_gorsel/`), ekransız Chromium (SwiftShader) | EWA izdüşümü + uzaktan yakına saydamlık birleştirme. Benekler kayboldu, SuperSplat kalitesi; kare başına ~2,3 sn. 4 nesne × 24 açı (15°) × 2 yükseklik (0°, 20°) = 192 şeffaf görsel, 7,5 dk. Her nesne bütün açılarda ortak kutuyla kırpıldı (aynı ölçek/konum), WebP (saydam, Android'de doğrudan): toplam 9,5 MB |
| T34 | Birleştirme v4.0 (`prototip/birlestir.py`): gerçek nesneler, karartma yok | Otobüs çatısında çelenk gerçekçi, şapka gerçekçi ama küçük ve havada. BAŞARISIZ: kar şeritleri dikey yüzeylerde dikdörtgen yama; hediye kutuları havada uçtu (zemin bilinmiyor); kaldırımda tek ampul |
| T35 | v4.1: hediye otomatik yok (uygulamada dokunarak), kar yalnız çelenkli üst kenarda ve uçları yumuşak, ampuller büyük/sık/sarkık, şapka büyük ve alna oturuyor | Şapka başa oturdu; binadaki sarkık ampul zincirleri kafe ışığı gibi doğal. Dikey kenarlarda üst üste ampul sütunları yapay; kar hiç konmadı (uygun kenar kalmadı) |
| T36 | v4.2: dikeye yakın (≥55°) kenarlara ampul yok | Yapay sütunlar gitti. Kalan: süs seyrek; otobüs eteğinde zemine yakın zincir; ikinci adam yine şapkasız (poz modeli bulamıyor); kar yok |
| T37 | Kullanıcı geri bildirimi (v4.2) + 4 gerçek fotoğraf (gemi dışı/içi) | "Süs aşırı seyrek, coşku yok; şapka elle yapıştırılmış gibi." Kullanıcı fotoğrafları depoya konmadı, yalnız sonuç notları |
| T38 | v5 (`prototip/birlestir5.py`): kenar birleştirme, yoğun peri ışıkları, çapraz çizgilere renkli donanma ışıkları, dikeylere sarmal ışık, çelenk, yağan kar; gündüz + akşam modu | İlk sürüm: coşku geldi ama parıltılar beyaz şeritlere dönüştü, sarmal düz çizgi gibi, akşam modu puslu. Düzeltme: parıltı yarıçapı ve geniş hale düşürüldü, sarmal genliği ~2 kat, akşam = pozlama ×0,62 + hafif mavi ton |
| T39 | Gemi bölgesi (DeepLab "boat") | İlk hâlde su yansımasına ve pencere çerçevesine ışık kondu. Düzeltme: en büyük gemi bileşeni; su çizgisinin altı kapalı; geminin kolonlarında gökyüzü yalnız çapraz/dikey (halat, direk) için açık; yatay süs ve çelenk yalnız gövdede (gökyüzü teline çelenk asılıyordu). Sonuç: pencere ve vapur fotoğraflarında halatlarda donanma ışıkları, güvertelerde çelenk + peri ışıkları; deniz/gök temiz |
| T40 | 3B şapka yüz duruşuyla | Yüz noktaları (MediaPipe Face Landmarker) ile yaw/pitch/roll; Idol şapkası tam o açıdan WebGL'de çizilip ışık, renk tonu, netlik ve tanecik yüze uyduruldu, alına gölge. Küçük yüzler için poz modeliyle baş bulunup kırpılıp büyütülerek yüz modeli çalıştırıldı (38 px yüz bulundu). İlk deneme küçük ve sağa kaymış, saçın üstünde duruyordu; saç bölütleme ile baş genişliği ve merkezi ölçülünce şapka saçı sarıp alna oturdu |
| T41 | Kullanıcı geri bildirimi (v5) | "Doğallık yok; ışık ve kar fotoğrafın önündeki bir camdaymış gibi; saçma yerlerde, gemiyi kapatmış." Teşhis: derinlik yok (her şey aynı boyda), ışık çevreyi etkilemiyor, önden geçen nesne yok, güneşli fotoğrafta kar, yer seçimi kör, kalın çelenk ayrıntıyı örtüyor |
| T42 | v6 (`prototip/birlestir6.py`): Depth Anything V2 Small (ONNX, Apache 2.0, 0,4 sn) | Ampul boyu/aralığı ve çelenk derinlikle ölçeklenir; öndeki nesnenin arkasındaki ampul gizlenir (bir fotoğrafta 60 ampul); ışık sızması yüzeyi kendi renginde ve yalnız aynı derinlikte aydınlatır; kar yalnız akşam modunda, 3B derinlikte, nesnenin arkasındaysa görünmez; çelenk yalnız altı sade kenara. İlk denemede kar taneleri dev ve sızma gökyüzünü aydınlatıyordu, düzeltildi. Sonuç: gündüz görüntülerinde ışıklar ölçek ve perspektif olarak sahneye oturdu (halatlardaki donanma gerçek gibi); "cam" hissi azaldı ama tamamen gitmedi |
| T43 | Yapay zekâ uyumlaması, resmî Qwen-Image-Edit-2511 Space | Her istekte 360 sn GPU istiyor, ücretsiz hesap sınırını aşıyor; adım/çözünürlük düşürmek değiştirmiyor. Kullanılamadı |
| T44 | Qwen-Image-Edit-2511 + Lightning + Anything2Real (Space prithivMLmods/...-LoRAs-Fast), 4 adım | ~5 sn. İç mekân: en doğal sonuç (ışıklı çelenkler kapı çerçevesinde, ışık duvara vuruyor). Pencere: BAŞARISIZ, istenmemiş çelenk ve kar ekledi, camda anlamsız yazı uydurdu, gemi adını bozdu, kadrajı değiştirdi. Model kontrolü elden alıyor |
| T45 | Hibrit: yapay zekâ sonucu yalnız süs bölgesinde + ECC hizalama + güvenlik eşiği | Hizalamasız hâlde çift görüntü (hayalet). ECC ile iç mekân hizalandı (benzerlik yeterli), yazılar ve süssüz alanlar korundu. Pencere fotoğrafında benzerlik 0,71: güvenlik kuralı yapay zekâ sonucunu reddedip v6'yı bıraktı |
| T46 | Kullanıcı isteği: saf yapay zekâ bizim nesnelerimizi aynen kullansın, her seferinde baştan değişmesin. Kullanıcı yapay zekânın pencere çerçevesine çelenk asmasını beğendi (ileride: pencere + gemi ayrı algılansın) | Not edildi |
| T47 | v7 (`prototip/yz_susle.py`): Qwen-Image-Edit-2511 çoklu görsel, görsel 1 = fotoğraf, görsel 2 = nesne referans tablosu ([nesneler/referans_tablosu.png](nesneler/referans_tablosu.png)), sabit tohum | 11 sn. Nesne tutarlılığı ÇÖZÜLDÜ: bizim çelenk (kozalak, yemiş), Edison ampul zinciri ve şapka aynen kullanıldı. Ama sahneyi baştan kurdu: pencere çerçevesi yerine korkuluk, olmayan iki insan (istemdeki "insan varsa şapka tak" + tablodaki şapka yüzünden), gemi adı bozuldu. Ücretsiz ZeroGPU kotası 3. istekte bitti (Space "xlarge" GPU); tekrarlanabilirlik testi yapılamadı |
| T48 | Telefon performansı için ölçüm (bu makine: 4 çekirdek Xeon, Python) | Adımlar: kenar bulma (LSD) 1400 px'te 130 ms, 840 px'te 47 ms; kenar birleştirme Python'da ~370 ms (yerel kodda ms düzeyi beklenir; açı kovalı `kenarlar_hizli` aynı çıktıyı veriyor). Derinlik: 518 px 320 ms, 364 px 173 ms (4 çekirdek); 364 px sonucu 518 px'le %99,4 benzer. int8 model 27 MB (fp32 99 MB), çıktı aynı (benzerlik 1,000), bu işlemcide daha yavaş (telefonda donanım hızlandırmasıyla farklı olabilir). Yüz + poz + saç ~0,3-1,4 sn (ilk yükleme dahil). Şapka çizimi Chromium açıldığı için 4,6 sn; telefonda yerel GPU çizimi ya da önceden çizilmiş açılar gerekli. İlk profil ölçümü cProfile yüküyle şişmişti (kenarlar 2,4 sn sanıldı). Uygulama boyutu: modeller ~40 MB (int8 derinlik ile) + nesneler ~10 MB |
| T49 | Telefonda ölçüm v1.0 (Xiaomi, MediaTek Dimensity 8300 / MT6897, 12 GB, Android 16) | Yüz noktaları CPU 7-26 ms, poz 38-74 ms (GPU 20-40), saç 120-280 ms, DeepLab 140-415 ms. GPU'da iki bölütleme modeli "timestamp mismatch" ile çöktü. Derinlik HİÇ çalışmadı: hazır int8 model `ConvInteger` kullanıyor, telefon ONNX Runtime'ında yok (masaüstünde çalıştığı için fark edilmedi). Derinlik hariç toplam ~0,5-0,8 sn |
| T50 | Düzeltme: kendi QDQ int8 derinlik modelimiz (`uretim/derinlik_nicemle.py`, statik nicemleme, 9 fotoğrafla kalibrasyon) + hazır fp16 | QDQ 27 MB, `ConvInteger` yok, orijinale benzerlik 0,992-0,995; fp16 50 MB, benzerlik 1,000. Ölçüm uygulaması v1.1: iki model × CPU/XNNPACK/NNAPI; bölütleme VIDEO modunda; yalnız arm64 |
| T51 | Telefonda ölçüm v1.1 (aynı cihaz, 1050×1400 fotoğraf) | Derinlik QDQ int8 CPU 230 ms (NNAPI 240 ms, kazanç yok; XNNPACK başlatılamadı); fp16 450 ms, eleme. VIDEO modu GPU çökmesini düzeltti: DeepLab GPU 60 ms (CPU 377), saç GPU 60 ms (CPU 308), poz GPU 31 ms, yüz 20-35 ms. Toplam yapay zekâ adımları ~0,4 sn; kenar ve çizimle tahmini <1 sn. Model yükleme bir kez ~1-1,5 sn. Bellek 170 MB. SONUÇ: telefon tarafı uygulanabilir; seçim: derinlik QDQ int8 CPU, bölütme ve poz GPU |
| T52 | Kullanıcı: "efekt hâlâ güzel gelmiyor, neden bilmiyorum". Tasarım eleştirisi becerisi + sonuçların %100 boyutta orijinalle yan yana incelenmesi | Bulunan nedenler: ampuller aynı boy/parlaklık/aralıkta beyaz diskler (noktalı baskı deseni, yapay düzenlilik); gündüz yanan ampul sıcak sarı görünür, beyaz gövdede beyaz disk kayboluyor; gerçek zincir bağlantı noktalarından asılıp sarkar, bizimki kenar üstüne çizgi; kablo görünmüyor; su çizgisinde bağlantısız zincir; iç mekâna kar; sarmallar konfeti gibi. Gerçek süslü gemi fotoğraflarıyla karşılaştırma için Openverse denendi, API kısıtlandı (429) |
| T53 | v7 (`prototip/birlestir7.py`): festoon fiziği | Az ve seçilmiş (en çok 7) yatay yapı + halatlar; bağlantı noktaları arasında parabol sarkma, görünür koyu kablo; bizim Edison ampul görseli derinlikle ölçeklenir, boy/eğim/parlaklık hafif rastgele; halatlarda renk tonlu ampuller; sarmal yok; zemine zincir yok; kar yalnız gökyüzü görünen akşam fotoğrafında; ışık sızması derinlikle sınırlı. %100 boyutta: kablo ve sarkma ile zincir gerçekten asılmış gibi; gündüz sıcak ampuller beyaz gövdede seçiliyor |
| T54 | Kullanıcı: "yakınlaştırınca bozulma ve kırpılma var, çizilmiş çizim yapıştırılmış gibi". 3× büyütmede teşhis | PIL `ImageDraw.line` kenar yumuşatmasız: kablo merdiven gibi tırtıklı; askı noktalarında keskin V ve görünmez askı; süsler fotoğraftan keskin ve gürültüsüz; ortam renk tonu ve temas gölgesi yok |
| T55 | v7.1: 3× süper örnekleme + ön-çarpımlı küçültme; zincir eğrisi (cosh) + askıda yumuşatma + kelepçe; fotoğrafın bulanıklığı yeniden bulanıklaştırma oranıyla ölçülüp süse eklenir (ölçülen σ 0,55-0,71, eklenen 0,35-0,55 px); fotoğraf gürültüsü (MAD, 0,4-1,1) süse eklenir; kablo/duy ortam tonunu alır, yanan cam almaz; gündüz yumuşak temas gölgesi | 3× büyütmede kablo pürüzsüz eğri, askı kelepçeli, ampuller fotoğrafla aynı netlikte. "Çizilmiş" görüntü büyük ölçüde gitti |
| T56 | Kullanıcı: askı "siyah top gibi", askı tasarlansın. Z-Image ile iki askı (`13_aski_seffaf`: yapışkanlı şeffaf plastik kanca, 968 sn; `14_aski_metal`: pirinç vidalı kanca, 737 sn) | İkisi de gerçekçi. `uretim/aski_hazirla.py`: şeffaf plastik zemine farkla alfa (düz gövde neredeyse görünmez, kenar/parlama görünür); metal doygunluk anahtarıyla; görseldeki yeşil kablo silinip en alt noktası askı noktası olarak kaydedildi. Metalde kablonun örttüğü gövde boşluğu vida-J arasına pirinç gövde çizilerek kapatıldı (kapama işlemi vida dişlerini bozduğu için bırakıldı) |
| T57 | Askılar zincire bağlandı (`birlestir7.py --aski=seffaf|metal`) | 3× büyütmede siyah nokta yerine: şeffaf askı yüzeyde ince saydam parıltı (en doğal), metal askı küçük pirinç kanca. HF ZeroGPU kotası 24 saat dolmadan yeni günde de sıfırlanmamıştı (kayan pencere) |
| T58 | Yapay zekâ uyumlaması v2: girdi = bizim v7.1 süslü fotoğraf, şapkasız referans tablosu, "yalnız var olan süsleri gerçekçileştir, ekleme yapma" istemi, sabit tohum; hibrit (maskeli + ECC) | Kota 24 saatte yenilendi (3 istek, 7-24 sn). Tekrarlanabilirlik: aynı tohum iki çalıştırma piksel farkı 0,0. İç mekân: süsler korundu ama merdivene istenmemiş ışıklı çelenk sarıldı (doğal görünüyor). Vapur: referans tablosundaki çelenk ve ampuller denizin üstüne olduğu gibi yapıştırıldı. Hibrit eklemeleri dışarıda bıraktı ama 3× büyütmede süs bölgelerinde KÖTÜLEŞTİRDİ: model 768 px çalıştığı için ampuller bulanık ve soluk, iç mekânda sarılan çelenkten yeşil hayalet sızdı. SONUÇ: v7.1 yerel çizim ayrıntıda yapay zekâdan daha iyi; uyumlama şimdilik kullanılmıyor |
| T59 | Kullanıcı: "yapay zekâ küçük mantıklı şeyler yapsın, saçmalamasın" (vapurda çelengi denizin ortasına koymuştu). Deneme: modele yalnız süslenecek parçayı ver (`prototip/yz_parca.py`): merdiven ve güverte korkuluğu kırpıldı | İKİSİ DE BAŞARISIZ: merdivende model merdiveni silip yerine çelenk koydu; korkulukta parçayı kendince yakınlaştırıp yeniden kadrajladı, bizim ampuller ve can simitleri kayboldu; hizalama bu yüzden 1,4-1,6 ölçekle yanlış oturdu. SONUÇ: bu düzenleme modeli kadraj ve nesne koruma açısından denetlenemiyor. Yerinde kalması garanti edilecek bir yol gerekirse maske ile iç boyama (inpainting) modelleri denenmeli; şimdilik yapay zekâ ana akıştan çıkarıldı |
| T60 | Android uygulaması v0.1 (`susle-apk/`): v7.1 telefona aktarıldı. Analiz (derinlik QDQ CPU, DeepLab GPU-VIDEO / CPU yedek, yüz noktaları, OpenCV LSD) bir kez; sahne (zincir, çelenk, şapka) ondan kurulur; dokununca süs silinir ya da boşluğa hediye konur, geri al; gündüz/akşam yalnız yeniden çizer. Çizim Canvas kenar yumuşatmalı (3× süper örnekleme yerine; bellek), görseller yarıya-yarıya küçültülür. Uydurma adımları aynı: netlik, ortam tonu, tanecik, temas gölgesi, sızma, parıltı, kar | Birim testleri 7/7. Testte bulunan hata: kenar birleştirme tek geçişti, uzundan kısaya sırada aradaki parça gelmeden uç parçalar ayrı kalıyordu (Python'da da var); birleşme bitene dek tekrar geçiş eklendi. APK 68 MB (derinlik 27, OpenCV 25, ONNX Runtime 18, MediaPipe 14 MB), izin yok (internet yok). Emülatör yok (KVM yok): ilk gerçek çalıştırma kullanıcının telefonunda. Şapkada saç ölçümü ve renk uydurma bu sürümde yok |
| T61 | v0.1 telefonda ilk çalıştırma | ÇÖKTÜ: bölütleme sonucu null (`categoryMask()` null nesnede). MediaPipe kodu incelendi: grafik çıktı üretmezse hata fırlatmadan null döndürüyor. ÖNEMLİ DÜZELTME: ölçüm uygulaması (T50-T51) sonucun içine hiç bakmıyordu; 'DeepLab GPU 60 ms' büyük olasılıkla sonuç üretmeyen boş bir çalıştırmanın süresiydi, geçerli sayılmamalı (CPU 377 ms da aynı şüpheyle). v0.1.1: her sonuç denetleniyor; sıra GPU-VIDEO -> CPU-IMAGE (Python prototipinin çalışan yolu) -> CPU-VIDEO -> bölütlemesiz devam; çalışan yol durum satırında yazıyor. Yüz bulucu da null'a karşı korundu |

## Yöntem

Çalıştırıcı ve modeller: [uretim/KURULUM.md](uretim/KURULUM.md). İstemler: [uretim/istemler.tsv](uretim/istemler.tsv). Sabit ayarlar: 8 adım, cfg 1.0; tohum `istemler.tsv`de (ilk 8 nesne 7). 3B: [uretim/uc_boyut.py](uretim/uc_boyut.py) (TripoSR; torchmcubes yerine PyMCubes kullanılır, bkz. KURULUM). Işık ampulü siyah zeminde üretilir (fotoğrafa ekran karışımıyla eklenince siyah kaybolur); kar lacivert, diğerleri beyaz zeminde üretilir ve arka planı silinir.

## Nesneler

Şeffaf (arka planı silinmiş) sürümler `nesneler/seffaf/` klasöründe; kontrol tablosu: [nesneler/onizleme.png](nesneler/onizleme.png).

| Nesne | Ham | Şeffaf |
|---|---|---|
| Işık ampulü | [ham](nesneler/ham/01_ampul.png) | [şeffaf](nesneler/seffaf/01_ampul.png) |
| Süs topu | [ham](nesneler/ham/02_sus_topu.png) | [şeffaf](nesneler/seffaf/02_sus_topu.png) |
| Hediye kutusu | [ham](nesneler/ham/03_hediye.png) | [şeffaf](nesneler/seffaf/03_hediye.png) |
| Noel şapkası (önden) | [ham](nesneler/ham/04_sapka_on.png) | [şeffaf](nesneler/seffaf/04_sapka_on.png) |
| Noel şapkası (çapraz) | [ham](nesneler/ham/05_sapka_capraz.png) | [şeffaf](nesneler/seffaf/05_sapka_capraz.png) |
| Çam çelengi şeridi | [ham](nesneler/ham/06_cam_celengi.png) | [şeffaf](nesneler/seffaf/06_cam_celengi.png) |
| Kar şeridi | [ham](nesneler/ham/07_kar_seridi.png) | [şeffaf](nesneler/seffaf/07_kar_seridi.png) |
| Noel şapkası (yandan) | [ham](nesneler/ham/08_sapka_yan.png) | [şeffaf](nesneler/seffaf/08_sapka_yan.png) |
| Noel şapkası (dik, ponpon sağda) | [ham](nesneler/ham/09_sapka_yan_v2.png) | [şeffaf](nesneler/seffaf/09_sapka_yan_v2.png) |
| Noel şapkası (dik, ponpon solda) | [ham](nesneler/ham/10_sapka_45_v2.png) | [şeffaf](nesneler/seffaf/10_sapka_45_v2.png) |

## 3B testi

Önden şapkadan TripoSR ile kurulan model, 8 açıdan (45° aralık) göz hizasında ve 25° yukarıdan:

![3B şapka göz hizası](uc-boyut/04_sapka_on_acilar_y0.png)

![3B şapka 25° yukarıdan](uc-boyut/04_sapka_on_acilar_y25.png)

Model dosyası: [uc-boyut/04_sapka_on.glb](uc-boyut/04_sapka_on.glb) (renkli köşeli mesh).

Silüetten oyma doğrulaması (üst: bilinen şeklin 4 görünüşü; alt: oyulmuş modelden 0°, 90°, 180°, 270° ve 45°):

![Oyma doğrulama](uc-boyut/oyma_dogrulama.png)

Hediye dönüş tablosundan oyulmuş model, 25° yukarıdan 8 açı:

![Hediye oyma](uc-boyut/hediye_oyma_acilar_y25.png)

## Çok açılı üretim (Zero123++)

Dik şapkadan üretilen 6 tutarlı açı (soldan sağa, yukarıdan aşağı: 30°, 90°, 150°, 210°, 270°, 330°):

![Zero123++ dik şapka](coklu-aci/sapka_dik/izgara.png)

Bu 6 görünüşten oyulan model, göz hizasında 8 açı:

![Dik şapka oyma](coklu-aci/sapka_dik/oyma_acilar_y0.png)

Karşılaştırma için yatık şapka (çoğalan ponponlar): [ızgara](coklu-aci/sapka_yatik/izgara.png), [oyma](coklu-aci/sapka_yatik/oyma_acilar_y0.png). 6 açılı sentetik doğrulama: [uc-boyut/oyma_dogrulama6.png](uc-boyut/oyma_dogrulama6.png) (üst: gerçek, alt: oyulan; 0°, 45°, 90°, 180°).

## 3B: Idol (Gaussian splat)

Kaba işlemci çizicisiyle (`uretim/splat_ciz.py`) 8 açı, göz hizası. Dik şapka:

![Idol dik şapka](idol/10_sapka_45_v2_y0.png)

Hediye kutusu (25° yukarıdan):

![Idol hediye](idol/03_hediye_y25.png)

Yatık şapka: [idol/04_sapka_on_y0.png](idol/04_sapka_on_y0.png) · Dik şapka 09: [idol/09_sapka_yan_v2_y0.png](idol/09_sapka_yan_v2_y0.png). Model dosyaları (.ply, standart 3DGS, 131 bin Gaussian): `idol/` klasöründe; herhangi bir 3DGS görüntüleyicide açılabilir.

Gerçek splat görüntüleyicide (SuperSplat) ekran görüntüleri:

| Şapka, çapraz | Şapka, yan | Kutu, ön | Kutu, çapraz |
|---|---|---|---|
| ![](idol/supersplat_sapka_capraz.jpg) | ![](idol/supersplat_sapka_yan.jpg) | ![](idol/supersplat_hediye_on.jpg) | ![](idol/supersplat_hediye_capraz.jpg) |

T32 kontrolü: [ekran görüntüsü karşılaştırması](idol/supersplat_fiyonk_karsilastirma.jpg) ve bilinen eksenle [göz hizası / tam tepeden / tam alttan](idol/hediye_tepe_alt_kontrol.jpg) (kaba çizicide alttan görünümde fiyonk sızıyor; bu çizici kusuru).

## Açı setleri (uygulamada kullanılacak)

`nesneler/acilar/<nesne>/azAAA_yYY.webp`: azimut 0-345° (15° adım), yükseklik 0° ve 20°. Kontrol tabloları (üst satır göz hizası, alt satır 20° yukarıdan):

![Dik şapka](nesneler/acilar/10_sapka_45_v2_tablo.jpg)

![Hediye kutusu](nesneler/acilar/03_hediye_tablo.jpg)

Diğerleri: [yatık şapka](nesneler/acilar/04_sapka_on_tablo.jpg), [dik şapka 09](nesneler/acilar/09_sapka_yan_v2_tablo.jpg).

## Birleştirme (fotoğraf üzerinde)

v4.2 (solda orijinal, sağda süslenmiş):

![Sokak v4.2](birlestirme/sokak_v42.jpg)

![Bina v4.2](birlestirme/bina_v42.jpg)

v4.0 hataları için: [sokak](birlestirme/sokak_v40.jpg), [bina](birlestirme/bina_v40.jpg).

v5 (solda gündüz, sağda akşam modu):

![Sokak v5](birlestirme/sokak_v5.jpg)

Şapka öncesi/sonrası (yakın): ![Şapka v5](birlestirme/sokak_v5_sapka_yakin.jpg)

Kullanıcının gemi fotoğraflarıyla yapılan testlerin görselleri gizlilik için depoya konmadı.
