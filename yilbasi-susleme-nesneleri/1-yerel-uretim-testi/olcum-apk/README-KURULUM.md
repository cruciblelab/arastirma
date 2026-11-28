# Telefon ölçüm uygulaması

Süsleyicinin telefondaki ağır adımlarını (derinlik, DeepLab, poz, yüz, saç) CPU ve GPU/NNAPI ile ölçer.
Modeller depoya konmadı; `app/src/main/assets/` içine şu adlarla koyun (kaynaklar: `../uretim/KURULUM.md`):
`derinlik_qdq.onnx` (`uretim/derinlik_nicemle.py` ile üretilen QDQ int8; hazır `model_int8.onnx` telefonda çalışmıyor), `derinlik_fp16.onnx` (`model_fp16.onnx`), `bolut.tflite`, `poz.task`, `yuz_noktalari.task`, `sac.tflite`,
ve iki örnek fotoğraf `ornek_sokak.jpg`, `ornek_bina.jpg`. Derleme: `gradle assembleRelease` (Android SDK 35).
