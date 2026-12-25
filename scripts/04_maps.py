"""지도 산출: 정적 SVG(개요·서부·동부)와 OSM 배경 대화형 HTML 지도.

산출:
  gis/corridor_overview.svg   개요도 (PDF 본문용)
  gis/map_west.svg            서부축 공구·지형·하천 교차 상세도
  gis/map_east.svg            동부축 공구·지형·하천 교차 상세도
  gis/map.html                Leaflet + OpenStreetMap 타일 대화형 지도(데이터 내장)
"""
from __future__ import annotations

import json
import math

import geopandas as gpd
import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from common import CACHE, DATA, GIS, OSM_ATTRIBUTION, SEGMENTS  # noqa: E402

plt.rcParams.update({"font.family": "NanumGothic", "svg.fonttype": "none",
                     "axes.unicode_minus": False})

# 검증된 색상(dataviz validate_palette.js 통과)
AXIS_COLOR = {"서부": "#5b3fd1", "동부": "#008f75"}
TERRAIN_COLOR = {"평지": "#e99a66", "구릉": "#cf5f22", "산지": "#8f3812"}
RIVER_STYLE = {"소하천": ("#84b9f3", 10), "중하천": ("#257de0", 22), "대하천": ("#0e3d7e", 46)}
INK, INK2, GRID = "#191919", "#637080", "#dce2e7"
SEA, LAND_OTHER, LAND = "#f6f8fa", "#eceff2", "#ffffff"
ROAD = "#a8afb5"
BORDER = "#8a6c45"
HALO = [pe.withStroke(linewidth=2.6, foreground="white")]

CITIES = {  # 표시용 라벨 위치 보정(dx, dy, ha)
    "서울": (0.06, -0.06, "left"), "개성": (-0.06, 0.04, "right"), "평양": (-0.07, 0.0, "right"),
    "신의주": (-0.05, 0.06, "right"), "속초": (0.06, -0.02, "left"), "원산": (-0.07, 0.0, "right"),
    "함흥": (-0.07, 0.03, "right"), "청진": (0.07, -0.05, "left"), "라선(라진)": (0.07, 0.0, "left"),
}


NE_URL = "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip"


def load():
    z = CACHE / "ne_10m_admin_0_countries.zip"
    if not z.exists():
        import requests
        from common import USER_AGENT
        r = requests.get(NE_URL, timeout=300, headers={"User-Agent": USER_AGENT})
        r.raise_for_status()
        z.write_bytes(r.content)
    ne = gpd.read_file(f"zip://{z}")
    ref = gpd.read_file(GIS / "reference_alignments.geojson")
    pk = gpd.read_file(GIS / "packages.geojson")
    rx = gpd.read_file(GIS / "river_crossings.geojson")
    bd = gpd.read_file(GIS / "border_kp.geojson")
    return ne, ref, pk, rx, bd


def city_points(ref):
    rail = ref[ref["mode"] == "rail"].set_index("seg_id")
    pts = {}
    for seg_id, axis, segname, *_ , a, b in SEGMENTS:
        g = rail.loc[seg_id].geometry
        c0, c1 = g.coords[0], g.coords[-1]
        pts.setdefault(a, c0)
        pts["라선(라진)" if b == "라선" else b] = c1
    return pts


def base(ax, ne, bd, extent):
    x0, x1, y0, y1 = extent
    ax.set_facecolor(SEA)
    clip = gpd.clip(ne, (x0 - 0.2, y0 - 0.2, x1 + 0.2, y1 + 0.2))
    clip = clip.assign(geometry=clip.geometry.simplify(0.003))
    other = clip[~clip.ADM0_A3.isin(["KOR", "PRK"])]
    kor = clip[clip.ADM0_A3.isin(["KOR", "PRK"])]
    other.plot(ax=ax, color=LAND_OTHER, edgecolor="#c3cad1", linewidth=0.5, zorder=1)
    kor.plot(ax=ax, color=LAND, edgecolor="#b5bec7", linewidth=0.6, zorder=1)
    bd.plot(ax=ax, color=BORDER, linewidth=1.0, linestyle=(0, (4, 2)), zorder=3)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect(1 / math.cos(math.radians((y0 + y1) / 2)))
    for lon in range(math.ceil(x0), math.floor(x1) + 1):
        ax.axvline(lon, color=GRID, lw=0.5, ls=(0, (2, 3)), zorder=0.5)
    for lat in range(math.ceil(y0), math.floor(y1) + 1):
        ax.axhline(lat, color=GRID, lw=0.5, ls=(0, (2, 3)), zorder=0.5)
    ax.set_xticks(range(math.ceil(x0), math.floor(x1) + 1))
    ax.set_yticks(range(math.ceil(y0), math.floor(y1) + 1))
    ax.set_xticklabels([f"{v}°E" for v in ax.get_xticks()], fontsize=7, color=INK2)
    ax.set_yticklabels([f"{v}°N" for v in ax.get_yticks()], fontsize=7, color=INK2)
    ax.tick_params(length=0)
    ax.set_xlabel('')
    ax.set_ylabel('')
    for s in ax.spines.values():
        s.set_color(GRID)


def scalebar(ax, extent, km=100, pos=None):
    """pos=(fx, fy): 막대 왼쪽 끝의 축 내 상대 위치. 기본은 우하단."""
    x0, x1, y0, y1 = extent
    fy = pos[1] if pos else 0.05
    lat = y0 + (y1 - y0) * fy
    dlon = km / (111.32 * math.cos(math.radians(lat)))
    xs = x0 + (x1 - x0) * pos[0] if pos else x1 - (x1 - x0) * 0.05 - dlon
    ax.plot([xs, xs + dlon], [lat, lat], color=INK, lw=2, solid_capstyle="butt", zorder=9)
    ax.text(xs + dlon / 2, lat + (y1 - y0) * 0.012, f"{km} km", ha="center", va="bottom",
            fontsize=7, color=INK, path_effects=HALO, zorder=9)


def cities(ax, pts, extent):
    x0, x1, y0, y1 = extent
    for n, (x, y) in pts.items():
        if not (x0 < x < x1 and y0 < y < y1):
            continue
        dx, dy, ha = CITIES.get(n, (0.06, 0, "left"))
        ax.scatter([x], [y], s=22, color=INK, edgecolor="white", linewidth=1.0, zorder=8)
        ax.text(x + dx, y + dy, n, fontsize=8.5, color=INK, ha=ha, va="center",
                path_effects=HALO, zorder=9, fontweight="bold")


def footer(fig, extra=""):
    fig.text(0.01, 0.006,
             f"참조선: {OSM_ATTRIBUTION} · 하천: HydroRIVERS v1.0 · DEM: Copernicus GLO-90 · 배경: Natural Earth.\n"
             f"기존 선로·도로를 따른 참조선이며 신규 시공선형·공구 경계가 아님.{extra}",
             fontsize=5.6, color=INK2, ha="left", va="bottom")


def overview(ne, ref, pk, rx, bd, pts):
    ext = (124.0, 131.0, 37.3, 42.9)
    fig, ax = plt.subplots(figsize=(7.2, 7.0))
    base(ax, ne, bd, ext)
    ref[ref["mode"] == "road"].plot(ax=ax, color=ROAD, linewidth=0.9, zorder=4)
    for axis, col in AXIS_COLOR.items():
        ref[(ref["mode"] == "rail") & (ref.axis == axis)].plot(ax=ax, color=col, linewidth=2.4, zorder=5)
    # 공구 경계점
    bpts = [g.coords[0] for g in pk.geometry] + [pk.geometry.iloc[-1].coords[-1]]
    ax.scatter([p[0] for p in bpts], [p[1] for p in bpts], s=9, color="white",
               edgecolor=INK, linewidth=0.6, zorder=6)
    big = rx[(rx["mode"] == "rail") & (rx.size_class == "대하천")]
    c, s = RIVER_STYLE["대하천"]
    ax.scatter(big.geometry.x, big.geometry.y, s=s, color=c, edgecolor="white", linewidth=1.0,
               marker="v", zorder=7)
    seen, placed = set(), []
    for _, r in big.iterrows():
        nm = (r.river_name or "").split("/")[0]
        if nm and nm not in seen:
            seen.add(nm)
            tx, ty = r.geometry.x + 0.07, r.geometry.y - 0.05
            while any(abs(tx - px) < 0.45 and abs(ty - py) < 0.1 for px, py in placed):
                ty -= 0.11
            placed.append((tx, ty))
            ax.text(tx, ty, nm, fontsize=6.5, color="#0e3d7e", path_effects=HALO, zorder=8)
    cities(ax, pts, ext)
    # 축 라벨(직접 표기)
    ax.text(124.55, 39.3, "서부축\n서울–신의주", color=AXIS_COLOR["서부"], fontsize=9, fontweight="bold",
            path_effects=HALO, zorder=9)
    ax.text(128.65, 40.6, "동부축\n속초–라선", color=AXIS_COLOR["동부"], fontsize=9, fontweight="bold",
            path_effects=HALO, zorder=9)
    ax.annotate("블라디보스토크\n(별도 사업)", xy=(130.75, 42.55), xytext=(129.75, 42.7),
                fontsize=6.5, color=INK2, arrowprops=dict(arrowstyle="->", color=INK2, lw=0.7),
                path_effects=HALO, zorder=9)
    ax.text(127.15, 37.95, "군사분계선 부근\n(OSM 남북 경계)", fontsize=6, color=BORDER, path_effects=HALO, zorder=9)
    scalebar(ax, ext)
    ax.set_xlabel("")
    ax.set_ylabel("")
    leg = [
        Line2D([], [], color=AXIS_COLOR["서부"], lw=2.4, label="서부축 철도 참조선"),
        Line2D([], [], color=AXIS_COLOR["동부"], lw=2.4, label="동부축 철도 참조선"),
        Line2D([], [], color=ROAD, lw=0.9, label="도로 참조선"),
        Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor=INK, ms=4, label="개념 공구 경계(등분)"),
        Line2D([], [], marker="v", ls="", color=RIVER_STYLE["대하천"][0], ms=6, label="대하천 교차(유역 ≥1,000 km²)"),
        Line2D([], [], color=BORDER, lw=1.0, ls=(0, (4, 2)), label="남북 경계"),
    ]
    ax.legend(handles=leg, loc="lower right", bbox_to_anchor=(0.995, 0.09), fontsize=7, frameon=True,
              facecolor="white", edgecolor=GRID, framealpha=0.95)
    footer(fig)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(GIS / "corridor_overview.svg")
    plt.close(fig)


def detail(ne, ref, pk, rx, bd, pts, axis, panels, fname, figsize, label_side):
    """panels: [(extent, 제목, 라벨 대상 구간 접두어, 축척 위치)] — 1~2개 패널."""
    fig, axs = plt.subplots(1, len(panels), figsize=figsize, squeeze=False)
    sub = pk[pk.axis == axis]
    xs = rx[(rx["mode"] == "rail") & rx.seg_id.str.startswith("SEG-" + ("W" if axis == "서부" else "E"))]
    for ax, (ext, title, prefixes, sb_pos) in zip(axs[0], panels):
        base(ax, ne, bd, ext)
        ref[ref["mode"] == "road"].plot(ax=ax, color=ROAD, linewidth=0.9, zorder=4)
        for cls, col in TERRAIN_COLOR.items():
            q = sub[sub.terrain_class == cls]
            if len(q):
                q.plot(ax=ax, color=col, linewidth=4.6, zorder=5, capstyle="butt")
        # 공구 경계점(흰 원)으로 인접 공구 사이 간격 표시
        bpts = [g.coords[0] for g in sub.geometry] + [sub.geometry.iloc[-1].coords[-1]]
        ax.scatter([p[0] for p in bpts], [p[1] for p in bpts], s=16, color="white", edgecolor=INK,
                   linewidth=0.6, zorder=6)
        for cls in ("소하천", "중하천", "대하천"):
            c, sz = RIVER_STYLE[cls]
            q = xs[xs.size_class == cls]
            ax.scatter(q.geometry.x, q.geometry.y, s=sz, color=c, edgecolor="white", linewidth=0.8, zorder=7)
        # 공구 ID 라벨: 중간점에서 법선 방향으로 이격, 겹치면 더 멀리
        x0, x1, y0, y1 = ext
        placed = [(x + CITIES.get(n, (0.06, 0, "left"))[0] + (0.12 if CITIES.get(n, (0, 0, "left"))[2] == "left" else -0.12),
                   y + CITIES.get(n, (0.06, 0, "left"))[1]) for n, (x, y) in pts.items()]
        for _, r in sub.iterrows():
            g = r.geometry
            m = g.interpolate(0.5, normalized=True)
            if not r.package_id.startswith(prefixes) or not (x0 < m.x < x1 and y0 < m.y < y1):
                continue
            a = g.interpolate(0.4, normalized=True)
            b = g.interpolate(0.6, normalized=True)
            dx, dy = b.x - a.x, b.y - a.y
            n = math.hypot(dx, dy) or 1
            nx_, ny_ = -dy / n, dx / n
            side = label_side(r)
            off = 0.10
            tx, ty = m.x + nx_ * off * side, m.y + ny_ * off * side
            while any(abs(tx - px) < 0.24 and abs(ty - py) < 0.07 for px, py in placed) and off < 0.6:
                off += 0.06
                tx, ty = m.x + nx_ * off * side, m.y + ny_ * off * side
            placed.append((tx, ty))
            if off > 0.11:  # 밀려난 라벨은 지시선
                ax.plot([m.x, tx - nx_ * 0.05 * side], [m.y, ty - ny_ * 0.03 * side], color=INK2, lw=0.4, zorder=8)
            ax.text(tx, ty, r.package_id, fontsize=6.4, color=INK, ha="center", va="center",
                    path_effects=HALO, zorder=9)
        cities(ax, pts, ext)
        scalebar(ax, ext, km=50, pos=sb_pos)
        ax.set_title(title, fontsize=9, color=INK, loc="left")
        ax.set_xlabel("")
        ax.set_ylabel("")
    leg = [Line2D([], [], color=c, lw=4.6, label=f"공구 지형: {k}") for k, c in TERRAIN_COLOR.items()]
    leg += [Line2D([], [], marker="o", ls="", color=RIVER_STYLE[k][0], markeredgecolor="white",
                   ms=max(math.sqrt(RIVER_STYLE[k][1]) * 0.9, 3.5), label=lab)
            for k, lab in (("대하천", "하천 교차 대(유역 ≥1,000 km²)"), ("중하천", "하천 교차 중(100–1,000 km²)"),
                           ("소하천", "하천 교차 소(10–100 km²)"))]
    leg += [Line2D([], [], marker="o", ls="", markerfacecolor="white", markeredgecolor=INK, ms=4, label="공구 경계(등분)"),
            Line2D([], [], color=ROAD, lw=0.9, label="도로 참조선"),
            Line2D([], [], color=BORDER, lw=1.0, ls=(0, (4, 2)), label="남북 경계")]
    fig.legend(handles=leg, loc="lower center", bbox_to_anchor=(0.5, 0.045), ncol=3, fontsize=6.8,
               frameon=False)
    footer(fig, " 지형: 참조선 ±1 km, 1 km 구간 기복(평지 <30 m, 구릉 30–100 m, 산지 ≥100 m).")
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    fig.savefig(GIS / fname)
    plt.close(fig)


# ---------------------------------------------------------------- HTML
HTML = r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>국가 기간망 개념 회랑 지도 v0.2</title>
<link rel="stylesheet" href="vendor/leaflet/leaflet.css">
<script src="vendor/leaflet/leaflet.js"></script>
<script src="map_basemap.js"></script>
<script src="map_data.js"></script>
<style>
  :root{--ink:#191919;--ink2:#637080;--line:#dce2e7;--head:#142f43}
  body{margin:0;font-family:"NanumGothic","Apple SD Gothic Neo",sans-serif;color:var(--ink)}
  header{padding:10px 16px;background:var(--head);color:#fff}
  header h1{font-size:17px;margin:0}
  header p{margin:4px 0 0;font-size:12px;opacity:.85}
  #map{height:68vh;border-bottom:1px solid var(--line);background:#dbe7f0}
  .city{font-size:12px;font-weight:700;color:#191919;text-shadow:0 0 3px #fff,0 0 3px #fff;white-space:nowrap}
  .town{font-size:10.5px;color:#4a5560;text-shadow:0 0 3px #fff,0 0 3px #fff;white-space:nowrap}
  .notice{background:#fff8e6;border:1px solid #f2c46b;padding:6px 10px;border-radius:6px;font-size:12px;max-width:320px}
  .legend{background:#fff;padding:8px 10px;border-radius:6px;font-size:12px;line-height:1.6;box-shadow:0 1px 4px rgba(0,0,0,.2)}
  .sw{display:inline-block;width:18px;height:4px;vertical-align:middle;margin-right:6px}
  .dot{display:inline-block;border-radius:50%;vertical-align:middle;margin-right:6px;border:1px solid #fff}
  .wrap{padding:10px 16px}
  table{border-collapse:collapse;font-size:12px;width:100%}
  th,td{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left}
  th{background:#f6f8fa;position:sticky;top:0}
  td.n{text-align:right}
  tr:hover{background:#f2f6fa;cursor:pointer}
  .note{font-size:11px;color:var(--ink2)}
  .filters{display:flex;gap:12px;align-items:center;margin:6px 0 8px;font-size:12px}
</style></head><body>
<header><h1>북한 지역 국가 기간망 — 개념 회랑 지도 (v0.2)</h1>
<p>기존 OSM 선로·도로를 따른 참조선과 61개 개념 공구(균등 등분). 신규 시공선형·공구 경계·교량 수량이 아닙니다.</p></header>
<div id="map"></div>
<div class="wrap">
  <div class="filters">
    <label>축 <select id="fAxis"><option value="">전체</option><option>서부</option><option>동부</option></select></label>
    <label>지형 <select id="fTer"><option value="">전체</option><option>평지</option><option>구릉</option><option>산지</option></select></label>
    <label>위치 <select id="fLoc"><option value="">전체</option><option>남측</option><option>경계 통과</option><option>북측</option></select></label>
    <span class="note" id="cnt"></span>
  </div>
  <div style="max-height:40vh;overflow:auto">
  <table id="tbl"><thead><tr><th>공구</th><th>v0.1 ID</th><th>구간</th><th class="n">시점(km)</th><th class="n">종점(km)</th>
  <th>위치</th><th>지형</th><th class="n">기복 중앙값(m)</th><th class="n">하천 대/중/소</th><th>주요 하천</th></tr></thead><tbody></tbody></table>
  </div>
  <p class="note">참조선: © OpenStreetMap contributors (ODbL 1.0) · 하천 교차: HydroRIVERS v1.0(유역 10 km² 이상) · 지형: Copernicus GLO-90 ·
  지형 구분은 참조선 ±1 km, 1 km 구간 기복 기준(평지 &lt;30 m, 구릉 30–100 m, 산지 ≥100 m) 선별값.</p>
</div>
<script>
const {REF,PK,RX,BD,CITIES}=window.MAPDATA, B=window.BASEMAP;
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const AXIS={"서부":"#5b3fd1","동부":"#008f75"}, TER={"평지":"#e99a66","구릉":"#cf5f22","산지":"#8f3812"};
const RIV={"소하천":["#84b9f3",3],"중하천":["#257de0",5],"대하천":["#0e3d7e",8]};
const map=L.map('map',{preferCanvas:false}).setView([39.6,127.4],7);
map.createPane('basemap').style.zIndex=250;   // 오프라인 기본도는 주제도 아래
const baseR=L.canvas({pane:'basemap'});
// 배경 1: 오프라인 기본도(내려받은 OSM 데이터 + Natural Earth + HydroRIVERS) — 인터넷·타일 서버 불필요
const ATTR_OFF='기본도: &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors (ODbL) · Natural Earth · HydroRIVERS';
const bo={interactive:false,pane:'basemap',renderer:baseR};
const offline=L.layerGroup([
  L.geoJSON(B.land,{...bo,style:f=>({color:'#b5bec7',weight:.8,fillColor:f.properties.k?'#fbfaf7':'#eceff2',fillOpacity:1})}),
  L.geoJSON(B.river,{...bo,style:f=>({color:'#8dbbe3',weight:f.properties.w})}),
  L.geoJSON(B.road,{...bo,style:f=>({color:f.properties.c==='m'?'#e2a463':'#d8c7a6',weight:f.properties.c==='m'?1.8:1})}),
  L.geoJSON(B.rail,{...bo,style:{color:'#8d96a0',weight:1,dashArray:'4 3'}}),
]);
const mk=p=>L.marker([p[2],p[1]],{interactive:false,keyboard:false,
  icon:L.divIcon({className:p[3]?'city':'town',html:esc(p[0]),iconSize:null,iconAnchor:[-4,8]})});
const placeLayer=L.layerGroup(B.places.filter(p=>p[3]).map(mk));      // 시(city)
const townLayer=L.layerGroup(B.places.filter(p=>!p[3]).map(mk));      // 읍(town): 확대 시
function syncTowns(){const on=map.hasLayer(placeLayer)&&map.getZoom()>=9;
  if(on&&!map.hasLayer(townLayer))townLayer.addTo(map); if(!on&&map.hasLayer(townLayer))map.removeLayer(townLayer);}
offline.attribution=ATTR_OFF; offline.getAttribution=()=>ATTR_OFF;
// 배경 2: OSM 타일 — 웹(https)으로 배포했을 때만 사용 가능. file:// 로 열면 OSM 서버가 403을 돌려준다.
const osm=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,referrerPolicy:'strict-origin-when-cross-origin',
  attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'});
const online=location.protocol.startsWith('http');
(online?osm:offline).addTo(map);
function showNotice(t){const n=L.control({position:'topright'});n.onAdd=()=>{const d=L.DomUtil.create('div','notice');d.innerHTML=t;return d};n.addTo(map);setTimeout(()=>n.remove(),9000)}
let tileErr=0;
osm.on('tileerror',()=>{if(++tileErr===3&&map.hasLayer(osm)){map.removeLayer(osm);offline.addTo(map);
  showNotice('OSM 타일을 불러오지 못해(예: 403) 오프라인 기본도로 바꿨습니다.')}});
map.on('zoomend overlayadd overlayremove',syncTowns);
const road=L.geoJSON(REF,{filter:f=>f.properties.mode==='road',style:{color:'#6b7480',weight:2,dashArray:'4 3',opacity:.8},
  onEachFeature:(f,l)=>l.bindTooltip(`도로 참조선 · ${esc(f.properties.segment)} ${f.properties.length_km} km`,{sticky:true})});
const rail=L.geoJSON(REF,{filter:f=>f.properties.mode==='rail',style:f=>({color:AXIS[f.properties.axis],weight:2.2,opacity:1}),
  onEachFeature:(f,l)=>l.bindTooltip(`철도 참조선 · ${esc(f.properties.segment)} ${f.properties.length_km} km (남측 ${f.properties.south_km} km)<br>${esc(f.properties.composition)}`,{sticky:true})});
const pkIdx={};
const pk=L.geoJSON(PK,{style:f=>({color:TER[f.properties.terrain_class]||'#999',weight:7,opacity:.85,lineCap:'butt'}),
  onEachFeature:(f,l)=>{const p=f.properties;pkIdx[p.package_id]=l;
    l.bindPopup(`<b>${p.package_id}</b> (v0.1 ${p.legacy_id}) · ${esc(p.segment)}<br>참조선 ${p.ch_start_km}–${p.ch_end_km} km (${p.ref_length_km} km)<br>
    위치: ${esc(p.location)} · 지형: ${esc(p.terrain_class)} (기복 중앙값 ${p.relief_median_m} m, 평균표고 ${p.elev_mean_m} m)<br>
    하천 교차 후보 대/중/소: ${p.x_large}/${p.x_medium}/${p.x_small}${p.major_rivers?'<br>주요 하천: '+esc(p.major_rivers):''}<br>
    <span style="color:#637080">균등 등분 개념 공구 — 실제 경계 아님</span>`);
    l.bindTooltip(p.package_id,{sticky:true});}});
const rx=L.geoJSON(RX,{filter:f=>f.properties.mode==='rail',pointToLayer:(f,ll)=>{const [c,r]=RIV[f.properties.size_class];
  return L.circleMarker(ll,{radius:r,color:'#fff',weight:1,fillColor:c,fillOpacity:.95});},
  onEachFeature:(f,l)=>{const p=f.properties;l.bindPopup(`<b>${esc(p.river_name)||'(무명 하천)'}</b> · ${p.size_class}<br>
    상류 유역 ${p.upland_km2} km² · Strahler ${p.strahler} · 평균유량 ${p.dis_avg_cms} m³/s<br>${p.package_id} · 참조선 ${p.chainage_km} km<br>
    <span style="color:#637080">교차 후보(선별) — 교량·암거 수량 아님</span>`)}});
const bd=L.geoJSON(BD,{style:{color:'#8a6c45',weight:2,dashArray:'6 4'}});
const ct=L.layerGroup(CITIES.map(c=>L.circleMarker([c[2],c[1]],{radius:5,color:'#fff',weight:1.5,fillColor:'#191919',fillOpacity:1})
  .bindTooltip(c[0],{permanent:true,direction:'right',className:''})));
[placeLayer,road,pk,rail,rx,bd,ct].forEach(l=>l.addTo(map));
L.control.layers({'오프라인 기본도(OSM 데이터)':offline,'OSM 타일(웹 배포 시)':osm},{'지명':placeLayer,'개념 공구(지형별)':pk,'철도 참조선':rail,'도로 참조선':road,'하천 교차 후보':rx,'남북 경계':bd,'도시':ct},{collapsed:false}).addTo(map);
const lg=L.control({position:'bottomleft'});lg.onAdd=()=>{const d=L.DomUtil.create('div','legend');d.innerHTML=
  Object.entries(AXIS).map(([k,c])=>`<span class="sw" style="background:${c}"></span>${k}축 철도 참조선`).join('<br>')+
  '<br><span class="sw" style="background:#6b7480"></span>도로 참조선<br>'+
  Object.entries(TER).map(([k,c])=>`<span class="sw" style="background:${c};height:7px"></span>공구 지형: ${k}`).join('<br>')+'<br>'+
  [['대하천','≥1,000 km²'],['중하천','100–1,000 km²'],['소하천','10–100 km²']].map(([k,t])=>{const [c,r]=RIV[k];
   return `<span class="dot" style="background:${c};width:${r*2}px;height:${r*2}px"></span>${k} 교차(${t})`}).join('<br>');return d};lg.addTo(map);
// 축소 시 하천 점이 선형을 덮지 않도록: 줌 8 미만에서는 소하천 숨김, 나머지 축소
function styleRx(){const z=map.getZoom();rx.eachLayer(l=>{const k=l.feature.properties.size_class,[c,r]=RIV[k],hide=k==='소하천'&&z<8;
  l.setStyle({opacity:hide?0:1,fillOpacity:hide?0:.95});l.setRadius(hide?0:(z<8?Math.max(2.5,r*.6):r));});}
map.on('zoomend',styleRx);
map.fitBounds(rail.getBounds(),{padding:[20,20],animate:false});styleRx();
// 표
const rows=PK.features.map(f=>f.properties);
function render(){const a=fAxis.value,t=fTer.value,lc=fLoc.value;const tb=document.querySelector('#tbl tbody');tb.innerHTML='';let n=0;
  rows.filter(p=>(!a||p.axis===a)&&(!t||p.terrain_class===t)&&(!lc||p.location===lc)).forEach(p=>{n++;const tr=document.createElement('tr');
  tr.innerHTML=`<td>${p.package_id}</td><td>${p.legacy_id}</td><td>${esc(p.segment)}</td><td class="n">${p.ch_start_km}</td><td class="n">${p.ch_end_km}</td>
  <td>${esc(p.location)}</td><td>${esc(p.terrain_class)}</td><td class="n">${p.relief_median_m}</td><td class="n">${p.x_large}/${p.x_medium}/${p.x_small}</td><td>${esc(p.major_rivers)}</td>`;
  tr.onclick=()=>{const l=pkIdx[p.package_id];map.fitBounds(l.getBounds(),{padding:[60,60]});l.openPopup();};tb.appendChild(tr);});
  cnt.textContent=`${n}개 공구`;}
[fAxis,fTer,fLoc].forEach(s=>s.onchange=render);render();
</script></body></html>"""


def _rnd(o, nd=4):
    if isinstance(o, float):
        return round(o, nd)
    if isinstance(o, list):
        return [_rnd(x, nd) for x in o]
    if isinstance(o, dict):
        return {k: _rnd(v, nd) for k, v in o.items()}
    return o


def basemap(ne):
    """오프라인 기본도: 이미 내려받은 OSM 데이터·Natural Earth·HydroRIVERS로 구성(타일 서버 불필요)."""
    import gzip
    from shapely.geometry import LineString
    from shapely.ops import linemerge, unary_union

    box = (121.5, 35.0, 134.0, 45.0)
    land = gpd.clip(ne, box)
    land = gpd.GeoDataFrame({"k": land.ADM0_A3.isin(["KOR", "PRK"]).astype(int)},
                            geometry=land.geometry.simplify(0.004), crs=ne.crs)

    def osm(name):
        with gzip.open(CACHE / f"osm_{name}.json.gz", "rt", encoding="utf-8") as f:
            return json.load(f)["elements"]

    def lines(ways, keep, key):
        groups = {}
        for w in ways:
            t = w.get("tags", {})
            k = keep(t)
            if k and w.get("geometry") and len(w["geometry"]) > 1:
                groups.setdefault(k, []).append(LineString([(p["lon"], p["lat"]) for p in w["geometry"]]))
        rows = []
        for k, ls in groups.items():
            merged = linemerge(unary_union(ls)).simplify(0.0012)
            rows.append({key: k, "geometry": merged})
        return gpd.GeoDataFrame(rows, crs="EPSG:4326")

    road = lines(osm("road"), lambda t: {"motorway": "m", "trunk": "t", "primary": "p"}.get(t.get("highway")), "c")
    rail = lines(osm("rail"), lambda t: "r" if t.get("railway") == "rail" and not t.get("service")
                 and t.get("usage") != "military" else None, "c")
    hy = gpd.read_file(CACHE / "hydrorivers_korea.gpkg")
    hy = hy[hy.UPLAND_SKM >= 300].copy()
    hy["w"] = pd.cut(hy.UPLAND_SKM, [0, 2000, 10000, 1e9], labels=[1.0, 1.8, 2.8]).astype(float)
    hy = gpd.GeoDataFrame({"w": hy.w}, geometry=hy.geometry.simplify(0.002), crs=hy.crs)
    from shapely.geometry import Point
    korea = ne[ne.ADM0_A3.isin(["KOR", "PRK"])].union_all().buffer(0.02)
    places = []
    for e in osm("places"):
        t = e["tags"]
        nm = t.get("name:ko") or t.get("name")
        if nm and korea.contains(Point(e["lon"], e["lat"])):
            places.append([nm, round(e["lon"], 4), round(e["lat"], 4), 1 if t.get("place") == "city" else 0])
    data = {
        "land": json.loads(land.to_json(drop_id=True)),
        "road": json.loads(road.to_json(drop_id=True)),
        "rail": json.loads(rail.to_json(drop_id=True)),
        "river": json.loads(hy.to_json(drop_id=True)),
        "places": places,
    }
    return _rnd(data)


def html(ne, ref, pk, rx, bd, pts):
    def gj(gdf, cols):
        return json.loads(gdf[cols + ["geometry"]].to_json(drop_id=True))
    ref_j = gj(ref, ["seg_id", "segment", "axis", "mode", "length_km", "south_km", "composition"])
    pk_cols = ["package_id", "legacy_id", "seg_id", "axis", "segment", "ch_start_km", "ch_end_km",
               "ref_length_km", "location", "terrain_class", "relief_median_m", "elev_mean_m",
               "x_large", "x_medium", "x_small", "major_rivers"]
    data = dict(REF=ref_j, PK=gj(pk, pk_cols),
                RX=gj(rx[rx["mode"] == "rail"], ["seg_id", "mode", "chainage_km", "river_name", "upland_km2",
                                                 "strahler", "dis_avg_cms", "size_class", "package_id"]),
                BD=json.loads(bd[["geometry"]].to_json(drop_id=True)),
                CITIES=[[n, round(x, 4), round(y, 4)] for n, (x, y) in pts.items()])
    (GIS / "map_data.js").write_text(
        "window.MAPDATA=" + json.dumps(_rnd(data, 5), ensure_ascii=False) + ";\n", encoding="utf-8")
    (GIS / "map_basemap.js").write_text(
        "window.BASEMAP=" + json.dumps(basemap(ne), ensure_ascii=False) + ";\n", encoding="utf-8")
    (GIS / "map.html").write_text(HTML, encoding="utf-8")


def main():
    ne, ref, pk, rx, bd = load()
    pts = city_points(ref)
    overview(ne, ref, pk, rx, bd, pts)
    # 라벨은 해안 쪽(바다)으로: 서부는 서쪽(+1/-1은 진행방향 기준 좌/우)
    detail(ne, ref, pk, rx, bd, pts, "서부", [((124.15, 127.25, 37.4, 40.3), "서부축 서울–신의주 (W1~W3)", ("W",), (0.05, 0.05))],
           "map_west.svg", (7.0, 7.4), label_side=lambda r: -1)
    detail(ne, ref, pk, rx, bd, pts, "동부",
           [((127.05, 128.85, 38.1, 40.05), "속초–원산–함흥 (E1~E2)", ("E1", "E2"), (0.62, 0.55)),
            ((128.45, 130.55, 39.85, 42.4), "함흥–청진–라선 (E3~E4)", ("E3", "E4"), (0.55, 0.04))],
           "map_east.svg", (7.2, 6.4), label_side=lambda r: 1)
    html(ne, ref, pk, rx, bd, pts)
    print("maps written")


if __name__ == "__main__":
    main()
