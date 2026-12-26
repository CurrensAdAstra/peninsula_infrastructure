"""Markdown → HTML 변환(PDF·웹 공용)."""
from __future__ import annotations

import re
from pathlib import Path

import markdown

VERSION = "v0.3.15"
DATE = "2026-12-26"

MD_EXT = ["tables", "attr_list", "sane_lists", "toc", "fenced_code"]


def md_to_html(path: Path) -> tuple[str, str]:
    """(제목, 본문 HTML)을 돌려준다. 첫 H1을 제목으로 쓴다."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^# (.+)$", text, flags=re.M)
    title = m.group(1).strip() if m else path.stem
    md = markdown.Markdown(extensions=MD_EXT, extension_configs={"toc": {"slugify": slug}})
    html = md.convert(text)
    # 표 안 숫자 열 정렬 보존, 외부 링크는 새 창
    html = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', html)
    return title, html


def slug(value: str, sep: str) -> str:
    v = re.sub(r"[^\w\s가-힣-]", "", value).strip().lower()
    return re.sub(r"[\s]+", sep, v)


BASE_CSS = """
:root{--ink:#191919;--ink2:#5f6b76;--line:#dce2e7;--head:#142f43;--th:#21445b;--soft:#f6f8fa;
      --west:#5b3fd1;--east:#008f75}
body{font-family:"NanumGothic","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;color:var(--ink);line-height:1.65}
h1{color:var(--head);letter-spacing:-.01em}
h2{color:var(--head);border-bottom:1px solid var(--line);padding-bottom:.2em}
table{border-collapse:collapse;width:100%;margin:.6em 0 1.1em}
th{background:var(--th);color:#fff;font-weight:700;text-align:left;padding:.45em .6em}
td{border-bottom:1px solid var(--line);padding:.4em .6em;vertical-align:top}
tr:last-child td{border-bottom:1.5px solid var(--th)}
td[style*="right"],th[style*="right"]{font-variant-numeric:tabular-nums}
code{background:var(--soft);padding:.05em .3em;border-radius:3px;font-size:.92em}
pre{background:var(--soft);padding:.8em;border-radius:6px;overflow:auto}
img{max-width:100%}
a{color:#1b64be}
"""
