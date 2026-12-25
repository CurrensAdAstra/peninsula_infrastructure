"""OSM 철도·도로망에서 구간별 '참조 선형'을 만든다.

참조 선형 = 기존 OSM 선로/도로를 따라 시점역→종점역 최단경로.
신규 시공선형이 아니라 지형상 성립하는 기존 통로의 연장·위치를 파악하기 위한 기준선이다.

산출:
  gis/reference_alignments.geojson   구간별 철도·도로 참조 선형
  gis/border_kp.geojson              남북 경계(OSM KP 행정경계에서 추출한 육상 경계선)
  data/segments.csv              구간별 연장 비교(v0.1 계획, 직선, OSM 철도, OSM 도로, 남측 연장)
"""
from __future__ import annotations

import gzip
import json
import math
from collections import defaultdict

import geopandas as gpd
import networkx as nx
import pandas as pd
from shapely.geometry import LineString, MultiLineString, Point, shape
from shapely.ops import linemerge, polygonize, unary_union

from common import CACHE, DATA, GIS, METRIC_CRS, SEGMENTS, WGS84, OSM_ATTRIBUTION


def load(name):
    with gzip.open(CACHE / f"osm_{name}.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)["elements"]


def hav_m(lon1, lat1, lon2, lat2):
    R = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


# ---------------------------------------------------------------- 경로 그래프
def build_graph(ways, keep, penalty=lambda t: 1.0):
    G = nx.Graph()
    coords = {}
    for w in ways:
        t = w.get("tags", {})
        if not keep(t):
            continue
        nodes, geom = w["nodes"], w["geometry"]
        pen = penalty(t)
        name = t.get("name:ko") or t.get("name") or t.get("ref") or ""
        for (a, ga), (b, gb) in zip(zip(nodes, geom), zip(nodes[1:], geom[1:])):
            coords[a] = (ga["lon"], ga["lat"])
            coords[b] = (gb["lon"], gb["lat"])
            d = hav_m(ga["lon"], ga["lat"], gb["lon"], gb["lat"])
            if G.has_edge(a, b) and G[a][b]["w"] <= d * pen:
                continue
            G.add_edge(a, b, w=d * pen, d=d, name=name, kind=t.get("railway") or t.get("highway"))
    return G, coords


GAP_NAME = "(OSM 공백 보간)"


def bridge_gaps(G, coords, max_m=4000.0, factor=1.5):
    """연결요소가 다른 막다른 노드 사이를 직선 연결한다(예: DMZ 내 OSM 미기재 구간).

    같은 연결요소 내부에는 연결선을 만들지 않으므로 기존 망의 지름길은 생기지 않는다.
    """
    import numpy as np
    from shapely.strtree import STRtree

    comp = {}
    for i, cc in enumerate(nx.connected_components(G)):
        for n in cc:
            comp[n] = i
    nodes = list(G.nodes)
    # 근사 평면좌표(m)
    lat0 = 39.0
    kx, ky = 111320 * math.cos(math.radians(lat0)), 110540
    pts = [Point(coords[n][0] * kx, coords[n][1] * ky) for n in nodes]
    tree = STRtree(pts)
    added = 0
    for n in nodes:
        if G.degree(n) != 1:
            continue
        p = Point(coords[n][0] * kx, coords[n][1] * ky)
        idx = tree.query(p.buffer(max_m))
        best, bd = None, max_m
        for j in idx:
            m = nodes[j]
            if comp[m] == comp[n]:
                continue
            d = hav_m(*coords[n], *coords[m])
            if d < bd:
                best, bd = m, d
        if best is not None and not G.has_edge(n, best):
            G.add_edge(n, best, w=bd * factor, d=bd, name=GAP_NAME, kind="gap")
            added += 1
    return added


def nearest_node(G, coords, lon, lat):
    best, bd = None, 1e18
    for n in G.nodes:
        x, y = coords[n]
        d = (x - lon) ** 2 + ((y - lat) * 1.0) ** 2
        if d < bd:
            best, bd = n, d
    return best, hav_m(lon, lat, *coords[best])


def route(G, coords, a, b):
    path = nx.shortest_path(G, a, b, weight="w")
    line = LineString([coords[n] for n in path])
    by_name = defaultdict(float)
    for u, v in zip(path, path[1:]):
        e = G[u][v]
        by_name[e["name"] or "(무명)"] += e["d"]
    return line, dict(by_name)


# ---------------------------------------------------------------- 남북 경계
def kp_polygon():
    rel = load("border")[0]
    lines = []
    for m in rel["members"]:
        if m["type"] == "way" and m.get("role") in ("outer", "") and "geometry" in m:
            lines.append(LineString([(g["lon"], g["lat"]) for g in m["geometry"]]))
    polys = list(polygonize(unary_union(lines)))
    return unary_union(polys)


def build_rail_graph():
    """철도 그래프: 운영(rail)·건설중(construction)·폐선(disused, 가중 1.5).

    군용 선로·협궤는 제외, 역 구내선(yard/siding 등)은 연결성 확보용으로 가중 1.3.
    """
    def keep_rail(t):
        if t.get("usage") == "military":
            return False
        return t.get("railway") in ("rail", "construction", "disused")

    def pen_rail(t):
        p = {"rail": 1.0, "construction": 1.05, "disused": 1.5}[t.get("railway")]
        return p * (1.3 if t.get("service") else 1.0)

    RG, rc = build_graph(load("rail"), keep_rail, pen_rail)
    added = bridge_gaps(RG, rc)
    return RG, rc, added


def build_road_graph(prefer_ref=None, bonus=0.85):
    """도로 그래프: 고속·간선·주요 도로. prefer_ref(예: "AH6")가 주어지면 해당 노선번호 도로를 가중 bonus로 우선."""
    def keep_road(t):
        return t.get("highway") in ("motorway", "trunk", "primary", "motorway_link", "trunk_link")

    def pen_road(t):
        # 고속·간선 우선(동일 거리라면 고속도로 선택), primary는 소폭 가중
        p = {"motorway": 1.0, "motorway_link": 1.0, "trunk": 1.0, "trunk_link": 1.0,
             "primary": 1.1}[t["highway"]]
        if prefer_ref and prefer_ref in [r.strip() for r in (t.get("ref") or "").replace(",", ";").split(";")]:
            p *= bonus
        return p

    DG, dc = build_graph(load("road"), keep_road, pen_road)
    added = bridge_gaps(DG, dc, max_m=6000.0)
    # 수동 보간: 남북 도로망이 서부(판문점)에서 이미 하나로 이어져 있어 자동 보간이
    # 적용되지 않는 동해선 도로 DMZ 구간(남측 7번 국도 북단 ↔ 북측 원산–금강산 고속도로 남단)
    MANUAL_ROAD_GAPS = [((128.3559, 38.6139), (128.3422, 38.6292))]
    for p, q in MANUAL_ROAD_GAPS:
        u, _ = nearest_node(DG, dc, *p)
        v, _ = nearest_node(DG, dc, *q)
        d = hav_m(*dc[u], *dc[v])
        DG.add_edge(u, v, w=d * 1.5, d=d, name=GAP_NAME, kind="gap")
    return DG, dc, added


def main():
    stations = {e["id"]: e for e in load("stations")}
    places = load("places")

    RG, rc, added = build_rail_graph()
    print(f"rail graph: {RG.number_of_nodes()} nodes, {RG.number_of_edges()} edges, gap links +{added}")

    # 시종점: OSM 역 노드 (속초는 역이 없어 도시 중심점 사용)
    ANCHOR_STATION = {
        "서울": 5772099311, "개성": 14472624311, "평양": 32539105, "신의주": 2283935456,
        "원산": 2927856756, "함흥": 1918920175, "청진": 1994158759, "라선": 1847090508,
    }
    city = {}
    for e in places:
        n = e["tags"].get("name:ko") or e["tags"].get("name")
        city.setdefault(n, (e["lon"], e["lat"]))
    ANCHOR_POINT = {"속초": city.get("속초시") or city.get("속초") or (128.5918, 38.2070)}

    def anchor(name):
        if name in ANCHOR_STATION:
            s = stations[ANCHOR_STATION[name]]
            return (s["lon"], s["lat"]), f"OSM 역 {s['tags'].get('name')}"
        return ANCHOR_POINT[name], "도시 중심점"

    DG, dc, added = build_road_graph()
    print(f"road graph: {DG.number_of_nodes()} nodes, {DG.number_of_edges()} edges, gap links +{added}")

    kp = kp_polygon()
    kp_m = gpd.GeoSeries([kp], crs=WGS84).to_crs(METRIC_CRS).iloc[0]

    feats, rows = [], []
    for seg_id, axis, segname, plan_km, npk, a, b in SEGMENTS:
        (pa, la), (pb, lb) = anchor(a), anchor(b)
        straight = hav_m(*pa, *pb) / 1000
        rec = dict(seg_id=seg_id, axis=axis, segment=segname, plan_km_v01=plan_km,
                   packages=npk, straight_km=round(straight, 1),
                   start_anchor=la, end_anchor=lb)
        for mode, G, cc in (("rail", RG, rc), ("road", DG, dc)):
            na, da = nearest_node(G, cc, *pa)
            nb, db = nearest_node(G, cc, *pb)
            line, by_name = route(G, cc, na, nb)
            lm = gpd.GeoSeries([line], crs=WGS84).to_crs(METRIC_CRS).iloc[0]
            km = lm.length / 1000
            south_km = lm.difference(kp_m).length / 1000
            top = sorted(by_name.items(), key=lambda x: -x[1])[:4]
            comp = "; ".join(f"{n} {d/1000:.0f}km" for n, d in top)
            rec[f"{mode}_gap_km"] = round(by_name.get(GAP_NAME, 0) / 1000, 1)
            rec[f"{mode}_km"] = round(km, 1)
            rec[f"{mode}_south_km"] = round(south_km, 1)
            rec[f"{mode}_snap_m"] = round(max(da, db))
            rec[f"{mode}_lines"] = comp
            feats.append(dict(
                type="Feature",
                properties=dict(seg_id=seg_id, segment=segname, axis=axis, mode=mode,
                                length_km=round(km, 1), south_km=round(south_km, 1), gap_km=rec[f"{mode}_gap_km"],
                                composition=comp, kind="reference_alignment",
                                warning="기존 OSM 선로·도로를 따른 참조 선형. 신규 시공선형·공구 경계 아님.",
                                source=OSM_ATTRIBUTION),
                geometry=json.loads(gpd.GeoSeries([line.simplify(0.00005)]).to_json())["features"][0]["geometry"],
            ))
            print(f"{seg_id} {segname} {mode}: {km:.1f} km (남측 {south_km:.1f}), snap {max(da,db):.0f} m | {comp}")
        rec["rail_detour"] = round(rec["rail_km"] / straight, 2)
        rows.append(rec)

    fc = dict(type="FeatureCollection", name="reference_alignments",
              attribution=OSM_ATTRIBUTION, features=feats)
    # 좌표 소수 5자리(약 1 m)로 정리
    def rnd(o):
        if isinstance(o, float):
            return round(o, 5)
        if isinstance(o, list):
            return [rnd(x) for x in o]
        if isinstance(o, dict):
            return {k: rnd(v) for k, v in o.items()}
        return o
    (GIS / "reference_alignments.geojson").write_text(
        json.dumps(rnd(fc), ensure_ascii=False), encoding="utf-8")

    # 남북 육상 경계선(KP 폴리곤 경계 중 위도 38.9 이하 + 경도 126~129, 즉 군사분계선 부근만)
    bnd = kp.boundary
    clip = gpd.GeoSeries([bnd], crs=WGS84).clip((126.0, 37.6, 128.37, 38.75)).iloc[0]
    gpd.GeoDataFrame({"name": ["남북 경계(OSM 행정경계)"], "source": [OSM_ATTRIBUTION]},
                     geometry=[clip], crs=WGS84).to_file(GIS / "border_kp.geojson", driver="GeoJSON")

    df = pd.DataFrame(rows)
    df.to_csv(DATA / "segments.csv", index=False, encoding="utf-8-sig")
    print(df[["seg_id", "segment", "plan_km_v01", "straight_km", "rail_km", "rail_south_km",
              "road_km", "road_south_km", "rail_detour"]].to_string())
    print("totals: plan", df.plan_km_v01.sum(), "rail", round(df.rail_km.sum(), 1),
          "rail_south", round(df.rail_south_km.sum(), 1), "road", round(df.road_km.sum(), 1))


if __name__ == "__main__":
    main()
