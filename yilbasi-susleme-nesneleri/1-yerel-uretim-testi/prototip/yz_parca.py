"""Yapay zekâya bütün fotoğraf yerine yalnız süslenecek parçayı verir (v8 fikri).
Neden: bütün fotoğrafta model süsü nereye koyacağına kendi karar veriyor (vapurda çelengi denizin ortasına koydu).
Parça kırpılınca: (1) dışarıya bir şey koyamaz, (2) parça modelin 768-1024 px çözünürlüğünde işlenir -> keskin.
Sonuç, kenarları yumuşatılarak ve ECC ile hizalanarak yerine konur; parça dışındaki fotoğraf hiç değişmez.
"""
import base64
import io
import json
import sys

import cv2
import numpy as np
from PIL import Image


def parca_susle(foto, kutu, istem, cikis, tohum=7, ek="Anything2Real", adim=4, pay=0.06):
    from gradio_client import Client
    im = Image.open(foto).convert("RGB")
    x0, y0, x1, y1 = kutu
    parca = im.crop(kutu)
    t = io.BytesIO()
    parca.save(t, "JPEG", quality=95)
    veri = "data:image/jpeg;base64," + base64.b64encode(t.getvalue()).decode()
    c = Client("https://prithivmlmods-qwen-image-edit-2511-loras-fast.hf.space", verbose=False)
    r = c.predict(images_b64_json=json.dumps([veri]), prompt=istem, lora_adapter=ek, seed=tohum,
                  randomize_seed=False, guidance_scale=1.0, steps=adim, api_name="/edit_image")
    yeni = Image.open(io.BytesIO(base64.b64decode(r["image"].split(",", 1)[-1]))).convert("RGB")
    yeni.save(cikis.replace(".jpg", "_ham_parca.jpg"), quality=95)
    yeni = np.asarray(yeni.resize(parca.size, Image.LANCZOS)).astype(np.float32)
    eski = np.asarray(parca).astype(np.float32)
    # Hizalama (model kadrajı hafif kaydırabilir)
    go = cv2.GaussianBlur(cv2.cvtColor(eski.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 2)
    gy = cv2.GaussianBlur(cv2.cvtColor(yeni.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 2)
    M = np.eye(2, 3, dtype=np.float32)
    try:
        k, M = cv2.findTransformECC(go, gy, M, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
        yeni = cv2.warpAffine(yeni, M, (parca.width, parca.height), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
        print(f"  hizalama benzerlik {k:.2f}, ölçek {M[0,0]:.3f}/{M[1,1]:.3f}")
    except cv2.error:
        print("  hizalama yapılamadı")
    # Kenarları yumuşak geçiş
    h, w = eski.shape[:2]
    p = int(min(h, w) * pay)
    m = np.ones((h, w), np.float32)
    rampa = np.linspace(0, 1, p)
    m[:p] *= rampa[:, None]; m[-p:] *= rampa[::-1, None]; m[:, :p] *= rampa[None, :]; m[:, -p:] *= rampa[None, ::-1]
    karisik = eski * (1 - m[..., None]) + yeni * m[..., None]
    sonuc = np.asarray(im).astype(np.float32).copy()
    sonuc[y0:y1, x0:x1] = karisik
    Image.fromarray(np.clip(sonuc, 0, 255).astype(np.uint8)).save(cikis, quality=92)
