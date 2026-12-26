"""선형 공구별 위치도(gis/lot_maps/<공구>.svg).

공구 하나를 가운데 두고 음영기복(Copernicus GLO-90), OSM 하천·기존 철도·지명, 터널·교량 후보,
대·중하천 교차점을 그린다. 배경 음영은 JPEG로 SVG 안에 넣어 파일 하나로 쓴다.

입력  data/lot_register.csv, lot_structures.csv, lot_crossings.csv, adopted_points_100m.csv, OSM 캐시
"""
from __future__ import annotations

import base64
import gzip
import html as H
import io
import json
import math
import os

import numpy as np
import pandas as pd
from shapely.geometry import LineString, box

from common import CACHE, DATA, GIS

W, HT = 800, 500
AXIS_COLOR = {"서부": "#5b3fd1", "동부": "#008f75"}
STRUCT_COLOR = {"터널 후보": "#ec4647", "교량 후보": "#f2a600"}
SEA = (0.86, 0.91, 0.95)
DEM_URL = ("https://copernicus-dem-90m.s3.amazonaws.com/"
           "Copernicus_DSM_COG_30_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM/"
           "Copernicus_DSM_COG_30_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM.tif")
PX_W, PX_H = 480, 300        # 배경 음영 화소 수


def dem_window(ext, key):
    """ext=(x0,x1,y0,y1) 범위의 표고를 PX_H×PX_W로 읽는다(타일 없는 곳·바다 0)."""
    f = CACHE / f"lotdem_{key}_{PX_W}.npy"
    if f.exists():
        return np.load(f)
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds
    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
    os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
    x0, x1, y0, y1 = ext
    dx, dy = (x1 - x0) / PX_W, (y1 - y0) / PX_H
    Z = np.zeros((PX_H, PX_W), "float32")
    for la in range(math.floor(y0), math.floor(y1) + 1):
        for lo in range(math.floor(x0), math.floor(x1) + 1):
            ix0, ix1, iy0, iy1 = max(x0, lo), min(x1, lo + 1), max(y0, la), min(y1, la + 1)
            c0, c1 = round((ix0 - x0) / dx), round((ix1 - x0) / dx)
            r0, r1 = round((y1 - iy1) / dy), round((y1 - iy0) / dy)
            if c1 <= c0 or r1 <= r0:
                continue
            url = DEM_URL.format(ns="N", lat=la, ew="E", lon=lo)
            local = CACHE / "dem" / url.rsplit("/", 1)[1]     # 미리 받아 둔 타일이 있으면 그것을 쓴다(선택)
            try:
                with rasterio.open(local if local.exists() else "/vsicurl/" + url) as ds:
                    a = ds.read(1, window=from_bounds(ix0, iy0, ix1, iy1, ds.transform), out_shape=(r1 - r0, c1 - c0),
                                resampling=Resampling.average, boundless=True, fill_value=0)
            except Exception:
                continue
            Z[r0:r1, c0:c1] = np.nan_to_num(a, nan=0.0)
    np.save(f, Z)
    return Z


def hillshade_jpeg(Z, ext):
    from PIL import Image
    x0, x1, y0, y1 = ext
    dy = (y1 - y0) / Z.shape[0] * 110570
    dx = (x1 - x0) / Z.shape[1] * 111320 * math.cos(math.radians((y0 + y1) / 2))
    gy, gx = np.gradient(Z * 2.0, dy, dx)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az, alt = math.radians(315), math.radians(45)
    hs = np.clip(np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - np.pi / 2 - aspect), 0, 1)
    shade = 0.74 + 0.26 * hs
    rgb = np.stack([shade * 0.985, shade * 0.985, shade * 0.97], -1)
    rgb[Z <= 0] = SEA
    im = Image.fromarray((rgb * 255).astype("uint8")).resize((W, HT), Image.BICUBIC)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=72, optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def osm_lines(name, keep):
    with gzip.open(CACHE / f"osm_{name}.json.gz", "rt", encoding="utf-8") as f:
        els = json.load(f)["elements"]
    out = []
    for w in els:
        g = w.get("geometry")
        if g and len(g) > 1 and keep(w.get("tags", {})):
            out.append(LineString([(p["lon"], p["lat"]) for p in g]))
    return out


class Labels:
    """겹치지 않는 자리에만 라벨을 놓는다."""

    def __init__(self):
        self.boxes = []

    def block(self, x, y, r=6):
        self.boxes.append((x - r, y - r, x + r, y + r))

    def free(self, b):
        if b[0] < 4 or b[1] < 4 or b[2] > W - 4 or b[3] > HT - 4:
            return False
        return not any(b[0] < o[2] and o[0] < b[2] and b[1] < o[3] and o[1] < b[3] for o in self.boxes)

    def place(self, x, y, text, size=12, gap=8, cls="", order=("r", "l", "t", "b")):
        w = sum(size * (1.0 if ord(c) > 0x2000 else 0.58) for c in text) + 4
        h = size + 4
        for o in order:
            if o == "r":
                b, anc, tx, ty = (x + gap, y - h / 2, x + gap + w, y + h / 2), "start", x + gap, y + size * 0.36
            elif o == "l":
                b, anc, tx, ty = (x - gap - w, y - h / 2, x - gap, y + h / 2), "end", x - gap, y + size * 0.36
            elif o == "t":
                b, anc, tx, ty = (x - w / 2, y - gap - h, x + w / 2, y - gap), "middle", x, y - gap - 4
            else:
                b, anc, tx, ty = (x - w / 2, y + gap, x + w / 2, y + gap + h), "middle", x, y + gap + size
            if self.free(b):
                self.boxes.append(b)
                return f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anc}" font-size="{size}" class="{cls}">{H.escape(text)}</text>'
        return ""


def main():
    reg = pd.read_csv(DATA / "lot_register.csv").fillna("")
    P = pd.read_csv(DATA / "adopted_points_100m.csv")
    XS = pd.read_csv(DATA / "lot_crossings.csv").fillna("")
    FAC = pd.read_csv(DATA / "facility_register.csv").fillna("") if (DATA / "facility_register.csv").exists() else pd.DataFrame(columns=["axis", "lon", "lat"])
    STN = pd.read_csv(DATA / "station_register.csv") if (DATA / "station_register.csv").exists() else pd.DataFrame(columns=["axis", "kind", "lon", "lat", "name", "km"])
    lots = {f["properties"]["lot_id"]: f for f in json.loads((GIS / "lots.geojson").read_text(encoding="utf-8"))["features"]}
    rivers = osm_lines("river", lambda t: t.get("waterway") in ("river", "stream", None) or True)
    wf = GIS / "water_corridor.geojson"       # 호수·저수지·넓은 하천 수면(01b). 선형에서 1.5 km 안에 걸친 것만 있다
    from shapely.geometry import shape as _shape
    waters = [_shape(f["geometry"]).buffer(0) for f in json.loads(wf.read_text(encoding="utf-8"))["features"]] if wf.exists() else []
    rails = osm_lines("rail", lambda t: t.get("railway") == "rail" and not t.get("service") and t.get("usage") != "military")
    with gzip.open(CACHE / "osm_places.json.gz", "rt", encoding="utf-8") as f:
        places = [(e["tags"].get("name:ko") or e["tags"].get("name"), e["lon"], e["lat"], e["tags"].get("place"))
                  for e in json.load(f)["elements"] if e.get("tags", {}).get("name")]
    out = GIS / "lot_maps"
    out.mkdir(exist_ok=True)
    for f_ in out.glob("*.svg"):
        f_.unlink()
    # 측점의 누적 거리(군사분계선 기준)
    P["abs_km"] = 0.0
    for axis in P.axis.unique():
        off = 0.0
        for leg in P[P.axis == axis].leg.drop_duplicates():
            m = (P.axis == axis) & (P.leg == leg)
            P.loc[m, "abs_km"] = off + P.loc[m, "ch_km"]
            off += float(P.loc[m, "ch_km"].max())
    total = 0
    for r in reg.itertuples():
        col = AXIS_COLOR[r.axis]
        coords = np.array(lots[r.lot_id]["geometry"]["coordinates"])
        cx, cy = (coords[:, 0].min() + coords[:, 0].max()) / 2, (coords[:, 1].min() + coords[:, 1].max()) / 2
        kx = 111.32 * math.cos(math.radians(cy))
        w_km = max((coords[:, 0].max() - coords[:, 0].min()) * kx * 1.3, (coords[:, 1].max() - coords[:, 1].min()) * 110.57 * 1.3 * W / HT, 26.0)
        h_km = w_km * HT / W
        ext = (cx - w_km / 2 / kx, cx + w_km / 2 / kx, cy - h_km / 2 / 110.57, cy + h_km / 2 / 110.57)
        x0, x1, y0, y1 = ext
        bb = box(x0, y0, x1, y1)

        def px(lon, lat):
            return (lon - x0) / (x1 - x0) * W, (y1 - lat) / (y1 - y0) * HT

        def path(geom, tol=0.0):
            parts = getattr(geom, "geoms", [geom])
            d = ""
            for g in parts:
                if g.is_empty or g.geom_type != "LineString":
                    continue
                if tol:
                    g = g.simplify(tol)
                pts = [px(*c) for c in g.coords]
                d += "M" + "L".join(f"{a:.1f},{b:.1f}" for a, b in pts)
            return d
        tol = (x1 - x0) / W * 0.8
        jpg = hillshade_jpeg(dem_window(ext, f"{r.lot_id}_{abs(hash(tuple(round(v, 4) for v in ext))) % 10**8:08d}"), ext)
        s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {HT}" font-family="NanumGothic,\'Apple SD Gothic Neo\',\'Malgun Gothic\',\'Noto Sans KR\',sans-serif">',
             '<style>text{fill:#191919;paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round}'
             '.pl{fill:#3d4853}.rv{fill:#0e3d7e}.km{fill:#191919;font-weight:700}.fc{fill:#7a2c10;font-weight:700}.st{font-weight:700}.nb{fill:#5f6b76}</style>',
             f'<image href="data:image/jpeg;base64,{jpg}" x="0" y="0" width="{W}" height="{HT}" preserveAspectRatio="none"/>']
        wd = ""
        for g in waters:
            if not g.intersects(bb):
                continue
            c = g.intersection(bb).simplify(tol)
            for pg in getattr(c, "geoms", [c]):
                if pg.geom_type != "Polygon" or pg.is_empty:
                    continue
                for ring in [pg.exterior, *pg.interiors]:
                    wd += "M" + "L".join(f"{a:.1f},{b:.1f}" for a, b in (px(*q) for q in ring.coords)) + "Z"
        if wd:
            s.append(f'<path d="{wd}" fill="#bcd6ee" fill-rule="evenodd" stroke="#7fb2e0" stroke-width="0.8"/>')
        d = "".join(path(g.intersection(bb), tol) for g in rivers if g.intersects(bb))
        s.append(f'<path d="{d}" fill="none" stroke="#7fb2e0" stroke-width="1.1" stroke-linejoin="round"/>')
        d = "".join(path(g.intersection(bb), tol) for g in rails if g.intersects(bb))
        s.append(f'<path d="{d}" fill="none" stroke="#6b7480" stroke-width="1.2" stroke-dasharray="5 3"/>')
        lab = Labels()
        # 이웃 공구(같은 축)
        nb = reg[(reg.axis == r.axis) & (reg.lot_id != r.lot_id)]
        for q in nb.itertuples():
            g = LineString(lots[q.lot_id]["geometry"]["coordinates"])
            if g.intersects(bb):
                s.append(f'<path d="{path(g.intersection(bb))}" fill="none" stroke="#fff" stroke-width="5"/>'
                         f'<path d="{path(g.intersection(bb))}" fill="none" stroke="{col}" stroke-opacity=".45" stroke-width="2.4"/>')
        # 이 공구: 토공(축 색) 위에 터널·교량 후보
        g = P[(P.axis == r.axis) & (P.abs_km >= r.km_from - 0.06) & (P.abs_km <= r.km_to + 0.06)]
        line = LineString(coords)
        s.append(f'<path d="{path(line)}" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round"/>'
                 f'<path d="{path(line)}" fill="none" stroke="{col}" stroke-width="5" stroke-linecap="round"/>')
        kd, i = g.kind.values, 0
        while i < len(g):
            if kd[i] == "토공":
                i += 1
                continue
            j = i
            while j + 1 < len(g) and kd[j + 1] == kd[i]:
                j += 1
            a, b = max(i - 1, 0), min(j + 1, len(g) - 1)
            seg = [((g.lon.iloc[a] + g.lon.iloc[i]) / 2, (g.lat.iloc[a] + g.lat.iloc[i]) / 2)] + \
                  list(zip(g.lon.iloc[i:j + 1], g.lat.iloc[i:j + 1])) + \
                  [((g.lon.iloc[b] + g.lon.iloc[j]) / 2, (g.lat.iloc[b] + g.lat.iloc[j]) / 2)]
            s.append(f'<path d="{path(LineString(seg))}" fill="none" stroke="{STRUCT_COLOR[kd[i]]}" stroke-width="5"/>')
            i = j + 1
        for a, b in [px(*c) for c in coords[::4]]:
            lab.block(a, b, 5)
        # 5 km 거리표
        for km in np.arange(math.ceil(r.km_from / 5) * 5, r.km_to, 5):
            q = g.iloc[(g.abs_km - km).abs().values.argmin()]
            a, b = px(q.lon, q.lat)
            s.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="2.6" fill="#fff" stroke="#191919" stroke-width="1"/>')
        texts = []
        # 공구 경계와 경유역
        for lon, lat, km, stn in ((r.start_lon, r.start_lat, r.km_from, r.station_from), (r.end_lon, r.end_lat, r.km_to, r.station_to)):
            a, b = px(lon, lat)
            s.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{6 if stn else 4.5}" fill="{"#191919" if stn else "#fff"}" stroke="{"#fff" if stn else "#191919"}" stroke-width="1.8"/>')
            lab.block(a, b, 7)
            texts.append(lab.place(a, b, f"{stn}{'' if stn in ('군사분계선', '두만강 국경') else '역'} · {km:,.1f} km" if stn else f"{km:,.1f} km", 12.5, 10, "km"))
        # 중간역(03d): 공구 안에 있는 역
        for q in STN[(STN.axis == r.axis) & (STN.kind == "중간역") & (STN.lon > x0) & (STN.lon < x1) & (STN.lat > y0) & (STN.lat < y1)].itertuples():
            a, b = px(q.lon, q.lat)
            s.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="6" fill="#191919" stroke="#fff" stroke-width="1.8"/>')
            lab.block(a, b, 7)
            texts.append(next((t for t in (lab.place(a, b, f"{q.name} · {q.km:,.1f} km", 12.5, gp, "km") for gp in (10, 20, 32)) if t), ""))
        # 변전소·구분소·관리소(03d 배치 후보): 이 지도 범위 안의 같은 노선 시설
        for q in FAC[(FAC.axis == r.axis) & (FAC.lon > x0) & (FAC.lon < x1) & (FAC.lat > y0) & (FAC.lat < y1)].itertuples():
            a, b = px(q.lon, q.lat)
            if q.kind == "변전소":
                if q.site == "역 구내":
                    a, b = a - 11, b - 11         # 역 표식을 가리지 않게 옆에 둔다
                s.append(f'<rect x="{a - 6:.1f}" y="{b - 6:.1f}" width="12" height="12" fill="#b4451f" stroke="#fff" stroke-width="1.5"/>')
            elif q.kind == "구분소":
                s.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="6" fill="#fff" stroke="#1f5fa8" stroke-width="3.2"/>')      # 하천 교차(마름모)와 헷갈리지 않게 고리 모양
            elif q.kind == "보조구분소":
                s.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3.6" fill="#6b7480" stroke="#fff" stroke-width="1.3"/>')
            else:
                if q.site == "역 구내":
                    continue                      # 역 표식과 겹치므로 역 이름표로 대신한다
                dy = -15 if q.site == "변전소와 공용" else 0
                s.append(f'<path d="M{a:.1f},{b - 7 + dy:.1f}L{a + 7:.1f},{b + 6 + dy:.1f}L{a - 7:.1f},{b + 6 + dy:.1f}Z" fill="#fff" stroke="#191919" stroke-width="1.8"/>')
            lab.block(a, b, 8)
            if q.kind in ("변전소", "관리소") and q.site != "변전소와 공용":
                nm_ = q.name + ("·관리소" if q.kind == "변전소" and ((FAC.kind == "관리소") & (FAC.site == "변전소와 공용") & (FAC.km == q.km) & (FAC.axis == q.axis)).any() else "")
                texts.append(next((t for t in (lab.place(a, b, nm_, 11.5, gp, "fc", ("b", "t", "r", "l")) for gp in (9, 20, 32, 46)) if t), ""))
            elif q.kind == "관리소":
                pass
            elif q.lot_id == r.lot_id:
                texts.append(lab.place(a, b, q.kind, 10.5, 8, "fc", ("b", "t", "r", "l")))
        # 대·중하천 교차
        for q in XS[(XS.lot_id == r.lot_id) & (XS.size_class != "소하천")].itertuples():
            a, b = px(q.lon, q.lat)
            k = 6 if q.size_class == "대하천" else 4.2
            s.append(f'<path d="M{a:.1f},{b - k:.1f}L{a + k:.1f},{b:.1f}L{a:.1f},{b + k:.1f}L{a - k:.1f},{b:.1f}Z" fill="#0e3d7e" stroke="#fff" stroke-width="1.2"/>')
            lab.block(a, b, k + 1)
            if q.name:
                texts.append(lab.place(a, b, q.name, 11.5, 8, "rv", ("t", "r", "l", "b")))
        # 지명
        for nm, lon, lat, kind in sorted(places, key=lambda p: p[3] != "city"):
            if x0 < lon < x1 and y0 < lat < y1:
                a, b = px(lon, lat)
                t = lab.place(a, b, nm, 12 if kind == "city" else 11, 6, "pl")
                if t:
                    s.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{3 if kind == "city" else 2.2}" fill="#3d4853" stroke="#fff" stroke-width="1"/>')
                    texts.append(t)
        s += texts
        # 경위도 눈금(WGS84): 선과 가장자리 좌표
        step = next(c for c in (0.02, 0.05, 0.1, 0.2, 0.5) if (x1 - x0) / c <= 7)
        fmt = (lambda v: f"{v:.2f}") if step < 0.1 else (lambda v: f"{v:.1f}")
        g_ = ['<g stroke="#27323d" stroke-opacity=".28" stroke-width=".7" stroke-dasharray="3 4" fill="none">']
        tl = []
        v = math.ceil(x0 / step) * step
        while v < x1:
            a, _ = px(v, y0)
            if 40 < a < W - 50:
                g_.append(f'<path d="M{a:.1f},0V{HT}"/>')
                tl.append(f'<text x="{a:.1f}" y="12" text-anchor="middle" font-size="10.5" class="gr">{fmt(v)}°E</text>')
            v += step
        v = math.ceil(y0 / step) * step
        while v < y1:
            _, b = px(x0, v)
            if 24 < b < HT - 44:
                g_.append(f'<path d="M0,{b:.1f}H{W}"/>')
                tl.append(f'<text x="4" y="{b - 3:.1f}" font-size="10.5" class="gr">{fmt(v)}°N</text>')
            v += step
        s.append("".join(g_) + "</g>" + "".join(tl))
        # 축척과 방위
        for cand in (10, 5, 2):
            if cand <= w_km / 4:
                break
        bw = cand / w_km * W
        s.append(f'<g transform="translate(18,{HT - 22})"><rect x="-6" y="-16" width="{bw + 12:.0f}" height="26" fill="#fff" fill-opacity=".8" rx="3"/>'
                 f'<path d="M0,0H{bw:.1f}M0,-4V4M{bw:.1f},-4V4" stroke="#191919" stroke-width="1.5" fill="none"/>'
                 f'<text x="{bw / 2:.1f}" y="-5" text-anchor="middle" font-size="11">{cand} km</text></g>')
        s.append(f'<g transform="translate({W - 28},30)"><path d="M0,-14L6,8L0,3L-6,8Z" fill="#191919" stroke="#fff" stroke-width="1"/>'
                 '<text x="0" y="22" text-anchor="middle" font-size="11">북</text></g>')
        s.append("</svg>")
        txt = "".join(s)
        (out / f"{r.lot_id}.svg").write_text(txt, encoding="utf-8")
        total += len(txt)
    print(f"gis/lot_maps: {len(reg)}개, {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
