package app.yilbasisusle

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.cosh
import kotlin.math.exp
import kotlin.math.floor
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

/** Android'den bağımsız geometri (birim testleriyle doğrulanır). Python prototipindeki birlestir6/7 ile aynı mantık. */

/** Birleştirilmiş uzun kenar. aci: 0 = yatay, 90 = dikey (derece). */
data class Kenar(val x1: Float, val y1: Float, val x2: Float, val y2: Float, val uzunluk: Float, val aci: Float)

/** Ampul: (x, y) duyun üst noktası; boy piksel; ton null = sıcak beyaz, 0..3 = renkli. */
data class Ampul(val x: Float, val y: Float, val boy: Float, val ton: Int?, val egim: Float, val parlaklik: Float)

data class Zincir(
    val yol: List<Pair<Float, Float>>,
    val askilar: List<Pair<Float, Float>>,
    val ampuller: List<Ampul>,
    val kalinlik: Float,
    val golge: Boolean,
    val boy: Float,               // ampul taban boyu (askı boyu bundan)
)

object Geometri {
    /**
     * Kısa doğru parçalarını (x1,y1,x2,y2) eş doğrultulu ve uç uca olanlarla birleştirir.
     * Açı farkı <= 3°, dik uzaklık <= 3 px, boşluk <= 0.6*enAz. Uzundan kısaya sıralı döner.
     */
    fun kenarlariBirlestir(parcalar: List<FloatArray>, enAz: Float): List<Kenar> {
        // Uzundan kısaya tek geçişte, aradaki parça henüz gelmediği için iki uç parça ayrı kalabiliyor
        // (A ... C, sonra B). Sayı azalmayana dek birleşmiş parçalar yeniden birleştirilir.
        var simdi = birlestirTek(parcalar, enAz)
        repeat(4) {
            val sonraki = birlestirTek(simdi, enAz)
            if (sonraki.size == simdi.size) return kenarla(sonraki, enAz)
            simdi = sonraki
        }
        return kenarla(simdi, enAz)
    }

    private fun kenarla(b: List<FloatArray>, enAz: Float): List<Kenar> = b.mapNotNull { p ->
        var (x1, y1, x2, y2) = p
        val u = hypot(x2 - x1, y2 - y1)
        if (u < enAz) null else {
            if (x1 > x2) { val tx = x1; val ty = y1; x1 = x2; y1 = y2; x2 = tx; y2 = ty }
            Kenar(x1, y1, x2, y2, u, abs(Math.toDegrees(p[4].toDouble())).toFloat())
        }
    }.sortedByDescending { it.uzunluk }

    private fun birlestirTek(parcalar: List<FloatArray>, enAz: Float): List<FloatArray> {
        val kova = HashMap<Int, MutableList<Int>>()
        val birlesik = ArrayList<FloatArray>()           // x1, y1, x2, y2, aci(rad)
        val ab = Math.toRadians(2.0)
        val kovaSayi = 90
        val sirali = parcalar.filter { hypot(it[2] - it[0], it[3] - it[1]) > enAz * 0.25f }
            .sortedByDescending { hypot(it[2] - it[0], it[3] - it[1]) }
        for (p in sirali) {
            val (x1, y1, x2, y2) = p.map { it.toDouble() }
            var a = atan2(y2 - y1, x2 - x1)
            if (a < -PI / 2) a += PI else if (a >= PI / 2) a -= PI
            val ka = Math.floorMod(floor(a / ab).toInt(), kovaSayi)
            var tamam = false
            dongu@ for (da in -2..2) {
                for (i in kova[Math.floorMod(ka + da, kovaSayi)] ?: continue) {
                    val b = birlesik[i]
                    val ba = b[4].toDouble()
                    val d = abs(a - ba)
                    if (min(d, PI - d) > Math.toRadians(3.0)) continue
                    val vx = cos(ba); val vy = sin(ba)
                    val dik = max(abs((x1 - b[0]) * vy - (y1 - b[1]) * vx), abs((x2 - b[0]) * vy - (y2 - b[1]) * vx))
                    if (dik > 3.0) continue
                    val t1 = (b[2] - b[0]) * vx + (b[3] - b[1]) * vy
                    val t0lo = min(0.0, t1); val t0hi = max(0.0, t1)
                    val s1 = (x1 - b[0]) * vx + (y1 - b[1]) * vy
                    val s2 = (x2 - b[0]) * vx + (y2 - b[1]) * vy
                    val slo = min(s1, s2); val shi = max(s1, s2)
                    if (slo > t0hi + enAz * 0.6 || shi < t0lo - enAz * 0.6) continue
                    val lo = min(t0lo, slo); val hi = max(t0hi, shi)
                    val bx = b[0]; val by = b[1]
                    b[0] = (bx + lo * vx).toFloat(); b[1] = (by + lo * vy).toFloat()
                    b[2] = (bx + hi * vx).toFloat(); b[3] = (by + hi * vy).toFloat()
                    tamam = true
                    break@dongu
                }
            }
            if (!tamam) {
                kova.getOrPut(ka) { mutableListOf() }.add(birlesik.size)
                birlesik.add(floatArrayOf(x1.toFloat(), y1.toFloat(), x2.toFloat(), y2.toFloat(), a.toFloat()))
            }
        }
        return birlesik
    }

    /** Kenar boyunca eşit aralıklı noktalar. */
    fun ornekle(k: Kenar, adim: Float): List<Pair<Float, Float>> {
        val n = max(2, (k.uzunluk / adim).toInt())
        return (0..n).map { i -> val t = i.toFloat() / n; Pair(k.x1 + (k.x2 - k.x1) * t, k.y1 + (k.y2 - k.y1) * t) }
    }

    /**
     * Bağlantı noktalarından asılı, aralarda sarkan ışık zinciri (festoon).
     * gizli(x, y): o noktada önde bir cisim varsa true (ampul çizilmez).
     */
    fun festoon(
        x1: Float, y1: Float, x2: Float, y2: Float, kos: Float, olc: Float, rnd: java.util.Random,
        tonlar: List<Int>? = null, gergin: Boolean = false, golge: Boolean = true, sarkmaOran: Float = 0.13f,
        gizli: (Float, Float) -> Boolean = { _, _ -> false },
    ): Zincir {
        val u = hypot(x2 - x1, y2 - y1)
        val aralik = kos * 0.075f * olc
        val nAralik = max(1, (u / aralik).roundToInt())
        val boy = kos * 0.013f * olc
        val adim = max(boy * 1.25f, kos * 0.012f * olc)
        val kalinlik = max(0.7f, kos * 0.0009f * olc)
        val yol = ArrayList<Pair<Float, Float>>()
        val askilar = ArrayList<Pair<Float, Float>>()
        val c11 = cosh(1.1)
        for (k in 0 until nAralik) {
            val ax = x1 + (x2 - x1) * k / nAralik; val ay = y1 + (y2 - y1) * k / nAralik
            val bx = x1 + (x2 - x1) * (k + 1) / nAralik; val by = y1 + (y2 - y1) * (k + 1) / nAralik
            askilar.add(Pair(ax, ay))
            val sark = if (gergin) 0f else hypot(bx - ax, by - ay) * sarkmaOran * (0.85f + 0.3f * rnd.nextFloat())
            for (i in (if (k == 0) 0 else 1)..39) {
                val t = i / 39.0
                val e = ((cosh(2.2 * (t - 0.5)) - c11) / (1 - c11)).toFloat()
                yol.add(Pair((ax + (bx - ax) * t).toFloat(), (ay + (by - ay) * t).toFloat() + sark * e))
            }
        }
        askilar.add(Pair(x2, y2))
        // Askıda keskin V yerine yumuşak dönüş: y koordinatına küçük Gauss yumuşatma
        if (!gergin && yol.size > 9) {
            val ag = (-4..4).map { exp(-0.5 * (it / 1.6) * (it / 1.6)) }
            val top = ag.sum()
            val ys = yol.map { it.second }
            for (i in 4 until yol.size - 4) {
                var s = 0.0
                for (j in -4..4) s += ag[j + 4] * ys[i + j]
                yol[i] = Pair(yol[i].first, (s / top).toFloat())
            }
        }
        // Ampulleri yay uzunluğuna göre eşit diz
        val yay = FloatArray(yol.size)
        for (i in 1 until yol.size) yay[i] = yay[i - 1] + hypot(yol[i].first - yol[i - 1].first, yol[i].second - yol[i - 1].second)
        val ampuller = ArrayList<Ampul>()
        var s = adim * 0.5f
        var sira = 0
        var j = 1
        while (s < yay.last()) {
            while (j < yay.size - 1 && yay[j] < s) j++
            val t = (s - yay[j - 1]) / max(1e-6f, yay[j] - yay[j - 1])
            val x = yol[j - 1].first + (yol[j].first - yol[j - 1].first) * t
            val y = yol[j - 1].second + (yol[j].second - yol[j - 1].second) * t
            if (!gizli(x, y + boy * 0.5f)) {
                ampuller.add(Ampul(x, y, boy * (0.92f + 0.16f * rnd.nextFloat()), tonlar?.get(sira % tonlar.size),
                    -7f + 14f * rnd.nextFloat(), 0.8f + 0.2f * rnd.nextFloat()))
            }
            sira++
            s += adim
        }
        return Zincir(yol, askilar, ampuller, kalinlik, golge, boy)
    }

    /** Noktanın çoklu çizgiye uzaklığı. */
    fun uzaklik(px: Float, py: Float, yol: List<Pair<Float, Float>>): Float {
        var en = Float.MAX_VALUE
        for (i in 1 until yol.size) {
            val (ax, ay) = yol[i - 1]; val (bx, by) = yol[i]
            val dx = bx - ax; val dy = by - ay
            val l2 = dx * dx + dy * dy
            val t = if (l2 == 0f) 0f else (((px - ax) * dx + (py - ay) * dy) / l2).coerceIn(0f, 1f)
            en = min(en, hypot(px - (ax + t * dx), py - (ay + t * dy)))
        }
        return en
    }
}
