#!/bin/bash
# istemler.tsv'deki her nesneyi stable-diffusion.cpp + Z-Image-Turbo ile sırayla üretir.
# Kullanım: SD_CLI=/yol/sd-cli MODELLER=/yol/modeller ./uret.sh [cikti_klasoru]
# Var olan çıktı atlanır; yarıda kalırsa tekrar çalıştırmak kaldığı yerden sürdürür.
set -u
BURA=$(cd "$(dirname "$0")" && pwd)
CIKTI=${1:-$BURA/../nesneler/ham}
mkdir -p "$CIKTI"
while IFS=$'\t' read -r ad w h tohum istem; do
  [ -f "$CIKTI/$ad.png" ] && continue
  t0=$(date +%s)
  "$SD_CLI" --diffusion-model "$MODELLER/z_image_turbo-Q8_0.gguf" --vae "$MODELLER/ae.safetensors" \
    --llm "$MODELLER/Qwen3-4B-Instruct-2507-Q4_K_M.gguf" --cfg-scale 1.0 --steps 8 \
    -W "$w" -H "$h" -t 4 --diffusion-fa --seed "$tohum" -o "$CIKTI/$ad.png" -p "$istem" > "$CIKTI/$ad.log" 2>&1
  echo "$ad exit=$? sure=$(( $(date +%s) - t0 ))s" | tee -a "$CIKTI/ilerleme.txt"
done < "$BURA/istemler.tsv"
