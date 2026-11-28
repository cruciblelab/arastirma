package app.yilbasiolcum

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.app.ActivityManager
import android.content.ClipData
import android.content.ClipboardManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
import android.view.ViewGroup.LayoutParams.MATCH_PARENT
import android.view.ViewGroup.LayoutParams.WRAP_CONTENT
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import com.google.mediapipe.framework.image.BitmapImageBuilder
import com.google.mediapipe.framework.image.MPImage
import com.google.mediapipe.tasks.core.BaseOptions
import com.google.mediapipe.tasks.core.Delegate
import com.google.mediapipe.tasks.vision.core.RunningMode
import com.google.mediapipe.tasks.vision.facelandmarker.FaceLandmarker
import com.google.mediapipe.tasks.vision.imagesegmenter.ImageSegmenter
import com.google.mediapipe.tasks.vision.poselandmarker.PoseLandmarker
import java.nio.FloatBuffer
import java.util.concurrent.Executors
import kotlin.math.max
import kotlin.math.roundToInt

/**
 * Yılbaşı süsleyicinin telefon tarafındaki ağır adımlarını ölçer:
 * derinlik (Depth Anything V2 Small int8, ONNX Runtime), gemi/insan bölütleme (DeepLab v3),
 * vücut pozu, yüz noktaları ve saç bölütleme (MediaPipe). Her adım CPU ve GPU/NNAPI ile denenir.
 * Her ölçüm: ilk çalıştırma (ısınma dahil) + 3 tekrarın ortalaması.
 */
class MainActivity : ComponentActivity() {
    private val is_ = Executors.newSingleThreadExecutor()
    private lateinit var cikti: TextView
    private lateinit var baslat: Button
    private lateinit var sec: Button
    private val metin = StringBuilder()

    private val galeri = registerForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri: Uri? ->
        if (uri != null) calistir(listOf("seçilen" to uri))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val kok = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(Color.rgb(18, 20, 24)) }
        val satir = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        baslat = dugme("Ölçümü başlat") { calistir(emptyList()) }
        sec = dugme("Kendi fotoğrafım") {
            galeri.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
        }
        val kopyala = dugme("Kopyala") {
            (getSystemService(CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("ölçüm", metin))
            Toast.makeText(this, "Sonuç kopyalandı", Toast.LENGTH_SHORT).show()
        }
        for (b in listOf(baslat, sec, kopyala)) satir.addView(b, LinearLayout.LayoutParams(0, WRAP_CONTENT, 1f))
        kok.addView(satir)
        cikti = TextView(this).apply {
            setTextColor(Color.rgb(230, 230, 230)); textSize = 12f; typeface = Typeface.MONOSPACE
            setTextIsSelectable(true); setPadding(24, 16, 24, 48)
            text = "Örnek iki fotoğrafla ölçmek için 'Ölçümü başlat'a bas.\n" +
                "İstersen 'Kendi fotoğrafım' ile galeriden bir fotoğraf seç (yalnız telefonda işlenir, internet izni yok).\n" +
                "Ölçüm 1-3 dakika sürebilir; bu sırada telefon ısınabilir.\nBitince 'Kopyala' ile sonucu bana gönder."
        }
        kok.addView(ScrollView(this).apply { addView(cikti) }, LinearLayout.LayoutParams(MATCH_PARENT, 0, 1f))
        ViewCompat.setOnApplyWindowInsetsListener(kok) { v, ic ->
            val k = ic.getInsets(WindowInsetsCompat.Type.systemBars()); v.setPadding(k.left, k.top, k.right, k.bottom); ic
        }
        setContentView(kok)
    }

    private fun dugme(m: String, f: () -> Unit) = Button(this).apply { text = m; isAllCaps = false; setOnClickListener { f() } }

    private fun yaz(s: String) {
        metin.append(s).append('\n')
        runOnUiThread { cikti.text = metin }
    }

    private fun calistir(ek: List<Pair<String, Uri>>) {
        baslat.isEnabled = false; sec.isEnabled = false
        metin.clear()
        is_.execute {
            try {
                cihazBilgisi()
                val resimler = mutableListOf<Pair<String, Bitmap>>()
                if (ek.isEmpty()) {
                    resimler += "sokak" to kucult(assets.open("ornek_sokak.jpg").use { BitmapFactory.decodeStream(it) })
                    resimler += "bina" to kucult(assets.open("ornek_bina.jpg").use { BitmapFactory.decodeStream(it) })
                } else for ((ad, uri) in ek) {
                    resimler += ad to kucult(contentResolver.openInputStream(uri)!!.use { BitmapFactory.decodeStream(it) })
                }
                for ((ad, bmp) in resimler) yaz("Fotoğraf '$ad': ${bmp.width}x${bmp.height}")
                yaz("")
                derinlikOlc(resimler)
                mediapipeOlc(resimler)
                val am = getSystemService(ACTIVITY_SERVICE) as ActivityManager
                val mi = ActivityManager.MemoryInfo().also { am.getMemoryInfo(it) }
                yaz("\nBellek: toplam ${mi.totalMem / 1_000_000} MB, boş ${mi.availMem / 1_000_000} MB, " +
                    "uygulama yerel yığın ${android.os.Debug.getNativeHeapAllocatedSize() / 1_000_000} MB")
                yaz("\nBİTTİ. 'Kopyala' ile gönder.")
            } catch (e: Throwable) {
                yaz("\nHATA: ${e.javaClass.simpleName}: ${e.message}")
            }
            runOnUiThread { baslat.isEnabled = true; sec.isEnabled = true }
        }
    }

    private fun cihazBilgisi() {
        yaz("Cihaz: ${Build.MANUFACTURER} ${Build.MODEL} · Android ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})")
        if (Build.VERSION.SDK_INT >= 31) yaz("Yonga: ${Build.SOC_MANUFACTURER} ${Build.SOC_MODEL}")
        yaz("Mimari: ${Build.SUPPORTED_ABIS.joinToString()} · çekirdek: ${Runtime.getRuntime().availableProcessors()}")
    }

    private fun kucult(b: Bitmap, maks: Int = 1400): Bitmap {
        val o = maks.toFloat() / max(b.width, b.height)
        return if (o < 1f) Bitmap.createScaledBitmap(b, (b.width * o).roundToInt(), (b.height * o).roundToInt(), true) else b
    }

    /** ilk çalıştırma ms, sonraki 3 tekrarın ortalaması ms */
    private inline fun olc(f: () -> Unit): Pair<Long, Long> {
        var t = SystemClock.elapsedRealtime(); f(); val ilk = SystemClock.elapsedRealtime() - t
        t = SystemClock.elapsedRealtime(); repeat(3) { f() }
        return ilk to (SystemClock.elapsedRealtime() - t) / 3
    }

    private fun satir(ad: String, s: Pair<Long, Long>) = yaz(String.format("  %-26s ilk %5d ms · ort %5d ms", ad, s.first, s.second))

    // ---------------- Derinlik (ONNX Runtime)
    private fun derinlikGirdi(b: Bitmap, h: Int): OnnxTensor {
        val w = max(14, ((h.toFloat() * b.width / b.height) / 14).roundToInt() * 14)
        val r = Bitmap.createScaledBitmap(b, w, h, true)
        val px = IntArray(w * h).also { r.getPixels(it, 0, w, 0, 0, w, h) }
        val buf = FloatBuffer.allocate(3 * w * h)
        val ort = floatArrayOf(0.485f, 0.456f, 0.406f); val std = floatArrayOf(0.229f, 0.224f, 0.225f)
        for (c in 0 until 3) for (i in 0 until w * h) {
            val v = ((px[i] shr (16 - 8 * c)) and 0xFF) / 255f
            buf.put((v - ort[c]) / std[c])
        }
        buf.rewind()
        return OnnxTensor.createTensor(OrtEnvironment.getEnvironment(), buf, longArrayOf(1, 3, h.toLong(), w.toLong()))
    }

    private fun derinlikOlc(resimler: List<Pair<String, Bitmap>>) {
        for ((dosya, aciklama) in listOf("derinlik_qdq.onnx" to "QDQ int8, 27 MB", "derinlik_fp16.onnx" to "fp16, 50 MB"))
            derinlikModelOlc(resimler, dosya, aciklama)
    }

    private fun derinlikModelOlc(resimler: List<Pair<String, Bitmap>>, dosya: String, aciklama: String) {
        yaz("DERİNLİK ($aciklama)")
        val env = OrtEnvironment.getEnvironment()
        val model = assets.open(dosya).use { it.readBytes() }
        for (tur in listOf("CPU 4 iş parçacığı", "XNNPACK", "NNAPI (yapay zekâ hızlandırıcı)")) {
            try {
                val ops = OrtSession.SessionOptions().apply {
                    setIntraOpNumThreads(if (tur == "XNNPACK") 1 else 4)
                    if (tur.startsWith("NNAPI")) addNnapi()
                    if (tur == "XNNPACK") addXnnpack(mapOf("intra_op_num_threads" to "4"))
                }
                var oturum: OrtSession? = null
                val y = SystemClock.elapsedRealtime()
                oturum = env.createSession(model, ops)
                yaz("  [$tur] model yükleme ${SystemClock.elapsedRealtime() - y} ms")
                for ((ad, b) in resimler) for (h in listOf(364)) {
                    val girdi = derinlikGirdi(b, h)
                    val s = olc { oturum.run(mapOf("pixel_values" to girdi)).close() }
                    satir("$ad ${h}px", s)
                    girdi.close()
                }
                oturum.close()
            } catch (e: Throwable) {
                yaz("  [$tur] çalışmadı: ${e.message?.take(120)}")
            }
        }
        yaz("")
    }

    // ---------------- MediaPipe
    private fun taban(dosya: String, gpu: Boolean) =
        BaseOptions.builder().setModelAssetPath(dosya).setDelegate(if (gpu) Delegate.GPU else Delegate.CPU).build()

    private fun mediapipeOlc(resimler: List<Pair<String, Bitmap>>) {
        val mp: List<Pair<String, MPImage>> = resimler.map { it.first to BitmapImageBuilder(it.second).build() }
        for (gpu in listOf(false, true)) {
            val tur = if (gpu) "GPU" else "CPU"
            yaz("MEDIAPIPE [$tur]")
            adim("Gemi/insan bölütleme (DeepLab)", mp) {
                ImageSegmenter.createFromOptions(this, ImageSegmenter.ImageSegmenterOptions.builder()
                    .setBaseOptions(taban("bolut.tflite", gpu)).setRunningMode(RunningMode.VIDEO)
                    .setOutputCategoryMask(true).setOutputConfidenceMasks(false).build()).let { s -> { i: MPImage -> s.segmentForVideo(i, zaman()); Unit } to { s.close() } }
            }
            adim("Vücut pozu (başları bulma)", mp) {
                PoseLandmarker.createFromOptions(this, PoseLandmarker.PoseLandmarkerOptions.builder()
                    .setBaseOptions(taban("poz.task", gpu)).setRunningMode(RunningMode.IMAGE).setNumPoses(4).build())
                    .let { s -> { i: MPImage -> s.detect(i); Unit } to { s.close() } }
            }
            adim("Yüz noktaları + duruş", mp) {
                FaceLandmarker.createFromOptions(this, FaceLandmarker.FaceLandmarkerOptions.builder()
                    .setBaseOptions(taban("yuz_noktalari.task", gpu)).setRunningMode(RunningMode.IMAGE).setNumFaces(4)
                    .setOutputFacialTransformationMatrixes(true).build())
                    .let { s -> { i: MPImage -> s.detect(i); Unit } to { s.close() } }
            }
            adim("Saç bölütleme", mp) {
                ImageSegmenter.createFromOptions(this, ImageSegmenter.ImageSegmenterOptions.builder()
                    .setBaseOptions(taban("sac.tflite", gpu)).setRunningMode(RunningMode.VIDEO)
                    .setOutputCategoryMask(true).setOutputConfidenceMasks(false).build())
                    .let { s -> { i: MPImage -> s.segmentForVideo(i, zaman()); Unit } to { s.close() } }
            }
            yaz("")
        }
    }

    private var zamanSayaci = 0L
    private fun zaman(): Long { zamanSayaci += 33; return zamanSayaci }

    private fun adim(ad: String, mp: List<Pair<String, MPImage>>, kur: () -> Pair<(MPImage) -> Unit, () -> Unit>) {
        try {
            val t = SystemClock.elapsedRealtime()
            val (calis, kapat) = kur()
            yaz("  $ad · yükleme ${SystemClock.elapsedRealtime() - t} ms")
            for ((ra, i) in mp) satir("  $ra", olc { calis(i) })
            kapat()
        } catch (e: Throwable) {
            yaz("  $ad: çalışmadı (${e.message?.take(100)})")
        }
    }
}
