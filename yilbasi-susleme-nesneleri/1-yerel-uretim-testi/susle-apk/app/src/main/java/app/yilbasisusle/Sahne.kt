package app.yilbasisusle

import org.opencv.core.Core
import org.opencv.core.CvType
import org.opencv.core.Mat
import org.opencv.core.MatOfPoint
import org.opencv.core.Point
import org.opencv.core.Scalar
import org.opencv.core.Size
import org.opencv.imgproc.Imgproc
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

data class Celenk(val x1: Float, val y1: Float, val x2: Float, val y2: Float, val kalinlik: Float)
data class Hediye(val x: Float, val y: Float, val genislik: Float)
data class Sapka(val yuz: Yuz, val az: Int)

/** Bir fotoğrafın süs listesi. Dokunarak silme/ekleme bu listeyi değiştirir; çizim her seferinde listeden yapılır. */
class Sahne(
    val zincirler: MutableList<Zincir>, val celenkler: MutableList<Celenk>,
    val hediyeler: MutableList<Hediye>, val sapkalar: MutableList<Sapka>,
    val gokyuzu: Boolean, val gemiVar: Boolean, val kos: Float,
) {
    private val geriAl = ArrayDeque<() -> Unit>()

    /** Süse dokunulduysa siler, boşluğa dokunulduysa hediye ekler. Açıklama döner. */
    fun dokun(x: Float, y: Float, a: AnalizSonucu): String {
        val esik = max(kos * 0.02f, 12f)
        sapkalar.indexOfFirst { hypot(x - it.yuz.alinX, y - (it.yuz.alinY - it.yuz.genislik * 0.4f)) < it.yuz.genislik * 0.9f }
            .takeIf { it >= 0 }?.let { i -> val s = sapkalar.removeAt(i); geriAl.addLast { sapkalar.add(i, s) }; return "Şapka kaldırıldı" }
        hediyeler.indexOfFirst { x in it.x - it.genislik / 2..it.x + it.genislik / 2 && y in it.y - it.genislik..it.y }
            .takeIf { it >= 0 }?.let { i -> val s = hediyeler.removeAt(i); geriAl.addLast { hediyeler.add(i, s) }; return "Hediye kaldırıldı" }
        val enYakin = zincirler.withIndex().minByOrNull { Geometri.uzaklik(x, y, it.value.yol) }
        if (enYakin != null && Geometri.uzaklik(x, y, enYakin.value.yol) < max(esik, enYakin.value.ampuller.firstOrNull()?.boy ?: 0f)) {
            val i = enYakin.index; val z = zincirler.removeAt(i); geriAl.addLast { zincirler.add(i, z) }; return "Işık zinciri kaldırıldı"
        }
        celenkler.indexOfFirst { Geometri.uzaklik(x, y, listOf(Pair(it.x1, it.y1), Pair(it.x2, it.y2))) < max(esik, it.kalinlik) }
            .takeIf { it >= 0 }?.let { i -> val s = celenkler.removeAt(i); geriAl.addLast { celenkler.add(i, s) }; return "Çelenk kaldırıldı" }
        val olc = 0.45f + 1.3f * a.d(x, y)
        val h = Hediye(x, y, kos * 0.07f * olc)
        hediyeler.add(h); geriAl.addLast { hediyeler.remove(h) }
        return "Hediye kondu"
    }

    fun geriAl(): Boolean = geriAl.removeLastOrNull()?.let { it(); true } ?: false
}

object SahneKurucu {
    fun kur(a: AnalizSonucu, tohum: Long = 7): Sahne {
        val w = a.w; val h = a.h
        val kos = hypot(w.toFloat(), h.toFloat())
        val rnd = java.util.Random(tohum)

        // --- Maskeler (OpenCV)
        val gemi = Mat(h, w, CvType.CV_8U); val insan = Mat(h, w, CvType.CV_8U)
        val gb = ByteArray(w * h); val ib = ByteArray(w * h)
        for (i in 0 until w * h) { val k = a.kategori[i].toInt(); if (k == 4) gb[i] = 1; if (k == 15) ib[i] = 1 }
        gemi.put(0, 0, gb); insan.put(0, 0, ib)
        val et = Mat(); val st = Mat(); val mrk = Mat()
        val n = Imgproc.connectedComponentsWithStats(gemi, et, st, mrk, 8)
        var gemiAlan = 0.0; var enBuyuk = -1
        for (i in 1 until n) { val ar = st.get(i, Imgproc.CC_STAT_AREA)[0]; if (ar > gemiAlan) { gemiAlan = ar; enBuyuk = i } }
        val gemiVar = gemiAlan / (w * h) > 0.02
        val govde = Mat(h, w, CvType.CV_8U, Scalar(0.0))
        var ust = 0; var xlo = 0; var xhi = 0
        if (gemiVar) {
            val etiket = IntArray(w * h); et.get(0, 0, etiket)
            val ys = ArrayList<Int>(); val xs = ArrayList<Int>()
            val gm = ByteArray(w * h)
            for (i in 0 until w * h) if (etiket[i] == enBuyuk) { gm[i] = 1; if (i % 7 == 0) { ys.add(i / w); xs.add(i % w) } }
            ys.sort(); xs.sort()
            fun yuzde(l: List<Int>, p: Double) = l[((l.size - 1) * p).toInt()]
            val su = yuzde(ys, 0.92); ust = yuzde(ys, 0.02); xlo = yuzde(xs, 0.01); xhi = yuzde(xs, 0.99)
            val gmM = Mat(h, w, CvType.CV_8U); gmM.put(0, 0, gm)
            val r = max(3, (kos * 0.012f).toInt())
            Imgproc.dilate(gmM, govde, Imgproc.getStructuringElement(Imgproc.MORPH_RECT, Size(r.toDouble(), r.toDouble())))
            if (su < h) govde.submat(su, h, 0, w).setTo(Scalar(0.0))
        } else {
            govde.setTo(Scalar(1.0))
            govde.submat((h * 0.9).toInt(), h, 0, w).setTo(Scalar(0.0))
        }
        val insanG = Mat(); Imgproc.dilate(insan, insanG, Imgproc.getStructuringElement(Imgproc.MORPH_RECT, Size(21.0, 21.0)))
        val govdeB = ByteArray(w * h); govde.get(0, 0, govdeB)
        val insanB = ByteArray(w * h); insanG.get(0, 0, insanB)
        fun govdede(x: Float, y: Float): Boolean {
            val i = y.toInt().coerceIn(0, h - 1) * w + x.toInt().coerceIn(0, w - 1); return govdeB[i] > 0 && insanB[i].toInt() == 0
        }
        fun halatta(x: Float, y: Float): Boolean {
            val i = y.toInt().coerceIn(0, h - 1) * w + x.toInt().coerceIn(0, w - 1)
            return gemiVar && y < ust && x >= xlo && x <= xhi && insanB[i].toInt() == 0
        }
        val dolu = Mat(h, w, CvType.CV_8U, Scalar(0.0))
        val doluB = ByteArray(w * h)
        fun doluOran(pts: List<Pair<Float, Float>>): Float {
            dolu.get(0, 0, doluB)
            return pts.count { (x, y) -> doluB[y.toInt().coerceIn(0, h - 1) * w + x.toInt().coerceIn(0, w - 1)] > 0 }.toFloat() / pts.size
        }

        // --- Çelenk için arkası sade mi (Canny kenar yoğunluğu)
        val canny = Mat(); Imgproc.Canny(a.gri, canny, 60.0, 160.0)
        fun sade(x1: Float, y1: Float, x2: Float, y2: Float, kal: Float): Boolean {
            val m = Mat(h, w, CvType.CV_8U, Scalar(0.0))
            Imgproc.line(m, Point(x1.toDouble(), y1.toDouble()), Point(x2.toDouble(), y2.toDouble()), Scalar(255.0), max(2, kal.toInt()))
            val alan = Core.countNonZero(m)
            val kesisim = Mat(); Core.bitwise_and(m, canny, kesisim)
            return alan > 0 && Core.countNonZero(kesisim).toFloat() / alan < 0.06f
        }

        // --- Gökyüzü görünüyor mu (akşam karı için)
        var parlakUzak = 0; var toplam = 0
        val griB = ByteArray(w * h); a.gri.get(0, 0, griB)
        for (y in 0 until (h * 0.35).toInt() step 2) for (x in 0 until w step 2) {
            toplam++
            if ((griB[y * w + x].toInt() and 0xFF) > 120 && a.derinlik[y * w + x] < 0.12f) parlakUzak++
        }
        val gokyuzu = parlakUzak.toFloat() / max(1, toplam) > 0.15f

        // --- Süsleri seç
        val zincirler = ArrayList<Zincir>(); val celenkler = ArrayList<Celenk>()
        var yatay = 0; var halat = 0
        for (k in a.kenarlar) {
            val pts = Geometri.ornekle(k, kos * 0.005f)
            if (doluOran(pts) > 0.2f) continue
            val dk = pts.map { a.d(it.first, it.second) }.sorted()[pts.size / 2]
            val olc = 0.45f + 1.3f * dk
            val gizli: (Float, Float) -> Boolean = { x, y -> a.d(x, y) - dk > 0.08f }
            val zeminde = !gemiVar && min(k.y1, k.y2) > h * 0.7f
            when {
                k.aci < 12 && !zeminde && yatay < 7 && k.uzunluk > kos * 0.10f &&
                    pts.count { govdede(it.first, it.second) } > pts.size * 0.8f -> {
                    val kal = kos * 0.016f * olc
                    if (celenkler.size < 2 && k.uzunluk > kos * 0.16f && sade(k.x1, k.y1 - kal * 0.3f, k.x2, k.y2 - kal * 0.3f, kal))
                        celenkler.add(Celenk(k.x1, k.y1 - kal * 0.3f, k.x2, k.y2 - kal * 0.3f, kal))
                    zincirler.add(Geometri.festoon(k.x1, k.y1, k.x2, k.y2, kos, olc, rnd, gizli = gizli))
                    yatay++
                }
                k.aci > 20 && k.aci < 80 && halat < 8 && k.uzunluk > kos * 0.08f &&
                    pts.count { halatta(it.first, it.second) } > pts.size * 0.7f -> {
                    zincirler.add(Geometri.festoon(k.x1, k.y1, k.x2, k.y2, kos, olc * 0.8f, rnd,
                        tonlar = listOf(0, 1, 2, 3), gergin = true, golge = false, gizli = gizli))
                    halat++
                }
                else -> continue
            }
            val mp = MatOfPoint(*pts.map { Point(it.first.toDouble(), it.second.toDouble()) }.toTypedArray())
            Imgproc.polylines(dolu, listOf(mp), false, Scalar(255.0), max(1, (kos * 0.035f * olc).roundToInt()))
        }
        val sapkalar = a.yuzler.filter { it.genislik >= 18f }
            .map { Sapka(it, Math.floorMod(((90 - it.yaw) / 15f).roundToInt() * 15, 360)) }.toMutableList()
        return Sahne(zincirler, celenkler, ArrayList(), sapkalar, gokyuzu, gemiVar, kos)
    }
}

@Suppress("unused")
private fun Float.yakin(b: Float) = abs(this - b) < 1e-3f
