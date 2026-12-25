"""docs/01_master_plan.md → docs/01_master_plan.pdf (WeasyPrint)."""
from __future__ import annotations

from weasyprint import CSS, HTML

from common import ROOT
from render import BASE_CSS, VERSION, md_to_html

PDF_CSS = f"""
@page {{
  size: A4; margin: 20mm 17mm 18mm 17mm;
  @top-left {{ content: "국가 기간 인프라 | 개념계획 {VERSION}"; font-size: 7.5pt; color: #637080; }}
  @bottom-left {{ content: "민간 재건 · 검증 전 가정 · 참조선 © OpenStreetMap contributors"; font-size: 7.5pt; color: #637080; }}
  @bottom-right {{ content: counter(page); font-size: 8pt; color: #637080; }}
}}
@page :first {{ @top-left {{ content: none; }} }}
body {{ font-size: 9.6pt; line-height: 1.62; }}
h1 {{ font-size: 19pt; margin: 0 0 .5em; page-break-before: always; }}
h1:first-of-type {{ page-break-before: avoid; font-size: 22pt; margin-top: 4mm; }}
h2 {{ font-size: 12.5pt; margin: 1.3em 0 .5em; page-break-after: avoid; }}
table {{ font-size: 8.4pt; break-inside: avoid; }}
tr {{ page-break-inside: avoid; }}
thead {{ display: table-header-group; }}
p {{ margin: .45em 0 .7em; text-align: justify; }}
ul {{ padding-left: 1.2em; }} li {{ margin: .2em 0; }}
p:has(> img) {{ text-align: center; margin: .4em 0 .2em; page-break-inside: avoid; }}
img {{ width: 100%; max-height: 205mm; object-fit: contain; }}
h1#부록-a-개념-공구-레지스터 ~ table {{ font-size: 7.2pt; break-inside: auto; }}
h1#부록-a-개념-공구-레지스터 ~ table td {{ padding: .22em .4em; }}
"""


def main():
    src = ROOT / "docs" / "01_master_plan.md"
    title, body = md_to_html(src)
    html = f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{title}</title></head><body>{body}</body></html>'
    out = ROOT / "docs" / "01_master_plan.pdf"
    doc = HTML(string=html, base_url=str(src.parent) + "/").render(
        stylesheets=[CSS(string=BASE_CSS), CSS(string=PDF_CSS)])
    doc.write_pdf(out)
    print(f"{out.name}: {len(doc.pages)} pages")


if __name__ == "__main__":
    main()
