"""Silüetten oyma (space carving): aynı nesnenin bilinen açılardan şeffaf görüntülerinden renkli 3B model.

Varsayımlar (dönüş tablosu ve çok açılı üretim için makul):
  - Kamera nesnenin etrafında yatay döner (yalnız y ekseni), göz hizasında, dik izdüşüm (ortografik).
  - Bütün görüntülerde nesne aynı ölçekte; dönme ekseni görüntünün yatay ortasından geçer.
Yöntem:
  1. Küp ızgara (N^3). Her görüntüde silüetin dışına düşen küpler silinir ("oyulur").
  2. Kalan şeklin yüzeyindeki her küp, yüzeyin en dik baktığı görüntüden renk alır.
  3. Yüzey PyMCubes ile üçgen ağa çevrilir (GLB); istenen açılardan görüntü çizilir.
Sınır: içbükey oyuklar (şapkanın içi gibi) silüette görünmediği için doldurulmuş kalır.

Kullanım:
  python oyma_3b.py <cikti_klasoru> <aci1>:<seffaf1.png> <aci2>:<seffaf2.png> ...
  Açı derece cinsinden: 0 = ön, 90 = nesnenin sağ yanı (kamera nesnenin sağında), 180 = arka.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 128


def gorunus_yukle(yol, boyut):
    """Şeffaf PNG -> (renk, maske) kare tuvalde; nesne ortalanır, alt kenarlar hizalanır."""
    img = Image.open(yol).convert("RGBA")
    return img


def hazirla(gorunusler, boyut=N):
    """Hepsini aynı ölçeğe getir: en yüksek nesnenin boyu tuvalin %90'ı; dikey konum alt hizalı."""
    kutular = [g.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox() for _, g in gorunusler]
    yukseklik = max(k[3] - k[1] for k in kutular)
    olcek = 0.9 * boyut / yukseklik
    sonuc = []
    for (aci, g), k in zip(gorunusler, kutular):
        kirpik = g.crop(k)
        w, h = max(1, round(kirpik.width * olcek)), max(1, round(kirpik.height * olcek))
        kirpik = kirpik.resize((w, h), Image.LANCZOS)
        tuval = Image.new("RGBA", (boyut, boyut), (0, 0, 0, 0))
        # Yatay: ilk tahmin kutu ortası; asıl hizalama hizala() ile yapılır. Dikey: alt kenar %95 çizgisine.
        x0 = round(boyut / 2 - w / 2)
        y0 = round(0.95 * boyut - h)
        tuval.paste(kirpik, (x0, y0), kirpik)
        arr = np.asarray(tuval).astype(np.float32) / 255
        sonuc.append((np.radians(aci), arr[..., :3], arr[..., 3] > 0.5))
    return sonuc


def izdusum(x, z, aci):
    """Dünya (x, z) -> görüntü yatay koordinatı u. aci=0'da kamera +z'den bakar, u = x."""
    return x * np.cos(aci) - z * np.sin(aci)


def oy(gorunusler, n=N):
    c = (np.arange(n) + 0.5) - n / 2                       # merkezli piksel koordinatları
    x, y, z = np.meshgrid(c, c, c, indexing="ij")           # y: aşağı doğru (görüntü satırı)
    dolu = np.ones((n, n, n), bool)
    for aci, _, maske in gorunusler:
        u = np.clip(np.round(izdusum(x, z, aci) + n / 2 - 0.5).astype(int), 0, n - 1)
        v = np.clip(np.round(y + n / 2 - 0.5).astype(int), 0, n - 1)
        dolu &= maske[v, u]
    return dolu


def kaydir(g, dx):
    aci, rgb, maske = g
    return aci, np.roll(rgb, dx, axis=1), np.roll(maske, dx, axis=1)


def hizala(gorunusler, aralik=20, tur=3):
    """Her görünüşün yatay kaymasını, oyulduktan sonra kalan hacmi en büyük yapacak şekilde seçer.
    Mantık: doğru hizalanmış görünüşler aynı cismi tarif eder; yanlış hizada her görünüş ötekinin
    parçasını oyar ve hacim küçülür. İlk görünüş sabit tutulur (dönme ekseninin referansı)."""
    kayma = [0] * len(gorunusler)
    for _ in range(tur):
        degisti = False
        for i in range(1, len(gorunusler)):
            en_iyi, en_iyi_dx = -1, kayma[i]
            for dx in range(-aralik, aralik + 1):
                deneme = [kaydir(g, kayma[j] if j != i else dx) for j, g in enumerate(gorunusler)]
                h = oy(deneme, n=gorunusler[0][2].shape[0]).sum()
                if h > en_iyi:
                    en_iyi, en_iyi_dx = h, dx
            degisti |= en_iyi_dx != kayma[i]
            kayma[i] = en_iyi_dx
        if not degisti:
            break
    return [kaydir(g, d) for g, d in zip(gorunusler, kayma)], kayma


def renklendir(dolu, gorunusler):
    """Yüzey küplerine renk: normal = yumuşatılmış doluluk gradyanının tersi; en dik bakan görüntü."""
    n = dolu.shape[0]
    from scipy.ndimage import gaussian_filter, binary_erosion
    yuzey = dolu & ~binary_erosion(dolu)
    d = gaussian_filter(dolu.astype(np.float32), 1.5)
    gx, gy, gz = np.gradient(d)
    i, j, k = np.nonzero(yuzey)
    nx, nz = -gx[i, j, k], -gz[i, j, k]
    c = (np.arange(n) + 0.5) - n / 2
    x, y, z = c[i], c[j], c[k]
    en_iyi = np.full(len(i), -2.0)
    renk = np.zeros((len(i), 3), np.float32)
    for aci, rgb, maske in gorunusler:
        bakis = nx * np.sin(aci) + nz * np.cos(aci)          # kamera yönü (sin a, 0, cos a) ile nokta çarpım
        u = np.clip(np.round(izdusum(x, z, aci) + n / 2 - 0.5).astype(int), 0, n - 1)
        v = np.clip(np.round(y + n / 2 - 0.5).astype(int), 0, n - 1)
        sec = bakis > en_iyi
        en_iyi[sec] = bakis[sec]
        renk[sec] = rgb[v[sec], u[sec]]
    renkli = np.zeros(dolu.shape + (3,), np.float32)
    renkli[i, j, k] = renk
    return renkli, yuzey


def ciz(dolu, renkli, yuzey, aci, n=N, yukseklik=0.0):
    """Yüzey küplerini verilen açıdan z-tampon ile çiz (dik izdüşüm)."""
    i, j, k = np.nonzero(yuzey)
    c = (np.arange(n) + 0.5) - n / 2
    x, y, z = c[i], c[j], c[k]
    a, e = np.radians(aci), np.radians(yukseklik)
    u = x * np.cos(a) - z * np.sin(a)
    derin = x * np.sin(a) + z * np.cos(a)                    # kameraya yakınlık
    v = y * np.cos(e) - derin * np.sin(e)
    derin = derin * np.cos(e) + y * np.sin(e)
    S = 2                                                     # çıkış ölçeği
    W = n * S
    goruntu = np.full((W, W, 3), 1.0, np.float32)
    zb = np.full((W, W), -1e9, np.float32)
    uu = np.round((u + n / 2) * S).astype(int)
    vv = np.round((v + n / 2) * S).astype(int)
    rk = renkli[i, j, k]
    sira = np.argsort(derin)                                  # uzaktan yakına: yakın olan üste yazılır
    for dy in range(-1, S + 1):
        for dx in range(-1, S + 1):
            px, py = np.clip(uu[sira] + dx, 0, W - 1), np.clip(vv[sira] + dy, 0, W - 1)
            goruntu[py, px] = rk[sira]
    return Image.fromarray((goruntu * 255).astype(np.uint8))


def mesh_kaydet(dolu, renkli, yol):
    import mcubes
    import trimesh
    from scipy.ndimage import gaussian_filter
    n = dolu.shape[0]
    pad = np.pad(gaussian_filter(dolu.astype(np.float32), 0.8), 1)
    v, f = mcubes.marching_cubes(pad, 0.5)
    v -= 1
    idx = np.clip(np.round(v).astype(int), 0, n - 1)
    # Köşe rengi: en yakın dolu yüzey küpünün rengi (renkli sıfırsa komşulardan)
    renk = renkli[idx[:, 0], idx[:, 1], idx[:, 2]]
    c = v - n / 2
    m = trimesh.Trimesh(vertices=np.stack([c[:, 0], -c[:, 1], c[:, 2]], 1) / n, faces=f[:, ::-1],
                        vertex_colors=(np.clip(renk, 0, 1) * 255).astype(np.uint8))
    m.export(yol)
    return len(m.vertices)


def main():
    cikti = Path(sys.argv[1])
    cikti.mkdir(parents=True, exist_ok=True)
    gorunusler = []
    for arg in sys.argv[2:]:
        aci, yol = arg.split(":", 1)
        gorunusler.append((float(aci), Image.open(yol).convert("RGBA")))
    hz, kayma = hizala(hazirla(gorunusler))
    print("yatay kaymalar:", kayma)
    dolu = oy(hz)
    print(f"dolu küp: {dolu.sum()} / {dolu.size}")
    renkli, yuzey = renklendir(dolu, hz)
    for yuk in (0, 25):
        kareler = [ciz(dolu, renkli, yuzey, a, yukseklik=yuk) for a in range(0, 360, 45)]
        serit = Image.new("RGB", (sum(k.width for k in kareler), kareler[0].height), (255, 255, 255))
        for s, k in enumerate(kareler):
            serit.paste(k, (s * k.width, 0))
        serit.save(cikti / f"oyma_acilar_y{yuk}.png")
    print("köşe:", mesh_kaydet(dolu, renkli, cikti / "oyma.glb"))


if __name__ == "__main__":
    main()
