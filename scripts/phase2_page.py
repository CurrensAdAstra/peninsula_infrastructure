"""2단계 장기계획 페이지: 평양–원산 화물선, 중앙 내륙 화물선, 개마고원 일반열차 접속.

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


def build(version, date):
    L = pd.read_csv(DATA / "phase2_lines.csv")
    T = pd.read_csv(DATA / "phase2_tunnels.csv")
    S = json.loads((DATA / "phase2_summary.json").read_text(encoding="utf-8"))
    A = L[L.adopted].set_index("code")
    a, b = A.loc["P2-A"], A.loc["P2-B"]
    acc = S["access"]
    x = S["cross"]
    lam_lab = {0.0: "최대한 직진(λ=0)", 0.3: "지형을 조금 따름(λ=0.3)", 1.0: "지형을 따름(λ=1)"}

    def cmp_rows(code):
        out = ""
        for r in L[L.code == code].itertuples():
            out += (f'<tr class="{"on" if r.adopted else ""}"><td>{lam_lab[r.lam]}{" — 채택" if r.adopted else ""}</td><td class="n">{r.length_km:,.1f}</td>'
                    f'<td class="n">{r.tunnel_km:,.1f}</td><td class="n">{r.bridge_km:,.1f}</td><td class="n">{r.longest_tunnel_km:,.1f}</td>'
                    f'<td class="n">{r.n_tunnel_ge10}곳</td><td class="n">{r.cost_civil_tn:,.2f}</td><td class="n">{r.cost_terrain_tn:,.2f}</td></tr>')
        return out

    def spec(r):
        return f"""<div class="tw"><table class="spec"><tbody>
<tr><th>구간</th><td>{r.ends}</td></tr>
<tr><th>쓰임</th><td>화물 위주 복선 전철. 여객열차도 다닐 수 있습니다</td></tr>
<tr><th>연장</th><td>{r.length_km:,.1f} km(두 끝을 곧게 이은 거리 {r.direct_km:,.1f} km)</td></tr>
<tr><th>최대 기울기</th><td>12.5‰(화물열차 기준)</td></tr>
<tr><th>최소 곡선반경</th><td>2,900 m</td></tr>
<tr><th>터널·교량 후보</th><td>터널 {r.tunnel_km:,.1f} km({r.n_tunnel}곳) · 교량 {r.bridge_km:,.1f} km. 연장의 {(r.tunnel_km + r.bridge_km) / r.length_km:.0%}</td></tr>
<tr><th>가장 긴 터널 후보</th><td>{r.longest_tunnel_km:,.1f} km. 10 km를 넘는 후보 {r.n_tunnel_ge10}곳({r.tunnel_ge10_km:,.1f} km)</td></tr>
<tr><th>대·중하천 교차</th><td>{r.x_large}곳 · {r.x_medium}곳</td></tr>
<tr><th>화물열차 소요시간</th><td>약 {r.freight_min:,.0f}분(평균 {S['v_freight']:.0f} km/h로 가정)</td></tr>
<tr><th>공사비(철도만)</th><td>노반·궤도 {r.cost_civil_tn:,.2f}조 원(공종 단가, 대안 비교용) · 지형 단가로는 {r.cost_terrain_tn:,.2f}조 원(예비비 포함)</td></tr>
<tr><th>비고</th><td>{r.note}</td></tr>
</tbody></table></div>"""

    top = T.sort_values("length_km", ascending=False).head(6)
    trow = "".join(f"<tr><td>{A.loc[r.code, 'name']}</td><td>{r.leg}</td><td class='n'>{r.from_km:,.1f}–{r.to_km:,.1f}</td><td class='n'>{r.length_km:,.1f}</td><td class='n'>{r.cover_max_m:,.0f}</td></tr>" for r in top.itertuples())
    arow = "".join(f"<tr><td>{q['name']}</td><td class='n'>{q['length_km']:,.1f}</td><td>{q['link']}</td></tr>" for q in acc)
    new_km = a.length_km + b.length_km
    body = f"""
<h1>2단계 장기계획: 화물선과 개마고원 접속</h1>
<p class="lead">1단계(경의고속철도·동해선 축)가 끝난 뒤를 내다본 <b>장기계획</b>입니다. 동서를 잇는 평양–원산 화물선과 가운데를 남북으로 가는 중앙 내륙 화물선을 새로 놓고,
개마고원은 기존 일반철도를 고쳐 일반열차로 닿게 합니다. 1단계의 기본 사업비·공구·일정에는 들어 있지 않습니다.</p>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#decide">정한 것</a><a href="#map2">지도</a><a href="#a">평양–원산 화물선</a><a href="#b">중앙 내륙 화물선</a><a href="#straight">직진의 값</a><a href="#kaema">개마고원</a><a href="#limits">한계와 남은 일</a></nav>

<div class="p2k">
<div><b>{new_km:,.0f} km</b><span>새로 놓는 화물선 2개 노선</span></div>
<div><b>{a.tunnel_km + b.tunnel_km:,.0f} km</b><span>터널 후보(연장의 {(a.tunnel_km + b.tunnel_km) / new_km:.0%})</span></div>
<div><b>{a.cost_terrain_tn + b.cost_terrain_tn:,.1f}조 원</b><span>지형 단가로 본 철도 공사비(예비비 포함, 1단계 사업비와 별도)</span></div>
<div><b>{sum(q['length_km'] for q in acc):,.0f} km</b><span>개마고원 접속에 쓰는 기존선(개량 대상)</span></div>
</div>

<h2 id="decide">정한 것</h2>
<div class="tw"><table><thead><tr><th>항목</th><th>결정(2026-12-26)</th><th>이 계획에서 한 일</th></tr></thead><tbody>
<tr><td>평양–원산</td><td>화물 위주, 최대한 직진</td><td>두 도시 외곽의 기존선 역을 곧게 잇는 선형을 그렸습니다. 기울기 12.5‰</td></tr>
<tr><td>중간 세로 축</td><td>화물 위주, 최대한 직진</td><td>군사분계선(경원선)–평강–강계–만포를 곧게 잇는 선형을 그렸습니다. 기울기 12.5‰</td></tr>
<tr><td>개마고원</td><td>일반열차로 접속할 수 있어야 함</td><td>새 선로 대신 기존 일반철도(만포–혜산, 혜산–길주)를 고쳐 두 화물선·동해선 축과 잇습니다</td></tr>
<tr><td>시기</td><td>장기계획</td><td>1단계 사업비·공구·3교대 일정에 넣지 않았습니다. 모든 선은 개념 단계(G0)입니다</td></tr>
</tbody></table></div>
<p class="note">경유지는 결정된 것이 아니라 계산을 위해 잡은 가정입니다. 평양–원산은 력포와 세길(도시 바깥의 기존선 역), 중간 세로 축은 평강·강계·만포입니다. 경유지가 바뀌면 다시 계산합니다.</p>

<h2 id="map2">지도</h2>
<iframe class="mapframe" src="map.html#phase2" title="2단계 장기계획 구상선" loading="lazy"></iframe>
<p class="meta mapcap">붉은 점선이 새로 놓는 화물선, 갈색 점선이 개마고원 접속에 쓰는 기존선입니다. 바탕은 고도를 색으로 나타낸 지형도이고 커서를 올리면 그 자리의 고도가 나옵니다. <a href="map.html#phase2">전체 화면으로 열기</a></p>

<h2 id="a">평양–원산 화물선</h2>
<p class="sec-lead">서해안 축과 동해안 축을 잇습니다. 지금은 평양에서 원산까지 평라선·강원선으로 순천·양덕·고원을 돌아가야 합니다.</p>
{spec(a)}

<h2 id="b">중앙 내륙 화물선</h2>
<p class="sec-lead">두 해안 축 사이를 남북으로 지나 압록강의 만포까지 갑니다. 남쪽은 경원선(서울–철원)에 이어집니다.
평양–원산 화물선과는 {x['near']}에서 {x['near_km']:.0f} km 떨어진 곳(북위 {x['lat']:.3f}°, 동경 {x['lon']:.3f}°)에서 만납니다. 원산에서 서쪽으로 약 {a.length_km - x['a_km']:,.0f} km입니다.</p>
{spec(b)}

<h2 id="straight">직진의 값</h2>
<p class="sec-lead">"최대한 직진"으로 정했으므로 지형을 따지지 않고 곧게 간 선(λ=0)을 채택했습니다. 산을 돌아가는 선과 견주면 아래와 같습니다.</p>
<h3>평양–원산 화물선</h3>
<div class="tw"><table class="p2"><thead><tr><th>선형</th><th class="n">연장(km)</th><th class="n">터널 후보(km)</th><th class="n">교량 후보(km)</th><th class="n">최장 터널(km)</th><th class="n">10 km 초과</th><th class="n">노반·궤도(조 원)</th><th class="n">지형 단가(조 원)</th></tr></thead><tbody>
{cmp_rows("P2-A")}</tbody></table></div>
<h3>중앙 내륙 화물선</h3>
<div class="tw"><table class="p2"><thead><tr><th>선형</th><th class="n">연장(km)</th><th class="n">터널 후보(km)</th><th class="n">교량 후보(km)</th><th class="n">최장 터널(km)</th><th class="n">10 km 초과</th><th class="n">노반·궤도(조 원)</th><th class="n">지형 단가(조 원)</th></tr></thead><tbody>
{cmp_rows("P2-B")}</tbody></table></div>
<p class="note">터널 후보는 깎기 50 m 초과, 교량 후보는 쌓기 12 m 초과 구간입니다(1단계와 같은 기준). 노반·궤도 공사비에는 전력·신호·역·용지가 없습니다.</p>
<h3>긴 터널 후보(채택 선형)</h3>
<div class="tw"><table><thead><tr><th>노선</th><th>구간</th><th class="n">위치(km)</th><th class="n">연장(km)</th><th class="n">최대 토피(m)</th></tr></thead><tbody>{trow}</tbody></table></div>
<div class="gap"><b>곧게 가면 초장대터널이 생깁니다.</b> 채택 선형에는 10 km를 넘는 터널 후보가 {a.n_tunnel_ge10 + b.n_tunnel_ge10}곳 있고 가장 긴 것은 {max(a.longest_tunnel_km, b.longest_tunnel_km):,.1f} km입니다.
1단계에서 쓴 터널 단가(km당 194억 원)는 10 km 미만 터널의 값이라 이런 터널에는 맞지 않고, 위 공사비는 낮게 잡혀 있습니다.
1단계에서는 TBM을 쓰지 않고 발파 굴착(NATM)만 하기로 했는데, 20 km가 넘는 터널을 그 방식으로 팔 수 있는지는 따로 봐야 합니다.</div>

<h2 id="kaema">개마고원: 일반열차 접속</h2>
<p class="sec-lead">개마고원에는 새 선로를 놓지 않고, 지금 있는 표준궤 일반철도를 고쳐 씁니다. 두 선이 혜산에서 만나 고원 북쪽을 동서로 잇습니다.</p>
<div class="tw"><table><thead><tr><th>기존선</th><th class="n">연장(km)</th><th>새 망과 만나는 곳</th></tr></thead><tbody>{arow}</tbody></table></div>
<ul>
<li>연장은 OSM 철도망에서 잰 값입니다. 개량 범위와 비용은 계산하지 않았습니다.</li>
<li>고원 안쪽(장진·부전 방면)으로 들어가는 기존 지선은 조사하지 않았습니다. 궤간과 상태를 확인한 뒤 개량 대상에 넣을지 정합니다.</li>
<li>강계에서 고원을 가로질러 함흥·단천 쪽으로 가는 새 일반철도는 이번에 그리지 않았습니다.</li>
</ul>

<h2 id="limits">한계와 남은 일</h2>
<ul>
<li><b>수요를 보지 않았습니다.</b> 화물 물동량과 여객 수요 추정이 없습니다. 장기계획으로 둔 이유이기도 합니다.</li>
<li><b>도로는 없습니다.</b> 1단계와 달리 철도만 계산했습니다. 고속도로를 함께 놓을지는 정하지 않았습니다.</li>
<li><b>도시 구간.</b> 중앙 내륙 화물선은 평강·강계·만포역을 지나며 시가지를 {b.town_km:,.1f} km 지납니다(평양–원산 화물선 {a.town_km:,.1f} km). 1단계처럼 도시 안에서 기존 철도 자리를 쓰는 처리를 아직 하지 않았습니다.</li>
<li><b>수면을 보지 않았습니다.</b> 호수·저수지 자료는 1단계 선형 둘레만 받아 두었습니다. 2단계 선형이 수면을 지나는지는 확인하지 않았습니다.</li>
<li><b>남쪽 연결.</b> 경원선은 백마고지역에서 끊겨 있습니다. 백마고지–군사분계선 복원과 남측 구간의 화물 수송 능력은 남측 사업으로 따로 봐야 합니다.</li>
<li><b>국경.</b> 만포의 국경역·통관 시설과 중국 쪽 접속은 들어 있지 않습니다.</li>
<li><b>기존선.</b> 두 화물선의 끝은 기존선에 붙습니다. 1단계와 마찬가지로 기존선 개량비는 없습니다.</li>
</ul>
<p class="meta">개념계획 {version} · {date} · 자료: <a href="downloads/phase2_lines.csv">phase2_lines.csv</a> · <a href="downloads/phase2_tunnels.csv">phase2_tunnels.csv</a> · <a href="downloads/phase2_lines.geojson">phase2_lines.geojson</a></p>
"""
    return body, f"<style>{CSS}</style>"
