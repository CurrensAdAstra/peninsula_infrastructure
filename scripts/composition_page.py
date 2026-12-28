"""철로 구성 페이지: 회랑을 고속철도·일반철도·고속도로로 나눠 보여 주고, 도로와 복선 고속철도를 나란히 놓는 배치를 그린다.

입력  data/lot_register.csv, data/corridor_sections.csv, data/station_register.csv, data/timetable_summary.json, data/facility_register.csv, data/model_summary.json
출력  build() → (본문 HTML, head에 넣을 style)
"""
from __future__ import annotations

import json

import pandas as pd

from common import DATA

CSS = """
.cmx td,.cmx th{vertical-align:top}
.cmx td b{font-size:17px}
.cmx td small{display:block;color:var(--mut);font-size:12.5px;line-height:1.45;margin-top:2px}
.cmx td.no{color:var(--mut)}
.lane{display:grid;grid-template-columns:9.5em 1fr 5.5em;gap:6px 12px;align-items:center;margin:.6em 0 1.2em;font-size:14px}
.lane .bar{height:14px;background:#eef1f4;border-radius:3px;position:relative}
.lane .bar i{position:absolute;left:0;top:0;bottom:0;border-radius:3px}
.lane .bar i.none{background:repeating-linear-gradient(135deg,#c9d0d8 0 4px,transparent 4px 8px);border:1px dashed #9aa5b1}
.lane .v{text-align:right;font-variant-numeric:tabular-nums}
.lane .ax{grid-column:1/-1;font-weight:700;margin-top:.5em}
.spec th{width:11em}
.xsec{width:100%;max-width:860px;height:auto;display:block;margin:.6em 0}
.xsec text{font-family:inherit;fill:#1f2933}
.xsec .dim{font-size:11.5px;fill:#52606d}
.gap{border-left:4px solid #b4451f;background:#fdf4ef;padding:.7em 1em;margin:1em 0;border-radius:0 6px 6px 0}
"""
COL = {"고속철도": "#5b3fd1", "일반철도": "#008f75", "고속도로": "#5f6b78"}


# 평지 표준 단면(가정): (이름, 폭 m, 종류)
XSEC = [("비탈·배수", 3.0, "edge"), ("고속도로 왕복 4차로", 23.4, "road"), ("완충 녹지·방호 둑·통합관로", 10.0, "buf"), ("유지보수 도로", 4.0, "svc"),
        ("복선 고속철도 노반", 14.0, "rail"), ("배수·방음", 3.0, "edge")]
XCOL = {"edge": "#dfe5ea", "road": COL["고속도로"], "buf": "#b9d8a8", "svc": "#c9c2b0", "rail": COL["고속철도"]}


def xsec_svg():
    tot = sum(w for _, w, _ in XSEC)
    k, x0, y0 = 800 / tot, 30, 120
    out, x = [], x0
    for name, w, kind in XSEC:
        ww = w * k
        h = {"road": 16, "rail": 22, "buf": 30, "svc": 12, "edge": 8}[kind]
        out.append(f'<rect x="{x:.1f}" y="{y0 - h}" width="{ww - 2:.1f}" height="{h}" rx="2" fill="{XCOL[kind]}"/>')
        out.append(f'<text class="dim" x="{x + ww / 2:.1f}" y="{y0 + 16}" text-anchor="middle">{w:g} m</text>')
        ty = 30 if kind in ("road", "rail") else (52 if kind == "buf" else 74)
        out.append(f'<line x1="{x + ww / 2:.1f}" y1="{ty + 5}" x2="{x + ww / 2:.1f}" y2="{y0 - h - 3}" stroke="#9aa5b1" stroke-width="1"/>')
        anchor = "start" if x + ww / 2 < 80 else ("end" if x + ww / 2 > 800 else "middle")
        out.append(f'<text x="{x + ww / 2:.1f}" y="{ty}" text-anchor="{anchor}" font-size="{14 if kind in ("road", "rail") else 12.5}" font-weight="{700 if kind in ("road", "rail") else 400}">{name}</text>')
        if kind == "road":                      # 차로 4개와 중앙분리대
            for off in (3.0, 6.6, 13.2, 16.8):
                out.append(f'<rect x="{x + off * k + 1:.1f}" y="{y0 - 21}" width="{3.6 * k - 2:.1f}" height="5" fill="#2f3741"/>')
            out.append(f'<rect x="{x + 10.2 * k:.1f}" y="{y0 - 24}" width="{3.0 * k:.1f}" height="8" fill="#8d99a6"/>')
        if kind == "rail":                      # 궤도 2개(중심 간격 5.0 m)와 전차선주
            for c in (4.5, 9.5):
                cx = x + c * k
                out.append(f'<rect x="{cx - 1.3 * k:.1f}" y="{y0 - 27}" width="{2.6 * k:.1f}" height="5" fill="#2a1b6b"/>')
            for c in (1.0, 13.0):
                out.append(f'<line x1="{x + c * k:.1f}" y1="{y0 - 22}" x2="{x + c * k:.1f}" y2="{y0 - 62}" stroke="#2a1b6b" stroke-width="2"/>')
        if kind == "buf":
            out.append(f'<path d="M{x + 2:.1f} {y0 - 30} Q{x + ww / 2:.1f} {y0 - 46} {x + ww - 4:.1f} {y0 - 30}Z" fill="#8fbf78"/>')
        x += ww
    out.append(f'<line x1="{x0}" y1="{y0 + 30}" x2="{x0 + 800 - 2}" y2="{y0 + 30}" stroke="#52606d" stroke-width="1"/>')
    out.append(f'<text class="dim" x="{x0 + 400}" y="{y0 + 46}" text-anchor="middle">용지 폭 약 {tot:.0f} m(평지 흙쌓기·땅깎기 낮은 구간)</text>')
    return (f'<svg class="xsec" viewBox="0 0 860 175" role="img" aria-label="회랑 표준 단면: 고속도로 23.4 m, 완충 10 m, 유지보수 도로 4 m, 복선 고속철도 14 m. 전체 약 {tot:.0f} m">'
            + "".join(out) + "</svg>"), tot


def build(version, date):
    lot = pd.read_csv(DATA / "lot_register.csv")
    sr = pd.read_csv(DATA / "station_register.csv")
    fc = pd.read_csv(DATA / "facility_register.csv")
    tt = json.loads((DATA / "timetable_summary.json").read_text(encoding="utf-8"))
    sm = json.loads((DATA / "model_summary.json").read_text(encoding="utf-8"))
    sc = sm["scenarios"][str(sm["scenario"])]
    A = {}
    for ax, g in lot.groupby("axis"):
        A[ax] = dict(L=g.length_km.sum(), rail=g.base_rail_eok.sum() / 1e4, road=g.base_road_eok.sum() / 1e4, tn=g.tunnel_km.sum(), br=g.bridge_km.sum(), lots=len(g),
                     rail_u=g.base_rail_eok.sum() / g.length_km.sum(), road_u=g.base_road_eok.sum() / g.length_km.sum(),
                     stn=" · ".join(n[:-1] for n in sr[sr.axis == ax].name), n_stn=int((sr.axis == ax).sum()),
                     ss=int(((fc.axis == ax) & (fc.kind == "변전소")).sum()), mo=int(((fc.axis == ax) & (fc.kind == "관리소")).sum()))
    W, E = A["서부"], A["동부"]
    xf = DATA / "expressway_sections.csv"                       # 03e: 역 근처 분리 선형(v0.3.26)
    XS = pd.read_csv(xf).fillna("") if xf.exists() else None
    XT = json.loads((DATA / "expressway_summary.json").read_text(encoding="utf-8")) if xf.exists() else None
    alt = pd.read_csv(DATA / "alignment_alternatives.csv")
    k1 = alt[(alt.axis == "서부") & (alt.decision == "채택") & alt.rep.astype(bool)].iloc[0]
    k3 = alt[(alt.axis == "동부") & (alt.decision == "채택") & alt.rep.astype(bool)].iloc[0]
    share_dc = k1.cost_civil_f_tn - k1.cost_civil_h_tn          # 같은 선형을 화물 기울기(12.5‰)로 놓을 때 느는 노반·궤도 공사비
    sep_cost = W["rail"] * 1.2                                   # 일반철도를 따로 한 줄 더 놓을 때(같은 연장·단가, 예비비 20%)
    Lmax = max(W["L"], E["L"])
    cs = pd.read_csv(DATA / "corridor_sections.csv")
    for ax, d in (("서부", W), ("동부", E)):
        g = cs[cs.axis == ax]
        d["old"] = float(g[g.kind == "기존 철도 자리"].length_km.sum())      # 시가지: 기존 선로 자리에 다시 짓는 구간(도로는 따로 우회)
        d["rd"] = float(g[g.kind == "도로 회랑"].length_km.sum())            # 기존 고속도로 옆에 붙이는 구간
        d["side"] = d["L"] - d["old"]
    xsvg, xtot = xsec_svg()

    def lane(mode, km, ref=None):
        if km is None:
            return f'<div>{mode}</div><div class="bar"><i class="none" style="width:{ref / Lmax * 100:.1f}%"></i></div><div class="v">기존선</div>'
        return f'<div>{mode}</div><div class="bar"><i style="width:{km / Lmax * 100:.1f}%;background:{COL[mode]}"></i></div><div class="v">{km:,.1f} km</div>'
    xrow_len = xsec_tbl = ""
    xlimit = "<li><b>고속도로 선형이 없습니다.</b> 철도 선형의 길이를 그대로 빌렸습니다. 도로 선형을 따로 만들면 연장과 사업비가 달라집니다.</li>"
    if XS is not None:
        xw, xe = XT["axes"]["서부"], XT["axes"]["동부"]
        xrow_len = (f"<tr><th>도로 선형의 연장</th><td>{W['L'] + xw['diff_km']:,.1f} km<small>철도보다 {xw['diff_km']:+,.1f} km</small></td><td>{E['L'] + xe['diff_km']:,.1f} km<small>철도보다 {xe['diff_km']:+,.1f} km</small></td></tr>"
                    f"<tr><th>철도와 나란한 구간</th><td>{xw['parallel_km']:,.1f} km</td><td>{xe['parallel_km']:,.1f} km</td></tr>"
                    f"<tr><th>역 근처 분리 구간</th><td>{xw['split_n']}곳 · 도로 {xw['split_road_km']:,.1f} km</td><td>{xe['split_n']}곳 · 도로 {xe['split_road_km']:,.1f} km</td></tr>")
        xr = "".join(f'<tr><td>{r.axis}</td><td><b>{r.stations}</b></td><td class="n">{r.rail_km_from:,.1f}–{r.rail_km_to:,.1f}</td><td class="n">{r.rail_km:,.1f}</td><td class="n">{r.road_km:,.1f}</td><td class="n">{r.diff_km:+,.1f}</td>'
                     f'<td class="n">{r.sep_max_km:,.1f}</td><td class="n">{r.ic_link_km}</td><td>{("도로는 " + r.end_at + "으로 갑니다") if r.end_at else ""}</td></tr>' for r in XS.itertuples())
        dc = (xw["diff_cost_eok"] + xe["diff_cost_eok"]) / 1e4
        xsec_tbl = f"""<h3>역 근처 분리 구간</h3>
<p>철도는 역이 있는 도시에서 기존 선로 자리를 따라 시가지 안으로 들어갑니다. 고속도로는 그 앞에서 갈라져 시가지 밖을 돌고, 역을 지난 뒤 다시 철도 옆으로 돌아옵니다. 역마다 나들목을 하나씩 뒀습니다.</p>
<div class="tw"><table><thead><tr><th>축</th><th>역</th><th class="n">철도 위치(km)</th><th class="n">철도(km)</th><th class="n">도로(km)</th><th class="n">차이(km)</th><th class="n">철도에서 가장 멀리(km)</th><th class="n">나들목–역(km)</th><th>비고</th></tr></thead><tbody>{xr}</tbody></table></div>
<ul>
<li><b>분리 구간을 잡는 법.</b> 역에서 앞뒤로 선로가 시가지(시가지 다각형과 그 둘레 {XT['town_margin_m']:,.0f} m)와 역 둘레 {XT['stn_r_m']:,.0f} m를 벗어나는 곳까지 가고, 거기에 접속 길이 {XT['lead_m'] / 1000:g} km를 더했습니다.</li>
<li><b>도로 선형.</b> 구간의 양 끝을 시가지와 수면을 피하는 최소비용 경로로 잇고 곡선반경 {XT['r_road_m']:,.0f} m(설계속도 120 km/h의 최소값)를 맞췄습니다. 분리 구간의 도로가 시가지 다각형을 지나는 길이는 {XS.road_in_town_km.sum():,.1f} km입니다(같은 구간의 철도는 {XS.rail_in_town_km.sum():,.1f} km).</li>
<li><b>평양.</b> 시가지가 넓어 도로가 서쪽으로 크게 돕니다(철도 {XS[XS.stations == '평양역'].rail_km.iloc[0]:g} km 구간에 도로 {XS[XS.stations == '평양역'].road_km.iloc[0]:g} km). 서부축 차이의 대부분이 여기서 나옵니다.</li>
<li><b>나들목–역 거리</b>는 곧은 거리입니다. 연결도로는 그리지 않았습니다.</li>
<li><b>사업비는 바꾸지 않았습니다.</b> 기본 사업비의 고속도로 금액은 여전히 철도와 같은 연장으로 셈한 값입니다. 도로 선형의 연장 차이({xw['diff_km'] + xe['diff_km']:+,.1f} km)를 공구 도로 단가로 곱하면 약 {dc:+,.2f}조 원(예비비 포함)입니다.</li>
</ul>
<p><a href="map.html">지도</a>에서 회색 선이 분리 구간이고 흰 점이 나들목입니다. 자료: <a href="downloads/expressway_sections.csv">expressway_sections.csv</a> · <a href="downloads/expressway.geojson">expressway.geojson</a></p>
"""
        xlimit = (f"<li><b>고속도로 선형은 역 근처만 따로 그렸습니다.</b> 나머지 구간은 철도 선형을 그대로 빌렸습니다. 도로의 종단, 터널·교량, 나들목 형식, 기존 도로와의 접속은 다루지 않았습니다. "
                  f"사업비도 철도와 같은 연장으로 셈한 값 그대로입니다(차이 약 {dc:+,.2f}조 원은 반영하지 않음).</li>"
                  f"<li><b>역이 없는 읍·시가지.</b> 철도가 기존 선로 자리를 따라 지나는 곳 가운데 역이 없는 시가지에서는 도로도 철도 옆에 그대로 뒀습니다. 나란한 구간이 시가지 다각형을 지나는 길이는 서부 {xw['parallel_in_town_km']:,.1f} km, 동부 {xe['parallel_in_town_km']:,.1f} km입니다. 이런 곳에서 도로를 돌릴지는 정하지 않았습니다.</li>")
    lanes = ('<div class="ax">서부축 · 군사분계선–신의주</div>' + lane("고속철도", W["L"]) + lane("일반철도", None, W["L"]) + lane("고속도로", W["L"])
             + '<div class="ax">동부축 · 군사분계선–두만강 국경</div>' + lane("고속철도", E["L"]) + lane("일반철도", None, E["L"]) + lane("고속도로", E["L"]))
    body = f"""
<h1>철로 구성: 고속철도·일반철도·고속도로</h1>
<p class="lead">두 축 모두 <b>회랑 하나에 복선 고속철도와 왕복 4차로 고속도로를 나란히</b> 놓습니다. 일반철도는 지금 있는 선로가 맡으므로 새로 놓지 않습니다.
북측 신설은 고속철도 {W['L'] + E['L']:,.1f} km(서부 {W['L']:,.1f} · 동부 {E['L']:,.1f}), 고속도로 {W['L'] + E['L']:,.1f} km입니다.</p>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#sum">한눈에</a><a href="#layout">회랑 배치</a><a href="#hsr">고속철도</a><a href="#conv">일반철도</a><a href="#road">고속도로</a><a href="#limit">한계와 남은 일</a></nav>

<h2 id="sum">한눈에</h2>
<div class="lane" role="img" aria-label="축별 구성: 서부축 고속철도와 고속도로 각 {W['L']:,.1f} km, 동부축 고속철도와 고속도로 각 {E['L']:,.1f} km. 일반철도는 두 축 모두 기존선">{lanes}</div>
<div class="tw"><table class="cmx"><thead><tr><th>축</th><th>고속철도(신설)</th><th>일반철도</th><th>고속도로(신설)</th></tr></thead><tbody>
<tr><td><b>서부축</b><small>군사분계선–신의주</small></td>
<td><b>{W['L']:,.1f} km</b><small>경의고속철도 · 여객전용 복선 · 최고 350 km/h · {W['rail']:,.2f}조 원</small></td>
<td class="no">새로 놓지 않음<small>기존 평부선·평의선이 화물·일반열차를 맡습니다. 개량은 이 계획 범위 밖입니다</small></td>
<td><b>{W['L']:,.1f} km</b><small>왕복 4차로 · 철도와 나란히 · {W['road']:,.2f}조 원</small></td></tr>
<tr><td><b>동부축</b><small>군사분계선–두만강 국경</small></td>
<td><b>{E['L']:,.1f} km</b><small>동해선 축 · 여객전용 복선 · 최고 260 km/h(준고속) · {E['rail']:,.2f}조 원</small></td>
<td class="no">새로 놓지 않음<small>기존 금강산청년선·강원선·평라선·함북선이 화물·일반열차를 맡습니다</small></td>
<td><b>{E['L']:,.1f} km</b><small>왕복 4차로 · 철도와 나란히 · {E['road']:,.2f}조 원</small></td></tr>
<tr><td><b>합계</b></td><td><b>{W['L'] + E['L']:,.1f} km</b><small>{W['rail'] + E['rail']:,.2f}조 원</small></td><td class="no">신설 0 km</td>
<td><b>{W['L'] + E['L']:,.1f} km</b><small>{W['road'] + E['road']:,.2f}조 원</small></td></tr>
</tbody></table></div>
<p class="meta">금액은 예비비를 붙이기 전 값입니다. 철도 {sc['rail']:,.2f} + 고속도로 {sc['road']:,.2f} + 전력·통신·가설·물류 {sc['other']:,.2f} + 국제연결 {sc['intl']:,.2f} + 예비비 {sc['contingency']:,.2f} = {sc['total']:,.2f}조 원.
남측 구간(광명–도라산, 제진–군사분계선)은 기존선을 쓰므로 여기에 없습니다. 동부축은 최고 260 km/h라 남한 분류로는 준고속철도에 해당하지만, 새로 놓는 복선은 모두 고속철도 쪽에 적었습니다(v0.3.17).</p>

<h2 id="layout">회랑 배치: 고속도로와 복선 고속철도를 나란히</h2>
<p class="sec-lead">한 회랑 안에 고속도로와 복선 고속철도를 붙여 놓는 표준 단면입니다. 용지 폭은 평지에서 약 {xtot:.0f} m입니다. 치수는 모두 개념 단계의 가정입니다.</p>
{xsvg}
<div class="tw"><table><thead><tr><th>구성</th><th class="n">폭</th><th>내용(가정)</th></tr></thead><tbody>
<tr><td>고속도로</td><td class="n">23.4 m</td><td>차로 3.6 m × 4, 중앙분리대 3.0 m, 바깥 갓길 3.0 m × 2</td></tr>
<tr><td>완충 녹지·방호 둑</td><td class="n">10.0 m</td><td>도로를 벗어난 차량이 선로에 들어가지 못하게 흙둑과 방호울타리를 둡니다. 그 아래에 전력·통신 통합관로를 묻습니다</td></tr>
<tr><td>유지보수 도로</td><td class="n">4.0 m</td><td>선로 옆 관리용 도로. 공사 중에는 가설도로로 씁니다. 변전소·관리소 진입로를 겸합니다</td></tr>
<tr><td>복선 고속철도 노반</td><td class="n">14.0 m</td><td>궤도 중심 간격 5.0 m, 표준궤, 전차선주 양쪽. 두 축에 같은 폭을 씁니다</td></tr>
<tr><td>비탈·배수·방음</td><td class="n">3.0 m × 2</td><td>바깥쪽 배수로와 울타리. 땅깎기·흙쌓기가 깊으면 비탈만큼 더 넓어집니다</td></tr>
</tbody></table></div>
<div class="tw"><table><thead><tr><th>구간</th><th class="n">서부축</th><th class="n">동부축</th><th>배치</th></tr></thead><tbody>
<tr><td><b>나란히 놓는 구간</b></td><td class="n">{W['side']:,.1f} km</td><td class="n">{E['side']:,.1f} km</td><td>위 표준 단면. 도로는 한 공구 안에서 철도의 같은 쪽에 둡니다(엇갈려 넘는 구조물을 줄임)</td></tr>
<tr><td>그중 기존 고속도로 옆</td><td class="n">{W['rd']:,.1f} km</td><td class="n">{E['rd']:,.1f} km</td><td>v0.3.19부터 없습니다. 순안–신안주도 기존 철도 자리를 따릅니다</td></tr>
<tr><td>기존 철도 자리</td><td class="n">{W['old']:,.1f} km</td><td class="n">{E['old']:,.1f} km</td><td>철도는 기존 선로 자리를 넓혀 다시 짓습니다. 고속도로는 역 근처에서만 시가지 밖으로 돌리고(v0.3.26, <a href="#road">고속도로</a>) 나머지는 철도 옆에 둡니다</td></tr>
<tr><td>교량 후보</td><td class="n">{W['br']:,.1f} km</td><td class="n">{E['br']:,.1f} km</td><td>도로교와 철도교를 따로 세워 나란히 놓습니다. 고속철도는 처짐·진동 기준이 달라 상부를 함께 쓰지 않습니다</td></tr>
<tr><td>터널 후보</td><td class="n">{W['tn']:,.1f} km</td><td class="n">{E['tn']:,.1f} km</td><td>철도 복선 터널 1개와 도로 터널 2개를 따로 뚫습니다. 피난 연결통로는 함께 씁니다</td></tr>
</tbody></table></div>
<p class="meta">나란히 놓으면 용지·가설도로·배수·통합관로·유지보수 진입로를 함께 쓸 수 있고, 고속도로 노반을 먼저 닦아 철도 공사의 운반로로 쓸 수 있습니다.
대신 도로가 철도의 큰 곡선을 따라가므로 도로만 놓을 때보다 흙일이 늘 수 있습니다. 교량·터널 길이는 철도 기준 값이며 도로 구조물은 따로 계산하지 않았습니다.</p>

<h2 id="hsr" style="color:{COL['고속철도']}">고속철도</h2>
<h3>서부축: 경의고속철도</h3>
<p class="sec-lead">군사분계선에서 개성·평양을 거쳐 신의주까지 갑니다. 여객열차만 다닙니다. <a href="lines.html#west">노선 상세</a></p>
<div class="tw"><table class="spec"><tbody>
<tr><th>구간·연장</th><td>군사분계선–신의주 {W['L']:,.1f} km, 공구 {W['lots']}개</td></tr>
<tr><th>선로</th><td>복선, 표준궤 1,435 mm, 교류 25 kV 전철</td></tr>
<tr><th>쓰임</th><td>여객전용(v0.3.18). 화물·일반열차는 기존선</td></tr>
<tr><th>최고속도</th><td>350 km/h</td></tr>
<tr><th>최소 곡선반경</th><td>신설 구간 6,100 m. 시가지의 기존 철도 자리 {W['old']:,.1f} km는 기존 곡선을 따라 속도를 줄입니다</td></tr>
<tr><th>최대 기울기</th><td>35‰(여객전용)</td></tr>
<tr><th>역</th><td>{W['n_stn']}곳: {W['stn']}</td></tr>
<tr><th>소요시간</th><td>모든 역 정차 {tt['서부']['allstop_min']:,.0f}분, 정차 없이 {tt['서부']['nonstop_min']:,.0f}분</td></tr>
<tr><th>터널·교량 후보</th><td>터널 {W['tn']:,.1f} km · 교량 {W['br']:,.1f} km(연장의 {(W['tn'] + W['br']) / W['L']:.0%})</td></tr>
<tr><th>전력·유지보수</th><td>변전소 {W['ss']}곳 · 관리소 {W['mo']}곳</td></tr>
<tr><th>철도 사업비</th><td>{W['rail']:,.2f}조 원(예비비 전, km당 {W['rail_u']:,.0f}억 원)</td></tr>
<tr><th>연결</th><td>남쪽은 기존 경의선·경부고속선(광명–도라산), 북쪽은 신의주에서 중국 단둥</td></tr>
</tbody></table></div>

<h3>동부축: 동해선 축</h3>
<p class="sec-lead">군사분계선에서 원산·청진을 거쳐 두만강 국경까지 갑니다. 최고 260 km/h(KTX-이음)이고 여객열차만 다닙니다. <a href="lines.html#east">노선 상세</a></p>
<div class="tw"><table class="spec"><tbody>
<tr><th>구간·연장</th><td>군사분계선–두만강 국경 {E['L']:,.1f} km, 공구 {E['lots']}개</td></tr>
<tr><th>선로</th><td>복선, 표준궤 1,435 mm, 교류 25 kV 전철</td></tr>
<tr><th>쓰임</th><td>여객전용(v0.3.18). 화물·일반열차는 기존선</td></tr>
<tr><th>최고속도</th><td>260 km/h(KTX-이음의 최고속도, v0.3.15). 가장 급한 곡선(반경 2,900 m)에서는 약 253 km/h로 줄입니다</td></tr>
<tr><th>최소 곡선반경</th><td>신설 구간 2,900 m. 시가지의 기존 철도 자리 {E['old']:,.1f} km는 기존 곡선을 따릅니다</td></tr>
<tr><th>최대 기울기</th><td>35‰(여객전용)</td></tr>
<tr><th>역</th><td>{E['n_stn']}곳: {E['stn']}</td></tr>
<tr><th>소요시간</th><td>모든 역 정차 {tt['동부']['allstop_min']:,.0f}분, 정차 없이 {tt['동부']['nonstop_min']:,.0f}분</td></tr>
<tr><th>터널·교량 후보</th><td>터널 {E['tn']:,.1f} km · 교량 {E['br']:,.1f} km(연장의 {(E['tn'] + E['br']) / E['L']:.0%})</td></tr>
<tr><th>전력·유지보수</th><td>변전소 {E['ss']}곳 · 관리소 {E['mo']}곳</td></tr>
<tr><th>철도 사업비</th><td>{E['rail']:,.2f}조 원(예비비 전, km당 {E['rail_u']:,.0f}억 원)</td></tr>
<tr><th>연결</th><td>남쪽은 공사 중인 동해북부선(강릉–제진, 단선), 북쪽은 두만강에서 러시아 하산(궤간 1,520 mm와 접속)</td></tr>
</tbody></table></div>
<h2 id="conv" style="color:{COL['일반철도']}">일반철도: 기존선</h2>
<p class="sec-lead">일반철도는 새로 놓지 않습니다. 북측에는 이미 일반철도망이 있으므로(서부 평부선·평의선, 동부 금강산청년선·강원선·평라선·함북선), 새로 놓는 복선은 고속철도로 하고 화물열차와 일반열차는 기존선이 맡습니다(v0.3.18).
기존선의 상태 조사와 개량은 이 계획의 범위와 사업비에 들어 있지 않습니다.</p>
<h3 id="share">화물열차를 어디에 실을 것인가</h3>
<p><b>화물열차는 기존선이 맡습니다(v0.3.18).</b> 북측에 쓰는 철로가 이미 있으므로 새로 놓는 선로는 전부 여객전용 고속철도로 합니다. v0.3.14~17에서는 경의고속철도를 밤에 화물열차와 함께 쓰기로 했었습니다.</p>
<div class="tw"><table><thead><tr><th>방법</th><th>기울기</th><th class="n">경의 터널·교량 후보</th><th class="n">동해선 터널·교량 후보</th><th class="n">노반·궤도 공사비</th></tr></thead><tbody>
<tr><td><b>여객전용, 화물은 기존선</b>(채택)</td><td>35‰</td><td class="n">{k1.tunnel_km_h:,.1f} · {k1.bridge_km_h:,.1f} km</td><td class="n">{k3.tunnel_km_h:,.1f} · {k3.bridge_km_h:,.1f} km</td><td class="n">{k1.cost_civil_h_tn + k3.cost_civil_h_tn:,.2f}조 원</td></tr>
<tr><td>화물과 함께 쓰기(종전)</td><td>12.5‰</td><td class="n">{k1.tunnel_km_f:,.1f} · {k1.bridge_km_f:,.1f} km</td><td class="n">{k3.tunnel_km_f:,.1f} · {k3.bridge_km_f:,.1f} km</td><td class="n">{k1.cost_civil_f_tn + k3.cost_civil_f_tn:,.2f}조 원</td></tr>
</tbody></table></div>
<div class="gap"><b>이 결정이 기대는 것.</b> 기존선이 화물을 실어 나를 수 있어야 합니다. 2018년 남북 철도 공동조사 결과보고서는 경의선·동해선 북측 구간의 운행 속도를 시속 30~50 km로 적었습니다(<a href="overview.html#premise">근거</a>).
기존선 개량비는 이 계획의 사업비에 없습니다. 기본 사업비는 km당 단가 방식이라 기울기를 바꿔도 달라지지 않고, 위 표의 노반·궤도 공사비(대안 비교용)만 줄어듭니다.</div>

<h2 id="road" style="color:{COL['고속도로']}">고속도로</h2>
<p class="sec-lead">두 축 모두에 있습니다. <b>역 근처에서만 철도와 떨어뜨려 따로 그렸고</b>(v0.3.26), 나머지 구간은 철도와 <a href="#layout">나란히</a> 지납니다.</p>
<div class="tw"><table class="spec"><thead><tr><th></th><th>서부축</th><th>동부축</th></tr></thead><tbody>
<tr><th>구간</th><td>군사분계선–개성–평양–신의주</td><td>군사분계선–원산–청진–두만강 국경</td></tr>
<tr><th>연장(사업비 기준)</th><td>{W['L']:,.1f} km</td><td>{E['L']:,.1f} km</td></tr>{xrow_len}
<tr><th>차로</th><td colspan="2">왕복 4차로 기본</td></tr>
<tr><th>사업비</th><td>{W['road']:,.2f}조 원(km당 {W['road_u']:,.0f}억 원)</td><td>{E['road']:,.2f}조 원(km당 {E['road_u']:,.0f}억 원)</td></tr>
<tr><th>남측 연결</th><td>서울–문산 고속도로(운영), 문산–도라산 고속도로(착공 미확인)</td><td>동해고속도로 속초–고성(건설계획 반영, 예비타당성조사 전)</td></tr>
<tr><th>국경</th><td>신압록강대교 접속 6.2 km는 국제연결 비용에 따로 있음</td><td>국경 도로 연결은 계획에 없음</td></tr>
</tbody></table></div>
{xsec_tbl}<p class="meta">나들목 형식, 분기점, 휴게소, 도로 터널·교량은 정하지 않았습니다. 도로는 철도보다 급한 기울기와 작은 곡선을 쓸 수 있어 실제 선형과 구조물 비율은 철도와 다릅니다.</p>

<h2 id="limit">한계와 남은 일</h2>
<ul class="caveat">
<li><b>두 고속철도의 단가가 같은 표에서 나옵니다.</b> 둘 다 '복선전철' 지형별 단가를 썼습니다. 고속선의 궤도·신호·전차선 규격 차이는 금액에 들어 있지 않습니다.</li>
{xlimit}
<li><b>동부축 속도는 차량 기준입니다.</b> 부산–강릉을 달리는 KTX-이음의 최고속도 260 km/h를 썼습니다. 곡선은 250 km/h급(반경 2,900 m)이라 일부 곡선에서 속도를 조금 줄입니다.</li>
<li><b>회랑 배치의 치수는 가정입니다.</b> 고속도로 23.4 m, 고속철도 노반 14.0 m, 완충 10 m는 남한의 일반적인 값을 빌린 것이며 설계기준과 하나씩 대조하지 않았습니다. 도로를 철도의 어느 쪽에 둘지, 나들목과 역이 만나는 곳의 배치는 정하지 않았습니다.</li>
<li><b>기존 일반철도의 상태를 모릅니다.</b> 화물열차와 일반열차를 기존선이 맡는다고 했지만 궤도·교량 상태와 개량비는 조사하지 않았고 사업비에도 없습니다. 2018년 남북 철도 공동조사 결과보고서는 경의선·동해선 북측 구간의 운행 속도를 시속 30~50 km로 적었습니다(<a href="overview.html#premise">근거</a>). 화물 수송을 기존선에 맡기려면 개량이 필요할 가능성이 큽니다.</li>
</ul>
<p class="meta">개념계획 {version} · {date}. 수치는 <a href="lots.html">공구</a> 합계에서 계산했습니다.</p>
"""
    return body, f"<style>{CSS}</style>"
