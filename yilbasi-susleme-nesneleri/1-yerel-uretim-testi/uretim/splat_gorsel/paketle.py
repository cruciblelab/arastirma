"""Açı görsellerini ortak kutuyla kırpar (bütün açılarda aynı ölçek/konum), WebP'ye çevirir, kontrol tablosu çizer.
Kullanım: python paketle.py <aci_klasoru> <cikti_klasoru> <tablo.jpg>
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

giris, cikti, tablo_yolu = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
cikti.mkdir(parents=True, exist_ok=True)
dosyalar = sorted(giris.glob("az*_y*.png"))
ims = {d.stem: Image.open(d).convert("RGBA") for d in dosyalar}
kutu = None
for im in ims.values():
    k = im.getchannel("A").point(lambda v: 255 if v > 4 else 0).getbbox()
    kutu = k if kutu is None else (min(kutu[0], k[0]), min(kutu[1], k[1]), max(kutu[2], k[2]), max(kutu[3], k[3]))
kutu = (max(0, kutu[0] - 4), max(0, kutu[1] - 4), kutu[2] + 4, kutu[3] + 4)
toplam = 0
for ad, im in ims.items():
    yol = cikti / f"{ad}.webp"
    im.crop(kutu).save(yol, "WEBP", quality=90, method=6)
    toplam += yol.stat().st_size
print(f"{len(ims)} görsel, kutu {kutu[2]-kutu[0]}x{kutu[3]-kutu[1]}, toplam {toplam/1e6:.1f} MB")

def dama(w, h, s=12):
    z = Image.new("RGB", (w, h), (215, 215, 215)); c = ImageDraw.Draw(z)
    for y in range(0, h, s):
        for x in range((y // s) % 2 * s, w, 2 * s): c.rectangle([x, y, x + s - 1, y + s - 1], fill=(180, 180, 180))
    return z
yuks = sorted({int(a.split("_y")[1]) for a in ims})
acilar = sorted({int(a[2:5]) for a in ims})
k = 160
t = Image.new("RGB", (k * len(acilar), k * len(yuks)), (255, 255, 255))
for r, y in enumerate(yuks):
    for c, a in enumerate(acilar):
        im = ims[f"az{a:03d}_y{y}"].crop(kutu); im.thumbnail((k, k)); z = dama(k, k)
        z.paste(im, ((k - im.width) // 2, (k - im.height) // 2), im); t.paste(z, (c * k, r * k))
t.save(tablo_yolu, quality=88)
