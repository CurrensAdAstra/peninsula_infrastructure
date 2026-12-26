"""채택 선형 주변의 호수·저수지·넓은 하천 수면(OSM natural=water, landuse=reservoir)을 받아 둔다.

역·변전소·관리소 자리가 물 위에 놓이지 않게 03d에서 쓴다. 선형에서 BUFFER_M 안에 걸치는 수면만 받는다.

입력  data/adopted_points_100m.csv
출력  gis/water_corridor.geojson (© OpenStreetMap contributors, ODbL 1.0)
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

import pandas as pd
from shapely.geometry import LineString, mapping
from shapely.ops import polygonize, unary_union

from common import DATA, GIS

BUFFER_M = 3000
STEP = 10            # 100 m 측점을 1 km 간격으로 솎는다
CHUNK = 40           # 질의 하나에 넣는 점 수(공용 서버 시간 제한 안에 들도록 작게)
URLS = ["https://overpass.kumi.systems/api/interpreter", "https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
UA = "infra-concept-plan/0.3"


def query(coords):
    line = ",".join(f"{la:.4f},{lo:.4f}" for la, lo in coords)
    q = (f'[out:json][timeout:120];(way["natural"="water"](around:{BUFFER_M},{line});relation["natural"="water"](around:{BUFFER_M},{line});'
         f'way["landuse"="reservoir"](around:{BUFFER_M},{line});relation["landuse"="reservoir"](around:{BUFFER_M},{line}););out geom;')
    for k in range(4):
        req = urllib.request.Request(URLS[k % len(URLS)], data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)["elements"]
        except Exception as e:                       # 혼잡하면 다른 서버로
            print("  retry", k, e)
            time.sleep(3 * (k + 1))
    if len(coords) > 6:                              # 그래도 안 되면 구간을 반으로 나눠 다시 묻는다
        h = len(coords) // 2
        return query(coords[:h + 1]) + query(coords[h:])
    raise SystemExit("Overpass 응답 없음")


def polys(el):
    if el["type"] == "way":
        g = [(p["lon"], p["lat"]) for p in el.get("geometry", [])]
        return list(polygonize([LineString(g)])) if len(g) >= 4 and g[0] == g[-1] else []
    outer = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in el.get("members", []) if m.get("role") != "inner" and len(m.get("geometry", [])) >= 2]
    inner = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in el.get("members", []) if m.get("role") == "inner" and len(m.get("geometry", [])) >= 2]
    o = unary_union(list(polygonize(unary_union(outer)))) if outer else None
    if o is None or o.is_empty:
        return []
    if inner:
        i = unary_union(list(polygonize(unary_union(inner))))
        o = o.difference(i)
    return [o]


def main():
    pts = pd.read_csv(DATA / "adopted_points_100m.csv")
    seen, feats = set(), []
    for axis, g in pts.groupby("axis", sort=False):
        c = list(zip(g.lat.values[::STEP], g.lon.values[::STEP]))
        for k in range(0, len(c), CHUNK):
            els = query(c[max(0, k - 1):k + CHUNK])
            for el in els:
                key = (el["type"], el["id"])
                if key in seen:
                    continue
                seen.add(key)
                t = el.get("tags", {})
                for p in polys(el):
                    if p.is_empty:
                        continue
                    feats.append(dict(type="Feature", properties=dict(osm_type=el["type"], osm_id=el["id"], water=t.get("water", t.get("landuse", "")),
                                                                      name=t.get("name:ko", t.get("name", ""))), geometry=mapping(p)))
            print(f"  {axis} {k}/{len(c)} → 누적 {len(feats)}")
            time.sleep(1)
    (GIS / "water_corridor.geojson").write_text(json.dumps(dict(type="FeatureCollection", name="water_corridor", features=feats), ensure_ascii=False), encoding="utf-8")
    print(f"water_corridor.geojson: {len(feats)}개 수면")


if __name__ == "__main__":
    main()
