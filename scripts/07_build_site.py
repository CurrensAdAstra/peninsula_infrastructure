"""GitHub Pages용 정적 사이트(site/) 생성.

index.html(지도 + 오른쪽 사이드바), overview.html(개요·지표·다운로드), lines.html(노선 상세), lots.html·lot-*.html(선형 공구), plan/validation/sources.html(문서), map.html(대화형 지도)
수치는 data/model_summary.json, data/segments.csv에서 읽는다.
"""
from __future__ import annotations

import html as H
import json
import shutil

import pandas as pd

from common import DATA, GIS, ROOT
from render import BASE_CSS, DATE, VERSION, md_to_html
import lines_page
import lots_page
import tunnels_page
import facilities_page
import composition_page
import phase2_page
import roadmap_page
import compare_page

SITE = ROOT / "site"
REPO = "https://github.com/CurrensAdAstra/peninsula_infrastructure"

NAV = [("index.html", "지도"), ("overview.html", "개요"), ("lines.html", "노선"), ("composition.html", "철로 구성"), ("lots.html", "공구"), ("tunnels.html", "터널"), ("facilities.html", "변전소·관리소"), ("phase2.html", "2단계"), ("roadmap.html", "개발계획"), ("compare2013.html", "2013 비교"), ("alternatives.html", "대체 계획"), ("plan.html", "기본계획"),
       ("validation.html", "검증"), ("sources.html", "출처"), ("kmz.html", "KMZ 뷰어"), ("overview.html#data", "데이터")]

SITE_CSS = """
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:56px}
body{margin:0;background:#fff;font-size:16px}
.top{background:var(--head);color:#fff}
.top .in{max-width:1080px;margin:0 auto;padding:10px 20px;display:flex;gap:4px 6px;align-items:center;flex-wrap:wrap}
.top .brand{font-weight:700;font-size:15px;margin-right:auto;color:#fff;text-decoration:none;padding:4px 0}
.top a{color:#dfe8ef;text-decoration:none;font-size:14px;padding:5px 10px;border-radius:999px}
.top a:hover{color:#fff;background:rgba(255,255,255,.12)}
.top a.on{color:var(--head);background:#fff;font-weight:700}
main{max-width:1080px;margin:0 auto;padding:22px 20px 60px}
main > p > img{width:100%;border:1px solid var(--line);border-radius:8px}
main h2{font-size:23px;margin:2.1em 0 .5em}
main h3{font-size:17.5px;margin:1.6em 0 .4em;color:var(--head)}
.hero h1{font-size:31px;line-height:1.3;margin:.2em 0 .25em}
.lead{font-size:18px;line-height:1.7;margin:.3em 0 .7em;max-width:860px}
.lead b{color:var(--head)}
.sec-lead{color:var(--ink);margin:.2em 0 .9em;max-width:860px}
.meta{color:var(--ink2);font-size:14px;margin:0 0 1em}
.warn{background:#fff8e6;border-left:4px solid #f2c46b;padding:10px 14px;font-size:14px;border-radius:4px}
.badges{display:flex;flex-wrap:wrap;gap:6px;margin:.2em 0 1em}
.badges span{font-size:12.5px;border:1px solid var(--line);border-radius:999px;padding:2px 10px;color:var(--ink2);background:var(--soft)}
.premise{border:1.5px solid var(--head);border-left-width:6px;border-radius:10px;padding:14px 20px 10px;margin:16px 0 6px;background:#f7fafc}
.premise h2{font-size:20px;margin:0 0 .35em;border:0;padding:0}
.premise p{margin:.2em 0 .5em;max-width:880px}
.premise ul{margin:.3em 0 .4em;padding-left:1.2em;font-size:14.5px;max-width:880px}
.premise li{margin:.3em 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin:22px 0}
.kpi{border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi .v{font-size:28px;font-weight:700;color:var(--head);font-variant-numeric:tabular-nums}
.kpi .l{font-size:13px;color:var(--ink2);margin-top:2px}
.kpi .s{font-size:12px;color:var(--ink2);margin-top:8px;border-top:1px dashed var(--line);padding-top:6px}
.big3{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:18px 0 6px}
.big3 div{background:var(--soft);border-radius:12px;padding:16px 18px}
.big3 b{display:block;font-size:34px;line-height:1.2;color:var(--head);font-variant-numeric:tabular-nums}
.big3 span{display:block;font-size:14.5px;margin-top:4px}
.big3 small{display:block;font-size:12.5px;color:var(--ink2);margin-top:4px}
.lines2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(330px,100%),1fr));gap:16px;margin:12px 0}
.lcard{border:1px solid var(--line);border-top:5px solid var(--c);border-radius:12px;padding:16px 18px 14px;display:flex;flex-direction:column}
.lcard h3{margin:0 0 2px;font-size:21px;color:var(--c)}
.lcard .sub{font-size:13.5px;color:var(--ink2);margin:0 0 8px}
.lcard .stops{display:flex;flex-wrap:wrap;gap:4px 3px;align-items:center;font-size:13px;margin:0 0 10px}
.lcard .stops span{border:1px solid var(--c);border-radius:999px;padding:1px 9px;font-weight:600}
.lcard .stops span.s{border-color:var(--line);font-weight:400;color:var(--ink2)}
.lcard .stops i{font-style:normal;color:var(--ink2)}
.lcard .stops em{font-style:normal;font-size:12px;color:#8a6c45}
.facts{display:grid;grid-template-columns:max-content 1fr;gap:5px 14px;font-size:14.5px;margin:0 0 10px}
.facts dt{color:var(--ink2)}
.facts dd{margin:0}
.facts dd b{font-size:17px;color:var(--head);font-variant-numeric:tabular-nums}
.facts dd small{color:var(--ink2);font-size:12.5px}
.lcard img{width:100%;border:1px solid var(--line);border-radius:8px;margin-top:auto}
.lcard .go{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.btn{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:5px 14px;font-size:14px;text-decoration:none;color:var(--head);font-weight:600;background:#fff}
.btn:hover{background:var(--soft);border-color:#9fb2c3}
.cbars{display:grid;grid-template-columns:max-content 1fr max-content;gap:7px 12px;align-items:center;font-size:14.5px;margin:10px 0;max-width:860px}
.cbars .bar{height:16px;background:var(--soft);border-radius:4px;overflow:hidden}
.cbars .bar i{display:block;height:100%;background:#2a6f97;border-radius:0 4px 4px 0;min-width:2px}
.cbars .v{text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
.cbars .t{font-weight:700;border-top:1.5px solid var(--th);padding-top:6px}
.cbars small{color:var(--ink2);font-weight:400}
.tw{overflow-x:auto}
table.dec td:first-child{font-weight:700;white-space:nowrap;color:var(--head)}
table.dec td:nth-child(2){white-space:nowrap}
.yes{color:#0b6b3a;font-weight:700}.no{color:#a33a2b;font-weight:700}
details.more{border:1px solid var(--line);border-radius:10px;margin:12px 0;padding:0 16px}
details.more>summary{cursor:pointer;padding:12px 0;font-weight:700;color:var(--head)}
details.more[open]>summary{border-bottom:1px solid var(--line);margin-bottom:10px}
details.more img{width:100%;border:1px solid var(--line);border-radius:8px}
ul.caveat{max-width:860px;padding-left:1.2em}
ul.caveat li{margin:.35em 0}
.subnav{position:sticky;top:0;z-index:20;background:rgba(255,255,255,.96);border-bottom:1px solid var(--line);margin:14px -20px 6px;padding:8px 20px;
  display:flex;gap:6px;overflow-x:auto;white-space:nowrap}
.subnav a{font-size:13.5px;text-decoration:none;color:var(--head);border:1px solid var(--line);border-radius:999px;padding:3px 12px;background:#fff}
.subnav a:hover{background:var(--soft)}
.mapframe{width:100%;height:600px;border:1px solid var(--line);border-radius:10px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.card{display:block;border:1px solid var(--line);border-radius:10px;padding:14px 16px;color:inherit;text-decoration:none}
.card:hover{border-color:#9fb2c3;background:#fafcfd}
.card b{display:block;color:var(--head);margin-bottom:4px}
.card span{font-size:13px;color:var(--ink2)}
table{font-size:14px}
tbody tr:hover td{background:#f8fafb}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.doc{max-width:860px}
.doc table{font-size:13.5px;display:block;overflow-x:auto}
.doc h1{font-size:26px;margin-top:1.6em}
.doc h1:first-child{margin-top:.2em}
.doc img{border:1px solid var(--line);border-radius:8px;margin:.4em 0}
footer{border-top:1px solid var(--line);color:var(--ink2);font-size:12.5px}
footer .in{max-width:1080px;margin:0 auto;padding:16px 20px}
.dl li{margin:.35em 0}
.dl code{font-size:13px}
@media(max-width:640px){.hero h1{font-size:25px}.lead{font-size:16.5px}.big3 b{font-size:28px}.top .brand{width:100%}}

.emb .top,.emb footer{display:none}
.emb{scroll-padding-top:48px}
.emb body{font-size:15px}
.emb main{padding:14px 16px 40px;max-width:none}
.emb .hero h1{font-size:24px}.emb .lead{font-size:16px}
.emb main h2{font-size:20px}.emb main h3{font-size:16.5px}
.emb .subnav{margin:10px -16px 6px;padding:7px 16px}
.emb main table{display:block;overflow-x:auto;max-width:100%}
"""


SHELL_CSS = """
*{box-sizing:border-box}
html,body{height:100%;margin:0;overflow:hidden}
body{display:flex;background:#fff;font-size:15px}
#mapf{flex:1;min-width:0;border:0;height:100%;display:block;background:#dbe7f0}
#grip{flex:0 0 7px;cursor:col-resize;background:var(--line);border:0;padding:0;touch-action:none}
#grip:hover,#grip:focus-visible,#grip.drag{background:#9fb2c3;outline:0}
#side{flex:0 0 var(--w,46vw);min-width:320px;max-width:calc(100vw - 180px);display:flex;flex-direction:column;height:100%;background:#fff}
#side .hd{background:var(--head);color:#fff;padding:8px 10px 8px 14px;display:flex;align-items:center;gap:8px}
#side .hd b{font-size:15px;margin-right:auto;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#side .hd a,#side .hd button{font:inherit;font-size:13px;color:#dfe8ef;background:none;border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:3px 10px;text-decoration:none;cursor:pointer;white-space:nowrap}
#side .hd a:hover,#side .hd button:hover{background:rgba(255,255,255,.14);color:#fff}
#tabs{display:flex;flex-wrap:wrap;gap:5px;padding:8px 10px;border-bottom:1px solid var(--line);background:var(--soft)}
#tabs a{font-size:13.5px;text-decoration:none;color:var(--head);border:1px solid var(--line);border-radius:999px;padding:3px 11px;background:#fff;white-space:nowrap}
#tabs a:hover{border-color:#9fb2c3}
#tabs a.on{background:var(--head);color:#fff;border-color:var(--head);font-weight:700}
#planf{flex:1;min-height:0;border:0;width:100%;display:block}
#show{position:fixed;top:10px;right:10px;z-index:5;font:inherit;font-size:14px;font-weight:700;color:#fff;background:var(--head);border:0;border-radius:999px;padding:8px 16px;cursor:pointer;box-shadow:0 1px 5px rgba(0,0,0,.3);display:none}
body.closed #side,body.closed #grip{display:none}
body.closed #show{display:block}
#veil{position:fixed;inset:0;z-index:9;display:none;cursor:col-resize}
@media(max-width:760px){body{flex-direction:column}#mapf{flex:0 0 42vh;width:100%}#grip{display:none}
  #side{flex:1;min-height:0;max-width:none;width:100%;min-width:0;border-top:1px solid var(--line)}
  #tabs{flex-wrap:nowrap;overflow-x:auto}body.closed #mapf{flex:1}}
"""

SHELL_JS = r"""
'use strict';
const mapf=document.getElementById('mapf'),planf=document.getElementById('planf'),tabs=[...document.querySelectorAll('#tabs a[data-p]')];
const PAGE=/^[\w.-]+\.html(#.*)?$/;       // 이 사이트 안의 페이지만 연다
let mapSearch='';
function showMap(href){const m=/^map\.html(\?[^#]*)?(#.*)?$/.exec(href);if(!m)return;const q=m[1]||'',h=m[2]||'';
  if(q!==mapSearch){mapSearch=q;mapf.src='map.html'+q+h;}else mapf.contentWindow.postMessage({t:'hash',hash:h},'*');}
function openPlan(href){if(!PAGE.test(href))return;if(/^map\.html/.test(href))return showMap(href);
  if(/^kmz\.html/.test(href)){location.href=href;return;}
  document.body.classList.remove('closed');planf.src=href.replace(/^index\.html/,'overview.html');}
function mark(href){const p=href.split('#')[0],k=/^lot-/.test(p)?'lots.html':p;
  const exact=tabs.some(a=>a.dataset.p===href);tabs.forEach(a=>a.classList.toggle('on',exact?a.dataset.p===href:a.dataset.p===k));
  try{history.replaceState(null,'','#p='+encodeURIComponent(href));}catch(e){}}
window.addEventListener('message',e=>{const d=e.data;if(!d||typeof d.href!=='string')return;
  if(e.source===planf.contentWindow){if(d.t==='nav'&&PAGE.test(d.href))mark(d.href);else if(d.t==='map')showMap(d.href);else if(d.t==='open')openPlan(d.href);}
  else if(e.source===mapf.contentWindow&&d.t==='open')openPlan(d.href);});
tabs.forEach(a=>a.addEventListener('click',e=>{e.preventDefault();openPlan(a.dataset.p);}));
// 주소: index.html#p=lines.html%23east 처럼 사이드바에 열 페이지를 적는다. 예전 주소 index.html#data도 받는다
(function(){let h=location.hash.slice(1),p='overview.html';
  if(h.startsWith('p=')){try{const v=decodeURIComponent(h.slice(2));if(PAGE.test(v)&&!/^(index|map|kmz)\.html/.test(v))p=v;}catch(e){}}
  else if(/^[\w-]+$/.test(h))p='overview.html#'+h;
  planf.src=p;})();
// 사이드바 접기·펴기, 너비 조절
document.getElementById('hide').onclick=()=>document.body.classList.add('closed');
document.getElementById('show').onclick=()=>document.body.classList.remove('closed');
const grip=document.getElementById('grip'),veil=document.getElementById('veil'),side=document.getElementById('side');
function setW(px){const w=Math.max(320,Math.min(innerWidth-180,px));side.style.setProperty('--w',w+'px');grip.setAttribute('aria-valuenow',Math.round(w));try{localStorage.setItem('sideW',w);}catch(e){}}
try{const w=+localStorage.getItem('sideW');if(w)setW(w);}catch(e){}
grip.addEventListener('pointerdown',e=>{e.preventDefault();veil.style.display='block';grip.classList.add('drag');
  const mv=ev=>setW(innerWidth-ev.clientX-3),up=()=>{veil.style.display='none';grip.classList.remove('drag');removeEventListener('pointermove',mv);removeEventListener('pointerup',up);};
  addEventListener('pointermove',mv);addEventListener('pointerup',up);});
grip.addEventListener('keydown',e=>{const w=side.getBoundingClientRect().width;if(e.key==='ArrowLeft'){e.preventDefault();setW(w+40);}if(e.key==='ArrowRight'){e.preventDefault();setW(w-40);}});
"""

# 사이드바 안에 열린 페이지가 하는 일: 머리말을 숨기고, 지도 링크는 왼쪽 지도로 보내고, 지금 주소를 틀에 알린다
EMB_JS = r"""
(function(){if(window.parent===window||window.name!=='plan')return;
document.documentElement.classList.add('emb');
const say=m=>window.parent.postMessage(m,'*');
const here=()=>say({t:'nav',href:location.pathname.split('/').pop()+location.hash});
addEventListener('hashchange',here);here();
document.addEventListener('DOMContentLoaded',()=>document.querySelectorAll('iframe.mapframe').forEach(f=>{
  const a=document.createElement('a');a.className='btn';a.href=f.getAttribute('src');a.textContent='왼쪽 지도에서 보기';f.replaceWith(a);}));
document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[href]');if(!a)return;const h=a.getAttribute('href');
  if(/^map\.html/.test(h)){e.preventDefault();say({t:'map',href:h});}
  else if(/^(kmz|index)\.html/.test(h)){e.preventDefault();say({t:'open',href:h});}
  else if(/^https?:|\.pdf$/.test(h))a.target='_blank';});
})();
"""


def shell():
    """첫 화면(v0.3.30, 사용자 결정): 지도를 앞에 두고 계획은 오른쪽 사이드바에서 본다."""
    tabs = "".join(f'<a href="{h}" data-p="{h}">{t}</a>' for h, t in NAV if h not in ("index.html", "kmz.html"))
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>국가 기간 인프라 개념계획 {VERSION}: 계획 지도</title>
<meta name="description" content="북한 지역 국가 기간 인프라(교통·전력·통신) 개념계획 {VERSION}: 계획 지도와 노선, 공구, 2단계, 단계별 개발계획.">
<style>{BASE_CSS}{SHELL_CSS}</style></head><body>
<iframe id="mapf" name="map" src="map.html" title="계획 지도: 채택 선형, 역, 변전소·관리소, 2단계 노선"></iframe>
<button id="grip" role="separator" aria-orientation="vertical" aria-label="사이드바 너비 조절(좌우 화살표)" aria-valuenow="0"></button>
<div id="side">
<div class="hd"><b>국가 기간 인프라 개념계획 {VERSION}</b><a href="kmz.html">KMZ 뷰어</a><a href="{REPO}">GitHub</a><button id="hide" type="button" aria-label="계획 사이드바 접기">접기 ›</button></div>
<nav id="tabs" aria-label="계획 내용">{tabs}</nav>
<iframe id="planf" name="plan" title="계획 내용"></iframe>
</div>
<button id="show" type="button">‹ 계획 보기</button>
<div id="veil"></div>
<script>{SHELL_JS}</script>
<noscript><p style="padding:20px">스크립트가 꺼져 있습니다. <a href="overview.html">개요</a>와 <a href="map.html">지도</a>를 따로 열어 주세요.</p></noscript>
</body></html>"""


def page(title, body, active, extra_head=""):
    nav = "".join(f'<a href="{h}" class="{"on" if h == active else ""}">{t}</a>' for h, t in NAV)
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{H.escape(title)}</title>
<meta name="description" content="북한 지역 국가 기간 인프라(교통·전력·통신) 개념계획 {VERSION}: 선형 대안(경의고속철도·동해선 축), 채택 선형 52개 공구, 하천 교차·지형 선별, 사업비 시나리오.">
<style>{BASE_CSS}{SITE_CSS}</style><script>{EMB_JS}</script>{extra_head}</head><body>
<div class="top"><div class="in"><a class="brand" href="index.html">국가 기간 인프라 개념계획 {VERSION}</a>{nav}
<a href="{REPO}">GitHub</a></div></div>
<main>{body}</main>
<footer><div class="in">개념계획 {VERSION} · {DATE} · 민간 재건 목적의 기획 자료이며 예산 승인·시공 설계·투자 약정이 아닙니다.
참조선·공구·교차점: © OpenStreetMap contributors(ODbL 1.0) · 하천: HydroRIVERS v1.0 · 지형: Copernicus DEM GLO-90 · 배경: Natural Earth.</div></footer>
</body></html>"""


def index():
    sm = json.loads((DATA / "model_summary.json").read_text(encoding="utf-8"))
    seg = pd.read_csv(DATA / "segments.csv")
    sc = sm["scenarios"][str(sm["scenario"])]
    x = seg[["rail_x_large", "rail_x_medium", "rail_x_small"]].sum()
    lot = pd.read_csv(DATA / "lot_register.csv")
    lb = lot[lot.in_base_cost == "예"]
    nw, ne_ = int((lb.axis == "서부").sum()), int((lb.axis == "동부").sum())
    ax = sm["by_axis"]
    alt_df = pd.read_csv(DATA / "alignment_alternatives.csv")
    k3 = alt_df[(alt_df.axis == "동부") & (alt_df.decision == "채택") & alt_df.rep.astype(bool)].iloc[0]
    hv = alt_df[(alt_df.axis == "동부") & (alt_df.alt == f"S{[0.0, 0.1, 0.3, 1.0].index(float(k3.lam))}-경유")].iloc[0]
    hv_dc = k3.cost_struct_tn - hv.cost_struct_tn
    kpis = [
        (f"{sc['length_km']:,.1f} km", "북측 신설 연장(채택 선형)", f"경의고속철도 {ax['서부']['length_km']:,.1f} km · 동해선 축 {ax['동부']['length_km']:,.1f} km(두만강 국경까지, 라선–국경 {sm['border_ext']['length_km']:.1f} km 포함)"),
        (f"{sc['total']:,.2f}조 원", "개략 사업비(예비비 포함)", f"서부 {ax['서부']['total']:.2f} · 동부 {ax['동부']['total']:.2f} · 국제연결(중국) {sm['intl']['total']:.2f} 포함 · v0.3.4까지 {sm['scenarios']['3']['total']:.2f} · v0.1 {sm['v01_total']:.2f}"),
        (f"{len(lot)}개", "채택 선형 공구(약 20 km)", f"경의 {nw}개 · 동해선 {ne_}개 · 공구별 사업비·구조물 후보"),
        (f"{int(lot.x_large.sum() + lot.x_medium.sum() + lot.x_small.sum())}곳", "하천 교차 후보(채택 선형)", f"대 {int(lot.x_large.sum())} · 중 {int(lot.x_medium.sum())} · 소 {int(lot.x_small.sum())} — 교량 수량 아님"),
    ]
    kp = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div><div class="s">{s}</div></div>'
                 for v, l, s in kpis)
    rows = "".join(
        f"<tr><td>{r.segment}</td><td>{r.axis}</td><td class='n'>{r.plan_km_v01:,}</td><td class='n'>{r.rail_km:,.1f}</td>"
        f"<td class='n'>{r.rail_south_km:,.1f}</td><td class='n'>{r.packages}</td>"
        f"<td class='n'>{r.rail_terrain_산지_share:.0%}</td><td class='n'>{int(r.rail_x_total)}</td></tr>"
        for r in seg.itertuples())
    alt = [a for a in sm["alternatives"] if a["rep"] or a["alt"] == "S0-자유"]
    def num(v, f="{:,.1f}"):
        return "–" if v is None else f.format(v)
    arows = "".join(
        f"<tr><td>{a['axis']}</td><td>{a['alt']}</td><td>{H.escape(a['name'])}</td><td class='n'>{num(a['lam'], '{:g}')}</td>"
        f"<td class='n'>{a['length_km']:,.1f}</td><td class='n'>{a['tunnel_km']:,.1f}</td><td class='n'>{a['bridge_km']:,.1f}</td>"
        f"<td class='n'>{a['run_min_350' if a['alt'][:2] in ('K1', 'K2') else 'run_min_260']:,.0f}</td>"
        f"<td class='n'>{a['civil_tn']:,.2f}</td><td>{a.get('decision') or ''}</td></tr>" for a in alt)
    data_files = [
        ("downloads/01_master_plan.pdf", "기본계획 PDF", "인쇄·열람용 전체 보고서"),
        ("downloads/planning_model.xlsx", "사업비 모델(Excel)", "파란색 가정을 바꾸면 사업비·재원·자재가 다시 계산됨"),
        ("downloads/segments.csv", "구간 표", "계획·직선·OSM 참조선 연장, 남측 연장, 지형 비율, 하천 교차 수"),
        ("downloads/package_register.csv", "공구 레지스터", "61개 공구: 위치(km), 남북 위치, 지형, 하천 교차, v0.1 ID 대응"),
        ("downloads/river_crossings.csv", "하천 교차 후보", "600곳: 유역면적, Strahler 차수, 평균유량, 규모, 공구"),
        ("downloads/reference_alignments.geojson", "참조선(GeoJSON)", "구간별 철도·도로 참조선 — QGIS에서 열기"),
        ("downloads/alignment_alternatives.csv", "선형 대안 표", "36개 대안: 연장, 지형, 하천 교차, 터널·교량 후보, 주행시간, 노반·궤도 공사비"),
        ("downloads/alignment_alternatives_legs.csv", "선형 대안 구간 표", "대안별 경유역 사이 구간 값"),
        ("downloads/alignment_structures.csv", "터널·교량 후보 구간", "대안·구간별 후보 구간의 위치(km), 연장, 최대 깊이"),
        ("downloads/alignment_crossings.csv", "선형 대안 하천 교차", "대안·구간별 하천 교차점: 위치(km), 규모, 이름, 좌표"),
        ("downloads/alignment_alternatives.geojson", "선형 대안(GeoJSON)", "대안 선형과 경유역 — QGIS에서 열기"),
        ("downloads/lot_register.csv", "선형 공구 표", "채택 선형(K1·K3)을 나눈 공구: 공구명, 위치, 지형, 선형, 공종 구성, 하천, 노반·궤도 공사비, 개략 사업비"),
        ("downloads/lot_structures.csv", "선형 공구별 터널·교량 후보", "공구별 후보 목록: 위치(km), 연장, 최대 깊이, 좌표"),
        ("downloads/tunnel_register.csv", "터널 후보 목록", "터널별 위치, 연장, 입·출구 좌표와 표고, 기울기, 토피, 곡선반경, 공사비"),
        ("downloads/station_register.csv", "역과 시간표", "역 14곳의 위치(km), 좌표, 앞 역과의 거리, 모든 역 정차 열차의 도착·출발 시각(분)"),
        ("downloads/phase2_lines.csv", "2단계 장기계획: 기존선 직선화", "평양–원산, 서울–원산, 신안주–강계, 길주–혜산: 직선화 정도별 연장, 새 노반, 터널·교량 후보, 공사비"),
        ("downloads/phase2_border.csv", "압록강–두만강 국경 철도 현황", "강계–만포–혜산–삼지연, 무산–회령–두만강: 기존 선형의 연장, 급한 곡선, 지형"),
        ("downloads/expressway_sections.csv", "고속도로: 역 근처 분리 구간", "역 14곳 둘레에서 철도와 떨어뜨린 도로 선형의 연장, 철도와의 차이, 나들목–역 거리"),
        ("downloads/expressway.geojson", "고속도로 선형(GeoJSON)", "철도와 나란한 구간, 역 근처 분리 구간, 나들목(구상) — QGIS에서 열기"),
        ("downloads/KoreaRailroad_Ver2021.04.kmz", "한국 철도 자료(KMZ)", "KOREA RAILROAD DB Ver 2021.04(Zermoth, 커뮤니티 자료): 남북한 철도 노선과 역. 구글 어스나 이 사이트의 KMZ 뷰어로 열기"),
        ("downloads/roadmap_sections.csv", "단계별 개발계획: 개통 구간 일정", "1단계 개통 구간 6개의 준비·노반·궤도·시운전 기간과 개통 시점(착수 뒤 개월)"),
        ("downloads/roadmap_phase1.csv", "단계별 개발계획: 공구별 일정", "공구 52개의 노반 공기와 그것을 정하는 공종(토공·교량·터널)"),
        ("downloads/roadmap_phase2.csv", "단계별 개발계획: 2단계 순서", "2단계 사업 16개의 순서, 착수·완료 연차, 공사비 범위, 순서의 근거"),
        ("downloads/roadmap_annual.csv", "단계별 개발계획: 연차별 투자", "착수 뒤 연차별 투자액(조 원): 경의고속철도, 동해선 축, 2단계"),
        ("downloads/jangjin_options.csv", "함흥–장진 황초령 오르막 비교(검토)", "점착식 25‰·35‰ 굽이 선형, 톱니궤도: 연장, 터널·교량 후보, 공사비 어림"),
        ("downloads/jangjin_options.geojson", "함흥–장진 검토 선형(GeoJSON)", "세 가지 검토 선형과 기존 장진선 — QGIS에서 열기"),
        ("downloads/phase2_lines.geojson", "2단계 직선화 선형(GeoJSON)", "기존선 네 노선을 직선화한 선형 — QGIS에서 열기"),
        ("downloads/water_corridor.geojson", "선형 주변 수면(GeoJSON)", "채택 선형 3 km 안의 호수·저수지·넓은 하천 수면(OSM)"),
        ("downloads/facility_register.csv", "변전소·구분소·관리소 배치", "시설별 위치(km), 공구, 좌표, 지반고, 자리 구분"),
        ("downloads/lot_crossings.csv", "선형 공구별 하천 교차", "공구별 교차점: 위치(km), 규모, 유역면적, 이름, 좌표"),
        ("downloads/adopted_points_100m.csv", "채택 선형 100 m 측점", "좌표, 지반고, 계획고, 곡선 반경, 지형 구분, 공종"),
        ("downloads/lots.geojson", "선형 공구(GeoJSON)", "채택 선형 공구별 선 — QGIS에서 열기"),
        ("lots.html", "공구별 좌표 파일", "공구 페이지마다 100 m 측점 좌표(CSV, WGS84·UTM 52N)와 선형·구조물 후보·하천 교차(GeoJSON)"),
        ("downloads/packages.geojson", "개념 공구(GeoJSON)", "참조 철도선 균등 등분(v0.2의 61개)"),
        ("downloads/river_crossings.geojson", "하천 교차(GeoJSON)", "교차 후보 점"),
    ]
    dl = "".join(f'<li><a href="{f}">{t}</a> — {d} <code>{f.split("/")[-1]}</code></li>' for f, t, d in data_files)
    # ---- 요약에 쓰는 값
    def A_(axis, code):
        return alt_df[(alt_df.axis == axis) & (alt_df.alt == code)].iloc[0]
    k1 = alt_df[(alt_df.axis == "서부") & (alt_df.decision == "채택") & alt_df.rep.astype(bool)].iloc[0]
    li = [0.0, 0.1, 0.3, 1.0].index(float(k1.lam))
    k2, k1a = A_("서부", f"K2-S{li}"), A_("서부", f"K1A-S{li}")
    exw, exe = A_("서부", "A"), A_("동부", "A")
    intl, bx = sm["intl"], sm["border_ext"]

    TT = json.loads((DATA / "timetable_summary.json").read_text(encoding="utf-8"))
    SR_ = pd.read_csv(DATA / "station_register.csv")
    SR = SR_.set_index("name")
    FC = pd.read_csv(DATA / "facility_register.csv")
    CS = pd.read_csv(DATA / "corridor_sections.csv")
    old_w, old_e = (float(CS[(CS.axis == a) & (CS.kind == "기존 철도 자리")].length_km.sum()) for a in ("서부", "동부"))
    town_w, town_e = (float(CS[(CS.axis == a) & (CS.kind == "시가지 통과(신설)")].length_km.sum()) for a in ("서부", "동부"))
    n_w, n_e = (int((SR_.axis == a).sum()) for a in ("서부", "동부"))

    def lcard(axis, title, sub, stops, row, ex, run_key, vmax, img, anchor, c):
        g = lot[lot.axis == axis]
        L, tb = g.length_km.sum(), g.tunnel_km.sum() + g.bridge_km.sum()
        st_ = "".join((f"<em>{n[1:]}</em>" if n.startswith("|") else f'<span class="{"s" if n.startswith("~") else ""}">{n.lstrip("~")}</span>') + ("<i>–</i>" if k < len(stops) - 1 else "")
                      for k, n in enumerate(stops))
        return f"""<div class="lcard" style="--c:{c}"><h3>{title}</h3><p class="sub">{sub}</p><div class="stops">{st_}</div>
<dl class="facts"><dt>북측 신설</dt><dd><b>{L:,.1f} km</b> <small>군사분계선부터 국경까지</small></dd>
<dt>소요시간</dt><dd><b>{TT[axis]['allstop_min']:,.0f}분</b> <small>북측 구간, 역 {TT[axis]['stops']}곳에 모두 정차(역당 {TT[axis]['dwell_per_stop']:g}분), 최고 {vmax} km/h · 정차 없이 {row[run_key]:,.0f}분</small></dd>
<dt>터널·교량 후보</dt><dd><b>{tb:,.0f} km</b> <small>연장의 {tb / L:.0%}(터널 {g.tunnel_km.sum():,.0f} · 교량 {g.bridge_km.sum():,.0f} km)</small></dd>
<dt>개략 사업비</dt><dd><b>{ax[axis]['total']:,.2f}조 원</b> <small>철도·고속도로·기타 인프라, 예비비 포함</small></dd>
<dt>공구</dt><dd><b>{len(g)}개</b> <small>약 20 km 단위</small></dd></dl>
<img src="assets/{img}" alt="{title} 채택 선형 지도" loading="lazy">
<div class="go"><a class="btn" href="lines.html#{anchor}">노선 상세</a><a class="btn" href="lots.html#{anchor}">공구 {len(g)}개</a><a class="btn" href="map.html#{anchor}">지도</a></div></div>"""
    cards2 = (lcard("서부", "경의고속철도", "서부축 · 여객전용 복선 고속철도 · 광명·서울에서 신의주, 중국 단둥 연결",
                    ["~광명", "~서울", "~도라산", "|군사분계선", "개성", "사리원", "평양", "순안(평양국제공항)", "신안주", "정주", "신의주"], k1, exw, "run_min_350", 350, "line_west.svg", "west", "#5b3fd1")
              + lcard("동부", "동해선 축", "동부축 · 여객전용 복선 고속철도(260 km/h) · 제진에서 두만강 국경, 러시아 하산 연결",
                      ["~제진", "|군사분계선", "고성", "원산", "고원", "함흥", "단천", "청진", "라선", "두만강 국경"], k3, exe, "run_min_260", 260, "line_east.svg", "east", "#008f75"))
    cost_items = [("고속도로", sc["road"], f"{sc['length_km']:,.1f} km, 철도와 나란히 놓는다고 가정"), ("철도", sc["rail"], "복선전철, 지형 가중 단가"),
                  ("전력·통신·가설·물류", sc["other"], "일괄 가정"), ("국제연결(중국 단둥)", sc["intl"], "접속선과 국경 철도교 분담분"),
                  ("예비비", sc["contingency"], "위 합계의 20%")]
    mx = max(v for _, v, _ in cost_items)
    cbars = "".join(f'<div>{n} <small>{d}</small></div><div class="bar"><i style="width:{v / mx * 100:.1f}%"></i></div><div class="v">{v:,.2f}</div>' for n, v, d in cost_items)
    cbars += f'<div class="t">총계</div><div class="t"></div><div class="v t">{sc["total"]:,.2f}조 원</div>'
    dec = [("해주", "경유하지 않음", f"경유하면 {k2.length_km - k1.length_km:,.0f} km 길어지고 노반·궤도 공사비가 {k2.cost_struct_tn - k1.cost_struct_tn:,.2f}조 원 늘어납니다. 해주 경유안은 도시 안에서 기존 철도 자리를 따르게 하지 않은 선형이라 소요시간은 바로 견줄 수 없습니다."),
           ("안주 일대", "신안주에서 꺾음", f"평양–정주 직결보다 {k1.length_km - k1a.length_km:,.1f} km 길고 {k1.cost_struct_tn - k1a.cost_struct_tn:,.2f}조 원 더 들지만 신안주를 지납니다."),
           ("함흥", "기존 함흥역은 경유하지 않음", f"선형은 기존 함흥역에서 {k3['dist_함흥_km']:,.1f} km 떨어진 곳을 지나고, 선형 위에 새 함흥역을 둡니다."),
           ("도시", "헐지 않고 기존 철도 자리를 넓힘", f"역이 있는 도시에서는 기존 철도 자리를 넓혀 다시 짓습니다(서부 {old_w:,.1f} km, 동부 {old_e:,.1f} km). 역이 없는 읍·시가지는 돌아갑니다. 새로 놓는 구간이 시가지를 지나는 길이가 서부 약 37 → {town_w:,.1f} km, 동부 약 58 → {town_e:,.1f} km로 줄었습니다. 대신 이 구간에서는 열차가 속도를 줄입니다. <a href=\"lines.html\">노선</a>"),
           ("평양 북쪽", "공항 역", "순안에 순안(평양국제공항)역을 둡니다."),
           ("2단계", "장기계획: 기존 간선을 고쳐 쓰고 경원선만 고속전철", "새 노선은 청수–만포 하나뿐입니다. 서울–원산, 신안주–강계, 길주–혜산의 기존 선형을 최대한 곧게 폅니다(v0.3.21). 평양–원산은 추가령구조곡을 이용해 평산–세포–원산으로 갑니다(v0.3.24). 사리원–평산–세포와 개성–평산은 허용 폭을 5 km로 넓혀 더 폈습니다(v0.3.27). 경원선(서울–원산)만 고속전철이고 나머지는 일반열차입니다. 평양–남포–해주 일반철도와 신의주–만포 연결(청수–만포 신설)을 더했습니다(v0.3.25). 압록강–두만강 국경 철도는 선형을 두고 노반 공사·현대화·용량 확대만 하고, 남측 서울역·청량리역·강릉역 연결을 함께 실었습니다(v0.3.22). 1단계 사업비에는 없습니다. <a href=\"phase2.html\">2단계 장기계획</a>"),
           ("기존선을 따르는 공구", "서부 일곱 개 공구", f"군사분계선–개성, 사리원 남쪽 19 km, 황주–평양, 순안–신안주, 신안주 서쪽 21 km는 공구 전체가 기존 철도 자리를 따릅니다(v0.3.19). 서부 연장 372.3 → {k1.length_km:,.1f} km, 정차 없이 71 → {k1.run_min_350:,.0f}분. 순안–신안주의 고속도로 옆 선형은 쓰지 않습니다. <a href=\"lines.html#west\">노선</a>"),
           ("회랑 배치", "고속도로와 복선 고속철도를 나란히", "한 회랑에 왕복 4차로 고속도로와 복선 고속철도를 나란히 놓습니다(평지 용지 폭 약 57 m). 일반열차는 기존선이 맡으므로 새로 놓는 복선은 고속철도입니다. <a href=\"composition.html#layout\">배치 단면</a>"),
           ("고속도로 선형", "역 근처에서만 철도와 분리", "고속도로는 역 14곳 둘레에서만 철도와 떨어져 시가지 밖을 돌고, 나머지는 철도와 나란히 갑니다(v0.3.26). 도로 선형은 서부축에서 철도보다 약 18 km 깁니다(대부분 평양). 사업비는 바꾸지 않았습니다. <a href=\"composition.html#road\">고속도로</a>"),
           ("화물·일반열차", "기존선이 맡음", "새로 놓는 선로는 전부 여객전용 고속철도입니다(v0.3.18). 북측에 쓰는 철로가 이미 있으므로 화물열차와 일반열차는 기존선이 맡습니다. 그래서 기울기를 12.5‰에서 35‰로 되돌렸고 터널·교량 후보가 줄었습니다. <a href=\"composition.html#share\">비교</a>"),
           ("터널", "깎기 50 m까지는 깎음", "깎기 깊이 50 m를 넘는 곳만 터널 후보로 둡니다(종전 25 m). 터널은 발파 굴착(NATM)을 가정하며 주문 제작하는 TBM은 쓰지 않습니다. <a href=\"tunnels.html\">터널</a>"),
           ("역", f"{n_w + n_e}곳", f"경의고속철도 {n_w}곳(개성·사리원·평양·순안(평양국제공항)·신안주·정주·신의주), 동해선 축 {n_e}곳(고성·원산·고원·함흥·단천·청진·라선)입니다. 원산–청진이 너무 멀어 함흥역과 단천역을 더했고, 평라선이 갈라지는 고원에 고원역을 더했습니다(v0.3.27, 고원읍 중심에서 {SR.city_dist_km['고원역']:.1f} km). 함흥역은 시가지 중심에서 {SR.city_dist_km['함흥역']:.1f} km, 단천역은 {SR.city_dist_km['단천역']:.1f} km 떨어진 선로 위에 있습니다."),
           ("동해선 속도", "KTX-이음에 맞춤", "부산–강릉 동해선을 달리는 KTX-이음의 최고속도 260 km/h를 동해선 축에 씁니다(종전 200 km/h)."),
           ("소요시간", "모든 역 정차 기준", f"역마다 {TT['서부']['dwell_per_stop']:g}분 서고 가속·감속을 넣으면 군사분계선–신의주 {TT['서부']['allstop_min']:,.0f}분, 군사분계선–두만강 국경 {TT['동부']['allstop_min']:,.0f}분입니다. 정차 없이 곡선 제한만 보면 {TT['서부']['nonstop_min']:,.0f}분, {TT['동부']['nonstop_min']:,.0f}분입니다. <a href=\"lines.html\">역별 시각</a>"),
           ("황해도 태양광", "대규모 발전단지 설치", "쌀 생산은 남쪽이 더 많고 이 지역 농지의 지력 회복을 기대하기 어렵다고 보아, 농지 복구보다 발전 용지로 씁니다. 규모와 사업비는 정하지 않았습니다."),
           ("변전소·관리소", "배치 후보를 잡음", f"전철 변전소 {int((FC.kind == '변전소').sum())}곳과 유지보수 관리소 {int((FC.kind == '관리소').sum())}곳입니다. <a href=\"facilities.html\">배치 보기</a>"),
           ("사리원·원산", "경유", "사리원은 비용이 가장 낮은 통로에, 원산은 지형상 모든 선형이 지나는 자리에 있습니다."),
           ("국경", "두만강 국경과 단둥 연결 포함", f"라선–두만강 국경 {bx['length_km']:,.1f} km({bx['total']:,.2f}조 원)와 신의주–단둥 국제연결({intl['total']:,.2f}조 원)이 사업비에 들어 있습니다.")]
    drows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in dec)
    body = f"""
<section class="hero">
<h1>북한 지역 국가 기간 인프라 개념계획</h1>
<iframe class="mapframe" id="map" src="map.html" title="최종 계획 지도: 채택 선형, 역, 변전소·관리소" loading="eager"></iframe>
<p class="meta mapcap">최종 계획 지도입니다. 선을 누르면 공구 요약이, 표식을 누르면 역·변전소·관리소 이름이 나옵니다. <a href="map.html">전체 화면으로 열기</a> · 채택하지 않은 선형은 <a href="alternatives.html">대체 계획</a></p>
<p class="lead">통일 이후를 가정해, 군사분계선에서 신의주와 두만강 국경까지 <b>철도와 고속도로 {sc['length_km']:,.0f} km</b>를 새로 놓는 민간 개념계획입니다.
서쪽의 경의고속철도와 동쪽의 동해선 축, 두 노선으로 이루어지며 개략 사업비는 <b>{sc['total']:,.0f}조 원</b>입니다.</p>
<div class="badges"><span>{VERSION} · {DATE}</span><span>단계: 개념(G0), 승인·설계 전</span><span>선형: 90 m 지형자료로 만든 선별용</span><span>민간 재건·공공서비스 목적</span></div>
</section>
<div class="premise">
<h2>전제: 기존 시설은 고쳐 쓰지 않고 새로 짓습니다</h2>
<p>북한의 기존 철도·도로와 터널·교량 같은 지하·구조물은 상태가 나빠 고쳐 쓸 대상으로 보지 않습니다.
이 계획은 기존 시설을 없는 것으로 치고 노반, 터널, 교량, 궤도, 전력·통신을 모두 새로 구축합니다. 사업비에도 기존 시설의 재활용이나 개량은 넣지 않았습니다.</p>
<ul>
<li><b>근거.</b> 2018년 남북 철도 공동조사 결과보고서는 경의선·동해선 북측 구간의 시설·시스템 전반이 "노후화가 심각한 상태"라고 평가했습니다.
운행 속도는 시속 30~50 km였고, 교량은 지은 지 60~110년 된 것이 그대로 쓰였으며, 터널에는 균열·누수·배수 문제가 겹쳐 있었습니다
(<a href="https://www.hankookilbo.com/news/article/201903291571047929" target="_blank" rel="noopener">한국일보 2019-03-29</a>,
<a href="https://www.tongilnews.com/news/articleView.html?idxno=128274" target="_blank" rel="noopener">통일뉴스 2019-03-29</a>).</li>
<li><b>선형.</b> 그래서 지형을 보고 곧게 편 새 선형을 씁니다. 다만 도시 안에서는 건물을 헐지 않도록 기존 철도 자리를 넓혀 그 위에 새로 짓습니다(v0.3.17). 기존 일반철도는 일반열차용으로 남으며 그 개량은 이 계획에 없습니다. 기존 철도·도로를 따른 참조선과 채택하지 않은 선형은 <a href="alternatives.html">대체 계획</a>에 따로 모았습니다.</li>
<li><b>남은 확인.</b> 공동조사는 두 간선만 봤고, 통일부는 보고서가 문제 구간 위주라고 설명했습니다. 개별 시설의 상태는 이 계획에서 조사하지 않았습니다.</li>
</ul>
</div>
<div class="big3">
<div><b>{sc['length_km']:,.1f} km</b><span>북측 신설 연장</span><small>경의고속철도 {ax['서부']['length_km']:,.1f} km + 동해선 축 {ax['동부']['length_km']:,.1f} km</small></div>
<div><b>{sc['total']:,.2f}조 원</b><span>개략 사업비(예비비 포함)</span><small>서부 {ax['서부']['total']:,.2f} + 동부 {ax['동부']['total']:,.2f}조 원 · 동시 착수 시 연 최대 {sm['peak_annual']:,.2f}조 원</small></div>
<div><b>{len(lot)}개 공구</b><span>약 20 km 단위로 나눈 구간</span><small>공구마다 지도·좌표·종단면·사업비·터널·교량 후보</small></div>
</div>

<h2 id="lines">두 노선</h2>
<p class="sec-lead">기존 철도를 따라가지 않고 지형을 보고 곧게 편 새 선형입니다. 색이 칠해진 역이 북측 역입니다.</p>
<div class="lines2">{cards2}</div>

<h2 id="cost">사업비 {sc['total']:,.2f}조 원의 구성</h2>
<p class="sec-lead">공구 연장에 지형(평지·구릉·산지)별 km당 단가를 곱해 더했습니다. 단위는 조 원입니다.</p>
<div class="cbars">{cbars}</div>
<p class="meta">토지보상, 발전소, 차량, 국경역·통관 시설, 금융비용, 남측 국내 사업은 들어 있지 않습니다. 공구별 금액은 <a href="lots.html">공구</a>에, 계산식은 <a href="downloads/planning_model.xlsx">Excel 모델</a>에 있습니다.
v0.1의 단일 단가 계산은 {sm['v01_total']:,.2f}조 원이었습니다.</p>

<h2 id="decisions">정해진 것</h2>
<div class="tw"><table class="dec"><thead><tr><th>대상</th><th>결정</th><th>근거</th></tr></thead><tbody>{drows}</tbody></table></div>

<h2 id="caveat">이 수치를 읽을 때</h2>
<ul class="caveat">
<li><b>시공선형이 아닙니다.</b> 90 m 지형자료로 만든 선별용 선형이라 좌표, 공구 경계, 터널·교량 위치는 측량과 지질조사 뒤에 다시 정합니다.</li>
<li><b>터널·교량은 후보입니다.</b> 깎기 50 m, 쌓기 12 m를 넘는 구간을 고른 것이며 구조물 수량이 아닙니다.</li>
<li><b>사업비는 기획용 가정입니다.</b> 국내 사업의 km당 사업비를 지형별로 적용했습니다. 곧게 편 선형은 터널·교량이 많아 실제보다 낮게 잡혔을 수 있습니다.</li>
<li><b>기존 시설은 계산에 없습니다.</b> 기존 선로·터널·교량을 재활용해 줄어들 비용이나, 철거·이설에 드는 비용은 넣지 않았습니다.</li>
<li><b>전제가 있습니다.</b> 민간 행정과 안전한 건설이 가능한 상황을 가정했습니다. 강제동원, 무보상 수용, 군사적 용도는 범위에 없습니다.</li>
</ul>

<h2 id="more">더 자세히</h2>
<div class="cards">
<a class="card" href="lines.html"><b>노선 상세</b><span>두 노선의 구간별 지형, 종단면도, 터널·교량 후보, 하천, 남측 구간, 국경 연결, 대안 비교</span></a>
<a class="card" href="composition.html"><b>철로 구성</b><span>고속도로와 복선 고속철도를 나란히 놓는 배치 단면, 종류별 연장·규격·사업비</span></a>
<a class="card" href="lots.html"><b>공구 {len(lot)}개</b><span>공구마다 위치도, 좌표, 종단면도, 개략 사업비, 공종 구성, 터널·교량 후보, 하천 교차</span></a>
<a class="card" href="tunnels.html"><b>터널</b><span>터널 후보의 길이·토피·기울기·입출구 좌표, 설계 가정, 방재 기준</span></a>
<a class="card" href="facilities.html"><b>변전소·관리소</b><span>전철 변전소·구분소와 유지보수 관리소의 배치 후보, 좌표, 배치 기준</span></a>
<a class="card" href="roadmap.html"><b>단계별 개발계획</b><span>경의선, 동해선, 2단계의 진행 순서. 1단계 개통 시점, 2단계 20년 일정, 연차별 투자</span></a>
<a class="card" href="kmz.html"><b>KMZ 뷰어</b><span>한국 철도 자료(KMZ)나 가지고 있는 KMZ·KML 파일을 지도에 열어 보고 이 계획의 선형과 겹쳐 봅니다</span></a>
<a class="card" href="plan.html"><b>기본계획 {VERSION}</b><span>노선, 선형 대안, 통합 설계, 구조물, 물류, 일정, 사업비, 검증</span></a>
<a class="card" href="validation.html"><b>검증 실행계획</b><span>단계 승인(G0~G5)과 검증 과제 V01~V08</span></a>
<a class="card" href="sources.html"><b>출처</b><span>공간 데이터 라이선스, 선형 기준, 공종 단가, 남측 시설 현황</span></a>
<a class="card" href="downloads/01_master_plan.pdf"><b>PDF 내려받기</b><span>인쇄용 기본계획 전체</span></a>
</div>

<details class="more" id="data"><summary>데이터 내려받기</summary>
<ul class="dl">{dl}</ul>
<p class="meta">GIS·표 데이터는 OpenStreetMap 파생 데이터로 ODbL 1.0을 따릅니다. 원본과 재현 스크립트는 <a href="{REPO}">GitHub 저장소</a>에 있습니다.</p>
</details>
<script>if(location.hash==='#data')document.getElementById('data').open=true;addEventListener('hashchange',()=>{{if(location.hash==='#data')document.getElementById('data').open=true}});</script>
"""
    alt_body = f"""
<h1>대체 계획: 채택하지 않은 선형과 참조선</h1>
<p class="lead">최종 계획을 정하면서 견주어 본 선형과, 기존 철도·도로를 따른 참조선을 모은 페이지입니다.
여기 있는 것은 <b>최종 계획이 아닙니다</b>. 최종 계획은 <a href="overview.html">개요</a>와 <a href="map.html">지도</a>에 있습니다.</p>
<nav class="subnav"><a href="#alt">선형 대안</a><a href="#altmap">대안 지도</a><a href="#ref">참조선 구간</a><a href="#refmap">참조 지도</a></nav>

<h2 id="alt">선형 대안 비교: 얼마나 곧게 펼 수 있나</h2>
<p>기존 철도·도로 회랑 외에, 지형 기복에 비용을 매긴 최소비용 경로로 직선화 정도(λ)를 4단계로 바꿔 가며 선형을 만들었습니다.
λ=0은 지형을 무시한 최대 직선화이고, λ가 클수록 기복이 큰 곳을 돌아갑니다. 경의고속철도 경로안(K1·K2·K1A)과 동해선 축(K3, 아시안 하이웨이 6호선 회랑)도 같은 방법으로 비교했습니다.
표는 북측 구간 기준이며, 동부는 군사분계선에서 두만강 국경(조러 친선교)까지입니다.</p>
<div class="tw"><table><thead><tr><th>축</th><th>대안</th><th>이름</th><th class="n">λ</th><th class="n">연장(km)</th><th class="n">터널 후보(km)</th>
<th class="n">교량 후보(km)</th><th class="n">주행(분)</th><th class="n">노반·궤도(조 원)</th><th>결정</th></tr></thead><tbody>{arows}</tbody></table></div>
<p class="meta">대표안과 최대 직선화(S0-자유)만 표시. 주행시간은 최고속도 260 km/h, 경의고속철도(K1·K2·K1A)는 350 km/h 기준. 노반·궤도 공사비는 KDI 2021 복선 공종 단가(2019년 가격)이며
시스템·역사·용지비를 뺀 대안 비교용 값으로, 기본 사업비(지형 가중 단가 방식)와는 다른 방법입니다.</p>
<h2 id="altmap">대안 지도</h2>
<p><img src="assets/alternatives_west.svg" alt="서부 축 선형 대안 지도" loading="lazy"></p>
<p><img src="assets/alternatives_east.svg" alt="동부 축 선형 대안 지도" loading="lazy"></p>
<p><img src="assets/alternatives_tradeoff.svg" alt="직선화 정도에 따른 연장과 노반·궤도 공사비" loading="lazy"></p>
<p>방법·한계와 경유 도시 검토는 <a href="plan.html#선형-대안-직선화와-경유-도시">기본계획의 선형 대안 장</a>에 있습니다.</p>

<h2 id="ref">참조선 구간 요약(v0.2): 기존 철도를 따른 7개 구간</h2>
<p class="meta">기존 철도 참조선을 나눈 7개 구간과 61개 개념 공구입니다. 기본 사업비는 v0.3.5부터 채택 선형을 나눈 <a href="lots.html">공구</a> 기준으로 계산합니다.</p>
<div class="tw"><table><thead><tr><th>구간</th><th>축</th><th class="n">계획(km)</th><th class="n">OSM 철도 참조선</th><th class="n">남측(km)</th>
<th class="n">공구</th><th class="n">산지 비율</th><th class="n">하천 교차</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="meta">하천 교차는 유역 10 km² 이상 하천과 철도 참조선의 교차 후보(HydroRIVERS). 산지 비율은 참조선 ±1 km, 1 km 구간 기복 100 m 이상 비율.</p>

<h2 id="refmap">참조 지도</h2>
<p class="sec-lead">기존 철도·도로 참조선, 61개 개념 공구, 하천 교차 후보, 선형 대안을 모두 켠 지도입니다. 오른쪽 위 목록에서 최대 직선화와 도로 회랑 대안을 켤 수 있습니다. <a href="map.html?ref">전체 화면으로 열기</a></p>
<iframe class="mapframe" src="map.html?ref" title="참조 지도: 참조선·개념 공구·선형 대안" loading="lazy"></iframe>
"""
    return (page(f"국가 기간 인프라 개념계획 {VERSION}", body, "overview.html"),
            page(f"대체 계획: 선형 대안과 참조선 — {VERSION}", alt_body, "alternatives.html"))


def doc(md_name, out_name):
    title, body = md_to_html(ROOT / "docs" / md_name)
    body = body.replace('src="../gis/', 'src="assets/')
    return out_name, page(f"{title} — {VERSION}", f'<article class="doc">{body}</article>', out_name)


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    (SITE / "assets").mkdir(parents=True)
    (SITE / "downloads").mkdir()
    ix, alt_page = index()
    (SITE / "overview.html").write_text(ix, encoding="utf-8")   # v0.3.30: 예전 첫 화면은 개요 페이지로
    (SITE / "index.html").write_text(shell(), encoding="utf-8")
    (SITE / "alternatives.html").write_text(alt_page, encoding="utf-8")
    lb, lh = lines_page.build(VERSION, DATE)
    (SITE / "lines.html").write_text(page(f"노선 상세: 경의고속철도·동해선 축 — {VERSION}", lb, "lines.html", lh), encoding="utf-8")
    lb, lh = lots_page.build_index(VERSION, DATE)
    (SITE / "lots.html").write_text(page(f"공구 구성: 경의고속철도·동해선 축 — {VERSION}", lb, "lots.html", lh), encoding="utf-8")
    tb_, th_ = tunnels_page.build(VERSION, DATE)
    (SITE / "tunnels.html").write_text(page(f"터널 후보 제원: 경의고속철도·동해선 축 — {VERSION}", tb_, "tunnels.html", th_), encoding="utf-8")
    if (DATA / "phase2_lines.csv").exists():
        pb_, ph_ = phase2_page.build(VERSION, DATE)
        (SITE / "phase2.html").write_text(page(f"2단계 장기계획: 기존선 직선화 — {VERSION}", pb_, "phase2.html", ph_), encoding="utf-8")
    if (DATA / "roadmap_sections.csv").exists():
        rb_, rh_ = roadmap_page.build(VERSION, DATE)
        (SITE / "roadmap.html").write_text(page(f"단계별 개발계획: 경의선, 동해선, 2단계 — {VERSION}", rb_, "roadmap.html", rh_), encoding="utf-8")
    qa_ = pd.read_csv(DATA / "alignment_alternatives.csv")
    qk1 = qa_[(qa_.axis == "서부") & (qa_.decision == "채택") & qa_.rep.astype(bool)].iloc[0]
    qk2 = qa_[(qa_.axis == "서부") & (qa_.alt == f"K2-S{[0.0, 0.1, 0.3, 1.0].index(float(qk1.lam))}")].iloc[0]
    qb_, qh_ = compare_page.build(VERSION, DATE, qk1, qk2, json.loads((DATA / "model_summary.json").read_text(encoding="utf-8"))["by_axis"]["서부"],
                                  json.loads((DATA / "timetable_summary.json").read_text(encoding="utf-8"))["서부"], pd.read_csv(DATA / "lot_register.csv"))
    (SITE / "compare2013.html").write_text(page(f"2013년 계획과 비교: 개성–평양–신의주 — {VERSION}", qb_, "compare2013.html", qh_), encoding="utf-8")
    fb_, fh_ = facilities_page.build(VERSION, DATE)
    cb_, ch_ = composition_page.build(VERSION, DATE)
    (SITE / "composition.html").write_text(page(f"철로 구성: 고속철도·일반철도·고속도로 — {VERSION}", cb_, "composition.html", ch_), encoding="utf-8")
    (SITE / "facilities.html").write_text(page(f"변전소·관리소 배치: 경의고속철도·동해선 축 — {VERSION}", fb_, "facilities.html", fh_), encoding="utf-8")
    lots_page.write_downloads(SITE / "downloads" / "lots")
    for fname, title, lb, lh in lots_page.build_all(VERSION, DATE):
        (SITE / fname).write_text(page(f"{title} — {VERSION}", lb, "lots.html", lh), encoding="utf-8")
    for md, out in (("01_master_plan.md", "plan.html"), ("02_validation_plan.md", "validation.html"),
                    ("03_sources.md", "sources.html")):
        name, htmltext = doc(md, out)
        (SITE / name).write_text(htmltext, encoding="utf-8")
    for f in ("map.html", "map_data.js", "map_basemap.js", "map_terrain.js", "map_terrain.jpg"):
        shutil.copy(GIS / f, SITE / f)
    shutil.copy(GIS / "kmz_viewer.html", SITE / "kmz.html")   # KMZ 뷰어(v0.3.28). v0.3.29부터 원본 KMZ도 올려 처음에 연다
    shutil.copytree(GIS / "vendor", SITE / "vendor")
    for f in GIS.glob("*.svg"):
        shutil.copy(f, SITE / "assets" / f.name)
    shutil.copytree(GIS / "lot_maps", SITE / "assets" / "lot_maps")
    for f in [ROOT / "docs" / "01_master_plan.pdf", ROOT / "models" / "planning_model.xlsx",
              DATA / "segments.csv", DATA / "package_register.csv", DATA / "river_crossings.csv",
              GIS / "reference_alignments.geojson", GIS / "packages.geojson", GIS / "river_crossings.geojson",
              DATA / "alignment_alternatives.csv", DATA / "alignment_alternatives_legs.csv",
              DATA / "alignment_structures.csv", DATA / "alignment_crossings.csv",
              GIS / "alignment_alternatives.geojson", DATA / "lot_register.csv", DATA / "lot_structures.csv",
              DATA / "lot_crossings.csv", DATA / "tunnel_register.csv", DATA / "facility_register.csv", DATA / "station_register.csv", DATA / "KoreaRailroad_Ver2021.04.kmz", DATA / "roadmap_sections.csv", DATA / "roadmap_phase1.csv", DATA / "roadmap_phase2.csv", DATA / "roadmap_annual.csv", DATA / "corridor_sections.csv", DATA / "timetable_summary.json", DATA / "phase2_lines.csv", DATA / "phase2_tunnels.csv", DATA / "phase2_border.csv", GIS / "phase2_lines.geojson", DATA / "expressway_sections.csv", GIS / "expressway.geojson", DATA / "jangjin_options.csv", GIS / "jangjin_options.geojson", GIS / "facilities.geojson", GIS / "water_corridor.geojson", DATA / "adopted_points_100m.csv", GIS / "lots.geojson"]:
        shutil.copy(f, SITE / "downloads" / f.name)
    (SITE / ".nojekyll").write_text("")
    n = sum(1 for _ in SITE.rglob("*") if _.is_file())
    print(f"site/: {n} files")


if __name__ == "__main__":
    main()
