"""Zero123++ v1.2: tek şeffaf görselden aynı nesnenin 6 tutarlı açısı (CPU).
Kullanım: python coklu_aci.py <boru_klasoru> <seffaf.png> <cikti_klasoru> [adim]
Çıkış açıları (v1.2): azimut 30, 90, 150, 210, 270, 330; yükseklik sırayla 20 ve -10 derece.
"""
import sys, time
from pathlib import Path
import torch
from PIL import Image
from diffusers import DiffusionPipeline, EulerAncestralDiscreteScheduler

boru, giris, cikti = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
adim = int(sys.argv[4]) if len(sys.argv) > 4 else 36
cikti.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(4)
t0 = time.time()
pipe = DiffusionPipeline.from_pretrained("sudo-ai/zero123plus-v1.2", custom_pipeline=boru, torch_dtype=torch.float32)
pipe.scheduler = EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing="trailing")
print(f"yüklendi {time.time()-t0:.0f}s", flush=True)

# Girdi: kare tuval, nesne ortada ve tuvalin ~%80'i
img = Image.open(giris).convert("RGBA")
kenar = int(max(img.size) / 0.8)
kare = Image.new("RGBA", (kenar, kenar), (0, 0, 0, 0))
kare.paste(img, ((kenar - img.width) // 2, (kenar - img.height) // 2), img)
kare = kare.resize((320, 320), Image.LANCZOS)
kare.save(cikti / "giris.png")

t1 = time.time()
sonuc = pipe(kare, num_inference_steps=adim, generator=torch.Generator().manual_seed(7)).images[0]
print(f"üretim {time.time()-t1:.0f}s", flush=True)
sonuc.save(cikti / "izgara.png")
# Izgara: 3 satır x 2 sütun, her hücre 320 px; sıra: (30,20) (90,-10) / (150,20) (210,-10) / (270,20) (330,-10)
acilar = [(30, 20), (90, -10), (150, 20), (210, -10), (270, 20), (330, -10)]
for n, (az, yuk) in enumerate(acilar):
    r, c = divmod(n, 2)
    sonuc.crop((c * 320, r * 320, c * 320 + 320, r * 320 + 320)).save(cikti / f"az{az:03d}_y{yuk}.png")
print(f"toplam {time.time()-t0:.0f}s", flush=True)
