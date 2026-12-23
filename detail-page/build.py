#!/usr/bin/env python3
"""김고기 상세페이지 만들기.

사용법:  python3 detail-page/build.py <제품폴더이름>
  예)   python3 detail-page/build.py la-kkotgalbi
결과:   detail-page/products/<제품>/dist/index.html (+ img/, fonts/)

제품마다 바뀌는 건 products/<제품>/product.yaml 과 img/ 사진뿐.
섹션 순서·디자인·사진 자리는 이 파일이 고정합니다.
빈 칸은 빨간 점선 "입력 필요", 없는 사진은 회색 "사진 자리"로 보입니다.
"""
import re
import shutil
import sys
from pathlib import Path

import yaml
from PIL import Image

import gifs

HERE = Path(__file__).resolve().parent
COMMON = HERE / "common"
EXTS = (".gif", ".jpg", ".jpeg", ".png", ".webp")

# ─── 사진·GIF 자리 (파일 이름 = 자리 이름) ─────────────────────────────
# name: (섹션, 무엇을 찍은 사진, 비율, 공용/제품, 선택 여부)
SLOTS = {
    "main":     ("01 메인", "생고기 대표 컷 (덩어리 또는 슬라이스, 크게)", "4/5", "제품", False),
    "review1":  ("04 후기", "후기 캡처 1 (없으면 product.yaml reviews 원문)", None, "제품", True),
    "review2":  ("04 후기", "후기 캡처 2", None, "제품", True),
    "local":    ("05 청주 로컬", "작업장 건물 외관", None, "공용", True),
    "family":   ("06 아빠·아들", "아빠·아들 일러스트", None, "공용", False),
    "origin":   ("08 원료 스토리", "원료 사진 (들어온 원육 덩어리·상자·등급 표시)", "4/3", "제품", False),
    "proof":    ("09 차별점", "차별점 숫자가 눈에 보이는 컷 (자 대고 두께, 손질 전후 등) — 위에 말풍선", "1/1", "제품", False),
    "workgif1": ("09 손질 과정", "작업 영상 1 → video_gif.py로 GIF (단계 문구 포함)", None, "제품", True),
    "workgif2": ("09 손질 과정", "작업 영상 2 → GIF", None, "제품", True),
    "workgif3": ("09 손질 과정", "작업 영상 3 → GIF", None, "제품", True),
    "workgif4": ("09 손질 과정", "작업 영상 4 → GIF", None, "제품", True),
    "workgif5": ("09 손질 과정", "작업 영상 5 → GIF", None, "제품", True),
    "point1":   ("09 차별점 칸", "차별점 1번째 칸 사진 (grid에서 points.items[].img: point1)", "1/1", "제품", True),
    "point2":   ("09 차별점 칸", "차별점 2번째 칸 사진 (img: point2)", "1/1", "제품", True),
    "point3":   ("09 차별점 칸", "차별점 3번째 칸 사진 (img: point3)", "1/1", "제품", True),
    "cook1":    ("10 건강", "조리 완성 사진 1", "1/1", "제품", False),
    "numgif":   ("10 수치 GIF", "product.yaml health.gif_top·gif_big을 채우면 자동 생성", None, "자동", False),
    "raw4":     ("11 추천 대상", "생고기 다른 각도", "16/9", "제품", True),
    "factory1": ("12 공장 직영", "손질하는 장면 (세로 사진)", "3/4", "공용", False),
    "factory2": ("12 공장 직영", "포장·출고 장면 (세로 사진)", "3/4", "공용", False),
    "label":    ("12 라벨 증거", "이 제품 라벨 클로즈업 — 작업일자 보이게", "4/3", "제품", False),
    "raw3":     ("13 타사 비교", "받았을 때 모습 그대로 (포장 뜯어 접시 위)", "4/3", "제품", False),
    "cookgif":  ("14 조리 GIF", "굽거나 끓이는 장면 GIF (원본 그대로 사용, 4MB 넘으면 줄임)", None, "제품", False),
    "cookgif2": ("14 조리 GIF 2", "두 번째 요리 GIF·사진 (상세형 조리법에서 gif: cookgif2)", None, "제품", True),
    "haccpgif": ("15 HACCP GIF", "작업장 GIF", None, "공용", False),
    "cert":     ("15 인증서", "HACCP 인증서 (성함·생년월일 가림)", None, "공용", False),
    "pack1":    ("16 포장", "포장 사진 1 (정사각으로 잘림)", "1/1", "공용 가능", False),
    "pack2":    ("16 포장", "포장 사진 2 (정사각으로 잘림)", "1/1", "공용 가능", False),
    "cook2":    ("17 마지막 CTA", "조리 완성 사진 2 (식탁 위, 먹고 싶게)", "4/3", "제품", False),
    "same_day": ("03·17 당일출고 GIF", "common.yaml same_day_gif 문구로 자동 생성", None, "자동", False),
}


def merge(a, b):
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


class Page:
    def __init__(self, slug):
        self.slug = slug
        self.dir = HERE / "products" / slug
        self.dist = self.dir / "dist"
        self.c = yaml.safe_load((COMMON / "common.yaml").read_text())
        self.p = yaml.safe_load((self.dir / "product.yaml").read_text()) or {}
        self.d = merge(self.c, self.p)  # 제품 값이 공통 값을 덮어씀
        self.missing, self.optional, self.notes = [], [], []

    # ─── 값·자리 ────────────────────────────────────────────────
    def g(self, path, default=""):
        cur = self.d
        for k in path.split("."):
            if not isinstance(cur, dict) or k not in cur:
                return default
            cur = cur[k]
        return default if cur is None else cur

    def need(self, sec, label):
        self.missing.append((sec, label))
        return f'<span class="need">입력 필요 · {label}</span>'

    def quote(self, path):
        """실제 후기 한 줄 인용 (product.yaml의 {text, who})."""
        q = self.g(path)
        if not isinstance(q, dict) or not q.get("text"):
            return ""
        return f'<blockquote class="vq"><p>“{q["text"]}”</p><cite>{q.get("who","")} 님 실제 구매 후기</cite></blockquote>'

    def v(self, path, sec, label):
        val = self.g(path)
        return str(val) if str(val).strip() else self.need(sec, label)

    def find(self, name):
        for d in (self.dir / "img", self.dir / "gen", COMMON / "img", COMMON / "gen"):
            for ext in EXTS:
                f = d / f"{name}{ext}"
                if f.exists():
                    return f
        return None

    def asset(self, src, name):
        dst = self.dist / "img" / f"{name}{src.suffix.lower()}"
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix.lower() == ".gif":
            shutil.copyfile(src, dst)  # GIF는 재저장 금지 (애니메이션 보존)
            if src.stat().st_size > 4 * 1024 * 1024:
                self.notes.append(f"{src.name}가 4MB를 넘습니다 — 프레임 절반·duration 2배·96색 공용 팔레트로 줄이세요")
        else:
            im = Image.open(src)
            if im.width > 1720:
                im = im.convert("RGB")
                im.resize((1720, round(im.height * 1720 / im.width)), Image.LANCZOS).save(
                    dst.with_suffix(".jpg"), quality=90)
                dst = dst.with_suffix(".jpg")
            else:
                shutil.copyfile(src, dst)
        return f"img/{dst.name}"

    def ph(self, name, label_attr=None):
        sec, what, ratio, scope, opt = SLOTS[name]
        (self.optional if opt else self.missing).append((sec, f"사진 {name}"))
        ar = f' style="aspect-ratio:{ratio}"' if ratio else ' style="aspect-ratio:16/9"'
        la = f' data-label="{label_attr}"' if label_attr else ""
        tag = "선택 · " if opt else ""
        return (f'<div class="ph{" opt" if opt else ""}"{ar}{la}><b>{tag}사진 자리</b>'
                f'<span>{what}</span><code>img/{name}.{"gif" if name.endswith("gif") or name == "same_day" else "jpg"}</code><i>{sec} · {scope}</i></div>')

    def img(self, name, cls="", ratio=None, alt=""):
        f = self.find(name)
        if not f:
            return self.ph(name)
        ratio = ratio or SLOTS[name][2]
        st = f' style="aspect-ratio:{ratio}"' if ratio else ""
        return f'<img class="ph-ok {cls}" src="{self.asset(f, name)}" alt="{alt}"{st}>'

    def child_img(self, name, label):
        """.page 직계 <img> — 내보낼 때 원본 파일을 그대로 복사함."""
        f = self.find(name)
        if not f:
            return self.ph(name, label)
        return f'<img class="full" data-label="{label}" src="{self.asset(f, name)}" alt="">'

    # ─── 반복 표현 형식 4가지 (grid / bubble / table / timeline) ─────
    def items(self, fmt, items, cols=3):
        if fmt == "grid":
            # 칸 하나라도 img: point1 처럼 사진이 있으면 모든 칸 맨 위에 정사각 사진 자리 (없는 칸은 선택 자리)
            pic = any(i.get("img") for i in items)
            cells = "".join(
                f'<div class="gc">{self.img(i.get("img") or f"point{n+1}", "gimg") if pic else ""}'
                f'{f"<p class=gbig>{i.get("big")}</p>" if i.get("big") else ""}'
                f'<p class="sub">{i.get("title","")}</p><p>{i.get("text","")}</p></div>' for n, i in enumerate(items))
            return f'<div class="grid c{cols}">{cells}</div>'
        if fmt == "bubble":
            out = []
            for n, i in enumerate(items):
                big = f'<em class="bbig">{i["big"]}</em> ' if i.get("big") else ""
                out.append(f'<div class="chat {"r" if n % 2 else "l"}"><p class="who">{big}{i.get("title","")}</p>'
                           f'<div class="bub"><p>{i.get("text","")}</p></div></div>')
            return f'<div class="chats">{"".join(out)}</div>'
        if fmt == "table":
            rows = "".join(
                f'<tr><th>{f"<em>{i.get("big")}</em><br>" if i.get("big") else ""}{i.get("title","")}</th>'
                f'<td>{i.get("text","")}'
                f'{self.img(i["img"], "vtimg", "1/1") if i.get("img") else ""}</td></tr>' for i in items)  # img: 칸 설명 사진 (선택)
            return f'<table class="vt">{rows}</table>'
        if fmt == "timeline":
            rows = "".join(
                f'<li><span class="dot"></span>{f"<p class=gbig>{i.get("big")}</p>" if i.get("big") else ""}'
                f'<p class="sub">{i.get("title","")}</p><p>{i.get("text","")}</p></li>' for i in items)
            return f'<ol class="tl">{rows}</ol>'
        raise SystemExit(f"format '{fmt}'는 없습니다 — grid / bubble / table / timeline 중 하나")

    # ─── 섹션 ───────────────────────────────────────────────────
    def s01_main(self):
        return (f'<section class="s-main" data-label="메인" data-sec="1"><div class="hero">'
                f'{self.img("main", "hero-img", self.g("main_ratio") or None)}<div class="fade"></div>'
                f'<p class="hero-copy">{self.v("main_copy", "01", "메인 사진 위 한 줄")}</p></div></section>')

    def s01_proven(self):
        """(선택) 메인 바로 아래 — 이 제품이 이미 증명된 이야기 (검정 핵심 블록). yaml proven 이 없으면 생략."""
        p = self.g("proven")
        if not p:
            return ""
        nums = "".join(f'<div class="pn"><p class="pn-big">{n["big"]}</p><p>{n["label"]}</p></div>'
                       for n in p.get("nums", []))
        return (f'<section class="sec s-proven" data-label="입증" data-sec="1">'
                f'<div class="dark"><p class="sub">{p.get("sub", "")}</p><div class="pns">{nums}</div>'
                f'<h2 class="mt">{p.get("title", "")}</h2><p class="mt">{p.get("text", "")}</p></div></section>')

    def s02_name(self):
        t = self.g("trust")
        if t.get("keyword") is False:  # keyword: false → 검색 순위 줄 빼기
            rank = ""
        elif t.get("keyword") and str(t.get("keyword_rank", "")).strip():
            rank = f"네이버 ‘{t.get('keyword')}’ 검색 <em>{t.get('keyword_rank')}위</em>"
        else:
            rank = self.need("02", "네이버 검색 키워드·순위")
        rating = str(t.get("rating", "")).strip()
        disc = str(t.get("discount", "")).strip()
        cells = [
            (f"★ {rating}" if rating else self.need("02", "평점"), "최근 6개월<br>실제 평점"),
            ((t["badge2"]["big"], t["badge2"]["label"]) if t.get("badge2") else  # 할인율 대신 다른 칸 (선택)
             (f"{disc}%" if disc else self.need("02", "할인율"), "공장직영<br>할인")),
            (self.v("hook.number", "02", "차별점 숫자"), self.g("hook.label") or self.need("02", "차별점 이름")),
            (self.g("ship.cutoff_short"), "평일 주문 시<br>당일출고"),
        ]
        band = "".join(f'<div class="bc"><p class="bv">{a}</p><p class="bl">{b}</p></div>' for a, b in cells)
        return (f'<section class="sec s-name" data-label="상품명" data-sec="2">'
                f'<p class="sub">{self.g("brand")}</p>'
                f'<h1 class="t1">{self.v("name", "02", "상품명")}</h1>'
                f'<p class="name-sub">{self.v("name_sub", "02", "상품명 아래 한 줄")}</p>'
                f'<p class="meta">{self.g("weight") or self.need("02", "중량")} · {self.g("origin") or self.need("02", "원산지")} · {self.g("part") or self.need("02", "부위")}</p>'
                f'{f"<p class=rank>{rank}</p>" if rank else ""}<div class="band">{band}</div></section>')

    def s02_summary(self):
        worry = (f'<span class="q">“{self.g("worry.text")}”</span><br>{self.g("worry.answer")}{self.quote("worry.review")}'
                 if self.g("worry.text") and self.g("worry.answer") else self.need("요약", "망설임과 답"))
        num = (f'<em>{self.g("hook.number")}</em> {self.g("hook.label")}'
               if self.g("hook.number") else self.need("요약", "차별점 숫자"))
        rows = [("이런 고기예요", self.v("summary.what", "요약", "이런 고기예요")),
                ("이런 걱정은", worry), ("이게 달라요", num),
                ("받으면 이렇게", self.v("summary.imagine", "요약", "받으면 이렇게"))]
        body = "".join(f'<div class="sr"><p class="sl">{a}</p><p class="st">{b}</p></div>' for a, b in rows)
        return (f'<section class="sec s-sum" data-label="핵심요약" data-sec="2">'
                f'<div class="dark"><p class="sub">바쁘시면 이것만 보세요</p>{body}</div></section>')

    def s03_sameday(self):
        return self.child_img("same_day", "당일출고")

    def s04_reviews(self):
        t = self.g("trust")
        rating, cnt = str(t.get("rating", "")).strip(), str(t.get("review_count", "")).strip()
        cards, mx = [], max(2, int(self.g("reviews_max") or 2))  # 보여 줄 후기 수 (기본 2, 제품별 reviews_max)
        for n in (1, 2):
            f = self.find(f"review{n}")
            if f:
                cards.append(f'<div class="rv shot">{self.img(f"review{n}")}</div>')
        if len(cards) < mx:
            for r in (self.g("reviews") or [])[: mx - len(cards)]:
                stars = "★" * int(r.get("stars", 5))
                hl = f'<p class="rv-hl">“{r["highlight"]}”</p>' if r.get("highlight") else ""
                cards.append(f'<div class="rv"><p class="stars">{stars}</p>{hl}<p>{r.get("text","")}</p>'
                             f'<p class="who">{r.get("who","")} · {r.get("date","")}</p></div>')
        while len(cards) < 2:
            cards.append(f'<div class="rv">{self.need("04", f"실제 후기 {len(cards)+1} (캡처 review{len(cards)+1}.jpg 또는 원문)")}</div>')
        mnum = re.match(r"\d+(\.\d+)?", rating)
        nstar = min(5, max(1, int(float(mnum.group(0)) + 0.5))) if mnum else 5  # 4.0점대 → ★4개, 4.75 → ★5개
        head = (f'<h2>최근 6개월 평점<br><em>{rating}</em></h2><p class="stars big">{"★" * nstar}</p>'
                if rating else f'<h2>최근 6개월 평점</h2>{self.need("04", "평점")}')
        foot = f"<p class=meta>리뷰 {cnt}개 기준</p>" if cnt else ""
        return (f'<section class="sec s-rev" data-label="실구매후기" data-sec="4">'
                f'<p class="sub">실제로 사 드신 분들</p>{head}{foot}<div class="rvs">{"".join(cards)}</div></section>')

    def s05_local(self):
        l = self.g("local")
        local_img = self.img("local", "wide") if self.find("local") else self.ph("local")
        return (f'<section class="sec s-local" data-label="청주로컬" data-sec="5"><p class="sub">{l["sub"]}</p>'
                f'<h2>{l["title"]}</h2><div class="mt-l">{local_img}</div><p class="mt">{l["text"]}</p></section>')

    def s06_family(self):
        """저희가 이 일을 하는 이유 — 모든 제품 공통 (common.yaml story, 제품 yaml에서 덮어쓸 수 있음)"""
        s = self.g("story") or {}
        steps = "".join(f'<div class="st-step"><p class="st-tag">{i["tag"]}</p><h3>{i["title"]}</h3>'
                        f'<p>{i["text"]}</p></div>' for i in s.get("steps", []))
        closing = f'<p class="st-close">{s["closing"]}</p>' if s.get("closing") else ""
        return (f'<section class="sec s-family" data-label="우리가하는이유" data-sec="6">'
                f'<p class="sub">{s.get("sub", "저희가 이 일을 하는 이유")}</p><h2>{s.get("title", "")}</h2>'
                f'<div class="mt-l">{self.img("family", "wide")}</div>'
                f'<div class="story">{steps}</div>{closing}</section>')

    def s07_trust(self):
        t = self.g("trust3")
        cells = "".join(f'<div class="gc"><p class="gbig">{i["big"]}</p><p>{i["text"]}</p></div>' for i in t["items"])
        return (f'<section class="sec s-trust" data-label="믿을수있는제품" data-sec="7">'
                f'<h2>{t["title"]}</h2><div class="grid c3 mt">{cells}</div></section>')

    def s08_origin(self):
        head = (f'<section class="sec s-origin" data-label="원료이야기" data-sec="8"><p class="sub">원료 이야기</p>'
                f'<h2>{self.v("origin_story.title", "08", "원료 스토리 제목")}</h2>')
        body = f'<p class="mt">{self.v("origin_story.text", "08", "원료 스토리 설명")}</p>{self.grade_guide()}</section>'
        f = self.find("origin")
        if f and f.suffix.lower() == ".gif":  # GIF는 .page 직계로 빼야 내보낼 때 움직임이 살아 있음
            return (head + "</section>" + self.child_img("origin", "원료GIF")
                    + '<section class="sec s-origin-after" data-label="원료이야기2" data-sec="8">' + body)
        return head + self.img("origin", "wide mt") + body

    def grade_guide(self):
        """08 원료 이야기 아래 (선택) — 등급 설명. product.yaml grade: title·lead·items(name·text·ours)·closing"""
        gd = self.g("grade")
        if not gd:
            return ""
        rows = "".join(
            f'<li class="{"ours" if i.get("ours") else ""}">'
            f'{f"<span class=gtag>{gd.get("ours_tag", "이 제품")}</span>" if i.get("ours") else ""}'
            f'<p class="gname">{i["name"]}</p><p>{i.get("text", "")}</p></li>' for i in gd.get("items", []))
        closing = f'<p class="mt">{gd["closing"]}</p>' if gd.get("closing") else ""
        return (f'<div class="grade mt-l"><h3>{gd.get("title", "")}</h3>'
                f'<p class="mt">{gd.get("lead", "")}</p><ol class="glad mt">{rows}</ol>{closing}</div>')

    def s09_hook(self):
        return self._s09_hook() + self.s09_direct()

    def direct_box(self):
        dr = self.g("direct")
        return f'<div class="disc"><p class="dv">{dr["title"]}</p><p>{dr["text"]}</p></div>' + self.save_box()

    def s09_direct(self):
        """direct.after: hook → 중간 유통·식당 가격 비교를 차별점 바로 뒤 섹션으로"""
        if not (self.g("direct") and self.g("direct.after") == "hook"):
            return ""
        return f'<section class="sec s-direct" data-label="중간유통" data-sec="9">{self.direct_box()}</section>'

    def _s09_hook(self):
        pts = self.g("points.items") or []
        pts_html = (self.items(self.g("points.format", "grid"), pts) if pts
                    else self.need("09", "차별점 3칸 (points.items)"))
        if pts and self.g("points.format", "grid") == "grid":
            pts_html = self.items("grid", pts, cols=min(len(pts), 3))
        # hook.none: 사진 없이 "없다"를 크게 강조하는 칸 (예: 無 연육제·식용본드) — 차별점 칸 위에 따로
        nn = self.g("hook.none")
        none_html = (f'<div class="nobox mt-l"><p class="nobig">{nn.get("big", "無")}</p>'
                     f'<p class="notitle">{nn.get("title", "")}</p><p>{nn.get("text", "")}</p></div>') if nn else ""
        # hook.bubbles: false → 사진 위 말풍선 없음 (차별점 칸과 같은 말이 겹칠 때)
        hb = self.g("hook.bubbles")
        bubs = "".join(f'<p class="bb b{n}">{b}</p>' for n, b in enumerate((hb or [])[:3]))
        if hb is None:
            bubs = f'<p class="bb b0">{self.need("09", "말풍선 문구 2~3개")}</p>'
        return (f'<section class="sec s-hook" data-label="차별점" data-sec="9">'
                f'<p class="sub">{self.g("name")}만의 차이</p>'
                f'<p class="hero-num">{self.v("hook.number", "09", "차별점 숫자")}</p>'
                f'<p class="num-label">{self.g("hook.label") or self.need("09", "차별점 이름")}</p>'
                f'<h2 class="mt">{self.v("hook.title", "09", "차별점 제목")}</h2>'
                f'<p class="mt">{self.v("hook.text", "09", "차별점 설명")}</p>{self.quote("hook.review")}'
                f'{none_html}<div class="mt-l">{pts_html}</div>'
                f'<div class="proof mt-l">{self.img("proof", "sq")}{bubs}</div>'
                f'<p class="cap">{self.v("hook.proof", "09", "증거 사진 설명")}</p></section>')

    def s09_work(self):
        """차별점 바로 뒤: 손질 과정 GIF (작업 순서대로). 영상이 없는 제품은 통째로 빠짐."""
        gifs_ = [n for n in ("workgif1", "workgif2", "workgif3", "workgif4", "workgif5") if self.find(n)]
        if not gifs_:
            return ""
        w = self.g("work") or {}
        head = (f'<section class="sec s-work" data-label="손질과정" data-sec="9">'
                f'<p class="sub">손질 과정</p><h2>{w.get("title", "이렇게 썰어서<br>보내드려요")}</h2>'
                f'{f"<p class=mt>{w.get("text")}</p>" if w.get("text") else ""}</section>')
        return head + "".join(self.child_img(n, f"손질과정{i+1}") for i, n in enumerate(gifs_))

    def s10_health(self):
        h = self.g("health")
        sec = (f'<section class="sec s-health" data-label="{h.get("label") or "건강"}" data-sec="10">{self.img("cook1", "sq")}'
               f'<h2 class="mt-l">{self.v("health.title", "10", "건강 제목")}</h2>'
               f'<p class="mt">{self.v("health.text", "10", "건강 설명")}</p>'
               f'{f"<p class=note>{h.get("note")}</p>" if h.get("note") else ""}</section>')
        if h.get("gif_big"):
            gifs.blink_gif(self.dir / "gen" / "numgif.gif", h.get("gif_top", ""), h["gif_big"])
        else:
            self.missing.append(("10", "수치 GIF 문구 (health.gif_top·gif_big)"))
        return sec + self.child_img("numgif", "수치GIF")

    def s11_targets(self):
        t = self.g("targets")
        its = [{"title": i.get("who", ""), "text": i.get("text", "")} for i in (t.get("items") or [])]
        body = self.items(t.get("format", "bubble"), its, cols=2) if its else self.need("11", "추천 대상 2종")
        raw4 = self.img("raw4", "wide") if self.find("raw4") else self.ph("raw4")
        return (f'<section class="sec s-target" data-label="추천대상" data-sec="11">'
                f'<h2>{t.get("title") or "이런 분께 추천드립니다"}</h2><div class="mt-l">{raw4}</div><div class="mt-l">{body}</div></section>')

    def s12_factory(self):
        f = self.g("factory")
        cols = "".join(f'<div class="fc">{self.img(c["slot"], "tall")}<p class="sub">{c["title"]}</p><p>{c["text"]}</p></div>'
                       for c in f["cols"])
        disc = str(self.g("trust.discount")).strip()
        dr = self.g("direct")  # 할인율 대신 "중간 유통 없음" 블록 + 식당 가격 비교 (선택)
        if dr:
            dbox = "" if dr.get("after") == "hook" else self.direct_box()
        else:
            dbox = (f'<div class="disc"><p class="dv">공장직영 <em>{disc}%</em> 할인</p><p>{f["discount_text"]}</p></div>'
                    if disc else f'<div class="disc">{self.need("12", "공장직영 할인율")}</div>')
        return (f'<section class="sec s-factory" data-label="공장직영" data-sec="12"><p class="sub">공장 직영</p>'
                f'<h2>{f["title"]}</h2><p class="mt">{f["text"]}</p><div class="fcols mt-l">{cols}</div>'
                f'<div class="lbl mt-l"><h3>{f["label_title"]}</h3>{self.img("label", "wide mt")}'
                f'<p class="mt">{f["label_text"]}</p>{self.trace_guide()}</div>{dbox}</section>')

    def save_box(self):
        """식당에서 먹을 때와 비교 — save: price(판매가), portion_g, rows[{region, per}], note"""
        sv = self.g("save")
        if not sv:
            return ""
        m = re.match(r"([\d.]+)\s*(kg|g)", str(self.g("weight")))
        grams = (float(m.group(1)) * (1000 if m.group(2) == "kg" else 1)) if m else 0
        n = int(grams // sv.get("portion_g", 200)) if grams else 0
        price = int(str(sv.get("price") or "0").replace(",", "") or 0)
        fee = int(sv.get("ship_fee") or 0)  # 배송비 포함해서 비교 (선택)
        total = price + fee
        won = lambda x: f"{x:,}원"
        rows = ""
        for r in sv.get("rows", []):
            eat = r["per"] * n
            saved = f'<em>{won(eat - total)}</em>' if price else self.need("12", "판매가 (save.price)")
            rows += (f'<tr><th>{r["region"]}</th><td>{won(r["per"])} × {n}인분<br><strong>{won(eat)}</strong></td>'
                     f'<td>{saved}</td></tr>')
        ours = (won(price) + (f'</strong> + 배송비 {won(fee)} = <strong>{won(total)}' if fee else "")) if price \
            else self.need("12", "판매가 (save.price)")
        return (f'<div class="save mt-l"><h3>{sv.get("title", "식당에서 먹으면 얼마일까요?")}</h3>'
                f'<p class="mt">{self.g("weight")}이면 식당 1인분({sv.get("portion_g", 200)}g) <strong>{n}인분</strong>이에요.<br>'
                f'김고기 {self.g("weight")} <strong>{ours}</strong></p>'
                f'<table class="sv mt"><thead><tr><th>{sv.get("head", "식당 평균")}</th><th>{n}인분 값</th><th>아끼는 돈</th></tr></thead>'
                f'<tbody>{rows}</tbody></table><p class="note">{sv.get("note", "")}</p></div>')

    def trace_guide(self):
        """12 라벨 아래 — 이력번호 조회 3단계 (국내/수입 자동 선택)"""
        t = self.g("factory.trace")
        if not t:
            return ""
        kind = "domestic" if "국내" in str(self.g("origin")) else "imported"
        steps = "".join(f'<li><span class="tn">{i}</span><p>{s}</p></li>' for i, s in enumerate(t[kind], 1))
        return (f'<div class="trc mt-l"><h3>{t["title"]}</h3><ol class="mt">{steps}</ol>'
                f'<p class="cap">{t.get(kind + "_note", "")}</p></div>')

    def s13_compare(self):
        rows = []
        if self.g("compare.skip_worry"):
            pass  # 핵심요약의 걱정과 같은 말이라 비교표에선 뺌
        elif self.g("worry.text"):
            rows.append({"common": self.g("worry.text"), "ours": self.g("worry.answer")})
        else:
            self.need("13", "망설임 (worry)")
        rows += self.g("compare.rows") or []
        trs = "".join(f'<tr><td class="cm">{r["common"]}</td><td class="ou">{r["ours"]}</td></tr>' for r in rows)
        return (f'<section class="sec s-compare" data-label="비교" data-sec="13">'
                f'<h2>{self.v("compare.title", "13", "비교 제목")}</h2>'
                f'<table class="cmp mt-l"><thead><tr><th>흔한 경험</th><th class="ou">{self.g("brand")}</th></tr></thead>'
                f'<tbody>{trs}</tbody></table>{self.quote("worry.review")}<div class="mt-l">{self.img("raw3", "wide", self.g("compare.received_ratio"))}</div>'
                f'<p class="cap">{self.g("compare.received_cap") or "받으시면 이 모습 그대로 와요"}</p></section>')

    def s14_cook(self):
        c = self.g("cook")
        rs = c.get("recipes") or []
        cards = "".join(f'<div class="rc">{self.img(r["img"], "rcimg", "16/9") if r.get("img") else ""}'  # img: 조리법 칸 사진·GIF (선택)
                        f'<p class="rn">{r["name"]}</p><p class="sub">{r.get("time","")}</p>'
                        f'<p>{r.get("text", "")}</p></div>' for r in rs) or self.need("14", "조리법 3가지")
        tip = f'<div class="tip"><p class="sub">한 가지 팁</p><p>{c["tip"]}</p></div>' if c.get("tip") else ""
        if rs and any("steps" in r for r in rs):
            return self.s14_recipes(c, rs, tip)
        top = "" if c.get("top_gif") is False else self.child_img("cookgif", "조리GIF")  # top_gif: false = 맨 위 조리 GIF 없음
        return (top +
                f'<section class="sec s-cook" data-label="이렇게드세요" data-sec="14"><h2>{c.get("title")}</h2>'
                f'<div class="rcs mt-l">{cards}</div>{tip}</section>')

    def s14_recipes(self, c, rs, tip):
        """조리법 상세형 — 요리마다 재료·양념·순서. gif: 슬롯이 있는 요리는 이름 다음에 GIF를
        .page 직계로 끼움 (GIF는 내보낼 때 원본 그대로 복사해야 해서 섹션을 둘로 나눔)."""
        out, open_ = [], (f'<section class="sec s-cook" data-label="이렇게드세요" data-sec="14">' +
                          (f'<p class="sub">추천 요리 {len(rs)}가지</p>' if len(rs) > 1 else "") + f'<h2>{c.get("title")}</h2>')
        for n, r in enumerate(rs, 1):
            head = (f'<div class="rhead">{f'<p class="st-tag">추천 {n}</p>' if len(rs) > 1 else ""}<p class="rn">{r["name"]}</p>'
                    f'<p class="rt">{r.get("time", "")}</p></div>')
            steps = "".join(f'<li><span class="tn">{i}</span><p>{re.sub(r"<br\s*/?>", " ", s)}</p></li>'
                            for i, s in enumerate(r.get("steps", []), 1))  # 번호 옆 한 줄로 (부피 줄임)
            body = (f'<div class="ring"><p><b>재료</b> {r.get("ingredients", "")}</p>'
                    f'<p><b>양념</b> {r.get("sauce", "")}</p></div><ol class="rsteps">{steps}</ol>')
            gif = r.get("gif")
            if gif and self.find(gif):
                out.append(open_ + head + "</section>")
                kind = "GIF" if self.find(gif).suffix.lower() == ".gif" else "사진"
                out.append(self.child_img(gif, f"{r['name'].replace(' ', '')}{kind}"))
                open_ = f'<section class="sec s-cook s-cook-after" data-label="{r["name"].replace(" ", "")}" data-sec="14">'
                out.append(open_ + body)
                open_ = ""
            else:
                out.append(open_ + head + body)
                open_ = ""
            if n < len(rs):
                out.append("</section>")
                open_ = f'<section class="sec s-cook" data-label="{rs[n]["name"].replace(" ", "")}" data-sec="14">'
        out.append(tip + "</section>")
        return "".join(out)

    def s15_haccp(self):
        # 인증서는 이미지만 — 번호·연도·CCP 같은 상세 정보는 적지 않고, 소비자가 받는 고기로 풀어 씀
        hc = self.g("haccp_copy")
        ben = "".join(f'<div class="hb"><p class="hb-big">{i["big"]}</p><p>{i["text"]}</p></div>'
                      for i in hc.get("items", []))
        closing = f'<p class="hb-close">{hc["closing"]}</p>' if hc.get("closing") else ""
        # "HACCP 인증 작업장" 바로 아래에 작업장 GIF(절반 크기) — GIF는 .page 직계라 섹션을 나눔
        return (f'<section class="sec s-haccp-top" data-label="HACCP인증" data-sec="15"><p class="sub">HACCP 인증 작업장</p></section>'
                + self.child_img("haccpgif", "HACCP작업장") +
                f'<section class="sec s-haccp" data-label="HACCP인증서" data-sec="15">'
                f'<h2>{hc["title"]}</h2><div class="mt-l">{self.img("cert", "cert")}</div>'
                f'<p class="mt-l">{hc["text"]}</p><div class="hbs mt">{ben}</div>{closing}</section>')

    def s16_pack(self):
        pc = self.g("pack_copy")
        chips = "".join(f"<span>{x}</span>" for x in self.g("pack_items"))
        return (f'<section class="sec s-pack" data-label="포장" data-sec="16"><h2>{pc["title"]}</h2>'
                f'<div class="pair mt-l">{self.img("pack1", "sq")}{self.img("pack2", "sq")}</div>'
                f'<p class="chips mt-l">{chips}</p><p class="mt">{pc["text"]}</p>{self.thaw_guide()}</section>')

    def thaw_guide(self):
        """16 포장 아래 — 곧 드실 때 / 나중에 드실 때 (공통)"""
        t = self.g("thaw_guide")
        if not t:
            return ""
        fill = lambda x: (x.replace("{thawed}", str(self.thaw())).replace("{frozen}", "포장 라벨에 적힌 소비기한" if self.g("storage.frozen_on_label") else str(self.g("storage.frozen") or ""))
                          .replace("{chilled}", str(self.chilled()) if "{chilled}" in x else ""))
        cells = "".join(f'<div class="tw"><p class="hb-big">{i["big"]}</p><p>{fill(i["text"])}</p></div>' for i in t["items"])
        return (f'<div class="thaw mt-l"><h3>{t["title"]}</h3><div class="tws mt">{cells}</div>'
                f'<p class="tw-note">{t.get("note", "")}</p></div>')

    # 소비기한은 두 가지: 냉동실에 둘 때(storage.frozen) / 냉장실로 옮겨 녹인 뒤(n일)
    def frozen(self):
        if self.g("storage.frozen_on_label"):  # 다른 판매처처럼 기간 대신 "라벨 표기"로 안내
            return "포장 라벨에 적힌 소비기한"
        return self.g("storage.frozen") or self.need("18", "냉동 보관 시 소비기한 (storage.frozen)")

    # 냉장 상품 (storage.mode: chilled) — 냉장 소비기한 storage.chilled
    def chilled_mode(self):
        return self.g("storage.mode") == "chilled"

    def chilled(self):
        return self.g("storage.chilled") or self.need("18", "냉장 보관 시 소비기한 (storage.chilled)")

    def keep_line(self):
        """Q&A 보관 답의 기한 문장"""
        if self.chilled_mode():
            note = self.g("storage.chilled_note")
            return (f"냉장실에서 {self.chilled()} 안에 드세요.<br>"
                    + (f"{note}<br>" if note else "") + "제조일은 포장 라벨에 찍혀 있어요.")
        after = self.g("storage.thawed_text") or f"{self.thaw()}일 안에 드세요"
        until = f"{self.frozen()}까지" if self.g("storage.frozen_on_label") else self.frozen()
        return (f"냉동실에서는 {until},<br>냉장실로 옮겨 녹인 뒤에는 {after}.<br>"
                f"제조일은 포장 라벨에 찍혀 있어요.")

    def shelf_notice(self):
        term = self.g("storage.term") or "소비기한"
        if self.chilled_mode():
            note = self.g("storage.chilled_note")
            return (f"{term}: 냉장 보관 시 {self.chilled()} 이내 (정확한 날짜는 포장 라벨에 표기)"
                    + (f"<br>{note}" if note else ""))
        head = (f"{term}: 포장 라벨에 별도 표기 (냉동 {self.g('freeze')} 보관)<br>" if self.g("storage.frozen_on_label")
                else f"{term}: 냉동({self.g('freeze')}) 보관 시 {self.frozen()} 이내 (정확한 날짜는 포장 라벨에 표기)<br>")
        return (head
                + (f"냉장실에서 해동한 뒤 {self.g('storage.thawed_text')}" if self.g("storage.thawed_text")
                   else f"냉장실에서 해동한 뒤 {self.thaw()}일 이내"))

    def keep_notice(self):
        if self.chilled_mode():
            return "냉장 보관<br>개봉 후 가급적 빨리 섭취"
        after = (f"냉장 해동 후 {self.g('storage.thawed_text')}" if self.g("storage.thawed_text")
                 else f"냉장 해동 후 {self.thaw()}일 이내 섭취")
        return f"냉동 {self.g('freeze')} 보관<br>{after}<br>해동 후 재냉동 금지"

    def thaw(self):
        return self.g("storage.thawed_days") or self.g("thaw_days")[self.g("kind", "pork")]

    def s17_end(self):
        s = self.g("ship")
        ship_rows = [
            ("출발", f"{s['cutoff']} 전 주문은<br><strong>오늘 바로 출발</strong>해요"),
            ("쉬는 날", f"{s['no_day']}에는 출고하지 않아요.<br>다음 평일에 출발해요"),
            ("택배", f"{s['courier']} · 배송비 {s['fee']}"
                     + (f"<br><strong>{s['free_over']} 이상 무료</strong>" if s.get("free_over") else "")),  # free_over: "" = 무료배송 문구 없음
            ("배송 불가", f"{s['no_area']}은<br>배송이 어려워요"),
        ]
        ship = "".join(f'<div class="kv"><p class="sub">{a}</p><p>{b}</p></div>' for a, b in ship_rows)
        qa = (self.g("qa_common") or []) + (self.g("qa") or [])
        qas = "".join(f'<div class="qa"><p class="qq">Q. {x["q"]}</p><p>{x["a"].replace("{keep}", self.keep_line())}</p></div>'
                      for x in qa)
        rd = self.g("return_days")
        return (
            f'<section class="sec s-ship" data-label="배송안내" data-sec="17"><h2>배송 안내</h2>'
            f'<div class="kvs mt-l">{ship}</div></section>'
            f'<section class="sec s-qa" data-label="자주묻는질문" data-sec="17"><h2>자주 묻는 질문</h2>'
            f'<div class="mt-l">{qas}</div></section>'
            f'<section class="sec s-return" data-label="교환반품" data-sec="17"><h2>교환·반품</h2>'
            f'<p class="mt">받으신 날부터 <strong>{rd}일 안에</strong><br>네이버 톡톡으로 사진과 함께 알려 주세요.<br>'
            f'상품에 문제가 있으면<br>교환·반품해 드려요.</p>'
            f'<p class="meta mt">상담 {self.g("phone")} · 네이버 톡톡이 가장 빨라요</p></section>'
            f'<section class="sec s-cta" data-label="마지막CTA" data-sec="17"><div class="hero">'
            f'{self.img("cook2", "hero-img")}<div class="fade"></div></div>'
            f'<h2 class="cta-t">{self.v("cta_title", "17", "마지막 CTA 제목")}</h2>'
            f'<p class="mt">{self.g("cta_sub")}</p></section>'
            + self.child_img("same_day", "당일출고")
        )

    def maker_row(self, n, origin):
        maker = n.get("maker") or self.need("18", "생산자")
        if "국내" in str(origin) or n.get("importer") is False:  # importer: false → 수입자 빼기
            return maker
        return f"생산자: {maker}<br>수입자: {n.get('importer') or self.need('18', '수입자')}"

    def notice_processed(self, n):
        """양념육 등 가공식품 고시 (notice.type: processed) — 값은 제품 라벨 그대로"""
        return [
            ("제품명", n.get("label_name") or self.v("name", "18", "상품명")),
            ("식품의 유형", n.get("food_type") or self.need("18", "식품의 유형")),
            ("생산자 및 소재지", n.get("maker") or self.need("18", "생산자 및 소재지")),
            ("제조연월일, 소비기한 또는 품질유지기한", f"제조연월일: 포장 라벨에 표기<br>{self.shelf_notice()}"),
            ("포장단위별 내용물의 용량(중량), 수량", n.get("amount") or self.v("weight", "18", "중량")),
            ("원재료명 및 함량", n.get("ingredients") or self.need("18", "원재료명 및 함량")),
            *([] if n.get("nutrition") is False else
              [("영양성분", n.get("nutrition") or self.need("18", "영양성분 (표시 대상 아니면 '해당 없음', 줄을 빼려면 false)"))]),
            ("유전자변형식품에 해당하는 경우의 표시", n.get("gmo") or self.need("18", "유전자변형식품 표시 여부")),
            ("소비자안전을 위한 주의사항", n.get("caution") or self.need("18", "주의사항")),
            ("수입식품에 해당하는 경우", n.get("imported_food") or "해당 없음 (국내 제조)"),
            ("보관방법", self.keep_notice()),
            ("소비자상담 관련 전화번호", f"{self.g('phone')} (네이버 톡톡 우선)"),
        ]

    def s18_notice(self):
        n, origin = self.g("notice"), self.g("origin")
        imp = "해당 없음" if "국내" in str(origin) else ("축산물위생관리법에 따른 수입신고 필" if origin else self.need("18", "원산지"))
        rows = self.notice_processed(n) if n.get("type") == "processed" else [
            ("품목 또는 명칭", self.v("name", "18", "상품명")),
            ("포장단위별 내용물의 용량(중량), 수량", self.v("weight", "18", "중량")),
            ("생산자" if n.get("importer") is False else "생산자, 수입자", self.maker_row(n, origin)),
            ("원산지", origin or self.need("18", "원산지")),
            ("제조연월일, 소비기한", f"제조연월일: 포장 라벨에 표기<br>{self.shelf_notice()}"),
            ("관련법상 표시사항", f"축산물 등급: {n.get('grade') or self.need('18', '등급')}<br>이력관리번호: {n.get('trace')}"),
            ("수입 축산물", imp),
            ("상품구성", n.get("set") or f"{self.g('name')} {self.g('weight')}"),
            ("보관방법 또는 취급방법", self.keep_notice()),
            ("소비자상담 관련 전화번호", f"{self.g('phone')} (네이버 톡톡 우선)"),
        ]
        trs = "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in rows)
        sl = self.g("seller")
        return (f'<section class="sec s-notice" data-label="상품정보제공고시" data-sec="18"><h3>상품정보제공고시</h3>'
                f'<table class="ntc mt">{trs}</table></section>'
                f'<section class="sec s-seller" data-label="판매자정보" data-sec="18"><h3>판매자 정보</h3>'
                f'<table class="ntc mt"><tr><th>상호</th><td>{sl["name"]}</td></tr>'
                f'<tr><th>주소</th><td>{sl["addr"]}</td></tr>'
                f'<tr><th>상담</th><td>{self.g("phone")} · 네이버 톡톡 우선</td></tr>'
                f'<tr><th>HACCP</th><td>HACCP 인증 작업장에서 포장</td></tr></table></section>')

    # ─── 조립 ───────────────────────────────────────────────────
    def build(self):
        if self.dist.exists():
            shutil.rmtree(self.dist)
        (self.dist / "fonts").mkdir(parents=True)
        for f in (COMMON / "fonts").glob("*.woff2"):
            shutil.copyfile(f, self.dist / "fonts" / f.name)
        sd = self.g("same_day_gif")
        gifs.blink_gif(COMMON / "gen" / "same_day.gif", sd["top"], sd["big"])

        pf, tf = self.g("points.format", "grid"), self.g("targets.format", "bubble")
        if pf == tf:
            self.notes.append(f"차별점(points)과 추천대상(targets)이 같은 형식({pf})입니다 — 다르게 골라 주세요")
        others = []
        for y in (HERE / "products").glob("*/product.yaml"):
            if y.parent.name in (self.slug, "_template") or y.parent.name.startswith("zz-"):  # zz- = 디자인 시안용 임시 복사본
                continue
            o = yaml.safe_load(y.read_text()) or {}
            others.append(f"{y.parent.name}: 차별점 {o.get('points', {}).get('format')}, 추천 {o.get('targets', {}).get('format')}")
        if others:
            self.notes.append("다른 제품 형식 → " + " / ".join(others))

        body = "".join([
            self.s01_main(), self.s01_proven(), self.s02_name(),
            *((self.s04_reviews(), self.s02_summary(), self.s03_sameday()) if self.g("reviews_early")  # 후기를 상품명 바로 뒤로
              else (self.s02_summary(), self.s03_sameday(), self.s04_reviews())),
            self.s05_local(), self.s06_family(), self.s07_trust(), self.s08_origin(), self.s09_hook(), self.s09_work(),
            self.s10_health() if self.g("health") is not False else "",  # health: false = 이 섹션 없음
            self.s11_targets(), self.s12_factory(), self.s13_compare(), self.s14_cook(),
            self.s15_haccp(), self.s16_pack(), self.s17_end(), self.s18_notice(),
        ])
        css = (HERE / "style.css").read_text()
        theme = self.g("theme")  # 디자인 테마 (선택): themes/<이름>.css 를 기본 스타일 위에 덮어씀
        if theme:
            css += "\n" + (HERE / "themes" / f"{theme}.css").read_text()
        title = f'{self.g("brand")} {self.g("name") or self.slug} 상세페이지'
        seen, miss = set(), []
        for m in self.missing:
            if m not in seen:
                seen.add(m)
                miss.append(m)
        rep = "".join(f"<li><b>{s}</b> {l}</li>" for s, l in miss)
        opt = "".join(f"<li><b>{s}</b> {l}</li>" for s, l in dict.fromkeys(self.optional))
        notes = "".join(f"<li>{n}</li>" for n in self.notes)
        bar = (f'<aside class="pv"><p><strong>미리보기</strong> · 가로 860px · '
               f'빨간 점선 = 입력 필요 {len(miss)}곳 · 회색 상자 = 사진·GIF 자리</p>'
               f'<details><summary>채워야 할 것 보기</summary><ul>{rep}</ul>'
               f'{f"<p>선택 사진</p><ul>{opt}</ul>" if opt else ""}'
               f'{f"<p>알림</p><ul>{notes}</ul>" if notes else ""}</details></aside>')
        if self.g("flow_text"):  # flow_text: true = 본문(<p>) 속 줄바꿈을 없애고 문장을 이어서 씀 (빈 줄 <br><br>은 문단 나눔으로 남김)
            def _flow(m):
                if "hero-copy" in m.group(1):  # 메인 사진 위 큰 문구는 일부러 나눈 줄이라 그대로
                    return m.group(0)
                t = re.sub(r"(<br>\s*){2,}", "\x00", m.group(2))
                t = re.sub(r"\s*<br>\s*", " ", t).replace("\x00", "<br><br>")
                return f"{m.group(1)}{t}</p>"
            body = re.sub(r"(<p(?: [^>]*)?>)(.*?)</p>", _flow, body, flags=re.S)
        html = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="claude:search" content="네이버 스마트스토어용 육류 상세페이지 미리보기. 가로 860px 흰 바탕에 빨강 강조, 18개 섹션이 고정된 틀로 이어지고 사진·GIF 자리와 입력이 필요한 칸이 표시된다. 섹션별 이미지로 내보내기 전에 확인하는 화면.">
<style>{css}</style></head>
<body class="{f"theme-{theme}" if theme else ""}">{bar}<main class="page">{body}</main>
<script>{{const fit=()=>{{const w=innerWidth;document.documentElement.style.zoom=w<860?w/860:1}};fit();addEventListener('resize',fit)}}</script>
</body></html>"""
        (self.dist / "index.html").write_text(html)
        return miss


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    pg = Page(sys.argv[1])
    miss = pg.build()
    print(f"완성: {pg.dist / 'index.html'}")
    print(f"입력 필요 {len(miss)}곳")
    for s, l in miss:
        print(f"  [{s}] {l}")
    for n in pg.notes:
        print(f"  알림: {n}")


if __name__ == "__main__":
    main()
