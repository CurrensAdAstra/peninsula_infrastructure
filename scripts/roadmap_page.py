"""단계별 개발계획 페이지(v0.3.28).

입력  data/roadmap_sections.csv, data/roadmap_phase1.csv, data/roadmap_phase2.csv, data/roadmap_annual.csv, data/roadmap_summary.json (11_roadmap.py)
출력  build() → (본문 HTML, head에 넣을 style)
"""
from __future__ import annotations

import html
import json

import pandas as pd

from common import DATA

PH = {"prep": ("#b08a00", "준비(조사·설계·용지)"), "civil": ("#2f6fb0", "노반·구조물"), "system": ("#e8590c", "궤도·전력·신호"), "test": ("#008f75", "시운전")}
AXC = {"서부": "#5b3fd1", "동부": "#008f75", "2단계": "#e8590c"}
KC = {"고속전철": "#5b3fd1", "직선화": "#e8590c", "개량": "#008f75", "신설": "#e8590c"}   # 신설은 직선화와 같은 색에 검은 테두리
CSS = """
.rm svg{max-width:100%;height:auto;font-family:inherit}
.rm .ax{font-size:12px;fill:#4a5560}
.rm .lb{font-size:13px;fill:#191919}
.rm .sm{font-size:11.5px;fill:#4a5560}
.rmleg{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:#4a5560;margin:.4em 0 .2em}
.rmleg i{display:inline-block;width:14px;height:10px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.rmtip{position:fixed;z-index:50;pointer-events:none;background:#191919;color:#fff;font-size:12.5px;line-height:1.45;padding:6px 9px;border-radius:6px;max-width:280px;white-space:pre-line;display:none}
.rm [data-tip]{cursor:default}
.rm [data-tip]:hover{filter:brightness(1.12)}
.step td:first-child{font-weight:700;text-align:center}
.p2k{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:1em 0}
.p2k div{border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.p2k b{display:block;font-size:22px}
.p2k span{color:var(--mut);font-size:13.5px}
.gap{border-left:4px solid #b4451f;background:#fdf4ef;padding:.7em 1em;margin:1em 0;border-radius:0 6px 6px 0}
"""
TIP_JS = """<div class="rmtip" id="rmtip"></div><script>(function(){const t=document.getElementById('rmtip');
document.querySelectorAll('.rm [data-tip]').forEach(e=>{e.addEventListener('mousemove',v=>{t.textContent=e.getAttribute('data-tip');t.style.display='block';
const w=t.offsetWidth,h=t.offsetHeight;t.style.left=Math.min(window.innerWidth-w-8,v.clientX+14)+'px';t.style.top=Math.max(8,v.clientY-h-10)+'px';});
e.addEventListener('mouseleave',()=>{t.style.display='none';});});})();</script>"""


def ym(m):
    y, r = divmod(int(round(m)), 12)
    return f"{y}년 {r}개월" if r else f"{y}년"


def esc(s):
    return html.escape(str(s), quote=True)


def gantt1(S):
    W, LEFT, RH, TOP = 980, 250, 34, 30
    mmax = int(-(-S.open_month.max() // 12) * 12)
    x = lambda m: LEFT + (W - LEFT - 16) * m / mmax
    H = TOP + RH * len(S) + 26
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="1단계 개통 구간별 일정">']
    for y in range(0, mmax // 12 + 1):
        out.append(f'<line x1="{x(y * 12):.1f}" y1="{TOP - 6}" x2="{x(y * 12):.1f}" y2="{H - 22}" stroke="#e1e5ea"/><text class="ax" x="{x(y * 12):.1f}" y="{TOP - 12}" text-anchor="middle">{y}년</text>')
    for i, r in enumerate(S.itertuples()):
        y0 = TOP + i * RH
        out.append(f'<rect x="{LEFT - 244}" y="{y0 + 8}" width="5" height="18" rx="2" fill="{AXC[r.axis]}"/><text class="lb" x="{LEFT - 232}" y="{y0 + 22}">{esc(r.name)}</text>')
        for k, a, b in (("prep", r.prep_from, r.civil_from), ("civil", r.civil_from, r.civil_to), ("system", r.civil_to, r.system_to), ("test", r.system_to, r.open_month)):
            out.append(f'<rect x="{x(a) + 1:.1f}" y="{y0 + 7}" width="{max(2, x(b) - x(a) - 2):.1f}" height="20" rx="3" fill="{PH[k][0]}" data-tip="{esc(r.name)}&#10;{PH[k][1]}: 착수 뒤 {ym(a)} ~ {ym(b)}({b - a:g}개월)"/>')
        out.append(f'<text class="sm" x="{x(r.open_month) + 5:.1f}" y="{y0 + 21}">개통 {ym(r.open_month)}</text>' if x(r.open_month) < W - 90 else
                   f'<text class="sm" x="{x(r.system_to) - 6:.1f}" y="{y0 + 21}" text-anchor="end" fill="#fff" style="fill:#fff">개통 {ym(r.open_month)}</text>')
    out.append(f'<text class="ax" x="{LEFT}" y="{H - 6}">착수 뒤 경과 시간</text></svg>')
    return "".join(out)


def gantt2(P, y_first, y_last):
    W, LEFT, RH, TOP = 980, 250, 26, 30
    x = lambda y: LEFT + (W - LEFT - 16) * (y - y_first) / (y_last - y_first + 1)
    H = TOP + RH * len(P) + 26
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="2단계 사업별 일정">']
    for y in range(y_first, y_last + 2):
        out.append(f'<line x1="{x(y):.1f}" y1="{TOP - 6}" x2="{x(y):.1f}" y2="{H - 22}" stroke="#e1e5ea"/>')
        if y <= y_last and (y - y_first) % 2 == 0:
            out.append(f'<text class="ax" x="{(x(y) + x(y + 1)) / 2:.1f}" y="{TOP - 12}" text-anchor="middle">{y}</text>')
    for i, r in enumerate(P.itertuples()):
        y0 = TOP + i * RH
        cost = f"{r.cost_high_tn:,.2f}조 원(상한)" if r.cost_low_tn == "" or pd.isna(r.cost_low_tn) else f"{float(r.cost_low_tn):,.2f}조 ~ {r.cost_high_tn:,.2f}조 원"
        out.append(f'<text class="lb" x="{LEFT - 244}" y="{y0 + 18}">{r.order}. {esc(r.name)}</text>')
        out.append(f'<rect x="{x(r.year_from) + 1:.1f}" y="{y0 + 5}" width="{x(r.year_to + 1) - x(r.year_from) - 2:.1f}" height="16" rx="3" fill="{KC[r.kind]}"{' stroke="#191919" stroke-width="2"' if r.kind == "신설" else ""} '
                   f'data-tip="{esc(r.name)} · {esc(r.work)}&#10;{r.year_from}~{r.year_to}년차(2단계 {r.p2_from}~{r.p2_to}년차) · {r.length_km:g} km&#10;{cost}"/>')
    out.append(f'<text class="ax" x="{LEFT}" y="{H - 6}">착수 뒤 연차(2단계는 {y_first}년차부터 20년)</text></svg>')
    return "".join(out)


def bars(AN, p1_years):
    W, H, LEFT, TOP, BOT = 980, 340, 52, 30, 40
    ymax = float(-(-AN.total.max() // 10) * 10)
    n = len(AN)
    bw = (W - LEFT - 10) / n
    yy = lambda v: TOP + (H - TOP - BOT) * (1 - v / ymax)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="연차별 투자액"><defs><pattern id="rmh" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           f'<rect width="6" height="6" fill="#f6c7a8"/><rect width="2.5" height="6" fill="{AXC["2단계"]}"/></pattern></defs>']
    for v in range(0, int(ymax) + 1, 10):
        out.append(f'<line x1="{LEFT}" y1="{yy(v):.1f}" x2="{W - 8}" y2="{yy(v):.1f}" stroke="#e1e5ea"/><text class="ax" x="{LEFT - 6}" y="{yy(v) + 4:.1f}" text-anchor="end">{v}</text>')
    out.append(f'<text class="ax" x="{LEFT - 44}" y="{TOP - 16}">조 원/년</text>')
    for i, r in enumerate(AN.itertuples()):
        x0, base = LEFT + i * bw + 2, 0.0
        vals = [("서부", r.서부, AXC["서부"], "경의고속철도"), ("동부", r.동부, AXC["동부"], "동해선 축"), ("2단계", r._4, AXC["2단계"], "2단계(직선화·신설, 사례 단가)"), ("상한", r._5, "url(#rmh)", "2단계 국경 철도 개량(상한)")]
        tip = f"{r.year}년차 합계 {r.total:,.1f}조 원" + "".join(f"&#10;{lab} {v:,.1f}" for _, v, _, lab in vals if v > 0)
        for _, v, col, _ in vals:
            if v <= 0:
                continue
            y1, y2 = yy(base + v), yy(base)
            out.append(f'<rect x="{x0:.1f}" y="{y1:.1f}" width="{bw - 4:.1f}" height="{max(0.5, y2 - y1 - 1):.1f}" fill="{col}" data-tip="{tip}"/>')
            base += v
        if r.year == 1 or r.year % 5 == 0 or r.year == p1_years + 1:
            out.append(f'<text class="ax" x="{x0 + bw / 2 - 2:.1f}" y="{H - BOT + 16}" text-anchor="middle">{r.year}</text>')
    xs = LEFT + p1_years * bw
    out.append(f'<line x1="{xs:.1f}" y1="{TOP}" x2="{xs:.1f}" y2="{H - BOT + 4}" stroke="#191919" stroke-dasharray="3 4"/><text class="sm" x="{xs + 6:.1f}" y="{TOP + 12}">2단계 시작</text>')
    pk = AN.loc[AN.total.idxmax()]
    out.append(f'<text class="sm" x="{LEFT + (pk.year - 1) * bw + bw + 4:.1f}" y="{yy(pk.total) + 12:.1f}">{pk.total:,.1f}조 원({int(pk.year)}년차)</text>')
    out.append(f'<text class="ax" x="{LEFT}" y="{H - 6}">착수 뒤 연차</text></svg>')
    return "".join(out)


def build(version, date):
    S = pd.read_csv(DATA / "roadmap_sections.csv").sort_values("open_month").reset_index(drop=True)
    Lr = pd.read_csv(DATA / "roadmap_phase1.csv")
    P = pd.read_csv(DATA / "roadmap_phase2.csv").fillna("")
    AN = pd.read_csv(DATA / "roadmap_annual.csv")
    Z = json.loads((DATA / "roadmap_summary.json").read_text(encoding="utf-8"))
    a, p1y = Z["assume"], Z["p1_years"]
    y2a, y2b = p1y + 1, p1y + Z["p2_years"]
    S1 = S.sort_values(["prep_from", "open_month"]).reset_index(drop=True)
    step = "".join(f'<tr><td>{i}</td><td><b>{r.name}</b><br><small>{r.lots} · 공구 {r.n_lots}개 · {r.length_km:,.1f} km</small></td><td class="n">{ym(r.prep_from)}</td><td class="n">{ym(r.civil_from)}</td>'
                   f'<td class="n">{ym(r.road_open)}</td><td class="n"><b>{ym(r.open_month)}</b></td><td>{r.critical_lot} {r.critical_lot_name}: {r.critical_why} {r.critical_months:g}개월</td><td class="n">{r.cost_tn:,.1f}</td></tr>'
                   for i, r in enumerate(S1.itertuples(), 1))
    crit = Lr.sort_values("civil_months", ascending=False).head(8)
    crow = "".join(f'<tr><td><a href="lot-{r.lot_id}.html">{r.lot_id} {r.lot_name}</a></td><td>{r.section}</td><td class="n">{r.civil_months:g}</td><td>{r.critical}</td>'
                   f'<td class="n">{r.longest_bridge_km:g}</td><td class="n">{r.x_large}</td><td class="n">{r.longest_tunnel_km:g}</td><td class="n">{r.tunnel_faces or "–"}</td></tr>' for r in crit.itertuples())
    n24 = int((Lr.civil_months <= a["earth_m"]).sum())
    prow = "".join(f'<tr><td>{r.order}</td><td><b>{r.name}</b><br><small>{r.work} · {r.length_km:g} km</small></td><td class="n">{r.p2_from}~{r.p2_to}</td><td class="n">{r.year_from}~{r.year_to}</td>'
                   f'<td class="n">{"–" if r.cost_low_tn == "" else f"{float(r.cost_low_tn):,.2f}"}</td><td class="n">{r.cost_high_tn:,.2f}{"<small> 상한</small>" if r.kind == "개량" else ""}</td><td>{r.why}</td></tr>' for r in P.itertuples())
    arow = "".join(f'<tr><td class="n">{r.year}</td><td class="n">{r.서부:,.1f}</td><td class="n">{r.동부:,.1f}</td><td class="n">{r._4:,.1f}</td><td class="n">{r._5:,.1f}</td><td class="n"><b>{r.total:,.1f}</b></td></tr>' for r in AN.itertuples())
    w_open, e_open = Z["west_open_month"], Z["east_open_month"]
    first = S.iloc[0]
    leg1 = "".join(f'<span><i style="background:{c}"></i>{t}</span>' for c, t in PH.values())
    leg2 = "".join(f'<span><i style="background:{KC[k]}{";outline:2px solid #191919" if k == "신설" else ""}"></i>{t}</span>' for k, t in (("고속전철", "고속전철로 직선화"), ("직선화", "일반열차 직선화"), ("개량", "기존 선형 개량·개궤"), ("신설", "신설")))
    leg3 = (f'<span><i style="background:{AXC["서부"]}"></i>경의고속철도</span><span><i style="background:{AXC["동부"]}"></i>동해선 축</span><span><i style="background:{AXC["2단계"]}"></i>2단계(직선화·신설, 사례 단가)</span>'
            f'<span><i style="background:repeating-linear-gradient(45deg,{AXC["2단계"]} 0 2.5px,#f6c7a8 2.5px 6px)"></i>2단계 국경 철도 개량(상한)</span>')
    body = f"""
<h1>단계별 개발계획</h1>
<p class="lead">경의고속철도, 동해선 축, 2단계의 순서로 진행합니다. 1단계는 공구를 한꺼번에 벌여 <b>착수 뒤 {ym(e_open)}</b>에 끝내고, 2단계는 그 뒤 <b>20년</b>에 걸쳐 나눠 합니다.
공기는 지질조사와 공급능력 검증 전에 제가 잡은 가정으로 계산한 개념 일정입니다.</p>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#order">진행 순서</a><a href="#p1">1단계 일정</a><a href="#crit">공기를 정하는 공구</a><a href="#p2">2단계 일정</a><a href="#money">연차별 투자</a><a href="#assume">가정</a><a href="#limits">한계</a></nav>

<div class="p2k">
<div><b>{ym(first.open_month)}</b><span>첫 개통: {first['name']}</span></div>
<div><b>{ym(w_open)}</b><span>경의고속철도 전 구간 개통(군사분계선–신의주)</span></div>
<div><b>{ym(e_open)}</b><span>동해선 축 전 구간 개통(군사분계선–두만강 국경)</span></div>
<div><b>{y2a}~{y2b}년차</b><span>2단계 20년. 사업 {len(P)}개, {Z['p2_km']:,.0f} km</span></div>
<div><b>{Z['p1_peak_tn']:,.0f}조 원</b><span>1단계 투자가 가장 몰리는 해({Z['p1_peak_year']}년차). 2단계는 한 해 평균 {Z['p2_annual_mean_tn']:,.1f}조 원</span></div>
</div>

<h2 id="order">진행 순서</h2>
<p class="sec-lead">"착수"는 북측 접근과 법적 권한이 확보돼 조사를 시작하는 날입니다. 달력 연도는 정하지 않았습니다. 조사·설계 인력을 우선순위대로 넣기 때문에 준비 착수가 석 달씩 차이 납니다.</p>
<div class="tw"><table class="step"><thead><tr><th>순서</th><th>개통 구간</th><th class="n">준비 착수</th><th class="n">노반 착공</th><th class="n">고속도로 개통</th><th class="n">철도 개통</th><th>공기를 정하는 공구</th><th class="n">사업비(조 원)</th></tr></thead><tbody>
{step}
<tr><td>7</td><td><b>2단계</b><br><small>사업 {len(P)}개 · {Z['p2_km']:,.0f} km</small></td><td class="n" colspan="3">{y2a}년차 시작(기존선 상태 조사는 그 전부터)</td><td class="n"><b>{y2b}년차 완료</b></td><td><a href="#p2">아래 2단계 일정</a></td><td class="n">{Z['p2_low_tn']:,.0f} ~ {Z['p2_high_tn']:,.0f}</td></tr>
</tbody></table></div>
<ul>
<li><b>경의선이 먼저입니다.</b> 군사분계선–평양을 가장 먼저 준비하고, 평양–신의주가 석 달 뒤에 따라갑니다. 서부는 평지가 많아 두 구간 모두 토공 공기({a['earth_m']:g}개월)가 전체를 정합니다.</li>
<li><b>동해선은 여섯 달 뒤에 시작하되, 오래 걸리는 구간부터 합니다.</b> 함흥–청진은 긴 교량과 터널이 있어 가장 오래 걸리므로 남쪽 군사분계선–원산과 같은 때에 준비를 시작합니다. 원산–함흥과 청진–두만강은 그 뒤입니다.</li>
<li><b>동해선은 남쪽부터 열립니다.</b> 군사분계선–원산 {ym(S[S.section == 'E1'].open_month.iloc[0])}, 원산–함흥 {ym(S[S.section == 'E2'].open_month.iloc[0])}, 함흥–청진 {ym(S[S.section == 'E3'].open_month.iloc[0])}, 청진–두만강 국경 {ym(S[S.section == 'E4'].open_month.iloc[0])}입니다.</li>
<li><b>고속도로는 같은 공구에서 함께 짓습니다.</b> 노반이 끝나고 {a['road_after_m']:g}개월 뒤에 구간별로 먼저 엽니다. 철도보다 {a['system_m'] + a['test_m'] - a['road_after_m']:g}개월 빠릅니다.</li>
<li><b>2단계는 1단계가 끝난 다음 해부터입니다.</b> 다만 기존선 상태 조사는 경의선이 열리는 5년차쯤부터 미리 하는 것이 좋습니다. 이 조사는 일정표에 넣지 않았습니다.</li>
</ul>

<h2 id="p1">1단계 일정: 최대한 빨리</h2>
<div class="rm">{gantt1(S1)}</div>
<div class="rmleg">{leg1}</div>
<p class="note">막대에 커서를 올리면 기간이 나옵니다. 공구 {len(Lr)}개를 구간마다 동시에 착공하고 24시간 3교대로 일하는 것을 가정했습니다. 궤도·전력·신호는 구간의 마지막 노반이 끝난 뒤 {a['system_m']:g}개월, 시운전은 {a['test_m']:g}개월로 잡았습니다.
지금 사업비 모델은 서부 {Z['model_period']['서부']}년, 동부 {Z['model_period']['동부']}년에 고르게 쓴다고 보는데, 이 일정은 각각 {ym(w_open)}, {ym(e_open)}으로 그보다 조금 짧습니다.</p>

<h2 id="crit">공기를 정하는 공구</h2>
<p class="sec-lead">공구의 노반·구조물 공기는 토공, 가장 긴 교량, 가장 긴 터널 가운데 가장 오래 걸리는 것으로 정했습니다. 공구 {len(Lr)}개 가운데 {n24}개는 토공 {a['earth_m']:g}개월이 정하고, 나머지는 아래처럼 교량이 정합니다.</p>
<div class="tw"><table><thead><tr><th>공구</th><th>구간</th><th class="n">노반 공기(개월)</th><th>정하는 것</th><th class="n">가장 긴 교량(km)</th><th class="n">대하천 교차</th><th class="n">가장 긴 터널(km)</th><th class="n">막장 수</th></tr></thead><tbody>{crow}</tbody></table></div>
<ul>
<li><b>터널보다 교량이 공기를 정합니다.</b> 가장 긴 터널(김책1공구 6.2 km)도 사갱을 내 막장을 여럿 쓰면 약 {Lr.tunnel_months.max():g}개월로, 토공 공기 안에 들어옵니다. 사갱을 낼 수 있는지는 지질조사 뒤에 압니다.</li>
<li><b>대하천 교량이 가장 위험합니다.</b> 물이 적은 철에만 기초를 놓는다고 보고 {a['bridge_river_m']:g}개월을 더했습니다. 단천·선봉 쪽 공구가 여기에 걸려 동해선 전체 개통 시점을 정합니다.</li>
</ul>

<h2 id="p2">2단계 일정: 20년에 걸쳐</h2>
<p class="sec-lead">1단계가 끝난 다음 해({y2a}년차)부터 {y2b}년차까지입니다. 한 해에 많아야 다섯 개 사업이 겹치도록 나눴습니다. 순서는 ① 앞선 사업이 있어야 하는 것, ② 이어지는 노선의 값어치, ③ 지형이 쉬운 것부터로 정했습니다.</p>
<div class="rm">{gantt2(P, y2a, y2b)}</div>
<div class="rmleg">{leg2}</div>
<div class="tw"><table class="step"><thead><tr><th>순서</th><th>사업</th><th class="n">2단계 연차</th><th class="n">착수 뒤 연차</th><th class="n">노반·궤도(조 원)</th><th class="n">사례·지형 단가(조 원)</th><th>이 순서인 까닭</th></tr></thead><tbody>{prow}</tbody></table></div>
<ul>
<li><b>먼저 하는 것:</b> 서울–원산 고속전철과 평양–남포입니다. 서울–원산이 끝나야 평양–원산이 세포–원산을 함께 쓸 수 있습니다.</li>
<li><b>가운데:</b> 평양–원산 동서 연결(사리원–평산–세포)과 신안주–강계, 이어서 남포–해주와 길주–혜산입니다.</li>
<li><b>마지막:</b> 압록강–두만강 국경 철도와 청수–만포 신설입니다. 지형이 가장 험하고 수요가 가장 불확실합니다. 청수–만포는 착수 전에 수요를 다시 확인하는 관문을 두었습니다.</li>
<li>함흥–장진은 방법만 비교하고 채택하지 않았으므로 일정에 없습니다(<a href="phase2.html#jangjin">검토</a>).</li>
</ul>

<h2 id="money">연차별 투자</h2>
<div class="rm">{bars(AN, p1y)}</div>
<div class="rmleg">{leg3}</div>
<div class="gap"><b>1단계를 최대한 빨리 하면 돈이 3~4년차에 몰립니다.</b> {Z['p1_peak_year']}년차 한 해에 {Z['p1_peak_tn']:,.1f}조 원이 듭니다. 지금 사업비 모델(서부 {Z['model_period']['서부']}년·동부 {Z['model_period']['동부']}년에 고르게)의 최대 연 {Z['model_peak_tn']:,.1f}조 원의 두 배가 넘습니다.
총액 {Z['p1_total_tn']:,.2f}조 원은 같습니다. 이만한 돈과 인력·자재를 한 해에 댈 수 있는지가 "최대한 빨리"의 실제 한계입니다. 댈 수 없으면 동해선의 뒤쪽 구간(원산–함흥, 청진–두만강)부터 늦추는 것이 우선순위에 맞습니다.</div>
<p class="note">1단계는 공구별 기본 사업비를 준비 {a['share']['prep']:.0%}, 노반·구조물 {a['share']['civil']:.0%}, 궤도·시스템·시운전 {a['share']['system']:.0%}로 나눠 각 기간에 고르게 폈습니다.
2단계는 높은 쪽 값(국내 선형개량 사례 단가 km당 {a['bench_tn_km'] * 1e4:,.0f}억 원, 청수–만포는 지형 단가)을 썼습니다. 합계 {Z['p2_high_tn']:,.1f}조 원이고, 이 가운데 국경 철도 개량 {Z['p2_border_km']:,.0f} km의 {Z['p2_high_tn'] - Z['p2_high_wo_border_tn']:,.1f}조 원은 선형까지 고친 사례 단가를 곱한 상한입니다(빗금).
노반·궤도만 셈한 낮은 쪽은 {Z['p2_low_tn']:,.1f}조 원이며 국경 철도 개량이 빠져 있습니다. 2단계는 한 해 {Z['p2_annual_min_tn']:,.1f}조 ~ {Z['p2_annual_max_tn']:,.1f}조 원입니다.</p>
<details><summary>연차별 표</summary>
<div class="tw"><table><thead><tr><th class="n">연차</th><th class="n">경의고속철도</th><th class="n">동해선 축</th><th class="n">2단계</th><th class="n">2단계 국경 개량(상한)</th><th class="n">합계(조 원)</th></tr></thead><tbody>{arow}</tbody></table></div></details>

<h2 id="assume">가정</h2>
<div class="tw"><table><thead><tr><th>항목</th><th>값</th><th>비고</th></tr></thead><tbody>
<tr><td>우선순위</td><td>경의선 → 동해선 → 2단계</td><td>사용자 결정(2026-12-27)</td></tr>
<tr><td>속도</td><td>1단계는 최대한 빨리, 2단계는 20년</td><td>사용자 결정(2026-12-27)</td></tr>
<tr><td>준비 기간</td><td>12개월(동해선 산지 구간 15개월)</td><td>측량·지반조사, 불발탄·지뢰 조사, 설계·시공 일괄 발주, 용지. 제 가정</td></tr>
<tr><td>준비 착수 간격</td><td>우선순위대로 3개월씩</td><td>조사·설계 인력을 경의선부터 넣는다는 가정</td></tr>
<tr><td>작업</td><td>24시간 3교대, 공구 동시 착공</td><td>제 가정. 겨울 공사 중단을 넣지 않았습니다</td></tr>
<tr><td>토공</td><td>공구(약 20 km)마다 {a['earth_m']:g}개월</td><td>제 가정</td></tr>
<tr><td>교량</td><td>{a['bridge_base_m']:g}개월 + 가장 긴 교량 km당 {a['bridge_per_km']:g}개월, 대하천 교차가 있으면 +{a['bridge_river_m']:g}개월</td><td>제 가정</td></tr>
<tr><td>터널</td><td>갱구 준비 {a['tun_portal_m']:g}개월 + 굴진(막장마다 월 {a['tun_rate']:g} m) + 마감 {a['tun_finish_m']:g}개월. {a['adit_km']:g} km마다 사갱 하나</td><td>발파 굴착(NATM). 암질을 보지 않은 제 가정</td></tr>
<tr><td>궤도·전력·신호, 시운전</td><td>{a['system_m']:g}개월, {a['test_m']:g}개월</td><td>제 가정. 궤도는 먼저 끝난 공구부터 깔 수 있습니다</td></tr>
<tr><td>2단계 사업별 기간</td><td>2~7년</td><td>연장과 지형을 보고 손으로 정했습니다</td></tr>
</tbody></table></div>

<h2 id="limits">한계와 남은 일</h2>
<ul>
<li><b>공기는 실증한 값이 아닙니다.</b> 지질, 겨울 공사 중단(북부 산지), 홍수기, 자재·장비·인력 공급, 불발탄·지뢰 제거에 걸리는 시간을 조사하지 않았습니다. 기본계획도 일정표는 임계경로와 공급능력을 실증한 뒤에 만든다고 적고 있습니다.</li>
<li><b>단계 승인을 넣지 않았습니다.</b> 공구는 모두 G0(개념) 단계입니다. 승인(G0~G5)에 걸리는 시간은 준비 기간 12~15개월 안에 들어간다고 봤는데, 빠듯합니다.</li>
<li><b>남측 연결과 맞추지 않았습니다.</b> 경의선은 남측 서울–도라산 고속전철, 동해선은 강릉–제진 개통과 맞아야 직통 운행이 됩니다. 남측 일정은 이 계획 밖입니다.</li>
<li><b>국제 연결.</b> 신의주–단둥 국경 철도교와 두만강 쪽 연결은 상대국과의 협의 일정에 달려 있습니다.</li>
<li><b>화물은 기존선이 맡습니다.</b> 1단계 동안 자재 수송과 일반·화물열차는 기존선에 기대는데, 기존선 응급 복구의 범위와 일정은 이 계획에 없습니다.</li>
<li><b>2단계 순서는 수요를 보지 않고 정했습니다.</b> 물동량과 여객 수요를 추정하면 순서가 바뀔 수 있습니다. 국경 철도 개량비는 상한만 있습니다.</li>
</ul>
<p class="meta">개념계획 {version} · {date} · 자료: <a href="downloads/roadmap_sections.csv">roadmap_sections.csv</a> · <a href="downloads/roadmap_phase1.csv">roadmap_phase1.csv</a> · <a href="downloads/roadmap_phase2.csv">roadmap_phase2.csv</a> · <a href="downloads/roadmap_annual.csv">roadmap_annual.csv</a></p>
{TIP_JS}
"""
    return body, f"<style>{CSS}</style>"
