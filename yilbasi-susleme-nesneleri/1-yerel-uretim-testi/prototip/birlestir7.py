"""Yılbaşı süsleyici v7: gerçek ışık zinciri fiziği.

v6'nın %100 boyutta incelenmesiyle bulunan sorunlar (kullanıcı: "güzel gelmiyor, neden bilmiyorum"):
  1. Ampuller aynı boy/parlaklık/aralıkta beyaz diskler -> noktalı baskı deseni.
  2. Gündüz yanan ampul beyaz değil, sıcak sarı-turuncu görünür; beyaz gövde üstünde beyaz disk kayboluyordu.
  3. Gerçek zincir bağlantı noktalarından asılıp aralarda sarkar (festoon); bizimki kenar üstüne çizilmiş düz
     noktalı çizgiydi, kablo görünmüyordu -> "camda" hissi.
  4. Su çizgisi ve boşlukta bağlantısız zincirler. 5. İç mekâna kar yağıyordu. 6. Sarmallar konfeti gibiydi.
v7:
  - Az sayıda (en çok 7) önemli yatay yapı + gemi halatları. Her zincir bağlantı noktalarından asılır, aralarda
    parabol sarkma; koyu kablo görünür.
  - Ampuller bizim Edison ampul görselimiz (duy + cam + filaman), uzaklıkla ölçeklenir; her biri parlaklık,
    eğim ve boyca hafif farklı. Uzaktaki çok küçük ampuller: sıcak çekirdek + koyu duy noktası.
  - Halatlarda renkli küçük ampuller (renk tonu verilmiş aynı görsel).
  - Sarmal yok. Kar yalnız akşam modunda ve yalnız gökyüzü görünen fotoğrafta.
  - Derinlik (v6): ölçek, önden geçen nesneyle gizleme, aynı derinlikteki yüzeye ışık sızması.
"""
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from birlestir5 import bolutle, celenk_dose, kucult, noktalar, sac_olc, sapka_tak, uc_yumusat, yuzler  # noqa: E402
from birlestir6 import kar_derinlikli, derinlik, kenarlar_hizli, ornekle, sade_mi  # noqa: E402

TONLAR = [(1.0, 0.35, 0.3), (0.45, 1.0, 0.5), (1.0, 0.8, 0.35), (0.45, 0.65, 1.0)]   # kırmızı, yeşil, amber, mavi


SS = 3          # süsler 3 kat büyük çizilip küçültülür (kenar yumuşatma)
ASKI = "seffaf"  # askı türü: "seffaf" (yapışkanlı plastik), "metal" (pirinç kanca), "nokta" (eski siyah nokta)
ASKI_BOY = {"seffaf": 0.85, "metal": 0.75}   # askı yüksekliği / ampul boyu


def bulaniklik_tahmin(gri, maske=None):
    """Yeniden bulanıklaştırma oranıyla göreli bulanıklık (sigma, piksel). Keskin görüntüde 1 px bulanıklık
    Laplace enerjisini çok düşürür, zaten bulanık görüntüde az düşürür. Oran, bilinen sigmalarla
    bulanıklaştırılmış yapay kenar görüntüsünden çıkarılan eğriyle sigmaya çevrilir."""
    def oran(g, m):
        g = g.astype(np.float32)
        l0 = cv2.Laplacian(g, cv2.CV_32F)
        l1 = cv2.Laplacian(cv2.GaussianBlur(g, (0, 0), 1.0), cv2.CV_32F)
        if m is not None:
            l0, l1 = l0[m], l1[m]
        return float(l1.var() / max(l0.var(), 1e-6))
    if not hasattr(bulaniklik_tahmin, "egri"):
        rng = np.random.default_rng(0)
        y = np.zeros((256, 256), np.float32)
        for _ in range(60):
            x1, y1, x2, y2 = rng.integers(0, 256, 4)
            cv2.line(y, (int(x1), int(y1)), (int(x2), int(y2)), float(rng.uniform(60, 255)), int(rng.integers(1, 4)), cv2.LINE_AA)
        sig = np.linspace(0, 3, 31)
        bulaniklik_tahmin.egri = (sig, np.array([oran(cv2.GaussianBlur(y, (0, 0), s) if s > 0 else y, None) for s in sig]))
    sig, r = bulaniklik_tahmin.egri
    return float(np.interp(oran(gri, maske), r, sig))


def gurultu_tahmin(gri):
    """Düz bölgelerde yüksek frekans artığının sağlam standart sapması (MAD)."""
    g = gri.astype(np.float32)
    hp = g - cv2.GaussianBlur(g, (0, 0), 1.2)
    grad = cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    duz = grad < np.percentile(grad, 40)
    v = hp[duz]
    return float(1.4826 * np.median(np.abs(v - np.median(v))))


class Zincirler:
    def __init__(self, foto_rgb, ampul_rgba, kosegen):
        self.h, self.w = foto_rgb.shape[:2]
        self.kos = kosegen
        self.tuval = Image.fromarray(foto_rgb).convert("RGBA")
        buyuk = (self.w * SS, self.h * SS)
        # Gölge düşüren (yüzeye yakın) ve düşürmeyen (halat, gökyüzü) katmanlar ayrı
        self.kat = {True: [Image.new("RGBA", buyuk), Image.new("RGBA", buyuk)],
                    False: [Image.new("RGBA", buyuk), Image.new("RGBA", buyuk)]}
        self.parilti = np.zeros((self.h, self.w, 3), np.float32)
        self.sizma = np.zeros((self.h, self.w, 3), np.float32)
        self.sizma_d = np.zeros((self.h, self.w), np.float32)
        self.sizma_w = np.zeros((self.h, self.w), np.float32)
        self.ampul = ampul_rgba.crop(ampul_rgba.getbbox())
        self.cache = {}
        self.aski = None
        if ASKI in ASKI_BOY:
            import json
            klasor = Path(__file__).resolve().parent.parent / "nesneler" / "seffaf"
            self.aski = (Image.open(klasor / f"aski_{ASKI}.png").convert("RGBA"),
                         json.loads((klasor / "aski_noktalari.json").read_text())[f"aski_{ASKI}"])

    def _ampul(self, boy, ton, aci):
        """boy: büyük tuvaldeki piksel boyu."""
        k = (int(boy), ton, int(aci))
        if k not in self.cache:
            a = self.ampul.resize((max(1, int(boy * self.ampul.width / self.ampul.height)), max(1, int(boy))), Image.LANCZOS)
            if ton is not None:
                arr = np.asarray(a).astype(np.float32)
                arr[..., :3] = np.clip(arr[..., :3] * np.array(TONLAR[ton]) * 1.15, 0, 255)
                a = Image.fromarray(arr.astype(np.uint8), "RGBA")
            self.cache[k] = a.rotate(aci, resample=Image.BICUBIC, expand=True)
        return self.cache[k]

    def kablo_ciz(self, pts, kalinlik, golge):
        from PIL import ImageDraw
        d = ImageDraw.Draw(self.kat[golge][0])
        d.line([(float(x) * SS, float(y) * SS) for x, y in pts], fill=(26, 34, 26, 235),
               width=max(2, int(round(kalinlik * SS))), joint="curve")

    def kanca(self, x, y, kalinlik, golge, boy=None):
        """Askı noktası. Tasarlanmış askı görseli varsa kablonun oturduğu nokta (x, y)'ye gelecek şekilde konur."""
        if self.aski is not None and boy:
            im, (nx, ny) = self.aski
            yuk = max(4, boy * ASKI_BOY[ASKI] * SS)
            a = im.resize((max(1, int(yuk * im.width / im.height)), int(yuk)), Image.LANCZOS)
            self.kat[golge][0].alpha_composite(a, (int(x * SS - nx * a.width), int(y * SS - ny * a.height)))
            return
        from PIL import ImageDraw
        r = max(1.2, kalinlik * 1.4) * SS
        ImageDraw.Draw(self.kat[golge][0]).ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r * 1.2], fill=(22, 26, 22, 245))

    def ampul_as(self, x, y, boy, ton, rnd, derin_kenar, d, golge, parlak_carpan=1.0):
        if ornekle(d, x, y + boy * 0.5) - derin_kenar > 0.08:
            return False
        p = rnd.uniform(0.8, 1.0) * parlak_carpan
        renk = np.array([255, 196, 110], np.float32) if ton is None else np.array(TONLAR[ton]) * 255
        katman = self.kat[golge][1]
        if boy >= 5:
            a = self._ampul(boy * SS * rnd.uniform(0.92, 1.08), ton, rnd.uniform(-7, 7))
            katman.alpha_composite(a, (int(x * SS - a.width / 2), int(y * SS)))
            cy = y + boy * 0.68
        else:
            from PIL import ImageDraw
            dr = ImageDraw.Draw(katman)
            r = max(0.8, boy * 0.28) * SS
            X, Y = x * SS, y * SS
            dr.ellipse([X - r * 0.7, Y, X + r * 0.7, Y + r * 0.9], fill=(30, 36, 28, 255))
            cy = y + boy * 0.6
            dr.ellipse([X - r, cy * SS - r, X + r, cy * SS + r], fill=tuple(int(v) for v in np.clip(renk * 0.55 + 255 * 0.45, 0, 255)) + (255,))
        cv2.circle(self.parilti, (int(x), int(cy)), max(2, int(boy * 0.55)), tuple(float(v) * p for v in renk), -1, cv2.LINE_AA)
        r_s = max(3, int(boy * 2.2))
        cv2.circle(self.sizma, (int(x), int(cy)), r_s, tuple(float(v) * p / 255 for v in renk), -1, cv2.LINE_AA)
        cv2.circle(self.sizma_d, (int(x), int(cy)), r_s, float(derin_kenar), -1)
        cv2.circle(self.sizma_w, (int(x), int(cy)), r_s, 1.0, -1)
        return True

    def festoon(self, x1, y1, x2, y2, olc, d_kenar, d, rnd, ton_sirasi=None, sarkma_oran=0.13, gergin=False, golge=True):
        """Bağlantı noktalarından asılı, aralarda sarkan zincir. Askıda kablo yumuşak döner, kelepçe görünür."""
        u = math.hypot(x2 - x1, y2 - y1)
        aralik = self.kos * 0.075 * olc
        n_aralik = max(1, round(u / aralik))
        boy = self.kos * 0.013 * olc
        adim = max(boy * 1.25, self.kos * 0.012 * olc)
        kalinlik = max(0.7, self.kos * 0.0009 * olc)
        tum, askilar = [], []
        sayi = gizli = 0
        for k in range(n_aralik):
            ax, ay = x1 + (x2 - x1) * k / n_aralik, y1 + (y2 - y1) * k / n_aralik
            bx, by = x1 + (x2 - x1) * (k + 1) / n_aralik, y1 + (y2 - y1) * (k + 1) / n_aralik
            askilar.append((ax, ay))
            sark = 0 if gergin else math.hypot(bx - ax, by - ay) * sarkma_oran * rnd.uniform(0.85, 1.15)
            # Zincir eğrisine yakın (cosh) biçim; uçlarda teğet daha yumuşak
            t = np.linspace(0, 1, 40)
            egri = (np.cosh(2.2 * (t - 0.5)) - np.cosh(1.1)) / (1 - np.cosh(1.1))
            parca = [(ax + (bx - ax) * ti, ay + (by - ay) * ti + sark * ei) for ti, ei in zip(t, egri)]
            tum += parca if not tum else parca[1:]
        askilar.append((x2, y2))
        # Askı noktalarında keskin V yerine yumuşak dönüş: yol boyunca hafif yumuşatma
        arr = np.array(tum)
        if len(arr) > 9 and not gergin:
            k = np.exp(-0.5 * (np.arange(-4, 5) / 1.6) ** 2)
            k /= k.sum()
            arr[4:-4, 1] = np.convolve(arr[:, 1], k, mode="valid")
        tum = [tuple(p) for p in arr]
        self.kablo_ciz(tum, kalinlik, golge)
        for ax, ay in askilar:
            self.kanca(ax, ay, kalinlik, golge, boy)
        yay = np.concatenate([[0], np.cumsum(np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1])))])
        for i, s in enumerate(np.arange(adim * 0.5, yay[-1], adim)):
            j = min(max(int(np.searchsorted(yay, s)), 1), len(tum) - 1)
            t = (s - yay[j - 1]) / max(1e-6, yay[j] - yay[j - 1])
            x = tum[j - 1][0] + (tum[j][0] - tum[j - 1][0]) * t
            y = tum[j - 1][1] + (tum[j][1] - tum[j - 1][1]) * t
            ton = None if ton_sirasi is None else ton_sirasi[i % len(ton_sirasi)]
            if self.ampul_as(x, y, boy, ton, rnd, d_kenar, d, golge):
                sayi += 1
            else:
                gizli += 1
        return sayi, gizli

    def _kucult(self, im):
        """Büyük RGBA katmanı ön-çarpımlı (RGBa) küçült: kenarlarda koyu hale olmaz."""
        return im.convert("RGBa").resize((self.w, self.h), Image.LANCZOS).convert("RGBA")

    def uygula(self, mod, d, foto_bgr):
        gri = cv2.cvtColor(foto_bgr, cv2.COLOR_BGR2GRAY)
        # 1) Katmanları birleştir ve küçült (gölge için yüzey katmanının alfası ayrıca)
        hepsi = Image.new("RGBA", self.kat[True][0].size)
        for im in (self.kat[True][0], self.kat[True][1], self.kat[False][0], self.kat[False][1]):
            hepsi.alpha_composite(im)
        ust = np.asarray(self._kucult(hepsi)).astype(np.float32)
        yuzey = Image.new("RGBA", self.kat[True][0].size)
        yuzey.alpha_composite(self.kat[True][0])
        yuzey.alpha_composite(self.kat[True][1])
        yuzey_alfa = np.asarray(self._kucult(yuzey)).astype(np.float32)[..., 3] / 255
        alfa = ust[..., 3] / 255
        renk = ust[..., :3]
        # 2) Fotoğrafın netliğine uydur
        etraf = cv2.dilate((alfa > 0.05).astype(np.uint8), np.ones((int(self.kos * 0.03),) * 2, np.uint8)) > 0
        s_foto = bulaniklik_tahmin(gri, etraf & (alfa < 0.05))
        s_suslu = bulaniklik_tahmin((renk.mean(-1) * alfa + 128 * (1 - alfa)), alfa > 0.05)
        s_ek = float(np.sqrt(max(0.0, s_foto ** 2 - s_suslu ** 2)))
        if s_ek > 0.15:
            pre = cv2.GaussianBlur(renk * alfa[..., None], (0, 0), s_ek)
            alfa = cv2.GaussianBlur(alfa, (0, 0), s_ek)
            renk = pre / np.maximum(alfa[..., None], 1e-4)
        # 3) Ortam renk tonu (kablo ve duy ortam ışığını alır; yanan cam kendi ışığını verir)
        ort = foto_bgr[etraf].reshape(-1, 3).astype(np.float32).mean(0)[::-1] if etraf.any() else np.array([128.0] * 3)
        ton = 1 + 0.35 * (ort / ort.mean() - 1)
        parlak = (renk.max(-1, keepdims=True) > 170).astype(np.float32)
        renk = renk * (parlak + (1 - parlak) * ton)
        # 4) Tanecik: fotoğrafın gürültüsü kadar
        sn = gurultu_tahmin(gri)
        renk = renk + np.random.default_rng(3).normal(0, sn, renk.shape[:2])[..., None]
        foto = cv2.cvtColor(foto_bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
        base = np.asarray(self.tuval.convert("RGB")).astype(np.float32)        # çelenk ve şapka içerir
        # 5) Yumuşak temas gölgesi (yalnız yüzeye yakın katman)
        if mod != "aksam":
            ga = yuzey_alfa
            M = np.float32([[1, 0, self.kos * 0.0016], [0, 1, self.kos * 0.0032]])
            ga = cv2.warpAffine(ga, M, (self.w, self.h))
            ga = cv2.GaussianBlur(ga, (0, 0), self.kos * 0.0018) * 0.22
            base = base * (1 - ga[..., None])
        sonuc = base * (1 - alfa[..., None]) + np.clip(renk, 0, 255) * alfa[..., None]
        if mod == "aksam":
            sonuc *= 0.62 * np.array([0.92, 0.97, 1.12], np.float32)
            parlak_m = alfa[..., None] * parlak
            sonuc = sonuc * (1 - parlak_m) + np.clip(renk, 0, 255) * 1.05 * parlak_m
            hale_g, sizma_g = 0.7, 0.45
        else:
            hale_g, sizma_g = 0.3, 0.08
        sg = self.kos * 0.004
        s = cv2.GaussianBlur(self.sizma, (0, 0), sg)
        ort_d = cv2.GaussianBlur(self.sizma_d, (0, 0), sg) / np.maximum(cv2.GaussianBlur(self.sizma_w, (0, 0), sg), 1e-4)
        s = s * np.exp(-((d - ort_d) / 0.06) ** 2)[..., None]
        sonuc = sonuc + sonuc * np.clip(s, 0, 1.0) * sizma_g
        p = cv2.GaussianBlur(self.parilti, (0, 0), self.kos * 0.0025) * hale_g
        sonuc = 255 - (255 - np.clip(sonuc, 0, 255)) * (255 - np.clip(p, 0, 255)) / 255
        self.olcum = dict(foto_bulanik=round(s_foto, 2), sus_bulanik=round(s_suslu, 2), ek=round(s_ek, 2), gurultu=round(sn, 2))
        return np.clip(sonuc, 0, 255)


def gokyuzu_var(img, d):
    """Üst bölgenin belirgin kısmı çok uzak ve aydınlıksa dış mekân, gökyüzü görünüyor."""
    h = img.shape[0]
    ust = slice(0, int(h * 0.35))
    parlak = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)[ust] > 120
    uzak = d[ust] < 0.12
    return float((parlak & uzak).mean()) > 0.15


def susle(img_tam, nesneler, modeller, cizici_url, sapka_veri, mod="gunduz", tohum=7):
    rnd = random.Random(tohum)
    img = kucult(img_tam)
    olcek = img.shape[1] / img_tam.shape[1]
    h, w = img.shape[:2]
    kos = math.hypot(h, w)
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    d = derinlik(img, str(modeller / "derinlik.onnx"))
    gok = gokyuzu_var(img, d)

    gemi, insan = bolutle(img, str(modeller / "bolut.tflite"))
    n, et, st, _ = cv2.connectedComponentsWithStats((gemi > 0).astype(np.uint8), 8)
    if n > 1:
        gemi = ((et == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))) * 255).astype(np.uint8)
    gemi_var = gemi.mean() / 255 > 0.02
    if gemi_var:
        ys, xs = np.nonzero(gemi)
        su, ust = int(np.percentile(ys, 92)), int(np.percentile(ys, 2))   # su çizgisine yakın bant da kapalı
        govde = cv2.dilate(gemi, np.ones((int(kos * 0.012),) * 2, np.uint8))
        govde[su:] = 0
        halat = np.zeros((h, w), np.uint8)
        halat[:ust, int(np.percentile(xs, 1)):int(np.percentile(xs, 99)) + 1] = 255
    else:
        govde = np.full((h, w), 255, np.uint8)
        govde[int(h * 0.9):] = 0
        halat = np.zeros((h, w), np.uint8)
    engel = cv2.dilate(insan, np.ones((21, 21), np.uint8)) > 0
    govde[engel] = 0
    halat[engel] = 0
    dolu = np.zeros((h, w), np.uint8)

    def oran(pts, m):
        return sum(ornekle(m, x, y) > 0 for x, y in pts) / len(pts)

    Z = Zincirler(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), Image.open(nesneler / "seffaf/01_ampul.png").convert("RGBA"), kos)
    celenk = uc_yumusat(Image.open(nesneler / "seffaf/06_cam_celengi.png").convert("RGBA"))
    say = dict(zincir=0, halat=0, celenk=0, ampul=0, gizli=0, sapka=0, kar=False)
    for x1, y1, x2, y2, u, aci in kenarlar_hizli(img, kos * 0.06):
        pts = noktalar(x1, y1, x2, y2, kos * 0.005)
        if oran(pts, dolu) > 0.2:
            continue
        d_kenar = float(np.median([ornekle(d, x, y) for x, y in pts]))
        olc = 0.45 + 1.3 * d_kenar
        zeminde = (not gemi_var) and min(y1, y2) > h * 0.7
        if aci < 12 and not zeminde and say["zincir"] < 7 and u > kos * 0.10 and oran(pts, govde) > 0.8:
            kal = kos * 0.016 * olc
            if say["celenk"] < 2 and u > kos * 0.16 and sade_mi(gri, x1, y1 - kal * 0.3, x2, y2 - kal * 0.3, kal):
                Z.tuval.alpha_composite(Image.new("RGBA", Z.tuval.size, (0, 0, 0, 0)))
                celenk_dose(Z.tuval, celenk, x1, y1 - kal * 0.3, x2, y2 - kal * 0.3, kal, rnd)
                say["celenk"] += 1
            a, g = Z.festoon(x1, y1, x2, y2, olc, d_kenar, d, rnd)
            say["zincir"] += 1
        elif 20 < aci < 80 and say["halat"] < 8 and u > kos * 0.08 and oran(pts, halat) > 0.7:
            a, g = Z.festoon(x1, y1, x2, y2, olc * 0.8, d_kenar, d, rnd, ton_sirasi=[0, 1, 2, 3], gergin=True, golge=False)
            say["halat"] += 1
        else:
            continue
        say["ampul"] += a
        say["gizli"] += g
        cv2.polylines(dolu, [np.int32(pts)], False, 255, int(kos * 0.035 * olc))

    try:
        for yuz in yuzler(img_tam, str(modeller / "yuz_noktalari.task"), str(modeller / "poz.task")):
            if yuz["genislik"] * olcek < 18:
                continue
            sapka_tak(Z.tuval, img, yuz, olcek, cizici_url, sapka_veri, sac_olc(img_tam, yuz, str(modeller / "sac.tflite")))
            say["sapka"] += 1
    except Exception as e:
        print("şapka atlandı:", e)

    foto = Z.uygula(mod, d, img)
    say.update(Z.olcum)
    if mod == "aksam" and gok:
        foto = kar_derinlikli(foto, d, rnd, kos, 0.7)
        say["kar"] = True
    return Image.fromarray(foto.astype(np.uint8)), say


if __name__ == "__main__":
    nesneler, modeller, url, veri, giris, onek = (Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3],
                                                 sys.argv[4], sys.argv[5], sys.argv[6])
    for arg in sys.argv[7:]:
        if arg.startswith("--aski="):
            ASKI = arg.split("=", 1)[1]
    img = cv2.imread(giris)
    for mod in ("gunduz", "aksam"):
        sonuc, say = susle(img, nesneler, modeller, url, veri, mod)
        sonuc.save(f"{onek}_{mod}.jpg", quality=92)
        print(Path(giris).name, mod, say)
