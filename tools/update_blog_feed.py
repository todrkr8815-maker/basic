#!/usr/bin/env python3
"""네이버 블로그 RSS에서 최신 글 3개를 가져와 docs/js/blog-feed.js 로 저장합니다.

GitHub Actions(.github/workflows/blog-feed.yml)가 매일 실행합니다.
직접 실행: python3 tools/update_blog_feed.py
"""
import email.utils
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BLOG_ID = "oznatureno1"
FEED_URL = f"https://rss.blog.naver.com/{BLOG_ID}.xml"
OUT = Path(__file__).resolve().parent.parent / "docs" / "js" / "blog-feed.js"
COUNT = 3


def clean(text, limit=None):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if limit and len(text) > limit:
        text = text[:limit].rstrip() + "…"
    return text


def main():
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "Mozilla/5.0 (blog-feed updater)"})
    with urllib.request.urlopen(req, timeout=30) as res:
        root = ET.fromstring(res.read())

    posts = []
    for item in root.iter("item"):
        title = clean(item.findtext("title"))
        link = (item.findtext("link") or "").strip().split("?")[0]
        if not title or not link.startswith("https://blog.naver.com/"):
            continue
        date = ""
        pub = item.findtext("pubDate")
        if pub:
            try:
                date = email.utils.parsedate_to_datetime(pub).date().isoformat()
            except (TypeError, ValueError):
                date = ""
        posts.append({
            "title": title,
            "link": link,
            "date": date,
            "summary": clean(item.findtext("description"), 90),
        })
        if len(posts) == COUNT:
            break

    if not posts:
        print("블로그 글을 찾지 못해 기존 파일을 그대로 둡니다.", file=sys.stderr)
        return 1

    body = json.dumps(posts, ensure_ascii=False, indent=2)
    OUT.write_text(
        "// 네이버 블로그 최신 글 (자동 생성 파일 — 직접 고치지 마세요)\n"
        "// 만든 곳: tools/update_blog_feed.py · 매일 GitHub Actions가 새로 만듭니다.\n"
        f"window.BLOG_POSTS = {body};\n",
        encoding="utf-8",
    )
    print(f"{len(posts)}개 저장: " + " / ".join(p["title"] for p in posts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
