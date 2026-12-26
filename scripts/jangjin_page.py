"""2단계 페이지에 끼우는 절: 함흥–장진(장진선) 황초령 오르막의 방법 비교(검토용, 채택 아님).

입력  data/jangjin_options.csv, data/jangjin_profiles.json (10_jangjin.py)
출력  section() → (HTML 조각, CSS). 자료가 없으면 ("", "")
"""
from __future__ import annotations

import json

import pandas as pd

from common import DATA

COL = {"a25": "#00897b", "a35": "#c026d3", "rack": "#ea580c"}      # validate_palette.js(light) 통과
EXC = "#6b7480"
CSS = """
.jj{border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:1em 0;position:relative}
.jj svg{width:100%;height:auto;display:block}
.jj .lg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13.5px;margin:0 0 4px 4px}
.jj .lg i{display:inline-block;width:18px;height:0;border-top:3px solid;vertical-align:middle;margin-right:6px}
.jj .tip{position:absolute;pointer-events:none;background:#fff;border:1px solid var(--line);border-radius:6px;padding:6px 9px;font-size:12.5px;line-height:1.5;box-shadow:0 1px 4px rgba(0,0,0,.15);display:none;white-space:nowrap}
.jj .tip i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}
"""


def chart(P, ex, names):
    W, H, ml, mr, mt, mb = 860, 336, 52, 16, 28, 38
    xmax = max(max(v["km"]) for v in P.values())
    xmax = 5 * (int(xmax / 5) + 1)
    ymax = 1400
    X = lambda k: ml + (W - ml - mr) * k / xmax
    Y = lambda z: mt + (H - mt - mb) * (1 - z / ymax)
    g = "".join(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(z):.1f}" y2="{Y(z):.1f}" stroke="#e6eaee"/><text x="{ml - 6}" y="{Y(z) + 4:.1f}" text-anchor="end" font-size="11.5" fill="#5f6b76">{z:,}</text>' for z in range(0, ymax + 1, 200))
    g += "".join(f'<text x="{X(k):.1f}" y="{H - mb + 16}" text-anchor="middle" font-size="11.5" fill="#5f6b76">{k}</text>' for k in range(0, xmax + 1, 5))
    g += f'<text x="{(ml + W - mr) / 2}" y="{H - 4}" text-anchor="middle" font-size="12" fill="#5f6b76">영광역에서 잰 거리(km, 선형마다 따로)</text><text x="8" y="13" font-size="12" fill="#5f6b76">높이(m)</text>'
    path = lambda v: "M" + " L".join(f"{X(k):.1f},{Y(z):.1f}" for k, z in zip(v["km"], v["z"]))
    e = P["기존선"]
    s = f'<path d="{path(e)}" fill="none" stroke="{EXC}" stroke-width="2" stroke-dasharray="5 4"/>'
    for key, nm in names.items():
        s += f'<path d="{path(P[nm])}" fill="none" stroke="{COL[key]}" stroke-width="2"/>'
    # 강삭 구간 표시
    k0, k1 = ex["km"]["보장"], ex["km"]["황초령"]
    s += (f'<rect x="{X(k0):.1f}" y="{Y(ex["z"]["황초령"]):.1f}" width="{X(k1) - X(k0):.1f}" height="{Y(ex["z"]["보장"]) - Y(ex["z"]["황초령"]):.1f}" fill="{EXC}" opacity=".12"/>'
          f'<text x="{X(k1) + 6:.1f}" y="{Y(ex["z"]["황초령"]) - 8:.1f}" font-size="12" fill="#191919">황초령 {ex["z"]["황초령"]:,} m</text>'
          f'<text x="{X(k1) + 8:.1f}" y="{Y(ex["z"]["보장"]) + 4:.1f}" font-size="12" fill="#191919">보장 {ex["z"]["보장"]:,} m</text>'
          f'<text x="{X(k1) + 8:.1f}" y="{Y(ex["z"]["보장"]) + 20:.1f}" font-size="12" fill="#5f6b76">회색 띠: 강삭 구간</text>')
    lg = f'<span><i style="border-top-style:dashed;border-color:{EXC}"></i>기존 장진선 자리의 땅 높이</span>' + "".join(f'<span><i style="border-color:{COL[k]}"></i>{n}</span>' for k, n in names.items())
    data = dict(x0=ml, x1=W - mr, xmax=xmax, W=W, s=[dict(n="기존선 자리", c=EXC, km=e["km"], z=e["z"])] + [dict(n=n, c=COL[k], km=P[n]["km"], z=P[n]["z"]) for k, n in names.items()])
    js = """<script>(function(){const D=__D__,box=document.getElementById('jjc'),svg=box.querySelector('svg'),tip=box.querySelector('.tip'),cur=svg.querySelector('.cur');
svg.addEventListener('mousemove',ev=>{const r=svg.getBoundingClientRect(),x=(ev.clientX-r.left)/r.width*D.W;if(x<D.x0||x>D.x1){tip.style.display='none';cur.setAttribute('opacity',0);return;}
const km=(x-D.x0)/(D.x1-D.x0)*D.xmax;cur.setAttribute('x1',x);cur.setAttribute('x2',x);cur.setAttribute('opacity',1);
let h='<b>'+km.toFixed(1)+' km</b>';D.s.forEach(s=>{if(km>s.km[s.km.length-1])return;let i=0;while(i<s.km.length-1&&s.km[i+1]<km)i++;h+='<br><i style="background:'+s.c+'"></i>'+s.n+' '+s.z[i].toLocaleString()+' m';});
tip.innerHTML=h;tip.style.display='block';const bx=box.getBoundingClientRect();let l=ev.clientX-bx.left+14;if(l+tip.offsetWidth>bx.width-8)l=ev.clientX-bx.left-tip.offsetWidth-14;tip.style.left=l+'px';tip.style.top=(ev.clientY-bx.top+12)+'px';});
svg.addEventListener('mouseleave',()=>{tip.style.display='none';cur.setAttribute('opacity',0);});})();</script>""".replace("__D__", json.dumps(data, ensure_ascii=False))
    return (f'<div class="jj" id="jjc"><div class="lg">{lg}</div><svg viewBox="0 0 {W} {H}" role="img" aria-label="영광–고토 종단: 기존 장진선 자리의 땅 높이와 세 가지 선형의 선로 높이">{g}{s}'
            f'<line class="cur" y1="{mt}" y2="{H - mb}" stroke="#191919" stroke-width="1" opacity="0"/></svg><div class="tip"></div></div>{js}')


def section():
    f = DATA / "jangjin_options.csv"
    if not f.exists():
        return "", ""
    O = pd.read_csv(f).set_index("key")
    J = json.loads((DATA / "jangjin_profiles.json").read_text(encoding="utf-8"))
    ex, sp = J["exist"], J["spiral"]
    s25 = next(q for q in sp if q["grade_permil"] == 25 and q["radius_m"] == 300)
    s35 = next(q for q in sp if q["grade_permil"] == 35 and q["radius_m"] == 300)
    names = {k: O.loc[k, "name"] for k in ("a25", "a35", "rack")}

    def row(k):
        r = O.loc[k]
        st = (r.tunnel_km + r.bridge_km) / r.length_km
        return (f'<tr><td><b>{r["name"]}</b></td><td class="n">{r.max_grade_permil:g}‰</td><td class="n">{r.length_km:,.1f}</td><td class="n">{r.tunnel_km:,.1f}<small> · {int(r.n_tunnel)}곳</small></td><td class="n">{r.longest_tunnel_km:,.1f}</td>'
                f'<td class="n">{r.bridge_km:,.1f}</td><td class="n">{st:.0%}</td><td class="n">{r.cost_civil_tn:,.2f}</td><td class="n">약 {r.run_min:.0f}분</td></tr>')

    a25, a35, rk = O.loc["a25"], O.loc["a35"], O.loc["rack"]
    body = f"""
<h2 id="jangjin">함흥–장진: 황초령을 오르는 방법(검토)</h2>
<p class="sec-lead">개마고원 안쪽으로 들어가는 장진선(영광–사수, 협궤 762 mm)은 보장–황초령 {ex['incline_km']:g} km에서 {ex['incline_rise_m']:,} m를 강삭(쇠줄로 끌어 올리는 비탈)으로 오릅니다.
이 높이 차를 또아리굴 말고 어떤 방법으로 넘을 수 있는지 비교했습니다. <b>채택한 것은 없습니다.</b> 2단계 사업에도 넣지 않았습니다.</p>
<div class="p2k">
<div><b>{ex['z']['영광']:,} → {ex['z']['고토']:,} m</b><span>영광역에서 고토역까지 올라야 하는 높이({ex['z']['고토'] - ex['z']['영광']:,} m). 기존선으로 {ex['length_km']:g} km</span></div>
<div><b>평균 {ex['incline_avg_permil']:,}‰</b><span>강삭 구간(보장–황초령)의 기울기. 500 m 구간으로는 {ex['incline_max_permil']:,}‰까지</span></div>
<div><b>{s25['loops']:g}바퀴</b><span>또아리굴만으로 25‰를 지키려면 반경 300 m 굴을 도는 횟수</span></div>
<div><b>{a25.length_km:g} km</b><span>25‰ 굽이 선형의 영광–고토 연장. 터널 후보 {a25.tunnel_km:g} km</span></div>
</div>
<h3>왜 또아리굴만으로는 어려운가</h3>
<ul>
<li>기존선은 영광에서 {ex['steep_from_km']:g} km 지점(높이 {ex['steep_from_z']:,} m)부터 급해집니다. 여기서 고토({ex['z']['고토']:,} m)까지 {s25['rise_m']:,} m를 올라야 하는데 선로 길이는 {s25['horiz_km']:g} km뿐입니다.</li>
<li>25‰로 {s25['rise_m']:,} m를 오르려면 선로가 {s25['need_km']:g} km 있어야 합니다. 모자라는 {s25['extra_km']:g} km를 제자리에서 도는 굴로 채우면 반경 300 m 또아리굴(한 바퀴에 {s25['rise_per_loop_m']:g} m 오름)이 <b>{s25['loops']:g}바퀴</b> 필요합니다. 35‰로 잡아도 {s35['loops']:g}바퀴입니다.</li>
<li>국내 또아리굴(죽령, 솔안 등)은 한 곳에서 한 바퀴 안팎을 돕니다. 같은 비탈에 여러 바퀴를 겹쳐 넣는 것은 굴과 굴 사이 암반 두께, 환기, 긴 연속 오르막의 제동 문제로 현실적이지 않다고 봅니다. 이 판단은 제 의견이고 설계 검토를 거친 것이 아닙니다.</li>
<li>영광–고토 전체로 보면 평균 기울기가 {ex['avg_permil_all']:g}‰입니다. 골짜기 바닥을 따라가다 끝에서 한꺼번에 오르는 대신, <b>아래쪽부터 산허리를 타고 꾸준히 오르면</b> 25‰ 선형이 성립합니다. 아래의 굽이 선형이 그 방법입니다.</li>
</ul>
<h3>세 가지 방법</h3>
{chart(J['profiles'], ex, names)}
<div class="tw"><table class="p2"><thead><tr><th>방법</th><th class="n">최대 기울기</th><th class="n">영광–고토(km)</th><th class="n">터널 후보(km)</th><th class="n">가장 긴 터널(km)</th><th class="n">교량 후보(km)</th><th class="n">구조물 비율</th><th class="n">노반·궤도(조 원)</th><th class="n">오르는 시간</th></tr></thead><tbody>
<tr><td>지금: 강삭 구간이 있는 협궤</td><td class="n">{ex['incline_max_permil']:,}‰</td><td class="n">{ex['length_km']:,.1f}</td><td class="n">–</td><td class="n">–</td><td class="n">–</td><td class="n">–</td><td class="n">–</td><td class="n">조사 못 함</td></tr>
{row('a25')}{row('a35')}{row('rack')}
<tr><td>또아리굴만(25‰, 반경 300 m)</td><td class="n">25‰</td><td class="n">{ex['length_km'] + s25['extra_km']:,.1f}</td><td class="n">{s25['extra_km']:,.1f} 이상<small> · {s25['loops']:g}바퀴</small></td><td class="n">{s25['extra_km']:,.1f}</td><td class="n">–</td><td class="n">–</td><td class="n">선형 없음</td><td class="n">–</td></tr>
</tbody></table></div>
<ul>
<li><b>점착식 25‰ 굽이 선형.</b> 2단계의 다른 일반철도와 기준이 같아 일반열차와 화물열차가 그대로 올라갑니다. {a25.length_km:g} km 가운데 {a25.full_grade_km:g} km가 25‰ 오르막이고, 방향을 바꾼 각도를 모두 더하면 {a25.turn_deg:,.0f}°(한 바퀴의 {a25.loops:g}배)입니다. 기존선에서 가장 멀리 {a25.dev_max_km:g} km 벗어납니다.</li>
<li><b>점착식 35‰ 굽이 선형.</b> {a35.length_km:g} km로 짧아지고 터널이 {a25.tunnel_km - a35.tunnel_km:,.1f} km 줄어듭니다. 35‰는 전동차 위주의 기울기라 무거운 화물열차는 끌 수 있는 무게가 줄어듭니다.</li>
<li><b>톱니궤도(최대 120‰).</b> 기존선 1.5 km 안에서 찾았습니다. {rk.length_km:g} km 가운데 톱니 구간이 {rk.rack_km:g} km이고 터널은 {rk.tunnel_km:g} km뿐입니다. 톱니 구간은 시속 30 km로 가정했고, 톱니 장치가 달린 전용 차량이 필요합니다. 톱니 레일과 전용 차량 값은 공사비에 없습니다.</li>
<li><b>고원 구간.</b> 고토에서 장진·사수까지 {ex['plateau_km']:g} km는 높이 {ex['z_jangjin']:,}~{ex['z']['고토']:,} m의 완만한 기존선입니다. 함흥–영광은 기존선으로 {ex['hamhung_yonggwang_km']:g} km입니다.</li>
</ul>
<div class="gap"><b>제 의견.</b> 일반열차가 갈아타지 않고 장진까지 들어가는 것이 목적이면 25‰ 굽이 선형이 맞습니다. 다만 {a25.length_km:g} km의 {(a25.tunnel_km + a25.bridge_km) / a25.length_km:.0%}가 터널·교량이라, 수요가 작으면 톱니궤도가 공사비가 가장 적습니다.
수요를 보지 않았으므로 어느 것도 채택하지 않았습니다. 부전호로 가는 신흥선(송흥–부전령)도 같은 강삭 구간이 있어 같은 문제를 안고 있습니다.</div>
<p class="note">선형은 기존선 {J['corridor_m'] / 1000:g} km 안의 표고 격자({J['cell_m']:g} m) 위에서 방향과 선로 높이를 함께 따지는 최소비용 탐색으로 찾았습니다. 한 걸음에 방향을 18~27°까지만 바꿀 수 있게 해 곡선반경 약 500 m 이상에 해당합니다.
터널·교량 후보 기준은 1단계와 같고(깎기 50 m 초과, 쌓기 12 m 초과), 선로가 땅속 300 m보다 깊이 들어가지 못하게 했습니다. 공사비는 1단계의 복선 공종 단가를 그대로 쓴 값이라 단선으로 지으면 줄어듭니다.
곡선에 따른 기울기 보정, 산허리의 옆 비탈과 지질, 눈과 얼음, 기존 협궤 구조물의 상태는 보지 않았습니다. 탐색은 최적에서 30%까지 벗어날 수 있는 방식입니다. 오르는 시간은 점착 구간 시속 70 km를 가정한 어림입니다.</p>
"""
    return body, CSS
