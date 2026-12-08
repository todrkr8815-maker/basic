"""깜빡이는 강조 GIF 만들기 (당일출고 GIF, 수치 GIF).

규칙: 흰 바탕, 글자·밑줄이 진한 빨강(216,27,32) ↔ 연한 빨강(255,120,124)으로 깜빡,
별·반짝이 모양 없음, 8프레임, 160ms, colors=32, 가로 1720px.
"""
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT_BLACK = HERE / "common" / "fonts" / "Pretendard-Black.otf"
FONT_BOLD = HERE / "common" / "fonts" / "Pretendard-Bold.otf"

W = 1720
DARK = (216, 27, 32)
LIGHT = (255, 120, 124)
INK = (17, 17, 17)
FRAMES = 8
DURATION = 160


def _lines(text):
    return [s.strip() for s in re.split(r"<br\s*/?>|\n", text or "") if s.strip()]


def _fit(lines, path, size, max_w):
    while size > 40:
        f = ImageFont.truetype(str(path), size)
        if all(f.getlength(l) <= max_w for l in lines):
            return f
        size -= 4
    return ImageFont.truetype(str(path), size)


def blink_gif(out, top, big):
    """top: 검정 윗줄(작게), big: 빨강 깜빡 큰 줄. <br>로 여러 줄."""
    top_l, big_l = _lines(top), _lines(big)
    ft = _fit(top_l, FONT_BOLD, 66, W - 200)
    fb = _fit(big_l, FONT_BLACK, 132, W - 200)
    pad, gap_top, line_gap, ul_gap, ul_h = 110, 34, 26, 22, 12
    th = [ft.getbbox(l) for l in top_l]
    bh = [fb.getbbox(l) for l in big_l]
    top_h = sum(b[3] - b[1] for b in th) + line_gap * max(len(th) - 1, 0)
    big_h = sum(b[3] - b[1] for b in bh) + (line_gap + ul_gap + ul_h) * len(bh)
    H = pad * 2 + top_h + (gap_top if top_l else 0) + big_h
    frames = []
    for i in range(FRAMES):
        k = (1 - math.cos(2 * math.pi * i / FRAMES)) / 2
        col = tuple(round(DARK[c] + (LIGHT[c] - DARK[c]) * k) for c in range(3))
        im = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(im)
        y = pad
        for l, b in zip(top_l, th):
            w = ft.getlength(l)
            d.text(((W - w) / 2, y - b[1]), l, font=ft, fill=INK)
            y += b[3] - b[1] + line_gap
        if top_l:
            y += gap_top - line_gap
        for l, b in zip(big_l, bh):
            w = fb.getlength(l)
            d.text(((W - w) / 2, y - b[1]), l, font=fb, fill=col)
            y += b[3] - b[1] + ul_gap
            d.rectangle([(W - w) / 2, y, (W + w) / 2, y + ul_h], fill=col)
            y += ul_h + line_gap
        frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=32))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(out, save_all=True, append_images=frames[1:],
                   duration=DURATION, loop=0, optimize=False, disposal=1)
    return out


if __name__ == "__main__":
    import sys
    blink_gif(sys.argv[1], sys.argv[2], sys.argv[3])
