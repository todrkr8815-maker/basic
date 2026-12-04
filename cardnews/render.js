// 사용법: node cardnews/render.js cardnews/006-pork-cuts-map
// 폴더 안 cards.html 의 .card 를 1080×1080 PNG 로 하나씩 저장 (out/01.png ...)
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");

(async () => {
  const dir = path.resolve(process.argv[2]);
  const scale = Number(process.argv[3] || 1);
  const outDir = path.join(dir, "out");
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1080 }, deviceScaleFactor: scale });
  await page.goto("file://" + path.join(dir, "cards.html"));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  const cards = await page.$$(".card");
  for (let i = 0; i < cards.length; i++) {
    const f = path.join(outDir, String(i + 1).padStart(2, "0") + ".png");
    await cards[i].screenshot({ path: f });
    console.log(f);
  }
  await browser.close();
})();
