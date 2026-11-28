"""Idol (speridlabs/idol, Apache 2.0) Hugging Face Space'i ile tek görselden 3B Gaussian splat (.ply).
Space ZeroGPU kullanır; anonim kota çabuk dolar. Hesap kotası için Space adresine Hugging Face okuma
anahtarı gerekir (bu çalışmada ağ katmanı anahtarı speridlabs-idol.hf.space isteklerine ekledi).
Kullanım: python idol_calistir.py <cikti_klasoru> <gorsel1.png> [gorsel2.png ...]
"""
import shutil
import sys
import time
from pathlib import Path

from gradio_client import Client, handle_file

cikti = Path(sys.argv[1])
cikti.mkdir(parents=True, exist_ok=True)
c = Client("https://speridlabs-idol.hf.space", verbose=False)
for yol in map(Path, sys.argv[2:]):
    t = time.time()
    r = c.predict(image=handle_file(str(yol)), mode="Synthetic", steps=50, cfg_scale=3.0, rescale_t=3.0,
                  seed=42, randomize=False, gaussians="131,072", api_name="/run")
    p = r[0].get("value", r[0]) if isinstance(r[0], dict) else r[0]
    shutil.copy(p, cikti / f"{yol.stem}.ply")
    print(yol.stem, f"{time.time() - t:.0f} sn")
