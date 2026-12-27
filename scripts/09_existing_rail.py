"""기존 철도노선(북측)을 지도 표시용 GeoJSON으로 바꾼다(v0.3.23).

입력  data/KoreaRailroad_Ver2021.04.kmz — "KOREA RAILROAD DB Ver 2021.04", Zermoth(https://zermoth.net/).
      사용자가 넣은 자료다. 커뮤니티 자료이고 올려도 된다는 사용자 확인에 따라 v0.3.29부터 원본을 저장소와 사이트에 올린다.
출력  gis/existing_rail_kp.geojson — DPRK 영업선의 국철·전용선을 노선 이름별로 묶고 단순화한 선(표시용, 계산에는 쓰지 않는다)
      gis/south_hsr.geojson — ROK 국철 가운데 고속선(경부고속선·호남고속선·수서평택선), 표시용(v0.3.25)
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict

from shapely.geometry import LineString, mapping
from shapely.ops import linemerge

from common import DATA, GIS

SRC = DATA / "KoreaRailroad_Ver2021.04.kmz"
NS = "{http://www.opengis.net/kml/2.2}"
KEEP = ("국철", "전용선")
TOL = 0.0003


def folder(el, name):
    return next(f for f in el.findall(NS + "Folder") if f.findtext(NS + "name") == name)


def main():
    if not SRC.exists():
        print(f"{SRC.name} 없음: 건너뜀")
        return
    with zipfile.ZipFile(SRC) as z:
        doc = ET.fromstring(z.read("doc.kml")).find(NS + "Document")
    live = folder(folder(folder(doc, "Path"), "DPRK"), "영업선")
    groups = defaultdict(list)
    for cls in KEEP:
        for sub in folder(live, cls).findall(NS + "Folder"):
            name = sub.findtext(NS + "name") or ""
            for c in sub.iter(NS + "coordinates"):
                pts = [tuple(map(float, t.split(",")[:2])) for t in (c.text or "").split()]
                if len(pts) >= 2:
                    groups[(cls, name)].append(LineString(pts))
    feats, km = [], defaultdict(float)
    for (cls, name), lines in sorted(groups.items()):
        g = linemerge(lines).simplify(TOL)
        feats.append(dict(type="Feature", properties=dict(cls=cls, name=name), geometry=json.loads(json.dumps(mapping(g), default=float))))
        km[cls] += sum(ln.length for ln in lines) * 95.0          # 도 → km 어림(북위 40° 부근), 화면 출력용
    def rnd(o):
        return [rnd(x) for x in o] if isinstance(o[0], (list, tuple)) else [round(o[0], 5), round(o[1], 5)]

    for f in feats:
        f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"])
    hs = []
    for sub in folder(folder(folder(folder(doc, "Path"), "ROK"), "국철"), "고속선").findall(NS + "Folder"):
        lines = [LineString(pts) for c in sub.iter(NS + "coordinates") if len(pts := [tuple(map(float, t.split(",")[:2])) for t in (c.text or "").split()]) >= 2]
        g = json.loads(json.dumps(mapping(linemerge(lines).simplify(TOL)), default=float))
        g["coordinates"] = rnd(g["coordinates"])
        hs.append(dict(type="Feature", properties=dict(cls="고속선", name=sub.findtext(NS + "name") or ""), geometry=g))
    (GIS / "south_hsr.geojson").write_text(json.dumps(dict(type="FeatureCollection", source="KOREA RAILROAD DB Ver 2021.04 by Zermoth (https://zermoth.net/)", features=hs), ensure_ascii=False), encoding="utf-8")
    print("south_hsr.geojson:", [f["properties"]["name"] for f in hs])
    out = GIS / "existing_rail_kp.geojson"
    out.write_text(json.dumps(dict(type="FeatureCollection", source="KOREA RAILROAD DB Ver 2021.04 by Zermoth (https://zermoth.net/)", features=feats), ensure_ascii=False), encoding="utf-8")
    print(f"{out.name}: 노선 {len(feats)}개, {out.stat().st_size / 1024:.0f} KB, 대략 " + ", ".join(f"{k} {v:,.0f} km" for k, v in km.items()))


if __name__ == "__main__":
    main()
