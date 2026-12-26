"""선형 공구 페이지: site/lots.html(목록)과 site/lot-<공구>.html(공구별 상세).

입력: data/lot_register.csv, lot_structures.csv, lot_crossings.csv, adopted_points_100m.csv(03b·03c),
      gis/lot_maps/<공구>.svg(04b)
07_build_site.py가 불러 쓴다.
"""
from __future__ import annotations

import html as H
import importlib.util
import json
from pathlib import Path

import pandas as pd

from common import DATA
from lines_page import AXIS_COLOR, PROFILE_JS, STRUCT_COLOR

_spec = importlib.util.spec_from_file_location("m03c", Path(__file__).resolve().parent / "03c_lots.py")
m03c = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m03c)
UNIT, TARGET_KM = m03c.UNIT, m03c.TARGET_KM

AX = {"서부": dict(id="west", title="경의고속철도", code="K1", vmax=350, grade_lim=12.5, grade_lab="12.5‰",
                 r_min="6,100 m", r_std=6100, std="복선 고속철도(밤에는 화물)"),
      "동부": dict(id="east", title="동해선 축", code="K3", vmax=260, grade_lim=12.5, grade_lab="12.5‰",
                 r_min="2,900 m", r_std=2900, std="복선 고속철도(260 km/h, 여객·화물)")}
TYPE_NOTE = [("토공 위주", "터널·교량 후보가 연장의 10% 미만"), ("일반", "터널·교량 후보 10~25%"),
             ("터널·교량 혼합", "터널·교량 후보 합계 25% 이상(둘 다 25% 미만이거나 둘 다 25% 이상)"),
             ("터널 집중", "터널 후보만 25% 이상"), ("교량 집중", "교량 후보만 25% 이상")]

CSS = """
.lt-sec{border-top:1px solid var(--line);margin-top:34px;padding-top:6px}
.lt-sec h2{font-size:24px;margin:.4em 0 .1em}
.lt-sub{color:var(--ink2);font-size:14px;margin:0 0 10px}
.kpis.k5{grid-template-columns:repeat(auto-fit,minmax(165px,1fr))}
.kpis.k5 .kpi .v{font-size:25px}
.crumb{font-size:13.5px;color:var(--ink2);margin:0 0 6px}
.crumb a{color:var(--ink2)}
.pn{display:flex;justify-content:space-between;gap:10px;margin:14px 0;font-size:14px}
.pn a,.pn span{border:1px solid var(--line);border-radius:8px;padding:7px 12px;text-decoration:none;color:var(--ink)}
.pn a:hover{border-color:#9fb2c3;background:#fafcfd}
.pn span{color:#b3bcc5}
.pn small{display:block;color:var(--ink2);font-size:12px}
.tag{display:inline-block;font-size:11.5px;border-radius:4px;padding:1px 6px;margin-left:6px;border:1px solid var(--line);color:var(--ink2);font-weight:400;vertical-align:middle}
.lg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:12.5px;color:var(--ink2);margin:6px 0}
.lg b{display:inline-block;width:18px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.bars{position:relative;margin:8px 0 4px}
.bars a.row{display:grid;grid-template-columns:minmax(170px,330px) 1fr 130px;gap:10px;align-items:center;padding:3px 4px;border-radius:6px;
  color:inherit;text-decoration:none;font-size:13px}
.bars a.row:hover{background:#f3f6f9}
.bars .nm{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bars .nm b{font-variant-numeric:tabular-nums;margin-right:6px}
.bars .bar{display:flex;gap:2px;height:14px}
.bars .bar i{display:block;height:100%}
.bars .bar i:first-child{border-radius:4px 0 0 4px}.bars .bar i:last-child{border-radius:0 4px 4px 0}
.bars .bar i:only-child{border-radius:4px}
.bars .v{text-align:right;color:var(--ink2);font-variant-numeric:tabular-nums;font-size:12.5px;white-space:nowrap}
.bars .legsep{font-size:12px;color:var(--ink2);margin:10px 4px 2px;border-bottom:1px dashed var(--line)}
.bars .ax{display:grid;grid-template-columns:minmax(170px,330px) 1fr 130px;gap:10px;padding:0 4px;font-size:11.5px;color:var(--ink2)}
.bars .ax div{position:relative;height:16px}
.bars .ax div span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.bars .ax div span:first-child{transform:none}
td.n,td a.id{white-space:nowrap}
.btip{position:fixed;pointer-events:none;background:#fff;border:1px solid var(--line);border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.08);
  padding:7px 10px;font-size:12.5px;line-height:1.5;display:none;z-index:9;max-width:300px}
.btip .t{font-weight:700}
.tw{overflow-x:auto}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:6px 28px}
.std{display:grid;grid-template-columns:max-content 1fr;gap:4px 14px;font-size:14px;margin:6px 0 12px}
.std dt{color:var(--ink2)} .std dd{margin:0}
.fig{margin:12px 0}
.fig img{width:100%;border:1px solid var(--line);border-radius:8px;display:block}
.fig figcaption{font-size:12.5px;color:var(--ink2);margin-top:4px}
.prof{position:relative;border:1px solid var(--line);border-radius:10px;padding:10px 10px 4px;margin:10px 0}
.prof svg{display:block;width:100%;height:300px;touch-action:none}
.prof .tip{position:absolute;pointer-events:none;background:#fff;border:1px solid var(--line);border-radius:8px;
  box-shadow:0 2px 8px rgba(0,0,0,.08);padding:7px 10px;font-size:12.5px;line-height:1.45;display:none;min-width:170px}
.prof .tip .t{font-weight:700;margin-bottom:2px}
.note{font-size:12.5px;color:var(--ink2)}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px}
tr.tot td{font-weight:700;border-top:1.5px solid var(--th)}
td a.id{font-weight:700;text-decoration:none}
"""

BAR_JS = r"""
(function(){const tip=document.querySelector('.btip');if(!tip)return;
document.querySelectorAll('.bars a.row').forEach(r=>{
  function show(ev){tip.innerHTML=r.dataset.tip;tip.style.display='block';
    const w=tip.offsetWidth,h=tip.offsetHeight;let x=ev.clientX+14,y=ev.clientY+14;
    if(x+w>innerWidth-8)x=ev.clientX-w-14;if(y+h>innerHeight-8)y=ev.clientY-h-14;tip.style.left=x+'px';tip.style.top=y+'px';}
  r.addEventListener('pointermove',show);r.addEventListener('pointerleave',()=>tip.style.display='none');
  r.addEventListener('focus',()=>{const b=r.getBoundingClientRect();show({clientX:b.left+260,clientY:b.top});});
  r.addEventListener('blur',()=>tip.style.display='none');});})();
"""


from pyproj import Transformer
UTM = Transformer.from_crs(4326, 32652, always_xy=True)


def load():
    reg = pd.read_csv(DATA / "lot_register.csv").fillna("")
    st = pd.read_csv(DATA / "lot_structures.csv")
    xs = pd.read_csv(DATA / "lot_crossings.csv").fillna("")
    pts = pd.read_csv(DATA / "adopted_points_100m.csv")
    pts["abs_km"] = 0.0
    for axis in pts.axis.unique():
        off = 0.0
        for leg in pts[pts.axis == axis].leg.drop_duplicates():
            m = (pts.axis == axis) & (pts.leg == leg)
            pts.loc[m, "abs_km"] = off + pts.loc[m, "ch_km"]
            off += float(pts.loc[m, "ch_km"].max())
    return reg, st, xs, pts


_FAC = None


_STN = None


def mid_stn(lot_id):
    """이 공구 안에 둔 중간역 [(이름, km, 시가지 거리)]. 경유역은 공구 끝에 있어 따로 다룬다."""
    global _STN
    if _STN is None:
        f = DATA / "station_register.csv"
        _STN = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["lot_id", "kind", "name", "km", "city_dist_km"])
    g = _STN[(_STN.lot_id == lot_id) & (_STN.kind == "중간역")]
    return [(q.name, float(q.km), float(q.city_dist_km)) for q in g.itertuples()]


def fac_text(lot_id):
    """이 공구에 놓인 변전소·구분소·관리소(03d). 파일이 없으면 빈 값."""
    global _FAC
    if _FAC is None:
        f = DATA / "facility_register.csv"
        _FAC = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["lot_id"])
    g = _FAC[_FAC.lot_id == lot_id]
    if not len(g):
        return "없음"
    return " · ".join(f"{q.name if q.kind in ('변전소', '관리소') else q.kind}({q.facility_id}, {q.km:,.1f} km)" for q in g.itertuples())


def lot_name(r):
    """공구 이름(예: 광명공구)."""
    return r.lot_name


def lot_span(r):
    return f"{r.from_name} – {r.to_name}"


def lot_href(lot_id):
    return f"lot-{lot_id}.html"


def eok(v):
    return f"{v:,.0f}"


def leg_disp(leg):
    return "–".join(m03c.DISP.get(x, x) for x in leg.split("–"))


# ------------------------------------------------------------------ 목록 페이지
def _bars(g, col):
    mx = g.length_km.max()
    out, last = [], None
    for r in g.itertuples():
        if r.leg != last:
            lg = g[g.leg == r.leg]
            out.append(f'<div class="legsep">{H.escape(leg_disp(r.leg))} · {lg.length_km.sum():,.1f} km · 공구 {len(lg)}개</div>')
            last = r.leg
        segs = "".join(f'<i style="width:{v / mx * 100:.2f}%;background:{c}"></i>' for v, c in
                       ((r.earth_km, col), (r.tunnel_km, STRUCT_COLOR["터널 후보"]), (r.bridge_km, STRUCT_COLOR["교량 후보"])) if v > 0.004)
        tip = (f'<div class="t">{r.lot_id} {H.escape(lot_name(r))}</div>{H.escape(lot_span(r))}<br>{r.km_from:,.1f}–{r.km_to:,.1f} km · {r.length_km:,.1f} km · {r.lot_type}<br>'
               f'토공 {r.earth_km:,.1f} km · 터널 후보 {r.tunnel_km:,.1f} km({r.n_tunnel}곳) · 교량 후보 {r.bridge_km:,.1f} km({r.n_bridge}곳)<br>'
               f'하천 대/중/소 {r.x_large}/{r.x_medium}/{r.x_small}<br>개략 사업비 {r.base_total_eok / 1e4:,.2f}조 원{"" if r.in_base_cost == "예" else "(기본 사업비 밖)"} · 노반·궤도 {eok(r.cost_civil_eok)}억 원')
        out.append(f'<a class="row" href="{lot_href(r.lot_id)}" data-tip="{H.escape(tip, quote=True)}">'
                   f'<span class="nm"><b>{r.lot_id}</b>{H.escape(lot_name(r))} <span style="color:var(--ink2)">{H.escape(lot_span(r))}</span></span><span class="bar">{segs}</span>'
                   f'<span class="v">{r.length_km:,.1f} km · {r.base_total_eok / 1e4:,.2f}조</span></a>')
    ax = "".join(f'<span style="left:{t / mx * 100:.2f}%">{t}{" km" if t == 20 else ""}</span>' for t in (0, 5, 10, 15, 20) if t <= mx)
    return f'<div class="bars">{"".join(out)}<div class="ax"><span></span><div>{ax}</div><span></span></div></div>'


def _axis_table(g):
    rows = "".join(
        f"<tr><td><a class='id' href='{lot_href(r.lot_id)}'>{r.lot_id}</a></td><td><b>{H.escape(lot_name(r))}</b><br><span class='note'>{H.escape(lot_span(r))}</span></td>"
        f"<td class='n'>{r.km_from:,.1f}–{r.km_to:,.1f}</td><td class='n'>{r.length_km:,.1f}</td><td>{r.lot_type}</td>"
        f"<td class='n'>{r.terrain_mount:.0%}</td><td class='n'>{r.tunnel_km:,.1f}</td><td class='n'>{r.bridge_km:,.1f}</td>"
        f"<td class='n'>{r.x_large}/{r.x_medium}/{r.x_small}</td><td class='n'>{r.run_min:,.1f}</td>"
        f"<td class='n'>{eok(r.cost_civil_eok)}</td><td class='n'>{r.base_total_eok / 1e4:,.2f}{'' if r.in_base_cost == '예' else '*'}</td></tr>" for r in g.itertuples())
    L = g.length_km.sum()
    rows += (f"<tr class='tot'><td colspan='3'>합계({len(g)}개 공구)</td><td class='n'>{L:,.1f}</td><td></td>"
             f"<td class='n'>{(g.terrain_mount * g.length_km).sum() / L:.0%}</td><td class='n'>{g.tunnel_km.sum():,.1f}</td>"
             f"<td class='n'>{g.bridge_km.sum():,.1f}</td><td class='n'>{g.x_large.sum()}/{g.x_medium.sum()}/{g.x_small.sum()}</td>"
             f"<td class='n'>{g.run_min.sum():,.1f}</td><td class='n'>{eok(g.cost_civil_eok.sum())}</td>"
             f"<td class='n'>{g.base_total_eok[g.in_base_cost == '예'].sum() / 1e4:,.2f}</td></tr>")
    if (g.in_base_cost != "예").any():
        x = g[g.in_base_cost != "예"]
        rows += (f"<tr><td colspan='12' class='note'>* {', '.join(x.lot_id)}(라선–두만강 국경 {x.length_km.sum():,.1f} km)는 기본 사업비에 넣지 않은 연장 구간입니다. "
                 f"개략 사업비 합계는 이 구간을 뺀 값이며, 넣으면 {x.base_total_eok.sum() / 1e4:,.2f}조 원이 늘어납니다.</td></tr>")
    return ("<div class='tw'><table><thead><tr><th>공구</th><th>공구명 · 시점 – 종점</th><th class='n'>위치(km)</th><th class='n'>연장(km)</th><th>유형</th>"
            "<th class='n'>산지</th><th class='n'>터널 후보(km)</th><th class='n'>교량 후보(km)</th><th class='n'>하천 대/중/소</th>"
            "<th class='n'>주행(분)</th><th class='n'>노반·궤도(억 원)</th><th class='n'>개략 사업비(조 원)</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>")


_CS = None


def _sections():
    global _CS
    if _CS is None:
        _CS = pd.read_csv(DATA / "corridor_sections.csv")
    return _CS


def build_index(version, date):
    reg, st, xs, pts = load()
    total = reg.base_total_eok[reg.in_base_cost == "예"].sum() / 1e4
    secs, cards = [], []
    for axis, T in AX.items():
        g = reg[reg.axis == axis]
        col = AXIS_COLOR[axis]
        L, cost = g.length_km.sum(), g.cost_civil_eok.sum()
        gb = g[g.in_base_cost == "예"]
        base = gb.base_total_eok.sum() / 1e4
        tc = g.lot_type.value_counts()
        hard = g.sort_values("cost_per_km_eok", ascending=False).iloc[0]
        kp = [(f"{len(g)}개", "공구", f"공구 연장 {g.length_km.min():,.1f}~{g.length_km.max():,.1f} km(목표 {TARGET_KM:g} km)"),
              (f"{L:,.1f} km", "북측 신설 연장", "군사분계선에서 " + ("신의주까지" if axis == "서부" else "두만강 국경까지")),
              (f"{g.tunnel_km.sum() + g.bridge_km.sum():,.1f} km", "터널·교량 후보",
               f"터널 {g.n_tunnel.sum()}곳 {g.tunnel_km.sum():,.1f} km · 교량 {g.n_bridge.sum()}곳 {g.bridge_km.sum():,.1f} km"),
              (f"{base:,.2f}조 원", "개략 사업비(예비비 포함)", f"철도·고속도로·기타 인프라 · {gb.length_km.sum():,.1f} km 기준 · km당 {base * 1e4 / gb.length_km.sum():,.0f}억 원"),
              (f"{cost / 1e4:,.2f}조 원", "노반·궤도 공사비(대안 비교용)", f"km당 평균 {cost / L:,.0f}억 원 · 최고 {hard.lot_id} {hard.cost_per_km_eok:,.0f}억 원"),
              ]
        kp[2] = (kp[2][0], kp[2][1], kp[2][2] + f" · 25% 이상인 공구 {int((g.lot_type != '토공 위주').sum() - (g.lot_type == '일반').sum())}개")
        kph = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div><div class="s">{s}</div></div>'
                      for v, l, s in kp)
        secs.append(f"""
<section class="lt-sec" id="{T['id']}">
<h2 style="color:{col}">{T['title']} 공구 {T['code']}-01 ~ {T['code']}-{len(g):02d}</h2>
<p class="lt-sub">{T['std']} · 최고 {T['vmax']} km/h · 최대 기울기 {T['grade_lab']} · <a href="lines.html#{T['id']}">노선 상세</a> · <a href="map.html#{T['id']}">대화형 지도</a></p>
<div class="kpis k5">{kph}</div>
<h3>공구별 공종 구성</h3>
<div class="lg"><span><b style="background:{col}"></b>토공</span><span><b style="background:{STRUCT_COLOR['터널 후보']}"></b>터널 후보</span>
<span><b style="background:{STRUCT_COLOR['교량 후보']}"></b>교량 후보</span><span>막대 길이 = 공구 연장(km). 오른쪽 숫자는 연장과 개략 사업비입니다. 줄을 누르면 공구 상세로 갑니다.</span></div>
{_bars(g, col)}
<h3>공구 표</h3>
{_axis_table(g)}
</section>""")
        cards.append(f'<a class="card" href="#{T["id"]}" style="border-left:4px solid {col}"><b>{T["title"]} · {len(g)}개 공구</b>'
                     f'<span>{T["code"]}-01 ~ {T["code"]}-{len(g):02d} · {L:,.1f} km · 개략 사업비 {base:,.2f}조 원</span></a>')
    types = "".join(f"<li><b>{k}</b>: {v}</li>" for k, v in TYPE_NOTE)
    body = f"""
<section class="hero">
<h1>공구 구성: 채택 선형 {len(reg)}개 공구</h1>
<p class="meta">개념계획 {version} · {date} · 경의고속철도 K1 · 동해선 축 K3</p>
<p class="warn">채택 선형을 약 {TARGET_KM:g} km씩 나눈 <b>선별용 공구</b>이며 발주 구간이 아닙니다. 터널·교량은 90 m 지형자료의 깎기·쌓기 깊이로 고른 <b>후보</b>입니다.
<b>개략 사업비</b>는 공구 연장에 지형 가중 단가(철도·고속도로)를 곱하고 기타 인프라와 예비비를 더한 값입니다. 공구 합계 {total:,.2f}조 원에 국제연결(중국 단둥) 비용을 더한 것이 기본 사업비입니다.
<b>노반·궤도 공사비</b>는 대안 비교에 쓰는 별도의 값(KDI 공종 단가, 2019년 가격)이며 개략 사업비에 더하지 않습니다.</p>
</section>
<div class="cards" style="margin:18px 0 8px">{''.join(cards)}</div>
{''.join(secs)}
<section class="lt-sec">
<h2>나누는 방법</h2>
<ul>
<li>경유역은 항상 공구 경계입니다. 경유역 사이 구간을 연장 ÷ {TARGET_KM:g} km로 반올림한 수만큼 등분한 점을 기준 경계로 잡았습니다.</li>
<li>기준 경계에서 ±{m03c.SHIFT_KM:g} km 안에서 터널·교량 후보(끝에서 {m03c.CLEAR_STRUCT_KM * 1000:.0f} m)와 대·중하천 교차점(앞뒤 {m03c.CLEAR_RIVER_KM * 1000:.0f} m)을 피한 가장 가까운 점으로 옮겼습니다.
구조물 후보 하나가 두 공구로 갈리지 않게 하려는 것입니다.</li>
<li>공구 ID는 선형 코드와 군사분계선에서부터의 순번입니다(K1-01 = 경의고속철도 제1공구, K3-01 = 동해선 축 제1공구). v0.2의 개념 공구 ID(W1-01, E1-01 등)와는 다른 체계입니다.</li>
<li>공구 이름은 공구 선형에서 가장 가까운 북측 시·읍(OSM 지명)에서 땄습니다. 같은 이름이 둘 이상이면 군사분계선 쪽부터 1, 2를 붙였습니다(개성1공구, 개성2공구).</li>
<li>시점·종점 표기는 경계에서 가장 가까운 시·읍 이름입니다. 3 km 안에 없으면 가장 가까운 곳에서 본 방향과 거리를 붙였습니다.</li>
<li>개략 사업비 = (공구 연장 × 철도 지형 가중 단가 + 공구 연장 × 고속도로 지형 가중 단가 + 기타 인프라 25조 원의 연장 비율 배분) × 1.2(예비비 20%).
지형 가중 단가는 공구의 평지·구릉·산지 비율로 가중한 값입니다(철도 400/450/550, 도로 400/500/700억 원/km). 고속도로는 철도와 같은 회랑·같은 연장으로 가정했습니다.
공구 합계에 국제연결(중국 단둥) 비용을 더한 값이 기본 사업비입니다. 라선–두만강 국경 2개 공구(K3-31·32)도 들어갑니다(v0.3.6). 국제연결 비용은 공구에 배분하지 않았으며 <a href="lines.html#west">노선 상세</a>에 있습니다.</li>
<li>노반·궤도 공사비 = 토공 연장 × {UNIT['earth']:g} + 교량 후보 × {UNIT['bridge']:g} + 터널 후보 × {UNIT['tunnel']:g} + 전체 연장 × 궤도 {UNIT['track']:g}(억 원/km, KDI 2021 복선 공종 단가, 2019년 가격).
전력·신호·통신·역사·용지비와 예비비는 들어 있지 않으며 대안 비교용입니다.</li>
</ul>
<p>공구 유형은 터널·교량 후보가 연장에서 차지하는 비율로 나눴습니다.</p>
<ul>{types}</ul>
<p class="note">데이터: <a href="downloads/lot_register.csv">공구 표</a> · <a href="downloads/lot_structures.csv">공구별 터널·교량 후보</a> ·
<a href="downloads/lot_crossings.csv">공구별 하천 교차</a> · <a href="downloads/adopted_points_100m.csv">100 m 측점(좌표·지반고·계획고·곡선 반경)</a> ·
<a href="downloads/lots.geojson">공구 선형(GeoJSON)</a></p>
</section>
<div class="btip"></div>
<script>{BAR_JS}</script>
"""
    return body, f"<style>{CSS}</style>"


# ------------------------------------------------------------------ 공구 상세 페이지
def _checks(r, T, S, X):
    out = []
    for stn in (r.station_from, r.station_to):
        if stn == "군사분계선":
            out.append("군사분계선 접속: 남측 기존선과 잇는 지점입니다. 비무장지대 통과 구간의 조사·착공 조건은 별도 협의 대상입니다.")
        elif stn == "신의주":
            out.append("신의주: 종점이자 중국 단둥 연결 지점입니다. 신의주역–압록강 국경의 철도 접속선과 국경 철도교 분담분, 신압록강대교 도로 접속선은 국제연결 비용으로 따로 잡았습니다(공구 사업비 밖). 국경역·통관 시설은 들어 있지 않습니다.")
        elif stn == "두만강 국경":
            out.append("두만강 국경: 조로친선교 접속, 궤간(1,435/1,520 mm)과 국경 시설은 러시아 구간과 함께 별도 협의 대상입니다.")
        elif stn in ("사리원", "평양"):
            out.append(f"{stn}: 신{stn}역 위치가 정해지지 않아 기존 {'사리원청년역' if stn == '사리원' else '평양역'} 좌표를 썼습니다. 역 위치에 따라 이 공구와 이웃 공구의 선형이 바뀝니다(V02).")
        elif stn:
            out.append(f"{stn}: 경유역입니다. 역 위치와 배선은 정해지지 않았습니다(V02).")
    if r.leg in m03c.OUT_OF_BASE:
        out.append("라선–두만강 국경 구간은 기본 사업비에 넣지 않은 연장 구간입니다.")
    t = S[S.kind == "터널 후보"]
    b = S[S.kind == "교량 후보"]
    if r.longest_tunnel_km >= 10:
        out.append(f"최장 터널 후보 {r.longest_tunnel_km:,.1f} km: 10 km 이상 초장대터널은 KDI 단가(194억 원/km)의 적용 범위 밖이어서 공사비가 낮게 잡혔을 수 있습니다. 방재·환기·작업갱을 따로 검토해야 합니다.")
    elif r.longest_tunnel_km >= 5:
        out.append(f"최장 터널 후보 {r.longest_tunnel_km:,.1f} km: 방재·환기·작업갱 검토 대상입니다.")
    if len(t) and t.max_depth_m.max() >= 150:
        out.append(f"터널 후보의 최대 깎기 깊이가 {t.max_depth_m.max():,.0f} m입니다. 토피가 큰 구간의 지질·지하수 조사가 필요합니다(V03).")
    if len(b) and b.max_depth_m.max() >= 40:
        out.append(f"교량 후보의 최대 쌓기 높이가 {b.max_depth_m.max():,.0f} m입니다. 높은 교각이 필요한 계곡 횡단이며, 선형을 조금 옮겨 낮출 수 있는지 봅니다(V03).")
    if r.x_large:
        nm = f"({r.major_rivers})" if r.major_rivers else ""
        out.append(f"대하천 교차 {r.x_large}곳{nm}: 홍수위·세굴·교량 경간 검토 대상입니다(V03).")
    cs = _sections()
    cs = cs[(cs.axis == r.axis) & (cs.km_to > r.km_from) & (cs.km_from < r.km_to)]
    for kind, txt in (("기존 철도 자리", "도시 안이라 기존 철도 자리를 넓혀 다시 짓는 구간이 {:.1f} km 있습니다(건물을 헐지 않기 위함, v0.3.17). 고속도로는 이 구간에서 시가지 밖으로 돕니다."),
                      ("도로 회랑", "평양–향산 고속도로(AH1) 옆을 따라가는 구간이 {:.1f} km 있습니다(v0.3.17)."),
                      ("시가지 통과(신설)", "새로 놓는 선로가 시가지 가장자리를 {:.1f} km 지납니다. 다음 단계에서 비켜 갈 수 있는지 다시 봅니다.")):
        q = cs[cs.kind == kind]
        ov = float((q.km_to.clip(upper=r.km_to) - q.km_from.clip(lower=r.km_from)).clip(lower=0).sum())
        if ov >= 0.1:
            out.append(txt.format(ov))
    if r.min_radius_m and r.vlim_min_kmh < T["vmax"]:
        out.append(f"최소 곡선반경 {r.min_radius_m:,} m 구간에서 곡선 제한속도가 {r.vlim_min_kmh:.0f} km/h입니다."
                   + (f" 기준({T['r_min']})보다 작은 곡선은 도시 안에서 기존 철도 자리를 따르는 구간이나 그 접속부입니다. 건물을 헐지 않으려고 기존 곡선을 그대로 써서 속도를 줄입니다(v0.3.17). 선로를 넓히면서 곡선을 얼마나 펼 수 있는지는 V02·V03에서 봅니다."
                      if r.min_radius_m < T["r_std"] * 0.98 else ""))
    if r.ground_min_m <= 5:
        out.append(f"지반고가 {r.ground_min_m:.0f} m까지 내려가는 저지대가 있습니다. 침수·연약지반" + ("·해안 재해" if r.axis == "동부" else "") + " 검토가 필요합니다(V03).")
    if "이동" in r.boundary_note:
        out.append(f"종점 경계: {r.boundary_note}.")
    elif "없어" in r.boundary_note:
        out.append("종점 경계: 구조물 후보와 큰 하천을 피할 자리가 ±3 km 안에 없어 등분점을 그대로 썼습니다. 구조물 후보가 이웃 공구와 갈릴 수 있습니다.")
    return out


def build_lot(r, reg, st, xs, pts, version, date):
    T = AX[r.axis]
    col = AXIS_COLOR[r.axis]
    g = reg[reg.axis == r.axis].reset_index(drop=True)
    i = int(g.index[g.lot_id == r.lot_id][0])
    prev_, next_ = (g.iloc[i - 1] if i > 0 else None), (g.iloc[i + 1] if i < len(g) - 1 else None)
    S = st[st.lot_id == r.lot_id]
    X = xs[xs.lot_id == r.lot_id]
    G = pts[(pts.axis == r.axis) & (pts.abs_km >= r.km_from - 0.051) & (pts.abs_km <= r.km_to + 0.051)]
    L = r.length_km
    name = lot_name(r)
    span = lot_span(r)
    inb = r.in_base_cost == "예"

    def nav(q, lab):
        if q is None:
            return f"<span>{lab}<small>{'군사분계선' if lab.startswith('←') else '종점'}</small></span>"
        return f'<a href="{lot_href(q.lot_id)}">{lab.replace("공구", q.lot_id)}<small>{H.escape(lot_name(q))}</small></a>'
    pn = f'<div class="pn">{nav(prev_, "← 공구")}<a href="lots.html#{T["id"]}">공구 목록<small>{T["title"]} {len(g)}개</small></a>{nav(next_, "공구 →")}</div>'
    kp = [(f"{L:,.1f} km", "공구 연장", f"군사분계선 기준 {r.km_from:,.1f}–{r.km_to:,.1f} km"),
          (f"{r.tunnel_km + r.bridge_km:,.1f} km", "터널·교량 후보", f"터널 {r.n_tunnel}곳 {r.tunnel_km:,.1f} km · 교량 {r.n_bridge}곳 {r.bridge_km:,.1f} km · 연장의 {(r.tunnel_km + r.bridge_km) / L:.0%}"),
          (f"{r.base_total_eok / 1e4:,.2f}조 원", "개략 사업비(예비비 포함)" + ("" if inb else " · 기본 사업비 밖"), f"철도·고속도로·기타 인프라 · km당 {r.base_total_eok / L:,.0f}억 원"),
          (f"{eok(r.cost_civil_eok)}억 원", "노반·궤도 공사비(대안 비교용)", f"km당 {eok(r.cost_per_km_eok)}억 원 · 노선 평균 {g.cost_civil_eok.sum() / g.length_km.sum():,.0f}억 원"),
          (f"{r.x_large} / {r.x_medium} / {r.x_small}", "하천 교차 대 / 중 / 소", f"주행 {r.run_min:,.1f}분(최고 {T['vmax']} km/h, 정차 제외)")]
    kph = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div><div class="s">{s}</div></div>' for v, l, s in kp)
    # 위치·선형·지형
    loc = [("공구", f"{r.lot_id} · {r.lot_no} · {name}"),
           ("노선·구간", f"{T['title']} · {leg_disp(r.leg)}"),
           ("시점", f"{r.from_name} · {r.km_from:,.1f} km · {r.start_lat:.4f}°N {r.start_lon:.4f}°E"),
           ("종점", f"{r.to_name} · {r.km_to:,.1f} km · {r.end_lat:.4f}°N {r.end_lon:.4f}°E"),
           ("가까운 시·읍(5 km 안)", r.places or "없음"),
           ("유형", f"{r.lot_type} — {dict(TYPE_NOTE)[r.lot_type]}"),
           *([("역", " · ".join(f"{n_} {k_:,.1f} km(공구 안에 둔 중간역, 시가지 중심에서 {c_:g} km)" for n_, k_, c_ in mid_stn(r.lot_id)))] if mid_stn(r.lot_id) else []),
           ("변전소·관리소", fac_text(r.lot_id)),
           ("단계", f"{r.gate} · {r.status}")]
    geo = [("지형 구분", f"평지 {r.terrain_flat:.0%} · 구릉 {r.terrain_hill:.0%} · 산지 {r.terrain_mount:.0%}(1 km 구간 기복 중앙값 {r.relief_median_m:.0f} m)"),
           ("지반고", f"{r.ground_min_m:,.0f}~{r.ground_max_m:,.0f} m"),
           ("계획고", f"시점 {r.plan_start_m:,.0f} m → 종점 {r.plan_end_m:,.0f} m(범위 {r.plan_min_m:,.0f}~{r.plan_max_m:,.0f} m)"),
           ("최대 기울기", f"{r.max_grade_permil:.1f}‰(기준 {T['grade_lab']})"),
           ("곡선", (f"곡선 구간 {r.curve_km:,.1f} km · 최소 반경 {r.min_radius_m:,} m(기준 {T['r_min']})" if r.min_radius_m else "곡선 없음(직선)")),
           ("토공 구간", f"깎기 {r.earth_cut_km:,.1f} km(평균 {r.earth_cut_mean_m:.1f} m) · 쌓기 {r.earth_fill_km:,.1f} km(평균 {r.earth_fill_mean_m:.1f} m)")]
    dl = lambda items: "<dl class='std'>" + "".join(f"<dt>{H.escape(a)}</dt><dd>{H.escape(b)}</dd>" for a, b in items) + "</dl>"
    # 공종 구성과 공사비
    comp = [("토공", col, r.earth_km, UNIT["earth"], r.cost_earth_eok), ("터널 후보", STRUCT_COLOR["터널 후보"], r.tunnel_km, UNIT["tunnel"], r.cost_tunnel_eok),
            ("교량 후보", STRUCT_COLOR["교량 후보"], r.bridge_km, UNIT["bridge"], r.cost_bridge_eok)]
    bar = "".join(f'<i style="width:{v / L * 100:.2f}%;background:{c}"></i>' for _, c, v, _, _ in comp if v > 0.004)
    crow = "".join(f"<tr><td><span class='sw' style='background:{c}'></span>{k}</td><td class='n'>{v:,.2f}</td><td class='n'>{v / L:.0%}</td>"
                   f"<td class='n'>{u:g}</td><td class='n'>{eok(cst)}</td><td class='n'>{cst / r.cost_civil_eok:.0%}</td></tr>" for k, c, v, u, cst in comp)
    crow += (f"<tr><td>궤도(전체 연장)</td><td class='n'>{L:,.2f}</td><td class='n'>–</td><td class='n'>{UNIT['track']:g}</td>"
             f"<td class='n'>{eok(r.cost_track_eok)}</td><td class='n'>{r.cost_track_eok / r.cost_civil_eok:.0%}</td></tr>"
             f"<tr class='tot'><td>합계</td><td class='n'>{L:,.2f}</td><td></td><td class='n'>{r.cost_per_km_eok:,.0f}</td>"
             f"<td class='n'>{eok(r.cost_civil_eok)}</td><td class='n'>100%</td></tr>")
    # 구조물 목록
    if len(S):
        srow = "".join(f"<tr><td class='n'>{k}</td><td><span class='sw' style='background:{STRUCT_COLOR[q.kind]}'></span>{q.kind}</td>"
                       f"<td class='n'>{q.from_km:,.2f}–{q.to_km:,.2f}</td><td class='n'>{q.length_km:,.2f}</td>"
                       f"<td class='n'>{q.max_depth_m:,.0f}</td><td class='n'>{q.lat:.4f}°N {q.lon:.4f}°E</td></tr>"
                       for k, q in enumerate(S.itertuples(), 1))
        stab = ("<div class='tw'><table><thead><tr><th class='n'>#</th><th>구분</th><th class='n'>위치(km)</th><th class='n'>연장(km)</th>"
                "<th class='n'>최대 깎기·쌓기(m)</th><th class='n'>중간점 좌표</th></tr></thead>"
                f"<tbody>{srow}</tbody></table></div>")
    else:
        stab = "<p>터널·교량 후보가 없습니다. 전 구간 토공입니다.</p>"
    if len(X):
        xrow = "".join(f"<tr><td class='n'>{q.km:,.2f}</td><td>{H.escape(q.name) or '이름 미확인'}</td><td>{q.size_class}</td>"
                       f"<td class='n'>{q.upland_km2:,.0f}</td><td class='n'>{q.lat:.4f}°N {q.lon:.4f}°E</td></tr>" for q in X.itertuples())
        xtab = ("<div class='tw'><table><thead><tr><th class='n'>위치(km)</th><th>하천</th><th>규모</th><th class='n'>상류 유역(km²)</th>"
                f"<th class='n'>좌표</th></tr></thead><tbody>{xrow}</tbody></table></div>")
    else:
        xtab = "<p>유역 10 km² 이상 하천과의 교차가 없습니다.</p>"
    # 좌표표: 공구 시점에서 1 km마다 + 종점
    Gs = G.sort_values("abs_km").reset_index(drop=True)
    pick, nxt = [], float(Gs.abs_km.iloc[0])
    for i_, a_ in enumerate(Gs.abs_km):
        if a_ >= nxt - 0.03:
            pick.append(i_)
            nxt += 1.0
    if pick[-1] != len(Gs) - 1:
        if Gs.abs_km.iloc[-1] - Gs.abs_km.iloc[pick[-1]] < 0.3:
            pick.pop()
        pick.append(len(Gs) - 1)
    ux, uy = UTM.transform(Gs.lon.values, Gs.lat.values)
    crow_ = "".join(
        f"<tr><td class='n'>{Gs.abs_km[i_] - Gs.abs_km[0]:,.1f}</td><td class='n'>{Gs.abs_km[i_]:,.1f}</td><td class='n'>{Gs.lat[i_]:.5f}</td><td class='n'>{Gs.lon[i_]:.5f}</td>"
        f"<td class='n'>{ux[i_]:,.0f}</td><td class='n'>{uy[i_]:,.0f}</td><td class='n'>{Gs.z[i_]:,.0f}</td><td class='n'>{Gs.p[i_]:,.1f}</td><td>{Gs.kind[i_]}</td>"
        f"<td>{'시점' if i_ == 0 else ('종점' if i_ == len(Gs) - 1 else '')}</td></tr>" for i_ in pick)
    ctab = ("<div class='tw'><table><thead><tr><th class='n'>공구 내 거리(km)</th><th class='n'>군사분계선 기준(km)</th><th class='n'>위도(°N)</th><th class='n'>경도(°E)</th>"
            "<th class='n'>UTM 52N X(m)</th><th class='n'>UTM 52N Y(m)</th><th class='n'>지반고(m)</th><th class='n'>계획고(m)</th><th>공종</th><th>비고</th></tr></thead>"
            f"<tbody>{crow_}</tbody></table></div>")
    clon, clat = float(Gs.lon.iloc[len(Gs) // 2]), float(Gs.lat.iloc[len(Gs) // 2])
    checks = "".join(f"<li>{H.escape(c)}</li>" for c in _checks(r, T, S, X)) or "<li>이 공구에만 해당하는 특이 사항은 선별 단계에서 나오지 않았습니다.</li>"
    gl = reg[reg.axis == r.axis]
    avg = gl.base_total_eok.sum() / gl.length_km.sum()
    mine = r.base_total_eok / L
    cmp_ = "노선 평균과 비슷합니다" if abs(mine / avg - 1) < 0.03 else f"노선 평균({avg:,.0f}억 원)보다 {abs(mine / avg - 1):.0%} {'높습니다' if mine > avg else '낮습니다'}"
    tb = r.tunnel_km + r.bridge_km
    lead = (f"{span} 사이 {L:,.1f} km 구간입니다. " + (f"터널 후보 {r.tunnel_km:,.1f} km와 교량 후보 {r.bridge_km:,.1f} km가 연장의 {tb / L:.0%}를 차지하는 {r.lot_type} 공구입니다. " if tb >= 0.05
            else "터널·교량 후보가 없는 토공 공구입니다. ")
            + f"개략 사업비는 {r.base_total_eok / 1e4:,.2f}조 원이고, km당 {mine:,.0f}억 원으로 {cmp_}.")
    js = dict(color=col, colors=STRUCT_COLOR, fit=True, rtol=0.3,
              x=[round(float(v), 2) for v in G.abs_km], z=[round(float(v)) for v in G.z], p=[round(float(v), 1) for v in G.p],
              runs=[[q.kind, q.from_km, q.to_km, q.max_depth_m] for q in S.itertuples()],
              stations=[[n_, k_] for n_, k_ in ((r.station_from, r.km_from), (r.station_to, r.km_to)) if n_] + [[n_[:-1], k_] for n_, k_, _ in mid_stn(r.lot_id)],
              rivers=[[q.name or "이름 미확인", q.km] for q in X.itertuples() if q.size_class != "소하천"],
              legs=[[r.lot_id, r.km_from, r.km_to]])
    body = f"""
<p class="crumb"><a href="lots.html">공구 구성</a> › <a href="lots.html#{T['id']}">{T['title']}</a> › {r.lot_id}</p>
<section class="hero">
<h1><span style="color:{col}">{r.lot_id}</span> {H.escape(name)} <span class="tag">{r.lot_type}</span></h1>
<p class="meta">{H.escape(r.lot_no)} · {H.escape(span)} · {H.escape(leg_disp(r.leg))} 구간 · 군사분계선 기준 {r.km_from:,.1f}–{r.km_to:,.1f} km · 개념계획 {version} · {date}</p>
</section>
{pn}
<p class="lead">{H.escape(lead)}</p>
<div class="kpis k5">{kph}</div>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#s-map">위치도</a><a href="#s-prof">종단면도</a><a href="#s-comp">구성</a><a href="#s-coord">좌표</a><a href="#s-cost">개략 사업비</a><a href="#s-civil">공종 구성</a><a href="#s-struct">터널·교량 후보</a><a href="#s-river">하천 교차</a><a href="#s-check">검토할 점</a></nav>
<h2 id="s-map">위치도</h2>
<figure class="fig"><img src="assets/lot_maps/{r.lot_id}.svg" alt="{r.lot_id} 공구 위치도: 음영기복 위에 선형, 터널·교량 후보, 하천 교차, 주변 지명">
<figcaption><span class="lg"><span><b style="background:{col}"></b>이 공구(토공)</span><span><b style="background:{STRUCT_COLOR['터널 후보']}"></b>터널 후보</span>
<span><b style="background:{STRUCT_COLOR['교량 후보']}"></b>교량 후보</span><span><b style="background:{col};opacity:.45;height:4px"></b>이웃 공구</span>
<span><b style="background:#0e3d7e;width:10px;transform:rotate(45deg)"></b>대·중하천 교차</span><span><b style="background:#7fb2e0;height:3px"></b>하천(OSM)</span>
<span><b style="background:repeating-linear-gradient(90deg,#6b7480 0 5px,transparent 5px 8px);height:3px"></b>기존 철도(OSM)</span><span>○ 5 km 거리표</span><span>● 역</span><span><b style="background:#b4451f;width:10px;height:10px;border-radius:0"></b>변전소</span><span><b style="background:#fff;border:3px solid #1f5fa8;width:11px;height:11px;border-radius:50%"></b>구분소</span><span><b style="background:#6b7480;width:8px;height:8px;border-radius:50%"></b>보조구분소</span><span>△ 관리소</span></span>
음영기복: Copernicus GLO-90 · 하천·철도·지명: © OpenStreetMap contributors · <a href="map.html#{r.lot_id}">대화형 지도에서 보기</a></figcaption></figure>
<h2 id="s-prof">종단면도</h2>
<p class="note">회색 면은 지반고(100 m 측점), 선은 최대 기울기 {T['grade_lab']}를 지키며 깎기·쌓기를 최소로 한 계획 종단선입니다. 세로축은 이 공구의 표고 범위에 맞췄습니다. 마우스를 올리거나 누르면 위치별 값이 나옵니다.</p>
<div class="prof" data-axis="lot" role="img" aria-label="{r.lot_id} 공구 종단면도: 지반고와 계획 종단선, 터널·교량 후보 구간">
<div class="lg"><span><b style="background:#e3e8ec;border:1px solid #9aa5b1"></b>지반고</span><span><b style="background:{col};height:3px"></b>계획 종단선</span>
<span><b style="background:{STRUCT_COLOR['터널 후보']}"></b>터널 후보(깎기 50 m 초과)</span><span><b style="background:{STRUCT_COLOR['교량 후보']}"></b>교량 후보(쌓기 12 m 초과)</span>
<span><b style="background:#0e3d7e;width:10px"></b>대·중하천 교차</span></div>
<svg></svg><div class="tip"></div></div>
<h2 id="s-comp">구성</h2>
<div class="two"><div><h3>위치</h3>{dl(loc)}</div><div><h3>지형과 선형</h3>{dl(geo)}</div></div>
<h2 id="s-coord">좌표</h2>
<p class="note">선형 중심선의 좌표입니다. 경위도는 WGS84, 평면좌표는 UTM 52N(EPSG:32652)입니다. 1 km 간격으로 적었으며 100 m 간격 전체는 내려받기 파일에 있습니다.
공구 중간점 {clat:.5f}°N {clon:.5f}°E · 범위 {Gs.lat.min():.4f}~{Gs.lat.max():.4f}°N, {Gs.lon.min():.4f}~{Gs.lon.max():.4f}°E.
90 m 지형자료로 만든 선별용 선형이므로 측량·시공 좌표로 쓸 수 없습니다.</p>
{ctab}
<p class="note">내려받기: <a href="downloads/lots/{r.lot_id}_points.csv">100 m 측점 좌표(CSV)</a> · <a href="downloads/lots/{r.lot_id}.geojson">공구 선형·구조물 후보·하천 교차(GeoJSON)</a> · <a href="assets/lot_maps/{r.lot_id}.svg">위치도(SVG)</a></p>
<h3 id="s-cost">개략 사업비</h3>
<div class="tw"><table><thead><tr><th>항목</th><th class="n">연장(km)</th><th class="n">지형 가중 단가(억 원/km)</th><th class="n">금액(억 원)</th></tr></thead><tbody>
<tr><td>철도(복선전철)</td><td class="n">{L:,.2f}</td><td class="n">{r.rail_unit_eok:,.0f}</td><td class="n">{eok(r.base_rail_eok)}</td></tr>
<tr><td>고속도로</td><td class="n">{L:,.2f}</td><td class="n">{r.road_unit_eok:,.0f}</td><td class="n">{eok(r.base_road_eok)}</td></tr>
<tr><td>기타 인프라(전력·통신·가설·물류) 배분</td><td class="n">–</td><td class="n">–</td><td class="n">{eok(r.base_other_eok)}</td></tr>
<tr><td>예비비(20%)</td><td class="n">–</td><td class="n">–</td><td class="n">{eok(r.base_total_eok - r.base_rail_eok - r.base_road_eok - r.base_other_eok)}</td></tr>
<tr class="tot"><td>합계</td><td class="n">{L:,.2f}</td><td class="n">{r.base_total_eok / L:,.0f}</td><td class="n">{eok(r.base_total_eok)}</td></tr></tbody></table></div>
<p class="note">{"기본 사업비에 들어가는 값입니다." if inb else "라선–두만강 국경 구간은 기본 사업비에 넣지 않았습니다. 넣을 경우의 값이며 기타 인프라는 배분하지 않았습니다."}
단가는 평지·구릉·산지 비율로 가중했습니다(철도 400/450/550, 고속도로 400/500/700억 원/km). 고속도로는 철도와 같은 회랑·같은 연장으로 가정했습니다. 토지보상·차량·금융비용은 들어 있지 않습니다.</p>
<h3 id="s-civil">공종 구성과 노반·궤도 공사비</h3>
<div class="bars"><div class="bar" style="height:18px">{bar}</div></div>
<div class="tw"><table><thead><tr><th>공종</th><th class="n">연장(km)</th><th class="n">연장 비율</th><th class="n">단가(억 원/km)</th><th class="n">금액(억 원)</th><th class="n">금액 비율</th></tr></thead>
<tbody>{crow}</tbody></table></div>
<p class="note">KDI 2021 복선 공종 단가(2019년 가격)로 계산한 철도 노반·궤도만의 값입니다. 대안 비교용이며 위 개략 사업비와는 다른 방법이라 서로 더하지 않습니다.</p>
<h3 id="s-struct">터널·교량 후보 {len(S)}곳</h3>
{stab}
<h3 id="s-river">하천 교차 {len(X)}곳</h3>
{xtab}
<h2 id="s-check">검토할 점</h2>
<ul>{checks}</ul>
<p class="note">90 m 지표면 자료(수목·건물 포함)로 만든 선별 결과입니다. 구조물의 위치·길이와 공구 경계는 측량·지질조사와 설계를 거쳐 다시 정합니다.</p>
{pn}
<script>window.PROFILES={{lot:{json.dumps(js, ensure_ascii=False, separators=(",", ":"))}}};</script>
<script>{PROFILE_JS}</script>
"""
    return f"{r.lot_id} {name} — {r.lot_no}", body, f"<style>{CSS}</style>"


def write_downloads(out):
    """공구별 좌표 파일: <공구>_points.csv(100 m 측점), <공구>.geojson(선형·경계·구조물 후보·하천 교차)."""
    reg, st, xs, pts = load()
    out.mkdir(parents=True, exist_ok=True)
    for r in reg.itertuples():
        G = pts[(pts.axis == r.axis) & (pts.abs_km >= r.km_from - 0.051) & (pts.abs_km <= r.km_to + 0.051)].sort_values("abs_km")
        ux, uy = UTM.transform(G.lon.values, G.lat.values)
        d = pd.DataFrame(dict(lot_id=r.lot_id, lot_km=(G.abs_km - G.abs_km.iloc[0]).round(2), line_km=G.abs_km.round(2), lat=G.lat.round(6), lon=G.lon.round(6),
                              utm52n_x=ux.round(1), utm52n_y=uy.round(1), ground_m=G.z, plan_m=G.p, radius_m=G.radius_m, kind=G.kind, terrain=G.terrain))
        d.to_csv(out / f"{r.lot_id}_points.csv", index=False, encoding="utf-8-sig")
        feats = [dict(type="Feature", properties=dict(type="공구 선형", lot_id=r.lot_id, lot_no=r.lot_no, lot_name=r.lot_name, line=r.line, km_from=r.km_from,
                                                      km_to=r.km_to, length_km=r.length_km, lot_type=r.lot_type),
                      geometry=dict(type="LineString", coordinates=[[round(a, 6), round(b, 6)] for a, b in zip(G.lon, G.lat)]))]
        for lab, km, lo, la, nm in (("시점", r.km_from, r.start_lon, r.start_lat, r.from_name), ("종점", r.km_to, r.end_lon, r.end_lat, r.to_name)):
            feats.append(dict(type="Feature", properties=dict(type=lab, lot_id=r.lot_id, name=nm, km=km), geometry=dict(type="Point", coordinates=[lo, la])))
        for q in st[st.lot_id == r.lot_id].itertuples():
            g = G[(G.abs_km >= q.from_km - 0.051) & (G.abs_km <= q.to_km + 0.051)]
            feats.append(dict(type="Feature", properties=dict(type=q.kind, lot_id=r.lot_id, no=int(q.no), from_km=q.from_km, to_km=q.to_km, length_km=q.length_km, max_depth_m=q.max_depth_m),
                              geometry=(dict(type="LineString", coordinates=[[round(a, 6), round(b, 6)] for a, b in zip(g.lon, g.lat)]) if len(g) > 1
                                        else dict(type="Point", coordinates=[q.lon, q.lat]))))
        for q in xs[xs.lot_id == r.lot_id].itertuples():
            feats.append(dict(type="Feature", properties=dict(type="하천 교차", lot_id=r.lot_id, km=q.km, size_class=q.size_class, upland_km2=q.upland_km2, name=q.name if isinstance(q.name, str) else ""),
                              geometry=dict(type="Point", coordinates=[q.lon, q.lat])))
        (out / f"{r.lot_id}.geojson").write_text(json.dumps(dict(type="FeatureCollection", name=f"{r.lot_id} {r.lot_name}", features=feats), ensure_ascii=False), encoding="utf-8")


def build_all(version, date):
    """[(파일명, 제목, 본문, head)]"""
    reg, st, xs, pts = load()
    return [(lot_href(r.lot_id), *build_lot(r, reg, st, xs, pts, version, date)) for r in reg.itertuples()]
