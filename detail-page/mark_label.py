#!/usr/bin/env python3
"""라벨 사진 → 12 섹션 label.jpg (4:3, 빨간 네모 ① 제조일 ② 이력번호).

좌표는 원본(회전 반영 후) 픽셀 기준 x,y,w,h.
  python3 mark_label.py 원본.jpg products/<제품>/img/label.jpg \\
      --crop 140,600,1200,900 --date 305,820,305,60 --trace 515,1130,375,110
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
FONT_B = HERE / "common" / "fonts" / "Pretendard-Black.otf"
RED = (216, 27, 32)
OUT_W = 1720


def box(s):
    return tuple(int(v) for v in s.split(","))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--crop", type=box, required=True, help="x,y,w,h (4:3 권장)")
    ap.add_argument("--date", type=box, help="① 제조일 네모 x,y,w,h")
    ap.add_argument("--trace", type=box, help="② 이력번호 네모 x,y,w,h")
    a = ap.parse_args()
    im = ImageOps.exif_transpose(Image.open(a.src)).convert("RGB")
    cx, cy, cw, ch = a.crop
    im = im.crop((cx, cy, cx + cw, cy + ch))
    k = OUT_W / cw
    im = im.resize((OUT_W, round(ch * k)), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(str(FONT_B), 46)
    for n, b in ((1, a.date), (2, a.trace)):
        if not b:
            continue
        x, y, w, h = b
        x0, y0 = (x - cx) * k - 14, (y - cy) * k - 14
        x1, y1 = x0 + w * k + 28, y0 + h * k + 28
        d.rounded_rectangle((x0, y0, x1, y1), radius=14, outline=RED, width=8)
        r = 34  # 번호 동그라미: 네모 왼쪽 위 모서리
        d.ellipse((x0 - r, y0 - r, x0 + r, y0 + r), fill=RED)
        t = str(n)
        d.text((x0 - f.getlength(t) / 2, y0 - 30), t, font=f, fill="white")
    im.save(a.out, quality=90)
    print(a.out, im.size)


if __name__ == "__main__":
    main()
