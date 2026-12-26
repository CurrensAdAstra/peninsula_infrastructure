"""OSM Overpass API에서 민간 기반시설 레이어를 내려받아 캐시한다.

수집 대상: 철도(운영·건설·계획·폐선), 주요 도로(motorway/trunk/primary),
하천(waterway=river), 역, 도시·읍, 남북 경계(행정경계 admin_level=2).
군사시설 등 민간 계획과 무관한 레이어는 수집하지 않는다.

사용: PI_CACHE=<캐시경로> python scripts/01_fetch_osm.py
"""
from __future__ import annotations

import gzip
import json
import sys
import time

import requests

from common import BBOX, CACHE, USER_AGENT

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
S, W, N, E = BBOX
BB = f"({S},{W},{N},{E})"

QUERIES = {
    "rail": f"""
[out:json][timeout:600];
way["railway"~"^(rail|construction|proposed|disused|narrow_gauge)$"]{BB};
out body geom;""",
    "road": f"""
[out:json][timeout:600];
way["highway"~"^(motorway|trunk|primary|motorway_link|trunk_link)$"]{BB};
out body geom;""",
    "river": f"""
[out:json][timeout:600];
way["waterway"="river"]{BB};
out tags geom;""",
    "stations": f"""
[out:json][timeout:300];
node["railway"~"^(station|halt)$"]{BB};
out body;""",
    "places": f"""
[out:json][timeout:300];
node["place"~"^(city|town)$"]{BB};
out body;""",
    "builtup": f"""
[out:json][timeout:600];
(way["landuse"="residential"]{BB};relation["landuse"="residential"]{BB};);
out geom;""",
    "border": """
[out:json][timeout:600];
rel["ISO3166-1"="KP"]["admin_level"="2"];
out body geom;""",
}


def fetch(name: str, query: str) -> None:
    out = CACHE / f"osm_{name}.json.gz"
    if out.exists():
        print(f"[skip] {out.name} (cached)")
        return
    last = None
    for ep in ENDPOINTS:
        for attempt in range(3):
            try:
                t0 = time.time()
                r = requests.post(ep, data={"data": query},
                                  headers={"User-Agent": USER_AGENT}, timeout=900)
                if r.status_code == 200:
                    js = r.json()
                    with gzip.open(out, "wt", encoding="utf-8") as f:
                        json.dump(js, f, ensure_ascii=False)
                    print(f"[ok] {name}: {len(js.get('elements', []))} elements, "
                          f"{len(r.content)/1e6:.1f} MB, {time.time()-t0:.0f}s, {ep}")
                    return
                last = f"HTTP {r.status_code}: {r.text[:200]}"
            except Exception as e:  # 네트워크 오류 재시도
                last = repr(e)
            print(f"[retry] {name} {ep} #{attempt+1}: {last}")
            time.sleep(20 * (attempt + 1))
    sys.exit(f"[fail] {name}: {last}")


if __name__ == "__main__":
    names = sys.argv[1:] or list(QUERIES)
    for n in names:
        fetch(n, QUERIES[n])
        time.sleep(5)  # 공용 서버 부하 완화
