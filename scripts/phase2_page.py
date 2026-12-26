"""2단계 장기계획 페이지: 기존선 네 노선 직선화, 압록강–두만강 국경 철도(선형 유지 개량), 남측 연결.

입력  data/phase2_lines.csv, data/phase2_tunnels.csv, data/phase2_summary.json (08_phase2.py)
출력  build() → (본문 HTML, head에 넣을 style)
"""
from __future__ import annotations

import json

import pandas as pd

from common import DATA

CSS = """
.p2 td,.p2 th{vertical-align:top}
.p2 tr.on td{background:#fdf4ef;font-weight:600}
.gap{border-left:4px solid #b4451f;background:#fdf4ef;padding:.7em 1em;margin:1em 0;border-radius:0 6px 6px 0}
.p2k{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:1em 0}
.p2k div{border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.p2k b{display:block;font-size:22px}
.p2k span{color:var(--mut);font-size:13.5px}
"""
SHORT = {"P2-A": "평양–원산(평산–세포)", "P2-B": "서울–원산", "P2-C": "신안주–강계", "P2-D": "길주–혜산"}
ANCHOR = {"P2-A": "a", "P2-B": "b", "P2-C": "c", "P2-D": "d"}
LEAD = {
    "P2-A": "서해안 축과 동해안 축을 잇는 동서 화물 축입니다. 북쪽 산지로 도는 평라선 대신 추가령구조곡을 이용합니다(v0.3.24). 새로 손대는 곳은 평산–세포(청년이천선)뿐입니다.",
    "P2-B": "가운데 세로 축의 남쪽입니다. 북측 구간(군사분계선–평강–원산)만 계산했습니다.",
    "P2-C": "가운데 세로 축의 북쪽입니다. 1단계 경의고속철도의 신안주역에서 갈라져 청천강을 따라 희천을 거쳐 강계로 갑니다.",
    "P2-D": "개마고원 쪽으로 일반열차가 들어가는 길입니다. 1단계 동해선 축의 길주역에서 갈라져 백암을 거쳐 혜산으로 올라갑니다.",
}


def build(version, date):
    L = pd.read_csv(DATA / "phase2_lines.csv")
    T = pd.read_csv(DATA / "phase2_tunnels.csv")
    S = json.loads((DATA / "phase2_summary.json").read_text(encoding="utf-8"))
    A = L[L.adopted].set_index("code")
    E = L[L.level == "as"].set_index("code")
    ST = A[A.level != "as"]          # 직선화하는 노선(평양–원산은 v0.3.23부터 그대로 이용)
    tot = ST[["length_km", "exist_km", "new_km", "tunnel_km", "bridge_km", "cost_civil_tn", "cost_bench_tn"]].sum()
    lv = {q["key"]: q for q in S["levels"]}
    ad = lv[S["adopt"]]

    def spec(c):
        r, e = A.loc[c], E.loc[c]
        extra = ""
        if c == "P2-B":
            extra = (f"<tr><th>끊긴 구간</th><td>군사분계선–평강 {S['gap_km']:,.1f} km는 지금 선로가 없습니다. 곧은 선으로 이어 새 노반으로 셌습니다(위 연장에 포함). "
                     f"남측은 서울–백마고지 {S['south_km']:,.1f} km가 운영 중이고(OSM 철도망에서 잰 값), 백마고지–군사분계선 약 {S['south_gap_km']:,.0f} km도 끊겨 있습니다. 남측 구간은 계산하지 않았습니다</td></tr>")
        return f"""<div class="tw"><table class="spec"><tbody>
<tr><th>기존선</th><td>{r.lines} · {r.towns.replace(' · ', ' – ')}</td></tr>
<tr><th>쓰임</th><td>{'화물 위주. 여객열차도 다닙니다' if r.use == '화물' else '일반열차(여객·화물 혼용)'}</td></tr>
<tr><th>연장</th><td>기존 {r.exist_km:,.1f} km → 직선화 뒤 {r.length_km:,.1f} km({r.exist_km - r.length_km:,.1f} km 짧아짐)</td></tr>
<tr><th>새 노반</th><td>{r.new_km:,.1f} km(연장의 {r.new_km / r.length_km:.0%}). 나머지 {r.length_km - r.new_km:,.1f} km는 기존 노반 자리입니다</td></tr>
<tr><th>급한 곡선</th><td>반경 600 m에 못 미치는 길이 {e.r_lt600_km:,.1f} km → {r.r_lt600_km:,.1f} km. 남는 곳은 대부분 손대지 않은 시가지 안({r.town_km:,.1f} km)입니다</td></tr>
<tr><th>최대 기울기</th><td>{r.grade_permil:g}‰로 종단을 다시 그렸습니다</td></tr>
<tr><th>터널·교량 후보</th><td>터널 {r.tunnel_km:,.1f} km({r.n_tunnel}곳, 가장 긴 것 {r.longest_tunnel_km:,.1f} km) · 교량 {r.bridge_km:,.1f} km. 이 가운데 새 노반에 있는 것은 터널 {r.tunnel_new_km:,.1f} km · 교량 {r.bridge_new_km:,.1f} km</td></tr>
<tr><th>기울기를 바꾸면</th><td>{r.alt_grade_permil:g}‰로 잡으면 터널 {r.alt_tunnel_km:,.1f} km · 교량 {r.alt_bridge_km:,.1f} km</td></tr>
<tr><th>대·중하천 교차</th><td>{r.x_large}곳 · {r.x_medium}곳</td></tr>
<tr><th>소요시간</th><td>약 {r.run_min:,.0f}분(최고 {S['v_max'][r.use]:.0f} km/h, 곡선에서는 감속, 정차 없음). 기존선 그대로 같은 방법으로 재면 {e.run_min:,.0f}분</td></tr>
<tr><th>공사비 어림</th><td>새 노반의 노반 공사와 전 구간 궤도 {r.cost_civil_tn:,.2f}조 원(복선 공종 단가). 국내 선형개량 사례 단가로는 {r.cost_bench_tn:,.2f}조 원</td></tr>
{extra}</tbody></table></div>"""

    def cmp_rows(c):
        out = ""
        for r in L[L.code == c].itertuples():
            out += (f'<tr class="{"on" if r.adopted else ""}"><td>{r.level_name}{" — 채택" if r.adopted else ""}</td><td class="n">{r.length_km:,.1f}</td>'
                    f'<td class="n">{r.new_km:,.1f}</td><td class="n">{r.dev_max_m / 1000:,.1f}</td><td class="n">{r.r_lt600_km:,.1f}</td><td class="n">{r.tunnel_km:,.1f}</td><td class="n">{r.bridge_km:,.1f}</td>'
                    f'<td class="n">{r.longest_tunnel_km:,.1f}</td><td class="n">{r.cost_civil_tn:,.2f}</td></tr>')
        return out

    head = ('<thead><tr><th>직선화 정도</th><th class="n">연장(km)</th><th class="n">새 노반(km)</th><th class="n">가장 멀리 벗어난 곳(km)</th><th class="n">반경 600 m 미만(km)</th>'
            '<th class="n">터널 후보(km)</th><th class="n">교량 후보(km)</th><th class="n">최장 터널(km)</th><th class="n">노반·궤도(조 원)</th></tr></thead>')
    srow = "".join((f'<tr><td><a href="#{ANCHOR[c]}">{SHORT[c]}</a></td><td>{r.lines}</td><td>{r.use}</td><td class="n">{r.exist_km:,.1f}</td><td class="n">{r.length_km:,.1f}</td><td class="n">{r.new_km:,.1f}</td>'
                    f'<td class="n">{r.tunnel_km:,.1f}</td><td class="n">{r.bridge_km:,.1f}</td><td class="n">{r.cost_civil_tn:,.2f}</td><td class="n">{r.cost_bench_tn:,.2f}</td></tr>') if r.level != "as" else
                   f'<tr><td><a href="#{ANCHOR[c]}">{SHORT[c]}</a></td><td>{r.lines}</td><td>{r.use}</td><td class="n">{r.exist_km:,.1f}</td><td colspan="6">그대로 이용(직선화하지 않음)</td></tr>' for c, r in A.iterrows())
    srow += (f'<tr class="on"><td>직선화 합계</td><td></td><td></td><td class="n">{tot.exist_km:,.1f}</td><td class="n">{tot.length_km:,.1f}</td><td class="n">{tot.new_km:,.1f}</td>'
             f'<td class="n">{tot.tunnel_km:,.1f}</td><td class="n">{tot.bridge_km:,.1f}</td><td class="n">{tot.cost_civil_tn:,.2f}</td><td class="n">{tot.cost_bench_tn:,.2f}</td></tr>')
    top = T.sort_values("length_km", ascending=False).head(6)
    trow = "".join(f"<tr><td>{SHORT[r.code]}</td><td class='n'>{r.from_km:,.1f}–{r.to_km:,.1f}</td><td class='n'>{r.length_km:,.1f}</td><td class='n'>{r.cover_max_m:,.0f}</td></tr>" for r in top.itertuples())
    ar = S["a_route"]
    a_new = ar["py_ps_km"] + ar["ps_sp_new_km"] + ar["sp_ws_new_km"]
    a_old = ar["py_ps_km"] + ar["ps_sp_exist_km"] + ar["sp_ws_exist_km"]
    o = L[(L.code == "P2-A0") & (L.level == "as")].iloc[0]
    aroute = f"""<div class="tw"><table class="p2"><thead><tr><th>구간</th><th>기존선</th><th>하는 일</th><th class="n">지금(km)</th><th class="n">2단계 뒤(km)</th></tr></thead><tbody>
<tr><td>평양–평산</td><td>평부선</td><td>그대로 이용(1단계 경의고속철도와 나란한 기존선)</td><td class="n">{ar['py_ps_km']:,.1f}</td><td class="n">{ar['py_ps_km']:,.1f}</td></tr>
<tr><td>평산–세포</td><td>청년이천선</td><td>직선화(아래 제원)</td><td class="n">{ar['ps_sp_exist_km']:,.1f}</td><td class="n">{ar['ps_sp_new_km']:,.1f}</td></tr>
<tr><td>세포–원산</td><td>강원선(추가령구조곡)</td><td>서울–원산 직선화와 같은 선로</td><td class="n">{ar['sp_ws_exist_km']:,.1f}</td><td class="n">{ar['sp_ws_new_km']:,.1f}</td></tr>
<tr class="on"><td>평양–원산 합계</td><td></td><td></td><td class="n">{a_old:,.1f}</td><td class="n">{a_new:,.1f}</td></tr>
<tr><td>종전 경로(비교)</td><td>평라선·강원선(순천–양덕–고원)</td><td>쓰지 않음</td><td class="n">{ar['old_km']:,.1f}</td><td class="n">–</td></tr>
</tbody></table></div>
<div class="gap"><b>추가령구조곡 경유가 더 깁니다.</b> 직선화한 뒤에도 {a_new:,.1f} km로, 종전 경로 {ar['old_km']:,.1f} km보다 {a_new - ar['old_km']:,.1f} km 깁니다(평양역–원산역 곧은 거리는 {ar['direct_km']:,.1f} km).
대신 산지를 덜 지납니다. 가장 높은 곳이 종전 경로는 약 {o.elev_max_m:,.0f} m, 이 경로는 약 {E.loc['P2-A'].elev_max_m:,.0f} m이고, 세포–원산은 서울–원산과 선로를 함께 써서 따로 고칠 곳이 평산–세포뿐입니다.
평산–세포 자체는 산지 비율이 {E.loc['P2-A'].mount_share:.0%}로 낮지 않습니다(종전 경로 전체는 {o.mount_share:.0%}).</div>
<h3>평산–세포(청년이천선) 제원</h3>
"""
    secs = "".join(f'<h2 id="{ANCHOR[c]}">{A.loc[c, "name"]}</h2>\n<p class="sec-lead">{LEAD[c]}</p>\n{aroute if c == "P2-A" else ""}{spec(c)}\n' for c in A.index)
    cmps = "".join(f'<h3>{SHORT[c]}</h3>\n<div class="tw"><table class="p2">{head}<tbody>{cmp_rows(c)}</tbody></table></div>\n' for c in A.index)
    U = pd.read_csv(DATA / "phase2_border.csv")
    bg, so = S["border_gap"], S["south"]
    q6 = U[U.code == "P2-E6"].iloc[0]
    ut = U.length_km.sum()
    urow = "".join(f"<tr><td>{r.name}</td><td>{r.lines}</td><td class='n'>{r.length_km:,.1f}</td><td class='n'>{r.length_km / r.direct_km:.2f}</td><td class='n'>{r.mount_share:.0%}</td>"
                   f"<td class='n'>{r.r_lt600_km:,.1f}</td><td class='n'>{r.elev_max_m:,.0f}</td><td class='n'>{r.x_large} · {r.x_medium}</td></tr>" for r in U.itertuples(index=False))
    urow += f"<tr class='on'><td>합계</td><td></td><td class='n'>{ut:,.1f}</td><td></td><td></td><td class='n'>{U.r_lt600_km.sum():,.1f}</td><td></td><td></td></tr>"
    bseo = so[0]["length_km"] + so[1]["length_km"]
    b_n = A.loc["P2-B"].length_km
    srow2 = (f"<tr><td>서울역–청량리역</td><td>{so[0]['lines']}</td><td>운영 중</td><td class='n'>{so[0]['length_km']:,.1f}</td><td>서울–원산</td></tr>"
             f"<tr><td>청량리역–백마고지역</td><td>{so[1]['lines']}</td><td>운영 중</td><td class='n'>{so[1]['length_km']:,.1f}</td><td>서울–원산</td></tr>"
             f"<tr><td>백마고지역–군사분계선</td><td>경원선</td><td>끊김(남측 복원 대상)</td><td class='n'>{S['south_gap_km']:,.1f}</td><td>서울–원산</td></tr>"
             f"<tr><td>군사분계선–평강–원산</td><td>경원선·강원선</td><td>북측, 위 직선화 대상</td><td class='n'>{b_n:,.1f}</td><td>서울–원산</td></tr>"
             f"<tr class='on'><td>서울역–원산</td><td></td><td></td><td class='n'>{bseo + S['south_gap_km'] + b_n:,.1f}</td><td></td></tr>"
             f"<tr><td>강릉역–제진역</td><td>{so[2]['lines']}</td><td>OSM 철도망 경로(건설 중 구간 포함)</td><td class='n'>{so[2]['length_km']:,.1f}</td><td>1단계 동해선 축</td></tr>")
    body = f"""
<h1>2단계 장기계획: 기존선 직선화</h1>
<p class="lead">1단계(경의고속철도·동해선 축)가 끝난 뒤를 내다본 <b>장기계획</b>입니다. 새 노선을 놓지 않습니다. 지금 있는 일반철도의 굽은 곳을 펴고, 평양–원산은 추가령구조곡을 이용하며, 압록강–두만강 국경 철도는 선형을 둔 채 고칩니다.
1단계의 기본 사업비·공구·일정에는 들어 있지 않습니다.</p>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#decide">정한 것</a><a href="#sum">네 구간</a><a href="#map2">지도</a><a href="#a">평양–원산</a><a href="#b">서울–원산</a><a href="#c">신안주–강계</a><a href="#d">길주–혜산</a><a href="#level">직선화 정도</a><a href="#border">국경 철도</a><a href="#south">남측 연결</a><a href="#limits">한계와 남은 일</a></nav>

<div class="p2k">
<div><b>{tot.exist_km:,.0f} → {tot.length_km:,.0f} km</b><span>직선화하는 네 구간의 연장(기존 → 직선화 뒤)</span></div>
<div><b>{tot.new_km:,.0f} km</b><span>기존선을 벗어나 새로 놓는 노반(연장의 {tot.new_km / tot.length_km:.0%})</span></div>
<div><b>{ST.longest_tunnel_km.max():,.1f} km</b><span>가장 긴 터널 후보. 10 km를 넘는 것은 없습니다</span></div>
<div><b>{tot.cost_civil_tn:,.1f}조 ~ {tot.cost_bench_tn:,.0f}조 원</b><span>공사비 어림(노반·궤도만 ~ 국내 선형개량 사례 단가). 1단계 사업비와 별도</span></div>
</div>

<h2 id="decide">정한 것</h2>
<div class="tw"><table><thead><tr><th>항목</th><th>결정</th><th>이 계획에서 한 일</th></tr></thead><tbody>
<tr><td>범위</td><td>기존 선형을 최대한 직선화하는 수준으로만(2026-12-27)</td><td>새 화물선을 곧게 긋던 v0.3.20의 구상선을 버렸습니다. 기존선에서 크게 벗어나지 않는 범위에서 굽은 곳을 폅니다</td></tr>
<tr><td>노선</td><td>평양–원산, 서울–원산, 신안주–강계, 길주–혜산(2026-12-27)</td><td>OSM 철도망에서 기존 선형을 뽑았습니다. 평산–세포, 서울–원산, 신안주–강계, 길주–혜산을 직선화했습니다</td></tr>
<tr><td>평양–원산</td><td>추가령구조곡을 이용(2026-12-27)</td><td>평양–평산(평부선) – 평산–세포(청년이천선) – 세포–원산(강원선)으로 갑니다. 평산–세포만 직선화하고, 순천·양덕·고원으로 도는 종전 경로는 쓰지 않습니다. <a href="#a">평양–원산</a></td></tr>
<tr><td>쓰임</td><td>평양–원산과 가운데 세로 축은 화물 위주, 개마고원은 일반열차(2026-12-26)</td><td>평양–원산, 서울–원산, 신안주–강계는 기울기 12.5‰, 길주–혜산은 25‰로 종단을 그렸습니다</td></tr>
<tr><td>압록강–두만강</td><td>노반 공사, 현대화, 용량 확대를 기반으로(2026-12-27)</td><td>선형은 펴지 않습니다. 기존 선형 {ut:,.0f} km의 현황을 재고 작업 범위를 적었습니다. 협궤 백무선(백암–무산)은 표준궤로 개궤합니다. <a href="#border">국경 철도</a></td></tr>
<tr><td>남측 연결</td><td>서울역, 청량리역, 강릉역 포함(2026-12-27)</td><td>남측 선로의 경로와 연장을 실었습니다. <a href="#south">남측 연결</a></td></tr>
<tr><td>시기</td><td>장기계획(2026-12-26)</td><td>1단계 사업비·공구·3교대 일정에 넣지 않았습니다. 모두 개념 단계(G0)입니다</td></tr>
</tbody></table></div>
<p class="note">직선화의 정도는 정해진 것이 아니라 계산을 위해 잡은 가정입니다. "최대한"이라는 말에 따라 세 가지 가운데 가장 큰 것({ad['name']})을 채택했습니다. 신안주–강계를 화물 위주로 본 것, 서울–원산을 북측만 계산한 것, 평양에서 추가령구조곡으로 들어가는 길을 평산–세포(청년이천선)로 잡은 것도 가정입니다.</p>

<h2 id="sum">직선화하는 네 구간</h2>
<div class="tw"><table class="p2"><thead><tr><th>노선</th><th>기존선</th><th>쓰임</th><th class="n">기존 연장(km)</th><th class="n">직선화 뒤(km)</th><th class="n">새 노반(km)</th><th class="n">터널 후보(km)</th><th class="n">교량 후보(km)</th><th class="n">노반·궤도(조 원)</th><th class="n">사례 단가(조 원)</th></tr></thead><tbody>
{srow}</tbody></table></div>
<p class="note">새 노반은 기존선에서 {S['new_m']:.0f} m 넘게 벗어난 곳입니다. 터널 후보는 깎기 50 m 초과, 교량 후보는 쌓기 12 m 초과 구간이며(1단계와 같은 기준) 기존 터널·교량이 있는 자리도 들어 있습니다.
노반·궤도는 새 노반의 토공·교량·터널과 전 구간 궤도를 복선 공종 단가로 셈한 값이고 전력·신호·역·용지와 기존 노반 보강이 없습니다.
사례 단가는 중앙선 도담–영천 복선전철(기존 단선 선형개량, 145.1 km, 4조 3,413억 원)의 km당 {S['bench_eok_km']:,.0f}억 원을 연장에 곱한 값입니다.</p>

<h2 id="map2">지도</h2>
<iframe class="mapframe" src="map.html#phase2" title="2단계 장기계획: 기존선 직선화" loading="lazy"></iframe>
<p class="meta mapcap">붉은 점선이 직선화하는 화물 위주 구간, 붉은 실선이 그대로 쓰는 평양–평산, 갈색 점선이 일반열차 노선(길주–혜산)입니다. 중국 쪽 기존 철도는 회색 선, 국경은 잔 점선입니다. 파란 실선은 선형을 그대로 두는 국경 철도, 회색 실선은 남측 연결, 잔 점선은 선로가 끊긴 곳입니다. 바탕은 고도를 색으로 나타낸 지형도이고 커서를 올리면 그 자리의 고도가 나옵니다. <a href="map.html#phase2">전체 화면으로 열기</a></p>

{secs}
<h2 id="level">직선화 정도</h2>
<p class="sec-lead">기존선에서 얼마나 벗어나도 되는지(허용 폭)와 곡선반경을 바꿔 가며 견줬습니다. 많이 펼수록 짧아지고 곡선이 줄지만 새 노반과 터널·교량이 늘어납니다.</p>
{cmps}
<p class="note">"기존선 그대로"는 지금 선형에 같은 종단 기준을 적용한 값입니다. 여기 나오는 터널·교량 후보는 대체로 이미 있는 터널·교량 자리이거나 지금 기울기가 기준보다 급한 곳입니다.
곡선이 들어갈 자리가 모자라면 꼭짓점을 더 줄이므로 실제로 벗어난 거리는 허용 폭보다 클 수 있습니다(표의 "가장 멀리 벗어난 곳"). 서울–원산은 선로가 없는 군사분계선–평강을 빼고 쟀습니다.</p>
<h3>긴 터널 후보(채택한 정도)</h3>
<div class="tw"><table><thead><tr><th>노선</th><th class="n">위치(km)</th><th class="n">연장(km)</th><th class="n">최대 토피(m)</th></tr></thead><tbody>{trow}</tbody></table></div>

<h2 id="border">압록강–두만강 국경 철도</h2>
<p class="sec-lead">압록강 쪽(강계–만포–혜산–삼지연)과 두만강 쪽(무산–회령–남양–온성–두만강)의 기존선, 그리고 둘을 잇는 협궤 백무선(백암–무산)입니다. 수요가 적고 지형이 가장 험한 구간이라 <b>선형을 펴지 않고</b>, 지금 선형 위에서 노반 공사, 현대화, 용량 확대만 합니다.</p>
<div class="tw"><table class="p2"><thead><tr><th>구간</th><th>기존선</th><th class="n">연장(km)</th><th class="n">곧은 거리의 몇 배</th><th class="n">산지 비율</th><th class="n">반경 600 m 미만(km)</th><th class="n">가장 높은 곳(m)</th><th class="n">대·중하천 교차</th></tr></thead><tbody>
{urow}</tbody></table></div>
<div class="gap"><b>백암–무산은 협궤(762 mm)를 표준궤(1,435 mm)로 개궤합니다.</b> 삼지연과 무산을 곧바로 잇는 선로는 없고(곧은 거리 {bg['direct_km']:,.0f} km), 지형이 가장 험한 곳이라 새로 놓지 않습니다.
대신 길주–혜산 선의 백암역에서 갈라지는 백무선 {q6.length_km:,.1f} km를 표준궤로 바꿔 혜산–백암–무산–회령으로 잇습니다. 가장 높은 곳은 {q6.elev_max_m:,.0f} m입니다.</div>
<h3>개궤에서 손볼 곳(백암–무산)</h3>
<ul>
<li><b>급한 곡선.</b> 반경 300 m에 못 미치는 길이가 {q6.r_lt300_km:,.1f} km, 600 m에 못 미치는 길이가 {q6.r_lt600_km:,.1f} km입니다. 표준궤 열차가 다니려면 이런 곳은 선형을 조금씩 고쳐야 합니다. 어느 반경까지 허용할지는 정하지 않았습니다.</li>
<li><b>기울기.</b> 지금 선형에서 25‰를 지키려면 터널 후보 {q6.tunnel_25_km:,.1f} km, 교량 후보 {q6.bridge_25_km:,.1f} km가 나옵니다(지형자료로 뽑은 값).</li>
<li><b>단면.</b> 노반 폭을 넓히고 터널·교량의 단면과 하중을 표준궤에 맞춰야 합니다. 기존 구조물의 치수는 조사하지 않았습니다.</li>
<li>협궤 선로의 위치는 OSM 자료이고, 실제로 운행 중인지는 확인하지 않았습니다.</li>
</ul>
<h3>작업 범위</h3>
<div class="tw"><table><thead><tr><th>갈래</th><th>내용</th></tr></thead><tbody>
<tr><td>노반 공사</td><td>배수와 비탈면 정비, 약한 노반 보강, 낡은 교량·터널의 보수와 교체</td></tr>
<tr><td>현대화</td><td>레일·침목·도상 교체, 전철 설비와 변전소 갱신, 신호·통신 설비</td></tr>
<tr><td>용량 확대</td><td>교행역을 늘리고 역 안 선로를 길게 함. 열차가 몰리는 구간은 부분 복선</td></tr>
</tbody></table></div>
<p class="note">작업 범위의 세부 항목은 제가 적은 제안이고, 어디에 무엇이 필요한지는 기존선 상태 조사 뒤에 정합니다. 공사비는 셈하지 않았습니다.
참고로 선형까지 고친 국내 사례 단가(km당 {S['bench_eok_km']:,.0f}억 원)를 곱하면 {ut * S['bench_eok_km'] / 10000:,.1f}조 원인데, 선형을 두는 사업이므로 이보다 적어야 합니다.
회령–두만강의 북위 42.8° 이북은 철도 자료만 추가로 받았고 지명·시가지 자료는 없습니다.</p>

<h2 id="south">남측 연결: 서울역, 청량리역, 강릉역</h2>
<p class="sec-lead">2단계 서울–원산은 남측 경원선으로 서울역·청량리역에 닿고, 1단계 동해선 축은 제진에서 남측 동해선으로 강릉역에 닿습니다. 남측 구간은 경로와 연장만 실었습니다.</p>
<div class="tw"><table class="p2"><thead><tr><th>구간</th><th>선로</th><th>상태</th><th class="n">연장(km)</th><th>이어지는 노선</th></tr></thead><tbody>
{srow2}</tbody></table></div>
<ul>
<li>연장은 OSM 철도망에서 잰 값입니다. 끊긴 두 구간(백마고지–군사분계선, 군사분계선–평강)은 곧은 선의 길이입니다.</li>
<li>남측 구간의 선로 용량, 서울 시내에서 수도권 전철과 선로를 함께 쓰는 문제, 화물열차가 다닐 수 있는지는 보지 않았습니다.</li>
<li>강릉–제진은 OSM에 건설 중으로 올라 있는 선로를 포함한 경로입니다. 실제 공사 진행 상황은 확인하지 않았습니다.</li>
<li>서울역에서 개성 쪽(경의선)으로 가는 연결은 1단계 경의고속철도에 이미 들어 있습니다(<a href="lines.html#west">노선 상세</a>).</li>
</ul>

<h2 id="limits">한계와 남은 일</h2>
<ul>
<li><b>기존선의 상태를 모릅니다.</b> 노반·교량·터널을 그대로 쓸 수 있는지, 단선인지 복선인지, 전철 설비가 어떤지 조사하지 않았습니다. 기존 노반 자리 구간의 보강비는 위 공사비에 없습니다.</li>
<li><b>기존선 위치는 OSM 자료입니다.</b> 현지 측량이 아닙니다. 연장도 OSM 철도망에서 잰 값입니다.</li>
<li><b>시가지 안은 손대지 않았습니다.</b> 건물을 헐지 않도록 시가지와 그 둘레 300 m에서는 기존선을 그대로 뒀습니다. 급한 곡선이 남고, 시가지 경계에서 새 선형과 만나는 곳은 다듬지 않았습니다.</li>
<li><b>중간 역.</b> 시가지 밖 작은 역은 직선화한 선에서 벗어날 수 있습니다. 어느 역을 옮기거나 없앨지 보지 않았습니다.</li>
<li><b>수요를 보지 않았습니다.</b> 화물 물동량과 여객 수요 추정이 없습니다.</li>
<li><b>수면을 보지 않았습니다.</b> 호수·저수지 자료는 1단계 선형 둘레만 받아 두었습니다.</li>
<li><b>서울–원산 남측.</b> 백마고지–군사분계선 복원과 서울–백마고지 구간은 남측 사업으로 따로 봐야 합니다.</li>
<li><b>이번에 없는 것.</b> 개마고원 안쪽(장진·부전) 지선, 압록강 하류(신의주–만포)를 따라가는 선, 삼지연–무산 직접 연결, 평양–원산의 지름길은 없습니다. 평라선(평양–순천–고원)은 2단계에서 손대지 않습니다.</li>
</ul>
<p class="meta">개념계획 {version} · {date} · 자료: <a href="downloads/phase2_lines.csv">phase2_lines.csv</a> · <a href="downloads/phase2_tunnels.csv">phase2_tunnels.csv</a> · <a href="downloads/phase2_border.csv">phase2_border.csv</a> · <a href="downloads/phase2_lines.geojson">phase2_lines.geojson</a></p>
"""
    return body, f"<style>{CSS}</style>"
