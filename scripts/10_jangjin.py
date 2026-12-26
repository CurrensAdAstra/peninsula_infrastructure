"""함흥–장진(장진선) 황초령 오르막: 또아리굴 대신 쓸 수 있는 방법 비교(v0.3.26, 검토용. 채택 아님).

지금  장진선(영광–사수, 협궤 762 mm)은 보장–황초령을 강삭(인클라인)으로 오른다.
비교  ① 점착식 25‰ 굽이 선형  ② 점착식 35‰ 굽이 선형  ③ 톱니궤도(최대 120‰)  ④ 또아리굴만(계산식)
방법  영광역에서 고토역까지, 표고 격자(150 m) 위에서 (칸, 진행 방향 16개, 선로 높이 5 m 단위)를 상태로 하는 최소비용 탐색(A*).
      한 걸음마다 방향은 한 단계(18~27°)까지만 바꿀 수 있어 급한 꺾임이 생기지 않는다(곡선반경 약 500 m 이상에 해당).
      선로 높이는 걸음마다 정한 기울기 가운데 하나로 오른다. 걸음의 비용 = 길이 × (궤도 + 토공·교량·터널 단가).
      선로가 땅보다 50 m 넘게 낮으면 터널, 12 m 넘게 높으면 교량으로 센다(1단계와 같은 기준). 80 m 넘는 쌓기는 금지.
      선로는 땅속 300 m보다 깊이 들어가지 못하게 했다(고개 밑 기초터널 제외). 톱니궤도는 기존선 1.5 km 안에서만 찾는다.
      탐색은 가중 A*(1.3배)라 최적에서 30%까지 벗어날 수 있다. 곡선 보정, 옆 비탈, 지질, 눈·얼음은 보지 않았다.
출력  data/jangjin_options.csv, data/jangjin_profiles.json, gis/jangjin_options.geojson
"""
from __future__ import annotations

import heapq
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from shapely.geometry import LineString, Point, mapping

from common import DATA, GIS, METRIC_CRS, WGS84

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("m03b", HERE / "03b_alignment_alternatives.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

ST = {"영광": 4621907188, "보장": 4621960363, "황초령": 4621965486, "고토": 4621965463, "장진": 4621975942, "사수": 4621975919, "함흥": None}
BBOX = (127.17, 39.98, 127.53, 40.33)
CELL = float(__import__("os").environ.get("JJ_CELL", 150.0))
ZBIN = 5.0
CORRIDOR_M = 7000.0                 # 기존선에서 이 거리 안에서만 찾는다
FILL_MAX = 80.0
COVER_MAX = 300.0                   # 선로가 땅보다 이만큼 넘게 깊이 들어가지 못한다(고개 밑을 길게 뚫는 기초터널을 막는다)
RACK_CORRIDOR_M = 1500.0            # 톱니궤도는 기존선 가까이에서만 찾는다(기존 노반·역을 살리는 대안)
EPS = float(__import__("os").environ.get("JJ_EPS", 1.3))
# (기호, 이름, 걸음마다 고를 수 있는 기울기 ‰, 톱니 구간으로 세는 기울기 하한 ‰, 오르막 속도 가정 km/h(점착, 톱니))
OPTIONS = [("a25", "점착식 25‰ 굽이 선형", (0.0, 12.5, 25.0), None, (70.0, None)),
           ("a35", "점착식 35‰ 굽이 선형", (0.0, 17.5, 35.0), None, (70.0, None)),
           ("rack", "톱니궤도(최대 120‰)", (0.0, 25.0, 60.0, 120.0), 40.0, (70.0, 30.0))]
DIRS = [(1, 0), (2, 1), (1, 1), (1, 2), (0, 1), (-1, 2), (-1, 1), (-2, 1), (-1, 0), (-2, -1), (-1, -1), (-1, -2), (0, -1), (1, -2), (1, -1), (2, -1)]   # (dx, dy) 각도 순
SPIRAL_R = (300.0, 400.0)           # 또아리굴 반경 가정


def grid_z(dem):
    from affine import Affine
    from rasterio.warp import Resampling, reproject, transform_bounds
    w, s, e, n = BBOX
    xmin, ymin, xmax, ymax = transform_bounds(WGS84, METRIC_CRS, w, s, e, n)
    W, H = int((xmax - xmin) / CELL) + 1, int((ymax - ymin) / CELL) + 1
    tr = Affine(CELL, 0, xmin, 0, -CELL, ymax)
    z = np.full((H, W), np.nan, "float32")
    for la in range(math.floor(s), math.floor(n) + 1):
        for lo in range(math.floor(w), math.floor(e) + 1):
            t = dem._tile(la + 0.5, lo + 0.5)
            if t is None:
                continue
            tmp = np.full((H, W), np.nan, "float32")
            reproject(t[0], tmp, src_transform=t[1], src_crs=WGS84, dst_transform=tr, dst_crs=METRIC_CRS, resampling=Resampling.average, dst_nodata=np.nan)
            z = np.where(np.isnan(z), tmp, z)
    return z, tr


def search(z, ok, tr, a_rc, za, b_rc, zb, grades):
    """A*: 상태 (r, c, 방향, 높이 칸). 돌아오는 값은 [(r, c, 선로 높이, 기울기)] 목록."""
    H, W = z.shape
    U = B.STRUCT_UNIT
    cmin = U["earth"] + U["track"]
    gmax = max(grades) / 1000.0
    steps = [(dx, -dy, CELL * math.hypot(dx, dy)) for dx, dy in DIRS]      # 행은 북쪽이 0
    zl = z.tolist()
    okl = ok.tolist()
    br, bc = b_rc

    def h(r, c, zt):
        return max(CELL * math.hypot(r - br, c - bc), (zb - zt) / gmax) / 1000.0 * cmin * EPS

    best, prev = {}, {}
    pq = []
    for hd in range(16):
        k = (a_rc[0], a_rc[1], hd, round(za / ZBIN))
        best[k] = (0.0, za)
        heapq.heappush(pq, (h(a_rc[0], a_rc[1], za), 0.0, k))
    n = 0
    while pq:
        f, g0, k = heapq.heappop(pq)
        if best[k][0] < g0:
            continue
        r, c, hd, _ = k
        zt = best[k][1]
        if r == br and c == bc and abs(zt - zb) <= 2 * ZBIN:
            out = []
            while k is not None:
                out.append((k[0], k[1], best[k][1]))
                k = prev.get(k)
            print(f"    탐색 {n:,}걸음, 상태 {len(best):,}개", flush=True)
            return out[::-1]
        n += 1
        if n % 2_000_000 == 0:
            print(f"    … {n:,} (남은 높이 {zb - zt:.0f} m, 큐 {len(pq):,})", flush=True)
        for t in (-1, 0, 1):
            h2 = (hd + t) % 16
            dc, dr, L = steps[h2]
            r2, c2 = r + dr, c + dc
            if not (0 <= r2 < H and 0 <= c2 < W) or not okl[r2][c2]:
                continue
            zg = zl[r2][c2]
            for gp in grades:
                z2 = zt + L * gp / 1000.0
                if z2 > zb + ZBIN:
                    continue
                d = z2 - zg
                if d > FILL_MAX or d < -COVER_MAX:
                    continue
                if d < -B.CUT_TUNNEL:
                    u = U["tunnel"]
                elif d > B.FILL_BRIDGE:
                    u = U["bridge"]
                else:
                    u = U["earth"] * (1.0 + abs(d) / 50.0)
                g2 = g0 + L / 1000.0 * (u + U["track"]) + (2.0 if t else 0.0)
                k2 = (r2, c2, h2, round(z2 / ZBIN))
                o = best.get(k2)
                if o is None or g2 < o[0] - 1e-9:
                    best[k2] = (g2, z2)
                    prev[k2] = k
                    heapq.heappush(pq, (g2 + h(r2, c2, z2), g2, k2))
    raise RuntimeError("경로 없음")


def chaikin(P, it=2):
    P = np.asarray(P, float)
    for _ in range(it):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        Q.append(P[-1])
        P = np.array(Q)
    return P


def runs(mask, ds):
    out, i = [], 0
    while i < len(mask):
        if mask[i]:
            j = i
            while j + 1 < len(mask) and mask[j + 1]:
                j += 1
            out.append((float(ds[i]), float(ds[j]) + (ds[1] - ds[0])))
            i = j + 1
        else:
            i += 1
    return out


def sample(dem, line, step=50.0):
    ds = np.arange(0.0, line.length, step)
    pts = [B.to_wgs(Point(line.interpolate(d).coords[0])) for d in ds] if len(ds) < 50 else list(
        __import__("geopandas").GeoSeries([line.interpolate(d) for d in ds], crs=METRIC_CRS).to_crs(WGS84))
    return ds, np.array(dem.sample([p.x for p in pts], [p.y for p in pts]), float)


def main():
    B.STATION.update({k: v for k, v in ST.items() if v})
    st = B.stations()
    st_m = {k: B.to_m(Point(v)) for k, v in st.items()}
    dem = B.m03.DEM()
    NG, nc = B.m02.build_graph(B.m02.load("rail"), lambda t: t.get("railway") == "narrow_gauge")
    ex = B.graph_route(NG, nc, st, ["영광", "보장", "황초령", "고토"])
    plateau = B.graph_route(NG, nc, st, ["고토", "장진", "사수"])
    RG, rc, _ = B.m02.build_rail_graph()
    hy = B.graph_route(RG, rc, st, ["함흥", "영광"])
    eds, ez = sample(dem, ex, 100.0)
    ez = np.convolve(np.pad(ez, 2, mode="edge"), np.ones(5) / 5, "valid")     # 500 m 이동평균(표고 자료의 잡음 완화)
    km_of = {k: ex.project(st_m[k]) / 1000 for k in ("영광", "보장", "황초령", "고토")}
    zat = lambda k: float(ez[min(int(km_of[k] * 10), len(ez) - 1)])
    g500 = (ez[5:] - ez[:-5]) / 500.0 * 1000
    i0, i1 = int(km_of["보장"] * 10), int(km_of["황초령"] * 10)
    # 기존선에서 25‰를 넘기 시작하는 곳(강삭 구간 아래쪽까지 포함한 급한 구간)
    g2k = (ez[20:] - ez[:-20]) / 2000.0 * 1000                                # 2 km 평균 기울기
    j = min(i0, len(g2k) - 1)
    while j > 0 and g2k[j - 1] > 30.0:
        j -= 1
    steep = [j]                                                               # 여기서부터 보장까지 2 km 평균 기울기가 줄곧 30‰를 넘는다
    exist = dict(length_km=round(ex.length / 1000, 1), plateau_km=round(plateau.length / 1000, 1), hamhung_yonggwang_km=round(hy.length / 1000, 1),
                 z={k: round(zat(k)) for k in km_of}, km={k: round(v, 1) for k, v in km_of.items()},
                 z_jangjin=round(float(dem.sample([st["장진"][0]], [st["장진"][1]])[0])), z_pass=round(float(ez.max())),
                 incline_km=round(km_of["황초령"] - km_of["보장"], 1), incline_rise_m=round(zat("황초령") - zat("보장")),
                 incline_avg_permil=round((zat("황초령") - zat("보장")) / (km_of["황초령"] - km_of["보장"])), incline_max_permil=round(float(g500[i0:i1].max())),
                 steep_from_km=round(float(eds[steep[0]]) / 1000, 1), steep_from_z=round(float(ez[steep[0]])),
                 avg_permil_all=round((zat("고토") - zat("영광")) / km_of["고토"], 1), direct_km=round(st_m["영광"].distance(st_m["고토"]) / 1000, 1))
    print("  기존선", exist, flush=True)

    z, tr = grid_z(dem)
    import shapely
    H, W = z.shape
    xs, ys = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    X, Y = tr * (xs, ys)
    dist = shapely.distance(ex, shapely.points(X.ravel(), Y.ravel())).reshape(H, W)
    ok = (dist <= CORRIDOR_M) & ~np.isnan(z)
    rc_of = lambda p: (int((~tr * (p.x, p.y))[1]), int((~tr * (p.x, p.y))[0]))
    a_rc, b_rc = rc_of(st_m["영광"]), rc_of(st_m["고토"])
    za, zb = float(z[a_rc]), float(z[b_rc])
    print(f"  격자 {z.shape}, 탐색 칸 {int(ok.sum()):,}, 영광 {za:.0f} m → 고토 {zb:.0f} m", flush=True)

    U = B.STRUCT_UNIT
    rows, feats, prof = [], [], {"기존선": dict(km=[round(float(d) / 1000, 2) for d in eds[::2]], z=[round(float(v)) for v in ez[::2]])}
    only = sys.argv[1:]
    for key, name, grades, rack_min, (v_ad, v_rack) in OPTIONS:
        if only and key not in only:
            continue
        print(f"  {name} 탐색", flush=True)
        path = search(z, ok & (dist <= RACK_CORRIDOR_M) if rack_min else ok, tr, a_rc, za, b_rc, zb, grades)
        P = np.array([tr * (c + 0.5, r + 0.5) for r, c, _ in path])
        P[0], P[-1] = (st_m["영광"].x, st_m["영광"].y), (st_m["고토"].x, st_m["고토"].y)
        zt = np.array([p[2] for p in path])
        seg = np.hypot(*np.diff(P, axis=0).T)
        cum = np.concatenate([[0.0], np.cumsum(seg)])
        gr = np.diff(zt) / seg * 1000
        hdg = np.degrees(np.arctan2(np.diff(P[:, 1]), np.diff(P[:, 0])))
        turn = float(np.abs((np.diff(hdg) + 180) % 360 - 180).sum())
        line = LineString(P)
        ds, zg = sample(dem, line)
        zp = np.interp(ds, cum, zt)
        d = zp - zg
        tun, bri = d < -B.CUT_TUNNEL, d > B.FILL_BRIDGE
        w = 0.05
        tl, bl = runs(tun, ds), runs(bri, ds)
        L = line.length / 1000
        tk, bk = float(tun.sum() * w), float(bri.sum() * w)
        rk = float(seg[gr >= rack_min].sum() / 1000) if rack_min else 0.0
        civ = ((L - tk - bk) * U["earth"] + bk * U["bridge"] + tk * U["tunnel"] + L * U["track"]) / B.m05.VAL["eok"]
        run = (L - rk) / v_ad * 60 + (rk / v_rack * 60 if rk else 0.0)
        rows.append(dict(key=key, name=name, max_grade_permil=max(grades), length_km=round(L, 1), exist_km=exist["length_km"], rise_m=round(zb - za), tunnel_km=round(tk, 1), bridge_km=round(bk, 1),
                         n_tunnel=len(tl), longest_tunnel_km=round(float(max((b - a for a, b in tl), default=0.0)) / 1000, 1), n_bridge=len(bl), max_fill_m=round(float(d.max())), max_cover_m=round(float(-d.min())),
                         turn_deg=round(turn), loops=round(turn / 360, 1), rack_km=round(rk, 1), full_grade_km=round(float(seg[gr >= max(grades) - 0.01].sum() / 1000), 1),
                         dev_max_km=round(float(shapely.distance(ex, shapely.points(P)).max()) / 1000, 1), cost_civil_tn=round(civ, 2), run_min=round(run), v_adhesion=v_ad, v_rack=v_rack))
        print("   ", rows[-1], flush=True)
        prof[name] = dict(km=[round(float(x) / 1000, 2) for x in ds[::4]], z=[round(float(v)) for v in zp[::4]], ground=[round(float(v)) for v in zg[::4]])
        sm = LineString(chaikin(P))
        feats.append(dict(type="Feature", properties=dict(key=key, name="함흥–장진 검토: " + name, kind="검토용 선형(채택 아님)", length_km=round(L, 1), tunnel_km=round(tk, 1), bridge_km=round(bk, 1), rack_km=round(rk, 1)),
                          geometry=mapping(B.to_wgs(sm).simplify(0.0002))))
    # 또아리굴만으로 오를 때(계산식): 골짜기 바닥을 기존선으로 가다가 급해지는 곳부터 고토 높이까지 제자리에서 돈다
    rise = zb - exist["steep_from_z"]
    horiz = (km_of["고토"] - exist["steep_from_km"])
    spiral = []
    for g in (25.0, 35.0):
        need = rise / g                                      # km
        extra = max(need - horiz, 0.0)
        for R in SPIRAL_R:
            spiral.append(dict(grade_permil=g, radius_m=R, rise_m=round(rise), need_km=round(need, 1), horiz_km=round(horiz, 1), extra_km=round(extra, 1),
                               loops=round(extra * 1000 / (2 * math.pi * R), 1), rise_per_loop_m=round(2 * math.pi * R * g / 1000, 1),
                               cost_tunnel_tn=round(extra * (U["tunnel"] + U["track"]) / B.m05.VAL["eok"], 2)))
    print("  또아리굴", spiral)
    for nm, g_ in (("기존선(강삭 구간 포함)", ex), ("고원 구간(고토–장진–사수, 기존선)", plateau), ("함흥–영광(기존선)", hy)):
        feats.append(dict(type="Feature", properties=dict(key="ex", name="함흥–장진: " + nm, kind="기존선"), geometry=mapping(B.to_wgs(g_).simplify(0.0002))))
    for k in ("영광", "보장", "황초령", "고토", "장진"):
        feats.append(dict(type="Feature", properties=dict(key="pt", name=k), geometry=dict(type="Point", coordinates=[round(st[k][0], 5), round(st[k][1], 5)])))
    if only:
        print("일부만 계산: 파일을 쓰지 않음")
        return
    pd.DataFrame(rows).to_csv(DATA / "jangjin_options.csv", index=False, encoding="utf-8-sig")
    (DATA / "jangjin_profiles.json").write_text(json.dumps(dict(exist=exist, spiral=spiral, profiles=prof, cell_m=CELL, corridor_m=CORRIDOR_M, eps=EPS, fill_max_m=FILL_MAX), ensure_ascii=False), encoding="utf-8")
    (GIS / "jangjin_options.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=feats), ensure_ascii=False), encoding="utf-8")
    print("jangjin written")


if __name__ == "__main__":
    main()
