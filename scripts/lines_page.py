"""노선 상세 페이지(site/lines.html) 본문 생성: 경의고속철도(서부)와 동해선 축(동부)의 채택 경로.

입력: data/alignment_alternatives.csv(·_legs), alignment_structures.csv, alignment_crossings.csv, lot_register.csv,
      alignment_profiles.json, gis/line_west.svg·line_east.svg(04 산출)
07_build_site.py가 불러 쓴다.
"""
from __future__ import annotations

import html as H
import json

import pandas as pd

from common import DATA

AXIS_COLOR = {"서부": "#5b3fd1", "동부": "#008f75"}
STRUCT_COLOR = {"터널 후보": "#ec4647", "교량 후보": "#f2a600"}   # validate_palette.js 통과(축 색 포함)
DISP = {"MDL": "군사분계선", "국경": "두만강 국경", "고성": "고성(북)", "라선": "라선(라진)", "순안": "순안(평양국제공항)"}

TEXT = {
    "서부": dict(
        id="west", title="경의고속철도", sub="광명·서울에서 신의주까지 · 서부축 · 여객전용 복선 고속철도",
        grade="h", tkey="run_min_350", vmax="350 km/h",
        route=["광명", "서울", "행신", "문산", "도라산", "MDL", "개성", "사리원", "평양", "순안", "신안주", "정주", "신의주"],
        intro=("남측에서는 기존 경부고속선·경의선으로 도라산까지 오고, 군사분계선 북쪽은 고속 신선으로 개성–사리원–평양–순안(평양국제공항)–신안주–"
               "정주를 거쳐 신의주까지 갑니다. 군사분계선–개성, 사리원 남쪽, 황주–평양–순안–신안주와 그 서쪽은 기존 철도(평부선·평의선) 자리를 넓혀 쓰고(v0.3.19), 나머지는 새로 놓습니다. 경로는 나무위키 '경의선' 문서 고속화 항목의 예상 경로(근거 보도: 동아일보 "
               "2018-04-30)를 따랐으며 정부가 확정한 노선이 아닙니다."),
        std=[("설계 기준", "여객전용 고속철도, 최고 350 km/h(v0.3.18). 화물열차와 일반열차는 기존선"),
             ("최소 곡선반경", "신설 구간 6,100 m(350 km/h, 자갈도상). 기존 철도 자리 {old_km:,.1f} km는 기존 곡선(가장 급한 곳 반경 300 m쯤)을 따라 속도를 줄임"),
             ("최대 기울기", "35‰(여객전용, 연속 10 km 평균 25‰ 이하). v0.3.14~17은 화물 공용 12.5‰"),
             ("근거", "「철도의 건설기준에 관한 규정」(국토교통부고시 제2025-244호)")],
        decisions=["도시를 헐지 않습니다(v0.3.17). 역이 있는 도시(개성·사리원·평양·순안·신안주·정주·신의주)와 곽산 시가지에서는 기존 철도 자리를 넓혀 다시 짓습니다. "
                   "이런 구간이 {old_km:,.1f} km이며, 기존 곡선을 따르므로 열차가 속도를 줄입니다. 역이 없는 읍·시가지는 선형이 돌아갑니다. "
                   "새로 놓는 구간이 시가지(100 ha 이상)를 지나는 길이는 약 37 km에서 약 {town_km:,.1f} km로 줄었습니다.",
                   "순안에 평양국제공항 역을 둡니다(v0.3.17). 역 이름은 순안(평양국제공항)역이며 기존 순안역 자리입니다. 공항 터미널과 잇는 방식은 정하지 않았습니다.",
                   "일곱 개 공구는 공구 전체가 기존 철도 자리를 따릅니다(v0.3.19). 군사분계선–개성(개성1공구), 사리원 남쪽 19 km(종전 사리원1공구), "
                   "황주–평양(종전 황주·평양공구), 순안–신안주(종전 순안2·신안주1공구), 신안주 서쪽 21 km(종전 신안주2공구)입니다. "
                   "도시 구간과 합쳐 기존 철도 자리가 {old_km:,.1f} km로 늘었고 북측 연장은 372.3 → {len_km:,.1f} km가 됐습니다. "
                   "이 구간은 기존 곡선을 따르므로 고속으로 달리지 못합니다. 순안–신안주의 고속도로(AH1) 옆 선형(v0.3.17)은 쓰지 않습니다.",
                   "새로 놓는 선로는 전부 여객전용 고속철도입니다(v0.3.18). 북측에 쓰는 철로가 이미 있으므로 화물열차와 일반열차는 기존 평부선·평의선이 맡습니다. "
                   "밤 화물 공용(v0.3.14)은 그만두고 기울기를 12.5‰에서 35‰로 되돌렸습니다. 노선(평면)은 그대로이고 터널·교량 후보가 줄었습니다.",
                   "북측 역은 개성, 사리원, 평양, 순안(평양국제공항), 신안주, 정주, 신의주 7곳입니다. 역 사이 거리는 {gap_min:,.0f}~{gap_max:,.0f} km, 평균 {gap_avg:,.0f} km입니다.",
                   "해주는 경유하지 않습니다(v0.3.1). 해주를 경유하는 2안(같은 지형 가중)은 북측 {k2_len:,.1f} km로 {k2_dl:,.1f} km 길고 "
                   "노반·궤도가 {k2_dc:,.2f}조 원 많으며 주행시간이 {k2_dt:,.0f}분 늡니다. 해주는 기존 황해청년선(사리원–해주)으로 "
                   "신사리원역과 잇는 방안을 검토합니다.",
                   "안주 일대는 신안주(신안주청년역)에서 꺾습니다(v0.3.2). 선형은 신안주역에서 {d_sinanju:.1f} km 안을 지나며, 안주역은 "
                   "신안주역에서 북동쪽으로 약 5 km 떨어져 있습니다. 평양–정주를 곧장 잇는 비교안(신안주 미경유, 같은 지형 가중)은 "
                   "{k1a_len:,.1f} km로 {k1a_dl:,.1f} km 짧고 노반·궤도가 {k1a_dc:,.2f}조 원 적으며 {k1a_dt:,.1f}분 빠르지만, "
                   "이 차이를 감수하고 신안주를 경유합니다.",
                   "사리원·평양역은 기존 사리원청년역·평양역 자리입니다. 도시 안에서 기존 철도 자리를 쓰므로 새 역을 따로 두지 않습니다(v0.3.17)."],
        south=("광명–서울–행신–문산–도라산–군사분계선 {south_km:.1f} km는 기존 경부고속선·경의선을 따릅니다(OSM 철도망 최단경로). "
               "경의선 서울–도라산은 영업거리 56.0 km의 복선 전철이며 임진강–도라산 전철화는 2021-11-27에 끝났습니다(코레일·국가철도공단). "
               "도라산역에서 군사분계선까지는 1.8 km입니다. 최고 150 km/h로 가정하면 이 구간은 약 {south_min:.0f}분입니다. "
               "남측 구간의 고속화는 남측 국내 사업으로 봅니다."),
        border=("신의주에서는 압록강의 조중친선다리(中朝友谊桥)로 중국 단둥과 이어집니다. OSM은 이 다리를 표준궤(1,435 mm) 철도로, "
                "건너편을 선양–단둥선(沈丹线)으로 표시합니다. {intl} 국경역·통관 시설과 중국 측 구간은 들어 있지 않으며 별도 협의 대상입니다."),
        todo=["도시 안 기존 철도 자리 구간의 확폭 폭, 철거 대상, 공사 중 기존 열차 운행(V02)",
              "순안(평양국제공항)역과 공항 터미널 연결",
              "기존 철도 자리 구간의 곡선 개량(반경을 키워 속도를 올릴 수 있는 곳)과 그때 헐리는 건물",
              "해주 연결: 황해청년선(사리원–해주) 개량 또는 지선 비교(V02)",
              "기존선(평부선·평의선)의 화물 수송 능력, 상태 조사와 개량 필요성(이 계획의 범위 밖)",
              "고해상 지형·지질로 터널·교량 후보 재평가(V03)",
              "신의주 국경역·통관 시설, 국경 철도교 분담 방식(중국 측 협의), 남측 문산–도라산 구간 고속화 여부"]),
    "동부": dict(
        id="east", title="동해선 축", sub="제진에서 두만강 국경까지 · 동부축 · 아시안 하이웨이 6호선(AH6) 회랑 · 여객전용 복선 고속철도(최고 260 km/h)",
        grade="h", tkey="run_min_260", vmax="260 km/h",
        route=["제진", "MDL", "고성", "원산", "고원", "함흥", "단천", "청진", "라선", "국경"],
        intro=("공사 중인 동해북부선(강릉–제진)의 북쪽 끝 제진에서 군사분계선을 넘어 고성–원산–청진–라선을 거쳐 두만강 국경까지 "
               "동해안을 따라갑니다. 아시안 하이웨이 6호선(UNESCAP 협정 부속서 I: 간성–고성–원산(–평양)–청진–선봉–하산)과 같은 회랑입니다."),
        std=[("설계 기준", "여객전용 고속철도, 최고 260 km/h(부산–강릉 동해선의 KTX-이음 최고속도에 맞춤, v0.3.15). 화물열차와 일반열차는 기존선(v0.3.18)"),
             ("최소 곡선반경", "신설 구간 2,900 m(250 km/h급, 자갈도상, 약 253 km/h). 도시 안 기존 철도 자리 {old_km:,.1f} km는 기존 곡선을 따름"),
             ("최대 기울기", "35‰(여객전용, 연속 10 km 평균 25‰ 이하). v0.3.17까지는 화물 혼용 12.5‰"),
             ("근거", "「철도의 건설기준에 관한 규정」(국토교통부고시 제2025-244호)")],
        decisions=["도시를 헐지 않습니다(v0.3.17). 역이 있는 도시(고성·원산·청진·라선)에서는 기존 철도 자리 {old_km:,.1f} km를 넓혀 다시 짓고, 역이 없는 읍·시가지(고원·김책·길주 등)는 돌아갑니다. "
                   "새로 놓는 구간이 시가지(100 ha 이상)를 지나는 길이는 약 58 km에서 약 {town_km:,.1f} km로 줄었습니다. 대신 노선이 {dlen:,.1f} km 길어졌습니다.",
                   "북측 역은 고성, 원산, 고원, 함흥, 단천, 청진, 라선 7곳입니다. 원산–청진 422 km가 너무 멀어 함흥역과 단천역을 더했고(v0.3.12), 기존 평라선(평양 방면)이 갈라지는 고원에 고원역을 더했습니다(v0.3.27). "
                   "역 사이 거리는 원산–고원 {g_gw:,.0f} km, 고원–함흥 {g_hh:,.0f} km, 함흥–단천 {g_dc:,.0f} km, 단천–청진 {g_cj:,.0f} km입니다. "
                   "열차 교행·대피용 신호장과 보수기지는 역 수에 넣지 않으며 설계에서 따로 정합니다.",
                   "고원역, 함흥역, 단천역은 채택 선형 위의 직선 토공 구간에 둔 새 역입니다. v0.3.17에서 노선이 바뀌어 자리를 다시 잡았습니다. "
                   "고원역은 고원읍 중심에서 약 {c_gw:.1f} km, 함흥역은 함흥 시가지 중심에서 약 {c_hh:.1f} km, 단천역은 단천 시가지 중심에서 약 {c_dc:.1f} km 떨어져 있습니다. 시가지와 잇는 방식은 V02에서 정합니다.",
                   "기존 함흥역은 경유하지 않습니다(v0.3.1). 선형은 기존 함흥역에서 약 {d_hamhung:.1f} km 떨어진 곳을 지납니다.",
                   "원산·함흥역을 모두 경유하는 직선화(같은 지형 가중, 도시 안도 새로 놓는 비교안)는 {hv_len:,.1f} km이고 채택 선형과 {hv_dl:,.1f} km 차이입니다. "
                   "함흥 미경유는 v0.3.3에서 다시 확정했습니다.",
                   "원산은 지형상 통과점입니다. 경유 조건을 풀어도 모든 직선화 선형이 원산역 {wonsan_max:.1f} km 안을 지납니다.",
                   "선형은 DEM상 바다(0 m) 화소가 섞인 해안 칸을 지나지 않도록 만들었습니다(v0.3.2 수정)."],
        south=("제진–군사분계선은 기존 동해선 단선 구간입니다. 2005-12에 본공사를 마쳤고 2007-05-17 시험운행을 했습니다(국가기록원·통일부). "
               "OSM 경로로는 {south_km:.1f} km, 약 {south_min:.0f}분입니다. 남쪽으로는 동해북부선 강릉–제진 110.9 km 단선전철이 공사 중입니다"
               "(사업기간 2021–2029, 공정률 23.4%, 2026-09, 국가철도공단)."),
        border=("북쪽 끝은 두만강의 조로친선교로 러시아 하산과 이어집니다. OSM은 이 다리와 국경 부근 선로를 표준궤·광궤(1,435/1,520 mm) "
                "혼합 선로로 표시합니다. 라선–두만강 국경 구간(K3-31·32)은 v0.3.6부터 기본 사업비에 들어갑니다. 선형은 조로친선교 북측 끝까지이며, "
                "국경 교량 개량, 궤간 접속, 국경 시설은 들어 있지 않고 러시아 구간과 함께 별도 협의 대상입니다."),
        todo=["함흥역·단천역과 시가지·흥남항을 잇는 방식(V02)", "고원역에서 기존 평라선·강원선으로 갈아타는 방식(기존 고원역과의 거리, 연결선)",
              "함흥–단천, 단천–청진 구간의 신호장·대피선·보수기지 배치",
              "기존선(강원선·평라선·함북선)의 화물 수송 능력과 개량 필요성(이 계획의 범위 밖)",
              "도시 안 기존 철도 자리 구간의 확폭 폭, 철거 대상, 공사 중 기존 열차 운행(V02)",
              "동해북부선(강릉–제진, 2021–2029) 완공 시점과 운행 계획 연계",
              "두만강 국경 교량 개량과 궤간 접속(1,435/1,520 mm), 국경 시설",
              "해안 구간의 파랑·해일 등 재해 검토와 고해상 지형·지질로 재평가(V03)",
              "산지 구간(원산–청진)의 장대터널 방재·환기 검토"]),
}

LEN_V0316 = {"서부": 353.8, "동부": 638.3}     # 노선을 바꾸기 전(v0.3.16) 북측 연장(km)

PAGE_CSS = """
.lp-toc{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;margin:18px 0 8px}
.lp-sec{border-top:1px solid var(--line);margin-top:36px;padding-top:8px}
.lp-sec h2{font-size:26px;margin:.4em 0 .1em}
.lp-sub{color:var(--ink2);font-size:14px;margin:0 0 12px}
.lp-sec .kpis{grid-template-columns:repeat(auto-fit,minmax(165px,1fr))}
.route{display:flex;flex-wrap:wrap;gap:6px 4px;align-items:center;margin:10px 0 14px;font-size:14px}
.route span.st{border:1px solid var(--line);border-radius:999px;padding:3px 10px;background:#fff}
.route span.st.n{border-color:currentColor;font-weight:600}
.route span.mdl{color:#8a6c45;font-size:12.5px}
.route i{color:var(--ink2);font-style:normal}
.std{display:grid;grid-template-columns:max-content 1fr;gap:4px 14px;font-size:14px;margin:8px 0 14px}
.std dt{color:var(--ink2)} .std dd{margin:0}
.fig{margin:14px 0}
.fig img{width:100%;border:1px solid var(--line);border-radius:8px}
.fig figcaption{font-size:12.5px;color:var(--ink2);margin-top:4px}
.prof{position:relative;border:1px solid var(--line);border-radius:10px;padding:10px 10px 4px;margin:10px 0}
.prof svg{display:block;width:100%;height:300px;touch-action:none}
.prof .lg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:12.5px;color:var(--ink2);margin:0 0 6px 4px}
.prof .lg b{display:inline-block;width:18px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.prof .tip{position:absolute;pointer-events:none;background:#fff;border:1px solid var(--line);border-radius:8px;
  box-shadow:0 2px 8px rgba(0,0,0,.08);padding:7px 10px;font-size:12.5px;line-height:1.45;display:none;min-width:170px}
.prof .tip .t{font-weight:700;margin-bottom:2px}
.leg h4{margin:16px 0 4px;font-size:15.5px}
.leg p{margin:0 0 6px;font-size:14.5px}
.cmp td:first-child{white-space:nowrap}
.tag{display:inline-block;font-size:11.5px;border-radius:4px;padding:1px 6px;margin-left:6px;border:1px solid var(--line);color:var(--ink2)}
.tag.ok{border-color:#0aac23;color:#006c10}
.note{font-size:12.5px;color:var(--ink2)}
"""

PROFILE_JS = r"""
(function(){
const NS='http://www.w3.org/2000/svg';
function el(t,a,p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e;}
function fmt(v,d){return v.toLocaleString('ko-KR',{maximumFractionDigits:d||0,minimumFractionDigits:d||0});}
document.querySelectorAll('.prof').forEach(box=>{
  const D=window.PROFILES[box.dataset.axis], svg=box.querySelector('svg'), tip=box.querySelector('.tip');
  const X=D.x, Z=D.z, P=D.p, n=X.length, xmin=X[0], xmax=X[n-1], span=xmax-xmin;
  // 공구 종단면(D.fit)은 표고 범위에 맞춰 세로축을 잡는다. 노선 전체는 0 m부터.
  const zlo=Math.min(...Z,...P), zhi=Math.max(...Z,...P);
  const fstep=(zhi-zlo)>600?200:((zhi-zlo)>250?100:((zhi-zlo)>100?50:25));
  const ymin=D.fit?Math.max(0,Math.floor((zlo-fstep*.3)/fstep)*fstep):0;
  const ymax=D.fit?Math.max(Math.ceil((zhi+fstep*.3)/fstep)*fstep,ymin+fstep*2):(Math.ceil(zhi*1.08/50)*50||50);
  const rtol=D.rtol||1.5;
  function inRun(x){return D.runs.find(r=>x>=r[1]&&x<=r[2]);}
  function legOf(x){return (D.legs.find(l=>x>=l[1]&&x<=l[2])||D.legs[D.legs.length-1])[0];}
  function draw(){
    svg.innerHTML='';
    const W=svg.clientWidth||900, Hh=svg.clientHeight||300, m={l:46,r:12,t:36,b:30};
    svg.setAttribute('viewBox',`0 0 ${W} ${Hh}`);
    const iw=W-m.l-m.r, ih=Hh-m.t-m.b;
    const sx=x=>m.l+(x-xmin)/span*iw, sy=y=>m.t+ih-(y-ymin)/(ymax-ymin)*ih;
    const g=el('g',{},svg);
    // 격자·축
    const step=D.fit?fstep:(ymax>600?200:(ymax>250?100:50));
    for(let y=ymin;y<=ymax;y+=step){el('line',{x1:m.l,x2:m.l+iw,y1:sy(y),y2:sy(y),stroke:'#e7e7e7','stroke-width':1},g);
      const t=el('text',{x:m.l-6,y:sy(y)+4,'text-anchor':'end','font-size':11,fill:'#666'},g);t.textContent=fmt(y)+(y===ymax?' m':'');}
    const xs=span>500?100:(span>150?50:(span>60?10:(span>25?5:2)));
    for(let x=Math.ceil(xmin/xs)*xs;x<=xmax;x+=xs){const t=el('text',{x:sx(x),y:m.t+ih+18,'text-anchor':'middle','font-size':11,fill:'#666'},g);t.textContent=x+' km';}
    // 터널·교량 후보 띠
    D.runs.forEach(r=>{const c=D.colors[r[0]];const x0=sx(r[1]),w=Math.max(sx(r[2])-x0,1);
      el('rect',{x:x0,y:m.t,width:w,height:ih,fill:c,'fill-opacity':r[0]==='터널 후보'?0.13:0.22},g);
      el('rect',{x:x0,y:m.t+ih-5,width:w,height:5,fill:c},g);});
    // 지반고(면)와 계획 종단선
    let d=`M${sx(X[0])},${sy(ymin)}`;for(let i=0;i<n;i++)d+=`L${sx(X[i])},${sy(Math.max(Z[i],ymin))}`;d+=`L${sx(X[n-1])},${sy(ymin)}Z`;
    el('path',{d,fill:'#e3e8ec',stroke:'#9aa5b1','stroke-width':1},g);
    let q='';for(let i=0;i<n;i++)q+=(i?'L':'M')+sx(X[i])+','+sy(P[i]);
    el('path',{d:q,fill:'none',stroke:D.color,'stroke-width':2,'stroke-linejoin':'round'},g);
    el('line',{x1:m.l,x2:m.l+iw,y1:sy(ymin),y2:sy(ymin),stroke:'#c2c2c2'},g);
    // 역(구간 경계)
    // 역 라벨이 겹치면 윗줄로 올린다(두 줄)
    const right=[-1e9,-1e9];
    D.stations.forEach(s=>{const x=sx(s[1]);const anc=s[1]<xmin+span*.02?'start':(s[1]>xmax-span*.02?'end':'middle');
      const w=s[0].length*11.5+4, x0=anc==='start'?x:(anc==='end'?x-w:x-w/2);
      let row=right[0]<x0-6?0:(right[1]<x0-6?1:(right[0]<=right[1]?0:1));right[row]=x0+w;
      const ty=m.t-7-row*15;
      el('line',{x1:x,x2:x,y1:ty+3,y2:m.t+ih,stroke:'#191919','stroke-opacity':.35,'stroke-dasharray':'3 3'},g);
      const t=el('text',{x:x,y:ty,'text-anchor':anc,'font-size':11.5,'font-weight':600,fill:'#191919'},g);t.textContent=s[0];});
    // 대하천
    D.rivers.forEach(r=>{const x=sx(r[1]);el('path',{d:`M${x-4},${m.t+ih-9}L${x},${m.t+ih-15}L${x+4},${m.t+ih-9}Z`,fill:'#0e3d7e'},g);});
    // 상호작용
    const cross=el('line',{y1:m.t,y2:m.t+ih,stroke:'#191919','stroke-width':1,visibility:'hidden'},svg);
    const dz=el('circle',{r:4,fill:'#fff',stroke:'#637080','stroke-width':2,visibility:'hidden'},svg);
    const dp=el('circle',{r:4,fill:'#fff',stroke:D.color,'stroke-width':2,visibility:'hidden'},svg);
    const hit=el('rect',{x:m.l,y:0,width:iw,height:Hh,fill:'transparent'},svg);
    function show(ev){const b=svg.getBoundingClientRect();const px=ev.clientX-b.left;const x=Math.min(Math.max(xmin+(px-m.l)/iw*span,xmin),xmax);
      let i=0,best=1e9;for(let k=0;k<n;k++){const dd=Math.abs(X[k]-x);if(dd<best){best=dd;i=k;}}
      const cx=sx(X[i]);[cross].forEach(e=>{e.setAttribute('x1',cx);e.setAttribute('x2',cx);e.setAttribute('visibility','visible');});
      dz.setAttribute('cx',cx);dz.setAttribute('cy',sy(Math.max(Z[i],ymin)));dp.setAttribute('cx',cx);dp.setAttribute('cy',sy(P[i]));
      dz.setAttribute('visibility','visible');dp.setAttribute('visibility','visible');
      const cut=Z[i]-P[i], r=inRun(X[i]);
      const riv=D.rivers.filter(v=>Math.abs(v[1]-X[i])<rtol).map(v=>v[0]).join(', ');
      tip.innerHTML=`<div class="t">${fmt(X[i],1)} km · ${legOf(X[i])}</div>지반고 ${fmt(Z[i])} m · 계획고 ${fmt(P[i])} m<br>`+
        (cut>=0?`깎기 ${fmt(cut)} m`:`쌓기 ${fmt(-cut)} m`)+
        (r?`<br><b style="color:#191919">${r[0]}</b> ${fmt(r[1],1)}–${fmt(r[2],1)} km(${fmt(r[2]-r[1],1)} km, 최대 ${fmt(r[3])} m)`:'')+
        (riv?`<br>${D.fit?'하천':'대하천'}: ${riv}`:'');
      tip.style.display='block';const bw=box.clientWidth,tw=tip.offsetWidth;let left=cx+14;if(left+tw>bw-6)left=cx-tw-14;
      tip.style.left=left+'px';tip.style.top=(m.t+30)+'px';}
    function hide(){tip.style.display='none';[cross,dz,dp].forEach(e=>e.setAttribute('visibility','hidden'));}
    hit.addEventListener('pointermove',show);hit.addEventListener('pointerdown',show);hit.addEventListener('pointerleave',hide);
  }
  draw();let tm;window.addEventListener('resize',()=>{clearTimeout(tm);tm=setTimeout(draw,120);});
});
})();
"""


def _disp(n):
    return DISP.get(n, n)


def _leg_disp(leg):
    return "–".join(_disp(x) for x in leg.split("–"))


def _num(v, d=1):
    return f"{v:,.{d}f}"


def _load():
    alt = pd.read_csv(DATA / "alignment_alternatives.csv")
    legs = pd.read_csv(DATA / "alignment_alternatives_legs.csv")
    st = pd.read_csv(DATA / "alignment_structures.csv")
    xs = pd.read_csv(DATA / "alignment_crossings.csv")
    prof = json.loads((DATA / "alignment_profiles.json").read_text(encoding="utf-8"))
    return alt, legs, st, xs, prof


def _axis_data(axis, alt, legs, st, xs, prof):
    T = TEXT[axis]
    row = alt[(alt.axis == axis) & (alt.decision == "채택") & alt.rep.astype(bool)].iloc[0]
    code, g = row.alt, row.base_grade
    L = legs[(legs.axis == axis) & (legs.alt == code)].reset_index(drop=True)
    L["km0"] = (L.length_km.cumsum() - L.length_km).round(1)
    L["km1"] = L.length_km.cumsum().round(1)
    off = dict(zip(L.leg, L["km0"]))
    S = st[(st.axis == axis) & (st.alt == code)].copy()
    S["abs_from"] = S.leg.map(off) + S.from_km
    S["abs_to"] = S.leg.map(off) + S.to_km
    X = xs[(xs.axis == axis) & (xs.alt == code)].copy()
    X["abs_km"] = X.leg.map(off) + X.ch_km
    x, z, p = [], [], []
    for lg in prof[f"{axis}|{code}"]:
        o = off[lg["leg"]]
        x += [round(o + c, 2) for c in lg["ch"]]
        z += lg["z"]
        p += lg[f"p_{g}"]
    stations = [[_disp(L.leg.iloc[0].split("–")[0]), 0.0]] + [[_disp(r.leg.split("–")[1]), float(r.km1)] for r in L.itertuples()]
    big = X[X.size_class == "대하천"]
    js = dict(color=AXIS_COLOR[axis], colors=STRUCT_COLOR, x=x, z=z, p=p,
              runs=[[r.kind, round(r.abs_from, 2), round(r.abs_to, 2), r.max_depth_m] for r in S.itertuples()],
              stations=stations,
              rivers=[[r.name if isinstance(r.name, str) and r.name else "이름 미확인", round(r.abs_km, 1)] for r in big.itertuples()],
              legs=[[_leg_disp(r.leg), float(r.km0), float(r.km1)] for r in L.itertuples()])
    return row, L, S, X, js


def _rivers_text(Xl):
    named = {}
    for r in Xl.itertuples():
        if r.size_class == "소하천":
            continue
        nm = r.name if isinstance(r.name, str) and r.name else None
        if nm:
            k = named.get(nm)
            named[nm] = "대" if (k == "대" or r.size_class == "대하천") else "중"
    unnamed = int(((Xl.size_class != "소하천") & ~Xl.name.fillna("").astype(bool)).sum())
    small = int((Xl.size_class == "소하천").sum())
    parts = [f"{n}({k})" for n, k in sorted(named.items(), key=lambda t: (t[1] != "대", t[0]))]
    if unnamed:
        parts.append(f"이름 미확인 대·중하천 {unnamed}곳")
    parts.append(f"소하천 {small}곳")
    return ", ".join(parts)


def _facts(axis, alt, row):
    """결정 문구에 넣을 비교 수치(같은 지형 가중 λ, 축 기준 종단)."""
    g, tk = TEXT[axis]["grade"], TEXT[axis]["tkey"]
    A = alt[(alt.axis == axis) & (alt.lam == row.lam)]

    def vs(code):
        r = A[A.alt == code].iloc[0]
        return r, abs(r.length_km - row.length_km), abs(r[f"cost_civil_{g}_tn"] - row[f"cost_civil_{g}_tn"]), abs(r[tk] - row[tk])
    lam = {0.0: "S0", 0.1: "S1", 0.3: "S2", 1.0: "S3"}[float(row.lam)]
    cs = pd.read_csv(DATA / "corridor_sections.csv")
    cs = cs[cs.axis == axis]
    sg = pd.read_csv(DATA / "station_register.csv")
    gp = sg[sg.axis == axis].gap_prev_km
    common = dict(old_km=float(cs[cs.kind == "기존 철도 자리"].length_km.sum()), road_km=float(cs[cs.kind == "도로 회랑"].length_km.sum()),
                  gap_min=gp.min(), gap_max=gp.max(), gap_avg=gp.mean(), town_km=float(cs[cs.kind == "시가지 통과(신설)"].length_km.sum()), dlen=row.length_km - LEN_V0316[axis], len_km=row.length_km)
    if axis == "서부":
        k2, k2_dl, k2_dc, k2_dt = vs(f"K2-{lam}")
        k1a, k1a_dl, k1a_dc, k1a_dt = vs(f"K1A-{lam}")
        return dict(**common, k2_len=k2.length_km, k2_dl=k2_dl, k2_dc=k2_dc, k2_dt=k2_dt, d_sinanju=row["dist_신안주_km"],
                    k1a_len=k1a.length_km, k1a_dl=k1a_dl, k1a_dc=k1a_dc, k1a_dt=k1a_dt)
    hv, hv_dl, hv_dc, hv_dt = vs(f"{lam}-경유")
    S = alt[(alt.axis == axis) & alt.alt.str.match(r"^(S\d|K)")]
    sr = pd.read_csv(DATA / "station_register.csv").set_index("name")
    return dict(**common, d_hamhung=row["dist_함흥_km"], hv_len=hv.length_km, hv_dl=hv_dl, hv_dc=hv_dc, hv_dt=hv_dt,
                wonsan_max=S["dist_원산_km"].max(), g_gw=sr.gap_prev_km["고원역"], c_gw=sr.city_dist_km["고원역"], g_hh=sr.gap_prev_km["함흥역"], g_dc=sr.gap_prev_km["단천역"], g_cj=sr.gap_prev_km["청진역"],
                c_hh=sr.city_dist_km["함흥역"], c_dc=sr.city_dist_km["단천역"])


def _section(axis, alt, legs, st, xs, prof):
    T = TEXT[axis]
    row, L, S, X, js = _axis_data(axis, alt, legs, st, xs, prof)
    g, tk = T["grade"], T["tkey"]
    col = AXIS_COLOR[axis]
    north, south = row.length_km, row.south_km
    tmin, smin = row[tk], row.south_run_min
    tun, bri = row[f"tunnel_km_{g}"], row[f"bridge_km_{g}"]
    cost = row[f"cost_civil_{g}_tn"]
    # 경로 칩
    chips = []
    for k, nme in enumerate(T["route"]):
        if nme == "MDL":
            chips.append('<span class="mdl">┆ 군사분계선 ┆</span>')
            continue
        north_side = T["route"].index("MDL") < k
        chips.append(f'<span class="st{" n" if north_side else ""}" style="{"color:" + col if north_side else ""}">'
                     f'<span style="color:#191919">{H.escape(_disp(nme))}</span></span>')
        if k < len(T["route"]) - 1 and T["route"][k + 1] != "MDL":
            chips.append("<i>–</i>")
    TT = json.loads((DATA / "timetable_summary.json").read_text(encoding="utf-8"))[axis]
    SR = pd.read_csv(DATA / "station_register.csv").fillna("")
    SR = SR[SR.axis == axis]
    strs = "".join(f"<tr><td>{H.escape(q.name)}{' <small>(중간역)</small>' if q.kind == '중간역' else ''}</td><td class='n'>{q.km:,.1f}</td><td class='n'>{q.gap_prev_km:,.1f}</td>"
                   f"<td class='n'>{q.arr_min:,.0f}</td><td class='n'>{(format(q.dep_min, ',.0f') if q.dep_min != '' else '종착')}</td>"
                   f"<td><a href='lot-{q.lot_id}.html'>{q.lot_id}</a></td></tr>" for q in SR.itertuples())
    last_stop = SR.iloc[-1]
    tail = "" if last_stop.dep_min == "" else f" 마지막 역을 떠난 뒤 국경까지 더해 북측 전 구간은 {TT['allstop_min']:,.0f}분입니다."
    stn_html = f"""<h3>역과 소요시간</h3>
<p>모든 역에 서는 열차 기준입니다. 군사분계선을 지나는 시각을 0분으로 잡았습니다.{tail}</p>
<table><thead><tr><th>역</th><th class="n">위치(km)</th><th class="n">앞 역에서(km)</th><th class="n">도착(분)</th><th class="n">출발(분)</th><th>공구</th></tr></thead><tbody>{strs}</tbody></table>
<p class="note">역마다 {TT['dwell_per_stop']:g}분 정차(KTX 시간표의 주요역 정차시간을 따른 가정), 평균 가속도 {TT['acc']:g} m/s², 감속도 {TT['dec']:g} m/s²(가정), 곡선 제한 속도 V = √(R × 260 ÷ 11.8).
정차 없이 달리면 {TT['nonstop_min']:,.0f}분이고, 역 {TT['stops']}곳의 정차시간 {TT['dwell_min']:,.0f}분{'(종착역은 뺌)' if TT['dwell_min'] < TT['stops'] * TT['dwell_per_stop'] else ''}과 가감속 손실 {TT['accel_loss_min']:,.0f}분이 더해져 평균 시속 {TT['avg_kmh']} km입니다.
기울기, 열차저항, 여유시분, 열차 교행은 넣지 않았습니다.</p>"""
    kpis = [
        (f"{north:,.1f} km", "북측 신설(군사분계선 이북)", f"남측 기존선 {south:,.1f} km 별도 · 합계 {north + south:,.1f} km"),
        (f"{TT['allstop_min']:,.0f}분", f"북측 소요시간(모든 역 정차, 최고 {T['vmax']})",
         f"정차 없이 {tmin:,.0f}분 + 정차 {TT['dwell_min']:,.0f}분 + 가감속 {TT['accel_loss_min']:,.0f}분 · 남측 기존선 {smin:,.0f}분 별도"),
        (f"{tun + bri:,.1f} km", "터널·교량 후보", f"터널 {tun:,.1f} km · 교량 {bri:,.1f} km · 북측 연장의 {(tun + bri) / north:.0%}"),
        (f"{cost:,.2f}조 원", "노반·궤도 공사비(2019년 가격)", "KDI 복선 공종 단가, 전력·신호·역사·용지비 제외"),
        (f"{int(row.x_large)} / {int(row.x_medium)} / {int(row.x_small)}", "하천 교차 대 / 중 / 소", "HydroRIVERS 유역 1,000 / 100 / 10 km² 이상"),
    ]
    kp = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div><div class="s">{s}</div></div>' for v, l, s in kpis)
    F = _facts(axis, alt, row)
    std = "".join(f"<dt>{H.escape(a)}</dt><dd>{H.escape(b.format(**F) if '{' in b else b)}</dd>" for a, b in T["std"])
    dec = "".join(f"<li>{H.escape(d.format(**F))}</li>" for d in T["decisions"])
    # 구간 표와 설명
    lots = pd.read_csv(DATA / "lot_register.csv")
    lots = lots[lots.axis == axis]
    trs, descs = [], []
    for r in L.itertuples():
        lg = lots[lots.leg == r.leg]
        lot_links = " · ".join(f'<a href="lot-{q.lot_id}.html">{q.lot_id} {H.escape(q.lot_name)}</a>' for q in lg.itertuples())
        Sl = S[S.leg == r.leg]
        Xl = X[X.leg == r.leg]
        t_ = Sl[Sl.kind == "터널 후보"]
        b_ = Sl[Sl.kind == "교량 후보"]
        trs.append(f"<tr><td>{H.escape(_leg_disp(r.leg))}</td><td class='n'>{r.km0:,.1f}–{r.km1:,.1f}</td>"
                   f"<td class='n'>{r.length_km:,.1f}</td><td class='n'>{r.mount_share:.0%}</td>"
                   f"<td class='n'>{getattr(r, f'tunnel_km_{g}'):,.1f}</td><td class='n'>{getattr(r, f'bridge_km_{g}'):,.1f}</td>"
                   f"<td class='n'>{r.x_large}/{r.x_medium}/{r.x_small}</td><td class='n'>{getattr(r, tk):,.0f}</td></tr>")
        bits = [f"산지 비율 {r.mount_share:.0%}"]
        if len(t_):
            lt = t_.loc[t_.length_km.idxmax()]
            bits.append(f"터널 후보 {len(t_)}곳 {t_.length_km.sum():,.1f} km(최장 {lt.length_km:,.1f} km, 최대 깎기 {lt.max_depth_m:,.0f} m)")
        else:
            bits.append("터널 후보 없음")
        if len(b_):
            lb = b_.loc[b_.length_km.idxmax()]
            bits.append(f"교량 후보 {len(b_)}곳 {b_.length_km.sum():,.1f} km(최장 {lb.length_km:,.1f} km)")
        else:
            bits.append("교량 후보 없음")
        descs.append(f"<h4>{H.escape(_leg_disp(r.leg))} <span class='tag'>{r.km0:,.0f}–{r.km1:,.0f} km · {r.length_km:,.1f} km</span></h4>"
                     f"<p>{' · '.join(bits)}.</p><p class='note'>하천: {H.escape(_rivers_text(Xl))}. "
                     f"곡선 제한 주행시간 {getattr(r, tk):,.1f}분.</p>"
                     f"<p class='note'>공구 {len(lg)}개: {lot_links}</p>")
    # 긴 구조물 후보
    top = S.sort_values("length_km", ascending=False).head(10)
    tops = "".join(f"<tr><td><span class='sw' style='display:inline-block;width:10px;height:10px;border-radius:2px;background:{STRUCT_COLOR[r.kind]};margin-right:6px'></span>{r.kind}</td>"
                   f"<td>{H.escape(_leg_disp(r.leg))}</td><td class='n'>{r.abs_from:,.1f}–{r.abs_to:,.1f}</td>"
                   f"<td class='n'>{r.length_km:,.1f}</td><td class='n'>{r.max_depth_m:,.0f}</td></tr>" for r in top.itertuples())
    # 대안 비교(같은 종단 기준)
    A = alt[alt.axis == axis]
    pick = [("채택", row.alt)]
    for code_, lab in (("A", "기존 철도 회랑"), ("B", "도로 회랑(AH1)" if axis == "서부" else "도로 회랑(AH6)")):
        pick.append((lab, code_))
    reps = A[A.rep.astype(bool)]
    for _, r in reps.iterrows():
        if r.alt in (row.alt, "A", "B"):
            continue
        pick.append((None, r.alt))
    cmp_rows = []
    for lab, code_ in pick:
        r = A[A.alt == code_].iloc[0]
        dl, dc = r.length_km - north, r[f"cost_civil_{g}_tn"] - cost
        name = r["name"] if lab in (None, "채택") else lab
        tag = ('<span class="tag ok">채택</span>' if code_ == row.alt else
               (f'<span class="tag">{H.escape(str(r.decision))}</span>' if isinstance(r.decision, str) and r.decision else ""))
        cmp_rows.append(f"<tr><td>{H.escape(name)}{tag}</td><td>{'λ=' + format(r.lam, 'g') if pd.notna(r.lam) else '–'}</td>"
                        f"<td class='n'>{r.length_km:,.1f}</td><td class='n'>{r[f'tunnel_km_{g}']:,.1f}</td><td class='n'>{r[f'bridge_km_{g}']:,.1f}</td>"
                        f"<td class='n'>{r[tk]:,.0f}</td><td class='n'>{r[f'cost_civil_{g}_tn']:,.2f}</td>"
                        f"<td class='n'>{'' if code_ == row.alt else f'{dl:+,.1f} km / {dc:+,.2f}조'}</td></tr>")
    grade_lab = "여객전용 35‰(10 km 평균 25‰)" if g == "h" else "혼용 12.5‰"
    todo = "".join(f"<li>{H.escape(t)}</li>" for t in T["todo"])
    south_txt = T["south"].format(south_km=south, south_min=smin)
    return js, f"""
<section class="lp-sec" id="{T['id']}">
<h2 style="color:{col}">{H.escape(T['title'])}</h2>
<p class="lp-sub">{H.escape(T['sub'])}</p>
<div class="route">{''.join(chips)}</div>
<p>{H.escape(T['intro'])}</p>
<div class="kpis">{kp}</div>
<dl class="std">{std}</dl>
<h3>경로 결정</h3>
<ul>{dec}</ul>
{stn_html}
<figure class="fig"><img src="assets/line_{T['id']}.svg" alt="{H.escape(T['title'])} 채택 선형 상세도: 음영기복, 터널·교량 후보, 대하천 교차, 거리표">
<figcaption>채택 선형(λ={row.lam:g}). 선의 빨간 부분은 터널 후보, 노란 부분은 교량 후보, 마름모는 대하천 교차입니다.
<a href="map.html#{T['id']}">대화형 지도에서 크게 보기</a></figcaption></figure>
<h3>종단면도</h3>
<p class="note">군사분계선 기준 거리(km). 회색 면은 지반고(Copernicus GLO-90, 1 km 간격 표시), 선은 기울기 {grade_lab}를 지키며 깎기·쌓기를 최소로 한 계획 종단선입니다.
선 위에 마우스를 올리거나 누르면 위치별 값이 나옵니다.</p>
<div class="prof" data-axis="{axis}" role="img" aria-label="{H.escape(T['title'])} 종단면도: 지반고와 계획 종단선, 터널·교량 후보 구간">
<div class="lg"><span><b style="background:#e3e8ec;border:1px solid #9aa5b1"></b>지반고</span><span><b style="background:{col};height:3px"></b>계획 종단선</span>
<span><b style="background:{STRUCT_COLOR['터널 후보']}"></b>터널 후보(깎기 50 m 초과)</span><span><b style="background:{STRUCT_COLOR['교량 후보']}"></b>교량 후보(쌓기 12 m 초과)</span>
<span><b style="background:#0e3d7e;width:10px"></b>대하천 교차</span></div>
<svg></svg><div class="tip"></div></div>
<h3>구간별 요약</h3>
<p>경유역 사이 구간마다 약 20 km씩 공구로 나눴습니다({len(lots)}개). 공구별 위치도·종단면도·구조물 목록은 <a href="lots.html#{T['id']}">공구 구성</a>에 있습니다.</p>
<table><thead><tr><th>구간</th><th class="n">위치(km)</th><th class="n">연장(km)</th><th class="n">산지</th><th class="n">터널 후보(km)</th>
<th class="n">교량 후보(km)</th><th class="n">하천 대/중/소</th><th class="n">주행(분)</th></tr></thead><tbody>{''.join(trs)}</tbody></table>
<div class="leg">{''.join(descs)}</div>
<h3>긴 터널·교량 후보</h3>
<table><thead><tr><th>구분</th><th>구간</th><th class="n">위치(km)</th><th class="n">연장(km)</th><th class="n">최대 깊이(m)</th></tr></thead><tbody>{tops}</tbody></table>
<p class="note">깊이는 지반고와 계획 종단선의 차이입니다. 90 m 지표면 자료(수목·건물 포함)라 실제 터널·교량의 위치와 길이는 측량·지질조사 뒤에 정합니다.</p>
<h3>남측 구간</h3>
<p>{H.escape(south_txt)}</p>
<h3>국경 연결</h3>
<p>{H.escape(T['border'].replace('{intl}', intl_text()))}</p>
<h3>왜 이 경로인가: 대안 비교</h3>
<table class="cmp"><thead><tr><th>대안</th><th>지형 가중</th><th class="n">북측 연장(km)</th><th class="n">터널 후보</th><th class="n">교량 후보</th>
<th class="n">주행(분)</th><th class="n">노반·궤도(조 원)</th><th class="n">채택안 대비</th></tr></thead><tbody>{''.join(cmp_rows)}</tbody></table>
<p class="note">모든 대안을 같은 종단 기준({grade_lab})과 최고 {T['vmax']}로 다시 계산한 값입니다. 기존 철도·도로 회랑은 현재 선형 그대로 평가했습니다.
λ는 지형 가중치(0=지형 무시 최대 직선화)이며 각 계열에서 공사비가 가장 낮은 값을 대표로 보였습니다.</p>
<h3>남은 과제</h3>
<ul>{todo}</ul>
</section>"""


def intl_text():
    import json
    m = json.loads((DATA / "model_summary.json").read_text(encoding="utf-8"))["intl"]
    return (f"v0.3.6부터 국제연결 비용 {m['total']:.2f}조 원(예비비 포함)을 기본 사업비에 넣었습니다. "
            f"신의주역–친선다리 북단 철도 접속선 {m['rail_km']:g} km({m['rail_eok']:,}억 원), "
            f"친선다리 옆 복선 철도교 {m['bridge_km']:g} km 신설의 북측 분담분 {m['bridge_share']:.0%}({m['bridge_eok']:,}억 원, "
            f"신압록강대교 공사비에서 구한 km당 {m['bridge_unit']:,}억 원 적용), "
            f"2026년 10월 개통한 신압록강대교까지의 도로 접속선 {m['road_km']:g} km({m['road_eok']:,}억 원)입니다. "
            "연장은 OSM에서 잰 직선거리이고 분담률과 교량 단가는 가정입니다.")


def build(version, date):
    alt, legs, st, xs, prof = _load()
    data, secs, cards = {}, [], []
    for axis in ("서부", "동부"):
        js, sec = _section(axis, alt, legs, st, xs, prof)
        data[axis] = js
        secs.append(sec)
        T = TEXT[axis]
        r = alt[(alt.axis == axis) & (alt.decision == "채택") & alt.rep.astype(bool)].iloc[0]
        cards.append(f'<a class="card" href="#{T["id"]}" style="border-left:4px solid {AXIS_COLOR[axis]}"><b>{H.escape(T["title"])}</b>'
                     f'<span>{H.escape(" – ".join(_disp(x) for x in T["route"] if x != "MDL"))}<br>'
                     f'북측 {r.length_km:,.1f} km + 남측 기존선 {r.south_km:,.1f} km · 노반·궤도 {r[f"cost_civil_{T["grade"]}_tn"]:,.2f}조 원</span></a>')
    body = f"""
<section class="hero">
<h1>노선 상세: 경의고속철도와 동해선 축</h1>
<p class="meta">개념계획 {version} · {date} · 채택 경로 기준(해주·함흥 미경유, 신안주에서 꺾음)</p>
<p class="warn">90 m 지형자료로 만든 <b>선별용 개념 선형</b>이며 시공선형이 아닙니다. 터널·교량은 깎기·쌓기 깊이로 고른 <b>후보</b>이고 구조물 수량이 아닙니다.
공사비는 노반·궤도만의 대안 비교값입니다. 기본 사업비는 이 선형을 나눈 <a href="lots.html">공구</a>의 개략 사업비 합계입니다.</p>
</section>
<div class="lp-toc cards">{''.join(cards)}</div>
{''.join(secs)}
<section class="lp-sec">
<h2>방법과 출처</h2>
<p>선형은 Copernicus GLO-90 DEM을 300 m 격자로 바꿔 지형 기복에 비용을 매긴 최소비용 경로를 곧게 펴고 원곡선을 넣어 만들었습니다.
DEM상 바다 화소가 섞인 해안 칸은 지나지 않게 했습니다. 종단선은 100 m 간격 지반고에 최대 기울기를 지키는 선형계획으로 구했습니다.
하천 교차는 HydroRIVERS v1.0이고 이름은 1 km 안의 OSM 하천에서 가져왔습니다. 자세한 방법과 모든 대안은 <a href="plan.html#선형-대안-직선화와-경유-도시">기본계획의 선형 대안 장</a>에 있습니다.</p>
<ul class="note">
<li>선형 기준: <a href="https://www.law.go.kr/LSW/admRulLsInfoR.do?admRulSeq=2100000259150">「철도의 건설기준에 관한 규정」(국토교통부고시 제2025-244호)</a></li>
<li>공종 단가: <a href="https://pimac.kdi.re.kr/study/study_view.jsp?pub_no=17190&amp;pageNo=2&amp;classcd=F7">KDI 공공투자관리센터 예비타당성조사 도로·철도부문 세부지침 연구(2021)</a></li>
<li>경의고속철도 예상 경로: <a href="https://namu.wiki/w/%EA%B2%BD%EC%9D%98%EC%84%A0">나무위키 '경의선'</a>(사용자 편집 위키, 정부 확정 노선 아님)</li>
<li>AH6: <a href="https://www.unescap.org/sites/default/d8files/AH%20Agreement%20with%20Amended%20Annex%20I-%202020_EN.pdf">UNESCAP 아시안 하이웨이 협정 부속서 I(2020)</a></li>
<li>남측 시설 현황: 코레일·국가철도공단·국가기록원·통일부 자료(<a href="sources.html">출처</a> 페이지의 남측 시설 현황 표)</li>
<li>국경 철교·궤간: © OpenStreetMap contributors(ODbL 1.0)</li>
</ul>
<p class="note">데이터: <a href="downloads/alignment_alternatives.csv">대안 표</a> · <a href="downloads/alignment_alternatives_legs.csv">구간 표</a> ·
<a href="downloads/alignment_structures.csv">터널·교량 후보 구간</a> · <a href="downloads/alignment_crossings.csv">하천 교차</a> ·
<a href="downloads/alignment_alternatives.geojson">선형(GeoJSON)</a></p>
</section>
<script>window.PROFILES={json.dumps(data, ensure_ascii=False, separators=(",", ":"))};</script>
<script>{PROFILE_JS}</script>
"""
    return body, f"<style>{PAGE_CSS}</style>"
