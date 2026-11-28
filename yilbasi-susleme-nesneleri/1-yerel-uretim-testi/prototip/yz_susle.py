"""Yapay zekâ ile süsleme, ama BİZİM nesnelerimizle (v7).

Kullanıcı isteği: saf yapay zekâ süslemesi doğal, ama model her seferinde kendi çelengini/ışığını uyduruyor;
uygulamanın kendi nesneleri (çelenk, ampul zinciri, şapka, hediye) aynen kullanılmalı ve sonuç her seferinde
baştan değişmemeli. Yöntem:
  - Qwen-Image-Edit-2511 çoklu görsel girişi: görsel 1 = fotoğraf, görsel 2 = nesne referans tablosu.
  - İstem: "yalnız görsel 2'deki nesneleri, aynı görünüşte kullan; başka süs ekleme".
  - Sabit tohum: aynı fotoğraf -> aynı sonuç. "Farklı dene" = başka tohum (isteğe bağlı).
Kullanım: python yz_susle.py <foto.jpg> <referans.png> <cikis.jpg> [tohum]
"""
import base64
import io
import json
import sys

from PIL import Image

ISTEM = (
    "Decorate image 1 for Christmas using ONLY the decorations shown in image 2, keeping their exact look: "
    "the pine garland with pine cones and red berries, and the string of vintage Edison bulbs on a dark green wire. "
    "Hang the garlands and bulb strings along real structures in image 1 such as railings, deck edges, window frames, "
    "door frames, beams, masts and rigging, with correct perspective and scale, naturally lit and casting light on "
    "nearby surfaces. Put the Santa hat from image 2 on people's heads if there are people. "
    "Do not add any other decorations, snow or objects. Do not change the photo itself: keep the camera framing, "
    "the scene, buildings, ships, people, all text and colours exactly the same.")


def _b64(yol, kenar=1024):
    im = Image.open(yol).convert("RGB")
    im.thumbnail((kenar, kenar))
    t = io.BytesIO()
    im.save(t, "JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(t.getvalue()).decode()


def susle(foto, referans, cikis, tohum=7, ek="Anything2Real", adim=4, istem=ISTEM):
    from gradio_client import Client
    c = Client("https://prithivmlmods-qwen-image-edit-2511-loras-fast.hf.space", verbose=False)
    r = c.predict(images_b64_json=json.dumps([_b64(foto), _b64(referans)]), prompt=istem, lora_adapter=ek,
                  seed=tohum, randomize_seed=False, guidance_scale=1.0, steps=adim, api_name="/edit_image")
    if not isinstance(r, dict) or not r.get("image"):
        raise RuntimeError(f"beklenmeyen yanıt: {str(r)[:300]}")
    Image.open(io.BytesIO(base64.b64decode(r["image"].split(",", 1)[-1]))).convert("RGB").save(cikis, quality=92)
    return r.get("seed")


if __name__ == "__main__":
    print(susle(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 7))
