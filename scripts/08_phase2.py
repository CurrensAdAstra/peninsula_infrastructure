"""2단계(장기계획): 기존선 네 노선을 최대한 직선화한다. 새 노선은 놓지 않는다.

사용자 결정
  2026-12-26  평양–원산과 중간 세로 축은 화물 위주, 개마고원은 일반열차로 접속, 장기계획
  2026-12-27  새 화물선을 곧게 긋지 않는다. "기존 선형을 최대한 직선화하는 수준으로만" 한다.
              노선은 평양–원산, 서울–원산, 신안주–강계, 길주–혜산(v0.3.21)

방법
  OSM 철도망의 최단경로를 기존선으로 본다. 시가지 밖 구간은 허용 폭(tol)으로 꼭짓점을 줄이고(Douglas–Peucker)
  반경 R 원곡선을 맞춘다. 곡선이 들어가지 않는 곳은 꼭짓점을 더 줄이므로 실제 벗어남은 허용 폭보다 클 수 있다.
  시가지 안(시가지 다각형 + 300 m)은 기존선을 그대로 둔다.
  종단·터널·교량 후보 기준은 1단계와 같다(깎기 50 m 초과 터널, 쌓기 12 m 초과 교량).
  직선화 정도 셋을 계산하고 가장 큰 것(허용 폭 1 km, R 1,100 m)을 채택한다. 허용 폭과 반경은 가정이다.
  기존선에서 50 m 넘게 벗어난 곳을 "새 노반"으로 센다.
  서울–원산은 북측(군사분계선–평강–원산)만 계산한다. 군사분계선–평강은 선로가 없어 곧은 선으로 잇는다.

출력  data/phase2_lines.csv, data/phase2_tunnels.csv, data/phase2_summary.json, gis/phase2_lines.geojson
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from shapely.geometry import LineString, Point, mapping
from shapely.ops import substring, unary_union

from common import DATA, GIS, METRIC_CRS

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("m03b", HERE / "03b_alignment_alternatives.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

# 직선화 정도: (기호, 이름, 기존선에서 벗어나는 폭 m, 곡선반경 m). None은 기존선 그대로
LEVELS = [("as", "기존선 그대로", None, None), ("s", "작게(허용 폭 100 m, R 600 m)", 100.0, 600.0),
          ("m", "중간(허용 폭 300 m, R 1,100 m)", 300.0, 1100.0), ("l", "최대(허용 폭 1 km, R 1,100 m)", 1000.0, 1100.0)]
ADOPT = "l"
NEW_M = 50.0                        # 기존선에서 이보다 멀면 새 노반
TOWN_MARGIN = 300.0                 # 시가지 둘레 여유(m): 이 안은 기존선 그대로
MIN_PIECE = 2000.0                  # 이보다 짧은 시가지 밖 구간은 그대로 둔다
BENCH_EOK_KM = 43413 / 145.1        # 중앙선 도담–영천 복선전철(기존 단선 선형개량, 2024.12 개통) 총사업비 ÷ 연장 = 299억 원/km. 05의 벤치마크 표와 같은 값
V_MAX = {"화물": 100.0, "일반열차": 150.0}   # 소요시간 어림에 쓰는 최고속도(km/h)

EXTRA = {"백마고지": 1939806959, "평강": 1974906192, "강계": 1906055052, "혜산": 4252336537, "길주": 2310180007}
# code, 이름, 기존선 이름, 쓰임, 기울기 기호, 경로를 잡는 역
LINES = [
    dict(code="P2-A", name="평양–원산", lines="평라선·강원선", use="화물", grade="f", via=["평양", "원산"]),
    dict(code="P2-B", name="서울–원산(북측: 군사분계선–평강–원산)", lines="경원선·강원선", use="화물", grade="f", via=["평강", "원산"]),
    dict(code="P2-C", name="신안주–강계", lines="개천선·만포선", use="화물", grade="f", via=["신안주", "강계"]),
    dict(code="P2-D", name="길주–혜산", lines="백두산청년선", use="일반열차", grade="m", via=["길주", "혜산"]),
]
GRADE_LAB = {"f": 12.5, "m": 25.0}


def straighten(ex, tol, R, towns):
    """기존선 ex(미터)를 시가지 밖에서만 tol 안으로 곧게 편다."""
    if tol is None:
        return ex.simplify(15.0)
    inside = ex.intersection(towns)
    cuts = sorted({0.0, ex.length} | {round(ex.project(Point(c)), 1) for g in getattr(inside, "geoms", [inside]) if not g.is_empty
                                      for c in (g.coords[0], g.coords[-1])})
    coords = []
    for d0, d1 in zip(cuts, cuts[1:]):
        if d1 - d0 < 1.0:
            continue
        piece = substring(ex, d0, d1)
        out_town = not towns.contains(piece.interpolate(0.5, normalized=True))
        if out_town and piece.length > MIN_PIECE:
            v = B.fit_radius(list(piece.simplify(tol).coords), R, keep=[piece.coords[0], piece.coords[-1]])
            c = list(B.fillet(v, R).coords)
        else:
            c = list(piece.simplify(15.0).coords)
        coords += c if not coords else c[1:]
    return LineString(coords)


def main():
    B.STATION.update(EXTRA)
    st = B.stations()
    st_m = {k: B.to_m(Point(v)) for k, v in st.items()}
    kp_m = B.to_m(B.kp_polygon())
    hyr = B.m03.load_hydrorivers()
    hyr_m = hyr.to_crs(METRIC_CRS)
    osm_riv = B.m03.load_osm_rivers()
    osm = (osm_riv, osm_riv.to_crs(METRIC_CRS))
    dem = B.m03.DEM()
    built = unary_union(B.builtup_polygons())
    towns = built.buffer(TOWN_MARGIN)
    RG, rc, _ = B.m02.build_rail_graph()
    places = [(e_.get("tags", {}).get("name", ""), B.to_m(Point(e_["lon"], e_["lat"]))) for e_ in B.m02.load("places")
              if e_.get("tags", {}).get("place") in ("city", "town") and e_.get("tags", {}).get("name")
              and all("가" <= ch <= "힣" for ch in e_["tags"]["name"])]   # 한글 이름만(국경 너머 지명 제외)

    def near(pt):
        nm, d = min(((nm, p.distance(pt)) for nm, p in places), key=lambda x: x[1])
        return nm, round(d / 1000, 1)

    exist = {ln["code"]: B.graph_route(RG, rc, st, ln["via"]) for ln in LINES}
    gw = LineString([st_m["백마고지"], st_m["평강"]])
    mdl = gw.interpolate(B.first_crossing(gw, kp_m))
    gap = LineString([mdl, st_m["평강"]])           # 경원선 군사분계선–평강: 선로가 없다(복원 구간)
    south = B.graph_route(RG, rc, st, ["서울", "백마고지"])   # 남측 기존 경원선(참고용 연장)
    south_gap = st_m["백마고지"].distance(mdl)
    for ln in LINES:
        g = exist[ln["code"]]
        seq = []
        for d in np.arange(0, g.length, 2000.0):
            nm, dk = near(g.interpolate(d))
            if dk < 2.5 and nm not in seq:
                seq.append(nm)
        ln["towns"] = seq
        print(f"  {ln['code']} 기존선 {g.length / 1000:.1f} km: {' · '.join(seq)}")
    print(f"  복원 구간 {gap.length / 1000:.1f} km, 남측 서울–백마고지 {south.length / 1000:.1f} km, 백마고지–군사분계선 {south_gap / 1000:.1f} km")

    rows, trows, feats = [], [], []
    for ln in LINES:
        ex, tag = exist[ln["code"]], ln["grade"]
        for key, lab, tol, R in LEVELS:
            line = straighten(ex, tol, R, towns)
            ref, glen = ex, 0.0
            if ln["code"] == "P2-B":               # 복원 구간을 남쪽 끝에 붙인다(어느 정도에서나 새 노반)
                line = LineString(list(gap.coords)[:-1] + list(line.coords))
                ref, glen = unary_union([ex, gap]), gap.length
            ev = B.evaluate_leg(line, dem, hyr, hyr_m, osm)
            ds, z, p = ev["profile"]["ds"], ev["profile"]["z"], ev["profile"][f"p_{tag}"]
            w = np.gradient(ds)
            dev = shapely.distance(ref, shapely.points([line.interpolate(d).coords[0] for d in ds]))
            new = (dev > NEW_M) | (ds < glen)
            tun, bri = (z - p) > B.CUT_TUNNEL, (p - z) > B.FILL_BRIDGE
            km = lambda m: float(w[m].sum() / 1000)
            L = line.length / 1000
            Rr = ev["R"]
            vc = np.sqrt(Rr * B.CANT_SUM / 11.8)
            tl = ev[f"runs_{tag}"]["터널 후보"]
            U = B.STRUCT_UNIT
            civ = (km(new & ~tun & ~bri) * U["earth"] + km(new & bri) * U["bridge"] + km(new & tun) * U["tunnel"] + L * U["track"]) / B.m05.VAL["eok"]
            o = "m" if tag == "f" else "f"
            po = ev["profile"][f"p_{o}"]
            row = dict(code=ln["code"], name=ln["name"], lines=ln["lines"], use=ln["use"], towns=" · ".join(ln["towns"]), grade_permil=GRADE_LAB[tag], level=key, level_name=lab, adopted=key == ADOPT,
                       tol_m=tol, radius_m=R, length_km=round(L, 1), exist_km=round(ex.length / 1000 + (gap.length / 1000 if ln["code"] == "P2-B" else 0), 1),
                       new_km=round(km(new), 1), dev_max_m=round(float(dev.max())), tunnel_km=round(km(tun), 1), bridge_km=round(km(bri), 1),
                       tunnel_new_km=round(km(new & tun), 1), bridge_new_km=round(km(new & bri), 1), n_tunnel=len(tl), longest_tunnel_km=round(max((t[2] for t in tl), default=0.0), 1),
                       r_lt600_km=round(km(Rr < 600), 1), r_lt1100_km=round(km(Rr < 1100), 1), x_large=ev["x_large"], x_medium=ev["x_medium"],
                       town_km=round(line.intersection(built).length / 1000, 1), run_min=round(float((w / 1000 / np.minimum(V_MAX[ln["use"]], vc)).sum() * 60)),
                       cost_civil_tn=round(civ, 2), cost_bench_tn=round(L * BENCH_EOK_KM / B.m05.VAL["eok"], 2),
                       alt_grade_permil=GRADE_LAB[o], alt_tunnel_km=round(km((z - po) > B.CUT_TUNNEL), 1), alt_bridge_km=round(km((po - z) > B.FILL_BRIDGE), 1))
            rows.append(row)
            print(f"  {ln['code']} {key}: {row['length_km']} km(기존 {row['exist_km']}) 새 노반 {row['new_km']} 터널 {row['tunnel_km']}(새 {row['tunnel_new_km']}) 교량 {row['bridge_km']}(새 {row['bridge_new_km']}) "
                  f"최장 {row['longest_tunnel_km']} R<600 {row['r_lt600_km']} R<1100 {row['r_lt1100_km']} 노반 {row['cost_civil_tn']}조 벤치 {row['cost_bench_tn']}조 {row['run_min']}분", flush=True)
            if key == ADOPT:
                trows += [dict(code=ln["code"], from_km=round(t0, 1), to_km=round(t1, 1), length_km=round(Lt, 1), cover_max_m=round(d)) for t0, t1, Lt, d in tl]
                feats.append(dict(type="Feature", properties=dict(code=ln["code"], name=ln["name"], lines=ln["lines"], use=ln["use"], adopted=True, kind=f"기존선 직선화({ln['use']})",
                                                                  length_km=row["length_km"], exist_km=row["exist_km"], new_km=row["new_km"], tunnel_km=row["tunnel_km"], bridge_km=row["bridge_km"]),
                                  geometry=mapping(B.to_wgs(line).simplify(0.0002))))
    for k, pt in {"평양": st_m["평양"], "원산": st_m["원산"], "평강": st_m["평강"], "신안주": st_m["신안주"], "강계": st_m["강계"], "혜산": st_m["혜산"], "길주": st_m["길주"],
                  "군사분계선(경원선)": mdl}.items():
        wp = B.to_wgs(pt)
        feats.append(dict(type="Feature", properties=dict(code="P2-N", name=k, kind="접속역"), geometry=dict(type="Point", coordinates=[round(wp.x, 5), round(wp.y, 5)])))
    mw = B.to_wgs(mdl)
    pd.DataFrame(rows).to_csv(DATA / "phase2_lines.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(trows).to_csv(DATA / "phase2_tunnels.csv", index=False, encoding="utf-8-sig")
    (GIS / "phase2_lines.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=feats), ensure_ascii=False), encoding="utf-8")
    (DATA / "phase2_summary.json").write_text(json.dumps(dict(adopt=ADOPT, levels=[dict(key=k, name=n, tol_m=t, radius_m=r) for k, n, t, r in LEVELS], new_m=NEW_M,
                                                              south_km=round(south.length / 1000, 1), south_gap_km=round(south_gap / 1000, 1),
                                                              gap_km=round(gap.length / 1000, 1), mdl=[round(mw.x, 4), round(mw.y, 4)], bench_eok_km=round(BENCH_EOK_KM),
                                                              v_max=V_MAX), ensure_ascii=False, indent=1), encoding="utf-8")
    print("phase2 written")


if __name__ == "__main__":
    main()
