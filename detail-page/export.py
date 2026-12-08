#!/usr/bin/env python3
"""섹션별 최종 이미지 내보내기 (사용자가 요청할 때만 실행).

사용법:  python3 detail-page/export.py <제품> [--force]
결과:    products/<제품>/export/01_메인.jpg … + <제품>_상세페이지.zip

- viewport 860px, device_scale_factor=2 → 가로 1720px
- 전체 페이지 한 장 캡처 금지 → .page 직계 자식을 하나씩 캡처
- .page 직계 <img>(GIF 등)는 원본 파일을 그대로 복사 (재저장하면 애니메이션 소실)
- PNG → 흰 배경 합성 → JPG(quality 92)
- "입력 필요"나 필수 사진 자리가 남아 있으면 멈춤 (--force 로 무시)
"""
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent

CAPTURE_JS = r"""
const { chromium } = require('playwright');
(async () => {
  const [url, outDir, force] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 860, height: 1200 }, deviceScaleFactor: 2 });
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  const left = await page.evaluate(() => ({
    need: [...document.querySelectorAll('.page .need')].map(e => e.textContent),
    ph: [...document.querySelectorAll('.page .ph:not(.opt)')].map(e => e.querySelector('code')?.textContent),
  }));
  if ((left.need.length || left.ph.length) && force !== '1') {
    console.log(JSON.stringify({ blocked: left }));
    await browser.close();
    return;
  }
  await page.addStyleTag({ content: '.pv{display:none!important} .ph.opt{display:none!important}' });
  await page.evaluate(() => { document.documentElement.style.zoom = 1; });
  const kids = await page.$$('.page > *');
  const out = [];
  let n = 0;
  for (const el of kids) {
    const info = await el.evaluate(e => ({
      tag: e.tagName, label: e.dataset.label || '', src: e.getAttribute('src') || '',
      skip: e.classList.contains('line') || e.classList.contains('opt') || getComputedStyle(e).display === 'none',
    }));
    if (info.skip) continue;
    n += 1;
    if (info.tag === 'IMG') { out.push({ n, ...info, kind: 'copy' }); continue; }
    const png = `${outDir}/${String(n).padStart(2, '0')}.png`;
    await el.screenshot({ path: png });
    out.push({ n, ...info, kind: 'shot', png });
  }
  console.log(JSON.stringify({ items: out }));
  await browser.close();
})();
"""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    slug, force = args[0], "--force" in sys.argv
    pdir = HERE / "products" / slug
    dist = pdir / "dist" / "index.html"
    if not dist.exists():
        raise SystemExit("먼저 build.py를 실행하세요")
    out = pdir / "export"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        js = Path(tmp) / "capture.js"
        js.write_text(CAPTURE_JS)
        res = subprocess.run(["node", str(js), dist.as_uri(), tmp, "1" if force else "0"],
                             capture_output=True, text=True, cwd=tmp)
        if res.returncode:
            raise SystemExit(res.stderr)
        data = json.loads(res.stdout.strip().splitlines()[-1])
        if "blocked" in data:
            b = data["blocked"]
            print("아직 채워지지 않은 곳이 있어 내보내지 않았습니다 (--force 로 무시 가능)")
            for t in b["need"]:
                print("  글:", t)
            for t in b["ph"]:
                print("  사진:", t)
            sys.exit(1)
        files = []
        for it in data["items"]:
            name = f'{it["n"]:02d}_{it["label"] or "섹션"}'
            if it["kind"] == "copy":
                src = dist.parent / it["src"]
                if src.suffix.lower() == ".gif":
                    dst = out / f"{name}.gif"
                    shutil.copyfile(src, dst)  # GIF는 원본 그대로 (재저장하면 애니메이션 소실)
                else:  # 정지 사진은 다른 섹션처럼 가로 1720 JPG로 맞춤
                    im = Image.open(src).convert("RGB")
                    if im.width != 1720:
                        im = im.resize((1720, round(im.height * 1720 / im.width)), Image.LANCZOS)
                    dst = out / f"{name}.jpg"
                    im.save(dst, quality=92)
            else:
                im = Image.open(it["png"]).convert("RGBA")
                bg = Image.new("RGB", im.size, "white")
                bg.paste(im, mask=im.split()[3])
                dst = out / f"{name}.jpg"
                bg.save(dst, quality=92)
            files.append(dst)
            print(dst.name, Image.open(dst).size)
    zp = out / f"{slug}_상세페이지.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.name)
    print(f"ZIP: {zp}")


if __name__ == "__main__":
    main()
