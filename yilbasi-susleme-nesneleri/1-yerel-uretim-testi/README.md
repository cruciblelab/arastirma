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

## Yöntem

Çalıştırıcı ve modeller: [uretim/KURULUM.md](uretim/KURULUM.md). İstemler: [uretim/istemler.tsv](uretim/istemler.tsv). Sabit ayarlar: 8 adım, cfg 1.0, tohum 7. Işık ampulü siyah zeminde üretilir (fotoğrafa ekran karışımıyla eklenince siyah kaybolur); kar lacivert, diğerleri beyaz zeminde üretilir ve arka planı silinir.

## Nesneler

| Nesne | Dosya |
|---|---|
| Işık ampulü | [nesneler/ham/01_ampul.png](nesneler/ham/01_ampul.png) |
| Süs topu | [nesneler/ham/02_sus_topu.png](nesneler/ham/02_sus_topu.png) |
| Hediye kutusu | [nesneler/ham/03_hediye.png](nesneler/ham/03_hediye.png) |
| Noel şapkası (önden) | [nesneler/ham/04_sapka_on.png](nesneler/ham/04_sapka_on.png) |
| Noel şapkası (çapraz) | [nesneler/ham/05_sapka_capraz.png](nesneler/ham/05_sapka_capraz.png) |
| Çam çelengi şeridi | [nesneler/ham/06_cam_celengi.png](nesneler/ham/06_cam_celengi.png) |
| Kar şeridi | [nesneler/ham/07_kar_seridi.png](nesneler/ham/07_kar_seridi.png) |
| Noel şapkası (yandan) | [nesneler/ham/08_sapka_yan.png](nesneler/ham/08_sapka_yan.png) |
