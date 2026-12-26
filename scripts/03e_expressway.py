"""고속도로 선형(v0.3.26, 사용자 결정 2026-12-27): 역 근처에서만 철도와 떨어뜨려 따로 그린다. 나머지는 철도와 나란히(같은 중심선으로 표시).

방법
  역마다 "분리 구간"을 잡는다. 역에서 앞뒤로, 선로가 시가지(시가지 다각형 + 300 m)나 역 둘레(반경 STN_R)를 벗어날 때까지 가고
  거기에 접속 길이(LEAD)를 더한다. 구간이 겹치면 하나로 묶는다.
  분리 구간의 양 끝을 03b와 같은 최소비용 경로(지형 가중 λ, 시가지·역 둘레·수면 칸은 비용 11배)로 잇고 도로 곡선반경을 맞춘다.
  나들목은 분리 선형에서 역에 가장 가까운 점에 하나씩 둔다(역 연결도로는 곧은 거리만 잰다).
  신의주는 종점이라 도로를 신압록강대교 남단으로 보낸다.
  도로의 종단, 터널·교량, 나들목 형식, 기존 도로와의 접속은 다루지 않는다. 사업비 모델(05)은 바꾸지 않고 연장 차이만 따로 적는다.
출력  data/expressway_sections.csv, data/expressway_summary.json, gis/expressway.geojson
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import LineString, Point, mapping, shape
from shapely.ops import substring, unary_union

from common import CACHE, DATA, GIS, METRIC_CRS, WGS84

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("m03b", HERE / "03b_alignment_alternatives.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

STN_R = 800.0            # 역 둘레(역 구내·광장·접근로)로 비워 두는 반경(m)
TOWN_MARGIN = 300.0
GAP_M = 1000.0           # 시가지 사이 틈이 이보다 짧으면 이어진 시가지로 본다
LEAD = 2000.0            # 분리 구간 앞뒤 접속 길이(m)
TAN = 600.0              # 접속부에서 철도와 같은 방향으로 두는 길이(m)
R_ROAD = 710.0           # 도로 곡선반경(m): 설계속도 120 km/h, 편경사 6%일 때 최소 평면곡선반경(도로의 구조·시설 기준에 관한 규칙)
LAM = 0.3
PAD_DEG = 0.14           # 분리 구간 둘레로 격자를 넓히는 폭(도)
YALU_BRIDGE = (124.38536, 40.0412)   # 신압록강대교(조중압록강다리, OSM way 485636800) 남동쪽 끝
END_ROAD = {"신의주역": YALU_BRIDGE}
PAR_OFFSET_M = 33.0      # 나란히 놓는 구간의 도로·철도 중심 간격(표준 단면). 지도에는 같은 선으로 그린다


def main():
    B.RES, B.RELIEF_WIN = 150.0, 9
    pts = pd.read_csv(DATA / "adopted_points_100m.csv", encoding="utf-8-sig")
    stn = pd.read_csv(DATA / "station_register.csv", encoding="utf-8-sig")
    lots = pd.read_csv(DATA / "lot_register.csv", encoding="utf-8-sig")
    dem = B.m03.DEM()
    kp_m = B.to_m(B.kp_polygon())
    ne = gpd.read_file(f"zip://{CACHE}/ne_10m_admin_0_countries.zip")
    built = B.builtup_polygons()
    towns = unary_union(built).buffer(TOWN_MARGIN)
    wf = GIS / "water_corridor.geojson"
    water = list(gpd.GeoSeries([shape(f["geometry"]).buffer(0) for f in json.loads(wf.read_text(encoding="utf-8"))["features"]], crs=WGS84).to_crs(METRIC_CRS)) if wf.exists() else []
    water = [w for w in water if w.area >= B.WATER_MIN_HA * 1e4]
    cont = 1.2
    rows, feats, tot = [], [], {}
    for axis, g in pts.groupby("axis", sort=False):
        line = B.to_m(LineString(list(zip(g.lon, g.lat))))
        Lm = line.length
        S = stn[stn.axis == axis].copy()
        S["pt"] = [B.to_m(Point(x, y)) for x, y in zip(S.lon, S.lat)]
        S["s"] = [line.project(p) for p in S.pt]
        ds = np.arange(0.0, Lm + 1, 100.0)
        P = shapely.points([line.interpolate(d).coords[0] for d in ds])
        in_town = shapely.contains(towns, P)
        zones = []
        for r in S.itertuples():
            inz = in_town | (shapely.distance(r.pt, P) <= STN_R)
            i = int(round(r.s / 100.0))
            lo = hi = i
            gap = int(GAP_M / 100)
            while True:                                  # 앞쪽으로
                nxt = [k for k in range(max(lo - gap, 0), lo) if inz[k]]
                if not nxt:
                    break
                lo = min(nxt)
            while True:
                nxt = [k for k in range(hi + 1, min(hi + gap + 1, len(ds))) if inz[k]]
                if not nxt:
                    break
                hi = max(nxt)
            zones.append([max(ds[lo] - LEAD, 0.0), min(ds[hi] + LEAD, Lm), [r.Index], ds[lo], ds[hi]])
        zones.sort(key=lambda z_: z_[0])
        merged = []
        for z_ in zones:
            if merged and z_[0] <= merged[-1][1] + 2 * TAN:
                merged[-1][1] = max(merged[-1][1], z_[1])
                merged[-1][2] += z_[2]
                merged[-1][4] = max(merged[-1][4], z_[4])
            else:
                merged.append(z_)
        print(f"== {axis}축 {Lm / 1000:.1f} km, 분리 구간 {len(merged)}곳", flush=True)
        cur, add, par_town = 0.0, 0.0, 0.0
        BU = unary_union(built)
        for a, b, names, u0, u1 in merged:
            nm = "·".join(S.loc[n, "name"] for n in names)
            spts = [S.loc[n, "pt"] for n in names]
            end = next((END_ROAD[S.loc[n, "name"]] for n in names if S.loc[n, "name"] in END_ROAD), None)
            a0 = max(a - TAN, 0.0)
            b1 = min(b + TAN, Lm)
            A0, A = line.interpolate(a0).coords[0], line.interpolate(a).coords[0]
            Bp, B1 = line.interpolate(b).coords[0], line.interpolate(b1).coords[0]
            if end is not None:
                E = B.to_m(Point(end))
                Bp = B1 = (E.x, E.y)
            sub = substring(line, a0, b1)
            w_, s_, e_, n_ = gpd.GeoSeries([sub if end is None else unary_union([sub, Point(Bp)])], crs=METRIC_CRS).to_crs(WGS84).total_bounds
            bbox = (w_ - PAD_DEG, s_ - PAD_DEG * 0.8, e_ + PAD_DEG, n_ + PAD_DEG * 0.8)
            land_m = B.to_m(ne.clip((bbox[0] - 0.5, bbox[1] - 0.5, bbox[2] + 0.5, bbox[3] + 0.5)).union_all())
            keep_out = built + [p.buffer(STN_R) for p in spts]
            grid = B.build_grid(dem, bbox, land_m, kp_m, keep_out, water)
            cost = B.cost_grid(grid, LAM)
            mid = B.least_cost_leg(grid, LAM, cost, A, Bp)
            verts = ([A0] if a0 < a else []) + mid + ([B1] if (end is None and b1 > b) else [])
            verts = B.fit_radius(verts, R_ROAD, keep=[verts[0], verts[-1]])
            road = B.fillet(verts, R_ROAD)
            rail_len = (b1 - a0) if end is None else (Lm - a0)
            sep = shapely.distance(sub, shapely.points([road.interpolate(d).coords[0] for d in np.arange(0, road.length, 100.0)]))
            lot = lots[(lots.axis == axis) & (lots.km_from * 1000 <= (u0 + u1) / 2) & (lots.km_to * 1000 >= (u0 + u1) / 2)].iloc[0]
            dkm = (road.length - rail_len) / 1000
            add += dkm
            ics = []
            for n, p in zip(names, spts):
                ic = road.interpolate(road.project(p))
                ics.append((S.loc[n, "name"], ic, ic.distance(p)))
                w = B.to_wgs(ic)
                feats.append(dict(type="Feature", properties=dict(kind="나들목", name=S.loc[n, "name"].replace("역", "") + " 나들목(구상)", station=S.loc[n, "name"], axis=axis, link_km=round(ic.distance(p) / 1000, 1)),
                                  geometry=dict(type="Point", coordinates=[round(w.x, 5), round(w.y, 5)])))
            rows.append(dict(axis=axis, stations=nm, rail_km_from=round(a0 / 1000, 1), rail_km_to=round((a0 + rail_len) / 1000, 1), rail_km=round(rail_len / 1000, 1), road_km=round(road.length / 1000, 1),
                             diff_km=round(dkm, 1), sep_max_km=round(float(sep.max()) / 1000, 1), town_from_km=round(u0 / 1000, 1), town_to_km=round(u1 / 1000, 1),
                             road_in_town_km=round(road.intersection(unary_union(built)).length / 1000, 1), rail_in_town_km=round(sub.intersection(unary_union(built)).length / 1000, 1),
                             ic_link_km=" · ".join(f"{d / 1000:.1f}" for _, _, d in ics), end_at="신압록강대교 남단" if end is not None else "",
                             road_unit_eok=round(float(lot.road_unit_eok), 1), diff_cost_eok=round(dkm * float(lot.road_unit_eok) * cont)))
            print("  ", rows[-1], flush=True)
            if a0 > cur:
                par_town += substring(line, cur, a0).intersection(BU).length / 1000
                feats.append(dict(type="Feature", properties=dict(kind="나란히", axis=axis, name=f"고속도로({axis}축): 철도와 나란히", length_km=round((a0 - cur) / 1000, 1)),
                                  geometry=mapping(B.to_wgs(substring(line, cur, a0)).simplify(0.0002))))
            feats.append(dict(type="Feature", properties=dict(kind="분리", axis=axis, name=f"고속도로({axis}축): {nm} 둘레 분리 구간", stations=nm, length_km=round(road.length / 1000, 1), rail_km=round(rail_len / 1000, 1),
                                                              sep_max_km=rows[-1]["sep_max_km"]), geometry=mapping(B.to_wgs(road).simplify(0.0001))))
            cur = a0 + rail_len
        if cur < Lm:
            par_town += substring(line, cur, Lm).intersection(BU).length / 1000
            feats.append(dict(type="Feature", properties=dict(kind="나란히", axis=axis, name=f"고속도로({axis}축): 철도와 나란히", length_km=round((Lm - cur) / 1000, 1)),
                              geometry=mapping(B.to_wgs(substring(line, cur, Lm)).simplify(0.0002))))
        R_ = [r for r in rows if r["axis"] == axis]
        tot[axis] = dict(rail_km=round(Lm / 1000, 1), road_km=round(float(Lm / 1000 + add), 1), diff_km=round(float(add), 1), split_n=len(R_), split_road_km=round(float(sum(r["road_km"] for r in R_)), 1),
                         split_rail_km=round(float(sum(r["rail_km"] for r in R_)), 1), parallel_km=round(float(Lm / 1000 - sum(r["rail_km"] for r in R_)), 1), diff_cost_eok=int(sum(r["diff_cost_eok"] for r in R_)), parallel_in_town_km=round(par_town, 1))
        print("  합계", tot[axis], flush=True)
    pd.DataFrame(rows).to_csv(DATA / "expressway_sections.csv", index=False, encoding="utf-8-sig")
    (DATA / "expressway_summary.json").write_text(json.dumps(dict(axes=tot, stn_r_m=STN_R, lead_m=LEAD, r_road_m=R_ROAD, lam=LAM, town_margin_m=TOWN_MARGIN, par_offset_m=PAR_OFFSET_M, contingency=cont - 1), ensure_ascii=False, indent=1), encoding="utf-8")
    (GIS / "expressway.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=feats), ensure_ascii=False), encoding="utf-8")
    print("expressway written")


if __name__ == "__main__":
    main()
