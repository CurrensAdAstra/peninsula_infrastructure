"""지도 산출: 정적 SVG(개요·서부·동부)와 OSM 배경 대화형 HTML 지도.

산출:
  gis/corridor_overview.svg   개요도 (PDF 본문용)
  gis/map_west.svg            서부축 공구·지형·하천 교차 상세도
  gis/map_east.svg            동부축 공구·지형·하천 교차 상세도
  gis/map.html                Leaflet + OpenStreetMap 타일 대화형 지도(데이터 내장)
  gis/alternatives_*.svg      선형 대안 비교도, 직선화 정도와 공사비
  gis/line_west.svg, line_east.svg  채택 경로 상세도(음영기복, 터널·교량 후보, 대하천, 거리표)
"""
from __future__ import annotations

import json
import math

import numpy as np

import geopandas as gpd
import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from common import CACHE, DATA, GIS, METRIC_CRS as METRIC, OSM_ATTRIBUTION, SEGMENTS  # noqa: E402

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



# ---------------------------------------------------------------- 선형 대안(03b 산출)
ALT_S = "#f47230"   # 직선화(경유 자유) — validate_palette.js 통과(대비 2.9:1 → 범례·직접 라벨 병기)
WP_LABEL = {  # 경유역 라벨 위치(dx, dy, ha)
    "광명": (0.05, -0.03, "left"), "서울": (0.06, 0.0, "left"), "행신": (-0.05, 0.02, "right"),
    "문산": (0.05, -0.035, "left"), "도라산": (0.05, 0.035, "left"), "개성": (-0.05, 0.05, "right"),
    "해주": (-0.06, -0.03, "right"), "사리원": (0.06, 0.0, "left"), "평양": (0.07, 0.0, "left"),
    "안주": (0.06, 0.02, "left"), "신안주": (0.06, 0.03, "left"), "정주": (-0.05, -0.06, "right"),
    "신의주": (0.05, 0.05, "left"),
    "제진": (0.06, -0.02, "left"), "고성": (0.06, 0.0, "left"), "원산": (-0.07, 0.0, "right"),
    "함흥": (-0.07, 0.03, "right"), "청진": (0.07, -0.04, "left"), "라선": (0.07, -0.04, "left"),
    "국경": (-0.05, 0.07, "right"),
}
WP_NAME = {"국경": "두만강 국경(→ 하산)", "사리원": "사리원(신사리원)", "평양": "평양(신평양)", "고성": "고성(북)",
           "제진": "제진(고성)", "라선": "라선(라진)", "해주": "해주(미경유)", "함흥": "함흥(미경유)"}


def load_alts():
    f = GIS / "alignment_alternatives.geojson"
    if not f.exists():
        return None, None, None
    g = gpd.read_file(f)
    wp = g[g.get("kind").eq("waypoint")] if "kind" in g else g.iloc[0:0]
    ln = g[~g.index.isin(wp.index)].copy()
    tab = pd.read_csv(DATA / "alignment_alternatives.csv")
    return ln, wp, tab


def alt_maps(ne, bd):
    ln, wp, tab = load_alts()
    if ln is None:
        return
    rep = ln[ln.rep.astype(bool) | ln.alt.eq("S0-자유")]   # 대표안 + 직선화 한계(λ=0)
    rep = rep[rep.decision.fillna("") != "제외"]           # 경로 결정에서 제외된 경로안(K2 해주 경유)은 그리지 않음
    T = tab.set_index(["axis", "alt"])
    specs = [
        ("서부", (124.1, 127.35, 37.3, 40.3), "alternatives_west.svg", (7.0, 7.6),
         ["광명", "서울", "행신", "문산", "도라산", "개성", "해주", "사리원", "평양", "신안주", "정주", "신의주"],
         [("중국", 124.55, 40.25), ("서해", 124.5, 38.3)]),
        ("동부", (126.95, 131.0, 38.3, 42.75), "alternatives_east.svg", (6.8, 8.0),
         ["제진", "고성", "원산", "함흥", "청진", "라선", "국경"],
         [("러시아", 130.75, 42.62), ("중국", 129.6, 42.65), ("동해", 129.6, 39.6)]),
    ]
    for axis, ext, fname, figsize, names, geo_labels in specs:
        fig, ax = plt.subplots(figsize=figsize)
        base(ax, ne, bd, ext)
        sub = rep[rep.axis == axis]
        col = AXIS_COLOR[axis]
        handles = []

        def km(alt):
            return T.loc[(axis, alt), "length_km"]

        b = sub[sub.alt == "B"]
        b.plot(ax=ax, color=ROAD, linewidth=1.5, linestyle=(0, (4, 2)), zorder=4)
        handles.append(Line2D([], [], color=ROAD, lw=1.5, ls=(0, (4, 2)),
                              label=f"{b.name.iloc[0]} 회랑 철도 {km('B'):.0f} km"))
        a = sub[sub.alt == "A"]
        a.plot(ax=ax, color=INK2, linewidth=1.6, zorder=5)
        handles.append(Line2D([], [], color=INK2, lw=1.6, label=f"기존 철도 회랑 {km('A'):.0f} km"))
        sf = sub[sub.alt == "S0-자유"]
        sf.plot(ax=ax, color=ALT_S, linewidth=1.9, linestyle=(0, (5, 2)), zorder=6)
        handles.append(Line2D([], [], color=ALT_S, lw=1.9, ls=(0, (5, 2)),
                              label=f"최대 직선화(지형 무시 λ=0, 경유 자유) {km('S0-자유'):.0f} km"))
        for alt, ls, lw in (("K1", "-", 2.6), ("K3", "-", 2.6)):
            k = sub[sub.alt.str.startswith(alt + "-")]
            if not len(k):
                continue
            kn = k[k.part == "북측"]
            ks = k[k.part != "북측"]
            kn.plot(ax=ax, color=col, linewidth=lw, linestyle=ls, zorder=7)
            ks.plot(ax=ax, color=col, linewidth=1.2, linestyle=(0, (1, 1.5)), zorder=7)
            ka = kn.alt.iloc[0]
            r = T.loc[(axis, ka)]
            sk = f" + 남측 기존선 {r.south_km:.0f}" if pd.notna(r.get("south_km")) else ""
            tag = "채택: " if r.get("decision") == "채택" else ""
            handles.append(Line2D([], [], color=col, lw=lw, ls=ls,
                                  label=f"{tag}{r['name']} {r.length_km:.0f}{sk} km (λ={r.lam:g})"))
        if axis == "서부" or len(sub[sub.alt.str.startswith("K")]):
            handles.append(Line2D([], [], color=col, lw=1.2, ls=(0, (1, 1.5)), label="남측 기존선 구간(경로안)"))
        x0, x1, y0, y1 = ext
        for _, w in wp[wp.name.isin(names)].iterrows():
            x, y = w.geometry.x, w.geometry.y
            if not (x0 < x < x1 and y0 < y < y1):
                continue
            dx, dy, ha = WP_LABEL.get(w["name"], (0.06, 0, "left"))
            ax.scatter([x], [y], s=20, color=INK, edgecolor="white", linewidth=1.0, zorder=8)
            ax.text(x + dx, y + dy, WP_NAME.get(w["name"], w["name"]), fontsize=7.6, color=INK, ha=ha,
                    va="center", path_effects=HALO, zorder=9, fontweight="bold")
        for t, x, y in geo_labels:
            ax.text(x, y, t, fontsize=8, color=INK2, ha="center", va="center", style="italic", zorder=2)
        scalebar(ax, ext, km=50, pos=(0.05, 0.04) if axis == "서부" else (0.62, 0.05))
        ax.set_title(f"{axis}축 선형 대안 — 남북 경계 이북 연장(경로안은 남측 기존선 별도)", fontsize=9, color=INK, loc="left")
        ax.set_xlabel("")
        ax.set_ylabel("")
        handles.append(Line2D([], [], color=BORDER, lw=1.0, ls=(0, (4, 2)), label="남북 경계"))
        fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.04), ncol=2, fontsize=6.8,
                   frameon=False)
        footer(fig, " 대안 선형: Copernicus GLO-90 지형 가중 최소비용 경로를 평활화한 선별용 선형. 시공선형 아님.")
        fig.tight_layout(rect=(0, 0.13, 1, 1))
        fig.savefig(GIS / fname)
        plt.close(fig)


def alt_tradeoff():
    """직선화 정도(λ)에 따른 연장과 노반·궤도 공사비의 상충관계(축별 소형 다중 도표)."""
    _, _, tab = load_alts()
    if tab is None:
        return
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 4.4))
    for ax, axis in zip(axs, ("서부", "동부")):
        t = tab[tab.axis == axis]
        col = AXIS_COLOR[axis]
        ax.grid(color=GRID, lw=0.5)
        ax.set_axisbelow(True)
        for s_ in ax.spines.values():
            s_.set_color(GRID)
        series = [(r"S\d-자유", ALT_S, "o", "-", "직선화(경유 자유)", True),
                  (r"S\d-경유", ALT_S, "o", (0, (3, 2)), "직선화(사리원 경유)" if axis == "서부" else "직선화(원산·함흥 경유)", False),
                  (r"K1-S\d", col, "D", "-", "경의고속(해주 미경유)", True),
                  (r"K3-S\d", col, "D", "-", "동해선 축(AH6, 함흥 미경유)", True)]
        for pat, c, mk, ls, lab, filled in series:
            q = t[t.alt.str.match(pat)].sort_values("lam")
            if not len(q):
                continue
            ax.plot(q.length_km, q.cost_struct_tn, color=c, ls=ls, lw=1.6, zorder=3)
            ax.scatter(q.length_km, q.cost_struct_tn, s=34, marker=mk, color=c if filled else "white",
                       edgecolor=c, linewidth=1.4, zorder=4, label=lab)
            if pat.startswith("S") and filled:
                for _, r in q.iterrows():
                    ax.annotate(f"λ={r.lam:g}", (r.length_km, r.cost_struct_tn), xytext=(4, 5),
                                textcoords="offset points", fontsize=6.3, color=INK2, zorder=6,
                                bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none", alpha=0.85))
        for alt, lab in (("A", "기존 철도 회랑"), ("B", "도로(AH) 회랑")):
            r = t[t.alt == alt].iloc[0]
            ax.scatter([r.length_km], [r.cost_struct_tn], s=34, marker="s", color=INK2 if alt == "A" else ROAD,
                       edgecolor="white", linewidth=0.8, zorder=4)
            ax.annotate(lab, (r.length_km, r.cost_struct_tn), xytext=(0, -11 if alt == "A" else 7),
                        textcoords="offset points", fontsize=6.6, color=INK, ha="right" if axis == "서부" else "center")
        ax.set_title(f"{axis}축", fontsize=9, color=INK, loc="left")
        ax.set_xlabel("남북 경계 이북 연장(km)", fontsize=7.5, color=INK2)
        ax.tick_params(labelsize=7, colors=INK2, length=0)
        ax.legend(fontsize=6.4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
        ax.margins(x=0.08, y=0.1)
    axs[0].set_ylabel("노반·궤도 공사비(조 원, 2019년 가격)", fontsize=7.5, color=INK2)
    fig.text(0.01, 0.01, "노반·궤도 공사비: KDI 예타 세부지침(2021) 복선 일반부 공종 단가(토공 105, 교량 317, 터널 194, 궤도 20.1억 원/km). "
             "전력·신호·역사·용지비 제외.\n터널·교량: DEM 종단 선형계획(여객전용 35‰)에서 깎기 >50 m, 쌓기 >12 m 구간. λ: 지형 가중치(0=지형 무시).",
             fontsize=5.6, color=INK2, va="bottom")
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(GIS / "alternatives_tradeoff.svg")
    plt.close(fig)

# ---------------------------------------------------------------- HTML
HTML = r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>국가 기간망 개념 회랑 지도 v0.3.30</title>
<link rel="stylesheet" href="vendor/leaflet/leaflet.css">
<script src="vendor/leaflet/leaflet.js"></script>
<script src="map_basemap.js"></script>
<script src="map_data.js"></script>
<script src="map_terrain.js"></script>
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
  .stn{font-weight:700;font-size:12.5px;border:1px solid #191919;border-radius:4px;padding:1px 6px;box-shadow:none}
  .stn:before{display:none}
  .legend{background:#fff;padding:8px 10px;border-radius:6px;font-size:12px;line-height:1.6;box-shadow:0 1px 4px rgba(0,0,0,.2)}
  .sw{display:inline-block;width:18px;height:4px;vertical-align:middle;margin-right:6px}
  .dot{display:inline-block;border-radius:50%;vertical-align:middle;margin-right:6px;border:1px solid #fff}
  .wrap{padding:10px 16px}
  .final .wrap{display:none}
  .final #map{height:calc(100vh - 62px)}
  .emb header{display:none}
  .emb #map,.emb.final #map{height:100vh;border-bottom:0}
  @media(max-height:520px){.emb .legend,.emb .notice{display:none}}
  table{border-collapse:collapse;font-size:12px;width:100%}
  th,td{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left}
  th{background:#f6f8fa;position:sticky;top:0}
  td.n{text-align:right}
  tr:hover{background:#f2f6fa;cursor:pointer}
  .note{font-size:11px;color:var(--ink2)}
  .filters{display:flex;gap:12px;align-items:center;margin:6px 0 8px;font-size:12px}
</style></head><body>
<header><h1>북한 지역 국가 기간망 — 개념 회랑 지도 (v0.3.30)</h1>
<p>기존 OSM 선로·도로를 따른 참조선, 61개 개념 공구(균등 등분), 선형 대안(경의고속철도·동해선 축 채택 경로안, 직선화), 채택 경로의 선형 공구. 시공선형·공구 경계·교량 수량이 아닙니다.</p></header>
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
const {REF,PK,RX,BD,NB,CNR,EXR,SHS,CITIES,ALT,LOTS,FAC,STN,SEC,PH2,EXW,JJ}=window.MAPDATA, B=window.BASEMAP;
// 기본은 최종 계획 지도(채택 선형·역·시설만). map.html?ref 로 열면 참조선·개념 공구·대안까지 보이는 참조 지도
const REFM=/[?&]ref\b/.test(location.search);
if(!REFM){document.body.classList.add('final');const H=document.querySelector('header');
  H.querySelector('h1').textContent=H.querySelector('h1').textContent.replace('개념 회랑 지도','최종 계획 지도');
  H.querySelector('p').textContent='채택 선형(경의고속철도·동해선 축), 공구 52개, 역 14곳, 변전소·구분소·관리소 배치 후보. 90 m 지형자료로 만든 선별용이며 시공선형이 아닙니다.';}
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
const ph2=L.layerGroup();
const online=location.protocol.startsWith('http');
// 배경 3: 지형도(고도) — DEM으로 만든 고도 채색·음영 그림 한 장(v0.3.20). 타일 서버 없이 file://에서도 보인다
const TB=window.TERRAIN;
const terr=L.imageOverlay('map_terrain.jpg',[[TB.b[1],TB.b[0]],[TB.b[3],TB.b[2]]],{attribution:'지형: Copernicus GLO-90 DEM'});
// 배경 4: 등고선 지형도(OpenTopoMap 타일) — 웹(https)에서만
const topo=L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{maxZoom:17,subdomains:'abc',referrerPolicy:'strict-origin-when-cross-origin',
  attribution:'지도 자료: &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, SRTM · 지도 표현: &copy; <a href="https://opentopomap.org">OpenTopoMap</a> (CC-BY-SA)'});
terr.addTo(map);
// 고도 읽기: 약 1 km 격자(TB.k m 단위)를 base64로 실어 두고 커서 위치의 값을 보인다
const TZ=Uint8Array.from(atob(TB.d),c=>c.charCodeAt(0));
function elevAt(ll){const x=Math.floor((ll.lng-TB.b[0])/(TB.b[2]-TB.b[0])*TB.w),y=Math.floor((TB.b[3]-ll.lat)/(TB.b[3]-TB.b[1])*TB.h);
  return (x<0||y<0||x>=TB.w||y>=TB.h)?null:TZ[y*TB.w+x]*TB.k;}
const elv=L.control({position:'bottomright'});elv.onAdd=()=>{const d=L.DomUtil.create('div','legend elv');d.textContent='고도: 지도 위에 커서를 올리세요';return d;};elv.addTo(map);
function showElev(e){const z=elevAt(e.latlng),d=document.querySelector('.elv');if(!d)return;
  d.textContent=z===null?'고도: 자료 범위 밖':`고도 약 ${z} m · ${e.latlng.lat.toFixed(3)}°N ${e.latlng.lng.toFixed(3)}°E`;}
map.on('mousemove',showElev);map.on('click',showElev);
const hyp=L.control({position:'bottomright'});hyp.onAdd=()=>{const d=L.DomUtil.create('div','legend hyp');
  d.innerHTML='<b>고도(m)</b><br>'+TB.stops.map((s,i)=>`<span class="sw" style="background:${s[1]};height:10px;border:1px solid #c8c8c8"></span>${s[0].toLocaleString()}${i<TB.stops.length-1?'~'+TB.stops[i+1][0].toLocaleString():' 이상'}`).join('<br>');return d;};
hyp.addTo(map);
map.on('baselayerchange',e=>{const d=document.querySelector('.hyp');if(d)d.style.display=e.layer===terr?'':'none';});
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
const bd=L.layerGroup([L.geoJSON(BD,{style:{color:'#8a6c45',weight:2,dashArray:'6 4'}}),L.geoJSON(NB,{style:{color:'#4a3a28',weight:2,dashArray:'2 6'},interactive:false}),L.geoJSON(CNR,{style:{color:'#8c8c8c',weight:1.6},interactive:false})]);  // NB: 중국·러시아 국경(v0.3.23)
const ct=L.layerGroup(CITIES.map(c=>L.circleMarker([c[2],c[1]],{radius:5,color:'#fff',weight:1.5,fillColor:'#191919',fillOpacity:1})
  .bindTooltip(c[0],{permanent:true,direction:'right',className:''})));
// 선형 대안(v0.3): 대표안만. 북측은 실선·굵게, 경로안의 남측 기존선 구간은 점선
const HSR=p=>/^K1-/.test(p.alt);
function altLayer(test,style){return L.geoJSON(ALT||{type:'FeatureCollection',features:[]},{filter:f=>test(f.properties),
  style:f=>style(f.properties),onEachFeature:(f,l)=>{const p=f.properties;l.bindTooltip(`<b>${esc(p.name)}</b> · ${esc(p.part)} ${p.length_km} km`+
  (p.part==='북측'?`<br>터널 후보 ${p.tunnel_km} km · 교량 후보 ${p.bridge_km} km<br>곡선 제한 주행시간 ${HSR(p)?p.run_min_350+'분(최고 350 km/h)':p.run_min_260+'분(최고 260 km/h)'}<br>노반·궤도 공사비 ${p.cost_struct_tn}조 원(2019년 가격)${p.lam!=null?' · 지형 가중 λ='+p.lam:''}`:'<br>남측 기존선(경부고속선·경의선·동해선) 경로')
  +'<br><span style="color:#637080">선별용 대안 선형 — 시공선형 아님</span>',{sticky:true})}})}
const kst=(c,dash)=>p=>({color:c,weight:p.part==='북측'?3.4:2,opacity:1,dashArray:p.part==='북측'?dash:'1 5',lineCap:'round'});
const altK1=altLayer(p=>p.alt.startsWith('K1-'),kst(AXIS['서부'],null));
const altK3=altLayer(p=>p.alt.startsWith('K3-'),kst(AXIS['동부'],null));
const altS=altLayer(p=>p.alt==='S0-자유',p=>({color:'#f47230',weight:2.6,dashArray:'7 4'}));
const altB=altLayer(p=>p.alt==='B',p=>({color:'#8d96a0',weight:2.6,dashArray:'2 4'}));
// 선형 공구(v0.3.5): 채택 선형을 약 20 km씩 나눈 공구. 선을 누르면 공구 요약과 상세 페이지 링크
const lotIdx={};
const lotLine=L.geoJSON(LOTS||{type:'FeatureCollection',features:[]},{style:{color:'#000',weight:16,opacity:0},
  onEachFeature:(f,l)=>{const p=f.properties;lotIdx[p.lot_id]=l;
  l.bindPopup(`<b>${p.lot_id} ${esc(p.lot_name)}</b> · ${esc(p.lot_no)}<br>${esc(p.from_name)} – ${esc(p.to_name)}<br>${p.km_from}–${p.km_to} km · ${p.length_km} km · ${esc(p.lot_type)}<br>
    터널 후보 ${p.tunnel_km} km · 교량 후보 ${p.bridge_km} km · 하천 대/중/소 ${p.x_large}/${p.x_medium}/${p.x_small}<br>
    개략 사업비 ${(p.base_total_eok/1e4).toFixed(2)}조 원${p.in_base_cost==='예'?'':'(기본 사업비 밖)'} · 노반·궤도 ${Math.round(p.cost_civil_eok).toLocaleString('ko-KR')}억 원<br><a href="lot-${p.lot_id}.html" target="_top">공구 상세 보기</a>`);
  l.bindTooltip(p.lot_id+' '+p.lot_name,{sticky:true});}});
const lotEnds=L.layerGroup((LOTS?LOTS.features:[]).map(f=>{const c=f.geometry.coordinates[0];
  return L.circleMarker([c[1],c[0]],{radius:3.2,color:AXIS[f.properties.axis],weight:1.6,fillColor:'#fff',fillOpacity:1,interactive:false});}));
// 도시 안 기존 철도 자리 구간과 고속도로(AH1) 옆 구간(v0.3.17)
const SECC={'기존 철도 자리':'#191919','도로 회랑':'#f2b705'};
const sec=L.layerGroup((SEC||[]).map(x=>L.polyline(x.c,{color:SECC[x.kind],weight:3.4,dashArray:'3 5',lineCap:'butt',interactive:false})));
const lots=L.layerGroup([lotEnds,lotLine]);
// 변전소·구분소·관리소 배치 후보(03d). 보조구분소는 줌 9 이상에서만 보인다
const FACS={'변전소':['#b4451f',6],'구분소':['#1f5fa8',4.5],'보조구분소':['#6b7480',2.5],'관리소':['#191919',5.5]};
const facs=L.layerGroup((FAC?FAC.features:[]).map(f=>{const p=f.properties,[c,r]=FACS[p.kind],g=f.geometry.coordinates;
  const m=L.circleMarker([g[1],g[0]],{radius:r,color:p.kind==='관리소'?c:'#fff',weight:p.kind==='관리소'?2:1.2,fillColor:p.kind==='관리소'?'#fff':c,fillOpacity:1});
  m.kind=p.kind;m.bindPopup(`<b>${esc(p.name)}</b> · ${p.facility_id}<br>${p.kind} · ${p.km} km · ${esc(p.site)}<br>공구 <a href="lot-${p.lot_id}.html" target="_top">${p.lot_id} ${esc(p.lot_name)}</a><br><a href="facilities.html" target="_top">배치 기준 보기</a>`);
  m.bindTooltip(p.kind+' '+p.facility_id,{sticky:true});return m;}));
function styleFac(){const z=map.getZoom();facs.eachLayer(l=>{if(l.kind==='보조구분소'){const h=z<9;l.setStyle({opacity:h?0:1,fillOpacity:h?0:1});}});}
map.on('zoomend',styleFac);
// 역(북측 14곳): 이름표를 항상 보인다
const stn=L.layerGroup((STN||[]).map(s=>{const m=L.circleMarker([s.lat,s.lon],{radius:7,color:'#fff',weight:2,fillColor:'#191919',fillOpacity:1});
  m.bindTooltip(s.name+'역',{permanent:true,direction:'right',offset:[8,0],className:'stn'});
  m.bindPopup(`<b>${esc(s.name)}역</b><br>${esc(s.line)} · 군사분계선에서 ${s.km} km<br>모든 역 정차 열차로 군사분계선에서 ${Math.round(s.arr)}분${s.city!==''?'<br>시가지 중심에서 '+s.city+' km(선로 위에 둔 새 역)':''}<br>관리소 함께 둠 · <a href="lot-${s.lot_id}.html" target="_top">${s.lot_id} 공구</a>`);return m;}));
(REFM?[placeLayer,road,pk,rail,rx,bd,ct,altK1,altK3,sec,lots,facs,stn]:[placeLayer,bd,altK1,altK3,sec,lots,facs,stn]).forEach(l=>l.addTo(map));styleFac();
// 노선 상세 페이지에서 map.html#west, #east로 열면 해당 채택 경로로 확대
const LC=L.control.layers({'지형도(고도)':terr,'오프라인 기본도(OSM 데이터)':offline,'OSM 타일(웹 배포 시)':osm,'등고선 지형도(OpenTopoMap, 웹 배포 시)':topo},REFM?{'지명':placeLayer,'개념 공구(지형별)':pk,'철도 참조선':rail,'도로 참조선':road,'하천 교차 후보':rx,'경계·중국 철도':bd,'도시':ct,
  '대안: 경의고속철도(해주 미경유)':altK1,'대안: 동해선 축(AH6, 함흥 미경유)':altK3,'선형 공구(채택 경로, 누르면 상세)':lots,'역(북측 14곳)':stn,'변전소·구분소·관리소(배치 후보)':facs,'대안: 최대 직선화(λ=0)':altS,'대안: AH1·AH6 도로 회랑':altB}:{'지명':placeLayer,'경계·중국 철도':bd,'경의고속철도':altK1,'동해선 축':altK3,'기존 철도 자리 구간':sec,'공구(선을 누르면 상세)':lots,'역(북측 14곳)':stn,'변전소·구분소·관리소':facs,'2단계 장기계획·남측 연결':ph2},{collapsed:!REFM}).addTo(map);
const lg=L.control({position:'bottomleft'});lg.onAdd=()=>{const d=L.DomUtil.create('div','legend');
  if(!REFM){d.innerHTML=`<span class="sw" style="background:${AXIS['서부']};height:5px"></span>경의고속철도<br><span class="sw" style="background:${AXIS['동부']};height:5px"></span>동해선 축<br><span class="sw" style="background:repeating-linear-gradient(90deg,#191919 0 3px,transparent 3px 7px);height:4px"></span>기존 철도 자리<br><span class="sw" style="background:repeating-linear-gradient(90deg,#4a3a28 0 2px,transparent 2px 6px);height:3px"></span>국경(중국·러시아)<br><span class="sw" style="background:#8c8c8c;height:3px"></span>중국 기존 철도<br><span class="sw" style="background:#2b2b2b;height:4px"></span>기존 철도 주요 간선<br><span class="sw" style="background:#2b2b2b;height:2px"></span>기존 철도(북측)<br><span class="sw" style="background:#5b3fd1;height:3px;opacity:.8"></span>남측 고속전철<br><span class="sw" style="background:#5f6b78;height:4px"></span>고속도로(역 근처 분리 구간)<br><span class="sw" style="background:repeating-linear-gradient(90deg,#e8590c 0 6px,transparent 6px 10px);height:4px"></span>2단계 일반열차(기존선 직선화)<br><span class="sw" style="background:#1f5f8b;height:4px"></span>2단계 국경 철도(선형 유지)<br>`+
  '<span class="dot" style="background:#191919;border:2px solid #fff;box-shadow:0 0 0 1px #191919;width:9px;height:9px"></span>역<br>'+
  '<span class="dot" style="background:#b4451f;width:10px;height:10px"></span>변전소<br><span class="dot" style="background:#1f5fa8;width:8px;height:8px"></span>구분소<br>'+
  '<span class="dot" style="background:#fff;border:2px solid #191919;width:9px;height:9px"></span>관리소<br>'+
  '<span class="dot" style="background:#fff;border:1.6px solid #191919;width:7px;height:7px"></span>공구 경계(선을 누르면 상세)';return d;}
  d.innerHTML=
  Object.entries(AXIS).map(([k,c])=>`<span class="sw" style="background:${c}"></span>${k}축 철도 참조선`).join('<br>')+
  '<br><span class="sw" style="background:#6b7480"></span>도로 참조선<br>'+
  `<span class="sw" style="background:${AXIS['서부']};height:5px"></span>경의고속철도 경로안(해주 미경유)<br>`+
  `<span class="sw" style="background:${AXIS['동부']};height:5px"></span>동해선 축(AH6) 경로안(함흥 미경유)<br>`+
  '<span class="dot" style="background:#fff;border:1.6px solid #191919;width:8px;height:8px"></span>선형 공구 경계(선을 누르면 상세)<br>'+
  '<span class="dot" style="background:#b4451f;width:10px;height:10px"></span>변전소 · <span class="dot" style="background:#1f5fa8;width:8px;height:8px"></span>구분소 · <span class="dot" style="background:#fff;border:2px solid #191919;width:9px;height:9px"></span>관리소 · <span class="dot" style="background:#191919;border:2px solid #fff;box-shadow:0 0 0 1px #191919;width:9px;height:9px"></span>역<br>'+
  '<span class="sw" style="background:repeating-linear-gradient(90deg,#f47230 0 7px,transparent 7px 11px)"></span>최대 직선화(λ=0, 레이어에서 켜기)<br>'+
  Object.entries(TER).map(([k,c])=>`<span class="sw" style="background:${c};height:7px"></span>공구 지형: ${k}`).join('<br>')+'<br>'+
  [['대하천','≥1,000 km²'],['중하천','100–1,000 km²'],['소하천','10–100 km²']].map(([k,t])=>{const [c,r]=RIV[k];
   return `<span class="dot" style="background:${c};width:${r*2}px;height:${r*2}px"></span>${k} 교차(${t})`}).join('<br>');return d};lg.addTo(map);
// 축소 시 하천 점이 선형을 덮지 않도록: 줌 8 미만에서는 소하천 숨김, 나머지 축소
function styleRx(){const z=map.getZoom();rx.eachLayer(l=>{const k=l.feature.properties.size_class,[c,r]=RIV[k],hide=k==='소하천'&&z<8;
  l.setStyle({opacity:hide?0:1,fillOpacity:hide?0:.95});l.setRadius(hide?0:(z<8?Math.max(2.5,r*.6):r));});}
map.on('zoomend',styleRx);
map.fitBounds((REFM?rail:lotLine).getBounds(),{padding:[20,20],animate:false});styleRx();
// 기존 철도노선(북측, v0.3.23): 사용자가 넣은 KOREA RAILROAD DB(Zermoth)에서 뽑은 표시용 선
if(EXR&&!REFM){const TRUNK=new Set(['경의선','평라선','만포선','북부내륙선','백두산청년선','함북선','강원선','금강산청년선','청년이천선']);  // 주요 간선(v0.3.26): 굵게
  const exr=L.geoJSON(EXR,{style:f=>{const p=f.properties,t=p.cls==='국철'&&TRUNK.has(p.name);return {color:'#2b2b2b',weight:t?2.8:(p.cls==='국철'?1.3:.8),opacity:t?.9:(p.cls==='국철'?.7:.5)};},
  onEachFeature:(f,l)=>l.bindPopup(`<b>${esc(f.properties.name)}</b><br>기존 철도(${esc(f.properties.cls)})<br><small>KOREA RAILROAD DB Ver 2021.04, Zermoth</small>`)}).addTo(map);
  exr.bringToBack();LC.addOverlay(exr,'기존 철도(북측)');map.attributionControl.addAttribution('기존 철도: KOREA RAILROAD DB 2021.04 (Zermoth)');}
// 남측 고속전철 노선(v0.3.26): 경부고속선·호남고속선·수서평택선
if(SHS&&!REFM){const shs=L.geoJSON(SHS,{style:{color:'#5b3fd1',weight:2.5,opacity:.8},
  onEachFeature:(f,l)=>l.bindPopup(`<b>${esc(f.properties.name)}</b><br>남측 고속전철(운영 중)<br><small>KOREA RAILROAD DB Ver 2021.04, Zermoth</small>`)}).addTo(map);
  shs.bringToBack();LC.addOverlay(shs,'남측 고속전철');}
// 고속도로(v0.3.26, 사용자 결정): 역 근처에서만 철도와 떨어뜨려 그린다. 나란한 구간은 철도 선 밑에 깔리는 넓은 띠
if(EXW&&!REFM){const exw=L.geoJSON(EXW,{style:f=>f.properties.kind==='분리'?{color:'#5f6b78',weight:3.5,opacity:.95}:{color:'#5f6b78',weight:11,opacity:.45},
  pointToLayer:(f,ll)=>L.circleMarker(ll,{radius:5,color:'#5f6b78',weight:2.5,fillColor:'#fff',fillOpacity:1}),
  onEachFeature:(f,l)=>{const p=f.properties;l.bindPopup(`<b>${esc(p.name)}</b><br>`+(p.kind==='나들목'?`역까지 곧은 거리 ${p.link_km} km`:p.kind==='분리'?`도로 ${p.length_km} km · 같은 구간 철도 ${p.rail_km} km<br>철도에서 가장 멀리 ${p.sep_max_km} km`:`${p.length_km} km`)+`<br><a href="composition.html#road" target="_top">고속도로</a>`);}}).addTo(map);
  exw.bringToBack();LC.addOverlay(exw,'고속도로(역 근처 분리)');}
// 함흥–장진 황초령 오르막 검토(v0.3.26): 2단계 층에 넣는다
if(JJ){const JC={a25:'#00897b',a35:'#c026d3',rack:'#ea580c',ex:'#2b2b2b'};L.geoJSON(JJ,{style:f=>({color:JC[f.properties.key]||'#2b2b2b',weight:f.properties.key==='ex'?2:3.5,dashArray:f.properties.key==='ex'?'3 5':null,opacity:.95}),
  pointToLayer:(f,ll)=>L.circleMarker(ll,{radius:4.5,color:'#191919',weight:1.5,fillColor:'#fff',fillOpacity:1}),
  onEachFeature:(f,l)=>{const p=f.properties;l.bindPopup(`<b>${esc(p.name)}</b>`+(p.kind?`<br>${esc(p.kind)}`:'')+(p.length_km?`<br>${p.length_km} km · 터널 후보 ${p.tunnel_km} km · 교량 후보 ${p.bridge_km} km`+(p.rack_km?` · 톱니 구간 ${p.rack_km} km`:''):'')+`<br><a href="phase2.html#jangjin" target="_top">함흥–장진 검토</a>`);}}).addTo(ph2);
  if(location.hash==='#jangjin'){ph2.addTo(map);map.fitBounds([[40.0,127.2],[40.42,127.55]],{animate:false});}}
// 2단계(장기계획) 기존선 직선화(v0.3.21): 기본은 꺼 둔다. map.html#phase2로 열면 켜고 그쪽으로 확대
if(PH2){const g=L.geoJSON(PH2,{filter:f=>f.properties.adopted!==false,
  style:f=>{const u=f.properties.use;return {color:{'일반열차':'#e8590c','국경':'#1f5f8b','남측':'#444','끊김':'#666','고속전철':'#5b3fd1','남측고속':'#5b3fd1','신설':'#e8590c','그대로':'#e8590c'}[u]||'#e8590c',weight:u==='끊김'?3:4.5,dashArray:u==='끊김'?'2 7':(u==='국경'||u==='남측'||u==='그대로'?null:(u==='신설'?'16 5 3 5':'9 6')),opacity:.95};},
  pointToLayer:(f,ll)=>L.circleMarker(ll,{radius:f.properties.kind==='분기점'?6:4.5,color:'#191919',weight:1.5,fillColor:f.properties.kind==='분기점'?'#b4451f':'#fff',fillOpacity:1}),
  onEachFeature:(f,l)=>{const p=f.properties;l.bindPopup(`<b>${esc(p.name)}</b><br>2단계 장기계획 · ${esc(p.kind)}`+(p.lines?`<br>${esc(p.lines)}`:'')+(p.keep_km?`<br>${p.keep_km} km`:'')+(p.length_km?`<br>기존 ${p.exist_km} km → ${p.length_km} km · 새 노반 ${p.new_km} km<br>터널 후보 ${p.tunnel_km} km · 교량 후보 ${p.bridge_km} km`:'')+`<br><a href="phase2.html" target="_top">2단계 장기계획</a>`);}}).addTo(ph2);
  if(location.hash==='#phase2'){ph2.addTo(map);map.fitBounds(g.getBounds().extend(lotLine.getBounds()),{padding:[20,20],animate:false});}}
// 노선 상세 페이지에서 map.html#west, #east로 오면 채택 경로로 확대
const HZ={'#west':altK1,'#east':altK3}[location.hash];
if(HZ&&HZ.getLayers().length)map.fitBounds(HZ.getBounds(),{padding:[24,24],animate:false});
// 공구 상세 페이지에서 map.html#K1-05처럼 오면 그 공구로 확대
const HL=lotIdx[decodeURIComponent(location.hash.slice(1))];
if(HL){map.fitBounds(HL.getBounds(),{padding:[60,60],animate:false});HL.openPopup();}
// 첫 화면(index.html)의 틀 안에 있을 때(v0.3.30): 머리말을 숨기고, 틀이 보내는 위치로 옮기고, 상세 링크는 오른쪽 사이드바에 연다
function goHash(h){const k=decodeURIComponent(String(h||'').replace(/^#/,''));
  if(k==='jangjin'){ph2.addTo(map);map.fitBounds([[40.0,127.2],[40.42,127.55]]);}
  else if(k==='phase2'){ph2.addTo(map);let b=L.latLngBounds(lotLine.getBounds());ph2.eachLayer(l=>{if(l.getBounds)b=b.extend(l.getBounds());});map.fitBounds(b,{padding:[20,20]});}
  else if(k==='west'||k==='east'){const z=k==='west'?altK1:altK3;if(z.getLayers().length)map.fitBounds(z.getBounds(),{padding:[24,24]});}
  else if(lotIdx[k]){map.fitBounds(lotIdx[k].getBounds(),{padding:[60,60]});lotIdx[k].openPopup();}
  else if(!k){map.closePopup();map.fitBounds((REFM?rail:lotLine).getBounds(),{padding:[20,20]});}}
if(window.parent!==window&&window.name==='map'){document.body.classList.add('emb');map.invalidateSize();
  if(!location.hash)map.fitBounds((REFM?rail:lotLine).getBounds(),{padding:[20,20],animate:false});
  window.addEventListener('message',e=>{if(e.source===window.parent&&e.data&&e.data.t==='hash')goHash(e.data.hash);});
  document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[target="_top"]');if(!a)return;
    e.preventDefault();window.parent.postMessage({t:'open',href:a.getAttribute('href')},'*');});}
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

# ---------------------------------------------------------------- 채택 경로 상세도
STRUCT_COLOR = {"터널 후보": "#ec4647", "교량 후보": "#f2a600"}   # 축 색(토공)과 함께 validate_palette.js 통과
DEM_URL = ("https://copernicus-dem-90m.s3.amazonaws.com/"
           "Copernicus_DSM_COG_30_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM/"
           "Copernicus_DSM_COG_30_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM.tif")
LINE_LABEL = {  # 상세도 역 라벨(dx, dy, ha)
    "신안주": (0.06, -0.03, "left"), "정주": (-0.04, -0.06, "right"), "안주": (0.06, 0.03, "left"),
    "고성": (0.07, 0.0, "left"), "제진": (0.07, -0.03, "left"), "원산": (-0.07, 0.0, "right"),
}
MID_LABEL = {"고원역": (-0.07, 0.03, "right"), "함흥역": (0.07, -0.05, "left"), "단천역": (0.07, -0.05, "left")}
BYPASS = {  # 상세도의 미경유 참고점: 이름 → (경도, 위도 또는 None=GeoJSON 경유점, dx, dy, ha)
    "서부": {"해주": (None, 0.06, -0.04, "left"), "안주": ((125.6523, 39.6238), 0.06, 0.04, "left")},
    "동부": {"함흥": (None, -0.06, 0.08, "right")},
}


TERR_BOX = (124, 37, 131, 43)          # 지형도 범위(경도·위도, 도 단위 정수)
TERR_N = 400                           # 1°를 나누는 화소 수(위도 방향 약 280 m)
TERR_K = 11                            # 고도 읽기 격자의 단위(m). 1바이트로 2,805 m까지
# 고도 채색 단(m, 색). 선과 표식이 묻히지 않도록 옅게 잡았다
TERR_STOPS = [(0, "#dfe9d2"), (100, "#cfdfbd"), (200, "#e3e2b4"), (500, "#e6cf9c"), (1000, "#cfa77c"), (1500, "#b58a6c"), (2000, "#a59690"), (2500, "#f2f2f2")]


def terrain_files():
    """대화형 지도의 지형도 배경(map_terrain.jpg: 고도 채색 + 음영, 웹 메르카토르)과 고도 읽기 격자(map_terrain.js)."""
    import base64
    import io
    import os
    import rasterio
    from rasterio.enums import Resampling
    from PIL import Image
    jpg, js = GIS / "map_terrain.jpg", GIS / "map_terrain.js"
    if jpg.exists() and js.exists():
        return
    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
    os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
    lo0, la0, lo1, la1 = TERR_BOX
    n = TERR_N
    Z = np.zeros(((la1 - la0) * n, (lo1 - lo0) * n), "float32")
    for la in range(la0, la1):
        for lo in range(lo0, lo1):
            url = DEM_URL.format(ns="N", lat=la, ew="E", lon=lo)
            local = CACHE / "dem" / url.rsplit("/", 1)[1]
            try:
                with rasterio.open(local if local.exists() else "/vsicurl/" + url) as ds:
                    a = ds.read(1, out_shape=(n, n), resampling=Resampling.average)
            except Exception:
                continue                                   # 바다만 있는 칸은 타일이 없다
            Z[(la1 - 1 - la) * n:(la1 - la) * n, (lo - lo0) * n:(lo - lo0 + 1) * n] = np.nan_to_num(a, nan=0.0)
    # 고도 읽기 격자: 4화소 평균(약 1 km)
    q = Z.reshape(Z.shape[0] // 4, 4, Z.shape[1] // 4, 4).mean(axis=(1, 3))
    b = np.clip(np.round(q / TERR_K), 0, 255).astype("uint8")
    js.write_text("window.TERRAIN=" + json.dumps(dict(b=list(TERR_BOX), w=b.shape[1], h=b.shape[0], k=TERR_K, stops=[[m, c] for m, c in TERR_STOPS],
                                                      d=base64.b64encode(b.tobytes()).decode())) + ";\n", encoding="utf-8")
    # 음영(북서 조명, 연직 과장 2배)
    dy = 111320.0 / n
    dx = dy * math.cos(math.radians((la0 + la1) / 2))
    gy, gx = np.gradient(Z * 2.0, dy, dx)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az, alt = math.radians(315), math.radians(45)
    hs = np.clip(np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - np.pi / 2 - aspect), 0, 1)
    # 고도 채색: 단 사이를 선형 보간
    xs = np.array([m for m, _ in TERR_STOPS], float)
    cs = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for _, c in TERR_STOPS], float)
    rgb = np.stack([np.interp(Z, xs, cs[:, k]) for k in range(3)], axis=-1) * (0.62 + 0.38 * hs / hs[Z <= 0].mean().clip(0.5, 1.0)).clip(0, 1.08)[..., None]
    sea = np.array([0xdb, 0xe7, 0xf0], float)          # 지도 바탕색(#map 배경)과 같게
    rgb = np.where((Z <= 0)[..., None], sea, rgb.clip(0, 255))
    # 웹 메르카토르: 위도 간격이 고르지 않으므로 행을 다시 뽑는다
    my = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    H = int(round(Z.shape[1] * (my(la1) - my(la0)) / math.radians(lo1 - lo0)))
    yy = my(la1) - (np.arange(H) + 0.5) * (my(la1) - my(la0)) / H
    lat = np.degrees(2 * np.arctan(np.exp(yy)) - np.pi / 2)
    rows = np.clip(((la1 - lat) * n).astype(int), 0, Z.shape[0] - 1)
    buf = io.BytesIO()
    Image.fromarray(rgb[rows].astype("uint8")).save(buf, "JPEG", quality=82, optimize=True)
    jpg.write_bytes(buf.getvalue())
    print(f"  지형도 {rgb[rows].shape[1]}×{H} px, {len(buf.getvalue()) / 1e6:.1f} MB")


def relief(ext, n=200):
    """Copernicus GLO-90 타일을 n×n(약 450 m)으로 줄여 모자이크. 바다(0 m)와 타일 없는 곳은 0."""
    import os
    import rasterio
    from rasterio.enums import Resampling
    x0, x1, y0, y1 = ext
    lo0, lo1, la0, la1 = math.floor(x0), math.ceil(x1), math.floor(y0), math.ceil(y1)
    f = CACHE / f"relief_{lo0}_{lo1}_{la0}_{la1}_{n}.npy"
    if f.exists():
        return np.load(f), (lo0, lo1, la0, la1)
    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
    os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
    Z = np.zeros(((la1 - la0) * n, (lo1 - lo0) * n), "float32")
    for la in range(la0, la1):
        for lo in range(lo0, lo1):
            url = DEM_URL.format(ns="N", lat=la, ew="E", lon=lo)
            try:
                with rasterio.open("/vsicurl/" + url) as ds:
                    a = ds.read(1, out_shape=(n, n), resampling=Resampling.average)
            except Exception:
                continue
            r, c = (la1 - 1 - la) * n, (lo - lo0) * n
            Z[r:r + n, c:c + n] = np.nan_to_num(a, nan=0.0)
    np.save(f, Z)
    return Z, (lo0, lo1, la0, la1)


def relief_layer(ax, ext):
    """음영기복(북서 조명)과 DEM 0 m 해안선. Natural Earth 일반화 해안선 대신 실제 육지 경계를 보인다."""
    Z, (lo0, lo1, la0, la1) = relief(ext)
    n = Z.shape[0] // (la1 - la0)
    dy = 111320.0 / n
    dx = dy * math.cos(math.radians((la0 + la1) / 2))
    gy, gx = np.gradient(Z * 2.0, dy, dx)          # 연직 과장 2배
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az, alt = math.radians(315), math.radians(45)
    hs = np.clip(np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - np.pi / 2 - aspect), 0, 1)
    rgba = np.zeros(Z.shape + (4,), "float32")
    shade = 0.55 + 0.45 * hs                       # 밝은 회색 음영
    rgba[..., 0] = shade * 0.97
    rgba[..., 1] = shade * 0.975
    rgba[..., 2] = shade
    rgba[..., 3] = np.where(Z > 0, 0.55, 0.0)
    sea = np.array([int(SEA[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    rgba[Z <= 0, :3] = sea
    rgba[Z <= 0, 3] = 1.0
    ax.imshow(rgba, extent=(lo0, lo1, la0, la1), origin="upper", interpolation="bilinear", zorder=1.5)
    ax.contour(np.linspace(lo0, lo1, Z.shape[1]), np.linspace(la1, la0, Z.shape[0]), Z, levels=[0.5],
               colors=["#9aa6b2"], linewidths=0.45, zorder=1.6)


def line_maps(ne, bd):
    ln, wp, tab = load_alts()
    if ln is None or "decision" not in tab:
        return
    legs = pd.read_csv(DATA / "alignment_alternatives_legs.csv")
    st_f, x_f = DATA / "alignment_structures.csv", DATA / "alignment_crossings.csv"
    sts = pd.read_csv(st_f) if st_f.exists() else None
    xs = pd.read_csv(x_f) if x_f.exists() else None
    specs = [("서부", (124.1, 127.35, 37.3, 40.3), "line_west.svg", (7.0, 7.6), (0.05, 0.04)),
             ("동부", (126.95, 131.0, 38.3, 42.75), "line_east.svg", (6.8, 8.0), (0.62, 0.05))]
    from shapely.ops import substring
    for axis, ext, fname, figsize, sbpos in specs:
        row = tab[(tab.axis == axis) & (tab.decision == "채택") & tab.rep.astype(bool)]
        if not len(row):
            continue
        row = row.iloc[0]
        alt, col = row.alt, AXIS_COLOR[axis]
        fig, ax = plt.subplots(figsize=figsize)
        base(ax, ne, bd, ext)
        relief_layer(ax, ext)
        bd.plot(ax=ax, color=BORDER, linewidth=1.0, linestyle=(0, (4, 2)), zorder=3)
        sub = ln[(ln.axis == axis)]
        a = sub[sub.alt == "A"]
        a.plot(ax=ax, color="#9aa5b1", linewidth=0.9, zorder=4)
        k = sub[sub.alt == alt]
        kn, ks = k[k.part == "북측"], k[k.part != "북측"]
        ks.plot(ax=ax, color=col, linewidth=1.6, linestyle=(0, (1, 1.4)), zorder=6)
        kn.plot(ax=ax, color="white", linewidth=5.0, zorder=5)
        kn.plot(ax=ax, color=col, linewidth=2.8, zorder=6)
        # 터널·교량 후보: 구간 거리(군사분계선 기준) → 선형 위치
        L = legs[(legs.axis == axis) & (legs.alt == alt)].reset_index(drop=True)
        off = dict(zip(L.leg, L.length_km.cumsum() - L.length_km))
        geo = kn.to_crs(METRIC).geometry.iloc[0]
        scale = geo.length / (L.length_km.sum() * 1000)
        if sts is not None:
            r = sts[(sts.axis == axis) & (sts.alt == alt)]
            for kind, c in STRUCT_COLOR.items():
                segs = [substring(geo, (off[q.leg] + q.from_km) * 1000 * scale, (off[q.leg] + q.to_km) * 1000 * scale)
                        for q in r[r.kind == kind].itertuples()]
                if segs:
                    gpd.GeoSeries(segs, crs=METRIC).to_crs(4326).plot(ax=ax, color=c, linewidth=3.4, zorder=7)
        # 거리표: 군사분계선 기준 50 km마다 점, 100 km마다 숫자(역 라벨 가까이는 숫자 생략)
        names = [w for w in (str(row.get("south_via", "")).split("·") + str(row.via).split("·")) if w and w != "nan"]
        stxy = [(w.geometry.x, w.geometry.y) for _, w in wp[wp.name.isin(names)].iterrows()]
        for km_ in range(50, int(L.length_km.sum()), 50):
            p = gpd.GeoSeries([geo.interpolate(km_ * 1000 * scale)], crs=METRIC).to_crs(4326).iloc[0]
            ax.scatter([p.x], [p.y], s=9, color=INK, zorder=8, linewidths=0)
            if km_ % 100 == 0 and not any(abs(p.x - a) < 0.12 and abs(p.y - b) < 0.12 for a, b in stxy):
                ax.text(p.x + 0.04, p.y - 0.03, f"{km_}", fontsize=6.2, color=INK2, path_effects=HALO, zorder=9)
        # 대하천 교차
        if xs is not None:
            big = xs[(xs.axis == axis) & (xs.alt == alt) & (xs.size_class == "대하천")]
            ax.scatter(big.lon, big.lat, s=26, marker="D", color="#0e3d7e", edgecolor="white", linewidth=0.8, zorder=8)
            placed = []   # 이름 겹침 방지: 이미 쓴 라벨 0.15° 안이면 생략(같은 강 반복 교차 포함)
            for q in big.sort_values("lat").itertuples():
                if not (isinstance(q.name, str) and q.name):
                    continue
                if any(abs(q.lon - a) < 0.15 and abs(q.lat - b) < 0.15 or (n == q.name and abs(q.lat - b) < 0.3)
                       for a, b, n in placed):
                    continue
                placed.append((q.lon, q.lat, q.name))
                ax.text(q.lon - 0.04, q.lat + 0.035, q.name, fontsize=6.6, color="#0e3d7e", ha="right",
                        path_effects=HALO, zorder=9)
        # 역
        x0, x1, y0, y1 = ext
        for _, w in wp[wp.name.isin(names)].iterrows():
            x, y = w.geometry.x, w.geometry.y
            if not (x0 < x < x1 and y0 < y < y1):
                continue
            dx, dy, ha = LINE_LABEL.get(w["name"], WP_LABEL.get(w["name"], (0.06, 0, "left")))
            ax.scatter([x], [y], s=22, color=INK, edgecolor="white", linewidth=1.0, zorder=9)
            ax.text(x + dx, y + dy, WP_NAME.get(w["name"], w["name"]).replace("(미경유)", ""), fontsize=7.6,
                    color=INK, ha=ha, va="center", path_effects=HALO, zorder=10, fontweight="bold")
        # 변전소·관리소(03d 배치 후보)
        fc_file = DATA / "facility_register.csv"
        has_fc = fc_file.exists()
        if has_fc:
            fc = pd.read_csv(fc_file)
            fc = fc[fc.axis == axis]
            q = fc[fc.kind == "변전소"]
            ax.scatter(q.lon, q.lat, s=20, marker="s", color="#b4451f", edgecolor="white", linewidth=0.7, zorder=8)
            q = fc[(fc.kind == "관리소") & (fc.site != "역 구내")]
            ax.scatter(q.lon, q.lat, s=26, marker="^", facecolor="white", edgecolor=INK, linewidth=1.0, zorder=8)
        # 중간역(03d): 노선은 그대로 두고 선로 위에 둔 역
        MID_NAMES = set()
        sr_file = DATA / "station_register.csv"
        if sr_file.exists():
            sr = pd.read_csv(sr_file)
            for q in sr[(sr.axis == axis) & (sr.kind == "중간역")].itertuples():
                MID_NAMES.add(q.name[:-1])
                dx, dy, ha = MID_LABEL.get(q.name, (0.07, -0.04, "left"))
                ax.scatter([q.lon], [q.lat], s=22, color=INK, edgecolor="white", linewidth=1.0, zorder=9)
                ax.text(q.lon + dx, q.lat + dy, q.name, fontsize=7.6, color=INK, ha=ha, va="center", path_effects=HALO, zorder=10, fontweight="bold")
        # 미경유 도시(참고)
        for nm, (xy, dx, dy, ha) in BYPASS.get(axis, {}).items():
            if xy is None:
                w = wp[wp.name == nm]
                if not len(w):
                    continue
                xy = (w.geometry.iloc[0].x, w.geometry.iloc[0].y)
            ax.scatter([xy[0]], [xy[1]], s=18, facecolor="white", edgecolor="#7b8794", linewidth=1.2, zorder=9)
            ax.text(xy[0] + dx, xy[1] + dy, f"{nm} 시가지" if nm in MID_NAMES else f"{nm}(미경유)", fontsize=6.8, color="#5f6b78", ha=ha, va="center",
                    path_effects=HALO, zorder=10)
        scalebar(ax, ext, km=50, pos=sbpos)
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.set_title(f"{row['name']} — 채택 선형(λ={row.lam:g}), 북측 {row.length_km:.0f} km", fontsize=9, color=INK, loc="left")
        handles = [Line2D([], [], color=col, lw=2.8, label="토공(일반) 구간"),
                   Line2D([], [], color=STRUCT_COLOR["터널 후보"], lw=3.4, label="터널 후보(깎기 50 m 초과)"),
                   Line2D([], [], color=STRUCT_COLOR["교량 후보"], lw=3.4, label="교량 후보(쌓기 12 m 초과)"),
                   Line2D([], [], color=col, lw=1.6, ls=(0, (1, 1.4)), label="남측 기존선 구간"),
                   Line2D([], [], color="#9aa5b1", lw=0.9, label="기존 철도(참고)"),
                   Line2D([], [], color=INK, marker="o", ls="", ms=3, label="거리표(군사분계선 기준 50 km)"),
                   Line2D([], [], color="#0e3d7e", marker="D", ls="", ms=5, label="대하천 교차(유역 1,000 km² 이상)"),
                   Line2D([], [], color=INK, marker="o", ls="", ms=4.5, mec="white", label="역(관리소 포함)"),
                   Line2D([], [], color="#b4451f", marker="s", ls="", ms=4.5, mec="white", label="변전소(배치 후보)"),
                   Line2D([], [], color="white", marker="^", ls="", ms=5, mec=INK, label="역 사이 관리소(배치 후보)"),
                   Line2D([], [], color="white", marker="o", ls="", ms=4.5, mec="#7b8794", label="선로에서 떨어진 도시(참고)"),
                   Line2D([], [], color=BORDER, lw=1.0, ls=(0, (4, 2)), label="남북 경계")]
        fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.035), ncol=2, fontsize=6.8, frameon=False)
        footer(fig, " 배경: Copernicus GLO-90 음영기복(해안선=DEM 0 m). 채택 선형은 선별용이며 시공선형 아님.")
        fig.tight_layout(rect=(0, 0.16, 1, 1))
        fig.savefig(GIS / fname)
        plt.close(fig)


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


def alt_json():
    ln, _, tab = load_alts()
    if ln is None:
        return None
    ln = ln[ln.decision.fillna("") != "제외"]
    r = ln[ln.rep.astype(bool) | ln.alt.eq("S0-자유")].drop(columns=["length_km"]).merge(
        tab[["axis", "alt", "length_km", "south_km", "tunnel_km", "bridge_km", "run_min_260", "run_min_350",
             "cost_struct_tn"]], on=["axis", "alt"], how="left")
    r.loc[r.part != "북측", "length_km"] = r.loc[r.part != "북측", "south_km"]
    cols = ["axis", "alt", "name", "part", "lam", "via", "length_km", "tunnel_km", "bridge_km", "run_min_260",
            "run_min_350", "cost_struct_tn"]
    return json.loads(r[cols + ["geometry"]].to_json(drop_id=True, na="null"))


def section_list():
    """기존 철도 자리·도로 회랑을 따르는 구간(03b corridor_sections.csv)을 지도에 그릴 꺾은선으로."""
    f = DATA / "corridor_sections.csv"
    if not f.exists():
        return []
    cs, pts, lot = pd.read_csv(f), pd.read_csv(DATA / "adopted_points_100m.csv"), pd.read_csv(DATA / "lot_register.csv")
    out = []
    for ax, g in pts.groupby("axis", sort=False):
        km = g.w_km.cumsum().values
        km = km * lot[lot.axis == ax].km_to.max() / km[-1]
        for kind in ("기존 철도 자리", "도로 회랑"):
            q = cs[(cs.axis == ax) & (cs.kind == kind)].sort_values("km_from")
            runs = []
            for r in q.itertuples():                     # 이어진 구간은 하나로
                if runs and r.km_from - runs[-1][1] < 0.2:
                    runs[-1][1] = r.km_to
                else:
                    runs.append([r.km_from, r.km_to])
            for a, b in runs:
                m = (km >= a) & (km <= b)
                out.append(dict(kind=kind, axis=ax, km_from=round(a, 1), km_to=round(b, 1), c=[[round(y, 5), round(x, 5)] for x, y in zip(g.lon.values[m], g.lat.values[m])]))
    return out


def station_list():
    """북측 경유역: 관리소 가운데 역 구내에 둔 것(03d)에서 뽑는다."""
    f = DATA / "station_register.csv"
    if not f.exists():
        return []
    d = pd.read_csv(f).fillna("")
    return [dict(name=r.name[:-1], line=r.line, km=r.km, lat=r.lat, lon=r.lon, lot_id=r.lot_id, kind=r.kind, arr=r.arr_min, gap=r.gap_prev_km,
                 city=r.city_dist_km) for r in d.itertuples()]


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
                BD=json.loads(bd[["geometry"]].to_json(drop_id=True)), NB=north_border(ne), CNR=china_rail(ne),
                SHS=json.loads((GIS / "south_hsr.geojson").read_text(encoding="utf-8")) if (GIS / "south_hsr.geojson").exists() else None,
                EXR=json.loads((GIS / "existing_rail_kp.geojson").read_text(encoding="utf-8")) if (GIS / "existing_rail_kp.geojson").exists() else None,
                ALT=alt_json(),
                LOTS=json.loads((GIS / "lots.geojson").read_text(encoding="utf-8")) if (GIS / "lots.geojson").exists() else None,
                FAC=json.loads((GIS / "facilities.geojson").read_text(encoding="utf-8")) if (GIS / "facilities.geojson").exists() else None,
                STN=station_list(), SEC=section_list(),
                EXW=json.loads((GIS / "expressway.geojson").read_text(encoding="utf-8")) if (GIS / "expressway.geojson").exists() else None,
                JJ=json.loads((GIS / "jangjin_options.geojson").read_text(encoding="utf-8")) if (GIS / "jangjin_options.geojson").exists() else None,
                PH2=json.loads((GIS / "phase2_lines.geojson").read_text(encoding="utf-8")) if (GIS / "phase2_lines.geojson").exists() else None,
                CITIES=[[n, round(x, 4), round(y, 4)] for n, (x, y) in pts.items()])
    (GIS / "map_data.js").write_text(
        "window.MAPDATA=" + json.dumps(_rnd(data, 5), ensure_ascii=False) + ";\n", encoding="utf-8")
    (GIS / "map_basemap.js").write_text(
        "window.BASEMAP=" + json.dumps(basemap(ne), ensure_ascii=False) + ";\n", encoding="utf-8")
    terrain_files()
    (GIS / "map.html").write_text(HTML, encoding="utf-8")


def north_border(ne):
    """북한–중국·러시아 국경선(Natural Earth 10m 행정경계에서 뽑는다). 지도 표시용."""
    from shapely.geometry import mapping
    kp = ne[ne.ADMIN == "North Korea"].union_all()
    nb = kp.boundary.intersection(ne[ne.ADMIN.isin(["China", "Russia"])].union_all().buffer(0.02)).simplify(0.002)
    return dict(type="FeatureCollection", features=[dict(type="Feature", properties=dict(name="국경(중국·러시아)"), geometry=mapping(nb))])


def china_rail(ne):
    """중국 쪽 기존 철도(OSM railway=rail, 구내선 제외). 받아 둔 OSM 범위(북위 37.4~42.8°, 함북선 북쪽은 43.1°까지) 안만 있다."""
    import gzip
    from shapely.geometry import LineString, mapping
    from shapely.ops import linemerge
    cn = ne[ne.ADMIN == "China"].union_all()
    ways, seen = [], set()
    for f in ("osm_rail.json.gz", "osm_rail_north.json.gz"):
        if not (CACHE / f).exists():
            continue
        with gzip.open(CACHE / f, "rt", encoding="utf-8") as fh:
            for e in json.load(fh)["elements"]:
                t = e.get("tags", {})
                if e["id"] in seen or t.get("railway") != "rail" or t.get("service"):
                    continue
                seen.add(e["id"])
                g = LineString([(p["lon"], p["lat"]) for p in e["geometry"]])
                if cn.contains(g.interpolate(0.5, normalized=True)):
                    ways.append(g)
    m = linemerge(ways).simplify(0.001)
    return dict(type="FeatureCollection", features=[dict(type="Feature", properties=dict(name="중국 기존 철도"), geometry=mapping(m))])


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
    alt_maps(ne, bd)
    alt_tradeoff()
    line_maps(ne, bd)
    html(ne, ref, pk, rx, bd, pts)
    print("maps written")


if __name__ == "__main__":
    main()
