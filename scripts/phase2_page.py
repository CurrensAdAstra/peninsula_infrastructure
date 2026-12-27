"""2단계 장기계획 페이지: 기존선 네 노선 직선화, 압록강–두만강 국경 철도(선형 유지 개량), 남측 연결.

입력  data/phase2_lines.csv, data/phase2_tunnels.csv, data/phase2_summary.json (08_phase2.py)
출력  build() → (본문 HTML, head에 넣을 style)
"""
from __future__ import annotations

import json

import pandas as pd

import jangjin_page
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
SHORT = {"P2-H": "평양–원산(사리원–평산)", "P2-I": "개성–평산", "P2-A": "평양–원산(평산–세포)", "P2-B": "서울–원산", "P2-C": "신안주–강계", "P2-D": "길주–혜산", "P2-F": "평양–남포–해주"}
ANCHOR = {"P2-H": "h", "P2-I": "i", "P2-A": "a", "P2-B": "b", "P2-C": "c", "P2-D": "d", "P2-F": "f"}
LEAD = {
    "P2-H": "서해안 축과 동해안 축을 잇는 동서 일반철도입니다. 북쪽 산지로 도는 평라선 대신 추가령구조곡을 이용합니다(v0.3.24). 사리원에서 원산까지를 최대한 곧게 폅니다(v0.3.27). 이 절은 그 서쪽 부분인 사리원–평산(평부선)입니다.",
    "P2-I": "개성에서 평산으로 올라가 평양–원산 선에 닿는 평부선 남쪽 구간입니다. 개성–평산–세포–원산으로 이어지는 길이 되도록 최대한 곧게 폅니다(v0.3.27). 1단계 경의고속철도와 나란한 기존선이며 일반·화물열차가 씁니다.",
    "P2-A": "평양–원산 길의 가운데 부분인 평산–세포(청년이천선)입니다. 기존선이 곧은 거리의 1.6배로 굽어 있어, 허용 폭을 5 km로 넓혀 더 폈습니다(v0.3.27).",
    "P2-F": "평양에서 남포항을 거쳐 서해갑문을 건너 황해남도를 돌아 해주로 가는 일반철도입니다. 지금 있는 선로를 이어 붙여 구성했습니다(v0.3.25).",
    "P2-B": "2단계에서 하나뿐인 고속전철입니다(v0.3.25). 기존 경원선·강원선을 설계속도 250 km/h 곡선반경(2,900 m)으로 폅니다. 북측 구간(군사분계선–평강–원산)만 계산했습니다.",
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
<tr><th>쓰임</th><td>{'고속전철(최고 250 km/h). 일반열차와 화물열차도 같은 선로를 쓰는 것으로 가정했습니다' if r.use == '고속전철' else '일반열차(여객·화물 혼용)'}</td></tr>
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
    a_new = ar["py_sr_km"] + ar["sr_ps_new_km"] + ar["ps_sp_new_km"] + ar["sp_ws_new_km"]
    a_old = ar["py_sr_km"] + ar["sr_ps_exist_km"] + ar["ps_sp_exist_km"] + ar["sp_ws_exist_km"]
    xl = S["xl_level"]
    o = L[(L.code == "P2-A0") & (L.level == "as")].iloc[0]
    aroute = f"""<div class="tw"><table class="p2"><thead><tr><th>구간</th><th>기존선</th><th>하는 일</th><th class="n">지금(km)</th><th class="n">2단계 뒤(km)</th></tr></thead><tbody>
<tr><td>평양–사리원</td><td>평부선</td><td>그대로 이용(1단계 경의고속철도와 나란한 기존선)</td><td class="n">{ar['py_sr_km']:,.1f}</td><td class="n">{ar['py_sr_km']:,.1f}</td></tr>
<tr><td>사리원–평산</td><td>평부선</td><td>직선화(아래 제원)</td><td class="n">{ar['sr_ps_exist_km']:,.1f}</td><td class="n">{ar['sr_ps_new_km']:,.1f}</td></tr>
<tr><td>평산–세포</td><td>청년이천선</td><td>직선화(<a href="#a">제원</a>)</td><td class="n">{ar['ps_sp_exist_km']:,.1f}</td><td class="n">{ar['ps_sp_new_km']:,.1f}</td></tr>
<tr><td>세포–원산</td><td>강원선(추가령구조곡)</td><td>서울–원산 직선화와 같은 선로</td><td class="n">{ar['sp_ws_exist_km']:,.1f}</td><td class="n">{ar['sp_ws_new_km']:,.1f}</td></tr>
<tr class="on"><td>평양–원산 합계</td><td></td><td></td><td class="n">{a_old:,.1f}</td><td class="n">{a_new:,.1f}</td></tr>
<tr><td>종전 경로(비교)</td><td>평라선·강원선(순천–양덕–고원)</td><td>쓰지 않음</td><td class="n">{ar['old_km']:,.1f}</td><td class="n">–</td></tr>
</tbody></table></div>
<div class="gap"><b>추가령구조곡 경유가 더 깁니다.</b> 직선화한 뒤에도 {a_new:,.1f} km로, 종전 경로 {ar['old_km']:,.1f} km보다 {a_new - ar['old_km']:,.1f} km 깁니다(평양역–원산역 곧은 거리는 {ar['direct_km']:,.1f} km).
대신 산지를 덜 지납니다. 가장 높은 곳이 종전 경로는 약 {o.elev_max_m:,.0f} m, 이 경로는 약 {E.loc['P2-A'].elev_max_m:,.0f} m이고, 세포–원산은 서울–원산과 선로를 함께 씁니다.
평산–세포 자체는 산지 비율이 {E.loc['P2-A'].mount_share:.0%}로 낮지 않습니다(종전 경로 전체는 {o.mount_share:.0%}).</div>
<h3>사리원–평산(평부선) 제원</h3>
"""
    sh = S["shortcut"]
    froute = f"""<div class="gap"><b>남포–해주가 크게 돌아갑니다.</b> 평양–남포 {sh['py_np_km']:,.1f} km는 곧지만, 남포–해주는 서해갑문–은률–신천–재령–은파를 거쳐 {sh['np_hj_km']:,.1f} km입니다(곧은 거리 {sh['np_hj_direct_km']:,.1f} km).
신천에서 해주로 바로 가는 선로가 없어 사리원 쪽 은파까지 갔다가 내려오기 때문입니다. 평양에서 해주만 가려면 사리원 경유 기존선이 {sh['py_hj_km']:,.1f} km로 훨씬 짧습니다.</div>
<p class="note"><b>지름길(참고, 채택하지 않음).</b> 신천–해주 {sh['length_km']:,.1f} km를 새로 놓으면 그 구간이 {sh['exist_km']:,.1f} km에서 {sh['length_km']:,.1f} km로 줄어듭니다(터널 후보 {sh['tunnel_km']:,.1f} km, 교량 후보 {sh['bridge_km']:,.1f} km, 지형 단가로 약 {sh['cost_terrain_tn']:,.1f}조 원).
2단계는 새 노선을 놓지 않는 것이 원칙이라 넣지 않았습니다.</p>
"""
    secs = "".join(f'<h2 id="{ANCHOR[c]}">{A.loc[c, "name"]}</h2>\n<p class="sec-lead">{LEAD[c]}</p>\n{aroute if c == "P2-H" else ""}{froute if c == "P2-F" else ""}{spec(c)}\n' for c in A.index)
    cmps = "".join(f'<h3>{SHORT[c]}</h3>\n<div class="tw"><table class="p2">{head}<tbody>{cmp_rows(c)}</tbody></table></div>\n' for c in A.index)
    U = pd.read_csv(DATA / "phase2_border.csv")
    bg, so = S["border_gap"], S["south"]
    q6 = U[U.code == "P2-E6"].iloc[0]
    am = S["amnok"]
    so = {q["code"]: q for q in so}
    ut = U.length_km.sum()
    urow = "".join(f"<tr><td>{r.name}</td><td>{r.lines}</td><td class='n'>{r.length_km:,.1f}</td><td class='n'>{r.length_km / r.direct_km:.2f}</td><td class='n'>{r.mount_share:.0%}</td>"
                   f"<td class='n'>{r.r_lt600_km:,.1f}</td><td class='n'>{r.elev_max_m:,.0f}</td><td class='n'>{r.x_large} · {r.x_medium}</td></tr>" for r in U.itertuples(index=False))
    urow += f"<tr class='on'><td>합계</td><td></td><td class='n'>{ut:,.1f}</td><td></td><td></td><td class='n'>{U.r_lt600_km.sum():,.1f}</td><td></td><td></td></tr>"
    bseo = so["S-1"]["length_km"] + so["S-2"]["length_km"]
    b_n = A.loc["P2-B"].length_km
    srow2 = (f"<tr><td>서울역–청량리역</td><td>{so['S-1']['lines']}</td><td>운영 중</td><td class='n'>{so['S-1']['length_km']:,.1f}</td><td>서울–원산</td></tr>"
             f"<tr><td>청량리역–백마고지역</td><td>{so['S-2']['lines']}</td><td>운영 중</td><td class='n'>{so['S-2']['length_km']:,.1f}</td><td>서울–원산</td></tr>"
             f"<tr><td>백마고지역–군사분계선</td><td>경원선</td><td>끊김(남측 복원 대상)</td><td class='n'>{S['south_gap_km']:,.1f}</td><td>서울–원산</td></tr>"
             f"<tr><td>군사분계선–평강–원산</td><td>경원선·강원선</td><td>북측, 고속전철로 직선화</td><td class='n'>{b_n:,.1f}</td><td>서울–원산</td></tr>"
             f"<tr class='on'><td>서울역–원산</td><td></td><td></td><td class='n'>{bseo + S['south_gap_km'] + b_n:,.1f}</td><td></td></tr>"
             f"<tr><td>서울역–도라산역</td><td>경의선</td><td>고속전철 계획 구간(지금은 기존 경의선)</td><td class='n'>{so['S-4']['length_km']:,.1f}</td><td>1단계 경의고속철도(개성)</td></tr>"
             f"<tr><td>강릉역–제진역</td><td>{so['S-3']['lines']}</td><td>OSM 철도망 경로(건설 중 구간 포함)</td><td class='n'>{so['S-3']['length_km']:,.1f}</td><td>1단계 동해선 축</td></tr>")
    jj_body, jj_css = jangjin_page.section()
    jj_nav = '<a href="#jangjin">함흥–장진</a>' if jj_body else ""
    body = f"""
<h1>2단계 장기계획: 기존선 직선화</h1>
<p class="lead">1단계(경의고속철도·동해선 축)가 끝난 뒤를 내다본 <b>장기계획</b>입니다. 새 노선은 청수–만포 하나만 놓습니다. 지금 있는 일반철도의 굽은 곳을 펴고, 경원선(서울–원산)만 고속전철로 올리며, 평양–원산은 추가령구조곡을 이용하며, 압록강–두만강 국경 철도는 선형을 둔 채 고칩니다.
1단계의 기본 사업비·공구·일정에는 들어 있지 않습니다.</p>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#decide">정한 것</a><a href="#trunk">기준 노선망</a><a href="#sum">일곱 구간</a><a href="#map2">지도</a><a href="#h">평양–원산</a><a href="#a">평산–세포</a><a href="#i">개성–평산</a><a href="#b">서울–원산</a><a href="#c">신안주–강계</a><a href="#d">길주–혜산</a><a href="#f">평양–남포–해주</a><a href="#level">직선화 정도</a><a href="#border">국경 철도</a>{jj_nav}<a href="#south">남측 연결</a><a href="#limits">한계와 남은 일</a></nav>

<div class="p2k">
<div><b>{tot.exist_km:,.0f} → {tot.length_km:,.0f} km</b><span>직선화하는 일곱 구간의 연장(기존 → 직선화 뒤)</span></div>
<div><b>{tot.new_km:,.0f} km</b><span>기존선을 벗어나 새로 놓는 노반(연장의 {tot.new_km / tot.length_km:.0%})</span></div>
<div><b>{ST.longest_tunnel_km.max():,.1f} km</b><span>가장 긴 터널 후보. 10 km를 넘는 것은 없습니다</span></div>
<div><b>{tot.cost_civil_tn:,.1f}조 ~ {tot.cost_bench_tn:,.0f}조 원</b><span>공사비 어림(노반·궤도만 ~ 국내 선형개량 사례 단가). 1단계 사업비와 별도</span></div>
</div>

<h2 id="decide">정한 것</h2>
<div class="tw"><table><thead><tr><th>항목</th><th>결정</th><th>이 계획에서 한 일</th></tr></thead><tbody>
<tr><td>범위</td><td>기존 선형을 최대한 직선화하는 수준으로만(2026-12-27)</td><td>새 화물선을 곧게 긋던 v0.3.20의 구상선을 버렸습니다. 기존선에서 크게 벗어나지 않는 범위에서 굽은 곳을 폅니다</td></tr>
<tr><td>노선</td><td>평양–원산, 서울–원산, 신안주–강계, 길주–혜산(2026-12-27)</td><td>OSM 철도망에서 기존 선형을 뽑았습니다. 평산–세포, 서울–원산, 신안주–강계, 길주–혜산을 직선화했습니다</td></tr>
<tr><td>평양–원산</td><td>추가령구조곡을 이용(2026-12-27)</td><td>평양–사리원–평산(평부선) – 평산–세포(청년이천선) – 세포–원산(강원선)으로 갑니다. 순천·양덕·고원으로 도는 종전 경로는 쓰지 않습니다. <a href="#h">평양–원산</a></td></tr>
<tr><td>사리원–원산, 개성–평산</td><td>최대한 직진화(2026-12-27)</td><td>사리원–평산과 개성–평산(평부선)을 직선화 대상에 넣었습니다. 이 둘과 평산–세포는 허용 폭을 1 km에서 {xl['tol_m'] / 1000:g} km로 넓혀 더 폈습니다. 세포–원산은 서울–원산 고속전철 선형(곡선반경 2,900 m)을 그대로 씁니다. <a href="#h">사리원–평산</a> · <a href="#a">평산–세포</a> · <a href="#i">개성–평산</a></td></tr>
<tr><td>쓰임</td><td>경원선(서울–원산)만 고속전철, 나머지는 전부 일반열차(2026-12-27)</td><td>서울–원산은 곡선반경 2,900 m(250 km/h)·기울기 12.5‰, 나머지는 곡선반경 1,100 m·기울기 25‰로 그렸습니다. 화물 위주(12.5‰)로 잡았던 평산–세포와 신안주–강계를 일반열차 기준으로 바꿨습니다</td></tr>
<tr><td>기준 노선망</td><td>고속철도 외에는 기존 주요 간선 그림을 참조(2026-12-27)</td><td>간선 10개를 기준으로 2단계에서 하는 일을 정리했습니다. <a href="#trunk">기준 노선망</a></td></tr>
<tr><td>평양–남포–해주</td><td>일반철도로 구성(2026-12-27)</td><td>평남선·서해갑문선·은률선·황해청년선을 이어 직선화했습니다. <a href="#f">평양–남포–해주</a></td></tr>
<tr><td>신의주–만포</td><td>연결한다. 일반열차 확장 등으로(2026-12-27)</td><td>평북선(정주–청수)을 고치고 청수–만포를 일반철도로 새로 잇습니다. 2단계에서 하나뿐인 신설 구간입니다. <a href="#border">국경 철도</a></td></tr>
<tr><td>압록강–두만강</td><td>노반 공사, 현대화, 용량 확대를 기반으로(2026-12-27)</td><td>선형은 펴지 않습니다. 기존 선형 {ut:,.0f} km의 현황을 재고 작업 범위를 적었습니다. 협궤 백무선(백암–무산)은 표준궤로 개궤합니다. <a href="#border">국경 철도</a></td></tr>
<tr><td>남측 연결</td><td>서울역, 청량리역, 강릉역 포함(2026-12-27)</td><td>남측 선로의 경로와 연장을 실었습니다. 서울–개성은 고속전철로 적었고, 지도에 남측 고속전철 노선을 넣었습니다. <a href="#south">남측 연결</a></td></tr>
<tr><td>시기</td><td>장기계획(2026-12-26)</td><td>1단계가 끝난 다음 해부터 20년에 걸쳐 합니다(2026-12-27). 순서와 연차는 <a href="roadmap.html#p2">단계별 개발계획</a>에 있습니다. 1단계 사업비·공구에는 넣지 않았고 모두 개념 단계(G0)입니다</td></tr>
</tbody></table></div>
<p class="note">직선화의 정도는 정해진 것이 아니라 계산을 위해 잡은 가정입니다. "최대한"이라는 말에 따라 세 가지 가운데 가장 큰 것({ad['name']})을 채택했고, 사리원–평산·평산–세포·개성–평산은 그보다 큰 "{xl['name']}"를 채택했습니다. 허용 폭 5 km는 제가 잡은 값입니다. 경원선 고속전철의 기준(250 km/h, 일반·화물열차 겸용, 12.5‰), 서울–원산을 북측만 계산한 것, 평양에서 추가령구조곡으로 들어가는 길을 평산–세포(청년이천선)로 잡은 것, 청수–만포 신설 선형도 가정입니다.</p>

<h2 id="trunk">기준 노선망: 기존 주요 간선</h2>
<p class="sec-lead">고속전철이 아닌 일반철도는 지금 있는 주요 간선 10개를 기준으로 봅니다(2026-12-27 결정). 연장은 주신 "북한 철도 주요 노선" 그림에 적힌 값입니다.</p>
<div class="tw"><table class="p2"><thead><tr><th>간선</th><th>구간</th><th class="n">연장(km)</th><th>이 계획에서</th></tr></thead><tbody>
<tr><td>평의선</td><td>평양–신의주</td><td class="n">227.1</td><td>1단계 경의고속철도와 나란한 기존선. 일반·화물열차를 맡습니다. 2단계에서 손대지 않습니다</td></tr>
<tr><td>평부선</td><td>평양–개성</td><td class="n">202.1</td><td>평양–사리원은 그대로 씁니다. <a href="#h">사리원–평산</a>과 <a href="#i">개성–평산</a>은 직선화합니다(v0.3.27)</td></tr>
<tr><td>평라선</td><td>평양–고원–라진</td><td class="n">784.2</td><td>고원–라진은 1단계 동해선 축과 나란한 기존선. 평양–고원은 손대지 않습니다</td></tr>
<tr><td>만포선</td><td>순천–만포</td><td class="n">300.1</td><td>개천–강계는 <a href="#c">신안주–강계</a> 직선화, 강계–만포는 <a href="#border">국경 철도</a> 개량. 순천–개천은 손대지 않습니다</td></tr>
<tr><td>혜산만포청년선</td><td>만포–혜산</td><td class="n">249.1</td><td><a href="#border">국경 철도</a>: 선형을 두고 노반·현대화·용량 확대(자료에는 북부내륙선으로 나옵니다)</td></tr>
<tr><td>백두산청년선</td><td>길주–혜산</td><td class="n">139.4</td><td><a href="#d">길주–혜산</a> 직선화</td></tr>
<tr><td>함북선</td><td>청진–회령–남양–라진</td><td class="n">324.7</td><td>회령–두만강 쪽은 <a href="#border">국경 철도</a> 개량. 청진–회령은 손대지 않습니다</td></tr>
<tr><td>강원선</td><td>고원–평강</td><td class="n">145.1</td><td>평강–원산은 <a href="#b">서울–원산</a> 고속전철로 직선화. 원산–고원은 손대지 않습니다</td></tr>
<tr><td>금강산청년선</td><td>안변–감호</td><td class="n">119.4</td><td>1단계 동해선 축과 나란한 기존선. 2단계에서 손대지 않습니다</td></tr>
<tr><td>청년이천선</td><td>평산–세포</td><td class="n">141.3</td><td><a href="#a">평양–원산</a>의 평산–세포 직선화</td></tr>
</tbody></table></div>
<p class="note">그림의 연장과 OSM 철도망에서 잰 값은 잘 맞습니다(청년이천선 141.3 / {E.loc['P2-A'].exist_km:,.1f}, 백두산청년선 139.4 / {E.loc['P2-D'].exist_km:,.1f}, 혜산만포청년선 249.1 / {U[U.code == 'P2-E2'].iloc[0].length_km:,.1f} km).
간선 밖에서 이 계획이 다루는 것은 따로 요청하신 것들입니다: 신안주–개천(개천선), 평양–남포–해주(평남선·은률선 등), 평북선과 청수–만포 신설, 백무선 개궤, 삼지연선.
그림의 출처는 확인하지 못했습니다. 지도에서는 이 간선들을 굵은 검은 선으로 그렸습니다.</p>

<h2 id="sum">직선화하는 일곱 구간</h2>
<div class="tw"><table class="p2"><thead><tr><th>노선</th><th>기존선</th><th>쓰임</th><th class="n">기존 연장(km)</th><th class="n">직선화 뒤(km)</th><th class="n">새 노반(km)</th><th class="n">터널 후보(km)</th><th class="n">교량 후보(km)</th><th class="n">노반·궤도(조 원)</th><th class="n">사례 단가(조 원)</th></tr></thead><tbody>
{srow}</tbody></table></div>
<p class="note">새 노반은 기존선에서 {S['new_m']:.0f} m 넘게 벗어난 곳입니다. 터널 후보는 깎기 50 m 초과, 교량 후보는 쌓기 12 m 초과 구간이며(1단계와 같은 기준) 기존 터널·교량이 있는 자리도 들어 있습니다.
노반·궤도는 새 노반의 토공·교량·터널과 전 구간 궤도를 복선 공종 단가로 셈한 값이고 전력·신호·역·용지와 기존 노반 보강이 없습니다.
사례 단가는 중앙선 도담–영천 복선전철(기존 단선 선형개량, 145.1 km, 4조 3,413억 원)의 km당 {S['bench_eok_km']:,.0f}억 원을 연장에 곱한 값입니다.</p>

<h2 id="map2">지도</h2>
<iframe class="mapframe" src="map.html#phase2" title="2단계 장기계획: 기존선 직선화" loading="lazy"></iframe>
<p class="meta mapcap">주황색 점선이 직선화하는 일반열차 구간, 주황색 실선이 그대로 쓰는 평양–사리원, 보라색 점선이 고속전철(서울–원산과 서울–개성), 보라색 실선이 남측 고속전철, 주황색 긴 점·짧은 점 선이 새로 놓는 청수–만포입니다. 검은 선은 지금 있는 북측 철도입니다(v0.3.27에서 일반열차 구간의 색을 갈색에서 주황색으로 바꿨습니다). 중국 쪽 기존 철도는 회색 선, 국경은 잔 점선입니다. 파란 실선은 선형을 그대로 두는 국경 철도, 회색 실선은 남측 연결, 잔 점선은 선로가 끊긴 곳입니다. 바탕은 고도를 색으로 나타낸 지형도이고 커서를 올리면 그 자리의 고도가 나옵니다. <a href="map.html#phase2">전체 화면으로 열기</a></p>

{secs}
<h2 id="level">직선화 정도</h2>
<p class="sec-lead">기존선에서 얼마나 벗어나도 되는지(허용 폭)와 곡선반경을 바꿔 가며 견줬습니다. 많이 펼수록 짧아지고 곡선이 줄지만 새 노반과 터널·교량이 늘어납니다.</p>
{cmps}
<p class="note">서울–원산만 고속전철 기준(곡선반경 2,900 m)의 줄이 하나 더 있고 그것을 채택했습니다. 사리원–평산·평산–세포·개성–평산에는 허용 폭 5 km의 줄이 하나 더 있고 그것을 채택했습니다(v0.3.27). 시가지 안은 손대지 않으므로 시가지가 잦은 사리원–평산과 개성–평산은 허용 폭을 2 km 넘게 늘려도 선형이 더 바뀌지 않습니다. "기존선 그대로"는 지금 선형에 같은 종단 기준을 적용한 값입니다. 여기 나오는 터널·교량 후보는 대체로 이미 있는 터널·교량 자리이거나 지금 기울기가 기준보다 급한 곳입니다.
곡선이 들어갈 자리가 모자라면 꼭짓점을 더 줄이므로 실제로 벗어난 거리는 허용 폭보다 클 수 있습니다(표의 "가장 멀리 벗어난 곳"). 서울–원산은 선로가 없는 군사분계선–평강을 빼고 쟀습니다.</p>
<h3>긴 터널 후보(채택한 정도)</h3>
<div class="tw"><table><thead><tr><th>노선</th><th class="n">위치(km)</th><th class="n">연장(km)</th><th class="n">최대 토피(m)</th></tr></thead><tbody>{trow}</tbody></table></div>

<h2 id="border">압록강–두만강 국경 철도</h2>
<p class="sec-lead">신의주 쪽에서 압록강으로 가는 평북선(정주–청수)과 새로 잇는 청수–만포, 압록강 쪽(강계–만포–혜산–삼지연)과 두만강 쪽(무산–회령–남양–온성–두만강)의 기존선, 그리고 둘을 잇는 협궤 백무선(백암–무산)입니다. 수요가 적고 지형이 가장 험한 구간이라 <b>선형을 펴지 않고</b>, 지금 선형 위에서 노반 공사, 현대화, 용량 확대만 합니다.</p>
<div class="tw"><table class="p2"><thead><tr><th>구간</th><th>기존선</th><th class="n">연장(km)</th><th class="n">곧은 거리의 몇 배</th><th class="n">산지 비율</th><th class="n">반경 600 m 미만(km)</th><th class="n">가장 높은 곳(m)</th><th class="n">대·중하천 교차</th></tr></thead><tbody>
{urow}</tbody></table></div>
<div class="gap"><b>신의주–만포를 잇습니다: 청수–만포 {am['length_km']:,.1f} km 신설.</b> 지금 신의주에서 만포로 가려면 신안주·강계를 돌아 {am['now_km']:,.0f} km입니다. 압록강을 따라가는 선로는 평북선이 청수(수풍)에서 끝나 있습니다.
평북선 정주–청수는 다른 국경 철도처럼 선형을 두고 고치고, 청수–만포는 일반철도(곡선반경 {am['radius_m']:,.0f} m, 25‰)로 새로 놓습니다. 2단계에서 하나뿐인 신설입니다.
터널 후보 {am['tunnel_km']:,.1f} km({am['n_tunnel']}곳, 가장 긴 것 {am['longest_tunnel_km']:,.1f} km), 교량 후보 {am['bridge_km']:,.1f} km, 산지 비율 {am['mount_share']:.0%}이고, 지형 단가로 약 {am['cost_terrain_tn']:,.1f}조 원(예비비 포함, 1단계 사업비와 별도)입니다.
신의주에서는 정주까지 기존 평의선({am['sinuiju_jeongju_km']:,.1f} km)으로 간 뒤 평북선으로 갈아탑니다. 신의주에서 청수로 바로 가는 길(덕현선 연장)은 그리지 않았습니다.</div>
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

{jj_body}
<h2 id="south">남측 연결: 서울역, 청량리역, 강릉역</h2>
<p class="sec-lead">2단계 서울–원산은 남측 경원선으로 서울역·청량리역에 닿고, 1단계 동해선 축은 제진에서 남측 동해선으로 강릉역에 닿습니다. 남측 구간은 경로와 연장만 실었습니다.</p>
<div class="tw"><table class="p2"><thead><tr><th>구간</th><th>선로</th><th>상태</th><th class="n">연장(km)</th><th>이어지는 노선</th></tr></thead><tbody>
{srow2}</tbody></table></div>
<ul>
<li>연장은 OSM 철도망에서 잰 값입니다. 끊긴 두 구간(백마고지–군사분계선, 군사분계선–평강)은 곧은 선의 길이입니다.</li>
<li>남측 구간의 선로 용량, 서울 시내에서 수도권 전철과 선로를 함께 쓰는 문제, 화물열차가 다닐 수 있는지는 보지 않았습니다.</li>
<li>강릉–제진은 OSM에 건설 중으로 올라 있는 선로를 포함한 경로입니다. 실제 공사 진행 상황은 확인하지 않았습니다.</li>
<li><b>서울–개성은 고속전철입니다.</b> 지도에는 기존 경의선 자리를 따라 보라색 점선으로 그렸습니다. 남측 구간의 새 선형은 그리지 않았고, 1단계 시간표는 북측 구간만 다룹니다(<a href="lines.html#west">노선 상세</a>).</li>
<li>남측 고속전철(경부고속선·호남고속선·수서평택선)을 지도에 보라색 실선으로 넣었습니다. 사용자가 넣은 철도 자료(KOREA RAILROAD DB 2021.04)에서 뽑은 표시용 선입니다.</li>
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
<li><b>이번에 없는 것.</b> 개마고원 안쪽(장진·부전) 지선은 방법만 비교했고(<a href="#jangjin">함흥–장진</a>) 사업에 넣지 않았습니다. 삼지연–무산 직접 연결, 신천–해주 지름길, 평양–원산의 지름길은 없습니다. 평라선(평양–순천–고원)은 2단계에서 손대지 않습니다.</li>
</ul>
<p class="meta">개념계획 {version} · {date} · 자료: <a href="downloads/phase2_lines.csv">phase2_lines.csv</a> · <a href="downloads/phase2_tunnels.csv">phase2_tunnels.csv</a> · <a href="downloads/phase2_border.csv">phase2_border.csv</a> · <a href="downloads/phase2_lines.geojson">phase2_lines.geojson</a></p>
"""
    return body, f"<style>{CSS}{jj_css}</style>"
