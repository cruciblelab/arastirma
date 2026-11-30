# Yılbaşı Süsle (Android, v0.1)

Fotoğrafı telefonda süsler; internet izni yok. Akış: fotoğraf seç/çek → analiz (bir kez) → sahne kurulur →
çizim. Süse dokununca silinir, boş yere dokununca hediye kutusu konur, "Geri al" son değişikliği geri alır,
"Gündüz/Akşam" yalnız yeniden çizer. Kaydet: `Pictures/YilbasiSusle`.

| Dosya | Görevi |
|---|---|
| `Analiz.kt` | Derinlik (ONNX), bölütleme (DeepLab, GPU-VIDEO, olmazsa CPU), yüz noktaları, LSD kenarları |
| `Geometri.kt` | Kenar birleştirme, festoon zincir eğrisi, ampul dizimi (birim testli) |
| `Sahne.kt` | Hangi kenara ne asılacağı (gemi gövdesi, halatlar, insanlar hariç, çelenk için sade arka plan), dokunma/geri al |
| `Cizer.kt` | Canvas çizimi + fotoğrafa uydurma (netlik, ton, tanecik, gölge, sızma, parıltı, kar) |
| `MainActivity.kt` | Ekran, seçme/çekme, kaydetme, paylaşma |

Modeller depoya konmadı; `app/src/main/assets/` içine şu adlarla koyun (kaynaklar: `../uretim/KURULUM.md`):
`derinlik.onnx` (`uretim/derinlik_nicemle.py` ile üretilen QDQ int8), `bolut.tflite` (DeepLab v3),
`yuz_noktalari.task` (MediaPipe face landmarker). Süs görselleri (`ampul.png`, `aski.png`, `celenk.png`,
`hediye.webp`, `sapka/`) bizim üretimimiz, depoda.

Derleme: `gradle testReleaseUnitTest assembleRelease` (Android SDK 35, `local.properties` içinde `sdk.dir`).
