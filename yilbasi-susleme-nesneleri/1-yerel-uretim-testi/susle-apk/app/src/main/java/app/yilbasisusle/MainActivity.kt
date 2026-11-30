package app.yilbasisusle

import android.content.ContentValues
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.ImageDecoder
import android.graphics.Matrix
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.MediaStore
import android.view.Gravity
import android.view.MotionEvent
import android.widget.Button
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.FileProvider
import org.opencv.android.OpenCVLoader
import java.io.File
import java.util.concurrent.Executors
import kotlin.math.max

class MainActivity : ComponentActivity() {
    private val is_ = Executors.newSingleThreadExecutor()
    private val ana = Handler(Looper.getMainLooper())
    private lateinit var resim: ImageView
    private lateinit var durum: TextView
    private lateinit var modDugme: Button
    private val dugmeler = ArrayList<Button>()

    private var analiz: Analiz? = null
    private var cizer: Cizer? = null
    private var foto: Bitmap? = null
    private var sonucA: AnalizSonucu? = null
    private var sahne: Sahne? = null
    private var sonuc: Bitmap? = null
    private var aksam = false
    private var analizYazi = ""
    private var mesgul = false

    private val sec = registerForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri -> uri?.let { yukle(it) } }
    private val cekimDosya by lazy { File(cacheDir, "cekim").apply { mkdirs() }.let { File(it, "foto.jpg") } }
    private val cek = registerForActivityResult(ActivityResultContracts.TakePicture()) { tamam ->
        if (tamam) yukle(Uri.fromFile(cekimDosya))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val koyu = Color.rgb(16, 20, 26)
        window.statusBarColor = koyu
        val kok = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(koyu) }
        kok.setOnApplyWindowInsetsListener { v, ins ->
            @Suppress("DEPRECATION") v.setPadding(0, ins.systemWindowInsetTop, 0, ins.systemWindowInsetBottom); ins
        }
        val ust = satir()
        ust.addView(dugme("Fotoğraf seç") {
            sec.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
        })
        ust.addView(dugme("Çek") {
            val uri = FileProvider.getUriForFile(this, "$packageName.dosyalar", cekimDosya)
            try { cek.launch(uri) } catch (e: Exception) { uyar("Kamera uygulaması açılamadı") }
        })
        modDugme = dugme("Gündüz") { aksam = !aksam; modDugme.text = if (aksam) "Akşam" else "Gündüz"; yenidenCiz() }
        ust.addView(modDugme)
        ust.addView(dugme("Geri al") { if (sahne?.geriAl() == true) yenidenCiz() else uyar("Geri alınacak bir şey yok") })
        kok.addView(ust)

        resim = ImageView(this).apply {
            scaleType = ImageView.ScaleType.FIT_CENTER
            layoutParams = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f)
            setOnTouchListener { v, e -> if (e.action == MotionEvent.ACTION_UP) { dokun(e.x, e.y); v.performClick() }; true }
        }
        kok.addView(resim)
        durum = TextView(this).apply {
            setTextColor(Color.rgb(200, 205, 212)); textSize = 12f; setPadding(24, 8, 24, 8)
            text = "Fotoğraf seç ya da çek. Süse dokun: siler. Boş yere dokun: hediye kutusu koyar."
        }
        kok.addView(durum)
        val alt = satir()
        alt.addView(dugme("Kaydet") { kaydet() })
        alt.addView(dugme("Paylaş") { paylas() })
        kok.addView(alt)
        setContentView(kok)
        etkin(false, ilk = true)

        is_.execute {
            val ok = OpenCVLoader.initLocal()
            ana.post { if (!ok) durum.text = "OpenCV yüklenemedi" }
            analiz = Analiz(this)
            cizer = Cizer(this)
        }
    }

    private fun satir() = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER; setPadding(8, 8, 8, 8) }

    private fun dugme(yazi: String, islem: () -> Unit) = Button(this).apply {
        text = yazi; isAllCaps = false; textSize = 13f
        layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f).apply { setMargins(6, 0, 6, 0) }
        setOnClickListener { if (!mesgul) islem() }
        dugmeler.add(this)
    }

    private fun etkin(acik: Boolean, ilk: Boolean = false) {
        // Seç/Çek her zaman açık; diğerleri fotoğraf varken
        dugmeler.forEachIndexed { i, b -> b.isEnabled = i < 2 || (acik && !ilk) }
    }

    private fun uyar(s: String) = Toast.makeText(this, s, Toast.LENGTH_SHORT).show()

    private fun yukle(uri: Uri) {
        mesgul = true
        durum.text = "Fotoğraf inceleniyor… (derinlik, bölütleme, yüz, kenar)"
        is_.execute {
            try {
                val bmp = coz(uri)
                val a = analiz!!.analizEt(bmp)
                val s = SahneKurucu.kur(a)
                val c = cizer!!.ciz(bmp, a, s, aksam)
                ana.post {
                    foto = bmp; sonucA = a; sahne = s; sonuc = c
                    analizYazi = "${bmp.width}×${bmp.height} · ${a.sureler}"
                    resim.setImageBitmap(c)
                    durum.text = ozet(s) + "\n" + analizYazi + "\n" + cizer!!.olcum
                    etkin(true); mesgul = false
                }
            } catch (e: Throwable) {
                ana.post { durum.text = "Hata: ${e.javaClass.simpleName}: ${e.message}"; mesgul = false }
            }
        }
    }

    private fun ozet(s: Sahne): String {
        val isik = s.zincirler.size; val ampul = s.zincirler.sumOf { it.ampuller.size }
        return "$isik ışık zinciri ($ampul ampul) · ${s.celenkler.size} çelenk · ${s.sapkalar.size} şapka · ${s.hediyeler.size} hediye" +
            (if (s.gemiVar) " · gemi bulundu" else "") + (if (aksam && s.gokyuzu) " · kar" else "")
    }

    /** EXIF yönünü uygular, uzun kenarı en çok 1400 px'e indirir. */
    private fun coz(uri: Uri): Bitmap {
        val kaynak = ImageDecoder.createSource(contentResolver, uri)
        val b = ImageDecoder.decodeBitmap(kaynak) { d, info, _ ->
            d.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
            val w = info.size.width; val h = info.size.height
            val o = 1400f / max(w, h)
            if (o < 1f) d.setTargetSize(max(1, (w * o).toInt()), max(1, (h * o).toInt()))
        }
        return if (b.config == Bitmap.Config.ARGB_8888) b else b.copy(Bitmap.Config.ARGB_8888, false)
    }

    private fun yenidenCiz(mesaj: String? = null) {
        val f = foto ?: return; val a = sonucA ?: return; val s = sahne ?: return
        mesgul = true
        durum.text = (mesaj?.let { "$it · " } ?: "") + "çiziliyor…"
        is_.execute {
            try {
                val c = cizer!!.ciz(f, a, s, aksam)
                ana.post {
                    sonuc = c; resim.setImageBitmap(c)
                    durum.text = (mesaj?.let { "$it\n" } ?: "") + ozet(s) + "\n" + analizYazi + "\n" + cizer!!.olcum
                    mesgul = false
                }
            } catch (e: Throwable) {
                ana.post { durum.text = "Hata: ${e.javaClass.simpleName}: ${e.message}"; mesgul = false }
            }
        }
    }

    private fun dokun(vx: Float, vy: Float) {
        if (mesgul) return
        val s = sahne ?: return; val a = sonucA ?: return
        val ters = Matrix()
        if (!resim.imageMatrix.invert(ters)) return
        val p = floatArrayOf(vx - resim.paddingLeft, vy - resim.paddingTop)
        ters.mapPoints(p)
        if (p[0] < 0 || p[1] < 0 || p[0] >= a.w || p[1] >= a.h) return
        yenidenCiz(s.dokun(p[0], p[1], a))
    }

    private fun kaydet() {
        val b = sonuc ?: return
        val cv = ContentValues().apply {
            put(MediaStore.Images.Media.DISPLAY_NAME, "yilbasi_${System.currentTimeMillis()}.jpg")
            put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
            put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/YilbasiSusle")
        }
        val uri = contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, cv)
        if (uri == null) { uyar("Kaydedilemedi"); return }
        contentResolver.openOutputStream(uri)?.use { b.compress(Bitmap.CompressFormat.JPEG, 93, it) }
        uyar("Galeriye kaydedildi: Pictures/YilbasiSusle")
    }

    private fun paylas() {
        val b = sonuc ?: return
        val dosya = File(File(cacheDir, "paylas").apply { mkdirs() }, "yilbasi.jpg")
        dosya.outputStream().use { b.compress(Bitmap.CompressFormat.JPEG, 93, it) }
        val uri = FileProvider.getUriForFile(this, "$packageName.dosyalar", dosya)
        val i = Intent(Intent.ACTION_SEND).apply {
            type = "image/jpeg"; putExtra(Intent.EXTRA_STREAM, uri); addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        startActivity(Intent.createChooser(i, "Paylaş"))
    }

    override fun onDestroy() { super.onDestroy(); is_.shutdown() }
}
