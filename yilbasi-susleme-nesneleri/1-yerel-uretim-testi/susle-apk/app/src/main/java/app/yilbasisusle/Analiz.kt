package app.yilbasisusle

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.content.Context
import android.graphics.Bitmap
import com.google.mediapipe.framework.image.BitmapImageBuilder
import com.google.mediapipe.framework.image.ByteBufferExtractor
import com.google.mediapipe.tasks.core.BaseOptions
import com.google.mediapipe.tasks.core.Delegate
import com.google.mediapipe.tasks.vision.core.RunningMode
import com.google.mediapipe.tasks.vision.facelandmarker.FaceLandmarker
import com.google.mediapipe.tasks.vision.imagesegmenter.ImageSegmenter
import com.google.mediapipe.tasks.vision.imagesegmenter.ImageSegmenterResult
import org.opencv.android.Utils
import org.opencv.core.CvType
import org.opencv.core.Mat
import org.opencv.core.Size
import org.opencv.imgproc.Imgproc
import java.nio.FloatBuffer
import kotlin.math.asin
import kotlin.math.atan2
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.roundToInt

/** Yüz: alın üstü (x, y), yüz genişliği ve yüksekliği, dönüş (yaw, + = burun görüntünün sağına), yatma (roll). */
data class Yuz(val alinX: Float, val alinY: Float, val genislik: Float, val yukseklik: Float, val yaw: Float, val roll: Float)

/** Bir fotoğrafın bütün analiz sonuçları (süsleme bunlardan tekrar tekrar, hızlıca kurulur). */
class AnalizSonucu(
    val w: Int, val h: Int,
    val derinlik: FloatArray,     // 0-1, 1 = en yakın
    val kategori: ByteArray,      // DeepLab sınıfları (4 = gemi, 15 = insan)
    val yuzler: List<Yuz>,
    val kenarlar: List<Kenar>,
    val gri: Mat,                 // CV_8U, çelenk için sadelik denetimi
    val sureler: String,
) {
    fun d(x: Float, y: Float): Float {
        val xi = x.toInt().coerceIn(0, w - 1); val yi = y.toInt().coerceIn(0, h - 1)
        return derinlik[yi * w + xi]
    }
}

class Analiz(private val ctx: Context) {
    private val env = OrtEnvironment.getEnvironment()
    private val derinlikOturum: OrtSession by lazy {
        env.createSession(ctx.assets.open("derinlik.onnx").use { it.readBytes() },
            OrtSession.SessionOptions().apply { setIntraOpNumThreads(4) })
    }
    private var zaman = 0L
    private val bolutleyici: ImageSegmenter by lazy { bolutleyiciKur(true) }
    private var bolutCpu: ImageSegmenter? = null
    private val yuzBulucu: FaceLandmarker by lazy {
        FaceLandmarker.createFromOptions(ctx, FaceLandmarker.FaceLandmarkerOptions.builder()
            .setBaseOptions(BaseOptions.builder().setModelAssetPath("yuz_noktalari.task").setDelegate(Delegate.CPU).build())
            .setRunningMode(RunningMode.IMAGE).setNumFaces(6).setMinFaceDetectionConfidence(0.4f).build())
    }

    private fun bolutleyiciKur(gpu: Boolean): ImageSegmenter = ImageSegmenter.createFromOptions(ctx,
        ImageSegmenter.ImageSegmenterOptions.builder()
            .setBaseOptions(BaseOptions.builder().setModelAssetPath("bolut.tflite")
                .setDelegate(if (gpu) Delegate.GPU else Delegate.CPU).build())
            .setRunningMode(if (gpu) RunningMode.VIDEO else RunningMode.IMAGE)
            .setOutputCategoryMask(true).setOutputConfidenceMasks(false).build())

    fun analizEt(bmp: Bitmap): AnalizSonucu {
        val w = bmp.width; val h = bmp.height
        val t0 = System.currentTimeMillis()
        val d = derinlik(bmp)
        val t1 = System.currentTimeMillis()
        val k = bolutle(bmp)
        val t2 = System.currentTimeMillis()
        val yz = yuzler(bmp)
        val t3 = System.currentTimeMillis()
        val rgba = Mat(); Utils.bitmapToMat(bmp, rgba)
        val gri = Mat(); Imgproc.cvtColor(rgba, gri, Imgproc.COLOR_RGBA2GRAY)
        val lsd = Imgproc.createLineSegmentDetector(Imgproc.LSD_REFINE_STD)
        val cizgi = Mat(); lsd.detect(gri, cizgi)
        val parcalar = ArrayList<FloatArray>(cizgi.rows())
        val v = FloatArray(4)
        for (i in 0 until cizgi.rows()) { cizgi.get(i, 0, v); parcalar.add(v.clone()) }
        val kos = hypot(w.toFloat(), h.toFloat())
        val kenarlar = Geometri.kenarlariBirlestir(parcalar, kos * 0.06f)
        val t4 = System.currentTimeMillis()
        return AnalizSonucu(w, h, d, k, yz, kenarlar, gri,
            "derinlik ${t1 - t0} · bölütleme ($bolutYolu) ${t2 - t1} · yüz ${t3 - t2} · kenar ${t4 - t3} ms")
    }

    private fun derinlik(bmp: Bitmap): FloatArray {
        val w = bmp.width; val h = bmp.height
        val H = 364
        val W = max(14, ((H.toFloat() * w / h) / 14).roundToInt() * 14)
        val r = Bitmap.createScaledBitmap(bmp, W, H, true)
        val px = IntArray(W * H).also { r.getPixels(it, 0, W, 0, 0, W, H) }
        val buf = FloatBuffer.allocate(3 * W * H)
        val ort = floatArrayOf(0.485f, 0.456f, 0.406f); val std = floatArrayOf(0.229f, 0.224f, 0.225f)
        for (c in 0 until 3) for (i in 0 until W * H) buf.put((((px[i] shr (16 - 8 * c)) and 0xFF) / 255f - ort[c]) / std[c])
        buf.rewind()
        val girdi = OnnxTensor.createTensor(env, buf, longArrayOf(1, 3, H.toLong(), W.toLong()))
        val cikti = derinlikOturum.run(mapOf("pixel_values" to girdi))
        @Suppress("UNCHECKED_CAST")
        val dizi = (cikti[0].value as Array<Array<FloatArray>>)[0]
        girdi.close(); cikti.close()
        val oh = dizi.size; val ow = dizi[0].size
        val kucuk = Mat(oh, ow, CvType.CV_32F)
        for (y in 0 until oh) kucuk.put(y, 0, dizi[y])
        val buyuk = Mat(); Imgproc.resize(kucuk, buyuk, Size(w.toDouble(), h.toDouble()), 0.0, 0.0, Imgproc.INTER_CUBIC)
        val sonuc = FloatArray(w * h); buyuk.get(0, 0, sonuc)
        // %2-%98 aralığına normalle
        val ornek = FloatArray(4096) { sonuc[(it.toLong() * sonuc.size / 4096).toInt()] }.sorted()
        val lo = ornek[(ornek.size * 0.02).toInt()]; val hi = ornek[(ornek.size * 0.98).toInt()]
        val ara = max(hi - lo, 1e-6f)
        for (i in sonuc.indices) sonuc[i] = ((sonuc[i] - lo) / ara).coerceIn(0f, 1f)
        return sonuc
    }

    /** Hangi bölütleme yolunun çalıştığı (durum satırında gösterilir). */
    var bolutYolu = "?"
        private set
    private var bolutCpuVideo: ImageSegmenter? = null

    /**
     * MediaPipe, grafik sonuç üretmezse hata fırlatmadan null döndürüyor (telefonda GPU-VIDEO yolunda görüldü).
     * Sırayla denenir: GPU-VIDEO -> CPU-IMAGE (Python prototipinin yolu) -> CPU-VIDEO -> bölütlemesiz.
     * Çalışmayan yol bir daha denenmez.
     */
    private fun bolutle(bmp: Bitmap): ByteArray {
        val mp = BitmapImageBuilder(bmp).build()
        val yollar = listOf<Pair<String, () -> ImageSegmenterResult?>>(
            "GPU" to { zaman += 33; bolutleyici.segmentForVideo(mp, zaman) },
            "CPU" to { (bolutCpu ?: bolutleyiciKur(false).also { bolutCpu = it }).segment(mp) },
            "CPU-video" to {
                zaman += 33
                (bolutCpuVideo ?: ImageSegmenter.createFromOptions(ctx, ImageSegmenter.ImageSegmenterOptions.builder()
                    .setBaseOptions(BaseOptions.builder().setModelAssetPath("bolut.tflite").setDelegate(Delegate.CPU).build())
                    .setRunningMode(RunningMode.VIDEO).setOutputCategoryMask(true).setOutputConfidenceMasks(false).build())
                    .also { bolutCpuVideo = it }).segmentForVideo(mp, zaman)
            },
        )
        for ((ad, calis) in yollar) {
            if (ad in bozukYollar) continue
            val maske = try { calis()?.categoryMask()?.orElse(null) } catch (e: Throwable) { null }
            if (maske == null) { bozukYollar.add(ad); continue }
            bolutYolu = ad
            val bb = ByteBufferExtractor.extract(maske)
            val mw = maske.width; val mh = maske.height
            val ham = ByteArray(mw * mh); bb.rewind(); bb.get(ham)
            if (mw == bmp.width && mh == bmp.height) return ham
            val m = Mat(mh, mw, CvType.CV_8U); m.put(0, 0, ham)
            val r = Mat(); Imgproc.resize(m, r, Size(bmp.width.toDouble(), bmp.height.toDouble()), 0.0, 0.0, Imgproc.INTER_NEAREST)
            return ByteArray(bmp.width * bmp.height).also { r.get(0, 0, it); m.release(); r.release() }
        }
        bolutYolu = "yok"
        return ByteArray(bmp.width * bmp.height)   // hepsi arka plan: gemi/insan ayrımı olmadan süsler
    }
    private val bozukYollar = HashSet<String>()

    private fun yuzler(bmp: Bitmap): List<Yuz> {
        val w = bmp.width.toFloat(); val h = bmp.height.toFloat()
        // MediaPipe sonuç üretmezse null dönebilir: yüz yokmuş gibi devam
        val s = try { yuzBulucu.detect(BitmapImageBuilder(bmp).build()) } catch (e: Throwable) { null } ?: return emptyList()
        return s.faceLandmarks().map { lm ->
            fun x(i: Int) = lm[i].x() * w
            fun y(i: Int) = lm[i].y() * h
            val genislik = hypot(x(454) - x(234), y(454) - y(234))
            val yukseklik = hypot(x(152) - x(10), y(152) - y(10))
            val kayma = ((x(1) - (x(234) + x(454)) / 2) / max(1f, (x(454) - x(234)) / 2)).coerceIn(-1f, 1f)
            // Noktalardan bulunan açı, dönüşüm matrisininkinin ~1,7 katı (Python'da ölçüldü): 0,6 ile düzeltilir
            val yaw = Math.toDegrees(asin(kayma.toDouble())).toFloat() * 0.6f
            val roll = Math.toDegrees(atan2((y(263) - y(33)).toDouble(), (x(263) - x(33)).toDouble())).toFloat()
            Yuz(x(10), y(10), genislik, yukseklik, yaw, roll)
        }
    }
}
