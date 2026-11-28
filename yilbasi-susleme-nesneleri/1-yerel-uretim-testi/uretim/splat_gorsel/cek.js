// Ekransız Chromium'da cizici.html'i açar, her açıdan şeffaf PNG kaydeder.
// Kullanım: node cek.js <sunucu_adresi/cizici.html> <veri.bin adresi> <cikti_klasoru> [adim_derece] [yukseklikler]
// Örnek: node cek.js http://127.0.0.1:8765/cizici.html sapka.bin cikti 15 0,20
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const [sayfaAdres, veri, cikti, adimS = '15', yukS = '0,20'] = process.argv.slice(2);
  const adim = Number(adimS), yukseklikler = yukS.split(',').map(Number);
  fs.mkdirSync(cikti, { recursive: true });
  const tarayici = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const sayfa = await tarayici.newPage({ viewport: { width: 768, height: 768 } });
  sayfa.on('pageerror', h => console.error('sayfa hatası:', h.message));
  await sayfa.goto(`${sayfaAdres}?veri=${encodeURIComponent(veri)}`);
  const n = await sayfa.evaluate(() => window.hazir);
  console.log(`${n} Gaussian yüklendi`);
  for (const yuk of yukseklikler) {
    for (let az = 0; az < 360; az += adim) {
      const t = Date.now();
      const url = await sayfa.evaluate(([a, e]) => window.ciz(a, e), [az, yuk]);
      const dosya = path.join(cikti, `az${String(az).padStart(3, '0')}_y${yuk}.png`);
      fs.writeFileSync(dosya, Buffer.from(url.split(',')[1], 'base64'));
      if (az === 0) console.log(`y${yuk} ilk kare ${Date.now() - t} ms`);
    }
  }
  await tarayici.close();
})();
