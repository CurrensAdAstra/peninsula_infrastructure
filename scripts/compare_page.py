"""2013~2014년 개성–평양–신의주 고속철도·고속도로 계획(북·중 합의)과 이 계획의 경의고속철도 비교 페이지.

2013~2014년 계획의 값은 언론 보도에서 옮긴 것이다(원문 계약서·합의서는 보지 못했다). 출처는 SRC.
이 계획의 값은 07이 넘겨 주는 자료(선형 대안표, 모형 요약, 시간표, 공구)에서 읽는다.
"""
from __future__ import annotations

SRC = {
    "T": ("통일뉴스 2016-12-26", "http://www.tongilnews.com/news/articleView.html?idxno=119254"),
    "Y": ("YTN 2013-12-12", "https://www.ytn.co.kr/_ln/0101_201312120517416283"),
    "C": ("건설경제 2014-02-25 기고(한국건설산업연구원 게재)", "https://www.cerik.re.kr/board/debate/1692"),
    "E": ("이투데이 2013-12-23", "https://www.etoday.co.kr/news/view/841737"),
}
CSS = """
.cmp td,.cmp th{vertical-align:top}
.cmp td:first-child{font-weight:600;white-space:nowrap}
.cmp small{display:block;color:var(--mut);font-weight:400;margin-top:2px}
.cmp sup a{text-decoration:none}
.gap{border-left:4px solid #b4451f;background:#fdf4ef;padding:.7em 1em;margin:1em 0;border-radius:0 6px 6px 0}
.rt{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;margin:1em 0}
.rt div{border:1px solid var(--line);border-radius:8px;padding:12px 14px}
.rt h3{margin:.1em 0 .5em;font-size:16px}
.rt p{margin:.3em 0;line-height:1.9}
.rt em{font-style:normal;background:#fdf4ef;border:1px solid #e9c9b8;border-radius:4px;padding:0 5px}
"""


def build(version, date, k1, k2, ax, tt, lot):
    def s(*keys):
        return "".join(f'<sup><a href="#src-{k}">[{k}]</a></sup>' for k in keys)

    g = lot[lot.axis == "서부"]
    tun, bri = g.tunnel_km.sum(), g.bridge_km.sum()
    dk, dc = k2.length_km - k1.length_km, k2.cost_struct_tn - k1.cost_struct_tn
    rows = [
        ("성격", f"북측 국가경제개발위원회와 중국 쪽 투자 컨소시엄의 계약. 2013년 12월 8일 잠정 합의, 2014년 2월 24일 계약{s('C', 'T')}<small>실제로 착공되지 않았습니다</small>",
         "민간이 만든 개념계획(G0). 통일 이후를 가정합니다<small>공개 자료(OSM·DEM)로 만든 선별용 선형</small>"),
        ("구간", f"개성–평양–신의주{s('T')}", "군사분계선–개성–평양–신의주(국경). 남쪽은 서울·광명으로 이어집니다"),
        ("연장", f"376 km{s('T', 'E')}<small>2013년 12월 보도는 약 380 km{s('Y')}. 개성–평양 189 km, 평양–신의주 187 km{s('E')}</small>", f"{k1.length_km:,.1f} km<small>군사분계선부터 국경까지</small>"),
        ("해주", f"<b>경유합니다.</b> 역 목록에 해주가 있고{s('T')}, 주신 지도에서도 선이 개성에서 서쪽으로 해주까지 간 뒤 북쪽으로 꺾입니다",
         f"<b>경유하지 않습니다.</b> 개성에서 사리원으로 바로 갑니다<small>이 계획이 따로 그려 본 해주 경유안은 {dk:,.0f} km 길고 노반·궤도 공사비가 {dc:,.2f}조 원 많습니다. 그 안은 도시 안 기존 철도 자리 처리를 하지 않아 소요시간은 바로 견줄 수 없습니다</small>"),
        ("역", f"7곳: 신의주, 정주, 신안주, 평양, 사리원, 해주, 개성{s('T')}", f"{tt['stops']}곳: 개성, 사리원, 평양, 순안(평양국제공항), 신안주, 정주, 신의주"),
        ("철도", f"복선 고속철도. 설계속도 300 km/h, 운행속도 250 km/h{s('T')}<small>2013년 12월 합의 보도는 '시속 200 km 이상'{s('C', 'Y')}</small>",
         "복선 여객전용 고속철도. 최고 350 km/h, 최대 기울기 35‰<small>화물·일반열차는 기존선이 맡습니다</small>"),
        ("고속도로", f"철도와 함께 건설. 왕복 4차선{s('T')}<small>2013년 12월 합의 보도는 왕복 8차선, 시속 120 km 이상{s('C', 'Y')}</small>", "철도와 나란히 놓는 왕복 4차로<small>도시 안 기존 철도 자리 구간에서는 시가지 밖으로 돌립니다</small>"),
        ("소요시간", "보도에서 찾지 못했습니다<small>376 km를 운행속도 250 km/h로 쉬지 않고 달리면 약 90분(제가 나눈 값)</small>",
         f"정차 없이 {tt['nonstop_min']:,.0f}분, 역마다 서면 {tt['allstop_min']:,.0f}분<small>북측 구간, 역당 {tt['dwell_per_stop']:g}분 정차</small>"),
        ("터널·교량", "보도에서 찾지 못했습니다", f"터널 후보 {tun:,.1f} km · 교량 후보 {bri:,.1f} km<small>연장의 {(tun + bri) / k1.length_km:.0%}. 지형자료로 뽑은 후보</small>"),
        ("사업비", f"240억 달러{s('T')}<small>2013년 12월 보도는 약 14조 원{s('Y')}. 출처마다 다릅니다</small>",
         f"{ax['total']:,.2f}조 원<small>철도·고속도로·전력·통신, 예비비 20% 포함. 국내 단가(2019년 가격 기준 등)로 셈한 개략값</small>"),
        ("공사 기간", f"6년{s('T')}<small>2013년 12월 합의 보도는 5년{s('C', 'Y')}</small>", f"{ax['period']}년(사업비 배분에 쓰는 가정)"),
        ("재원·방식", f"BOT: 투자자가 짓고 30년 운영한 뒤 넘김. 대가로 광산 개발권{s('T')}", "정하지 않았습니다. 재원과 사업 방식은 이 계획의 범위 밖입니다"),
        ("시공 분담", f"개성–평양은 한국 기업, 평양–신의주는 중국 기업이라는 보도{s('E')}", "약 20 km 단위 공구 " + f"{len(g)}개로 나눴습니다. 누가 맡는지는 정하지 않았습니다"),
        ("기존선", "보도에서 찾지 못했습니다", "도시 안에서는 기존 철도 자리를 넓혀 씁니다. 기존선 자체의 개량은 2단계 장기계획에서 다룹니다"),
    ]
    trs = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows)
    srcs = "".join(f'<li id="src-{k}">[{k}] <a href="{u}">{n}</a></li>' for k, (n, u) in SRC.items())
    body = f"""
<h1>2013년 계획과 비교: 개성–평양–신의주</h1>
<p class="lead">2013~2014년에 북측과 중국 쪽 투자자가 합의한 개성–평양–신의주 고속철도·고속도로 계획을 이 계획의 경의고속철도와 나란히 놓았습니다.
가장 큰 차이는 <b>해주를 거치느냐</b>와 <b>누가 돈을 대느냐</b>입니다.</p>
<nav class="subnav" aria-label="이 페이지 안에서 이동"><a href="#route">경로</a><a href="#table">비교 표</a><a href="#read">읽는 법</a><a href="#src">출처와 한계</a></nav>

<h2 id="route">경로</h2>
<div class="rt">
<div><h3>2013~2014년 계획</h3><p>개성 – <em>해주</em> – 사리원 – 평양 – 신안주 – 정주 – 신의주</p><p class="meta">376 km · 역 7곳 · 서해안 쪽으로 돌아갑니다</p></div>
<div><h3>이 계획(경의고속철도)</h3><p>개성 – 사리원 – 평양 – <em>순안(평양국제공항)</em> – 신안주 – 정주 – 신의주</p><p class="meta">{k1.length_km:,.1f} km · 역 {tt['stops']}곳 · 해주를 거치지 않습니다</p></div>
</div>
<p class="note">연장이 비슷한데 한쪽만 해주를 거치는 까닭은 재는 구간과 선형이 다르기 때문입니다. 이 계획의 연장은 군사분계선에서 압록강 국경까지이고 개성역은 그 15 km 지점에 있습니다.
또 이 계획은 신안주를 지나려고 평양 북쪽에서 꺾고 도시 안에서 기존 철도 자리를 따릅니다. 2013~2014년 계획의 연장이 어디서 어디까지를 잰 값인지는 보도에 없습니다.</p>
<p><a class="btn" href="map.html#west">이 계획의 선형을 지도에서 보기</a> <a class="btn" href="alternatives.html">해주 경유안 등 대체 계획</a></p>

<h2 id="table">비교 표</h2>
<div class="tw"><table class="cmp"><thead><tr><th>항목</th><th>2013~2014년 계획(북·중 합의)</th><th>이 계획 {version}(경의고속철도)</th></tr></thead><tbody>
{trs}</tbody></table></div>

<h2 id="read">읽는 법</h2>
<ul>
<li><b>사업비는 바로 견줄 수 없습니다.</b> 240억 달러는 계약서에 적힌 투자 규모라고 보도된 값이고, 무엇이 들어 있는지와 가격 기준을 알 수 없습니다. 이 계획의 {ax['total']:,.2f}조 원은 국내 단가에 예비비를 얹은 개략값이며 전력·통신도 들어 있습니다.</li>
<li><b>2013년 12월 합의와 2014년 2월 계약은 수치가 다릅니다.</b> 속도(200 km/h 이상 → 설계 300 km/h), 도로(8차선 → 4차선), 공사 기간(5년 → 6년)이 바뀌어 보도됐습니다. 표에는 계약 쪽 값을 앞에 적고 합의 쪽 값을 작게 달았습니다.</li>
<li><b>해주.</b> 2013~2014년 계획은 해주(항만·황해남도)를 본선에 넣었습니다. 이 계획은 해주를 본선에서 빼고 지선이나 기존 황해청년선 개량으로 잇는 방안을 검증 과제로 남겼습니다.</li>
<li><b>순안.</b> 이 계획에는 평양국제공항 옆 순안역이 있고, 보도된 2013~2014년 계획의 역 목록에는 없습니다.</li>
</ul>

<h2 id="src">출처와 한계</h2>
<ul class="src">{srcs}</ul>
<div class="gap"><b>2013~2014년 계획의 값은 모두 언론 보도에서 옮긴 것입니다.</b> 합의서와 계약서 원문은 보지 못했습니다. 보도마다 당사자 이름(조선경제개발협회 / 국가경제개발위원회, 상지관군 / 관군투자)과 수치가 다릅니다.
주신 지도는 해상도가 낮아 역 이름과 세부 선형을 읽지 못했고, 개성–해주–평양–신의주 순서로 지나간다는 것만 확인했습니다. 지도의 출처와 작성 시점은 확인하지 못했습니다.</div>
<p class="meta">개념계획 {version} · {date}</p>
"""
    return body, f"<style>{CSS}</style>"
