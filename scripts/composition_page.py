"""철로 구성 페이지: 회랑을 고속철도·일반철도·고속도로로 나눠 보여 준다.

입력  data/lot_register.csv, data/station_register.csv, data/timetable_summary.json, data/facility_register.csv, data/model_summary.json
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
.gap{border-left:4px solid #b4451f;background:#fdf4ef;padding:.7em 1em;margin:1em 0;border-radius:0 6px 6px 0}
"""
COL = {"고속철도": "#5b3fd1", "일반철도": "#008f75", "고속도로": "#5f6b78"}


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
    alt = pd.read_csv(DATA / "alignment_alternatives.csv")
    k1 = alt[(alt.axis == "서부") & (alt.decision == "채택") & alt.rep.astype(bool)].iloc[0]
    share_dc = k1.cost_civil_f_tn - k1.cost_civil_h_tn          # 같은 선형을 화물 기울기(12.5‰)로 놓을 때 느는 노반·궤도 공사비
    sep_cost = W["rail"] * 1.2                                   # 일반철도를 따로 한 줄 더 놓을 때(같은 연장·단가, 예비비 20%)
    Lmax = max(W["L"], E["L"])

    def lane(mode, km):
        if km is None:
            return f'<div>{mode}</div><div class="bar"><i class="none" style="width:{W["L"] / Lmax * 100:.1f}%"></i></div><div class="v">계획 없음</div>'
        return f'<div>{mode}</div><div class="bar"><i style="width:{km / Lmax * 100:.1f}%;background:{COL[mode]}"></i></div><div class="v">{km:,.1f} km</div>'
    lanes = ('<div class="ax">서부축 · 군사분계선–신의주</div>' + lane("고속철도", W["L"]) + lane("일반철도", None) + lane("고속도로", W["L"])
             + '<div class="ax">동부축 · 군사분계선–두만강 국경</div>' + lane("일반철도", E["L"]) + lane("고속도로", E["L"]))
    body = f"""
<h1>철로 구성: 고속철도·일반철도·고속도로</h1>
<p class="lead">두 축의 회랑에 무엇을 놓는지 종류별로 정리했습니다. 서부축은 <b>고속철도(화물 공용)와 고속도로</b>, 동부축은 <b>일반철도와 고속도로</b>입니다.
북측 신설은 고속철도 {W['L']:,.1f} km, 일반철도 {E['L']:,.1f} km, 고속도로 {W['L'] + E['L']:,.1f} km입니다.</p>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#sum">한눈에</a><a href="#hsr">고속철도</a><a href="#conv">일반철도</a><a href="#road">고속도로</a><a href="#limit">한계와 남은 일</a></nav>

<h2 id="sum">한눈에</h2>
<div class="lane" role="img" aria-label="축별 구성: 서부축 고속철도와 고속도로 각 {W['L']:,.1f} km, 일반철도 계획 없음. 동부축 일반철도와 고속도로 각 {E['L']:,.1f} km">{lanes}</div>
<div class="tw"><table class="cmx"><thead><tr><th>축</th><th>고속철도</th><th>일반철도</th><th>고속도로</th></tr></thead><tbody>
<tr><td><b>서부축</b><small>군사분계선–신의주</small></td>
<td><b>{W['L']:,.1f} km</b><small>경의고속철도 · 여객·화물 공용 · 최고 350 km/h · {W['rail']:,.2f}조 원</small></td>
<td class="no">따로 놓지 않음<small>고속철도 선로를 함께 씁니다. 낮 여객, 밤 화물(<a href="#share">비교</a>)</small></td>
<td><b>{W['L']:,.1f} km</b><small>왕복 4차로 · 철도와 같은 회랑 · {W['road']:,.2f}조 원</small></td></tr>
<tr><td><b>동부축</b><small>군사분계선–두만강 국경</small></td>
<td class="no">없음<small>동해선 축은 고속선이 아니라 혼용선입니다</small></td>
<td><b>{E['L']:,.1f} km</b><small>동해선 축 · 여객·화물 혼용 · 최고 260 km/h · {E['rail']:,.2f}조 원</small></td>
<td><b>{E['L']:,.1f} km</b><small>왕복 4차로 · 철도와 같은 회랑 · {E['road']:,.2f}조 원</small></td></tr>
<tr><td><b>합계</b></td><td><b>{W['L']:,.1f} km</b><small>{W['rail']:,.2f}조 원</small></td><td><b>{E['L']:,.1f} km</b><small>{E['rail']:,.2f}조 원</small></td>
<td><b>{W['L'] + E['L']:,.1f} km</b><small>{W['road'] + E['road']:,.2f}조 원</small></td></tr>
</tbody></table></div>
<p class="meta">금액은 예비비를 붙이기 전 값입니다. 철도 {sc['rail']:,.2f} + 고속도로 {sc['road']:,.2f} + 전력·통신·가설·물류 {sc['other']:,.2f} + 국제연결 {sc['intl']:,.2f} + 예비비 {sc['contingency']:,.2f} = {sc['total']:,.2f}조 원.
남측 구간(광명–도라산, 제진–군사분계선)은 기존선을 쓰므로 여기에 없습니다.</p>

<h2 id="hsr" style="color:{COL['고속철도']}">고속철도: 경의고속철도</h2>
<p class="sec-lead">서부축에만 있습니다. 군사분계선에서 개성·평양을 거쳐 신의주까지 가는 고속 신선이며, 일반철도의 화물 수송도 이 선로가 맡습니다. <a href="lines.html#west">노선 상세</a></p>
<div class="tw"><table class="spec"><tbody>
<tr><th>구간·연장</th><td>군사분계선–신의주 {W['L']:,.1f} km, 공구 {W['lots']}개</td></tr>
<tr><th>선로</th><td>복선, 표준궤 1,435 mm, 교류 25 kV 전철</td></tr>
<tr><th>쓰임</th><td>낮에는 여객열차, 밤에는 화물열차(v0.3.14)</td></tr>
<tr><th>최고속도</th><td>350 km/h</td></tr>
<tr><th>최소 곡선반경</th><td>6,100 m</td></tr>
<tr><th>최대 기울기</th><td>12.5‰(화물열차 고려)</td></tr>
<tr><th>역</th><td>{W['n_stn']}곳: {W['stn']}</td></tr>
<tr><th>소요시간</th><td>모든 역 정차 {tt['서부']['allstop_min']:,.0f}분, 정차 없이 {tt['서부']['nonstop_min']:,.0f}분</td></tr>
<tr><th>터널·교량 후보</th><td>터널 {W['tn']:,.1f} km · 교량 {W['br']:,.1f} km(연장의 {(W['tn'] + W['br']) / W['L']:.0%})</td></tr>
<tr><th>전력·유지보수</th><td>변전소 {W['ss']}곳 · 관리소 {W['mo']}곳</td></tr>
<tr><th>철도 사업비</th><td>{W['rail']:,.2f}조 원(예비비 전, km당 {W['rail_u']:,.0f}억 원)</td></tr>
<tr><th>연결</th><td>남쪽은 기존 경의선·경부고속선(광명–도라산), 북쪽은 신의주에서 중국 단둥</td></tr>
</tbody></table></div>

<h2 id="conv" style="color:{COL['일반철도']}">일반철도: 동해선 축</h2>
<p class="sec-lead">동부축에만 있습니다. 여객열차와 화물열차가 같은 선로를 쓰는 복선 전철입니다. <a href="lines.html#east">노선 상세</a></p>
<div class="tw"><table class="spec"><tbody>
<tr><th>구간·연장</th><td>군사분계선–두만강 국경 {E['L']:,.1f} km, 공구 {E['lots']}개</td></tr>
<tr><th>선로</th><td>복선, 표준궤 1,435 mm, 교류 25 kV 전철</td></tr>
<tr><th>쓰임</th><td>여객·화물 혼용</td></tr>
<tr><th>최고속도</th><td>260 km/h(KTX-이음의 최고속도, v0.3.15). 가장 급한 곡선(반경 2,900 m)에서는 약 253 km/h로 줄입니다</td></tr>
<tr><th>최소 곡선반경</th><td>2,900 m</td></tr>
<tr><th>최대 기울기</th><td>12.5‰(화물열차 고려)</td></tr>
<tr><th>역</th><td>{E['n_stn']}곳: {E['stn']}</td></tr>
<tr><th>소요시간</th><td>모든 역 정차 {tt['동부']['allstop_min']:,.0f}분, 정차 없이 {tt['동부']['nonstop_min']:,.0f}분</td></tr>
<tr><th>터널·교량 후보</th><td>터널 {E['tn']:,.1f} km · 교량 {E['br']:,.1f} km(연장의 {(E['tn'] + E['br']) / E['L']:.0%})</td></tr>
<tr><th>전력·유지보수</th><td>변전소 {E['ss']}곳 · 관리소 {E['mo']}곳</td></tr>
<tr><th>철도 사업비</th><td>{E['rail']:,.2f}조 원(예비비 전, km당 {E['rail_u']:,.0f}억 원)</td></tr>
<tr><th>연결</th><td>남쪽은 공사 중인 동해북부선(강릉–제진, 단선), 북쪽은 두만강에서 러시아 하산(궤간 1,520 mm와 접속)</td></tr>
</tbody></table></div>
<h3 id="share">서부축: 고속철도와 일반철도가 선로를 함께 쓸 것인가</h3>
<p><b>함께 쓰기로 정했습니다(v0.3.14).</b> 기존 경의선(평부선·평의선)은 쓰지 않는 것이 전제라 서부축 화물을 실을 선로가 따로 필요한데, 비용을 가장 적게 들이는 방법이 경의고속철도를 함께 쓰는 것입니다.
낮에는 여객열차가, 밤에는 화물열차가 다닙니다.</p>
<div class="tw"><table><thead><tr><th>방법</th><th class="n">더 드는 돈</th><th>내용</th></tr></thead><tbody>
<tr><td><b>함께 쓰기</b>(채택)</td><td class="n">약 {share_dc:,.2f}조 원</td><td>같은 선형을 화물열차가 오를 수 있는 기울기 12.5‰로 놓습니다. 여객전용 35‰일 때보다 터널 후보가 {k1.tunnel_km_h:,.1f} km에서 {k1.tunnel_km_f:,.1f} km로, 교량 후보가 {k1.bridge_km_h:,.1f} km에서 {k1.bridge_km_f:,.1f} km로 늘어납니다(노반·궤도 공사비 {k1.cost_civil_h_tn:,.2f} → {k1.cost_civil_f_tn:,.2f}조 원, 터널 기준 깎기 50 m).</td></tr>
<tr><td>일반철도를 따로 놓기</td><td class="n">약 {sep_cost:,.1f}조 원</td><td>복선전철 {W['L']:,.0f} km를 한 줄 더 놓습니다(경의고속철도와 같은 단가, 예비비 포함으로 어림).</td></tr>
</tbody></table></div>
<div class="gap"><b>함께 쓰면 생기는 제약.</b> 밤 시간은 보통 선로 유지보수에 쓰므로 화물열차와 시간을 나눠야 합니다. 고속용으로 기울인 곡선(캔트)은 느린 화물열차에 맞지 않을 수 있고, 무거운 화물열차는 궤도 보수 주기를 줄입니다.
완행 여객열차를 낮에 섞으면 고속열차 선로용량이 줄어듭니다. 선로용량과 야간 운영 계획은 계산하지 않았습니다.</div>

<h2 id="road" style="color:{COL['고속도로']}">고속도로</h2>
<p class="sec-lead">두 축 모두에 있습니다. 철도와 같은 회랑을 같은 길이로 지난다고 가정했고, 도로만의 선형은 아직 만들지 않았습니다.</p>
<div class="tw"><table class="spec"><thead><tr><th></th><th>서부축</th><th>동부축</th></tr></thead><tbody>
<tr><th>구간</th><td>군사분계선–개성–평양–신의주</td><td>군사분계선–원산–청진–두만강 국경</td></tr>
<tr><th>연장</th><td>{W['L']:,.1f} km</td><td>{E['L']:,.1f} km</td></tr>
<tr><th>차로</th><td colspan="2">왕복 4차로 기본</td></tr>
<tr><th>사업비</th><td>{W['road']:,.2f}조 원(km당 {W['road_u']:,.0f}억 원)</td><td>{E['road']:,.2f}조 원(km당 {E['road_u']:,.0f}억 원)</td></tr>
<tr><th>남측 연결</th><td>서울–문산 고속도로(운영), 문산–도라산 고속도로(착공 미확인)</td><td>동해고속도로 속초–고성(건설계획 반영, 예비타당성조사 전)</td></tr>
<tr><th>국경</th><td>신압록강대교 접속 6.2 km는 국제연결 비용에 따로 있음</td><td>국경 도로 연결은 계획에 없음</td></tr>
</tbody></table></div>
<p class="meta">나들목, 분기점, 휴게소, 도로 터널·교량은 정하지 않았습니다. 도로는 철도보다 급한 기울기와 작은 곡선을 쓸 수 있어 실제 선형과 구조물 비율은 철도와 다릅니다.</p>

<h2 id="limit">한계와 남은 일</h2>
<ul class="caveat">
<li><b>낮 여객·밤 화물 운영을 검증하지 않았습니다.</b> 선로용량, 야간 유지보수 시간, 화물역 위치, 곡선 기울임과 화물열차의 적합성이 남아 있습니다.</li>
<li><b>고속철도와 일반철도의 단가가 같은 표에서 나옵니다.</b> 둘 다 '복선전철' 지형별 단가를 썼습니다. 고속선의 궤도·신호·전차선 규격 차이는 금액에 들어 있지 않습니다.</li>
<li><b>고속도로 선형이 없습니다.</b> 철도 선형의 길이를 그대로 빌렸습니다. 도로 선형을 따로 만들면 연장과 사업비가 달라집니다.</li>
<li><b>동부축 속도는 차량 기준입니다.</b> 부산–강릉을 달리는 KTX-이음의 최고속도 260 km/h를 썼습니다. 곡선은 250 km/h급(반경 2,900 m)이라 일부 곡선에서 속도를 조금 줄입니다. 화물열차와 섞였을 때의 선로용량은 보지 않았습니다.</li>
<li><b>도로와 철도를 한 회랑에 나란히 놓는 배치</b>(간격, 공용 구조물, 통합관로)는 설계하지 않았습니다.</li>
</ul>
<p class="meta">개념계획 {version} · {date}. 수치는 <a href="lots.html">공구</a> 합계에서 계산했습니다.</p>
"""
    return body, f"<style>{CSS}</style>"
