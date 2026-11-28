"""Ham nesnelerin arka planını silip şeffaf PNG üretir ve kontrol için önizleme tablosu çizer.

Kullanım: python arka_plan_sil.py <ham_klasoru> <seffaf_klasoru> <onizleme.png>

Yöntemler:
  - beyaz/siyah zemin -> rembg BiRefNet (birefnet-general). İlk denemedeki isnet-general-use beyaz kürkü
    (şapka ponponu) ve çelengi yarı saydam bıraktı; BiRefNet ikisini de temiz kesti (bkz. README T15-T16).
    BiRefNet ~4 GB bellek kullanır; taşmayı önlemek için her nesne ayrı süreçte kesilir.
  - lacivert zemin (kar) -> renk anahtarı: zemin rengine uzaklıktan saydamlık; alttaki pervaz kırpılır
  - ampul ayrıca ham hâliyle ekran karışımıyla da eklenebilir (siyah kendiliğinden kaybolur)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

YONTEM = {
    "01_ampul": "rembg",
    "02_sus_topu": "rembg",
    "03_hediye": "rembg",
    "04_sapka_on": "rembg",
    "05_sapka_capraz": "rembg",
    "06_cam_celengi": "rembg",
    "07_kar_seridi": "lacivert",
    "08_sapka_yan": "rembg",
    "09_sapka_yan_v2": "rembg",
    "10_sapka_45_v2": "rembg",
}


def _birefnet_isci(yol, kuyruk):
    from rembg import new_session, remove
    kuyruk.put(remove(Image.open(yol).convert("RGB"), session=new_session("birefnet-general")))


def rembg_kes(yol):
    """BiRefNet ile keser; modeli ayrı süreçte yükler, süreç bitince bellek tamamen boşalır."""
    import multiprocessing as mp
    ctx = mp.get_context("spawn")
    kuyruk = ctx.Queue()
    p = ctx.Process(target=_birefnet_isci, args=(str(yol), kuyruk))
    p.start()
    sonuc = kuyruk.get()
    p.join()
    return sonuc


def lacivert_kes(img):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    h = a.shape[0]
    # Zemin rengi: üst kenar şeridinin ortancası
    zemin = np.median(a[: h // 10].reshape(-1, 3), axis=0)
    uzaklik = np.linalg.norm(a - zemin, axis=2)
    alfa = np.clip((uzaklik - 25) / 60, 0, 1)
    # Alttaki ince metal pervaz: koyu ve gri (kar açık ve beyazımsı). Parlaklığı düşük, doygunluğu az
    # pikseller silinir; karın mavi gölgeleri parlak olduğu için korunur.
    parlak = a.mean(axis=2)
    doygunluk = a.max(axis=2) - a.min(axis=2)
    pervaz = (parlak < 150) & (doygunluk < 45)
    alfa[pervaz] = 0
    rgba = np.dstack([a, alfa * 255]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def kirp(img, pay=6):
    kutu = img.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if not kutu:
        return img
    x0, y0, x1, y1 = kutu
    return img.crop((max(0, x0 - pay), max(0, y0 - pay), min(img.width, x1 + pay), min(img.height, y1 + pay)))


def dama(w, h, k=16):
    d = Image.new("RGB", (w, h), (205, 205, 205))
    c = ImageDraw.Draw(d)
    for y in range(0, h, k):
        for x in range((y // k) % 2 * k, w, 2 * k):
            c.rectangle([x, y, x + k - 1, y + k - 1], fill=(150, 150, 150))
    return d


def main():
    ham, seffaf, onizleme = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    seffaf.mkdir(parents=True, exist_ok=True)
    hucreler = []
    for ad, yontem in YONTEM.items():
        kaynak = ham / f"{ad}.png"
        if not kaynak.exists():
            continue
        img = Image.open(kaynak).convert("RGB")
        kesik = lacivert_kes(img) if yontem == "lacivert" else rembg_kes(kaynak)
        kesik = kirp(kesik)
        kesik.save(seffaf / f"{ad}.png")
        hucreler.append((ad, kesik))
        print(ad, kesik.size)
    # Önizleme: her nesne dama ve koyu zeminde (kenar artıkları iki zeminde de görünür)
    H = 220
    satirlar = []
    for ad, k in hucreler:
        o = H / k.height
        k2 = k.resize((max(1, int(k.width * o)), H))
        w = max(k2.width, 220)
        acik, koyu = dama(w, H), Image.new("RGB", (w, H), (40, 44, 52))
        for z in (acik, koyu):
            z.paste(k2, ((w - k2.width) // 2, 0), k2)
        satir = Image.new("RGB", (w * 2 + 10, H), (255, 255, 255))
        satir.paste(acik, (0, 0))
        satir.paste(koyu, (w + 10, 0))
        satirlar.append(satir)
    W = max(s.width for s in satirlar)
    tablo = Image.new("RGB", (W, sum(s.height + 10 for s in satirlar)), (255, 255, 255))
    y = 0
    for s in satirlar:
        tablo.paste(s, (0, y))
        y += s.height + 10
    tablo.save(onizleme)


if __name__ == "__main__":
    main()
