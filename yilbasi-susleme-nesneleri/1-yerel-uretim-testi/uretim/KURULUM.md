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
