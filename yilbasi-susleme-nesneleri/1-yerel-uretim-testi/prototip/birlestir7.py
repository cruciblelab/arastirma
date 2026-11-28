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


class Zincirler:
    def __init__(self, foto_rgb, ampul_rgba, kosegen):
        self.h, self.w = foto_rgb.shape[:2]
        self.kos = kosegen
        self.tuval = Image.fromarray(foto_rgb).convert("RGBA")
        self.kablo = Image.new("RGBA", self.tuval.size, (0, 0, 0, 0))
        self.ampuller = Image.new("RGBA", self.tuval.size, (0, 0, 0, 0))
        self.parilti = np.zeros((self.h, self.w, 3), np.float32)
        self.sizma = np.zeros((self.h, self.w, 3), np.float32)
        self.sizma_d = np.zeros((self.h, self.w), np.float32)
        self.sizma_w = np.zeros((self.h, self.w), np.float32)
        a = np.asarray(ampul_rgba).astype(np.float32)
        self.ampul = ampul_rgba.crop(ampul_rgba.getbbox())
        self.cache = {}

    def _ampul(self, boy, ton, aci):
        k = (int(boy), ton, int(aci))
        if k not in self.cache:
            a = self.ampul.resize((max(1, int(boy * self.ampul.width / self.ampul.height)), max(1, int(boy))), Image.LANCZOS)
            if ton is not None:
                arr = np.asarray(a).astype(np.float32)
                arr[..., :3] = np.clip(arr[..., :3] * np.array(TONLAR[ton]) * 1.15, 0, 255)
                a = Image.fromarray(arr.astype(np.uint8), "RGBA")
            self.cache[k] = a.rotate(aci, resample=Image.BICUBIC, expand=True)
        return self.cache[k]

    def kablo_ciz(self, pts, kalinlik):
        from PIL import ImageDraw
        d = ImageDraw.Draw(self.kablo)
        d.line([(float(x), float(y)) for x, y in pts], fill=(26, 34, 26, 230), width=max(1, int(round(kalinlik))), joint="curve")

    def ampul_as(self, x, y, boy, ton, rnd, derin_kenar, d, parlak_carpan=1.0):
        if ornekle(d, x, y + boy * 0.5) - derin_kenar > 0.08:
            return False                                   # önünde daha yakın bir şey var
        p = rnd.uniform(0.8, 1.0) * parlak_carpan
        renk = np.array([255, 196, 110], np.float32) if ton is None else np.array(TONLAR[ton]) * 255
        if boy >= 7:
            a = self._ampul(boy * rnd.uniform(0.92, 1.08), ton, rnd.uniform(-7, 7))
            self.ampuller.alpha_composite(a, (int(x - a.width / 2), int(y)))
            cy = y + boy * 0.68                            # cam gövdenin ortası (duyun altı)
        else:                                              # uzakta: sıcak çekirdek + koyu duy
            cx_, cy = int(round(x)), y + boy * 0.6
            ci = Image.new("RGBA", (1, 1))
            from PIL import ImageDraw
            dr = ImageDraw.Draw(self.ampuller)
            r = max(0.8, boy * 0.28)
            dr.ellipse([x - r * 0.7, y, x + r * 0.7, y + r * 0.9], fill=(30, 36, 28, 255))
            dr.ellipse([x - r, cy - r, x + r, cy + r], fill=tuple(int(v) for v in np.clip(renk * 0.55 + 255 * 0.45, 0, 255)) + (255,))
        cv2.circle(self.parilti, (int(x), int(cy)), max(2, int(boy * 0.55)), tuple(float(v) * p for v in renk), -1, cv2.LINE_AA)
        r_s = max(3, int(boy * 2.2))
        cv2.circle(self.sizma, (int(x), int(cy)), r_s, tuple(float(v) * p / 255 for v in renk), -1, cv2.LINE_AA)
        cv2.circle(self.sizma_d, (int(x), int(cy)), r_s, float(derin_kenar), -1)
        cv2.circle(self.sizma_w, (int(x), int(cy)), r_s, 1.0, -1)
        return True

    def festoon(self, x1, y1, x2, y2, olc, d_kenar, d, rnd, ton_sirasi=None, sarkma_oran=0.13, gergin=False):
        """Bağlantı noktalarından asılı, aralarda sarkan zincir."""
        u = math.hypot(x2 - x1, y2 - y1)
        aralik = self.kos * 0.075 * olc                     # bağlantı aralığı
        n_aralik = max(1, round(u / aralik))
        boy = self.kos * 0.013 * olc                        # ampul boyu
        adim = max(boy * 1.25, self.kos * 0.012 * olc)      # ampuller arası (kablo boyunca)
        kalinlik = max(1.0, self.kos * 0.0011 * olc)
        tum = []
        sayi = gizli = 0
        for k in range(n_aralik):
            ax, ay = x1 + (x2 - x1) * k / n_aralik, y1 + (y2 - y1) * k / n_aralik
            bx, by = x1 + (x2 - x1) * (k + 1) / n_aralik, y1 + (y2 - y1) * (k + 1) / n_aralik
            sark = 0 if gergin else math.hypot(bx - ax, by - ay) * sarkma_oran * rnd.uniform(0.85, 1.15)
            parca = [(ax + (bx - ax) * t, ay + (by - ay) * t + sark * 4 * t * (1 - t)) for t in np.linspace(0, 1, 24)]
            tum += parca if not tum else parca[1:]
        self.kablo_ciz(tum, kalinlik)
        # Ampulleri kablo boyunca eşit yay uzunluğuyla diz
        yay = np.concatenate([[0], np.cumsum(np.hypot(np.diff([p[0] for p in tum]), np.diff([p[1] for p in tum])))])
        for i, s in enumerate(np.arange(adim * 0.5, yay[-1], adim)):
            j = int(np.searchsorted(yay, s))
            j = min(max(j, 1), len(tum) - 1)
            t = (s - yay[j - 1]) / max(1e-6, yay[j] - yay[j - 1])
            x = tum[j - 1][0] + (tum[j][0] - tum[j - 1][0]) * t
            y = tum[j - 1][1] + (tum[j][1] - tum[j - 1][1]) * t
            ton = None if ton_sirasi is None else ton_sirasi[i % len(ton_sirasi)]
            if self.ampul_as(x, y, boy, ton, rnd, d_kenar, d):
                sayi += 1
            else:
                gizli += 1
        return sayi, gizli

    def uygula(self, mod, d):
        t = self.tuval.copy()
        t.alpha_composite(self.kablo)
        t.alpha_composite(self.ampuller)
        sonuc = np.asarray(t.convert("RGB")).astype(np.float32)
        if mod == "aksam":
            sonuc *= 0.62 * np.array([0.92, 0.97, 1.12], np.float32)
            # Ampul görselleri karanlıkta kendileri parlak kalsın
            a = np.asarray(self.ampuller).astype(np.float32)
            m = a[..., 3:4] / 255
            sonuc = sonuc * (1 - m) + a[..., :3] * 1.05 * m
            hale_g, sizma_g = 0.7, 0.45
        else:
            hale_g, sizma_g = 0.35, 0.08
        sg = self.kos * 0.004
        s = cv2.GaussianBlur(self.sizma, (0, 0), sg)
        # Işık yalnız ampulle aynı derinlikteki yüzeye düşer (gökyüzü, arka plan aydınlanmaz)
        ort_d = cv2.GaussianBlur(self.sizma_d, (0, 0), sg) / np.maximum(cv2.GaussianBlur(self.sizma_w, (0, 0), sg), 1e-4)
        s = s * np.exp(-((d - ort_d) / 0.06) ** 2)[..., None]
        sonuc = sonuc + sonuc * np.clip(s, 0, 1.0) * sizma_g
        p = cv2.GaussianBlur(self.parilti, (0, 0), self.kos * 0.0025) * hale_g
        sonuc = 255 - (255 - np.clip(sonuc, 0, 255)) * (255 - np.clip(p, 0, 255)) / 255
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
            a, g = Z.festoon(x1, y1, x2, y2, olc * 0.8, d_kenar, d, rnd, ton_sirasi=[0, 1, 2, 3], gergin=True)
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

    foto = Z.uygula(mod, d)
    if mod == "aksam" and gok:
        foto = kar_derinlikli(foto, d, rnd, kos, 0.7)
        say["kar"] = True
    return Image.fromarray(foto.astype(np.uint8)), say


if __name__ == "__main__":
    nesneler, modeller, url, veri, giris, onek = (Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3],
                                                 sys.argv[4], sys.argv[5], sys.argv[6])
    img = cv2.imread(giris)
    for mod in ("gunduz", "aksam"):
        sonuc, say = susle(img, nesneler, modeller, url, veri, mod)
        sonuc.save(f"{onek}_{mod}.jpg", quality=92)
        print(Path(giris).name, mod, say)
