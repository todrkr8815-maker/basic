#!/usr/bin/env python3
"""영상(mov·mp4) → 상세페이지용 GIF.

- 가로 860px, 세로 4:5로 자름 (위치는 --y 0~1, 0=위 1=아래)
- 아래에 흰 띠 + 단계 문구 (고기를 글자가 가리지 않게)
- 공용 팔레트(96색, 디더 없음)로 4MB 안팎에 맞춤
사용법:
  python3 video_gif.py IN.mov OUT.gif --step 1 --text "통 목전지를<br>3mm로 썰어요" [--y 0.5] [--fps 8] [--speed 1.0] [--max 8]
"""
import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

HERE = Path(__file__).resolve().parent
FONT = HERE / "common" / "fonts" / "Pretendard-Bold.otf"
FONT_B = HERE / "common" / "fonts" / "Pretendard-Black.otf"
W, VH = 860, 1075          # 4:5 영상 부분
RED, INK = (216, 27, 32), (17, 17, 17)


def meat_red(im, sat, lo=14):
    """칙칙한 생고기(보라·회색빛)만 골라 정육 사진 같은 선홍색으로 맞춤.
    sat: 고기 채도를 몇 배로 (3.4 = 보통, 4.5 = 얼어서 허연 고기). lo: 이 채도 아래(흰 지방·도마·스테인리스)는 거의 안 건드림.
    색상은 빨강 쪽으로 75% 당기고, 조금 어둡게 해서 깊은 붉은색으로. 파란 장갑·통은 그대로."""
    import numpy as np
    from PIL import ImageFilter
    hsv = np.asarray(im.convert("HSV")).astype(np.float32)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    hd = np.where(h >= 128, h - 256, h)                          # 0 = 빨강, 음수 = 보라·자주
    band = np.clip(1 - (np.abs(hd) - 22) / 18, 0, 1)
    band = np.maximum(band, ((hd < -22) & (hd > -75)) * 1.0)
    w = np.clip((s - lo) / (22 if lo < 12 else 30), 0, 1) * band
    w = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) / 255
    h = np.mod(hd + (3 - hd) * 0.75 * w, 256)
    s = np.clip(s * (1 + (sat - 1) * w), 0, 255)
    v = np.clip(v * (1 - 0.18 * w), 0, 255)
    return Image.fromarray(np.stack([h, s, v], -1).astype(np.uint8), "HSV").convert("RGB")


def band(step, text):
    lines = [s.strip() for s in re.split(r"<br\s*/?>", text) if s.strip()]
    f, fs = ImageFont.truetype(str(FONT), 32), ImageFont.truetype(str(FONT_B), 26)
    lh, top = 46, 34
    h = top + 40 + lh * len(lines) + 34
    im = Image.new("RGB", (W, h), "white")
    d = ImageDraw.Draw(im)
    lab = f"STEP {step}"
    d.text(((W - fs.getlength(lab)) / 2, top), lab, font=fs, fill=RED)
    y = top + 44
    for l in lines:
        d.text(((W - f.getlength(l)) / 2, y), l, font=f, fill=INK)
        y += lh
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--step", default="1"); ap.add_argument("--text", default="")
    ap.add_argument("--y", type=float, default=0.5)
    ap.add_argument("--fps", type=float, default=5)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--max", type=float, default=8, help="최대 초 (원본 기준)")
    ap.add_argument("--colors", type=int, default=96)
    ap.add_argument("--lossy", type=int, default=110)
    ap.add_argument("--red", type=float, default=0.0, help="고기 붉은 기 올리기 (0.1 = 10%%)")
    ap.add_argument("--meat", type=float, default=0.0, help="칙칙한 고기만 정육 사진 색으로 (채도 배수: 3.4 보통, 4.5 언 고기)")
    ap.add_argument("--meat-lo", type=float, default=14, help="--meat가 건드리지 않을 채도 (얼어서 허연 고기는 8)")
    ap.add_argument("--scale", type=float, default=1.0, help="영상 크기 (0.5 = 절반, 가로 860 흰 바탕 가운데)")
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        # 회전 정보는 ffmpeg가 자동 반영. 가로 860에 맞춘 뒤 4:5보다 길면 4:5로 자름 (가로 영상·GIF는 그대로)
        vf = (f"setpts=PTS/{a.speed},fps={a.fps},scale={W}:-2:flags=lanczos,"
              f"crop={W}:'min(ih,{VH})':0:'(ih-min(ih,{VH}))*{a.y}'")
        # 정지 사진(jpg·png·webp 1장)도 받음 → 1프레임 GIF (움직이는 원본이 오면 같은 명령으로 교체)
        still = Path(a.src).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and \
            getattr(Image.open(a.src), "n_frames", 1) == 1
        inp = ["-i", a.src, "-frames:v", "1"] if still else ["-t", str(a.max), "-i", a.src]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *inp,
                        "-vf", vf.split(",", 2)[2] if still else vf, "-an", f"{tmp}/f%04d.png"], check=True)
        frames = sorted(Path(tmp).glob("f*.png"))
        b = band(a.step, a.text) if a.text else None
        fh = Image.open(frames[0]).height
        vw, vh = round(W * a.scale), round(fh * a.scale)
        H = vh + (b.height if b else 0)
        rgb = []
        for p in frames:
            im = Image.new("RGB", (W, H), "white")
            fr = Image.open(p).convert("RGB")
            if a.red:  # 채도 + 빨강 채널을 조금 올림 (흰 비계·흰 띠는 거의 그대로)
                fr = ImageEnhance.Color(fr).enhance(1 + a.red * 1.5)
                r, g, b_ = fr.split()
                fr = Image.merge("RGB", (r.point(lambda v: min(255, round(v * (1 + a.red * 0.5)))), g, b_))
            if a.meat:
                fr = meat_red(fr, a.meat, a.meat_lo)
            if a.scale != 1:
                fr = fr.resize((vw, vh), Image.LANCZOS)
            im.paste(fr, ((W - vw) // 2, 0))
            if b:
                im.paste(b, (0, vh))
            rgb.append(im)
        # 공용 팔레트: 프레임 몇 장을 이어 붙여 한 번에 색을 뽑음
        pick = rgb[:: max(1, len(rgb) // 6)][:6]
        sheet = Image.new("RGB", (W, H * len(pick)))
        for i, im in enumerate(pick):
            sheet.paste(im, (0, H * i))
        q = sheet.quantize(colors=a.colors - 3, method=Image.MEDIANCUT)
        # 흰 띠가 누렇게 뭉개지지 않게 흰색·빨강·검정을 팔레트에 그대로 박아 둠
        base = q.getpalette()[: (a.colors - 3) * 3]
        # 거의 흰색(누르스름한 흰색 포함)은 순백으로 — gifsicle 손실 압축이 흰 바탕을 미색으로 바꾸지 못하게
        for i in range(0, len(base), 3):
            if min(base[i:i + 3]) >= 238:
                base[i:i + 3] = [255, 255, 255]
        colors = base + [255, 255, 255, *RED, *INK]
        pal = Image.new("P", (1, 1))
        pal.putpalette(colors + [0] * (768 - len(colors)))
        out = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in rgb]
        dur = round(1000 / a.fps)
        out[0].save(a.out, save_all=True, append_images=out[1:], duration=dur, loop=0, optimize=True)
    # gifsicle이 있으면 손실 압축으로 한 번 더 줄임 (apt-get install gifsicle)
    if shutil.which("gifsicle"):
        subprocess.run(["gifsicle", "-O3", f"--lossy={a.lossy}", "-b", a.out], check=True,
                       stderr=subprocess.DEVNULL)
    size = Path(a.out).stat().st_size / 1024 / 1024
    print(f"{a.out}: {len(out)}프레임, {W}x{H}, {size:.1f}MB")


if __name__ == "__main__":
    main()
