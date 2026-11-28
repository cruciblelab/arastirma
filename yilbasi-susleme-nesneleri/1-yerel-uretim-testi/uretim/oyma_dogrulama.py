"""oyma_3b.py doğrulama: bilinen asimetrik bir şekli 4 açıdan çiz, o çizimlerden geri oy, karşılaştır."""
import sys
import numpy as np
from PIL import Image
sys.path.insert(0, sys.argv[1])
import oyma_3b as o

n = o.N
c = (np.arange(n) + 0.5) - n / 2
x, y, z = np.meshgrid(c, c, c, indexing="ij")
# Şekil: dik silindir gövde (kırmızı) + sağa (+x) uzanan kutu (mavi) + öne (+z) çıkan küre (yeşil)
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

acilar = [0, 90, 180, 270]
gorunusler = [(a, seffaf(o.ciz(dolu, renk, yuzey, a))) for a in acilar]
for a, g in gorunusler:
    g.save(f"{sys.argv[2]}/test_gorunus_{a}.png")
hz, kayma = o.hizala(o.hazirla(gorunusler)); print("kaymalar", kayma)
geri = o.oy(hz)
# Ölçek farkı nedeniyle doğrudan IoU yerine hacim oranı + yeniden çizim karşılaştırması
print("gerçek hacim", dolu.sum(), "oyulan hacim", geri.sum())
renkli, yuz = o.renklendir(geri, hz)
for a in acilar + [45]:
    o.ciz(geri, renkli, yuz, a).save(f"{sys.argv[2]}/test_geri_{a}.png")
# Yanlış eşleme testi: 90 ve 270 yer değiştirirse hacim düşmeli (eşleme seçimi için ölçüt)
ters, _ = o.hizala(o.hazirla([(0, gorunusler[0][1]), (270, gorunusler[1][1]), (180, gorunusler[2][1]), (90, gorunusler[3][1])]))
print("doğru eşleme hacmi", geri.sum(), "ters eşleme hacmi", o.oy(ters).sum())
