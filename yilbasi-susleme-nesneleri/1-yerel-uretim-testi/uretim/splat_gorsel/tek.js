// İstenen açılardan tek tek çizim: işler JSON dosyasından okunur.
// Kullanım: node tek.js <sunucu_adresi/cizici.html> <isler.json>
// isler.json: [{"veri": "sapka.bin", "az": 90, "yuk": 10, "cikti": "/yol/a.png"}, ...]
const fs = require('fs');
const { chromium } = require('playwright');

(async () => {
  const [sayfaAdres, islerYolu] = process.argv.slice(2);
  const isler = JSON.parse(fs.readFileSync(islerYolu, 'utf8'));
  const tarayici = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const sayfa = await tarayici.newPage({ viewport: { width: 768, height: 768 } });
  sayfa.on('pageerror', h => console.error('sayfa hatası:', h.message));
  let yuklu = null;
  for (const is of isler) {
    if (yuklu !== is.veri) {
      await sayfa.goto(`${sayfaAdres}?veri=${encodeURIComponent(is.veri)}`);
      await sayfa.evaluate(() => window.hazir);
      yuklu = is.veri;
    }
    const url = await sayfa.evaluate(([a, e]) => window.ciz(a, e), [is.az, is.yuk]);
    fs.writeFileSync(is.cikti, Buffer.from(url.split(',')[1], 'base64'));
  }
  await tarayici.close();
})();
