"""Zero123++ çıktısı: düz gri (127) zemin -> şeffaf. Zemine renk uzaklığı + doygunluk; yumuşak kenar."""
import sys
import numpy as np
from PIL import Image
for yol in sys.argv[1:]:
    a = np.asarray(Image.open(yol).convert("RGB")).astype(np.float32)
    zemin = np.median(np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)]), axis=0)
    uz = np.linalg.norm(a - zemin, axis=2)
    alfa = np.clip((uz - 12) / 25, 0, 1)
    Image.fromarray(np.dstack([a, alfa * 255]).astype(np.uint8), "RGBA").save(yol.replace(".png", "_seffaf.png"))
    print(yol.split("/")[-1], f"doluluk %{alfa.mean()*100:.0f}")
