"""블로그(APLY TIMES) RSS에서 최신글 3개를 읽어 _data/blog_latest.json으로 저장한다.

블로그 RSS는 다른 도메인에서 브라우저로 직접 읽을 수 없어서(CORS 미허용),
GitHub Actions(.github/workflows/blog-feed.yml)가 주기적으로 이 스크립트를 실행하고
Jekyll이 빌드할 때 회사소개 페이지에 글 목록을 넣는다.

로컬 실행: python _scripts/fetch_blog_feed.py
          python _scripts/fetch_blog_feed.py rss.xml   (curl로 받아 둔 RSS 파일 사용)
"""
import email.utils
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

FEED_URL = "https://blog.aply.biz/rss"
BLOG_PREFIX = "https://blog.aply.biz/"
COUNT = 3
OUT = Path(__file__).resolve().parent.parent / "_data" / "blog_latest.json"


def first_image(description):
    match = re.search(r'<img[^>]+src="(https://[^"]+)"', description or "")
    return html.unescape(match.group(1)) if match else ""


def read_feed():
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).read_bytes()
    req = urllib.request.Request(FEED_URL, headers={"User-Agent": "aply-homepage-feed/1.0"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read()


def main():
    root = ET.fromstring(read_feed())

    items = []
    for item in root.iter("item"):
        url = (item.findtext("link") or "").strip()
        title = (item.findtext("title") or "").strip()
        # 우리 블로그 글만 받는다 (페이지에 링크로 들어가므로)
        if not url.startswith(BLOG_PREFIX) or not title:
            continue
        published = email.utils.parsedate_to_datetime(item.findtext("pubDate"))
        items.append({
            "title": title,
            "url": url,
            "date": published.strftime("%Y-%m-%d"),
            "category": (item.findtext("category") or "").strip(),
            "image": first_image(item.findtext("description")),
        })

    items.sort(key=lambda i: i["date"], reverse=True)
    items = items[:COUNT]
    if not items:
        # RSS가 비었거나 형식이 바뀌면 기존 파일을 지우지 않고 실패로 끝낸다
        sys.exit("RSS에서 글을 찾지 못했습니다: " + FEED_URL)

    data = {"source": FEED_URL, "items": items}
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if OUT.exists() and OUT.read_text(encoding="utf-8") == text:
        print("변경 없음")
        return
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print("갱신:", ", ".join(i["date"] for i in items))


if __name__ == "__main__":
    main()
