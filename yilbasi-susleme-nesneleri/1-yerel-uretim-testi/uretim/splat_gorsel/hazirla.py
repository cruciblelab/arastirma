"""3DGS .ply -> WebGL çizicisi için sade ikili dosya (.bin).

Her Gaussian için 13 float32: merkez (3), renk (3, 0-1), saydamlık (1), 3B kovaryans üst üçgen (6).
Eksen: Idol çıktısında yukarı -y; burada (x, -y, -z) dönüşümüyle yukarı +y yapılır (180° x dönüşü,
el yönü korunur). Nesne merkezlenir ve en büyük yarıçap 1'e ölçeklenir.
Kullanım: python hazirla.py <model.ply> <cikti.bin> [yukari: -y|y]
"""
import sys

import numpy as np
from plyfile import PlyData

C0 = 0.28209479177387814


def main():
    giris, cikti = sys.argv[1], sys.argv[2]
    yukari = sys.argv[3] if len(sys.argv) > 3 else "-y"
    v = PlyData.read(giris)["vertex"]
    xyz = np.stack([v["x"], v["y"], v["z"]], 1).astype(np.float64)
    renk = np.clip(0.5 + C0 * np.stack([v["f_dc_0"], v["f_dc_1"], v["f_dc_2"]], 1), 0, 1)
    opak = 1 / (1 + np.exp(-np.asarray(v["opacity"], np.float64)))
    olcek = np.exp(np.stack([v["scale_0"], v["scale_1"], v["scale_2"]], 1))
    q = np.stack([v["rot_0"], v["rot_1"], v["rot_2"], v["rot_3"]], 1)      # (w, x, y, z)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    w, x, y, z = q.T
    R = np.stack([
        np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
        np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
        np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], 1)
    M = R * olcek[:, None, :]                       # R @ diag(s)
    sigma = M @ M.transpose(0, 2, 1)                # R S S^T R^T
    if yukari == "-y":
        D = np.diag([1.0, -1.0, -1.0])
        xyz = xyz @ D
        sigma = D @ sigma @ D
    # Merkezle ve ölçekle (saydamlığı düşük toz Gaussian'lar ölçeği bozmasın)
    dolu = opak > 0.5
    merkez = (xyz[dolu].min(0) + xyz[dolu].max(0)) / 2
    xyz -= merkez
    yaricap = np.linalg.norm(xyz[dolu], axis=1).max()
    xyz /= yaricap
    sigma /= yaricap ** 2
    ust = np.stack([sigma[:, 0, 0], sigma[:, 0, 1], sigma[:, 0, 2],
                    sigma[:, 1, 1], sigma[:, 1, 2], sigma[:, 2, 2]], 1)
    veri = np.concatenate([xyz, renk, opak[:, None], ust], 1).astype(np.float32)
    veri.tofile(cikti)
    print(f"{len(veri)} Gaussian -> {cikti} ({veri.nbytes / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
