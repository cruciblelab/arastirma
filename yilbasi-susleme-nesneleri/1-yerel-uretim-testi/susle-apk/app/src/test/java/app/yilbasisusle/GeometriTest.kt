package app.yilbasisusle

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

class GeometriTest {
    @Test fun ucUcaParcalarTekKenarOlur() {
        val parcalar = listOf(floatArrayOf(0f, 100f, 200f, 100.5f), floatArrayOf(230f, 100.5f, 400f, 101f), floatArrayOf(410f, 101f, 600f, 101.5f))
        val k = Geometri.kenarlariBirlestir(parcalar, 100f)
        assertEquals(1, k.size)
        assertTrue(k[0].uzunluk > 590f)
        assertTrue(k[0].aci < 2f)
    }

    @Test fun ayriKenarlarBirlesmez() {
        val parcalar = listOf(floatArrayOf(0f, 100f, 300f, 100f), floatArrayOf(0f, 200f, 300f, 200f), floatArrayOf(500f, 0f, 500f, 300f))
        val k = Geometri.kenarlariBirlestir(parcalar, 100f)
        assertEquals(3, k.size)
        assertTrue(k.any { it.aci > 88f })
    }

    @Test fun tersYonluParcaBirlesir() {
        // Python'da bulunan hata: kayıtlı kenar yönü ters olunca birleşme kaçıyordu
        val parcalar = listOf(floatArrayOf(300f, 50f, 0f, 50f), floatArrayOf(320f, 50f, 500f, 50.3f))
        assertEquals(1, Geometri.kenarlariBirlestir(parcalar, 100f).size)
    }

    @Test fun zincirSarkarVeAskilardanGecer() {
        val z = Geometri.festoon(0f, 100f, 600f, 100f, 1000f, 1f, java.util.Random(7))
        // Askı sayısı: 600 / 75 = 8 aralık -> 9 askı
        assertEquals(9, z.askilar.size)
        // Sarkma: yol askı hizasının altına iner, üstüne çıkmaz
        assertTrue(z.yol.maxOf { it.second } > 103f)
        assertTrue(z.yol.minOf { it.second } >= 99.5f)
        // Ampuller eşit aralıklı ve hepsi kablonun yakınında
        assertTrue(z.ampuller.size in 30..60)
        for (a in z.ampuller) assertTrue(Geometri.uzaklik(a.x, a.y, z.yol) < 1f)
    }

    @Test fun gerginZincirDuzKalir() {
        val z = Geometri.festoon(0f, 0f, 400f, 300f, 1000f, 1f, java.util.Random(1), tonlar = listOf(0, 1, 2, 3), gergin = true)
        for ((x, y) in z.yol) assertTrue(abs(y - x * 0.75f) < 0.5f)
        assertTrue(z.ampuller.all { it.ton != null })
    }

    @Test fun gizlenenAmpulCizilmez() {
        val z = Geometri.festoon(0f, 100f, 600f, 100f, 1000f, 1f, java.util.Random(7)) { x, _ -> x in 200f..300f }
        assertTrue(z.ampuller.none { it.x in 201f..299f })
    }

    @Test fun ayniTohumAyniSonuc() {
        val a = Geometri.festoon(0f, 100f, 600f, 100f, 1000f, 1f, java.util.Random(7))
        val b = Geometri.festoon(0f, 100f, 600f, 100f, 1000f, 1f, java.util.Random(7))
        assertEquals(a, b)
    }
}
