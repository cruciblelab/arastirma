"""Yılbaşı süsleyici v4: gerçek nesne görselleriyle, fotoğrafı karartmadan.

v1-v3 (susle.py) kodla çizilmiş süs + karartma kullanıyordu; kullanıcı "yapay ve kasvetli" buldu.
Bu sürüm yalnız yer seçimini geometriden alır, görünüşü gerçek nesne görsellerinden:
  - İnsan: baş konumu/eğimi/dönüşü (poz modeli) -> 24 açılık setten en yakın şapka.
  - Uzun yatay kenar: çam çelengi sarkıtılır (uç uca kopyalar), üstü sade pervaza kar şeridi.
  - Yatay/çapraz kenar (<55°): gerçek ampul görselleriyle sarkık ışık zinciri (ampuller hep aşağı sarkar).
  - Hediye kutusu otomatik konmaz: zemin güvenilir bulunamıyor (v4.0'da havada uçtu). Uygulamada
    kullanıcı dokunarak koyar.
  - Her nesneye yumuşak gölge; parlaklığı bulunduğu yerin ışığına yaklaştırılır. Karartma yok.
  - İnsanların üstüne süs konmaz (bölütleme maskesi).
Kullanım: python birlestir.py <nesneler_klasoru> <poz.task> <giris.jpg> <cikis.png>
"""
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from susle import cizgiler, insanlar, kucult, nokta_dizisi, ust_sade_mi  # noqa: E402


def yukle_rgba(yol):
    return Image.open(yol).convert("RGBA")


def isik_uydur(sprite, foto, x, y):
    """Nesnenin parlaklığını bulunduğu yerin ortalama parlaklığına hafifçe yaklaştır (tam eşitleme değil)."""
    h, w = foto.shape[:2]
    r = 40
    bolge = foto[max(0, y - r):min(h, y + r), max(0, x - r):min(w, x + r)]
    if bolge.size == 0:
        return sprite
    yerel = float(bolge.mean()) / 255
    carpan = 0.75 + 0.35 * yerel                      # karanlık yerde biraz koyu, aydınlıkta doğal
    a = np.asarray(sprite).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] * carpan, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def golgeli_yapistir(tuval, sprite, x, y, golge=(6, 8), yogunluk=0.35, bulaniklik=6):
    """sprite'ın sol üstü (x, y). Önce yumuşak gölge, sonra nesne."""
    if golge:
        alfa = sprite.getchannel("A").filter(ImageFilter.GaussianBlur(bulaniklik))
        g = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
        g.putalpha(alfa.point(lambda v: int(v * yogunluk)))
        tuval.alpha_composite(g, (int(x + golge[0]), int(y + golge[1])))
    tuval.alpha_composite(sprite, (int(x), int(y)))


def dondur_yerlestir(tuval, sprite, cx, cy, aci):
    """sprite'ı merkezi (cx, cy) olacak şekilde aci derece döndürüp yapıştır."""
    d = sprite.rotate(-aci, resample=Image.BICUBIC, expand=True)
    golgeli_yapistir(tuval, d, cx - d.width / 2, cy - d.height / 2, golge=(4, 6), yogunluk=0.25, bulaniklik=4)


def uc_yumusat(sprite, oran=0.18):
    """Şeridin sol/sağ uçlarında saydamlığı sıfıra indir (düz kesik dikdörtgen görünmesin)."""
    a = np.asarray(sprite).astype(np.float32)
    w = a.shape[1]
    k = max(1, int(w * oran))
    rampa = np.ones(w, np.float32)
    rampa[:k] = np.linspace(0, 1, k) ** 1.5
    rampa[-k:] = np.linspace(1, 0, k) ** 1.5
    a[..., 3] *= rampa[None, :]
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def serit_dose(tuval, sprite, x1, y1, x2, y2, kalinlik, alt_hizali=False, rnd=None, ust_uste=0.15):
    """Şerit nesneyi (çelenk, kar) çizgi boyunca uç uca döşer. alt_hizali: şeridin alt kenarı çizgiye oturur."""
    uzunluk = math.hypot(x2 - x1, y2 - y1)
    aci = math.degrees(math.atan2(y2 - y1, x2 - x1))
    oran = sprite.width / sprite.height
    parca_uz = kalinlik * oran
    adet = max(1, round(uzunluk / (parca_uz * (1 - ust_uste))))
    parca_uz = uzunluk / (adet * (1 - ust_uste) + ust_uste)
    parca = sprite.resize((max(1, int(parca_uz)), max(1, int(kalinlik))), Image.LANCZOS)
    nx, ny = -math.sin(math.radians(aci)), math.cos(math.radians(aci))     # çizgiye dik (aşağı yön)
    for i in range(adet):
        p = parca.transpose(Image.FLIP_LEFT_RIGHT) if rnd and rnd.random() < 0.5 else parca
        t = (i * (1 - ust_uste) + 0.5) * parca_uz / uzunluk
        cx, cy = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        if alt_hizali:
            cx, cy = cx - nx * kalinlik * 0.42, cy - ny * kalinlik * 0.42
        dondur_yerlestir(tuval, p, cx, cy, aci)


def isik_zinciri(tuval, parilti, ampul, pts, boy, rnd):
    """Kablo + aşağı sarkan gerçek ampuller. parilti: ampullerin etrafına eklenecek sıcak ışık katmanı (RGB)."""
    from PIL import ImageDraw
    c = ImageDraw.Draw(tuval)
    c.line([(float(x), float(y)) for x, y in pts], fill=(25, 45, 25, 255), width=max(1, int(boy * 0.06)))
    a = ampul.resize((max(1, int(boy * ampul.width / ampul.height)), int(boy)), Image.LANCZOS)
    for i, (x, y) in enumerate(pts[1:-1]):
        tek = a.rotate(rnd.uniform(-8, 8), resample=Image.BICUBIC, expand=True)
        golgeli_yapistir(tuval, tek, x - tek.width / 2, y - boy * 0.08, golge=(2, 3), yogunluk=0.2, bulaniklik=2)
        cv2.circle(parilti, (int(x), int(y + boy * 0.62)), int(boy * 0.9), (110, 170, 255), -1, cv2.LINE_AA)


def sapka_tak(tuval, setler, bas, egim, yaw, olcek_carpani=1.7):
    """bas: (alın_x, alın_y, baş_genişliği). yaw: baş dönüşü (derece, + = kişinin sağına bakıyor)."""
    az = int(round(yaw / 15)) * 15 % 360
    yol = setler / f"az{az:03d}_y0.webp"
    sapka = yukle_rgba(yol)
    bx, by, bg = bas
    gen = bg * olcek_carpani
    sapka = sapka.resize((int(gen), int(gen * sapka.height / sapka.width)), Image.LANCZOS)
    sapka = sapka.rotate(-egim, resample=Image.BICUBIC, expand=True)
    # Kürk bant alnın üstünü kaplasın: görselin alt kenarı alın çizgisinin %30 baş genişliği altına iner
    golgeli_yapistir(tuval, sapka, bx - sapka.width / 2, by + bg * 0.30 - sapka.height, golge=(3, 6), yogunluk=0.3)
    return az


def bas_donusu(img, poz_model):
    """Her insan için (alın_x, alın_y, genişlik, eğim, yaw). Yaw: burnun kulak ortasına göre kayması."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    det = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=poz_model), num_poses=6, min_pose_detection_confidence=0.5))
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    s = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    h, w = img.shape[:2]
    sonuc = []
    for p in s.pose_landmarks:
        burun, sk, sgk = p[0], p[7], p[8]
        if burun.visibility < 0.5 or max(sk.visibility, sgk.visibility) < 0.5:
            continue
        kx, ky = (sk.x + sgk.x) / 2 * w, (sk.y + sgk.y) / 2 * h
        kulak_aralik = math.hypot((sk.x - sgk.x) * w, (sk.y - sgk.y) * h)
        g = max(14.0, kulak_aralik * 1.5)
        egim = math.degrees(math.atan2((sgk.y - sk.y) * h, (sgk.x - sk.x) * w))
        if abs(egim) > 90:
            egim -= 180 * (1 if egim > 0 else -1)
        kayma = (burun.x * w - kx) / max(1.0, kulak_aralik / 2)
        yaw = math.degrees(math.asin(max(-1.0, min(1.0, kayma))))
        sonuc.append((kx, ky - g * 0.45, g, egim, yaw))
    return sonuc


def susle(img, nesneler, poz_model, tohum=7):
    rnd = random.Random(tohum)
    h, w = img.shape[:2]
    kosegen = math.hypot(h, w)
    foto_gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    tuval = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).convert("RGBA")
    parilti = np.zeros((h, w, 3), np.uint8)

    try:
        _, insan = insanlar(img, poz_model)
    except Exception as e:
        print("insan maskesi yok:", e)
        insan = np.zeros((h, w), np.uint8)
    engel = cv2.dilate(insan, np.ones((25, 25), np.uint8))
    dolu = engel.copy()

    def bos_mu(pts, oran=0.15):
        ic = [dolu[min(h - 1, max(0, int(y))), min(w - 1, max(0, int(x)))] for x, y in pts]
        return sum(1 for v in ic if v) / max(1, len(ic)) <= oran

    def isaretle(pts, kalinlik):
        cv2.polylines(dolu, [np.int32(pts)], False, 255, int(kalinlik))

    celenk = yukle_rgba(nesneler / "seffaf/06_cam_celengi.png")
    kar_yumusak = uc_yumusat(yukle_rgba(nesneler / "seffaf/07_kar_seridi.png"))
    ampul = yukle_rgba(nesneler / "seffaf/01_ampul.png")

    sayac = {"celenk": 0, "kar": 0, "isik": 0, "hediye": 0, "sapka": 0}
    alt_sinir = h * 0.88
    for x1, y1, x2, y2, u, aci in cizgiler(img):
        if max(y1, y2) > alt_sinir:
            continue
        pts = nokta_dizisi(x1, y1, x2, y2, 6)
        if not bos_mu(pts):
            continue
        yatay = aci < 12
        if yatay and u > 0.12 * kosegen and sayac["celenk"] < 6:
            kal = max(18, kosegen * 0.06)
            if ust_sade_mi(foto_gri, x1, y1, x2, y2, max(6, int(kosegen * 0.02))) and sayac["kar"] < 6:
                serit_dose(tuval, kar_yumusak, x1, y1, x2, y2, kal * 0.5, alt_hizali=True, rnd=rnd, ust_uste=0.3)
                sayac["kar"] += 1
            serit_dose(tuval, celenk, x1, y1 + kal * 0.25, x2, y2 + kal * 0.25, kal, rnd=rnd)
            isaretle(pts, kal * 2.2)
            sayac["celenk"] += 1
        elif sayac["isik"] < 10 and u > 0.10 * kosegen and max(y1, y2) < h * 0.8 and aci < 55:
            # Dikeye yakın kenarlara ampul asılmaz: v4.1'de üst üste dizilen ampul sütunları yapay durdu
            boy = max(16, kosegen * 0.04)
            sarkma = min(u * 0.06, kosegen * 0.03) if aci < 45 else 0.0
            zincir = nokta_dizisi(x1, y1, x2, y2, boy * 0.55, sarkma=sarkma)
            isik_zinciri(tuval, parilti, ampul, zincir, boy, rnd)
            isaretle(pts, boy * 1.6)
            sayac["isik"] += 1

    try:
        for bx, by, bg, egim, yaw in bas_donusu(img, poz_model):
            sapka_tak(tuval, nesneler / "acilar/10_sapka_45_v2", (bx, by, bg), egim, yaw)
            sayac["sapka"] += 1
    except Exception as e:
        print("baş bulunamadı:", e)

    # Ampul parıltısı: ekran karışımı, fotoğraf karanlıksa daha güçlü (gündüz fotoğrafında hafif)
    sonuc = np.asarray(tuval.convert("RGB")).astype(np.float32)
    guc = 0.25 + 0.5 * (1 - float(foto_gri.mean()) / 255)
    p = cv2.GaussianBlur(parilti, (0, 0), kosegen * 0.012).astype(np.float32)[..., ::-1] * guc
    sonuc = 255 - (255 - sonuc) * (255 - p) / 255
    return Image.fromarray(np.clip(sonuc, 0, 255).astype(np.uint8)), sayac


if __name__ == "__main__":
    nesneler, poz, giris, cikis = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
    img = kucult(cv2.imread(giris))
    sonuc, sayac = susle(img, nesneler, poz)
    yan = Image.new("RGB", (img.shape[1] * 2 + 10, img.shape[0]), (255, 255, 255))
    yan.paste(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)), (0, 0))
    yan.paste(sonuc, (img.shape[1] + 10, 0))
    yan.save(cikis)
    print(Path(giris).name, sayac)
