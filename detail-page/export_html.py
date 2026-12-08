#!/usr/bin/env python3
"""HTML로 내보내기 (사용자가 요청할 때만 실행).

사용법:  python3 detail-page/export_html.py <제품>
결과:    products/<제품>/export/<제품>_html.zip
  ├─ 상세페이지/index.html   글자가 살아 있는 HTML (img/ fonts/ 포함, 브라우저로 바로 열림)
  └─ 이미지형/index.html     export.py로 만든 섹션 이미지(1720px)를 순서대로 쌓은 HTML
                             → 스마트스토어 등 HTML 입력란용: 이미지를 올린 뒤 src를 그 주소로 바꿈

- 미리보기 전용 막대(aside.pv)와 비어 있는 선택 사진 자리(.ph.opt)는 뺌
- 이미지형은 export.py를 먼저 돌려야 만들어짐
"""
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMG_EXT = {".jpg", ".jpeg", ".png", ".gif"}


def drop_div(html, cls):
    """<div class="cls"> … </div> 를 안쪽 div 개수까지 세어 통째로 지움."""
    start = html.find(f'<div class="{cls}"')
    while start != -1:
        depth, i = 0, start
        for m in re.finditer(r"<div\b|</div>", html[start:]):
            depth += 1 if m.group().startswith("<div") else -1
            if depth == 0:
                i = start + m.end()
                break
        html = html[:start] + html[i:]
        start = html.find(f'<div class="{cls}"')
    return html


def image_page(title, names):
    imgs = "\n".join(
        f'  <img src="images/{n}" alt="" style="display:block;width:100%;max-width:860px;margin:0 auto;border:0">'
        for n in names)
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>{title}</title>
<meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;background:#fff">
<!-- 스마트스토어 등 HTML 입력란에 쓸 때: images/ 의 파일을 올리고, 아래 src를 올린 주소로 바꿔 주세요. -->
<div style="max-width:860px;margin:0 auto;text-align:center;font-size:0;line-height:0">
{imgs}
</div>
</body></html>
"""


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    slug = sys.argv[1]
    pdir = HERE / "products" / slug
    dist, exp = pdir / "dist", pdir / "export"
    if not (dist / "index.html").exists():
        sys.exit("먼저 build.py로 미리보기를 만드세요.")
    exp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # 1) 글자형 HTML
        page = root / "상세페이지"
        shutil.copytree(dist, page)
        html = (page / "index.html").read_text(encoding="utf-8")
        html = re.sub(r'<aside class="pv".*?</aside>', "", html, flags=re.S)  # 미리보기 막대
        html = drop_div(html, "ph opt")  # 비어 있는 선택 사진 자리
        (page / "index.html").write_text(html, encoding="utf-8")
        title = re.search(r"<title>(.*?)</title>", html)
        title = title.group(1) if title else slug
        # 2) 이미지형 HTML
        shots = sorted(p for p in exp.iterdir() if p.suffix.lower() in IMG_EXT and re.match(r"\d\d_", p.name))
        if shots:
            imgdir = root / "이미지형" / "images"
            imgdir.mkdir(parents=True)
            for p in shots:
                shutil.copyfile(p, imgdir / p.name)
            (root / "이미지형" / "index.html").write_text(image_page(title, [p.name for p in shots]), encoding="utf-8")
        else:
            print("알림: 섹션 이미지가 없어 이미지형은 건너뜀 (export.py 먼저)")
        zp = exp / f"{slug}_html.zip"
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(root.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(root))
    print(f"ZIP: {zp} ({zp.stat().st_size / 1024 / 1024:.1f}MB)")
    print(f"  상세페이지/index.html · 이미지형/index.html ({len(shots)}장)")


if __name__ == "__main__":
    main()
