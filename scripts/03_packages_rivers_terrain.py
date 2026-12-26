"""참조 철도 선형 위에서 공구 등분, 하천 교차 후보, 지형 분류를 산출한다.

입력: gis/reference_alignments.geojson (02 단계), OSM 하천 캐시, HydroRIVERS v1.0 아시아,
      Copernicus GLO-90 DEM(원격 COG 판독, 디스크 저장 없음)
산출:
  gis/packages.geojson, gis/river_crossings.geojson
  data/package_register.csv (v0.2), data/river_crossings.csv, data/segments.csv(열 추가)

모든 결과는 '선별(screening)' 값이다. 교량·암거 수량이나 공구 경계로 확정하지 않는다.
"""
from __future__ import annotations

import gzip
import json
import math
import os
from collections import defaultdict

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
from shapely.geometry import LineString, Point
from shapely.ops import substring

from common import BBOX, CACHE, DATA, GIS, METRIC_CRS, OSM_ATTRIBUTION, SEGMENTS, USER_AGENT, WGS84

HYRIV_URL = "https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_as_shp.zip"
DEM_URL = ("https://copernicus-dem-90m.s3.amazonaws.com/"
           "Copernicus_DSM_COG_30_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM/"
           "Copernicus_DSM_COG_30_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM.tif")

# 하천 규모 구분(상류 유역면적 km²) — 선별용 가정
RIVER_CLASS = [(1000, "대하천"), (100, "중하천"), (0, "소하천")]
# 지형 구분(참조선 ±1 km, 1 km 구간 내 기복 m) — 선별용 가정
TERRAIN_CLASS = [(100, "산지"), (30, "구릉"), (-1e9, "평지")]


# ---------------------------------------------------------------- 입력
def load_ref():
    g = gpd.read_file(GIS / "reference_alignments.geojson")
    return g


def load_osm_rivers():
    with gzip.open(CACHE / "osm_river.json.gz", "rt", encoding="utf-8") as f:
        els = json.load(f)["elements"]
    rows = []
    for w in els:
        geom = w.get("geometry")
        if not geom or len(geom) < 2:
            continue
        t = w.get("tags", {})
        rows.append(dict(osm_id=w["id"], name=t.get("name:ko") or t.get("name") or "",
                         geometry=LineString([(p["lon"], p["lat"]) for p in geom])))
    return gpd.GeoDataFrame(rows, crs=WGS84)


def load_hydrorivers():
    sub = CACHE / "hydrorivers_korea.gpkg"
    if not sub.exists():
        z = CACHE / "HydroRIVERS_v10_as_shp.zip"
        if not z.exists():
            print("downloading HydroRIVERS (~90 MB)…")
            with requests.get(HYRIV_URL, stream=True, timeout=600,
                              headers={"User-Agent": USER_AGENT}) as r:
                r.raise_for_status()
                with open(z, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
        import pyogrio
        s, w, n, e = BBOX
        df = pyogrio.read_dataframe(
            f"/vsizip/{z}/HydroRIVERS_v10_as_shp/HydroRIVERS_v10_as.shp", bbox=(w, s, e, n))
        df.to_file(sub, driver="GPKG")
        z.unlink()  # 디스크 절약: 한반도 부분만 보관
    return gpd.read_file(sub)


# ---------------------------------------------------------------- DEM
class DEM:
    def __init__(self):
        os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
        os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
        self.tiles = {}

    def _tile(self, lat, lon):
        key = (math.floor(lat), math.floor(lon))
        if key in self.tiles:
            return self.tiles[key]
        import rasterio
        la, lo = key
        url = DEM_URL.format(ns="N" if la >= 0 else "S", lat=abs(la),
                             ew="E" if lo >= 0 else "W", lon=abs(lo))
        local = CACHE / "dem" / url.rsplit("/", 1)[1]     # 미리 받아 둔 타일이 있으면 그것을 쓴다(선택)
        try:
            with rasterio.open(local if local.exists() else "/vsicurl/" + url) as ds:
                arr = ds.read(1).astype("float32")
                tr = ds.transform
            print(f"  DEM tile {la}N {lo}E {arr.shape}")
            self.tiles[key] = (arr, tr)
        except Exception:
            self.tiles[key] = None  # 해상 등 타일 없음
        return self.tiles[key]

    def sample(self, lons, lats):
        out = np.full(len(lons), np.nan, dtype="float32")
        for i, (x, y) in enumerate(zip(lons, lats)):
            t = self._tile(y, x)
            if t is None:
                out[i] = 0.0
                continue
            arr, tr = t
            col = int((x - tr.c) / tr.a)
            row = int((y - tr.f) / tr.e)
            if 0 <= row < arr.shape[0] and 0 <= col < arr.shape[1]:
                out[i] = arr[row, col]
        return out


def classify(v, table):
    for th, name in table:
        if v >= th:
            return name
    return table[-1][1]


def terrain_profile(line_m, dem, step=200.0, offsets=(-1000, -500, 0, 500, 1000)):
    """참조선을 따라 step 간격 측점과 좌우 오프셋 지점의 표고를 표본추출."""
    L = line_m.length
    ds = np.arange(0, L + 1e-6, step)
    pts = []
    for d in ds:
        p = line_m.interpolate(d)
        p2 = line_m.interpolate(min(d + 50, L))
        p1 = line_m.interpolate(max(d - 50, 0))
        dx, dy = p2.x - p1.x, p2.y - p1.y
        nrm = math.hypot(dx, dy) or 1.0
        nx_, ny_ = -dy / nrm, dx / nrm
        for o in offsets:
            pts.append((d, o, p.x + nx_ * o, p.y + ny_ * o))
    arr = np.array(pts)
    ll = gpd.GeoSeries(gpd.points_from_xy(arr[:, 2], arr[:, 3]), crs=METRIC_CRS).to_crs(WGS84)
    z = dem.sample(ll.x.values, ll.y.values)
    df = pd.DataFrame(dict(ch=arr[:, 0], off=arr[:, 1], z=z))
    df["win"] = (df.ch // 1000).astype(int)
    win = df.groupby("win").agg(zmin=("z", "min"), zmax=("z", "max"))
    win["relief"] = win.zmax - win.zmin
    cl = df[df.off == 0].groupby("win").z.mean()
    win["zc"] = cl
    win["cls"] = win.relief.apply(lambda r: classify(r, TERRAIN_CLASS))
    return win  # index: km 창(0,1,2,…)


# ---------------------------------------------------------------- 교차점
def crossings(line_wgs, line_m, rivers, river_m, kind):
    """선형과 하천의 교차점(중복 300 m 이내 병합)."""
    idx = river_m.sindex.query(line_m, predicate="intersects")
    pts = []
    for i in idx:
        inter = line_m.intersection(river_m.geometry.iloc[i])
        geoms = getattr(inter, "geoms", [inter])
        for g in geoms:
            if g.is_empty:
                continue
            p = g if g.geom_type == "Point" else g.centroid
            pts.append((line_m.project(p), i, p))
    pts.sort(key=lambda x: x[0])
    merged = []
    for ch, i, p in pts:
        if merged and ch - merged[-1][0] < 300 and merged[-1][1] == i:
            continue
        merged.append((ch, i, p))
    return merged


def main():
    ref = load_ref()
    ref_m = ref.to_crs(METRIC_CRS)
    osm_riv = load_osm_rivers()
    osm_riv_m = osm_riv.to_crs(METRIC_CRS)
    hyr = load_hydrorivers()
    hyr_m = hyr.to_crs(METRIC_CRS)
    print(f"OSM rivers {len(osm_riv)}, HydroRIVERS reaches {len(hyr)}")
    dem = DEM()

    # 남북 판정용 KP 폴리곤 재구성
    with gzip.open(CACHE / "osm_border.json.gz", "rt", encoding="utf-8") as f:
        rel = json.load(f)["elements"][0]
    from shapely.ops import polygonize, unary_union
    lines = [LineString([(g["lon"], g["lat"]) for g in m["geometry"]])
             for m in rel["members"] if m["type"] == "way" and "geometry" in m
             and m.get("role") in ("outer", "")]
    kp_poly = gpd.GeoSeries([unary_union(list(polygonize(unary_union(lines))))],
                            crs=WGS84).to_crs(METRIC_CRS).iloc[0]

    seg_extra, pkg_rows, pkg_feats, x_rows = [], [], [], []
    legacy_counter = {"서부": 0, "동부": 0}
    for seg_id, axis, segname, plan_km, npk, a, b in SEGMENTS:
        for mode in ("rail", "road"):
            sel = ref_m[(ref_m.seg_id == seg_id) & (ref_m["mode"] == mode)]
            line_m = sel.geometry.iloc[0]
            L = line_m.length

            # 하천 교차(HydroRIVERS: 규모, OSM: 이름)
            hx = crossings(None, line_m, hyr, hyr_m, "hyr")
            ox = crossings(None, line_m, osm_riv, osm_riv_m, "osm")
            seg_x = []
            for ch, i, p in hx:
                r = hyr.iloc[i]
                up = float(r.UPLAND_SKM)
                # 이름: 1 km 이내 OSM 하천 교차점 중 가장 가까운 것
                nm = ""
                near = [(abs(och - ch), osm_riv.name.iloc[oi]) for och, oi, _ in ox if abs(och - ch) < 1000]
                if near:
                    nm = min(near)[1]
                seg_x.append(dict(seg_id=seg_id, mode=mode, chainage_km=round(ch / 1000, 2),
                                  river_name=nm, upland_km2=round(up), strahler=int(r.ORD_STRA),
                                  dis_avg_cms=round(float(r.DIS_AV_CMS), 1),
                                  size_class=classify(up, RIVER_CLASS),
                                  side="북측" if kp_poly.contains(p) else "남측",
                                  hyriv_id=int(r.HYRIV_ID), _pt=p))
            # 지형(철도 참조선만)
            if mode == "rail":
                win = terrain_profile(line_m, dem)
            ext = dict(seg_id=seg_id, mode=mode,
                       x_total=len(seg_x),
                       x_large=sum(x["size_class"] == "대하천" for x in seg_x),
                       x_medium=sum(x["size_class"] == "중하천" for x in seg_x),
                       x_small=sum(x["size_class"] == "소하천" for x in seg_x),
                       osm_river_x=len(ox))
            if mode == "rail":
                for c in ("평지", "구릉", "산지"):
                    ext[f"terrain_{c}_share"] = round(float((win.cls == c).mean()), 3)
                ext["relief_median_m"] = round(float(win.relief.median()))
            seg_extra.append(ext)
            print(f"{seg_id} {mode}: 교차 {ext['x_total']} (대 {ext['x_large']}/중 {ext['x_medium']}/소 {ext['x_small']}), "
                  f"OSM river {len(ox)}" + (f", 지형 평/구/산 {ext['terrain_평지_share']:.2f}/"
                                             f"{ext['terrain_구릉_share']:.2f}/{ext['terrain_산지_share']:.2f}"
                                             if mode == "rail" else ""))

            for x in seg_x:
                x_rows.append(x)

            if mode != "rail":
                continue
            # 공구 등분(철도 참조선 기준)
            ax = "W" if axis == "서부" else "E"
            for k in range(npk):
                s, e = L * k / npk, L * (k + 1) / npk
                piece = substring(line_m, s, e)
                south = piece.difference(kp_poly).length / max(piece.length, 1)
                ws = win.loc[(win.index >= int(s // 1000)) & (win.index <= int(e // 1000))]
                xs = [x for x in seg_x if s <= x["chainage_km"] * 1000 < e or (k == npk - 1 and x["chainage_km"] * 1000 >= e)]
                legacy_counter[axis] += 1
                pid = f"{seg_id.split('-')[1]}-{k+1:02d}"
                legacy = f"{ax}{legacy_counter[axis]:02d}"
                loc = "남측" if south > 0.95 else ("북측" if south < 0.05 else "경계 통과")
                cls_counts = ws.cls.value_counts(normalize=True)
                dom = cls_counts.idxmax() if len(cls_counts) else ""
                names = sorted({x["river_name"] for x in xs if x["river_name"] and x["size_class"] != "소하천"})
                row = dict(
                    package_id=pid, legacy_id=legacy, seg_id=seg_id, axis=axis, segment=segname,
                    seq=k + 1, ch_start_km=round(s / 1000, 1), ch_end_km=round(e / 1000, 1),
                    ref_length_km=round((e - s) / 1000, 1), location=loc, south_share=round(south, 2),
                    terrain_class=dom,
                    terrain_flat=round(float(cls_counts.get("평지", 0)), 2),
                    terrain_hill=round(float(cls_counts.get("구릉", 0)), 2),
                    terrain_mount=round(float(cls_counts.get("산지", 0)), 2),
                    relief_median_m=round(float(ws.relief.median())) if len(ws) else None,
                    elev_mean_m=round(float(ws.zc.mean())) if len(ws) else None,
                    x_large=sum(x["size_class"] == "대하천" for x in xs),
                    x_medium=sum(x["size_class"] == "중하천" for x in xs),
                    x_small=sum(x["size_class"] == "소하천" for x in xs),
                    major_rivers="; ".join(names),
                )
                pkg_rows.append(row)
                pw = gpd.GeoSeries([piece], crs=METRIC_CRS).to_crs(WGS84).iloc[0].simplify(0.0001)
                pkg_feats.append(dict(type="Feature", properties=dict(row, source=OSM_ATTRIBUTION,
                    warning="참조 철도선 등분. 실제 공구 경계 아님."),
                    geometry=json.loads(gpd.GeoSeries([pw]).to_json())["features"][0]["geometry"]))

    # ---------------------------------------------------------------- 저장
    def rnd(o):
        if isinstance(o, float):
            return round(o, 5)
        if isinstance(o, list):
            return [rnd(x) for x in o]
        if isinstance(o, dict):
            return {k: rnd(v) for k, v in o.items()}
        return o

    (GIS / "packages.geojson").write_text(json.dumps(rnd(dict(
        type="FeatureCollection", name="concept_packages", attribution=OSM_ATTRIBUTION,
        features=pkg_feats)), ensure_ascii=False), encoding="utf-8")

    xdf = pd.DataFrame(x_rows)
    pts = gpd.GeoSeries(xdf.pop("_pt"), crs=METRIC_CRS).to_crs(WGS84)
    # 공구 배정(철도)
    pk = pd.DataFrame(pkg_rows)

    def assign(r):
        if r["mode"] != "rail":
            return ""
        c = pk[(pk.seg_id == r.seg_id) & (pk.ch_start_km <= r.chainage_km)]
        return c.iloc[-1].package_id if len(c) else ""
    xdf["package_id"] = xdf.apply(assign, axis=1)
    xdf["lon"] = pts.x.round(4).values
    xdf["lat"] = pts.y.round(4).values
    xdf.to_csv(DATA / "river_crossings.csv", index=False, encoding="utf-8-sig")
    gx = gpd.GeoDataFrame(xdf.assign(source="HydroRIVERS v1.0 / " + OSM_ATTRIBUTION,
                                     warning="하천 교차 후보(선별). 교량·암거 수량 아님."),
                          geometry=gpd.points_from_xy(xdf.lon, xdf.lat), crs=WGS84)
    gx.to_file(GIS / "river_crossings.geojson", driver="GeoJSON")

    # 공구 레지스터 v0.2
    pk["priority"] = pk.axis.map({"서부": "1순위", "동부": "2순위(병행 검토)"})
    pk["v01_overlap"] = pk.location.map({"남측": "V01 확인: 남측 기존·진행 사업과 중복 가능",
                                          "경계 통과": "V01 확인: 남북 연결부(DMZ) 포함",
                                          "북측": ""})
    pk["gate"] = "G0 개념"
    pk["status"] = "미확정"
    pk["notes"] = "참조 철도선 균등 등분. 경계·수량은 측량·설계 후 확정"
    pk.to_csv(DATA / "package_register.csv", index=False, encoding="utf-8-sig")

    seg = pd.read_csv(DATA / "segments.csv")
    ex = pd.DataFrame(seg_extra)
    rail_ex = ex[ex["mode"] == "rail"].drop(columns="mode").add_prefix("rail_").rename(columns={"rail_seg_id": "seg_id"})
    road_ex = ex[ex["mode"] == "road"][["seg_id", "x_total", "x_large", "x_medium", "x_small"]] \
        .add_prefix("road_").rename(columns={"road_seg_id": "seg_id"})
    keep = [c for c in seg.columns if not c.startswith(("rail_x", "road_x", "rail_terrain", "rail_relief", "rail_osm"))]
    seg = seg[keep].merge(rail_ex, on="seg_id").merge(road_ex, on="seg_id")
    seg.to_csv(DATA / "segments.csv", index=False, encoding="utf-8-sig")
    print(pk.groupby("location").size())
    print(pk[["package_id", "legacy_id", "ch_start_km", "ch_end_km", "location", "terrain_class",
              "relief_median_m", "x_large", "x_medium", "x_small", "major_rivers"]].to_string())


if __name__ == "__main__":
    main()
