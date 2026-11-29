"""Askı (kelepçe) görsellerini şeffaf nesneye çevirir ve kablonun oturduğu noktayı bulur.
  - Şeffaf plastik: alfa = zemine (gri) göre farkın büyüklüğü. Düz plastik gövde yüzeyi gösterir; yalnız
    kenarlar ve parlamalar görünür (saydam cisim böyle görünür).
  - Metal: doygunluk anahtarı (pirinç sarısı; beyaz/gri zemin doygunluksuz).
  - Her ikisinde görseldeki yeşil kablo silinir; kablonun en alt noktası = askı noktası (bizim kablo oradan geçer).
Kullanım: python aski_hazirla.py <ham_klasoru> <cikti_klasoru>
Çıktı: aski_seffaf.png, aski_metal.png, aski_noktalari.json (kırpılmış görselde x, y oranı)
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def yesil_kablo(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g > r + 12) & (g > b - 25) & (a.mean(-1) < 140)


def hazirla(yol, tur):
    a = np.asarray(Image.open(yol).convert("RGB")).astype(np.float32)
    h, w = a.shape[:2]
    kenar = np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)])
    zemin = np.median(kenar, 0)
    kablo = yesil_kablo(a)
    if tur == "seffaf":
        fark = np.abs(a - zemin).max(-1)
        alfa = np.clip((fark - 12) / 60, 0, 1) ** 1.3 * 0.9     # düz plastik gövde neredeyse görünmez
    else:
        hsv = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
        sar = (hsv[..., 0] > 10) & (hsv[..., 0] < 40)
        alfa = np.clip((hsv[..., 1] - 55) / 50, 0, 1) * sar
        # Küçük parazit lekeleri at (vida ve kanca ayrı parçalar olabilir, ikisi de kalır)
        n, et, st, _ = cv2.connectedComponentsWithStats((alfa > 0.3).astype(np.uint8), 8)
        tut = np.zeros(n, bool)
        tut[1:] = st[1:, cv2.CC_STAT_AREA] > 40
        alfa *= cv2.dilate(tut[et].astype(np.uint8), np.ones((5, 5), np.uint8))
    ys, xs = np.nonzero(kablo)
    alt = int(np.argmax(ys))
    nokta = (float(xs[alt]), float(ys[alt]))
    alfa[cv2.dilate(kablo.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 0
    if tur == "metal":
        # Görseldeki kablo kancanın gövdesini örtüyordu; kablo silinince vida ile J kanca ayrı kaldı.
        # Vidanın alt ucunu J'nin üst ucuna, J'nin kendi kalınlığında pirinç bir gövdeyle bağla.
        n, et, st, _ = cv2.connectedComponentsWithStats((alfa > 0.3).astype(np.uint8), 8)
        parcalar = sorted(range(1, n), key=lambda k: -st[k, cv2.CC_STAT_AREA])[:2]
        if len(parcalar) == 2:
            ust_p, alt_p = sorted(parcalar, key=lambda k: st[k, cv2.CC_STAT_TOP])
            ys, xs = np.nonzero(et == ust_p)
            vy = ys.max(); vx = int(np.median(xs[ys >= vy - 2]))
            ys2, xs2 = np.nonzero(et == alt_p)
            jy = ys2.min(); jx = int(np.median(xs2[ys2 <= jy + 2]))
            kal = max(3, int(np.median((et == alt_p).sum(1)[(et == alt_p).sum(1) > 0])))
            maske = np.zeros(alfa.shape, np.uint8)
            cv2.line(maske, (vx, int(vy) - 2), (jx, int(jy) + 2), 1, kal, cv2.LINE_AA)
            pirinc = np.median(a[alfa > 0.8], 0) * 0.85
            ton = np.linspace(0.75, 1.15, a.shape[1])[None, :, None]
            a = np.where(maske[..., None] > 0, pirinc * ton, a)
            alfa = np.maximum(alfa, maske.astype(np.float32))
    alfa = cv2.GaussianBlur(alfa.astype(np.float32), (0, 0), 0.7)
    rgba = Image.fromarray(np.dstack([a, alfa * 255]).astype(np.uint8), "RGBA")
    kutu = rgba.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    rgba = rgba.crop(kutu)
    return rgba, ((nokta[0] - kutu[0]) / rgba.width, (nokta[1] - kutu[1]) / rgba.height)


if __name__ == "__main__":
    ham, cikti = Path(sys.argv[1]), Path(sys.argv[2])
    noktalar = {}
    for ad, dosya, tur in [("aski_seffaf", "13_aski_seffaf.png", "seffaf"), ("aski_metal", "14_aski_metal.png", "metal")]:
        im, n = hazirla(ham / dosya, tur)
        im.save(cikti / f"{ad}.png")
        noktalar[ad] = [round(n[0], 3), round(n[1], 3)]
        print(ad, im.size, "askı noktası", noktalar[ad])
    (cikti / "aski_noktalari.json").write_text(json.dumps(noktalar, indent=1))
