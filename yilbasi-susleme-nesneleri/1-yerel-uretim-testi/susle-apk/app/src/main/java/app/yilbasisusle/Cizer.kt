package app.yilbasisusle

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.BlurMaskFilter
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.ColorMatrix
import android.graphics.ColorMatrixColorFilter
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import org.json.JSONObject
import org.opencv.core.Core
import org.opencv.core.CvType
import org.opencv.core.Mat
import org.opencv.core.MatOfDouble
import org.opencv.core.Point
import org.opencv.core.Scalar
import org.opencv.core.Size
import org.opencv.imgproc.Imgproc
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * Sahneyi fotoğrafa çizer (Python birlestir7 v7.1'in telefon karşılığı).
 * Süsler kenar yumuşatmalı Canvas'a çizilir, sonra fotoğrafa uydurulur: netlik, ortam tonu, tanecik,
 * temas gölgesi, akşam ışığı, aynı derinlikteki yüzeye ışık sızması ve parıltı.
 */
class Cizer(ctx: Context) {
    private val ampul = varlik(ctx, "ampul.png")
    private val aski = varlik(ctx, "aski.png")
    private val askiNokta = JSONObject(ctx.assets.open("aski.json").bufferedReader().readText()).getJSONArray("aski")
        .let { Pair(it.getDouble(0).toFloat(), it.getDouble(1).toFloat()) }
    private val celenk = ucYumusat(varlik(ctx, "celenk.png"))
    private val hediye = varlik(ctx, "hediye.webp")
    private val bant = JSONObject(ctx.assets.open("sapka/bant.json").bufferedReader().readText())
    private val sapkaVarlik = HashMap<Int, Bitmap>()
    private val assets = ctx.assets
    private val onbellek = HashMap<String, Bitmap>()

    private val suzgec = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    private val kabloBoya = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE; strokeJoin = Paint.Join.ROUND; strokeCap = Paint.Cap.ROUND
        color = Color.argb(235, 26, 34, 26)
    }

    var olcum = ""
        private set

    fun ciz(foto: Bitmap, a: AnalizSonucu, s: Sahne, aksam: Boolean): Bitmap {
        val w = a.w; val h = a.h; val kos = s.kos; val n = w * h
        val t0 = System.currentTimeMillis()
        // 1) Fotoğrafa gömülü süsler: çelenk, hediye, şapka (gölgeleriyle)
        val taban = foto.copy(Bitmap.Config.ARGB_8888, true)
        val cb = Canvas(taban)
        for ((i, c) in s.celenkler.withIndex()) celenkCiz(cb, c, java.util.Random(1000L + i))
        for (g in s.hediyeler) hediyeCiz(cb, g)
        for (sp in s.sapkalar) sapkaCiz(cb, sp)

        // 2) Işık zincirleri: yüzeydekiler (gölge düşürür) ve halattakiler ayrı katmanda
        val yuzey = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
        val halat = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
        val parilti = Mat(h, w, CvType.CV_32FC3, Scalar(0.0, 0.0, 0.0))
        val sizma = Mat(h, w, CvType.CV_32FC3, Scalar(0.0, 0.0, 0.0))
        val sizmaD = Mat(h, w, CvType.CV_32F, Scalar(0.0))
        val sizmaW = Mat(h, w, CvType.CV_32F, Scalar(0.0))
        for (z in s.zincirler) {
            val c = Canvas(if (z.golge) yuzey else halat)
            val dk = z.yol.map { a.d(it.first, it.second) }.sorted()[z.yol.size / 2]
            kabloBoya.strokeWidth = max(0.67f, z.kalinlik)
            val p = Path()
            z.yol.forEachIndexed { i, (x, y) -> if (i == 0) p.moveTo(x, y) else p.lineTo(x, y) }
            c.drawPath(p, kabloBoya)
            for ((x, y) in z.askilar) askiCiz(c, x, y, z.boy)
            for (b in z.ampuller) {
                val renk = if (b.ton == null) SICAK else TONLAR[b.ton]
                val cy: Float
                if (b.boy >= 5f) {
                    val spr = sprite(ampul, (b.boy * 1.0f).roundToInt().coerceAtLeast(2), b.ton)
                    val bw = b.boy * ampul.width / ampul.height
                    c.save(); c.translate(b.x, b.y); c.rotate(b.egim)
                    c.drawBitmap(spr, null, RectF(-bw / 2, 0f, bw / 2, b.boy), suzgec)
                    c.restore()
                    cy = b.y + b.boy * 0.68f
                } else {
                    val r = max(0.8f, b.boy * 0.28f)
                    val koyu = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.rgb(30, 36, 28) }
                    c.drawOval(b.x - r * 0.7f, b.y, b.x + r * 0.7f, b.y + r * 0.9f, koyu)
                    cy = b.y + b.boy * 0.6f
                    val acik = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                        color = Color.rgb(min(255f, renk[0] * 0.55f + 115f).toInt(), min(255f, renk[1] * 0.55f + 115f).toInt(),
                            min(255f, renk[2] * 0.55f + 115f).toInt())
                    }
                    c.drawCircle(b.x, cy, r, acik)
                }
                val pr = b.parlaklik
                val merkez = Point(b.x.toDouble(), cy.toDouble())
                Imgproc.circle(parilti, merkez, max(2, (b.boy * 0.55f).toInt()),
                    Scalar(renk[0] * pr.toDouble(), renk[1] * pr.toDouble(), renk[2] * pr.toDouble()), -1, Imgproc.LINE_AA)
                val rs = max(3, (b.boy * 2.2f).toInt())
                Imgproc.circle(sizma, merkez, rs, Scalar(renk[0] * pr / 255.0, renk[1] * pr / 255.0, renk[2] * pr / 255.0), -1)
                Imgproc.circle(sizmaD, merkez, rs, Scalar(dk.toDouble()), -1)
                Imgproc.circle(sizmaW, merkez, rs, Scalar(1.0), -1)
            }
        }
        val t1 = System.currentTimeMillis()

        // 3) Katmanları ön-çarpımlı birleştir (halat üstte)
        val py = IntArray(n).also { yuzey.getPixels(it, 0, w, 0, 0, w, h) }
        val ph = IntArray(n).also { halat.getPixels(it, 0, w, 0, 0, w, h) }
        yuzey.recycle(); halat.recycle()
        var pre = FloatArray(n * 3)
        var alfa = FloatArray(n)
        val yuzeyAlfa = FloatArray(n)
        for (i in 0 until n) {
            val cy = py[i]; val ch = ph[i]
            val ay = (cy ushr 24) / 255f; val ah = (ch ushr 24) / 255f
            yuzeyAlfa[i] = ay
            val k = ay * (1 - ah)
            pre[i * 3] = ((ch shr 16) and 255) * ah + ((cy shr 16) and 255) * k
            pre[i * 3 + 1] = ((ch shr 8) and 255) * ah + ((cy shr 8) and 255) * k
            pre[i * 3 + 2] = (ch and 255) * ah + (cy and 255) * k
            alfa[i] = ah + k
        }

        // 4) Fotoğrafın netliğine uydur
        val gri = Mat(); a.gri.convertTo(gri, CvType.CV_32F)
        val susMaske = Mat(h, w, CvType.CV_8U)
        susMaske.put(0, 0, ByteArray(n) { if (alfa[it] > 0.05f) 1 else 0 })
        val etraf = Mat()
        val r = max(3, (kos * 0.03f).toInt())
        Imgproc.dilate(susMaske, etraf, Imgproc.getStructuringElement(Imgproc.MORPH_RECT, Size(r.toDouble(), r.toDouble())))
        val etrafB = ByteArray(n).also { etraf.get(0, 0, it) }
        val fotoMaske = Mat(h, w, CvType.CV_8U).apply { put(0, 0, ByteArray(n) { if (etrafB[it] > 0 && alfa[it] <= 0.05f) 1 else 0 }) }
        val sFoto = Netlik.tahmin(gri, fotoMaske)
        val susGri = Mat(h, w, CvType.CV_32F).apply {
            put(0, 0, FloatArray(n) { (pre[it * 3] + pre[it * 3 + 1] + pre[it * 3 + 2]) / 3f + 128f * (1 - alfa[it]) })
        }
        val sSus = Netlik.tahmin(susGri, susMaske)
        val sEk = sqrt(max(0.0, sFoto * sFoto - sSus * sSus))
        if (sEk > 0.15) {
            pre = bulanik(pre, w, h, 3, sEk)
            alfa = bulanik(alfa, w, h, 1, sEk)
        }

        // 5) Ortam tonu (yanmayan kısımlar: kablo, duy, askı)
        val fp = IntArray(n).also { taban.getPixels(it, 0, w, 0, 0, w, h) }
        var tr = 0.0; var tg = 0.0; var tb = 0.0; var on = 0
        for (i in 0 until n step 3) if (etrafB[i] > 0) {
            val c = fp[i]; tr += (c shr 16) and 255; tg += (c shr 8) and 255; tb += c and 255; on++
        }
        val ton = if (on == 0) floatArrayOf(1f, 1f, 1f) else {
            val ort = doubleArrayOf(tr / on, tg / on, tb / on); val m = ort.average().coerceAtLeast(1.0)
            FloatArray(3) { (1 + 0.35 * (ort[it] / m - 1)).toFloat() }
        }
        // 6) Tanecik
        val sn = Netlik.gurultu(gri).toFloat()

        // 7) Temas gölgesi (gündüz, yalnız yüzey katmanı)
        val golge = if (!aksam) {
            val m = Mat(h, w, CvType.CV_32F).apply { put(0, 0, yuzeyAlfa) }
            val kay = Mat(); val donusum = Mat(2, 3, CvType.CV_32F).apply {
                put(0, 0, floatArrayOf(1f, 0f, kos * 0.0016f, 0f, 1f, kos * 0.0032f))
            }
            Imgproc.warpAffine(m, kay, donusum, Size(w.toDouble(), h.toDouble()))
            Imgproc.GaussianBlur(kay, kay, Size(0.0, 0.0), (kos * 0.0018).toDouble())
            FloatArray(n).also { kay.get(0, 0, it) }
        } else null

        // 8) Sızma ve parıltı haritaları
        val sg = (kos * 0.004).toDouble()
        Imgproc.GaussianBlur(sizma, sizma, Size(0.0, 0.0), sg)
        Imgproc.GaussianBlur(sizmaD, sizmaD, Size(0.0, 0.0), sg)
        Imgproc.GaussianBlur(sizmaW, sizmaW, Size(0.0, 0.0), sg)
        Imgproc.GaussianBlur(parilti, parilti, Size(0.0, 0.0), (kos * 0.0025).toDouble())
        val sz = FloatArray(n * 3).also { sizma.get(0, 0, it) }
        val szD = FloatArray(n).also { sizmaD.get(0, 0, it) }
        val szW = FloatArray(n).also { sizmaW.get(0, 0, it) }
        val pa = FloatArray(n * 3).also { parilti.get(0, 0, it) }
        val haleG = if (aksam) 0.7f else 0.3f
        val sizmaG = if (aksam) 0.45f else 0.08f
        val gece = floatArrayOf(0.62f * 0.92f, 0.62f * 0.97f, 0.62f * 1.12f)

        // 9) Piksel piksel birleştir
        val rnd = java.util.Random(3)
        val cikis = IntArray(n)
        val renk = FloatArray(3); val son = FloatArray(3)
        for (i in 0 until n) {
            val c = fp[i]
            val gk = golge?.let { 1 - it[i] * 0.22f } ?: 1f
            son[0] = ((c shr 16) and 255) * gk; son[1] = ((c shr 8) and 255) * gk; son[2] = (c and 255) * gk
            val al = alfa[i]
            var parlak = 0f
            if (al > 0.002f) {
                for (k in 0..2) renk[k] = pre[i * 3 + k] / al
                parlak = if (max(renk[0], max(renk[1], renk[2])) > 170f) 1f else 0f
                val gr = if (sn > 0.05f) (rnd.nextGaussian() * sn).toFloat() else 0f
                for (k in 0..2) {
                    if (parlak == 0f) renk[k] *= ton[k]
                    renk[k] = (renk[k] + gr).coerceIn(0f, 255f)
                    son[k] = son[k] * (1 - al) + renk[k] * al
                }
            }
            if (aksam) {
                val pm = al * parlak
                for (k in 0..2) son[k] = son[k] * gece[k] * (1 - pm) + renk[k] * 1.05f * pm
            }
            val ag = szW[i]
            val f = if (ag > 1e-4f) { val od = szD[i] / ag; val z = (a.derinlik[i] - od) / 0.06f; exp(-z * z) } else 0f
            var cr = 0; var cg = 0; var cbb = 0
            for (k in 0..2) {
                var v = son[k] + son[k] * (sz[i * 3 + k] * f).coerceIn(0f, 1f) * sizmaG
                v = v.coerceIn(0f, 255f)
                val p = (pa[i * 3 + k] * haleG).coerceIn(0f, 255f)
                v = 255f - (255f - v) * (255f - p) / 255f
                val iv = v.roundToInt().coerceIn(0, 255)
                when (k) { 0 -> cr = iv; 1 -> cg = iv; else -> cbb = iv }
            }
            cikis[i] = (0xFF shl 24) or (cr shl 16) or (cg shl 8) or cbb
        }
        if (aksam && s.gokyuzu) kar(cikis, a, kos)
        taban.setPixels(cikis, 0, w, 0, 0, w, h)
        for (m in listOf(parilti, sizma, sizmaD, sizmaW, gri, susMaske, etraf, fotoMaske, susGri)) m.release()
        val t2 = System.currentTimeMillis()
        olcum = "çizim ${t1 - t0} + uydurma ${t2 - t1} ms · netlik foto %.2f süs %.2f ek %.2f · tanecik %.1f"
            .format(sFoto, sSus, sEk, sn)
        return taban
    }

    // ---------------------------------------------------------------- parçalar

    private fun askiCiz(c: Canvas, x: Float, y: Float, boy: Float) {
        val yuk = max(4f, boy * 0.85f)
        val gen = yuk * aski.width / aski.height
        val spr = sprite(aski, yuk.roundToInt(), null)
        c.drawBitmap(spr, null, RectF(x - askiNokta.first * gen, y - askiNokta.second * yuk,
            x + (1 - askiNokta.first) * gen, y + (1 - askiNokta.second) * yuk), suzgec)
    }

    private fun celenkCiz(c: Canvas, k: Celenk, rnd: java.util.Random) {
        val u = hypot(k.x2 - k.x1, k.y2 - k.y1)
        val aci = Math.toDegrees(atan2((k.y2 - k.y1).toDouble(), (k.x2 - k.x1).toDouble())).toFloat()
        var parcaUz = k.kalinlik * celenk.width / celenk.height
        val adet = max(1, (u / (parcaUz * 0.8f)).roundToInt())
        parcaUz = u / (adet * 0.8f + 0.2f)
        val spr = sprite(celenk, k.kalinlik.roundToInt().coerceAtLeast(2), null)
        val golge = spr.extractAlpha()
        val gBoya = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG).apply {
            color = Color.argb(77, 0, 0, 0); maskFilter = BlurMaskFilter(max(1f, k.kalinlik * 0.06f), BlurMaskFilter.Blur.NORMAL)
        }
        for (i in 0 until adet) {
            val ters = rnd.nextFloat() < 0.5f
            val t = (i * 0.8f + 0.5f) * parcaUz / u
            val cx = k.x1 + (k.x2 - k.x1) * t; val cy = k.y1 + (k.y2 - k.y1) * t
            val hedef = RectF(-parcaUz / 2, -k.kalinlik / 2, parcaUz / 2, k.kalinlik / 2)
            c.save(); c.translate(cx + k.kalinlik * 0.02f, cy + k.kalinlik * 0.05f); c.rotate(aci); if (ters) c.scale(-1f, 1f)
            c.drawBitmap(golge, null, hedef, gBoya); c.restore()
            c.save(); c.translate(cx, cy); c.rotate(aci); if (ters) c.scale(-1f, 1f)
            c.drawBitmap(spr, null, hedef, suzgec); c.restore()
        }
    }

    private fun hediyeCiz(c: Canvas, g: Hediye) {
        val gen = g.genislik; val yuk = gen * hediye.height / hediye.width
        val golge = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.argb(110, 0, 0, 0); maskFilter = BlurMaskFilter(max(1f, gen * 0.05f), BlurMaskFilter.Blur.NORMAL)
        }
        c.drawOval(g.x - gen * 0.55f, g.y - gen * 0.08f, g.x + gen * 0.6f, g.y + gen * 0.06f, golge)
        c.drawBitmap(sprite(hediye, yuk.roundToInt().coerceAtLeast(2), null), null,
            RectF(g.x - gen / 2, g.y - yuk, g.x + gen / 2, g.y), suzgec)
    }

    private fun sapkaCiz(c: Canvas, s: Sapka) {
        val yz = s.yuz
        val ham = sapkaVarlik.getOrPut(s.az) { varlikAc("sapka/az%03d_y0.webp".format(s.az)) }
        val b = bant.getJSONArray(s.az.toString())
        val bx0 = b.getDouble(0).toFloat() * ham.width; val by0 = b.getDouble(1).toFloat() * ham.height
        val bx1 = b.getDouble(2).toFloat() * ham.width; val by1 = b.getDouble(3).toFloat() * ham.height
        val genislik = yz.genislik * 1.3f
        val o = genislik / max(1f, bx1 - bx0)
        val sw = ham.width * o; val sh = ham.height * o
        val bcx = (bx0 + bx1) / 2 * o; val bcy = (by0 + by1) / 2 * o
        val bantYari = (by1 - by0) * o / 2
        val yukari = bantYari - yz.yukseklik * 0.06f
        val rx = Math.toRadians(yz.roll.toDouble())
        val hx = yz.alinX + sin(rx).toFloat() * yukari; val hy = yz.alinY - cos(rx).toFloat() * yukari
        val spr = sprite(ham, sh.roundToInt().coerceAtLeast(2), null, "sapka${s.az}")
        val hedef = RectF(-bcx, -bcy, sw - bcx, sh - bcy)
        // Alın gölgesi: bandın hemen altına yumuşak koyuluk
        val gBoya = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG).apply {
            color = Color.argb(69, 0, 0, 0); maskFilter = BlurMaskFilter(max(2f, genislik * 0.04f), BlurMaskFilter.Blur.NORMAL)
        }
        c.save(); c.translate(hx, hy + genislik * 0.05f); c.rotate(yz.roll)
        c.drawBitmap(spr.extractAlpha(), null, hedef, gBoya); c.restore()
        c.save(); c.translate(hx, hy); c.rotate(yz.roll)
        c.drawBitmap(spr, null, hedef, suzgec); c.restore()
    }

    /** Akşam ve gökyüzü varsa kar: rastgele derinlikte taneler, sahne yüzeyinin arkasındakiler görünmez. */
    private fun kar(px: IntArray, a: AnalizSonucu, kos: Float) {
        val w = a.w; val h = a.h
        val uzak = Mat(h, w, CvType.CV_32F, Scalar(0.0)); val yakin = Mat(h, w, CvType.CV_32F, Scalar(0.0))
        val rnd = java.util.Random(11)
        repeat((w * h / 1500 * 0.7).toInt()) {
            val x = rnd.nextFloat() * w; val y = rnd.nextFloat() * h
            val c = rnd.nextFloat().let { it * it * it }
            if (c + 0.03f < a.d(x, y)) return@repeat
            val r = kos * (0.0006f + 0.0028f * c * c)
            val parlak = if (c < 0.6f) 0.35 + 0.45 * c else 0.3
            val uzama = 1f + 0.8f * c
            Imgproc.ellipse(if (c > 0.6f) yakin else uzak, Point(x.toDouble(), y.toDouble()),
                Size(max(1f, r).toDouble(), max(1f, r * uzama).toDouble()), 0.0, 0.0, 360.0, Scalar(parlak), -1, Imgproc.LINE_AA)
        }
        Imgproc.GaussianBlur(uzak, uzak, Size(0.0, 0.0), 0.6)
        Imgproc.GaussianBlur(yakin, yakin, Size(0.0, 0.0), (kos * 0.002).toDouble())
        val u = FloatArray(w * h).also { uzak.get(0, 0, it) }; val y = FloatArray(w * h).also { yakin.get(0, 0, it) }
        uzak.release(); yakin.release()
        for (i in px.indices) {
            val k = (u[i] + y[i]).coerceIn(0f, 0.85f)
            if (k <= 0f) continue
            val c = px[i]
            val r = (((c shr 16) and 255) * (1 - k) + 238 * k).roundToInt()
            val g = (((c shr 8) and 255) * (1 - k) + 242 * k).roundToInt()
            val b = ((c and 255) * (1 - k) + 250 * k).roundToInt()
            px[i] = (0xFF shl 24) or (r shl 16) or (g shl 8) or b
        }
    }

    // ---------------------------------------------------------------- yardımcılar

    /** Görseli istenen yüksekliğe yarıya-yarıya küçültür (tek adımda küçültmenin tırtığı olmaz), renk tonu verir. */
    private fun sprite(src: Bitmap, yuk: Int, ton: Int?, ad: String = src.hashCode().toString()): Bitmap {
        val anahtar = "$ad:$yuk:$ton"
        onbellek[anahtar]?.let { return it }
        var b = src
        val gen = max(1, (yuk.toFloat() * src.width / src.height).roundToInt())
        while (b.height > yuk * 2) b = Bitmap.createScaledBitmap(b, max(1, b.width / 2), max(1, b.height / 2), true)
        b = Bitmap.createScaledBitmap(b, gen, yuk, true)
        if (ton != null) {
            val t = TONLAR[ton]
            val out = Bitmap.createBitmap(b.width, b.height, Bitmap.Config.ARGB_8888)
            val cm = ColorMatrix().apply { setScale(t[0] / 255f * 1.15f, t[1] / 255f * 1.15f, t[2] / 255f * 1.15f, 1f) }
            Canvas(out).drawBitmap(b, 0f, 0f, Paint().apply { colorFilter = ColorMatrixColorFilter(cm) })
            b = out
        }
        if (onbellek.size > 400) onbellek.clear()
        onbellek[anahtar] = b
        return b
    }

    private fun varlikAc(ad: String): Bitmap = assets.open(ad).use {
        BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inPreferredConfig = Bitmap.Config.ARGB_8888 })!!
    }

    companion object {
        val SICAK = floatArrayOf(255f, 196f, 110f)
        val TONLAR = arrayOf(floatArrayOf(255f, 89f, 77f), floatArrayOf(115f, 255f, 128f),
            floatArrayOf(255f, 204f, 89f), floatArrayOf(115f, 166f, 255f))   // kırmızı, yeşil, amber, mavi

        private fun varlik(ctx: Context, ad: String): Bitmap = ctx.assets.open(ad).use {
            BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inPreferredConfig = Bitmap.Config.ARGB_8888 })!!
        }

        /** Çelenk uçlarını saydamlaştır: kesik uç görünmesin. */
        private fun ucYumusat(b: Bitmap, oran: Float = 0.12f): Bitmap {
            val w = b.width; val h = b.height
            val px = IntArray(w * h).also { b.getPixels(it, 0, w, 0, 0, w, h) }
            val k = max(1, (w * oran).toInt())
            for (y in 0 until h) for (x in 0 until w) {
                val f = when { x < k -> x / (k - 1f); x >= w - k -> (w - 1 - x) / (k - 1f); else -> 1f }
                if (f >= 1f) continue
                val c = px[y * w + x]
                px[y * w + x] = ((((c ushr 24) * f).toInt()) shl 24) or (c and 0xFFFFFF)
            }
            return Bitmap.createBitmap(px, w, h, Bitmap.Config.ARGB_8888)
        }

        fun bulanik(src: FloatArray, w: Int, h: Int, kanal: Int, sigma: Double): FloatArray {
            val m = Mat(h, w, CvType.CV_32FC(kanal)); m.put(0, 0, src)
            Imgproc.GaussianBlur(m, m, Size(0.0, 0.0), sigma)
            return FloatArray(src.size).also { m.get(0, 0, it); m.release() }
        }
    }
}

/** Fotoğrafın netliği ve taneciği (Python bulaniklik_tahmin / gurultu_tahmin). */
object Netlik {
    private fun oran(g: Mat, maske: Mat?): Double {
        val l0 = Mat(); val l1 = Mat(); val gb = Mat()
        Imgproc.Laplacian(g, l0, CvType.CV_32F)
        Imgproc.GaussianBlur(g, gb, Size(0.0, 0.0), 1.0)
        Imgproc.Laplacian(gb, l1, CvType.CV_32F)
        fun varyans(m: Mat): Double {
            val ort = MatOfDouble(); val sd = MatOfDouble()
            if (maske != null) Core.meanStdDev(m, ort, sd, maske) else Core.meanStdDev(m, ort, sd)
            return sd.toArray()[0].let { it * it }
        }
        val r = varyans(l1) / max(varyans(l0), 1e-6)
        l0.release(); l1.release(); gb.release()
        return r
    }

    /** Bilinen sigmalarla bulanıklaştırılmış yapay çizgi görüntüsünden oran -> sigma eğrisi. */
    private val egri: List<Pair<Double, Double>> by lazy {
        val rnd = java.util.Random(0)
        val y = Mat(256, 256, CvType.CV_32F, Scalar(0.0))
        repeat(60) {
            Imgproc.line(y, Point(rnd.nextInt(256).toDouble(), rnd.nextInt(256).toDouble()),
                Point(rnd.nextInt(256).toDouble(), rnd.nextInt(256).toDouble()),
                Scalar(60.0 + rnd.nextDouble() * 195), 1 + rnd.nextInt(3), Imgproc.LINE_AA)
        }
        (0..30).map { i ->
            val s = i * 0.1
            val b = if (s > 0) Mat().also { Imgproc.GaussianBlur(y, it, Size(0.0, 0.0), s) } else y
            Pair(oran(b, null), s)
        }.sortedBy { it.first }
    }

    fun tahmin(g: Mat, maske: Mat): Double {
        if (Core.countNonZero(maske) < 50) return 0.0
        val r = oran(g, maske)
        val e = egri
        if (r <= e.first().first) return e.first().second
        if (r >= e.last().first) return e.last().second
        for (i in 1 until e.size) if (r <= e[i].first) {
            val (r0, s0) = e[i - 1]; val (r1, s1) = e[i]
            return s0 + (s1 - s0) * (r - r0) / max(1e-9, r1 - r0)
        }
        return 0.0
    }

    /** Düz bölgelerde yüksek frekans artığının sağlam standart sapması (MAD). */
    fun gurultu(g: Mat): Double {
        val w = g.cols(); val h = g.rows(); val n = w * h
        val gb = Mat(); Imgproc.GaussianBlur(g, gb, Size(0.0, 0.0), 1.2)
        val hp = Mat(); Core.subtract(g, gb, hp)
        val sx = Mat(); val sy = Mat(); val mag = Mat()
        Imgproc.Sobel(g, sx, CvType.CV_32F, 1, 0); Imgproc.Sobel(g, sy, CvType.CV_32F, 0, 1)
        Core.magnitude(sx, sy, mag)
        val hv = FloatArray(n).also { hp.get(0, 0, it) }; val mv = FloatArray(n).also { mag.get(0, 0, it) }
        for (m in listOf(gb, hp, sx, sy, mag)) m.release()
        val adim = max(1, n / 200_000)
        val ornek = (0 until n step adim).map { mv[it] }.sorted()
        val esik = ornek[(ornek.size * 0.4).toInt()]
        val v = (0 until n step adim).filter { mv[it] < esik }.map { hv[it] }
        if (v.size < 20) return 0.0
        val med = v.sorted()[v.size / 2]
        val sap = v.map { kotlin.math.abs(it - med) }.sorted()[v.size / 2]
        return 1.4826 * sap
    }
}
