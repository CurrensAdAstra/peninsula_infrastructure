"""터널 후보 정리: data/tunnel_register.csv와 사이트의 tunnels.html.

입력  data/lot_structures.csv(03c), data/adopted_points_100m.csv(03b), data/lot_register.csv
터널 후보는 100 m 측점에서 계획 종단선이 지반고보다 50 m 넘게 낮은 구간이다(03b, v0.3.14에서 25 → 50 m). 공구 경계에서 갈린 후보는 하나로 합친다.
"""
from __future__ import annotations

import html as H

import numpy as np
import pandas as pd

from common import DATA
import lots_page
from lots_page import AX, UNIT

AXIS_COLOR = {"서부": "#5b3fd1", "동부": "#008f75"}
BANDS = [(0, 0.5, "0.5 km 이하"), (0.5, 1, "0.5~1 km"), (1, 3, "1~3 km"), (3, 5, "3~5 km"), (5, 1e9, "5 km 초과")]
# 설계 가정(노선별). 단면적은 국내 사례의 참고값이며 정해진 값이 아니다.
SPEC = {
    "서부": dict(track="복선(상·하행을 한 터널에)", speed="350 km/h", grade="35‰ 이하(여객전용)", radius="6,100 m 이상",
               section="96.7~107 m²", section_src="350 km/h로 설계한 호남고속철도(96.7 m²)와 경부고속철도(107 m²)의 복선 터널",
               spacing="4.8~5.0 m(호남·경부고속철도)"),
    "동부": dict(track="복선(상·하행을 한 터널에)", speed="250 km/h급 곡선(운행 최고 260 km/h, KTX-이음)", grade="35‰ 이하(여객전용)", radius="2,900 m 이상",
               section="63~68 m²", section_src="250 km/h급 중앙선(63.4~66 m²)과 경강선(68.0 m²)의 복선 터널",
               spacing="국내 250 km/h급 사례를 따름(미정)"),
}
SRC = [
    ("철도의 건설기준에 관한 규정(국토교통부고시 제2025-244호)", "https://www.law.go.kr/행정규칙/철도의건설기준에관한규정", "곡선반경, 기울기"),
    ("철도시설의 기술기준(국토교통부고시 제2023-434호)", "https://www.codil.or.kr/filebank/moct2014//202307/MOCT3092_0.PDF?nserialno=3092", "터널 방재: 대피통로, 방재구난지역, 비상통신"),
    ("KDI 예비타당성조사 세부지침 도로·철도부문(2021.5)", "https://pimac.kdi.re.kr/study/study_view.jsp?pub_no=17190&pageNo=2&classcd=F7", "터널 공종 단가(표 Ⅲ-76 NATM 복선)"),
    ("한국철도기술연구원, 고속철도용 터널 미기압파 저감 후드 실용화 기획연구(2015)", "https://www.codil.or.kr/filebank/original/RK/OTKCRK160124/OTKCRK160124.pdf", "터널 단면적: 경부 107, 호남 96.7, 중앙선 63.4~66 m²"),
    ("국토교통연구기획사업 보고서(고속철도 속도 향상)", "https://www.codil.or.kr/filebank/original/RK/OTKCRK220201/OTKCRK220201.pdf", "터널 단면적: 경강선 68.0 m²"),
]

CSS = """
.tn-two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(330px,100%),1fr));gap:16px;margin:12px 0}
.tn-card{border:1px solid var(--line);border-top:5px solid var(--c);border-radius:12px;padding:14px 18px}
.tn-card h3{margin:0 0 6px;color:var(--c);font-size:20px}
.tn-hist{display:grid;grid-template-columns:max-content 1fr max-content;gap:6px 10px;align-items:center;font-size:14px;margin:8px 0 4px}
.tn-hist .bar{height:14px;background:var(--soft);border-radius:4px;overflow:hidden}
.tn-hist .bar i{display:block;height:100%;background:var(--c);min-width:2px}
.tn-hist .v{text-align:right;font-variant-numeric:tabular-nums}
table.spec td:first-child{font-weight:700;color:var(--head);white-space:nowrap}
table.tn td,table.tn th{white-space:nowrap}
.note{color:var(--ink2);font-size:13.5px}
"""


def build_register():
    """터널 후보 목록을 만들어 data/tunnel_register.csv로 쓰고 돌려준다."""
    reg, st, xs, pts = lots_page.load()
    t = st[st.kind == "터널 후보"].sort_values(["axis", "from_km"]).reset_index(drop=True)
    rows = []
    for axis, g in t.groupby("axis", sort=False):
        merged = []
        for q in g.itertuples():
            if merged and q.from_km - merged[-1]["to_km"] < 0.15:      # 공구 경계에서 갈린 후보
                merged[-1]["to_km"] = q.to_km
                merged[-1]["lots"].append(q.lot_id)
                merged[-1]["L"] += q.length_km
            else:
                merged.append(dict(from_km=q.from_km, to_km=q.to_km, lots=[q.lot_id], leg=q.leg, L=q.length_km))
        P = pts[pts.axis == axis].sort_values("abs_km")
        T = AX[axis]
        for n, m in enumerate(sorted(merged, key=lambda d: d["from_km"]), start=1):
            G = P[(P.abs_km >= m["from_km"] - 0.051) & (P.abs_km <= m["to_km"] + 0.051)]
            L = round(m["L"], 2)
            cover = (G.z - G.p).clip(lower=0)
            gr = np.abs(np.diff(G.p.values) / np.diff(G.abs_km.values)) if len(G) > 1 else np.array([0.0])
            net = abs(G.p.iloc[-1] - G.p.iloc[0]) / max(G.abs_km.iloc[-1] - G.abs_km.iloc[0], 0.1)   # 갱구 표고를 읽은 두 점 사이 거리로 나눈다(v0.3.18: 후보 길이로 나누면 짧은 후보에서 한계보다 크게 나왔음)
            rad = G.radius_m[G.radius_m < 9e5]
            a, b = G.iloc[0], G.iloc[-1]
            rows.append(dict(
                tunnel_id=f"{T['code']}-T{n:03d}", axis=axis, line=T["title"], lots="·".join(dict.fromkeys(m["lots"])), leg=m["leg"],
                from_km=round(m["from_km"], 2), to_km=round(m["to_km"], 2), length_km=L,
                band=next(lab for lo, hi, lab in BANDS if lo < max(L, 0.01) <= hi),
                portal_in_lat=round(a.lat, 5), portal_in_lon=round(a.lon, 5), portal_out_lat=round(b.lat, 5), portal_out_lon=round(b.lon, 5),
                portal_in_m=round(float(a.p), 1), portal_out_m=round(float(b.p), 1),
                grade_net_permil=round(float(net), 1), grade_max_permil=round(float(gr.max()), 1),
                cover_max_m=round(float(cover.max())), cover_mean_m=round(float(cover.mean())),
                ground_max_m=round(float(G.z.max())),
                min_radius_m=int(max(rad.min(), T["r_std"])) if len(rad) and rad.min() > T["r_std"] * 0.93 else (int(rad.min()) if len(rad) else 0),
                curve="곡선 포함" if len(rad) else "직선",
                cost_eok=round(L * (UNIT["tunnel"] + UNIT["track"])),
            ))
    d = pd.DataFrame(rows)
    d.to_csv(DATA / "tunnel_register.csv", index=False, encoding="utf-8-sig")
    return d, reg


def _hist(g, c):
    mx = max(1, max(int((g.band == lab).sum()) for _, _, lab in BANDS))
    out = ""
    for _, _, lab in BANDS:
        q = g[g.band == lab]
        out += (f'<div>{lab}</div><div class="bar"><i style="width:{len(q) / mx * 100:.1f}%"></i></div>'
                f'<div class="v">{len(q)}곳 · {q.length_km.sum():,.1f} km</div>')
    return f'<div class="tn-hist" style="--c:{c}">{out}</div>'


def _table(g, full=False):
    head = ("<tr><th>터널</th><th>공구</th><th class='n'>위치(km)</th><th class='n'>연장(km)</th><th class='n'>최대 토피(m)</th><th class='n'>평균 토피(m)</th>"
            "<th class='n'>기울기(‰)</th><th>평면</th><th class='n'>입구 표고(m)</th><th class='n'>출구 표고(m)</th><th class='n'>입구 좌표</th><th class='n'>출구 좌표</th></tr>")
    body = ""
    for r in g.itertuples():
        lots = " ".join(f'<a href="lot-{x}.html">{x}</a>' for x in r.lots.split("·"))
        body += (f"<tr><td>{r.tunnel_id}</td><td>{lots}</td><td class='n'>{r.from_km:,.1f}–{r.to_km:,.1f}</td><td class='n'>{r.length_km:,.1f}</td>"
                 f"<td class='n'>{r.cover_max_m:,}</td><td class='n'>{r.cover_mean_m:,}</td><td class='n'>{r.grade_max_permil:.1f}</td>"
                 f"<td>{'R ' + format(r.min_radius_m, ',') + ' m' if r.min_radius_m else '직선'}</td>"
                 f"<td class='n'>{r.portal_in_m:,.0f}</td><td class='n'>{r.portal_out_m:,.0f}</td>"
                 f"<td class='n'>{r.portal_in_lat:.4f}°N {r.portal_in_lon:.4f}°E</td><td class='n'>{r.portal_out_lat:.4f}°N {r.portal_out_lon:.4f}°E</td></tr>")
    return f"<div class='tw'><table class='tn'><thead>{head}</thead><tbody>{body}</tbody></table></div>"


def build(version, date):
    d, reg = build_register()
    tot_L = d.length_km.sum()
    long_ = d[d.length_km >= 1.0]
    top = d.sort_values("length_km", ascending=False).iloc[0]
    deep = d.sort_values("cover_max_m", ascending=False).iloc[0]
    cards, secs = "", ""
    for axis, T in AX.items():
        g = d[d.axis == axis]
        c = AXIS_COLOR[axis]
        Lline = reg[reg.axis == axis].length_km.sum()
        lg = g.sort_values("length_km", ascending=False).iloc[0]
        cards += (f'<div class="tn-card" style="--c:{c}"><h3>{T["title"]}</h3>'
                  f'<dl class="facts"><dt>터널 후보</dt><dd><b>{len(g)}곳 · {g.length_km.sum():,.1f} km</b> <small>노선 연장 {Lline:,.1f} km의 {g.length_km.sum() / Lline:.0%}</small></dd>'
                  f'<dt>가장 긴 후보</dt><dd><b>{lg.length_km:,.1f} km</b> <small>{lg.tunnel_id}, {lg.lots} 공구</small></dd>'
                  f'<dt>1 km 이상</dt><dd><b>{int((g.length_km >= 1).sum())}곳</b> <small>{g.length_km[g.length_km >= 1].sum():,.1f} km</small></dd>'
                  f'<dt>최대 토피</dt><dd><b>{g.cover_max_m.max():,} m</b> <small>지반고와 계획고의 차이</small></dd>'
                  f'<dt>노반·궤도 공사비</dt><dd><b>{g.cost_eok.sum() / 1e4:,.2f}조 원</b> <small>km당 {UNIT["tunnel"] + UNIT["track"]:g}억 원(2019년 가격)</small></dd></dl>'
                  f'{_hist(g, c)}</div>')
        byleg = g.groupby("leg", sort=False).agg(n=("length_km", "size"), L=("length_km", "sum"), mx=("length_km", "max"), cvx=("cover_max_m", "max"))
        legL = reg[reg.axis == axis].groupby("leg", sort=False).length_km.sum()
        lrows = "".join(f"<tr><td>{lots_page.leg_disp(k)}</td><td class='n'>{legL[k]:,.1f}</td><td class='n'>{int(byleg.n.get(k, 0))}</td>"
                        f"<td class='n'>{byleg.L.get(k, 0):,.1f}</td><td class='n'>{byleg.L.get(k, 0) / legL[k]:.0%}</td>"
                        f"<td class='n'>{byleg.mx.get(k, 0):,.1f}</td><td class='n'>{int(byleg.cvx.get(k, 0)):,}</td></tr>" for k in legL.index)
        gl = g[g.length_km >= 1.0].sort_values("length_km", ascending=False)
        secs += f"""
<section id="{T['id']}">
<h2 style="color:{c}">{T['title']} 터널 후보</h2>
<h3>구간별</h3>
<div class="tw"><table><thead><tr><th>구간</th><th class="n">구간 연장(km)</th><th class="n">터널 후보(곳)</th><th class="n">터널 연장(km)</th><th class="n">비율</th>
<th class="n">가장 긴 후보(km)</th><th class="n">최대 토피(m)</th></tr></thead><tbody>{lrows}</tbody></table></div>
<h3>1 km 이상 후보 {len(gl)}곳</h3>
{_table(gl) if len(gl) else '<p>1 km 이상인 후보가 없습니다. 가장 긴 후보는 ' + format(lg.length_km, ',.1f') + ' km입니다.</p>'}
<details class="more"><summary>전체 목록 {len(g)}곳(군사분계선 쪽부터)</summary>{_table(g)}</details>
</section>"""
    spec_rows = "".join(
        f"<tr><td>{lab}</td><td>{SPEC['서부'][k]}</td><td>{SPEC['동부'][k]}</td></tr>" for k, lab in
        (("track", "선로"), ("speed", "설계속도"), ("grade", "최대 기울기"), ("radius", "최소 곡선반경"), ("section", "내공단면적(참고)"), ("spacing", "선로 중심 간격(참고)")))
    src = "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{H.escape(t)}</a> — {H.escape(n)}</li>' for t, u, n in SRC)
    body = f"""
<section class="hero">
<h1>터널: 후보 {len(d)}곳의 제원</h1>
<p class="lead">두 노선에서 터널 후보는 <b>{len(d)}곳, {tot_L:,.1f} km</b>입니다. 대부분 동해선 축에 있습니다({(d.axis == '동부').sum()}곳, {d.length_km[d.axis == '동부'].sum():,.1f} km).
1 km 이상은 {len(long_)}곳이고 가장 긴 후보는 {top.length_km:,.1f} km({top.tunnel_id})입니다. {'5 km를 넘는 후보는 없습니다.' if top.length_km < 5 else '5 km를 넘는 후보가 ' + str(int((reg.length_km >= 5).sum())) + '곳 있습니다. 김책 시가지를 돌아가면서 생긴 터널입니다(v0.3.17).'}</p>
<div class="badges"><span>{version} · {date}</span><span>90 m 지형자료 선별 결과</span><span>구조물 수량·설계 제원이 아님</span></div>
<p class="warn">터널 <b>후보</b>는 계획 종단선이 지반고보다 50 m 넘게 낮은 구간입니다. 그보다 얕은 곳은 터널을 뚫지 않고 깎습니다(v0.3.14). 실제 터널의 위치, 길이, 단면, 공법은 측량과 지질조사 뒤에 정합니다.
아래 "설계 가정"의 단면적과 방재 항목은 국내 기준과 사례를 옮긴 참고값이며 이 계획에서 정한 값이 아닙니다.</p>
</section>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#sum">요약</a><a href="#spec">설계 가정</a><a href="#safety">방재</a><a href="#west">경의고속철도</a><a href="#east">동해선 축</a><a href="#method">방법과 한계</a></nav>

<h2 id="sum">노선별 요약</h2>
<p class="sec-lead">막대는 길이 구간별 후보 수입니다. 토피는 터널 위를 덮는 땅의 두께로, 여기서는 지반고와 계획고의 차이입니다.</p>
<div class="tn-two">{cards}</div>
<p class="note">가장 깊은 후보는 {deep.tunnel_id}({deep.lots} 공구, 연장 {deep.length_km:,.1f} km)로 최대 토피 {deep.cover_max_m:,} m입니다.
목록 파일: <a href="downloads/tunnel_register.csv">tunnel_register.csv</a>(터널별 위치, 연장, 입·출구 좌표와 표고, 기울기, 토피, 곡선반경, 공사비).</p>

<h2 id="spec">설계 가정</h2>
<p class="sec-lead">선형을 만들 때 적용한 기준과, 단면을 가늠하는 데 쓸 국내 사례입니다.</p>
<div class="tw"><table class="spec"><thead><tr><th>항목</th><th>경의고속철도(K1)</th><th>동해선 축(K3)</th></tr></thead><tbody>
{spec_rows}
<tr><td>단면적 참고 사례</td><td>{SPEC['서부']['section_src']}</td><td>{SPEC['동부']['section_src']}</td></tr>
<tr><td>후보 선별 기준</td><td colspan="2">100 m 측점에서 깎기 깊이 50 m 초과(쌓기 12 m 초과는 교량 후보)</td></tr>
<tr><td>공법 가정</td><td colspan="2">NATM(발파 굴착). 주문 제작하는 TBM은 쓰지 않는 것으로 가정했습니다.</td></tr>
<tr><td>공사비 단가</td><td colspan="2">복선 터널 {UNIT['tunnel']:g}억 원/km + 궤도 {UNIT['track']:g}억 원/km(KDI 2021, 2019년 가격). 10 km 이상 초장대터널은 이 단가의 적용 범위 밖이나 해당 후보가 없습니다.</td></tr>
<tr><td>터널 후보 공사비 합계</td><td>{d.cost_eok[d.axis == '서부'].sum() / 1e4:,.2f}조 원</td><td>{d.cost_eok[d.axis == '동부'].sum() / 1e4:,.2f}조 원</td></tr>
</tbody></table></div>
<p class="note">최대 기울기와 최소 곡선반경은 선형 전체에 적용한 기준이며 터널 안에서도 같습니다. 터널 안 기울기 제한을 따로 두지 않았습니다.
단면적은 열차 속도와 공기압 변화(미기압파)에 따라 정하며, 같은 350 km/h 설계에서도 경부(107 m²)와 호남(96.7 m²)이 다릅니다.</p>

<h2 id="safety">방재: 길이에 따라 필요한 것</h2>
<p class="sec-lead">「철도시설의 기술기준」의 터널 방재 조항에서 확인한 내용입니다. 세부 수치는 설계 단계에서 원문으로 다시 확인해야 합니다.</p>
<div class="tw"><table class="spec"><thead><tr><th>항목</th><th>기준에서 확인한 내용</th><th>이 계획의 후보</th></tr></thead><tbody>
<tr><td>1 km 이상 터널</td><td>방재 세부기준을 적용하는 길이의 문턱값으로 쓰입니다(입·출구 접지걸이 비치 등).</td><td>{len(long_)}곳, {long_.length_km.sum():,.1f} km(경의 {int((long_.axis == '서부').sum())}곳, 동해선 {int((long_.axis == '동부').sum())}곳)</td></tr>
<tr><td>15 km 이상 본선 터널</td><td>기준만으로 부족하다고 보면 터널별 대책을 세워야 합니다.</td><td>해당 없음(최장 {top.length_km:,.1f} km)</td></tr>
<tr><td>대피통로</td><td>간격을 고정 수치로 두지 않고 화재 안전성 분석으로 적정성을 봅니다.</td><td>미검토. 3 km 이상 {int((d.length_km >= 3).sum())}곳이 우선 검토 대상입니다.</td></tr>
<tr><td>방재구난지역</td><td>면적 400 m² 이상, 지형상 불가피하면 터널 출입구·대피통로 출구에서 200 m 이내. 진입로 폭 4 m 이상.</td><td>미검토. 입·출구 좌표는 목록에 있습니다.</td></tr>
<tr><td>비상통신</td><td>터널 출입구, 대피통로, 대피로에 500 m 이내 간격.</td><td>미검토</td></tr>
</tbody></table></div>

{secs}

<h2 id="method">방법과 한계</h2>
<ul class="caveat">
<li><b>후보를 고른 방법.</b> 100 m 간격 지반고에 최대 기울기를 지키며 깎기·쌓기를 최소로 하는 계획 종단선을 구하고, 깎기 깊이가 50 m를 넘는 구간을 터널 후보로 했습니다. 공구 경계에서 갈린 후보는 하나로 합쳤습니다.</li>
<li><b>길이는 100 m 단위입니다.</b> 측점 간격이 100 m라 그보다 짧은 터널은 잡히지 않고, 길이도 100 m 단위로만 나옵니다.</li>
<li><b>지표면 자료입니다.</b> Copernicus GLO-90은 수목과 건물을 포함한 표면 높이라 토피가 실제보다 크게 나올 수 있습니다.</li>
<li><b>지질을 보지 않았습니다.</b> 암질, 단층, 지하수는 반영하지 않았습니다. 공법, 지보, 공기, 공사비는 지질조사 뒤에 정합니다.</li>
<li><b>갱구 위치는 정하지 않았습니다.</b> 입·출구 좌표는 깎기 50 m 기준을 넘는 첫 측점과 마지막 측점입니다. 실제 갱구는 비탈면 안정과 진입로를 보고 정하며 터널이 더 길어질 수 있습니다.</li>
<li><b>깊은 깎기가 늘었습니다.</b> 기준을 25 m에서 50 m로 올려 깊이 25~50 m 구간이 터널에서 깎기로 바뀌었습니다. 이 구간은 깎는 폭이 최대 130 m쯤 되고 파내는 양이 많지만, 노반·궤도 공사비는 깊이와 상관없이 토공 km당 단가를 그대로 써서 깊은 깎기의 비용이 낮게 잡혀 있습니다. 비탈면 안정과 사토장은 검토하지 않았습니다.</li>
</ul>
<h3>출처</h3>
<ul class="dl">{src}</ul>
"""
    return body, f"<style>{CSS}</style>"
