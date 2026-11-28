"""Derinlik modelini telefonda çalışan QDQ int8 biçimine çevirir (statik nicemleme, kalibrasyon fotoğraflarıyla)."""
import sys, glob
import numpy as np, cv2, onnxruntime as ort
from onnxruntime.quantization import quantize_static, CalibrationDataReader, QuantFormat, QuantType
from onnxruntime.quantization.shape_inference import quant_pre_process
giris, cikis, fotolar = sys.argv[1], sys.argv[2], sys.argv[3:]
H, W = 364, 280
def hazirla(yol):
    img = cv2.imread(yol)
    x = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
    return (((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None]).astype(np.float32)
class Okuyucu(CalibrationDataReader):
    def __init__(self): self.it = iter([{"pixel_values": hazirla(f)} for f in fotolar])
    def get_next(self): return next(self.it, None)
quant_pre_process(giris, cikis + ".on.onnx", skip_symbolic_shape=True)
quantize_static(cikis + ".on.onnx", cikis, Okuyucu(), quant_format=QuantFormat.QDQ, per_channel=True,
                activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8,
                op_types_to_quantize=["Conv", "MatMul", "ConvTranspose"])
print("tamam")
