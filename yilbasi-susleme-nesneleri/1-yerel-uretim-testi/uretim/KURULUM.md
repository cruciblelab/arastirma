# Üretim ortamını yeniden kurmak

Model dosyaları büyük olduğu için (toplam ~9,4 GB) depoya girmez. Aynı sonucu almak için:

| Parça | Dosya | Kaynak | Lisans |
|---|---|---|---|
| Görsel modeli | `z_image_turbo-Q8_0.gguf` (6,6 GB) | [leejet/Z-Image-Turbo-GGUF](https://huggingface.co/leejet/Z-Image-Turbo-GGUF) | Apache 2.0 |
| Metin kodlayıcı | `Qwen3-4B-Instruct-2507-Q4_K_M.gguf` (2,5 GB) | [unsloth/Qwen3-4B-Instruct-2507-GGUF](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) | Apache 2.0 |
| VAE | `ae.safetensors` (335 MB) | [Comfy-Org/z_image_turbo](https://huggingface.co/Comfy-Org/z_image_turbo) `split_files/vae/` | Apache 2.0 (FLUX.1-schnell VAE) |
| Çalıştırıcı | `sd-cli` | [leejet/stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) commit `05adb5b9d601b98a330651b496afd46ae8d7ad68` | MIT |

İndirilen dosyaların doğruluğu: `model_sha256.txt` (`sha256sum -c model_sha256.txt`).

```bash
git clone --recursive https://github.com/leejet/stable-diffusion.cpp
cd stable-diffusion.cpp && git checkout 05adb5b9d601b98a330651b496afd46ae8d7ad68 && git submodule update --init --recursive
cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j4
SD_CLI=$PWD/build/bin/sd-cli MODELLER=/modellerin/yolu ../uretim/uret.sh
```

Test makinesi: 4 çekirdek Intel Xeon 2,1 GHz (AVX-512), 15 GB RAM, GPU yok. Derleme `GGML_NATIVE=ON`.

## 3B (TripoSR)

| Parça | Kaynak | Lisans |
|---|---|---|
| Kod | [VAST-AI-Research/TripoSR](https://github.com/VAST-AI-Research/TripoSR) commit `107cefdc244c39106fa830359024f6a2f1c78871` | MIT |
| Ağırlıklar | [stabilityai/TripoSR](https://huggingface.co/stabilityai/TripoSR) (`model.ckpt`, 1,6 GB) | MIT |

Python 3.11 sanal ortamı; `torch==2.5.1` (CPU), `transformers==4.35.0`, `omegaconf`, `einops`, `trimesh`, `PyMCubes`.
Tek değişiklik: `tsr/models/isosurface.py` içinde `torchmcubes` (derleme gerektirir) yerine PyMCubes:

```python
import mcubes
def marching_cubes(level, threshold):
    v, f = mcubes.marching_cubes(level.cpu().numpy(), threshold)
    v = v[:, [2, 1, 0]]  # torchmcubes köşe sırasına çevir
    return torch.from_numpy(np.ascontiguousarray(v, dtype=np.float32)), torch.from_numpy(f.astype(np.int64))
```

Çalıştırma: `python uc_boyut.py <TripoSR_klasoru> <seffaf.png> <cikti_klasoru>`.

## Çok açılı üretim (Zero123++ v1.2)

| Parça | Kaynak | Lisans |
|---|---|---|
| Boru hattı kodu | [sudo-ai/zero123plus-pipeline](https://huggingface.co/sudo-ai/zero123plus-pipeline) `pipeline.py` (okundu: ağ/sistem çağrısı yok) | Apache 2.0 |
| Ağırlıklar | [sudo-ai/zero123plus-v1.2](https://huggingface.co/sudo-ai/zero123plus-v1.2) | Model sayfasında belirtilmemiş; ticari olmayan (CC BY-NC) olabilir, ticari kullanımdan önce doğrulanmalı |

Python 3.11 sanal ortamı: `torch==2.5.1` + `torchvision==0.20.1` (CPU), `diffusers==0.20.2`, `transformers==4.35.0`, `huggingface_hub==0.17.3` (tokenizers 0.14 sınırı).
Çalıştırma: `python coklu_aci.py <pipeline.py_klasoru> <seffaf.png> <cikti> 36`. Gri zemini silmek: `python gri_kes.py <görüntüler>`.
Oyma: `python oyma_3b.py <cikti> 30:20:a.png 90:-10:b.png 150:20:c.png 210:-10:d.png 270:20:e.png 330:-10:f.png`.

## 3B: Idol (Gaussian splat)

| Parça | Kaynak | Lisans |
|---|---|---|
| Model + Space | [speridlabs/idol](https://huggingface.co/speridlabs/idol), Space [speridlabs/idol](https://huggingface.co/spaces/speridlabs/idol) | Apache 2.0 |

Space ZeroGPU ile çalışır (nesne başına 15-19 sn). Anonim kota paylaşılan IP'de çabuk doldu; hesap kotası için `speridlabs-idol.hf.space` isteklerine Hugging Face okuma anahtarı eklendi (anahtar depoda ya da kodda yok).
Çalıştırma: `python idol_calistir.py <cikti> <gorsel.png> ...`. Görüntü: `python splat_ciz.py <model.ply> <onek> -y` (Idol çıktısında yukarı ekseni -y). Gerekli paketler: `gradio_client`, `plyfile`, `numpy`, `Pillow`.

## Birleştirme v5 modelleri (MediaPipe, Apache 2.0)

`storage.googleapis.com/mediapipe-models/` altından: `image_segmenter/deeplab_v3` (gemi/insan), `pose_landmarker/pose_landmarker_lite` (baş bulma), `face_landmarker/face_landmarker` (yüz duruşu), `image_segmenter/hair_segmenter` (saç). Klasörde `bolut.tflite`, `poz.task`, `yuz_noktalari.task`, `sac.tflite` adlarıyla.
Çalıştırma: `splat_gorsel/` klasöründen `python -m http.server 8765` açıkken
`python birlestir5.py <nesneler> <modeller> http://127.0.0.1:8765/cizici.html 10_sapka_45_v2.bin <foto.jpg> <cikis_onek>` (gündüz ve akşam iki çıktı).

## v6: derinlik ve yapay zekâ uyumlaması

- Derinlik: [onnx-community/depth-anything-v2-small](https://huggingface.co/onnx-community/depth-anything-v2-small) `onnx/model.onnx` (Apache 2.0) -> `modeller/derinlik.onnx`; `onnxruntime` ile CPU'da.
- Uyumlama: Space [prithivMLmods/Qwen-Image-Edit-2511-LoRAs-Fast](https://huggingface.co/spaces/prithivMLmods/Qwen-Image-Edit-2511-LoRAs-Fast), ek `Anything2Real`, 4 adım. Taban model Qwen-Image-Edit-2511 Apache 2.0; Space ve ekin (LoRA) lisansı ticari kullanımdan önce ayrıca doğrulanmalı. Hesap kotası için Space adresine Hugging Face anahtarı ağ katmanında eklendi.
- Çalıştırma: `python birlestir6.py <nesneler> <modeller> <cizici_url> 10_sapka_45_v2.bin <foto> <onek> [--uyumla]`; hibrit için `maskeli_birlestir(orijinal, gunduz, hedef, yz, cikis)`.
