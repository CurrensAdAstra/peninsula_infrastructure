"""변전소·구분소·관리소 배치 페이지(facilities.html). 입력: data/facility_register.csv(03d), data/lot_register.csv"""
from __future__ import annotations

import html as H
import importlib

import numpy as np
import pandas as pd

from common import DATA
import lots_page

m03d = importlib.import_module("03d_facilities")
AXIS_COLOR = {"서부": "#5b3fd1", "동부": "#008f75"}
AXID = {"서부": "west", "동부": "east"}
# 종류는 모양으로 구분하고 색은 보조로 쓴다
MARK = {"변전소": ("#b4451f", "네모"), "구분소": ("#1f5fa8", "마름모"), "보조구분소": ("#6b7480", "짧은 눈금"), "관리소": ("#191919", "세모")}
ROW_KM = 330.0

CSS = """
.fc-leg{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13.5px;margin:6px 0 2px;align-items:center}
.fc-leg svg{vertical-align:-3px;margin-right:5px}
.fc-strip{border:1px solid var(--line);border-radius:10px;padding:8px 10px 2px;margin:10px 0;overflow-x:auto}
.fc-strip svg{display:block;min-width:900px;width:100%;height:auto}
.fc-strip text{font-family:inherit}
table.spec td:first-child{font-weight:700;color:var(--head);white-space:nowrap}
table.fc td,table.fc th{white-space:nowrap}
table.fc td.w{white-space:normal;min-width:150px}
.note{color:var(--ink2);font-size:13.5px}
.flag{color:#a33a2b;font-weight:700}
"""


def _mark(kind, x, y, s=1.0):
    c = MARK[kind][0]
    if kind == "변전소":
        return f'<rect x="{x - 5 * s:.1f}" y="{y - 5 * s:.1f}" width="{10 * s:.1f}" height="{10 * s:.1f}" fill="{c}" stroke="#fff" stroke-width="1.2"/>'
    if kind == "구분소":
        return f'<path d="M{x:.1f},{y - 6 * s:.1f}L{x + 5 * s:.1f},{y:.1f}L{x:.1f},{y + 6 * s:.1f}L{x - 5 * s:.1f},{y:.1f}Z" fill="{c}" stroke="#fff" stroke-width="1.2"/>'
    if kind == "보조구분소":
        return f'<path d="M{x:.1f},{y - 5 * s:.1f}V{y + 5 * s:.1f}" stroke="{c}" stroke-width="2"/>'
    return f'<path d="M{x:.1f},{y - 6 * s:.1f}L{x + 6 * s:.1f},{y + 5 * s:.1f}L{x - 6 * s:.1f},{y + 5 * s:.1f}Z" fill="#fff" stroke="{c}" stroke-width="1.8"/>'


def _strip(axis, g, reg):
    """위치(km)를 가로축으로 한 배치 띠 그림. 330 km마다 줄을 바꾼다."""
    col = AXIS_COLOR[axis]
    L = float(reg[reg.axis == axis].km_to.max())
    st = m03d.stations(reg[reg.axis == axis])
    W, X0, X1, RH = 1040, 34, 1010, 132
    rows = int(np.ceil(L / ROW_KM))
    out = [f'<svg viewBox="0 0 {W} {RH * rows}" role="img" aria-label="{axis} 축 변전소·구분소·관리소 배치도(위치 km 기준)">']
    for r in range(rows):
        a, b = r * ROW_KM, min((r + 1) * ROW_KM, L)
        x = lambda km: X0 + (km - a) / ROW_KM * (X1 - X0)
        y0 = r * RH
        yt, yp, ym = y0 + 62, y0 + 40, y0 + 86          # 선로, 전력 설비, 관리소
        out.append(f'<text x="2" y="{yp + 4}" font-size="11" fill="#5f6b76">전력</text><text x="2" y="{ym + 4}" font-size="11" fill="#5f6b76">관리</text>')
        out.append(f'<path d="M{x(a):.1f},{yt}H{x(b):.1f}" stroke="{col}" stroke-width="4" stroke-linecap="round"/>')
        k = int(np.ceil(a / 50) * 50)
        while k <= b:
            out.append(f'<path d="M{x(k):.1f},{yt + 40}v5" stroke="#9aa5b1"/><text x="{x(k):.1f}" y="{yt + 57}" font-size="11" fill="#5f6b76" text-anchor="middle">{k} km</text>')
            k += 50
        # 급전 구간(변전소가 맡는 범위): 구분소 사이를 번갈아 칠한다
        sp = sorted(g[g.kind == "구분소"].km)
        for i, (s0, s1) in enumerate(zip(sp, sp[1:])):
            lo, hi = max(s0, a), min(s1, b)
            if hi > lo:
                out.append(f'<rect x="{x(lo):.1f}" y="{yp - 11}" width="{x(hi) - x(lo):.1f}" height="22" fill="{"#f3ece6" if i % 2 else "#f8f3ee"}"/>')
        for nm, km in st:
            if a - 0.01 <= km <= b + 0.01:
                out.append(f'<circle cx="{x(km):.1f}" cy="{yt}" r="6" fill="#fff" stroke="{col}" stroke-width="2.5"/>'
                           f'<text x="{x(km):.1f}" y="{y0 + 16}" font-size="13" font-weight="700" text-anchor="middle" fill="#191919">{H.escape(nm)}</text>'
                           f'<path d="M{x(km):.1f},{y0 + 20}V{yt - 7}" stroke="#c5ccd3" stroke-dasharray="2 3"/>')
        for q in g[(g.km >= a - 0.01) & (g.km <= b + 0.01)].itertuples():
            yy = ym if q.kind == "관리소" else yp
            tip = f"{q.facility_id} {q.name if q.kind in ('변전소', '관리소') else q.kind} · {q.km:,.1f} km · {q.lot_id}"
            out.append(f"<g><title>{H.escape(tip)}</title>{_mark(q.kind, x(q.km), yy)}</g>")
        for q in g[(g.kind == "변전소") & (g.km >= a - 0.01) & (g.km <= b + 0.01)].itertuples():
            out.append(f'<text x="{x(q.km):.1f}" y="{yp - 15}" font-size="10" text-anchor="middle" fill="{MARK["변전소"][0]}">{q.facility_id.split("-")[1]}</text>')
    out.append("</svg>")
    return "".join(out)


def _table(g, feed=None):
    head = ("<tr><th>ID</th><th>이름</th><th class='n'>위치(km)</th><th>공구</th><th>자리</th><th class='n'>위도·경도</th><th class='n'>UTM 52N X, Y(m)</th>"
            "<th class='n'>지반고(m)</th><th class='n'>깎기(+)·쌓기(−)(m)</th><th>지형</th>" + ("<th class='n'>맡는 구간(km)</th>" if feed else "") + "<th>비고</th></tr>")
    body = ""
    for r in g.itertuples():
        note = "" if not isinstance(r.note, str) else r.note
        flag = "<span class='flag'>재검토</span> " if "구조물" in note else ""
        body += (f"<tr><td>{r.facility_id}</td><td>{H.escape(r.name)}</td><td class='n'>{r.km:,.1f}</td><td><a href='lot-{r.lot_id}.html'>{r.lot_id}</a> {H.escape(r.lot_name)}</td>"
                 f"<td>{r.site}</td><td class='n'>{r.lat:.5f}°N {r.lon:.5f}°E</td><td class='n'>{r.utm52n_x:,.0f}, {r.utm52n_y:,.0f}</td>"
                 f"<td class='n'>{r.ground_m:,.0f}</td><td class='n'>{r.cut_fill_m:+.1f}</td><td>{r.terrain}</td>"
                 + (f"<td class='n'>{feed[r.facility_id]}</td>" if feed else "") + f"<td class='w'>{flag}{H.escape(note)}</td></tr>")
    return f"<div class='tw'><table class='fc'><thead>{head}</thead><tbody>{body}</tbody></table></div>"


def build(version, date):
    d = pd.read_csv(DATA / "facility_register.csv")
    reg = pd.read_csv(DATA / "lot_register.csv").fillna("")
    n = d.kind.value_counts()
    leg = "".join(f'<span><svg width="16" height="16">{_mark(k, 8, 8)}</svg>{k}</span>' for k in MARK)
    leg += '<span><svg width="16" height="16"><circle cx="8" cy="8" r="5" fill="#fff" stroke="#191919" stroke-width="2"/></svg>역</span>'
    leg += '<span><svg width="22" height="16"><rect x="1" y="3" width="20" height="10" fill="#f3ece6" stroke="#dccfc3"/></svg>변전소 하나가 맡는 급전 구간</span>'
    secs, cnt_rows = "", ""
    for axis, (code, line) in m03d.LINE.items():
        g = d[d.axis == axis].sort_values("km")
        col = AXIS_COLOR[axis]
        ss, sp, mo = g[g.kind == "변전소"], sorted(g[g.kind == "구분소"].km), g[g.kind == "관리소"]
        L = float(reg[reg.axis == axis].km_to.max())
        feed = {r.facility_id: f"{max(s for s in sp if s <= r.km):,.1f}–{min(s for s in sp if s >= r.km):,.1f}" for r in ss.itertuples()}
        gap_ss, gap_mo = np.diff(ss.km.values), np.diff(np.r_[0.0, mo.km.values])
        over = int((gap_ss > m03d.SS_MAX_KM + 0.05).sum())
        bad = g[g.note.fillna("").str.contains("구조물")]
        cnt_rows += (f"<tr><td>{line}</td><td class='n'>{L:,.1f}</td><td class='n'>{len(ss)}</td><td class='n'>{len(sp)}</td><td class='n'>{int((g.kind == '보조구분소').sum())}</td>"
                     f"<td class='n'>{len(mo)}</td><td class='n'>{gap_ss.min():,.1f}~{gap_ss.max():,.1f}</td><td class='n'>{gap_mo.max():,.1f}</td></tr>")
        others = g[g.kind.isin(["구분소", "보조구분소"])]
        secs += f"""
<section id="{AXID[axis]}">
<h2 style="color:{col}">{line}</h2>
<p class="sec-lead">변전소 {len(ss)}곳, 구분소 {len(sp)}곳, 보조구분소 {int((g.kind == '보조구분소').sum())}곳, 관리소 {len(mo)}곳입니다.
변전소 사이는 {gap_ss.min():,.1f}~{gap_ss.max():,.1f} km{f"이고 {over}곳이 기준 {m03d.SS_MAX_KM:g} km를 넘습니다" if over else "입니다"}.
관리소는 역 {int((mo.site == '역 구내').sum())}곳과 역 사이 {int((mo.site != '역 구내').sum())}곳에 있습니다.</p>
<div class="fc-leg">{leg}</div>
<div class="fc-strip">{_strip(axis, g, reg)}</div>
<p class="note">가로축은 군사분계선에서 잰 거리입니다. 표식에 마우스를 올리면 ID와 위치가 나옵니다.</p>
<h3>변전소 {len(ss)}곳</h3>
{_table(ss, feed)}
<h3>관리소 {len(mo)}곳</h3>
{_table(mo)}
{f'<p class="note"><span class="flag">재검토</span> 표시 {len(bad)}곳({", ".join(bad.facility_id)})은 근처에 토공 구간이 없어 터널·교량 후보 구간에 놓였습니다. 설계에서 자리를 다시 잡아야 합니다.</p>' if len(bad) else ''}
<details class="more"><summary>구분소·보조구분소 {len(others)}곳</summary>{_table(others)}</details>
</section>"""
    body = f"""
<section class="hero">
<h1>변전소와 관리소 배치</h1>
<p class="lead">두 노선에 전철 <b>변전소 {n['변전소']}곳</b>과 유지보수 거점인 <b>관리소 {n['관리소']}곳</b>의 자리를 잡았습니다.
변전소 사이를 나누는 구분소 {n['구분소']}곳과 보조구분소 {n['보조구분소']}곳도 함께 놓았습니다.</p>
<div class="badges"><span>{version} · {date}</span><span>간격 규칙으로 잡은 배치 후보</span><span>전력 계통 해석·부지 조사 전</span></div>
<p class="warn">간격 기준으로 자리를 잡은 <b>배치 후보</b>이며 설계가 아닙니다. 변전소 수와 위치는 열차 운행 계획에 따른 전압강하 계산과 수전 선로 조건으로 정해야 하며,
이 계획에서는 계산하지 않았습니다. 간격 기준은 아래 표에 적은 가정입니다.</p>
</section>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#sum">요약</a><a href="#rule">배치 기준</a><a href="#west">경의고속철도</a><a href="#east">동해선 축</a><a href="#limit">한계와 남은 일</a></nav>

<h2 id="sum">요약</h2>
<div class="tw"><table><thead><tr><th>노선</th><th class="n">연장(km)</th><th class="n">변전소</th><th class="n">구분소</th><th class="n">보조구분소</th><th class="n">관리소</th>
<th class="n">변전소 간격(km)</th><th class="n">관리소 최대 간격(km)</th></tr></thead><tbody>{cnt_rows}</tbody></table></div>
<p class="note">목록 파일: <a href="downloads/facility_register.csv">facility_register.csv</a>(ID, 위치, 좌표, 지반고, 자리 구분) ·
<a href="downloads/facilities.geojson">facilities.geojson</a> · <a href="map.html">대화형 지도</a>의 '변전소·관리소' 레이어.</p>

<h2 id="rule">배치 기준</h2>
<div class="tw"><table class="spec"><thead><tr><th>시설</th><th>하는 일</th><th>이 계획의 기준(가정)</th></tr></thead><tbody>
<tr><td>급전 방식</td><td>열차에 전기를 보내는 방식</td><td>교류 단상 25 kV, 단권변압기(AT) 방식. 「철도의 건설기준에 관한 규정」의 표준 급전방식입니다.</td></tr>
<tr><td>변전소(SS)</td><td>전력 계통에서 전기를 받아 전차선에 보냄</td><td>노선을 {m03d.SS_MAX_KM:g} km 이하의 같은 길이 구간으로 나누고 구간 가운데에 하나씩. ±{m03d.STATION_SNAP_KM:g} km 안에 역이 있으면 역 구내.</td></tr>
<tr><td>구분소(SP)</td><td>이웃한 변전소의 급전 구간을 나눔</td><td>이웃한 변전소의 가운데와 노선 양 끝(남측, 중국·러시아 쪽 계통과의 구분).</td></tr>
<tr><td>보조구분소(SSP)</td><td>단권변압기를 두어 전압강하를 줄임</td><td>변전소와 구분소 사이를 {m03d.AT_KM:g} km 이하로 나눈 점.</td></tr>
<tr><td>관리소</td><td>선로·전기·신호의 유지보수 거점</td><td>역마다 하나. 역 사이가 {m03d.DEPOT_MAX_KM:g} km를 넘으면 같은 간격으로 추가. 변전소가 {m03d.SHARE_KM:g} km 안에 있으면 자리를 함께 씀.</td></tr>
<tr><td>자리 고르기</td><td></td><td>기준 위치에서 ±{m03d.SHIFT['보조구분소']:g}~{m03d.SHIFT['변전소']:g} km 안에서, 터널·교량 후보에서 {m03d.CLEAR_KM * 1000:.0f} m 넘게 떨어지고 깎기·쌓기가 얕은 곳. 없으면 범위를 두 배로 넓힘. 호수·저수지·넓은 하천 수면(OSM, 1 ha 이상)에서 {m03d.WATER_CLEAR_M:.0f} m 안에는 두지 않음(v0.3.16).</td></tr>
</tbody></table></div>
<p class="note">변전소 간격 {m03d.SS_MAX_KM:g} km는 국가철도공단 설계지침 KR E-03010의 교류 25 kV 변전소 간격(30~40 km)에서, 보조구분소 {m03d.AT_KM:g} km는 같은 지침의 단권변압기 설치 간격(약 10 km)에서 따왔습니다.
관리소 간격 {m03d.DEPOT_MAX_KM:g} km는 근거 기준을 찾지 못해 둔 가정입니다.</p>

{secs}

<h2 id="limit">한계와 남은 일</h2>
<ul class="caveat">
<li><b>전력 계산을 하지 않았습니다.</b> 변전소 수는 열차 편성·운행 간격·기울기에 따른 부하와 전압강하로 정합니다. 경의고속철도(350 km/h)와 동해선 축(260 km/h)은 부하가 달라 간격도 달라질 수 있습니다.</li>
<li><b>전기를 받아 올 곳이 없습니다.</b> 변전소는 154 kV급 송전선에서 전기를 받는데, 북측 송전망은 이 계획에서 새로 짓는 대상입니다. 수전 선로와 발전은 '전력·통신·가설·물류' 항목의 범위이며 경로를 정하지 않았습니다. 서부축은 황해도 지방에 두기로 한 대규모 태양광 발전단지가 전원 후보입니다(규모 미정).</li>
<li><b>사업비를 따로 잡지 않았습니다.</b> 전철 전력 설비와 유지보수 시설은 기본 사업비의 km당 단가에 들어 있다고 보았고 시설별 금액을 계산하지 않았습니다.</li>
<li><b>부지를 보지 않았습니다.</b> 자리는 선로 중심선 위의 점입니다. 진입 도로, 부지 넓이, 침수, 주변 토지 이용은 확인하지 않았습니다.</li>
<li><b>관리소는 여객역이 아닙니다.</b> 역을 어디에 두느냐는 결정과 별개이며, 열차 교행·대피용 신호장은 운전 계획에서 따로 정합니다. 역 사이 관리소 자리는 신호장 후보로 함께 검토할 수 있습니다.</li>
<li><b>차량기지와 종합관제는 없습니다.</b> 차량기지, 관제센터, 고속도로 관리 시설은 이 배치에 넣지 않았습니다.</li>
</ul>
<h3>출처</h3>
<ul class="dl">
<li><a href="https://www.law.go.kr/행정규칙/철도의건설기준에관한규정" target="_blank" rel="noopener">철도의 건설기준에 관한 규정</a> — 표준 급전방식(교류 25 kV AT), 보조급전구분소</li>
<li><a href="http://cfile222.uf.daum.net/attach/253B843554A3385F28B2E8" target="_blank" rel="noopener">KR E-03010 전차선로 설계일반(한국철도시설공단, 2012)</a> — 변전소 간격, 단권변압기 설치 간격</li>
<li><a href="https://www.codil.or.kr/filebank/moct2014/200804/MOCT938_1.PDF?nserialno=938" target="_blank" rel="noopener">철도전철전력설비시설지침</a> — 변전소 간격은 전차선 최저전압과 사고전류 검출로 정함</li>
</ul>
"""
    return body, f"<style>{CSS}</style>"
