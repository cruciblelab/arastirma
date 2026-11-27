"""Yılbaşı süsleyici prototipi: nesne tanımadan, geometriyle süsler.

Kurallar:
  - Uzun düz kenarlar (pencere, kapı, çatı hattı) → ışık zinciri
  - Yatay kenarlar → üstüne kar birikintisi
  - İnsan (vücut iskeleti) → başına Noel şapkası
  - Her yer → hafif akşam tonu + yağan kar
Kullanım: python -I susle.py poz.task giris.jpg cikis.png
"""
import math
import random
import sys

import cv2
import numpy as np

RENKLER = [(40, 40, 255), (0, 200, 255), (60, 220, 60), (255, 140, 40), (200, 230, 255)]  # BGR


def kucult(img, maks=1024):
    h, w = img.shape[:2]
    o = maks / max(h, w)
    return cv2.resize(img, (int(w * o), int(h * o)), interpolation=cv2.INTER_AREA) if o < 1 else img


def cizgiler(img):
    """Uzun düz kenarlar: [(x1, y1, x2, y2, uzunluk, açı_derece)] uzundan kısaya."""
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    lsd = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
    bulunan = lsd.detect(gri)[0]
    if bulunan is None:
        return []
    kosegen = math.hypot(*img.shape[:2])
    sonuc = []
    for x1, y1, x2, y2 in bulunan.reshape(-1, 4):
        u = math.hypot(x2 - x1, y2 - y1)
        if u < 0.06 * kosegen:
            continue
        aci = abs(math.degrees(math.atan2(y2 - y1, x2 - x1))) % 180
        aci = min(aci, 180 - aci)                       # 0 = yatay, 90 = dikey
        if x1 > x2:
            x1, y1, x2, y2 = x2, y2, x1, y1
        sonuc.append((x1, y1, x2, y2, u, aci))
    return sorted(sonuc, key=lambda c: -c[4])


def dolu_mu(maske, pts, oran=0.4):
    """Çizginin noktalarının ne kadarı zaten süslü bölgede."""
    h, w = maske.shape
    ic = [maske[min(h - 1, max(0, int(y))), min(w - 1, max(0, int(x)))] for x, y in pts]
    return sum(1 for v in ic if v) / max(1, len(ic)) > oran


def ust_sade_mi(gri, x1, y1, x2, y2, bant):
    """Kenarın hemen üstü sade mi (gökyüzü, düz duvar)? Desenli yüzeyin ortasına kar konmasın."""
    xa, xb = int(min(x1, x2)), int(max(x1, x2))
    ya = int(min(y1, y2))
    ust = gri[max(0, ya - bant):max(1, ya - 2), xa:xb + 1]
    alt = gri[ya + 2:ya + bant, xa:xb + 1]
    if ust.size < 20 or alt.size < 20:
        return False
    kenar = cv2.Canny(gri[max(0, ya - bant):max(1, ya - 2), xa:xb + 1], 60, 150)
    return kenar.mean() < 20 and abs(float(ust.mean()) - float(alt.mean())) > 12


def nokta_dizisi(x1, y1, x2, y2, adim, sarkma=0.0):
    u = math.hypot(x2 - x1, y2 - y1)
    n = max(2, int(u / adim))
    return [(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + sarkma * math.sin(math.pi * t))
            for t in (i / n for i in range(n + 1))]


def parcala(pts, engel):
    """Noktaları engel maskesinin (insanlar) dışında kalan kesintisiz parçalara böler."""
    h, w = engel.shape
    parcalar, simdiki = [], []
    for x, y in pts:
        if engel[min(h - 1, max(0, int(y))), min(w - 1, max(0, int(x)))]:
            if len(simdiki) >= 3:
                parcalar.append(simdiki)
            simdiki = []
        else:
            simdiki.append((x, y))
    if len(simdiki) >= 3:
        parcalar.append(simdiki)
    return parcalar


def isik_zinciri(tuval, parilti, pts, r, kayma, engel):
    for parca in parcala(pts, engel):
        _zincir(tuval, parilti, parca, r, kayma)


def _zincir(tuval, parilti, pts, r, kayma):
    cv2.polylines(tuval, [np.int32(pts)], False, (20, 25, 20), max(1, r // 3), cv2.LINE_AA)
    for i, (x, y) in enumerate(pts):
        renk = RENKLER[(i + kayma) % len(RENKLER)]
        cv2.circle(parilti, (int(x), int(y)), r * 3, renk, -1, cv2.LINE_AA)
        cv2.circle(tuval, (int(x), int(y)), r, renk, -1, cv2.LINE_AA)
        cv2.circle(tuval, (int(x - r / 3), int(y - r / 3)), max(1, r // 3), (255, 255, 255), -1, cv2.LINE_AA)


def kar_birikintisi(tuval, x1, y1, x2, y2, kalinlik, rnd):
    """Yatay kenarın üstüne dalgalı kar şeridi."""
    n = max(4, int(abs(x2 - x1) / 6))
    ust, alt = [], []
    for i in range(n + 1):
        t = i / n
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t
        kenar = math.sin(math.pi * t) ** 0.4                      # uçlarda incelir
        k = kalinlik * kenar * (0.75 + 0.25 * math.sin(t * 9 + rnd.random() * 6))
        ust.append((x, y - k))
        alt.append((x, y + kalinlik * 0.15 * kenar))
    poligon = np.int32(ust + alt[::-1])
    cv2.fillPoly(tuval, [poligon + np.int32([0, 2])], (150, 130, 110), cv2.LINE_AA)   # gölge
    cv2.fillPoly(tuval, [poligon], (250, 248, 245), cv2.LINE_AA)


def noel_sapkasi(tuval, bas_x, bas_y, bas_g, egim):
    """bas_x, bas_y: alnın üstü; bas_g: baş genişliği."""
    m = cv2.getRotationMatrix2D((bas_x, bas_y), -egim, 1.0)
    def d(p):
        x, y = p
        return (m[0][0] * x + m[0][1] * y + m[0][2], m[1][0] * x + m[1][1] * y + m[1][2])
    g = bas_g
    govde = [d((bas_x - g * 0.55, bas_y)), d((bas_x - g * 0.25, bas_y - g * 0.75)),
             d((bas_x + g * 0.35, bas_y - g * 1.05)), d((bas_x + g * 0.75, bas_y - g * 0.55)),
             d((bas_x + g * 0.55, bas_y))]
    cv2.fillPoly(tuval, [np.int32(govde)], (35, 30, 200), cv2.LINE_AA)
    bant = [d((bas_x - g * 0.62, bas_y - g * 0.16)), d((bas_x + g * 0.62, bas_y - g * 0.16)),
            d((bas_x + g * 0.62, bas_y + g * 0.1)), d((bas_x - g * 0.62, bas_y + g * 0.1))]
    cv2.fillPoly(tuval, [np.int32(bant)], (245, 245, 245), cv2.LINE_AA)
    px, py = d((bas_x + g * 0.78, bas_y - g * 0.5))
    cv2.circle(tuval, (int(px), int(py)), int(g * 0.16), (245, 245, 245), -1, cv2.LINE_AA)


def insanlar(img, poz_model):
    """Her insan için (alın_x, alın_y, baş_genişliği, eğim_derece)."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    det = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=poz_model), num_poses=6,
        min_pose_detection_confidence=0.5, output_segmentation_masks=True))
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    sonuc = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    h, w = img.shape[:2]
    bas = []
    maske = np.zeros((h, w), np.uint8)
    for m in (sonuc.segmentation_masks or []):
        maske |= (m.numpy_view().reshape(h, w) > 0.5).astype(np.uint8) * 255
    # Poz modeli kalabalıkta bazı insanları kaçırıyor; bölütleme modeli her insan pikselini işaretler
    import os
    bolut_yolu = os.path.join(os.path.dirname(poz_model), "bolut.tflite")
    if os.path.exists(bolut_yolu):
        seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=bolut_yolu), output_category_mask=True))
        kat = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))).category_mask
        kat = kat.numpy_view().reshape(kat.height, kat.width)
        kat = cv2.resize(kat.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
        maske |= (kat == 15).astype(np.uint8) * 255          # Pascal VOC: 15 = insan
    for p in sonuc.pose_landmarks:
        burun, sol_kulak, sag_kulak = p[0], p[7], p[8]
        if min(burun.visibility, max(sol_kulak.visibility, sag_kulak.visibility)) < 0.5:
            continue
        kx, ky = (sol_kulak.x + sag_kulak.x) / 2 * w, (sol_kulak.y + sag_kulak.y) / 2 * h
        g = max(12.0, math.hypot((sol_kulak.x - sag_kulak.x) * w, (sol_kulak.y - sag_kulak.y) * h) * 1.5)
        egim = math.degrees(math.atan2((sag_kulak.y - sol_kulak.y) * h, (sag_kulak.x - sol_kulak.x) * w))
        if abs(egim) > 90:
            egim -= 180 * (1 if egim > 0 else -1)
        bas.append((kx, ky - g * 0.55, g, egim))
    return bas, maske


def susle(img, poz_model, tohum=7):
    rnd = random.Random(tohum)
    h, w = img.shape[:2]
    kosegen = math.hypot(h, w)

    # Akşam tonu: hafif karart, maviye çek → ışıklar parlasın
    taban = img.astype(np.float32) * np.array([0.82, 0.68, 0.62], np.float32)
    tuval = np.clip(taban, 0, 255).astype(np.uint8)
    parilti = np.zeros_like(tuval)
    dolu = np.zeros((h, w), np.uint8)

    try:
        bas_listesi, insan = insanlar(img, poz_model)
    except Exception as e:                      # insan modeli yoksa süs yine çıkar
        print("insan bulunamadı:", e)
        bas_listesi, insan = [], np.zeros((h, w), np.uint8)
    engel = cv2.dilate(insan, np.ones((25, 25), np.uint8))   # insanların üstüne süs yok
    dolu |= engel
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    alt_sinir = h * 0.85                                       # en alttaki zemine ışık asma

    r = max(2, int(kosegen * 0.0045))
    adim = r * 4.5
    isik_sayisi = kar_sayisi = 0
    for i, (x1, y1, x2, y2, u, aci) in enumerate(cizgiler(img)):
        yatay = aci < 12
        if max(y1, y2) > alt_sinir:
            continue
        if yatay and kar_sayisi < 25 and ust_sade_mi(gri, x1, y1, x2, y2, max(6, int(kosegen * 0.02))):
            pts = nokta_dizisi(x1, y1, x2, y2, 6)
            if not dolu_mu(dolu, pts) and not dolu_mu(engel, pts, 0.0):
                kar_birikintisi(tuval, x1, y1, x2, y2, max(3, kosegen * 0.009), rnd)
                kar_sayisi += 1
                if u > 0.15 * kosegen and isik_sayisi < 18:       # uzun yatay kenara ışık da as
                    p = nokta_dizisi(x1, y1 + r * 2, x2, y2 + r * 2, adim, sarkma=min(u * 0.05, kosegen * 0.02))
                    isik_zinciri(tuval, parilti, p, r, i, engel)
                    isik_sayisi += 1
                cv2.polylines(dolu, [np.int32(pts)], False, 255, int(r * 5))
        elif not yatay and isik_sayisi < 18:
            pts = nokta_dizisi(x1, y1, x2, y2, adim)
            if not dolu_mu(dolu, pts):
                isik_zinciri(tuval, parilti, pts, r, i, engel)
                isik_sayisi += 1
                cv2.polylines(dolu, [np.int32(pts)], False, 255, int(r * 5))

    sapka = 0
    for bx, by, bg, egim in bas_listesi:
        noel_sapkasi(tuval, bx, by, bg, egim)
        sapka += 1

    # Işık parıltısı (ekran karışımı)
    parilti = cv2.GaussianBlur(parilti, (0, 0), r * 2.5)
    tuval = 255 - ((255 - tuval.astype(np.float32)) * (255 - parilti.astype(np.float32) * 0.8) / 255)
    tuval = tuval.clip(0, 255).astype(np.uint8)

    # Yağan kar: önde büyük-bulanık, arkada küçük-net
    kar = np.zeros((h, w), np.float32)
    for _ in range(int(w * h / 1800)):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        boy = rnd.choice([1, 1, 1, 2, 2, 3])
        cv2.circle(kar, (int(x), int(y)), int(boy * kosegen / 900) + 1, rnd.uniform(0.4, 1.0), -1, cv2.LINE_AA)
    kar = cv2.GaussianBlur(kar, (0, 0), 0.8)[..., None]
    tuval = (tuval * (1 - kar * 0.85) + 250 * kar * 0.85).astype(np.uint8)
    return tuval, {"isik": isik_sayisi, "kar": kar_sayisi, "sapka": sapka}


if __name__ == "__main__":
    poz, giris, cikis = sys.argv[1:4]
    img = kucult(cv2.imread(giris))
    sonuc, sayac = susle(img, poz)
    cv2.imwrite(cikis, np.hstack([img, sonuc]))
    print(giris.split("/")[-1], sayac)
