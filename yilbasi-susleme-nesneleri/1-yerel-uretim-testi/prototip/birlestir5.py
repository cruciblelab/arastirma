"""Yılbaşı süsleyici v5: yoğun, coşkulu süs + yüz duruşuna göre 3B çizilmiş şapka.

v4 geri bildirimi: "süs aşırı seyrek, coşku yok; şapka elle yapıştırılmış gibi".
Değişiklikler:
  - Kenarlar birleştirilir (kesik kesik LSD parçaları tek uzun kenar olur), eşikler düşük, sayı sınırları yüksek.
  - Peri ışıkları: küçük, sık ampuller + parıltı (yatay kenarlarda hafif sarkık).
  - Çapraz uzun çizgiler (gemi halatları, çatı): renkli "donanma" ışıkları, gergin.
  - Dikey uzun çizgiler (boru, merdiven, direk): sarmal sarılmış ışık; arkada kalan ampuller sönük.
  - En uzun yatay kenarlara çam çelengi. Yağan kar (derinlikli). Karartma yok; isteğe bağlı "akşam" tonu.
  - Fotoğrafta gemi varsa (DeepLab "boat") süs yalnız geminin üstüne; deniz ve gökyüzü süslenmez.
  - Şapka: yüz noktalarından dönüş/eğim/yatma ölçülür, 3B şapka (Idol splat) tam o açıdan çizilir;
    ışığı, renk tonu ve netliği yüze uydurulur, kürk bandın altına alın gölgesi düşer.
Kullanım: python birlestir5.py <nesneler> <modeller> <cizici_url> <sapka.bin> <giris.jpg> <cikis_onek>
"""
import json
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

BURA = Path(__file__).resolve().parent
TEK_JS = BURA.parent / "uretim" / "splat_gorsel" / "tek.js"

SICAK = (255, 226, 170)
RENKLI = [(255, 70, 60), (80, 230, 110), (255, 205, 70), (90, 160, 255), (255, 240, 220)]


# ---------------------------------------------------------------- yardımcılar
def kucult(img, maks=1400):
    h, w = img.shape[:2]
    o = maks / max(h, w)
    return cv2.resize(img, (int(w * o), int(h * o)), interpolation=cv2.INTER_AREA) if o < 1 else img


def bolutle(img, model):
    """DeepLab v3 (Pascal VOC): (gemi_maskesi, insan_maskesi)."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=model), output_category_mask=True))
    rgb = np.ascontiguousarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    k = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)).category_mask
    k = k.numpy_view().reshape(k.height, k.width).astype(np.uint8)
    k = cv2.resize(k, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
    return (k == 4).astype(np.uint8) * 255, (k == 15).astype(np.uint8) * 255


def kenarlar(img, en_az):
    """LSD parçalarını eş doğrultulu olanları birleştirerek uzun kenarlar çıkarır."""
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    p = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(gri)[0]
    if p is None:
        return []
    parca = [tuple(map(float, s)) for s in p.reshape(-1, 4) if math.hypot(s[2] - s[0], s[3] - s[1]) > en_az * 0.25]
    parca.sort(key=lambda s: -math.hypot(s[2] - s[0], s[3] - s[1]))
    birlesik = []
    for x1, y1, x2, y2 in parca:
        a = math.atan2(y2 - y1, x2 - x1)
        if a < -math.pi / 2:
            a += math.pi
        elif a >= math.pi / 2:
            a -= math.pi
        tamam = False
        for b in birlesik:
            bx1, by1, bx2, by2, ba = b
            da = abs(a - ba)
            if min(da, math.pi - da) > math.radians(3):
                continue
            ux, uy = math.cos(ba), math.sin(ba)
            # dik uzaklık ve boyuna boşluk
            dik = max(abs((x - bx1) * uy - (y - by1) * ux) for x, y in ((x1, y1), (x2, y2)))
            if dik > 3.0:
                continue
            t = sorted([(bx1 - bx1) * ux + (by1 - by1) * uy, (bx2 - bx1) * ux + (by2 - by1) * uy])
            s = sorted([(x1 - bx1) * ux + (y1 - by1) * uy, (x2 - bx1) * ux + (y2 - by1) * uy])
            if s[0] > t[1] + en_az * 0.6 or s[1] < t[0] - en_az * 0.6:
                continue
            lo, hi = min(t[0], s[0]), max(t[1], s[1])
            b[0], b[1], b[2], b[3] = bx1 + lo * ux, by1 + lo * uy, bx1 + hi * ux, by1 + hi * uy
            tamam = True
            break
        if not tamam:
            birlesik.append([x1, y1, x2, y2, a])
    sonuc = []
    for x1, y1, x2, y2, a in birlesik:
        u = math.hypot(x2 - x1, y2 - y1)
        if u >= en_az:
            if x1 > x2:
                x1, y1, x2, y2 = x2, y2, x1, y1
            sonuc.append((x1, y1, x2, y2, u, abs(math.degrees(a))))
    return sorted(sonuc, key=lambda c: -c[4])


def noktalar(x1, y1, x2, y2, adim, sarkma=0.0):
    u = math.hypot(x2 - x1, y2 - y1)
    n = max(2, int(u / adim))
    return [(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t + sarkma * 4 * t * (1 - t)) for t in (i / n for i in range(n + 1))]


# ---------------------------------------------------------------- ışık
class Isiklar:
    def __init__(self, h, w, kosegen):
        self.kat = np.zeros((h, w, 3), np.float32)       # ampul çekirdekleri (üstüne çizilir)
        self.alfa = np.zeros((h, w), np.float32)
        self.parilti = np.zeros((h, w, 3), np.float32)
        self.tel = np.zeros((h, w), np.float32)
        self.r = max(1.6, kosegen * 0.0021)

    def ampul(self, x, y, renk, parlaklik=1.0, r=None):
        r = r or self.r
        c = (int(round(x)), int(round(y)))
        cekirdek = tuple(min(255, int(v * 0.55 + 255 * 0.45)) * parlaklik for v in renk)
        cv2.circle(self.kat, c, int(math.ceil(r)), cekirdek, -1, cv2.LINE_AA)
        cv2.circle(self.alfa, c, int(math.ceil(r)), parlaklik, -1, cv2.LINE_AA)
        cv2.circle(self.parilti, c, int(r * 2.2), tuple(v * parlaklik for v in renk), -1, cv2.LINE_AA)

    def kablo(self, pts, kalinlik=1):
        cv2.polylines(self.tel, [np.int32(np.round(pts))], False, 0.55, kalinlik, cv2.LINE_AA)

    def zincir(self, pts, renkler, rnd):
        self.kablo(pts)
        for i, (x, y) in enumerate(pts):
            self.ampul(x, y + self.r * 0.8, renkler[i % len(renkler)], parlaklik=rnd.uniform(0.8, 1.0))

    def sarmal(self, x1, y1, x2, y2, genislik, adim, renkler, rnd):
        """Dikey çizgi etrafına sarmal: önde parlak, arkada sönük ve kablosuz."""
        u = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / u, (y2 - y1) / u
        px, py = -uy, ux
        tur = u / (genislik * 3.2)
        n = int(u / adim)
        on = []
        for i in range(n + 1):
            t = i / n
            faz = t * tur * 2 * math.pi
            x = x1 + ux * u * t + px * genislik * math.sin(faz)
            y = y1 + uy * u * t + py * genislik * math.sin(faz) + genislik * 0.25 * math.cos(faz)
            onde = math.cos(faz) > 0
            self.ampul(x, y, renkler[i % len(renkler)], parlaklik=(rnd.uniform(0.85, 1) if onde else 0.35))
            on.append((x, y) if onde else None)
        parca = []
        for p in on + [None]:
            if p is None:
                if len(parca) > 1:
                    self.kablo(parca)
                parca = []
            else:
                parca.append(p)

    def uygula(self, foto, guc, kosegen):
        sonuc = foto.astype(np.float32)
        t = cv2.GaussianBlur(self.tel, (0, 0), 0.6)[..., None]
        sonuc = sonuc * (1 - t) + np.array([30, 40, 30], np.float32) * t
        p = cv2.GaussianBlur(self.parilti, (0, 0), self.r * 1.6) * guc
        p += cv2.GaussianBlur(self.parilti, (0, 0), self.r * 6) * guc * 0.18
        sonuc = 255 - (255 - sonuc) * (255 - np.clip(p, 0, 255)) / 255
        a = np.clip(self.alfa, 0, 1)[..., None]
        sonuc = sonuc * (1 - a) + self.kat * a
        return np.clip(sonuc, 0, 255)


# ---------------------------------------------------------------- çelenk ve kar
def uc_yumusat(sprite, oran=0.12):
    a = np.asarray(sprite).astype(np.float32)
    w = a.shape[1]
    k = max(1, int(w * oran))
    r = np.ones(w, np.float32)
    r[:k] = np.linspace(0, 1, k)
    r[-k:] = np.linspace(1, 0, k)
    a[..., 3] *= r[None, :]
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def celenk_dose(tuval, sprite, x1, y1, x2, y2, kalinlik, rnd):
    u = math.hypot(x2 - x1, y2 - y1)
    aci = math.degrees(math.atan2(y2 - y1, x2 - x1))
    parca_uz = kalinlik * sprite.width / sprite.height
    adet = max(1, round(u / (parca_uz * 0.8)))
    parca_uz = u / (adet * 0.8 + 0.2)
    parca = sprite.resize((max(1, int(parca_uz)), max(1, int(kalinlik))), Image.LANCZOS)
    for i in range(adet):
        p = parca.transpose(Image.FLIP_LEFT_RIGHT) if rnd.random() < 0.5 else parca
        t = (i * 0.8 + 0.5) * parca_uz / u
        cx, cy = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        d = p.rotate(-aci, resample=Image.BICUBIC, expand=True)
        g = Image.new("RGBA", d.size, (0, 0, 0, 0))
        g.putalpha(d.getchannel("A").filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.3)))
        tuval.alpha_composite(g, (int(cx - d.width / 2 + 2), int(cy - d.height / 2 + 4)))
        tuval.alpha_composite(d, (int(cx - d.width / 2), int(cy - d.height / 2)))


def kar_yagdir(foto, rnd, kosegen, yogunluk=1.0):
    h, w = foto.shape[:2]
    kar = np.zeros((h, w), np.float32)
    for _ in range(int(w * h / 2600 * yogunluk)):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = kosegen * rnd.choice([0.0010, 0.0013, 0.0016, 0.002, 0.0026])
        cv2.circle(kar, (int(x), int(y)), max(1, int(r)), rnd.uniform(0.45, 0.85), -1, cv2.LINE_AA)
    kar = cv2.GaussianBlur(kar, (0, 0), 0.7)
    yakin = np.zeros((h, w), np.float32)                  # önde, odak dışı büyük taneler
    for _ in range(int(w * h / 90000 * yogunluk)):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        cv2.circle(yakin, (int(x), int(y)), int(kosegen * rnd.uniform(0.004, 0.008)), rnd.uniform(0.3, 0.55), -1, cv2.LINE_AA)
    yakin = cv2.GaussianBlur(yakin, (0, 0), kosegen * 0.0025)
    k = np.clip(kar + yakin, 0, 0.9)[..., None]
    return foto * (1 - k) + 250 * k


# ---------------------------------------------------------------- 3B şapka
def bas_kutulari(img_tam, poz_model):
    """Poz modeliyle başların kare kutuları (x0, y0, kenar) — küçük yüzler için kırpma bölgesi."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    det = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=poz_model), num_poses=8, min_pose_detection_confidence=0.4))
    rgb = np.ascontiguousarray(cv2.cvtColor(img_tam, cv2.COLOR_BGR2RGB))
    h, w = img_tam.shape[:2]
    kutular = []
    for p in det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)).pose_landmarks:
        bas = np.array([[p[i].x * w, p[i].y * h] for i in range(0, 11)])     # yüz noktaları
        merkez = bas.mean(0)
        kenar = max(np.ptp(bas[:, 0]), np.ptp(bas[:, 1])) * 3.2 + 20
        kutular.append((int(merkez[0] - kenar / 2), int(merkez[1] - kenar * 0.55), int(kenar)))
    return kutular


def yuzler(img_tam, model, poz_model=None):
    """Her yüz için: alın üstü (x, y), baş genişliği, yüz yüksekliği, yaw, pitch, roll (derece).
    Önce tam görüntü; poz modelinin bulup yüz modelinin kaçırdığı başlar kırpılıp 512 piksele büyütülür."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=model), num_faces=8,
        min_face_detection_confidence=0.4, output_facial_transformation_matrixes=True))
    h, w = img_tam.shape[:2]
    adaylar = [(img_tam, 0, 0, 1.0)]
    if poz_model:
        for x0, y0, k in bas_kutulari(img_tam, poz_model):
            x0c, y0c = max(0, x0), max(0, y0)
            kirp = img_tam[y0c:min(h, y0 + k), x0c:min(w, x0 + k)]
            if kirp.size and max(kirp.shape[:2]) < 512:
                o = 512 / max(kirp.shape[:2])
                adaylar.append((cv2.resize(kirp, None, fx=o, fy=o, interpolation=cv2.INTER_CUBIC), x0c, y0c, o))
    sonuc = []
    for goruntu, ox, oy, o in adaylar:
        gh, gw = goruntu.shape[:2]
        rgb = np.ascontiguousarray(cv2.cvtColor(goruntu, cv2.COLOR_BGR2RGB))
        s = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        for lm, M in zip(s.face_landmarks, s.facial_transformation_matrixes):
            y = _yuz_olc(lm, M, gw, gh, ox, oy, o)
            if all(np.linalg.norm(y["alin"] - v["alin"]) > y["genislik"] * 0.5 for v in sonuc):
                sonuc.append(y)
    return sonuc


def _yuz_olc(lm, M, w, h, ox, oy, o):
    if True:
        P = lambda i: np.array([lm[i].x * w / o + ox, lm[i].y * h / o + oy])
        sol, sag, alin, cene, burun = P(234), P(454), P(10), P(152), P(1)
        g_sol, g_sag = P(33), P(263)
        roll = math.degrees(math.atan2(g_sag[1] - g_sol[1], g_sag[0] - g_sol[0]))
        R = np.asarray(M)[:3, :3]
        R = R / np.linalg.norm(R, axis=0, keepdims=True)
        yaw = math.degrees(math.atan2(R[0, 2], R[2, 2]))
        pitch = math.degrees(math.asin(max(-1, min(1, -R[1, 2]))))
        return dict(alin=alin, genislik=float(np.linalg.norm(sag - sol)), yukseklik=float(np.linalg.norm(cene - alin)),
                    yaw=yaw, pitch=pitch, roll=roll, nokta=np.array([[l.x * w / o + ox, l.y * h / o + oy] for l in lm]))


def sapka_ciz(cizici_url, veri, az, yuk):
    with tempfile.TemporaryDirectory() as d:
        cikti = str(Path(d) / "s.png")
        is_ = Path(d) / "is.json"
        is_.write_text(json.dumps([{"veri": veri, "az": az, "yuk": yuk, "cikti": cikti}]))
        subprocess.run(["node", str(TEK_JS), cizici_url, str(is_)], check=True, capture_output=True, timeout=120)
        return Image.open(cikti).convert("RGBA")


def bant_kutusu(sapka):
    """Beyaz kürk bandın kutusu: alt yarıdaki en büyük beyaz bölge (ponpon daha küçük)."""
    a = np.asarray(sapka).astype(np.float32)
    beyaz = ((a[..., :3].min(-1) > 150) & (a[..., 3] > 128)).astype(np.uint8)
    n, et, st, _ = cv2.connectedComponentsWithStats(beyaz, 8)
    if n < 2:
        k = sapka.getbbox()
        return k[0], int(k[3] - (k[3] - k[1]) * 0.25), k[2], k[3]
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    x, y, bw, bh = st[i, :4]
    return x, y, x + bw, y + bh


def sapka_uydur(sapka, foto, yuz, olcek):
    """Işık, renk tonu ve netliği yüz bölgesine uydurur."""
    h, w = foto.shape[:2]
    nk = yuz["nokta"] * olcek
    x0, y0 = np.maximum(nk.min(0).astype(int), 0)
    x1, y1 = np.minimum(nk.max(0).astype(int), [w - 1, h - 1])
    yuz_bolge = foto[y0:y1, x0:x1].astype(np.float32)
    pay = int((x1 - x0) * 1.2)
    cevre = foto[max(0, y0 - pay):min(h, y1 + pay), max(0, x0 - pay):min(w, x1 + pay)].astype(np.float32)
    a = np.asarray(sapka).astype(np.float32)
    maske = a[..., 3] > 128
    # Parlaklık: şapkanın beyazı çevredeki aydınlık bölgeye (98. yüzdelik) eşlensin
    hedef = np.percentile(cevre.mean(-1), 98)
    kaynak = np.percentile(a[..., :3][maske].mean(-1), 95)
    carpan = np.clip(hedef / max(kaynak, 1) * 0.97, 0.45, 1.15)
    # Renk tonu: çevrenin ortalama renginin griden sapmasının %35'i
    ort = cevre.reshape(-1, 3).mean(0)
    ton = 1 + 0.35 * (ort / ort.mean() - 1)
    # BGR foto -> RGB şapka
    a[..., :3] *= carpan * ton[::-1]
    # Yönlü ışık: yüzün sol/sağ yarısı parlaklık oranı
    if yuz_bolge.size:
        orta = yuz_bolge.shape[1] // 2
        sol_p, sag_p = yuz_bolge[:, :orta].mean(), yuz_bolge[:, orta:].mean()
        oran = np.clip(sag_p / max(sol_p, 1), 0.7, 1.4)
        egim = np.linspace(1 / math.sqrt(oran), math.sqrt(oran), a.shape[1])[None, :, None]
        a[..., :3] *= egim
    a[..., :3] = np.clip(a[..., :3], 0, 255)
    s = Image.fromarray(a.astype(np.uint8), "RGBA")
    # Netlik: yüzün keskinliğine yakın bulanıklık
    if yuz_bolge.size > 100:
        hedef_n = cv2.Laplacian(cv2.cvtColor(yuz_bolge.astype(np.uint8), cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        en_iyi, en_iyi_s = s, 1e18
        for sigma in (0, 0.5, 0.8, 1.2, 1.7, 2.3):
            d = s.filter(ImageFilter.GaussianBlur(sigma)) if sigma else s
            g = cv2.cvtColor(np.asarray(d.convert("RGB")), cv2.COLOR_RGB2GRAY)
            n = cv2.Laplacian(g, cv2.CV_64F)[np.asarray(d)[..., 3] > 200].var()
            if abs(math.log((n + 1) / (hedef_n + 1))) < en_iyi_s:
                en_iyi, en_iyi_s = d, abs(math.log((n + 1) / (hedef_n + 1)))
        s = en_iyi
    # Hafif tanecik
    a = np.asarray(s).astype(np.float32)
    a[..., :3] += np.random.default_rng(1).normal(0, 2.0, a[..., :3].shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def sac_olc(img_tam, yuz, model):
    """Saç bölütleme ile başın gerçek genişliği ve merkezi (alın hizasının biraz üstünde)."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    h, w = img_tam.shape[:2]
    g, ax, ay = yuz["genislik"], *yuz["alin"]
    k = int(g * 3)
    x0, y0 = max(0, int(ax - k / 2)), max(0, int(ay - k * 0.6))
    kirp = img_tam[y0:min(h, y0 + k), x0:min(w, x0 + k)]
    if kirp.size == 0:
        return None
    o = 512 / max(kirp.shape[:2])
    buyuk = cv2.resize(kirp, None, fx=o, fy=o, interpolation=cv2.INTER_CUBIC)
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=model), output_category_mask=True))
    m = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(buyuk, cv2.COLOR_BGR2RGB)))).category_mask
    m = (m.numpy_view().reshape(m.height, m.width) > 0).astype(np.uint8)
    m = cv2.resize(m, (kirp.shape[1], kirp.shape[0]), interpolation=cv2.INTER_NEAREST)
    n, et, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n < 2:
        return None
    m = (et == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    satir = int(ay - y0 - yuz["yukseklik"] * 0.12)          # alnın biraz üstü
    satirlar = m[max(0, satir - 3):satir + 3]
    xs = np.nonzero(satirlar.any(0))[0]
    ys = np.nonzero(m.any(1))[0]
    if len(xs) < 3 or len(ys) < 3:
        return None
    return dict(genislik=float(xs.max() - xs.min()), merkez_x=float(x0 + (xs.min() + xs.max()) / 2), tepe=float(y0 + ys.min()))


def sapka_tak(tuval, foto, yuz, olcek, cizici_url, veri, sac=None, taban_az=90):
    az = (taban_az - yuz["yaw"]) % 360
    yuk = float(np.clip(8 + yuz["pitch"], -10, 35))
    s = sapka_ciz(cizici_url, veri, az, yuk)
    s = s.crop(s.getbbox())
    bx0, by0, bx1, by1 = bant_kutusu(s)
    bas_gen = max(yuz["genislik"] * 1.3, sac["genislik"] * 1.08 if sac else 0)
    genislik = bas_gen * olcek
    o = genislik / max(1, bx1 - bx0)
    s = s.resize((max(1, int(s.width * o)), max(1, int(s.height * o))), Image.LANCZOS)
    bcx, bcy = (bx0 + bx1) / 2 * o, (by0 + by1) / 2 * o
    s = sapka_uydur(s, foto, yuz, olcek)
    # Yatma (roll): bant merkezi çevresinde döndür
    pad = int(max(s.size))
    buyuk = Image.new("RGBA", (s.width + 2 * pad, s.height + 2 * pad), (0, 0, 0, 0))
    buyuk.paste(s, (pad, pad))
    buyuk = buyuk.rotate(-yuz["roll"], resample=Image.BICUBIC, center=(bcx + pad, bcy + pad))
    ax, ay = yuz["alin"]
    if sac:
        ax = sac["merkez_x"]
    # Bant alt kenarı alnın üst kısmına otursun: bant merkezi = alın - bant yarı yüksekliği + küçük pay
    bant_yari = (by1 - by0) * o / 2 / olcek
    yukari = (bant_yari - yuz["yukseklik"] * 0.06) * olcek
    ax, ay = ax * olcek, ay * olcek
    rx = math.radians(yuz["roll"])
    hx, hy = ax + math.sin(rx) * yukari, ay - math.cos(rx) * yukari
    ox, oy = hx - (bcx + pad), hy - (bcy + pad)
    # Alın gölgesi: bandın hemen altına yumuşak koyuluk (multiply)
    g = Image.new("L", tuval.size, 0)
    gol = buyuk.getchannel("A").filter(ImageFilter.GaussianBlur(max(2, genislik * 0.04)))
    g.paste(gol.point(lambda v: int(v * 0.45)), (int(ox), int(oy + genislik * 0.05)))
    t = np.asarray(tuval).astype(np.float32)
    t[..., :3] *= 1 - np.asarray(g, np.float32)[..., None] / 255 * 0.6
    tuval.paste(Image.fromarray(t.astype(np.uint8), "RGBA"))
    tuval.alpha_composite(buyuk, (int(ox), int(oy)))


# ---------------------------------------------------------------- ana akış
def susle(img_tam, nesneler, modeller, cizici_url, sapka_veri, mod="gunduz", tohum=7):
    rnd = random.Random(tohum)
    img = kucult(img_tam)
    olcek = img.shape[1] / img_tam.shape[1]
    h, w = img.shape[:2]
    kosegen = math.hypot(h, w)

    gemi, insan = bolutle(img, str(modeller / "bolut.tflite"))
    n, et, st, _ = cv2.connectedComponentsWithStats((gemi > 0).astype(np.uint8), 8)
    if n > 1:
        gemi = ((et == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))) * 255).astype(np.uint8)
    gemi_var = gemi.mean() / 255 > 0.02
    if gemi_var:
        izin = cv2.dilate(gemi, np.ones((int(kosegen * 0.02),) * 2, np.uint8))
        ys, xs = np.nonzero(gemi)
        su = int(np.percentile(ys, 96) - kosegen * 0.012)        # su çizgisi (yansıma süslenmez)
        ust = int(np.percentile(ys, 2))
        kol = np.zeros(w, bool)
        kol[int(np.percentile(xs, 1)):int(np.percentile(xs, 99)) + 1] = True
        # Direk ve halatlar geminin üstünde gökyüzünde: kolon aralığında yukarısı da serbest
        izin[:ust, :] = 0
        izin[:ust][:, kol] = 255
        izin[su:] = 0
        gemi_ust, gemi_alt = ust, su
        govde = cv2.dilate(gemi, np.ones((int(kosegen * 0.012),) * 2, np.uint8))
        govde[su:] = 0
    else:
        izin = np.full((h, w), 255, np.uint8)
    izin[int(h * 0.93):] = 0
    izin[cv2.dilate(insan, np.ones((21, 21), np.uint8)) > 0] = 0
    if not gemi_var:
        govde = izin
    dolu = np.zeros((h, w), np.uint8)

    def uygun(pts, oran=0.75, maske=None):
        maske = izin if maske is None else maske
        ic = [(maske[min(h - 1, max(0, int(y))), min(w - 1, max(0, int(x)))] > 0,
               dolu[min(h - 1, max(0, int(y))), min(w - 1, max(0, int(x)))] > 0) for x, y in pts]
        return sum(a for a, _ in ic) / len(ic) >= oran and sum(b for _, b in ic) / len(ic) <= 0.25

    I = Isiklar(h, w, kosegen)
    tuval = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).convert("RGBA")
    celenk = uc_yumusat(Image.open(nesneler / "seffaf/06_cam_celengi.png").convert("RGBA"))
    adim = kosegen * 0.0105
    sayac = dict(yatay=0, capraz=0, sarmal=0, celenk=0, sapka=0)
    for x1, y1, x2, y2, u, aci in kenarlar(img, kosegen * 0.04):
        pts = noktalar(x1, y1, x2, y2, adim * 0.5)
        if not uygun(pts):
            continue
        if aci < 15 and sayac["yatay"] < 40:
            # Yatay süs ve çelenk yalnız geminin gövdesine (gökyüzündeki tel ve sahil çizgisi değil)
            if not uygun(pts, maske=govde):
                continue
            celenk_uygun = not gemi_var or (min(y1, y2) < gemi_ust + (gemi_alt - gemi_ust) * 0.75)
            if u > kosegen * 0.14 and sayac["celenk"] < 3 and celenk_uygun:
                celenk_dose(tuval, celenk, x1, y1 - kosegen * 0.004, x2, y2 - kosegen * 0.004, kosegen * 0.028, rnd)
                sayac["celenk"] += 1
                zin = noktalar(x1, y1 + kosegen * 0.006, x2, y2 + kosegen * 0.006, adim, sarkma=0)
            else:
                zin = noktalar(x1, y1, x2, y2, adim, sarkma=min(u * 0.05, kosegen * 0.012))
            I.zincir(zin, [SICAK], rnd)
            sayac["yatay"] += 1
            kal = adim * 1.6
        elif aci < 80 and u > kosegen * 0.06 and sayac["capraz"] < 24:
            I.zincir(noktalar(x1, y1, x2, y2, adim * 1.1), RENKLI[rnd.randrange(5):] + RENKLI, rnd)
            sayac["capraz"] += 1
            kal = adim * 1.6
        elif aci >= 80 and u > kosegen * 0.10 and sayac["sarmal"] < 6:
            I.sarmal(x1, y1, x2, y2, kosegen * 0.016, adim * 0.5, [SICAK, (255, 90, 70), SICAK, (110, 230, 120)], rnd)
            sayac["sarmal"] += 1
            kal = kosegen * 0.03
        else:
            continue
        cv2.polylines(dolu, [np.int32(pts)], False, 255, int(kal))

    # Şapkalar (tuval üstüne, ışıklardan önce: ışık katmanı ayrı)
    try:
        for yuz in yuzler(img_tam, str(modeller / "yuz_noktalari.task"), str(modeller / "poz.task")):
            print(f"  yüz: genişlik {yuz['genislik']:.0f}px yaw {yuz['yaw']:.0f} pitch {yuz['pitch']:.0f} roll {yuz['roll']:.0f}")
            if yuz["genislik"] * olcek < 18:
                continue
            sac = sac_olc(img_tam, yuz, str(modeller / "sac.tflite"))
            print("  saç:", {k: round(v) for k, v in sac.items()} if sac else "yok")
            sapka_tak(tuval, img, yuz, olcek, cizici_url, sapka_veri, sac)
            sayac["sapka"] += 1
    except Exception as e:
        print("şapka atlandı:", e)

    foto = np.asarray(tuval.convert("RGB")).astype(np.float32)
    if mod == "aksam":
        # Alacakaranlık: pozlama düşer, gölgeler maviye, ışıklar sıcak kalır (kasvetli siyah değil)
        L = foto.mean(-1, keepdims=True) / 255
        foto = foto * 0.62 * np.array([0.92, 0.97, 1.12], np.float32)     # RGB: hafif mavi alacakaranlık
        foto = foto * (0.85 + 0.15 * L)
        guc = 1.0
    else:
        guc = 0.55
    foto = I.uygula(foto, guc, kosegen)
    foto = kar_yagdir(foto, rnd, kosegen, 0.8 if mod == "gunduz" else 1.0)
    return Image.fromarray(np.clip(foto, 0, 255).astype(np.uint8)), sayac, gemi_var


if __name__ == "__main__":
    nesneler, modeller, url, veri, giris, onek = (Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3],
                                                 sys.argv[4], sys.argv[5], sys.argv[6])
    img = cv2.imread(giris)
    for mod in ("gunduz", "aksam"):
        sonuc, sayac, gemi_var = susle(img, nesneler, modeller, url, veri, mod)
        sonuc.save(f"{onek}_{mod}.jpg", quality=90)
    print(Path(giris).name, "gemi" if gemi_var else "gemi yok", sayac)
