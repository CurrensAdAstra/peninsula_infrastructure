"""2단계(장기계획) 구상선: 평양–원산 화물선, 중앙 내륙 화물선, 개마고원 일반열차 접속.

사용자 결정(2026-12-26)
  1. 평양–원산: 화물 위주, 최대한 직진
  2. 중간 세로 축: 화물 위주, 최대한 직진
  3. 개마고원은 일반열차로 접속할 수 있어야 한다
  4. 장기계획이다(1단계 기본 사업비·공구·일정에 넣지 않는다)

방법은 03b의 직선화 대안(S)과 같다: 300 m 격자 최소비용 경로 → 원곡선 맞춤 → DEM 종단(화물 12.5‰) → 터널·교량 후보.
"최대한 직진"이므로 지형 가중 λ=0을 채택값으로 하고 λ=0.3, 1을 비교로 남긴다. 시가지 가중은 1단계와 같다.
수면 자료(01b)는 1단계 선형 둘레만 있어 여기서는 쓰지 않는다.

출력  data/phase2_lines.csv, data/phase2_tunnels.csv, data/phase2_summary.json, gis/phase2_lines.geojson
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import LineString, Point, mapping
from shapely.ops import substring, unary_union

from common import CACHE, DATA, GIS, METRIC_CRS

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("m03b", HERE / "03b_alignment_alternatives.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

WGS84 = "EPSG:4326"
GRADE = "f"                         # 화물 위주: 최대 기울기 12.5‰
LAMS = [0.0, 0.3, 1.0]              # 0 = 최대한 직진(채택), 나머지는 비교
ADOPT = 0.0
BBOX = (125.3, 38.1, 127.9, 41.4)
LONG_TUNNEL_KM = 10.0               # 이보다 긴 터널 후보에는 KDI 단가(NATM, 10 km 미만)를 쓸 수 없다
V_FREIGHT = 100.0                   # 화물열차 평균 운행속도 가정(km/h): 소요시간 어림에만 쓴다

# OSM 역 노드(1단계에 없는 것)
EXTRA = {"세길": 2498834837, "백마고지": 1939806959, "평강": 1974906192, "강계": 1906055052, "만포": 2088193237,
         "혜산": 4252336537, "길주": 2310180007}
LINES = [
    dict(code="P2-A", name="평양–원산 화물선", via=["력포", "세길"],
         ends="력포(평부선, 평양 남동쪽 외곽) – 세길(강원선, 원산 북서쪽 외곽)",
         note="두 끝은 도시 바깥의 기존선 역이다. 도시 안과 항만은 기존선으로 들어간다."),
    dict(code="P2-B", name="중앙 내륙 화물선", via=["MDL", "평강", "강계", "만포"],
         ends="군사분계선(경원선 철원–평강) – 평강 – 강계 – 만포(중국 지안 맞은편)",
         note="남쪽은 경원선(서울–철원)으로 잇는다. 평양–원산 화물선과는 가로지르는 자리에서 만난다."),
]
# 개마고원 접속: 기존 일반철도(표준궤)를 고쳐 쓴다. 새 선로는 그리지 않는다
ACCESS = [
    dict(code="P2-C1", name="북부내륙선(만포–혜산)", via=["만포", "혜산"], link="중앙 내륙 화물선과 만포에서 만남"),
    dict(code="P2-C2", name="백두산청년선(혜산–길주)", via=["혜산", "길주"], link="동해선 축·평라선과 길주에서 만남"),
]


def main():
    B.STATION.update(EXTRA)
    st = B.stations()
    st_m = {k: B.to_m(Point(v)) for k, v in st.items()}
    kp_m = B.to_m(B.kp_polygon())
    ne = gpd.read_file(f"zip://{CACHE}/ne_10m_admin_0_countries.zip")
    hyr = B.m03.load_hydrorivers()
    hyr_m = hyr.to_crs(METRIC_CRS)
    osm_riv = B.m03.load_osm_rivers()
    osm = (osm_riv, osm_riv.to_crs(METRIC_CRS))
    dem = B.m03.DEM()
    built = B.builtup_polygons()
    towns = unary_union(built)
    w, s, e, n = BBOX
    land_m = B.to_m(ne.clip((w - 0.5, s - 0.5, e + 0.5, n + 0.5)).union_all())
    grid = B.build_grid(dem, BBOX, land_m, kp_m, built, None)
    # 군사분계선: 경원선 백마고지–평강을 곧게 이은 선이 경계와 만나는 점
    gw = LineString([st_m["백마고지"], st_m["평강"]])
    mdl = gw.interpolate(B.first_crossing(gw, kp_m))
    st_m["MDL"] = mdl
    places = [(e_.get("tags", {}).get("name", ""), B.to_m(Point(e_["lon"], e_["lat"]))) for e_ in B.m02.load("places")
              if e_.get("tags", {}).get("place") in ("city", "town") and e_.get("tags", {}).get("name")]

    def near(pt):
        nm, d = min(((nm, p.distance(pt)) for nm, p in places), key=lambda x: x[1])
        return nm, d / 1000

    rows, trows, feats, geom = [], [], [], {}
    for ln in LINES:
        nodes = [(k, (st_m[k].x, st_m[k].y)) for k in ln["via"]]
        direct = sum(Point(a[1]).distance(Point(b[1])) for a, b in zip(nodes, nodes[1:])) / 1000
        for lam in LAMS:
            line, legs = B.straight_line(grid, lam, nodes, B.R_FILLET)
            evs = [B.evaluate_leg(g, dem, hyr, hyr_m, osm) for _, g in legs]
            a = B.aggregate(evs)
            off, tun = 0.0, []
            for (lg, _), ev in zip(legs, evs):
                tun += [(lg, off + t0, off + t1, L, d) for t0, t1, L, d in ev[f"runs_{GRADE}"]["터널 후보"]]
                off += ev["length_km"]
            tl = [t[3] for t in tun]
            row = dict(code=ln["code"], name=ln["name"], lam=lam, adopted=lam == ADOPT, ends=ln["ends"],
                       length_km=round(a["length_km"], 1), direct_km=round(direct, 1), detour=round(a["length_km"] / direct, 3),
                       terrain_mount=round(a["terrain_산지"], 3), tunnel_km=round(a[f"tunnel_km_{GRADE}"], 1), bridge_km=round(a[f"bridge_km_{GRADE}"], 1),
                       n_tunnel=len(tl), longest_tunnel_km=round(max(tl, default=0.0), 1),
                       n_tunnel_ge10=sum(x >= LONG_TUNNEL_KM for x in tl), tunnel_ge10_km=round(sum(x for x in tl if x >= LONG_TUNNEL_KM), 1),
                       x_large=a["x_large"], x_medium=a["x_medium"], town_km=round(line.intersection(towns).length / 1000, 1),
                       cost_civil_tn=round(B.cost_structure(a, GRADE), 2), cost_terrain_tn=round(B.cost_terrain(a), 2),
                       freight_min=round(a["length_km"] / V_FREIGHT * 60), note=ln["note"])
            rows.append(row)
            print(f"  {ln['code']} λ={lam}: {row['length_km']} km(직선 {row['direct_km']}) 터널 {row['tunnel_km']} 교량 {row['bridge_km']} 최장 {row['longest_tunnel_km']} "
                  f"10km+ {row['n_tunnel_ge10']}곳 노반 {row['cost_civil_tn']}조 지형단가 {row['cost_terrain_tn']}조 시가지 {row['town_km']} km")
            if lam == ADOPT:
                geom[ln["code"]] = line
                trows += [dict(code=ln["code"], leg=lg, from_km=round(t0, 1), to_km=round(t1, 1), length_km=round(L, 1), cover_max_m=round(d)) for lg, t0, t1, L, d in tun]
            feats.append(dict(type="Feature", properties=dict(code=ln["code"], name=ln["name"], lam=lam, adopted=lam == ADOPT, kind="화물선(신설 구상)",
                                                              length_km=row["length_km"], tunnel_km=row["tunnel_km"], bridge_km=row["bridge_km"]),
                              geometry=mapping(B.to_wgs(line).simplify(0.0003))))
    # 개마고원 접속: 기존선 경로와 연장
    RG, rc, _ = B.m02.build_rail_graph()
    acc = []
    for a_ in ACCESS:
        g = B.graph_route(RG, rc, st, a_["via"])
        z = dem.sample(*[np.array(v) for v in zip(*[B.to_wgs(g.interpolate(d)).coords[0] for d in np.arange(0, g.length, 500.0)])])
        acc.append(dict(code=a_["code"], name=a_["name"], length_km=round(g.length / 1000, 1), elev_max_m=round(float(np.nanmax(z))), link=a_["link"]))
        feats.append(dict(type="Feature", properties=dict(code=a_["code"], name=a_["name"], lam=None, adopted=True, kind="기존선 개량(일반열차)", length_km=acc[-1]["length_km"]),
                          geometry=mapping(B.to_wgs(g).simplify(0.0003))))
        print(f"  {a_['code']} {a_['name']}: {acc[-1]['length_km']} km, 최고 {acc[-1]['elev_max_m']} m")
    # 두 화물선이 만나는 자리
    x = geom["P2-A"].intersection(geom["P2-B"])
    xp = x if x.geom_type == "Point" else (list(x.geoms)[0] if not x.is_empty else None)
    cross = None
    if xp is not None:
        nm, d = near(xp)
        wp = B.to_wgs(xp)
        cross = dict(lon=round(wp.x, 4), lat=round(wp.y, 4), a_km=round(geom["P2-A"].project(xp) / 1000, 1), b_km=round(geom["P2-B"].project(xp) / 1000, 1), near=nm, near_km=round(d, 1))
        feats.append(dict(type="Feature", properties=dict(code="P2-X", name="두 화물선이 만나는 자리", kind="분기점"), geometry=mapping(wp)))
    for k, (lo, la) in {k: st[k] for k in ("력포", "세길", "평강", "강계", "만포", "혜산", "길주")}.items():
        feats.append(dict(type="Feature", properties=dict(code="P2-N", name=k, kind="접속역"), geometry=dict(type="Point", coordinates=[round(lo, 5), round(la, 5)])))
    mw = B.to_wgs(mdl)
    pd.DataFrame(rows).to_csv(DATA / "phase2_lines.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(trows).to_csv(DATA / "phase2_tunnels.csv", index=False, encoding="utf-8-sig")
    (GIS / "phase2_lines.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=feats), ensure_ascii=False), encoding="utf-8")
    (DATA / "phase2_summary.json").write_text(json.dumps(dict(grade_permil=12.5, lam_adopted=ADOPT, access=acc, cross=cross, mdl=[round(mw.x, 4), round(mw.y, 4)],
                                                              long_tunnel_km=LONG_TUNNEL_KM, v_freight=V_FREIGHT), ensure_ascii=False, indent=1), encoding="utf-8")
    print("phase2 written")


if __name__ == "__main__":
    main()
