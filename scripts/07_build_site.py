"""GitHub Pages용 정적 사이트(site/) 생성.

index.html(개요·지표·지도·다운로드), lines.html(노선 상세), lots.html·lot-*.html(선형 공구), plan/validation/sources.html(문서), map.html(대화형 지도)
수치는 data/model_summary.json, data/segments.csv에서 읽는다.
"""
from __future__ import annotations

import html as H
import json
import shutil

import pandas as pd

from common import DATA, GIS, ROOT
from render import BASE_CSS, DATE, VERSION, md_to_html
import lines_page
import lots_page

SITE = ROOT / "site"
REPO = "https://github.com/CurrensAdAstra/peninsula_infrastructure"

NAV = [("index.html", "개요"), ("map.html", "지도"), ("lines.html", "노선 상세"), ("lots.html", "공구"), ("plan.html", "기본계획"),
       ("validation.html", "검증 실행계획"), ("sources.html", "출처"), ("index.html#data", "데이터")]

SITE_CSS = """
*{box-sizing:border-box}
body{margin:0;background:#fff;font-size:16px}
.top{background:var(--head);color:#fff}
.top .in{max-width:1080px;margin:0 auto;padding:14px 20px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.top .brand{font-weight:700;font-size:15px;margin-right:auto;color:#fff;text-decoration:none}
.top a{color:#dfe8ef;text-decoration:none;font-size:14px}
.top a:hover,.top a.on{color:#fff;text-decoration:underline}
main{max-width:1080px;margin:0 auto;padding:22px 20px 60px}
main > p > img{width:100%;border:1px solid var(--line);border-radius:8px}
.hero h1{font-size:30px;margin:.2em 0 .1em}
.meta{color:var(--ink2);font-size:14px;margin:0 0 1em}
.warn{background:#fff8e6;border-left:4px solid #f2c46b;padding:10px 14px;font-size:14px;border-radius:4px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin:22px 0}
.kpi{border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi .v{font-size:28px;font-weight:700;color:var(--head);font-variant-numeric:tabular-nums}
.kpi .l{font-size:13px;color:var(--ink2);margin-top:2px}
.kpi .s{font-size:12px;color:var(--ink2);margin-top:8px;border-top:1px dashed var(--line);padding-top:6px}
.mapframe{width:100%;height:640px;border:1px solid var(--line);border-radius:10px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.card{display:block;border:1px solid var(--line);border-radius:10px;padding:14px 16px;color:inherit;text-decoration:none}
.card:hover{border-color:#9fb2c3;background:#fafcfd}
.card b{display:block;color:var(--head);margin-bottom:4px}
.card span{font-size:13px;color:var(--ink2)}
table{font-size:14px}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.doc{max-width:860px}
.doc table{font-size:13.5px;display:block;overflow-x:auto}
.doc h1{font-size:26px;margin-top:1.6em}
.doc h1:first-child{margin-top:.2em}
.doc img{border:1px solid var(--line);border-radius:8px;margin:.4em 0}
footer{border-top:1px solid var(--line);color:var(--ink2);font-size:12.5px}
footer .in{max-width:1080px;margin:0 auto;padding:16px 20px}
.dl li{margin:.35em 0}
.dl code{font-size:13px}
"""


def page(title, body, active, extra_head=""):
    nav = "".join(f'<a href="{h}" class="{"on" if h == active else ""}">{t}</a>' for h, t in NAV)
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{H.escape(title)}</title>
<meta name="description" content="북한 지역 국가 기간 인프라(교통·전력·통신) 개념계획 {VERSION}: 선형 대안(경의고속철도·동해선 축), 채택 선형 50개 공구, 하천 교차·지형 선별, 사업비 시나리오.">
<style>{BASE_CSS}{SITE_CSS}</style>{extra_head}</head><body>
<div class="top"><div class="in"><a class="brand" href="index.html">국가 기간 인프라 개념계획 {VERSION}</a>{nav}
<a href="{REPO}">GitHub</a></div></div>
<main>{body}</main>
<footer><div class="in">개념계획 {VERSION} · {DATE} · 민간 재건 목적의 기획 자료이며 예산 승인·시공 설계·투자 약정이 아닙니다.
참조선·공구·교차점: © OpenStreetMap contributors(ODbL 1.0) · 하천: HydroRIVERS v1.0 · 지형: Copernicus DEM GLO-90 · 배경: Natural Earth.</div></footer>
</body></html>"""


def index():
    sm = json.loads((DATA / "model_summary.json").read_text(encoding="utf-8"))
    seg = pd.read_csv(DATA / "segments.csv")
    sc = sm["scenarios"][str(sm["scenario"])]
    x = seg[["rail_x_large", "rail_x_medium", "rail_x_small"]].sum()
    lot = pd.read_csv(DATA / "lot_register.csv")
    lb = lot[lot.in_base_cost == "예"]
    nw, ne_ = int((lb.axis == "서부").sum()), int((lb.axis == "동부").sum())
    ax = sm["by_axis"]
    alt_df = pd.read_csv(DATA / "alignment_alternatives.csv")
    k3 = alt_df[(alt_df.axis == "동부") & (alt_df.decision == "채택") & alt_df.rep.astype(bool)].iloc[0]
    hv = alt_df[(alt_df.axis == "동부") & (alt_df.alt == f"S{[0.0, 0.1, 0.3, 1.0].index(float(k3.lam))}-경유")].iloc[0]
    hv_dc = k3.cost_struct_tn - hv.cost_struct_tn
    kpis = [
        (f"{sc['length_km']:,.1f} km", "북측 신설 연장(채택 선형)", f"경의고속철도 {ax['서부']['length_km']:,.1f} km · 동해선 축 {ax['동부']['length_km']:,.1f} km(두만강 국경까지, 라선–국경 {sm['border_ext']['length_km']:.1f} km 포함)"),
        (f"{sc['total']:,.2f}조 원", "개략 사업비(예비비 포함)", f"서부 {ax['서부']['total']:.2f} · 동부 {ax['동부']['total']:.2f} · 국제연결(중국) {sm['intl']['total']:.2f} 포함 · v0.3.4까지 {sm['scenarios']['3']['total']:.2f} · v0.1 {sm['v01_total']:.2f}"),
        (f"{len(lot)}개", "채택 선형 공구(약 20 km)", f"경의 {nw}개 · 동해선 {ne_}개 · 공구별 사업비·구조물 후보"),
        (f"{int(lot.x_large.sum() + lot.x_medium.sum() + lot.x_small.sum())}곳", "하천 교차 후보(채택 선형)", f"대 {int(lot.x_large.sum())} · 중 {int(lot.x_medium.sum())} · 소 {int(lot.x_small.sum())} — 교량 수량 아님"),
    ]
    kp = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div><div class="s">{s}</div></div>'
                 for v, l, s in kpis)
    rows = "".join(
        f"<tr><td>{r.segment}</td><td>{r.axis}</td><td class='n'>{r.plan_km_v01:,}</td><td class='n'>{r.rail_km:,.1f}</td>"
        f"<td class='n'>{r.rail_south_km:,.1f}</td><td class='n'>{r.packages}</td>"
        f"<td class='n'>{r.rail_terrain_산지_share:.0%}</td><td class='n'>{int(r.rail_x_total)}</td></tr>"
        for r in seg.itertuples())
    alt = [a for a in sm["alternatives"] if a["rep"] or a["alt"] == "S0-자유"]
    def num(v, f="{:,.1f}"):
        return "–" if v is None else f.format(v)
    arows = "".join(
        f"<tr><td>{a['axis']}</td><td>{a['alt']}</td><td>{H.escape(a['name'])}</td><td class='n'>{num(a['lam'], '{:g}')}</td>"
        f"<td class='n'>{a['length_km']:,.1f}</td><td class='n'>{a['tunnel_km']:,.1f}</td><td class='n'>{a['bridge_km']:,.1f}</td>"
        f"<td class='n'>{a['run_min_350' if a['alt'][:2] in ('K1', 'K2') else 'run_min_200']:,.0f}</td>"
        f"<td class='n'>{a['civil_tn']:,.2f}</td><td>{a.get('decision') or ''}</td></tr>" for a in alt)
    data_files = [
        ("downloads/01_master_plan.pdf", "기본계획 PDF", "인쇄·열람용 전체 보고서"),
        ("downloads/planning_model.xlsx", "사업비 모델(Excel)", "파란색 가정을 바꾸면 사업비·재원·자재가 다시 계산됨"),
        ("downloads/segments.csv", "구간 표", "계획·직선·OSM 참조선 연장, 남측 연장, 지형 비율, 하천 교차 수"),
        ("downloads/package_register.csv", "공구 레지스터", "61개 공구: 위치(km), 남북 위치, 지형, 하천 교차, v0.1 ID 대응"),
        ("downloads/river_crossings.csv", "하천 교차 후보", "600곳: 유역면적, Strahler 차수, 평균유량, 규모, 공구"),
        ("downloads/reference_alignments.geojson", "참조선(GeoJSON)", "구간별 철도·도로 참조선 — QGIS에서 열기"),
        ("downloads/alignment_alternatives.csv", "선형 대안 표", "36개 대안: 연장, 지형, 하천 교차, 터널·교량 후보, 주행시간, 노반·궤도 공사비"),
        ("downloads/alignment_alternatives_legs.csv", "선형 대안 구간 표", "대안별 경유역 사이 구간 값"),
        ("downloads/alignment_structures.csv", "터널·교량 후보 구간", "대안·구간별 후보 구간의 위치(km), 연장, 최대 깊이"),
        ("downloads/alignment_crossings.csv", "선형 대안 하천 교차", "대안·구간별 하천 교차점: 위치(km), 규모, 이름, 좌표"),
        ("downloads/alignment_alternatives.geojson", "선형 대안(GeoJSON)", "대안 선형과 경유역 — QGIS에서 열기"),
        ("downloads/lot_register.csv", "선형 공구 표", "채택 선형(K1·K3)을 나눈 공구: 공구명, 위치, 지형, 선형, 공종 구성, 하천, 노반·궤도 공사비, 개략 사업비"),
        ("downloads/lot_structures.csv", "선형 공구별 터널·교량 후보", "공구별 후보 목록: 위치(km), 연장, 최대 깊이, 좌표"),
        ("downloads/lot_crossings.csv", "선형 공구별 하천 교차", "공구별 교차점: 위치(km), 규모, 유역면적, 이름, 좌표"),
        ("downloads/adopted_points_100m.csv", "채택 선형 100 m 측점", "좌표, 지반고, 계획고, 곡선 반경, 지형 구분, 공종"),
        ("downloads/lots.geojson", "선형 공구(GeoJSON)", "채택 선형 공구별 선 — QGIS에서 열기"),
        ("lots.html", "공구별 좌표 파일", "공구 페이지마다 100 m 측점 좌표(CSV, WGS84·UTM 52N)와 선형·구조물 후보·하천 교차(GeoJSON)"),
        ("downloads/packages.geojson", "개념 공구(GeoJSON)", "참조 철도선 균등 등분(v0.2의 61개)"),
        ("downloads/river_crossings.geojson", "하천 교차(GeoJSON)", "교차 후보 점"),
    ]
    dl = "".join(f'<li><a href="{f}">{t}</a> — {d} <code>{f.split("/")[-1]}</code></li>' for f, t, d in data_files)
    body = f"""
<section class="hero">
<h1>북한 지역 국가 기간 인프라 구축 기본계획</h1>
<p class="meta">개념계획 {VERSION} · {DATE} · 교통·전력·통신 통합 기간망 · 민간 재건·공공서비스</p>
<p class="warn">통일 이후 민간 행정과 안전한 건설이 가능한 상황을 가정한 개념계획입니다. 모든 수치는 기획용 가정이며,
지도의 선은 기존 OSM 선로·도로를 따른 <b>참조선</b>과 90 m 지형자료로 만든 <b>선별용 선형</b>이며 시공선형이 아닙니다. 강제동원, 무보상 수용, 군사적 용도는 범위에 포함되지 않습니다.</p>
</section>
<div class="kpis">{kp}</div>
<h2>개념 회랑 지도</h2>
<p>공구를 누르면 위치·지형·하천 교차 정보가 나옵니다. 아래 표에서 공구를 고르면 지도가 이동합니다. <a href="map.html">전체 화면으로 열기</a></p>
<iframe class="mapframe" src="map.html" title="개념 회랑 대화형 지도" loading="lazy"></iframe>
<h2>참조선 구간 요약(v0.2)</h2>
<p class="meta">기존 철도 참조선을 나눈 7개 구간과 61개 개념 공구입니다. 기본 사업비는 v0.3.5부터 채택 선형을 나눈 <a href="lots.html">공구</a> 기준으로 계산합니다.</p>
<table><thead><tr><th>구간</th><th>축</th><th class="n">계획(km)</th><th class="n">OSM 철도 참조선</th><th class="n">남측(km)</th>
<th class="n">공구</th><th class="n">산지 비율</th><th class="n">하천 교차</th></tr></thead><tbody>{rows}</tbody></table>
<p class="meta">하천 교차는 유역 10 km² 이상 하천과 철도 참조선의 교차 후보(HydroRIVERS). 산지 비율은 참조선 ±1 km, 1 km 구간 기복 100 m 이상 비율.</p>
<h2>선형 대안: 얼마나 곧게 펼 수 있나</h2>
<p>기존 철도·도로 회랑 외에, 지형 기복에 비용을 매긴 최소비용 경로로 직선화 정도(λ)를 4단계로 바꿔 가며 선형을 만들었습니다.
λ=0은 지형을 무시한 최대 직선화이고, λ가 클수록 기복이 큰 곳을 돌아갑니다. 경의고속철도 경로안(K1·K2·K1A)과 동해선 축(K3, 아시안 하이웨이 6호선 회랑)도 같은 방법으로 비교했습니다.
<b>경로 결정: 해주와 함흥은 경유하지 않고, 안주 일대는 신안주에서 꺾습니다.</b> 경의고속철도는 해주 미경유·신안주 경유안(K1), 동해선 축은 함흥 미경유안(K3)을 채택했고, 해주 경유안(K2)과 평양–정주 직결안(K1A)은 비교 근거로만 표에 남겼습니다.
v0.3.2에서 바다 위를 지나던 해안 선형을 고쳤고, 함흥을 경유하는 선이 노반·궤도 공사비가 {hv_dc:.2f}조 원 적지만 v0.3.3에서 함흥 미경유를 다시 확정했습니다.
v0.3.5에서 직선화·경로안 선형의 기준 미달 곡선을 없애고(원곡선 반경 2,900 m, 경의고속철도 6,100 m) 모든 대안을 다시 계산했으며, 기본 사업비를 채택 선형 공구 기준으로 바꿨습니다. v0.3.6에서 라선–두만강 국경 구간과 중국 단둥 국제연결 비용을 기본 사업비에 넣었습니다.
두 채택 경로의 상세 설명은 <a href="lines.html">노선 상세</a>에, 채택 경로를 약 20 km씩 나눈 공구별 구성은 <a href="lots.html">공구 구성</a>에 있습니다.
표는 북측 구간 기준이며, 동부는 군사분계선에서 두만강 국경(조러 친선교)까지입니다.</p>
<table><thead><tr><th>축</th><th>대안</th><th>이름</th><th class="n">λ</th><th class="n">연장(km)</th><th class="n">터널 후보(km)</th>
<th class="n">교량 후보(km)</th><th class="n">주행(분)</th><th class="n">노반·궤도(조 원)</th><th>결정</th></tr></thead><tbody>{arows}</tbody></table>
<p class="meta">대표안과 최대 직선화(S0-자유)만 표시. 주행시간은 최고속도 200 km/h, 경의고속철도(K1·K2·K1A)는 350 km/h 기준. 노반·궤도 공사비는 KDI 2021 복선 공종 단가(2019년 가격)이며
시스템·역사·용지비를 뺀 대안 비교용 값으로, 기본 사업비(지형 가중 단가 방식)와는 다른 방법입니다. 터널·교량 후보는 90 m DEM 종단 선별 결과이며 구조물 수량이 아닙니다.</p>
<p><img src="assets/alternatives_west.svg" alt="서부 축 선형 대안 지도"></p>
<p><img src="assets/alternatives_east.svg" alt="동부 축 선형 대안 지도"></p>
<p><img src="assets/alternatives_tradeoff.svg" alt="직선화 정도에 따른 연장과 노반·궤도 공사비"></p>
<p>방법·한계와 경유 도시(사리원·원산·함흥) 검토는 <a href="plan.html#선형-대안-직선화와-경유-도시">기본계획의 선형 대안 장</a>에 있습니다.</p>
<h2>문서</h2>
<div class="cards">
<a class="card" href="lines.html"><b>노선 상세</b><span>경의고속철도·동해선 축 채택 경로: 구간별 지형·터널·교량 후보, 종단면도, 하천, 남측 구간, 국경 연결</span></a>
<a class="card" href="lots.html"><b>공구 구성</b><span>채택 선형을 약 20 km씩 나눈 50개 공구: 공구명, 위치도, 종단면도, 개략 사업비, 공종 구성, 터널·교량 후보, 하천 교차</span></a>
<a class="card" href="plan.html"><b>기본계획 {VERSION}</b><span>노선·공구, 선형 대안, 통합 설계, 구조물, 물류, 일정, 사업비, 검증 — 부록: 61개 공구표</span></a>
<a class="card" href="validation.html"><b>검증 실행계획</b><span>단계 승인(G0~G5), V01~V08 세부 작업·완료 기준·선후관계</span></a>
<a class="card" href="sources.html"><b>출처</b><span>공간 데이터 라이선스, 선형 기준·공종 단가, 남측 시설 현황(공식 자료 대조)</span></a>
<a class="card" href="downloads/01_master_plan.pdf"><b>PDF 내려받기</b><span>인쇄용 기본계획 전체</span></a>
</div>
<h2 id="data">데이터 내려받기</h2>
<ul class="dl">{dl}</ul>
<p class="meta">GIS·표 데이터는 OpenStreetMap 파생 데이터로 ODbL 1.0을 따릅니다. 원본과 재현 스크립트는 <a href="{REPO}">GitHub 저장소</a>에 있습니다.</p>
"""
    return page(f"국가 기간 인프라 개념계획 {VERSION}", body, "index.html")


def doc(md_name, out_name):
    title, body = md_to_html(ROOT / "docs" / md_name)
    body = body.replace('src="../gis/', 'src="assets/')
    return out_name, page(f"{title} — {VERSION}", f'<article class="doc">{body}</article>', out_name)


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    (SITE / "assets").mkdir(parents=True)
    (SITE / "downloads").mkdir()
    (SITE / "index.html").write_text(index(), encoding="utf-8")
    lb, lh = lines_page.build(VERSION, DATE)
    (SITE / "lines.html").write_text(page(f"노선 상세: 경의고속철도·동해선 축 — {VERSION}", lb, "lines.html", lh), encoding="utf-8")
    lb, lh = lots_page.build_index(VERSION, DATE)
    (SITE / "lots.html").write_text(page(f"공구 구성: 경의고속철도·동해선 축 — {VERSION}", lb, "lots.html", lh), encoding="utf-8")
    lots_page.write_downloads(SITE / "downloads" / "lots")
    for fname, title, lb, lh in lots_page.build_all(VERSION, DATE):
        (SITE / fname).write_text(page(f"{title} — {VERSION}", lb, "lots.html", lh), encoding="utf-8")
    for md, out in (("01_master_plan.md", "plan.html"), ("02_validation_plan.md", "validation.html"),
                    ("03_sources.md", "sources.html")):
        name, htmltext = doc(md, out)
        (SITE / name).write_text(htmltext, encoding="utf-8")
    for f in ("map.html", "map_data.js", "map_basemap.js"):
        shutil.copy(GIS / f, SITE / f)
    shutil.copytree(GIS / "vendor", SITE / "vendor")
    for f in GIS.glob("*.svg"):
        shutil.copy(f, SITE / "assets" / f.name)
    shutil.copytree(GIS / "lot_maps", SITE / "assets" / "lot_maps")
    for f in [ROOT / "docs" / "01_master_plan.pdf", ROOT / "models" / "planning_model.xlsx",
              DATA / "segments.csv", DATA / "package_register.csv", DATA / "river_crossings.csv",
              GIS / "reference_alignments.geojson", GIS / "packages.geojson", GIS / "river_crossings.geojson",
              DATA / "alignment_alternatives.csv", DATA / "alignment_alternatives_legs.csv",
              DATA / "alignment_structures.csv", DATA / "alignment_crossings.csv",
              GIS / "alignment_alternatives.geojson", DATA / "lot_register.csv", DATA / "lot_structures.csv",
              DATA / "lot_crossings.csv", DATA / "adopted_points_100m.csv", GIS / "lots.geojson"]:
        shutil.copy(f, SITE / "downloads" / f.name)
    (SITE / ".nojekyll").write_text("")
    n = sum(1 for _ in SITE.rglob("*") if _.is_file())
    print(f"site/: {n} files")


if __name__ == "__main__":
    main()
