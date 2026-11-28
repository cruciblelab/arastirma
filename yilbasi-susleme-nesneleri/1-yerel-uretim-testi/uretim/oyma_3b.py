"""Silüetten oyma (space carving): aynı nesnenin bilinen açılardan şeffaf görüntülerinden renkli 3B model.

Varsayımlar (dönüş tablosu ve çok açılı üretim için makul):
  - Kamera nesnenin etrafında döner: azimut (yatay açı) + yükseklik açısı; dik izdüşüm (ortografik).
  - Bütün görüntülerde nesne aynı ölçekte (aynı kamera uzaklığı). Hizalama hacim aramasıyla bulunur.
Yöntem:
  1. Küp ızgara (N^3). Her görüntüde silüetin dışına düşen küpler silinir ("oyulur").
  2. Kalan şeklin yüzeyindeki her küp, yüzeyin en dik baktığı görüntüden renk alır.
  3. Yüzey PyMCubes ile üçgen ağa çevrilir (GLB); istenen açılardan görüntü çizilir.
Sınır: içbükey oyuklar (şapkanın içi gibi) silüette görünmediği için doldurulmuş kalır.

Kullanım:
  python oyma_3b.py <cikti_klasoru> <azimut>[:<yukseklik>]:<seffaf.png> ...
  Derece cinsinden. Azimut 0 = ön, 90 = kamera +x tarafında, 180 = arka. Yükseklik + = kamera yukarıda.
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
    """Hepsini aynı ölçekle tuvale koy: en büyük silüet kenarı tuvalin %80'i; ilk konum kutu ortası.
    gorunusler: [(azimut, yukseklik, RGBA görüntü)]"""
    kutular = [g.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox() for _, _, g in gorunusler]
    en_buyuk = max(max(k[2] - k[0], k[3] - k[1]) for k in kutular)
    olcek = 0.8 * boyut / en_buyuk
    sonuc = []
    for (aci, yuk, g), k in zip(gorunusler, kutular):
        kirpik = g.crop(k)
        w, h = max(1, round(kirpik.width * olcek)), max(1, round(kirpik.height * olcek))
        kirpik = kirpik.resize((w, h), Image.LANCZOS)
        tuval = Image.new("RGBA", (boyut, boyut), (0, 0, 0, 0))
        # İlk tahmin: kutu ortası tuval ortasına; asıl hizalama hizala() ile yapılır.
        x0 = round(boyut / 2 - w / 2)
        y0 = round(boyut / 2 - h / 2)
        tuval.paste(kirpik, (x0, y0), kirpik)
        arr = np.asarray(tuval).astype(np.float32) / 255
        sonuc.append((np.radians(aci), np.radians(yuk), arr[..., :3], arr[..., 3] > 0.5))
    return sonuc


def izdusum(x, y, z, a, e):
    """Dünya noktası -> (u, v, yakınlık). y aşağı doğru (görüntü satırı).
    a=0, e=0: kamera +z'den bakar, u = x, v = y. e>0: kamera yukarıda (üst yüzler görünür)."""
    yatay_yakin = x * np.sin(a) + z * np.cos(a)
    u = x * np.cos(a) - z * np.sin(a)
    v = y * np.cos(e) - yatay_yakin * np.sin(e)
    yakin = yatay_yakin * np.cos(e) + y * np.sin(e)
    return u, v, yakin


def _piksel(t, n):
    return np.clip(np.round(t + n / 2 - 0.5).astype(int), 0, n - 1)


def oy(gorunusler, n=N):
    c = (np.arange(n) + 0.5) - n / 2                       # merkezli piksel koordinatları
    x, y, z = np.meshgrid(c, c, c, indexing="ij")
    dolu = np.ones((n, n, n), bool)
    for a, e, _, maske in gorunusler:
        u, v, _ = izdusum(x, y, z, a, e)
        dolu &= maske[_piksel(v, n), _piksel(u, n)]
    return dolu


def kaydir(g, dx, dy=0):
    a, e, rgb, maske = g
    return a, e, np.roll(rgb, (dy, dx), axis=(0, 1)), np.roll(maske, (dy, dx), axis=(0, 1))


def hizala(gorunusler, aralik=16, tur=3, kaba=64):
    """Her görünüşün yatay ve dikey kaymasını, oyulduktan sonra kalan hacmi en büyük yapacak şekilde seçer.
    Mantık: doğru hizalanmış görünüşler aynı cismi tarif eder; yanlış hizada her görünüş ötekinin
    parçasını oyar ve hacim küçülür. İlk görünüş sabit (referans). Arama hız için kaba ızgarada yapılır."""
    n = gorunusler[0][3].shape[0]
    o = n // kaba
    kucuk = [(a, e, rgb[::o, ::o], m[::o, ::o]) for a, e, rgb, m in gorunusler]
    kayma = [(0, 0)] * len(gorunusler)
    r = aralik // o
    for _ in range(tur):
        degisti = False
        for i in range(1, len(kucuk)):
            en_iyi, secim = -1, kayma[i]
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    deneme = [kaydir(g, *(kayma[j] if j != i else (dx, dy))) for j, g in enumerate(kucuk)]
                    h = oy(deneme, n=kaba).sum()
                    if h > en_iyi:
                        en_iyi, secim = h, (dx, dy)
            degisti |= secim != kayma[i]
            kayma[i] = secim
        if not degisti:
            break
    tam = [(dx * o, dy * o) for dx, dy in kayma]
    return [kaydir(g, *k) for g, k in zip(gorunusler, tam)], tam


def renklendir(dolu, gorunusler):
    """Yüzey küplerine renk: normal = yumuşatılmış doluluk gradyanının tersi; en dik bakan görüntü."""
    n = dolu.shape[0]
    from scipy.ndimage import gaussian_filter, binary_erosion
    yuzey = dolu & ~binary_erosion(dolu)
    d = gaussian_filter(dolu.astype(np.float32), 1.5)
    gx, gy, gz = np.gradient(d)
    i, j, k = np.nonzero(yuzey)
    nx, ny, nz = -gx[i, j, k], -gy[i, j, k], -gz[i, j, k]
    c = (np.arange(n) + 0.5) - n / 2
    x, y, z = c[i], c[j], c[k]
    en_iyi = np.full(len(i), -2.0)
    renk = np.zeros((len(i), 3), np.float32)
    for a, e, rgb, maske in gorunusler:
        # Kamera yönü (y aşağı): (sin a cos e, -sin e, cos a cos e); normal ile nokta çarpım
        bakis = nx * np.sin(a) * np.cos(e) - ny * np.sin(e) + nz * np.cos(a) * np.cos(e)
        u, v, _ = izdusum(x, y, z, a, e)
        u, v = _piksel(u, n), _piksel(v, n)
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
    u, v, derin = izdusum(x, y, z, np.radians(aci), np.radians(yukseklik))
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
        parca = arg.split(":")
        aci, yuk, yol = (parca[0], parca[1], parca[2]) if len(parca) == 3 else (parca[0], "0", parca[1])
        gorunusler.append((float(aci), float(yuk), Image.open(yol).convert("RGBA")))
    hz, kayma = hizala(hazirla(gorunusler))
    print("kaymalar (dx, dy):", kayma)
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
