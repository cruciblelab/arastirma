"""Şeffaf nesne PNG'sinden TripoSR ile 3B model üretir, 8 açıdan görüntü ve mesh (.obj) çıkarır.
Kullanım: python uc_boyut.py <triposr_src> <seffaf.png> <cikti_klasoru>
"""
import sys, time
from pathlib import Path
import numpy as np
from PIL import Image

src, giris, cikti = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(src))
import torch
from tsr.system import TSR
from tsr.utils import resize_foreground

torch.set_num_threads(4)
cikti.mkdir(parents=True, exist_ok=True)
ad = giris.stem
t0 = time.time()
model = TSR.from_pretrained("stabilityai/TripoSR", config_name="config.yaml", weight_name="model.ckpt")
model.renderer.set_chunk_size(8192)
model.to("cpu")
print(f"model yüklendi {time.time()-t0:.0f}s", flush=True)

# TripoSR girişi: nesne %85 doluluk, arka plan %50 gri
img = resize_foreground(Image.open(giris).convert("RGBA"), 0.85)
a = np.asarray(img).astype(np.float32) / 255.0
rgb = a[:, :, :3] * a[:, :, 3:4] + (1 - a[:, :, 3:4]) * 0.5
giris_img = Image.fromarray((rgb * 255).astype(np.uint8))
giris_img.save(cikti / f"{ad}_giris.png")

t1 = time.time()
with torch.no_grad():
    kod = model([giris_img], device="cpu")
print(f"3B kod {time.time()-t1:.0f}s", flush=True)

t2 = time.time()
with torch.no_grad():
    for yukseklik in (0, 25):
        gorunumler = model.render(kod, n_views=8, elevation_deg=yukseklik, height=256, width=256, return_type="pil")[0]
        serit = Image.new("RGB", (256 * 8, 256), (128, 128, 128))
        for i, g in enumerate(gorunumler):
            serit.paste(g, (256 * i, 0))
        serit.save(cikti / f"{ad}_acilar_y{yukseklik}.png")
print(f"görüntüleme {time.time()-t2:.0f}s", flush=True)

t3 = time.time()
mesh = model.extract_mesh(kod, True, resolution=192)[0]
mesh.export(cikti / f"{ad}.obj")
print(f"mesh {time.time()-t3:.0f}s, köşe {len(mesh.vertices)}, toplam {time.time()-t0:.0f}s", flush=True)
