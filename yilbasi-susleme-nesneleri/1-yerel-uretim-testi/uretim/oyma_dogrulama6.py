"""oyma_3b.py doğrulama (Zero123++ açıları): bilinen şekli 6 açıdan çiz, geri oy, karşılaştır."""
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, sys.argv[1])
import oyma_3b as o
n = o.N
c = (np.arange(n) + 0.5) - n / 2
x, y, z = np.meshgrid(c, c, c, indexing="ij")
govde = (x**2 + z**2 < 20**2) & (np.abs(y) < 40)
kol = (x > 15) & (x < 55) & (np.abs(y + 20) < 8) & (np.abs(z) < 8)
burun = (x**2 + (y - 10)**2 + (z - 26)**2) < 10**2
dolu = govde | kol | burun
renk = np.zeros(dolu.shape + (3,), np.float32)
renk[govde] = (0.8, 0.1, 0.1); renk[kol] = (0.1, 0.2, 0.9); renk[burun] = (0.1, 0.8, 0.2)
from scipy.ndimage import binary_erosion
yuzey = dolu & ~binary_erosion(dolu)
def seffaf(img):
    a = np.asarray(img).astype(np.float32) / 255
    alfa = (np.abs(a - 1).sum(-1) > 0.05).astype(np.float32)
    return Image.fromarray((np.dstack([a, alfa]) * 255).astype(np.uint8), "RGBA")
acilar = [(30, 20), (90, -10), (150, 20), (210, -10), (270, 20), (330, -10)]
gorunusler = [(a, e, seffaf(o.ciz(dolu, renk, yuzey, a, yukseklik=e))) for a, e in acilar]
hz, kayma = o.hizala(o.hazirla(gorunusler))
print("kaymalar", kayma)
geri = o.oy(hz)
renkli, yuz = o.renklendir(geri, hz)
# Karşılaştırma: aynı ölçek için gerçek şekli ve oyulanı 0, 45, 90, 180 açılarından yan yana
W = 256
t = Image.new("RGB", (W * 4, W * 2), (255, 255, 255))
for i, a in enumerate([0, 45, 90, 180]):
    t.paste(o.ciz(dolu, renk, yuzey, a).resize((W, W)), (i * W, 0))
    t.paste(o.ciz(geri, renkli, yuz, a).resize((W, W)), (i * W, W))
t.save(f"{sys.argv[2]}/karsilastirma6.png")
