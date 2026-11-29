import sys, time, json, numpy as np
from PIL import Image
sys.path.insert(0, sys.argv[1])
import birlestir6 as b6, yz_susle as yz
S = sys.argv[2]
ISTEM = ("Image 1 already has Christmas string lights with vintage Edison bulbs on a dark green cable and pine garlands. "
         "Make ONLY these existing decorations look photographically real, like image 2: real glass bulbs, natural glow, "
         "soft light on nearby surfaces, correct shadows, matching the photo's sharpness and grain. Keep every decoration "
         "exactly where it is; do not add, remove or move any decoration. Do not add people, snow or objects. "
         "Keep the camera framing, the scene, all text and colours exactly the same.")
sonuc = {}
def calis(ad, giris, cikis, tohum=7):
    t = time.time()
    try:
        yz.susle(giris, f"{S}/v9/referans_sapkasiz.png", cikis, tohum=tohum, istem=ISTEM)
        sonuc[ad] = f"tamam {time.time()-t:.0f} sn"; print(ad, sonuc[ad], flush=True); return True
    except Exception as e:
        sonuc[ad] = "HATA " + repr(e)[:160]; print(ad, sonuc[ad], flush=True); return False
if calis("ic_1", f"{S}/v8/4_ic_mekan_seffaf_gunduz.jpg", f"{S}/v9/ic_yz1.jpg"):
    calis("ic_2_ayni_tohum", f"{S}/v8/4_ic_mekan_seffaf_gunduz.jpg", f"{S}/v9/ic_yz2.jpg")
    calis("vapur_1", f"{S}/v8/3_vapur_yakin_seffaf_gunduz.jpg", f"{S}/v9/vapur_yz1.jpg")
    try:
        a = np.asarray(Image.open(f"{S}/v9/ic_yz1.jpg")).astype(float); c = np.asarray(Image.open(f"{S}/v9/ic_yz2.jpg")).astype(float)
        print("aynı tohum ortalama piksel farkı:", round(float(np.abs(a - c).mean()), 2))
    except Exception as e: print("karşılaştırma yok:", e)
