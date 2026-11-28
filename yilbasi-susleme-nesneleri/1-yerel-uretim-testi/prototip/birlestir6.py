"""Yılbaşı süsleyici v6: derinlikli birleştirme (+ isteğe bağlı yapay zekâ uyumlaması).

v5 geri bildirimi: "doğallık yok; ışıklar ve kar fotoğrafın önündeki bir camdaymış gibi; saçma yerlere gelmiş,
gemiyi kapatmış". Nedenler ve v6'daki karşılıkları:
  1. Derinlik yoktu -> Depth Anything V2 Small (Apache 2.0) ile göreli derinlik. Ampul boyu, aralığı, kablo
     kalınlığı ve çelenk kalınlığı kenarın derinliğiyle ölçeklenir (uzak küçük ve sık).
  2. Önündeki nesne süsü kapatmıyordu -> bir ampulün yerindeki sahne, kenarın derinliğinden belirgin yakınsa
     ampul gizlenir (direk, halat, insan önden geçer).
  3. Işık çevreyi etkilemiyordu -> beyaz "ekran" halesi yerine renkli ışık sızması: yüzey kendi rengiyle
     aydınlanır (yüzey rengi x ışık rengi).
  4. Güneşli fotoğrafa kar yağıyordu -> kar yalnız akşam modunda; taneler 3B'de rastgele derinlikte, sahne
     yüzeyinden uzaktaysa (arkasında kalıyorsa) görünmez; yakındaki taneler büyük ve bulanık.
  5. Çelenk gemiyi kapatıyordu -> çelenk yalnız altı sade (pencere, yazı yok) kenarlara, ince, en çok 2.
Kullanım: python birlestir6.py <nesneler> <modeller> <cizici_url> <sapka.bin> <giris.jpg> <cikis_onek> [--uyumla]
"""
import json
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from birlestir5 import (RENKLI, SICAK, bolutle, celenk_dose, kenarlar, kucult, noktalar,  # noqa: E402
                        sac_olc, sapka_tak, uc_yumusat, yuzler)


def derinlik(img, model):
    """Göreli derinlik 0-1 (1 = en yakın), görüntü boyutunda."""
    import onnxruntime as ort
    s = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
    h, w = img.shape[:2]
    H = 518
    W = max(14, int(round(H * w / h / 14)) * 14)
    x = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    d = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
    d = cv2.resize(d, (w, h), interpolation=cv2.INTER_CUBIC)
    lo, hi = np.percentile(d, 2), np.percentile(d, 98)
    return np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1).astype(np.float32)


def ornekle(m, x, y):
    h, w = m.shape[:2]
    return m[min(h - 1, max(0, int(y))), min(w - 1, max(0, int(x)))]


class Isiklar6:
    def __init__(self, h, w, kosegen):
        self.kat = np.zeros((h, w, 3), np.float32)
        self.alfa = np.zeros((h, w), np.float32)
        self.hale = np.zeros((h, w, 3), np.float32)      # ampulün hemen çevresi (lens parıltısı, küçük)
        self.sizma = np.zeros((h, w, 3), np.float32)     # yüzeylere düşen ışık
        self.tel = np.zeros((h, w), np.float32)
        self.sizma_d = np.zeros((h, w), np.float32)      # sızmanın kaynağı olan ampullerin derinliği (ağırlıklı)
        self.sizma_w = np.zeros((h, w), np.float32)
        self.r0 = max(1.4, kosegen * 0.0019)

    def ampul(self, x, y, renk, olcek, parlaklik=1.0, derin=None):
        r = self.r0 * olcek
        c = (int(round(x)), int(round(y)))
        cekirdek = tuple(min(255.0, v * 0.6 + 255 * 0.4) for v in renk)
        cv2.circle(self.kat, c, max(1, int(math.ceil(r))), cekirdek, -1, cv2.LINE_AA)
        cv2.circle(self.alfa, c, max(1, int(math.ceil(r))), parlaklik, -1, cv2.LINE_AA)
        cv2.circle(self.hale, c, max(1, int(r * 1.8)), tuple(v * parlaklik for v in renk), -1, cv2.LINE_AA)
        cv2.circle(self.sizma, c, max(2, int(r * 6)), tuple(v * parlaklik / 255 for v in renk), -1, cv2.LINE_AA)
        if derin is not None:
            cv2.circle(self.sizma_d, c, max(2, int(r * 6)), float(derin), -1)
            cv2.circle(self.sizma_w, c, max(2, int(r * 6)), 1.0, -1)

    def kablo(self, pts, kalinlik):
        cv2.polylines(self.tel, [np.int32(np.round(pts))], False, 0.5, max(1, int(round(kalinlik))), cv2.LINE_AA)

    def uygula(self, foto, guc, sizma_guc, d=None):
        sonuc = foto.astype(np.float32)
        t = cv2.GaussianBlur(self.tel, (0, 0), 0.6)[..., None]
        sonuc = sonuc * (1 - t) + np.array([28, 36, 28], np.float32) * t
        # Işık sızması: yüzey kendi rengiyle aydınlanır (renk x ışık), beyaz pus yok
        sg = self.r0 * 4
        s = cv2.GaussianBlur(self.sizma, (0, 0), sg)
        if d is not None:
            # Işık yalnız ampulle aynı derinlikteki yüzeye düşer (arkadaki gökyüzü/deniz aydınlanmaz)
            ort_d = cv2.GaussianBlur(self.sizma_d, (0, 0), sg) / np.maximum(cv2.GaussianBlur(self.sizma_w, (0, 0), sg), 1e-4)
            s = s * np.exp(-((d - ort_d) / 0.07) ** 2)[..., None]
        sonuc = sonuc + sonuc * np.clip(s, 0, 1.5) * sizma_guc
        p = cv2.GaussianBlur(self.hale, (0, 0), self.r0 * 1.2) * guc
        sonuc = 255 - (255 - np.clip(sonuc, 0, 255)) * (255 - np.clip(p, 0, 255)) / 255
        a = np.clip(self.alfa, 0, 1)[..., None]
        sonuc = sonuc * (1 - a) + self.kat * a
        return np.clip(sonuc, 0, 255)


def kar_derinlikli(foto, d, rnd, kosegen, adet_carpani=1.0):
    """3B'de rastgele derinlikte taneler; sahne yüzeyinden daha uzaktaysa görünmez (nesnenin arkasında)."""
    h, w = foto.shape[:2]
    kar = np.zeros((h, w), np.float32)
    yakin = np.zeros((h, w), np.float32)
    n = int(w * h / 1500 * adet_carpani)
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        c = rnd.random() ** 3.0                        # çoğu tane uzakta (küçük), çok azı yakında
        if c + 0.03 < ornekle(d, x, y):
            continue                                   # tane sahne yüzeyinin arkasında
        r = kosegen * (0.0006 + 0.0028 * c ** 2)
        parlak = (0.35 + 0.45 * c) if c < 0.6 else 0.3   # yakın taneler odak dışı: büyük ama soluk
        hedef = yakin if c > 0.6 else kar
        uzama = 1.0 + 0.8 * c                          # düşüş hareketi: dikey uzama
        cv2.ellipse(hedef, (int(x), int(y)), (max(1, int(r)), max(1, int(r * uzama))), 0, 0, 360, parlak, -1, cv2.LINE_AA)
    kar = cv2.GaussianBlur(kar, (0, 0), 0.6)
    yakin = cv2.GaussianBlur(yakin, (0, 0), kosegen * 0.002)
    k = np.clip(kar + yakin, 0, 0.85)[..., None]
    return foto * (1 - k) + np.array([238, 242, 250], np.float32) * k


def kenarlar_hizli(img, en_az):
    """kenarlar() ile aynı iş, ama birleştirme adayları 2°'lik açı kovalarında aranır (±2 kova, 90 kova, uçlar
    dolanır): her parça tüm kenarlarla değil yalnız benzer açıdakilerle karşılaştırılır."""
    from collections import defaultdict
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    p = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(gri)[0]
    if p is None:
        return []
    p = p.reshape(-1, 4).astype(np.float64)
    u = np.hypot(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    p, u = p[u > en_az * 0.25], u[u > en_az * 0.25]
    p = p[np.argsort(-u)]
    kova = defaultdict(list)
    birlesik = []
    AB = math.radians(2)
    KOVA = 90
    for x1, y1, x2, y2 in p:
        a = math.atan2(y2 - y1, x2 - x1)
        if a < -math.pi / 2:
            a += math.pi
        elif a >= math.pi / 2:
            a -= math.pi
        ka = int(math.floor(a / AB)) % KOVA
        tamam = False
        for da in (-2, -1, 0, 1, 2):
            for dr in (0,):
                for i in kova.get((ka + da) % KOVA, ()):
                    b = birlesik[i]
                    bx1, by1, bx2, by2, ba = b
                    d = abs(a - ba)
                    if min(d, math.pi - d) > math.radians(3):
                        continue
                    vx, vy = math.cos(ba), math.sin(ba)
                    if max(abs((x - bx1) * vy - (y - by1) * vx) for x, y in ((x1, y1), (x2, y2))) > 3.0:
                        continue
                    # Kayıtlı kenar yönü açıya göre ters olabilir: izdüşüm aralığı sıralanır
                    t0 = sorted([0.0, (bx2 - bx1) * vx + (by2 - by1) * vy])
                    s0 = sorted([(x1 - bx1) * vx + (y1 - by1) * vy, (x2 - bx1) * vx + (y2 - by1) * vy])
                    if s0[0] > t0[1] + en_az * 0.6 or s0[1] < t0[0] - en_az * 0.6:
                        continue
                    lo, hi = min(t0[0], s0[0]), max(t0[1], s0[1])
                    b[0], b[1], b[2], b[3] = bx1 + lo * vx, by1 + lo * vy, bx1 + hi * vx, by1 + hi * vy
                    tamam = True
                    break
                if tamam:
                    break
            if tamam:
                break
        if not tamam:
            kova[ka].append(len(birlesik))
            birlesik.append([x1, y1, x2, y2, a])
    sonuc = []
    for x1, y1, x2, y2, a in birlesik:
        uu = math.hypot(x2 - x1, y2 - y1)
        if uu >= en_az:
            if x1 > x2:
                x1, y1, x2, y2 = x2, y2, x1, y1
            sonuc.append((x1, y1, x2, y2, uu, abs(math.degrees(a))))
    return sorted(sonuc, key=lambda c: -c[4])


def sade_mi(gri, x1, y1, x2, y2, kalinlik, esik=0.06):
    """Çelengin örteceği bant sade mi (pencere, yazı gibi ayrıntı yok)."""
    maske = np.zeros_like(gri)
    cv2.line(maske, (int(x1), int(y1)), (int(x2), int(y2)), 255, max(2, int(kalinlik)))
    kenar = cv2.Canny(gri, 60, 160)
    alan = maske > 0
    return alan.sum() > 0 and (kenar[alan] > 0).mean() < esik


def susle(img_tam, nesneler, modeller, cizici_url, sapka_veri, mod="gunduz", tohum=7):
    rnd = random.Random(tohum)
    img = kucult(img_tam)
    olcek = img.shape[1] / img_tam.shape[1]
    h, w = img.shape[:2]
    kosegen = math.hypot(h, w)
    gri = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    d = derinlik(img, str(modeller / "derinlik.onnx"))

    gemi, insan = bolutle(img, str(modeller / "bolut.tflite"))
    n, et, st, _ = cv2.connectedComponentsWithStats((gemi > 0).astype(np.uint8), 8)
    if n > 1:
        gemi = ((et == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))) * 255).astype(np.uint8)
    gemi_var = gemi.mean() / 255 > 0.02
    if gemi_var:
        izin = cv2.dilate(gemi, np.ones((int(kosegen * 0.02),) * 2, np.uint8))
        ys, xs = np.nonzero(gemi)
        su, ust = int(np.percentile(ys, 96) - kosegen * 0.012), int(np.percentile(ys, 2))
        kol = np.zeros(w, bool)
        kol[int(np.percentile(xs, 1)):int(np.percentile(xs, 99)) + 1] = True
        izin[:ust, :] = 0
        izin[:ust][:, kol] = 255
        izin[su:] = 0
        govde = cv2.dilate(gemi, np.ones((int(kosegen * 0.012),) * 2, np.uint8))
        govde[su:] = 0
    else:
        izin = np.full((h, w), 255, np.uint8)
    izin[int(h * 0.93):] = 0
    izin[cv2.dilate(insan, np.ones((21, 21), np.uint8)) > 0] = 0
    if not gemi_var:
        govde = izin
    dolu = np.zeros((h, w), np.uint8)

    def uygun(pts, maske, oran=0.75):
        a = sum(ornekle(maske, x, y) > 0 for x, y in pts) / len(pts)
        b = sum(ornekle(dolu, x, y) > 0 for x, y in pts) / len(pts)
        return a >= oran and b <= 0.25

    I = Isiklar6(h, w, kosegen)
    tuval = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).convert("RGBA")
    celenk = uc_yumusat(Image.open(nesneler / "seffaf/06_cam_celengi.png").convert("RGBA"))
    adim0 = kosegen * 0.0105
    sayac = dict(yatay=0, capraz=0, sarmal=0, celenk=0, gizlenen=0, sapka=0)

    def zincir(pts, renkler, d_kenar, olc):
        I.kablo(pts, max(1, olc * 1.1))
        for i, (x, y) in enumerate(pts):
            if ornekle(d, x, y) - d_kenar > 0.08:     # önünde daha yakın bir şey var: gizle
                sayac["gizlenen"] += 1
                continue
            I.ampul(x, y + I.r0 * olc * 0.8, renkler[i % len(renkler)], olc, rnd.uniform(0.8, 1.0), derin=d_kenar)

    for x1, y1, x2, y2, u, aci in kenarlar_hizli(img, kosegen * 0.04):
        ham = noktalar(x1, y1, x2, y2, adim0 * 0.5)
        if not uygun(ham, izin):
            continue
        d_kenar = float(np.median([ornekle(d, x, y) for x, y in ham]))
        olc = 0.45 + 1.3 * d_kenar                    # uzak: küçük ve sık, yakın: büyük ve seyrek
        adim = adim0 * olc
        if aci < 15 and sayac["yatay"] < 36:
            if not uygun(ham, govde):
                continue
            kal = kosegen * 0.016 * olc
            if (u > kosegen * 0.14 and sayac["celenk"] < 2
                    and sade_mi(gri, x1, y1 - kal * 0.3, x2, y2 - kal * 0.3, kal)):
                celenk_dose(tuval, celenk, x1, y1 - kal * 0.3, x2, y2 - kal * 0.3, kal, rnd)
                sayac["celenk"] += 1
            zincir(noktalar(x1, y1, x2, y2, adim, sarkma=min(u * 0.04, kosegen * 0.01 * olc)), [SICAK], d_kenar, olc)
            sayac["yatay"] += 1
        elif aci < 80 and u > kosegen * 0.06 and sayac["capraz"] < 24:
            zincir(noktalar(x1, y1, x2, y2, adim * 1.1), RENKLI[rnd.randrange(5):] + RENKLI, d_kenar, olc)
            sayac["capraz"] += 1
        elif aci >= 80 and u > kosegen * 0.10 and sayac["sarmal"] < 6:
            gen = kosegen * 0.014 * olc
            uu = math.hypot(x2 - x1, y2 - y1)
            ux, uy = (x2 - x1) / uu, (y2 - y1) / uu
            tur = uu / (gen * 3.2)
            k = int(uu / (adim * 0.5))
            on = []
            for i in range(k + 1):
                t = i / k
                faz = t * tur * 2 * math.pi
                x = x1 + ux * uu * t - uy * gen * math.sin(faz)
                y = y1 + uy * uu * t + ux * gen * math.sin(faz) + gen * 0.25 * math.cos(faz)
                onde = math.cos(faz) > 0
                renk = [SICAK, (255, 90, 70), SICAK, (110, 230, 120)][i % 4]
                if onde:
                    I.ampul(x, y, renk, olc, rnd.uniform(0.85, 1), derin=d_kenar)
                    on.append((x, y))
                else:
                    I.ampul(x, y, renk, olc * 0.8, 0.3)
                    if len(on) > 1:
                        I.kablo(on, max(1, olc))
                    on = []
            if len(on) > 1:
                I.kablo(on, max(1, olc))
            sayac["sarmal"] += 1
        else:
            continue
        cv2.polylines(dolu, [np.int32(ham)], False, 255, int(adim * 1.6))

    try:
        for yuz in yuzler(img_tam, str(modeller / "yuz_noktalari.task"), str(modeller / "poz.task")):
            if yuz["genislik"] * olcek < 18:
                continue
            sac = sac_olc(img_tam, yuz, str(modeller / "sac.tflite"))
            sapka_tak(tuval, img, yuz, olcek, cizici_url, sapka_veri, sac)
            sayac["sapka"] += 1
    except Exception as e:
        print("şapka atlandı:", e)

    foto = np.asarray(tuval.convert("RGB")).astype(np.float32)
    if mod == "aksam":
        foto = foto * 0.62 * np.array([0.92, 0.97, 1.12], np.float32)
        foto = I.uygula(foto, guc=0.9, sizma_guc=0.7, d=d)
        foto = kar_derinlikli(foto, d, rnd, kosegen)
    else:
        foto = I.uygula(foto, guc=0.45, sizma_guc=0.1, d=d)   # gündüz ışığı zayıf parlar; kar yok (güneşte yağmaz)
    return Image.fromarray(np.clip(foto, 0, 255).astype(np.uint8)), sayac, gemi_var


UYUMLAMA_ISTEMI = (
    "Make the Christmas string lights, pine garlands and snow in this photo look like they were really there "
    "when the photo was taken: realistic bulbs with natural glow and light reflections on nearby surfaces, "
    "correct size and perspective, matching the photo's lighting, colour and grain. Do not move, add or remove "
    "any decoration or object. Keep the scene, composition, people, ship, buildings, text and colours exactly the same.")


def uyumla(giris, cikis, tohum=7, adim=12, kenar=768):
    """Qwen-Image-Edit-2511 (Apache 2.0) Space'i ile hafif yeniden işleme. Hesap anahtarı ağ katmanında."""
    import shutil
    from gradio_client import Client, handle_file
    im = Image.open(giris)
    o = kenar / max(im.size)
    W, H = (int(im.width * o) // 16 * 16, int(im.height * o) // 16 * 16)
    c = Client("https://qwen-qwen-image-edit-2511.hf.space", verbose=False)
    r = c.predict(images=[{"image": handle_file(str(giris)), "caption": None}], prompt=UYUMLAMA_ISTEMI, seed=tohum,
                  randomize_seed=False, true_guidance_scale=4.0, num_inference_steps=adim, height=H, width=W,
                  rewrite_prompt=False, api_name="/infer")
    sonuc = r[0] if isinstance(r, (list, tuple)) else r
    if isinstance(sonuc, list):
        sonuc = sonuc[0]
    if isinstance(sonuc, dict):
        sonuc = sonuc.get("image") or sonuc.get("path") or sonuc.get("value")
        if isinstance(sonuc, dict):
            sonuc = sonuc.get("path")
    Image.open(sonuc).convert("RGB").save(cikis, quality=92)


HIZLI_ISTEM = ("Change the picture to realistic photograph. Make the Christmas string lights, pine garlands and snow look "
               "real and naturally lit, as if photographed on location. Keep every object, its position, the composition, "
               "text and colours exactly the same; do not add or remove anything.")


def uyumla_hizli(giris, cikis, tohum=7, ek="Anything2Real", adim=4, istem=HIZLI_ISTEM):
    """Qwen-Image-Edit-2511 + Lightning, Space prithivMLmods/Qwen-Image-Edit-2511-LoRAs-Fast (ücretsiz GPU sınırına sığar).
    Ek (LoRA) Anything2Real: yapay görünen öğeleri gerçek fotoğrafa çevirir."""
    import base64
    import io
    from gradio_client import Client
    im = Image.open(giris).convert("RGB")
    tampon = io.BytesIO()
    im.save(tampon, "JPEG", quality=92)
    veri = "data:image/jpeg;base64," + base64.b64encode(tampon.getvalue()).decode()
    c = Client("https://prithivmlmods-qwen-image-edit-2511-loras-fast.hf.space", verbose=False)
    r = c.predict(images_b64_json=json.dumps([veri]), prompt=istem, lora_adapter=ek, seed=tohum,
                  randomize_seed=False, guidance_scale=1.0, steps=adim, api_name="/edit_image")
    if not isinstance(r, dict) or not r.get("image"):
        raise RuntimeError(f"beklenmeyen yanıt: {str(r)[:300]}")
    b = r["image"].split(",", 1)[-1]
    Image.open(io.BytesIO(base64.b64decode(b))).convert("RGB").save(cikis, quality=92)


def hizala_yz(o, y):
    """Yapay zekâ çıktısı kadrajı hafif kaydırıp büyütebiliyor: ECC ile benzeşim (afin) dönüşümü bulup orijinale oturt."""
    k = 640 / max(o.shape[:2])
    go = cv2.cvtColor(cv2.resize(o.astype(np.uint8), None, fx=k, fy=k), cv2.COLOR_RGB2GRAY).astype(np.float32)
    gy = cv2.cvtColor(cv2.resize(y.astype(np.uint8), None, fx=k, fy=k), cv2.COLOR_RGB2GRAY).astype(np.float32)
    go, gy = cv2.GaussianBlur(go, (0, 0), 2), cv2.GaussianBlur(gy, (0, 0), 2)
    M = np.eye(2, 3, dtype=np.float32)
    try:
        kalite, M = cv2.findTransformECC(go, gy, M, cv2.MOTION_AFFINE,
                                    (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
    except cv2.error as e:
        print("  hizalama başarısız:", str(e)[:80])
        return None
    olc = (M[0, 0], M[1, 1])
    # Güvenlik: benzerlik düşükse ya da kadraj belirgin değişmişse yapay zekâ sonucu kullanılmaz
    if kalite < 0.8 or abs(olc[0] - olc[1]) > 0.04 or not 0.85 < olc[0] < 1.18:
        print("  hizalama güvensiz (benzerlik %.2f, ölçek %.3f/%.3f): yapay zekâ sonucu atlandı" % (kalite, *olc))
        return None
    M[:, 2] /= k
    print("  hizalama: ölçek %.3f/%.3f kayma %.1f,%.1f px" % (M[0, 0], M[1, 1], M[0, 2], M[1, 2]))
    return cv2.warpAffine(y, M, (o.shape[1], o.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_REFLECT)


def maskeli_birlestir(orijinal, gunduz, hedef, yz, cikis, kosegen_oran=0.02):
    """Yapay zekâ sonucunu yalnız süs bölgesinde kullan; geri kalan hedef (bizim birleştirme) kalır.
    Süs bölgesi = gündüz birleştirmesinin orijinalden farklı olduğu yerler, genişletilip yumuşatılır.
    Böylece yazılar, gemi adı ve süssüz alanlar bozulmaz; modelin kendi uydurduğu ek süsler dışarıda kalır."""
    o = np.asarray(Image.open(orijinal).convert("RGB")).astype(np.float32)
    g = np.asarray(Image.open(gunduz).convert("RGB").resize((o.shape[1], o.shape[0]))).astype(np.float32)
    h_ = np.asarray(Image.open(hedef).convert("RGB").resize((o.shape[1], o.shape[0]))).astype(np.float32)
    y = np.asarray(Image.open(yz).convert("RGB").resize((o.shape[1], o.shape[0]), Image.LANCZOS)).astype(np.float32)
    y = hizala_yz(o, y)
    if y is None:
        Image.open(hedef).convert("RGB").save(cikis, quality=92)
        return False
    kos = math.hypot(*o.shape[:2])
    fark = (np.abs(g - o).max(-1) > 18).astype(np.uint8)
    fark = cv2.dilate(fark, np.ones((int(kos * kosegen_oran),) * 2, np.uint8))
    m = cv2.GaussianBlur(fark.astype(np.float32), (0, 0), kos * kosegen_oran * 0.5)[..., None]
    Image.fromarray(np.clip(h_ * (1 - m) + y * m, 0, 255).astype(np.uint8)).save(cikis, quality=92)
    return True


if __name__ == "__main__":
    nesneler, modeller, url, veri, giris, onek = (Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3],
                                                 sys.argv[4], sys.argv[5], sys.argv[6])
    img = cv2.imread(giris)
    for mod in ("gunduz", "aksam"):
        sonuc, sayac, gemi_var = susle(img, nesneler, modeller, url, veri, mod)
        sonuc.save(f"{onek}_{mod}.jpg", quality=92)
        print(Path(giris).name, mod, "gemi" if gemi_var else "gemi yok", sayac)
        if "--uyumla" in sys.argv:
            try:
                uyumla_hizli(f"{onek}_{mod}.jpg", f"{onek}_{mod}_uyumlu.jpg")
                print("  uyumlandı")
            except Exception as e:
                print("  uyumlama hatası:", str(e)[:300])
