"""3B Gaussian splat (.ply, standart 3DGS biçimi) için basit işlemci çizicisi: 8 açıdan görüntü şeridi.

Gerçek splat çizimi (her Gaussian'ın elips izdüşümü + saydamlık birleştirme) GPU ister. Burada
değerlendirme için yaklaşık yöntem: her Gaussian, ölçeğine göre boyutlanan yuvarlak bir nokta olarak
uzaktan yakına çizilir; saydamlığı düşük olanlar atlanır. Şekil ve renk doğruluğunu görmeye yeter,
son kullanıcı kalitesini göstermez.

Kullanım: python splat_ciz.py <model.ply> <cikti_on_eki> [yukari_ekseni: x|y|z|-x|-y|-z]
"""
import sys

import numpy as np
from PIL import Image
from plyfile import PlyData

C0 = 0.28209479177387814          # küresel harmonik 0. derece katsayısı


def yukle(yol):
    v = PlyData.read(yol)["vertex"]
    xyz = np.stack([v["x"], v["y"], v["z"]], 1).astype(np.float32)
    renk = np.clip(0.5 + C0 * np.stack([v["f_dc_0"], v["f_dc_1"], v["f_dc_2"]], 1), 0, 1)
    opak = 1 / (1 + np.exp(-np.asarray(v["opacity"], np.float32)))
    olcek = np.exp(np.stack([v["scale_0"], v["scale_1"], v["scale_2"]], 1)).max(1)
    return xyz, renk.astype(np.float32), opak, olcek


def ciz(xyz, renk, opak, olcek, aci, yukseklik=15, W=512):
    a, e = np.radians(aci), np.radians(yukseklik)
    x, y, z = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    # Yukarı = +y. Kamera azimut a, yükseklik e; dik izdüşüm.
    u = x * np.cos(a) - z * np.sin(a)
    yatay = x * np.sin(a) + z * np.cos(a)
    v = -(y * np.cos(e) - yatay * np.sin(e))
    derin = yatay * np.cos(e) + y * np.sin(e)
    sec = opak > 0.3
    u, v, derin, rk, s = u[sec], v[sec], derin[sec], renk[sec], olcek[sec]
    kapsam = max(np.ptp(xyz[:, 0]), np.ptp(xyz[:, 1]), np.ptp(xyz[:, 2])) * 1.1
    merkez = xyz.mean(0)
    mu = merkez[0] * np.cos(a) - merkez[2] * np.sin(a)
    mv = -(merkez[1] * np.cos(e) - (merkez[0] * np.sin(a) + merkez[2] * np.cos(a)) * np.sin(e))
    px = ((u - mu) / kapsam + 0.5) * W
    py = ((v - mv) / kapsam + 0.5) * W
    r = np.clip(s / kapsam * W, 0.6, 3).round().astype(int)
    goruntu = np.ones((W, W, 3), np.float32)
    sira = np.argsort(derin)                     # uzaktan yakına; yakın olan üste yazılır
    px, py, r, rk = px[sira].astype(int), py[sira].astype(int), r[sira], rk[sira]
    for yaricap in (3, 2, 1, 0):                 # büyük noktalar önce, küçükler ayrıntıyı korur
        m = r >= yaricap if yaricap else np.ones_like(r, bool)
        for dy in range(-yaricap, yaricap + 1):
            for dx in range(-yaricap, yaricap + 1):
                if dx * dx + dy * dy > yaricap * yaricap:
                    continue
                qx, qy = np.clip(px[m] + dx, 0, W - 1), np.clip(py[m] + dy, 0, W - 1)
                goruntu[qy, qx] = rk[m]
    return Image.fromarray((goruntu * 255).astype(np.uint8))


def main():
    yol, onek = sys.argv[1], sys.argv[2]
    eksen = sys.argv[3] if len(sys.argv) > 3 else "y"
    xyz, renk, opak, olcek = yukle(yol)
    isaret = -1 if eksen.startswith("-") else 1
    i = "xyz".index(eksen[-1])
    # Seçilen ekseni +y yap
    sira = {0: [1, 0, 2], 1: [0, 1, 2], 2: [0, 2, 1]}[i]
    xyz = xyz[:, sira] * np.array([1, isaret, isaret], np.float32)
    print(f"{len(xyz)} Gaussian, saydam olmayan (>0.3): {(opak > 0.3).sum()}")
    for yuk in (0, 25):
        kareler = [ciz(xyz, renk, opak, olcek, a, yuk) for a in range(0, 360, 45)]
        serit = Image.new("RGB", (512 * 8, 512), (255, 255, 255))
        for k, kare in enumerate(kareler):
            serit.paste(kare, (512 * k, 0))
        serit.resize((256 * 8, 256), Image.LANCZOS).save(f"{onek}_y{yuk}.png")


if __name__ == "__main__":
    main()
