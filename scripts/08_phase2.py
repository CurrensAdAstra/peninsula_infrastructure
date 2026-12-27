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

  v0.3.22: 압록강–두만강 국경 철도는 선형을 펴지 않고 현황만 잰다(BORDER). 남측 연결(SOUTH)은 경로와 연장만 싣는다.

출력  data/phase2_lines.csv, data/phase2_tunnels.csv, data/phase2_border.csv, data/phase2_summary.json, gis/phase2_lines.geojson
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import LineString, Point, mapping
from shapely.ops import substring, unary_union

from common import CACHE, DATA, GIS, METRIC_CRS, USER_AGENT

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("m03b", HERE / "03b_alignment_alternatives.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

# 01의 OSM 철도 자료는 북위 42.8°에서 끊겨 함북선 북쪽(남양·온성)이 없다. 그 부분만 따로 받아 붙인다
NORTH_BBOX = "(42.70,129.60,43.10,130.50)"
_load = B.m02.load


def _load_rail_north():
    import gzip
    import urllib.parse
    import urllib.request
    f = CACHE / "osm_rail_north.json.gz"
    if not f.exists():
        q = f'[out:json][timeout:120];way["railway"~"^(rail|construction|proposed|disused|narrow_gauge)$"]{NORTH_BBOX};out body geom;'
        req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=180) as r, gzip.open(f, "wt", encoding="utf-8") as o:
            o.write(r.read().decode("utf-8"))
    with gzip.open(f, "rt", encoding="utf-8") as fh:
        return json.load(fh)["elements"]


def _load(name, _orig=_load):
    d = _orig(name)
    if name == "rail":
        ids = {e["id"] for e in d}
        d = d + [e for e in _load_rail_north() if e["id"] not in ids]
    return d


B.m02.load = _load

# 직선화 정도: (기호, 이름, 기존선에서 벗어나는 폭 m, 곡선반경 m). None은 기존선 그대로
LEVELS = [("as", "기존선 그대로", None, None), ("s", "작게(허용 폭 100 m, R 600 m)", 100.0, 600.0),
          ("m", "중간(허용 폭 300 m, R 1,100 m)", 300.0, 1100.0), ("l", "최대(허용 폭 1 km, R 1,100 m)", 1000.0, 1100.0)]
ADOPT = "l"
NEW_M = 50.0                        # 기존선에서 이보다 멀면 새 노반
TOWN_MARGIN = 300.0                 # 시가지 둘레 여유(m): 이 안은 기존선 그대로
MIN_PIECE = 2000.0                  # 이보다 짧은 시가지 밖 구간은 그대로 둔다
BENCH_EOK_KM = 43413 / 145.1        # 중앙선 도담–영천 복선전철(기존 단선 선형개량, 2024.12 개통) 총사업비 ÷ 연장 = 299억 원/km. 05의 벤치마크 표와 같은 값
HS_LEVEL = ("hs", "고속화(허용 폭 1 km, R 2,900 m)", 1000.0, 2900.0)   # 경원선만: 설계속도 250 km/h 곡선반경
XL_LEVEL = ("x", "더 크게(허용 폭 5 km, R 1,100 m)", 5000.0, 1100.0)   # v0.3.27(사용자 결정): 사리원–원산, 개성–평산 쪽만 "최대한" 더 편다
V_MAX = {"화물": 100.0, "일반열차": 150.0, "고속전철": 250.0}   # 소요시간 어림에 쓰는 최고속도(km/h)

EXTRA = {"백마고지": 1939806959, "평강": 1974906192, "강계": 1906055052, "혜산": 4252336537, "길주": 2310180007,
         "만포": 2088193237, "삼지연": 14357696072, "무산": 1932707324, "회령": 4262142388, "두만강": 4260775818,
         "백암": 2109986240, "남포": 7575206424, "서해갑문": 2349793462, "철광": 1886614743, "신천": 5269207360, "청수": 3517631768, "평산": 14472624336, "세포": 2506817157, "청량리": 3436803670, "강릉": 8223919750, "제진": 2272337436}
# code, 이름, 기존선 이름, 쓰임, 기울기 기호, 경로를 잡는 역
LINES = [
    # v0.3.24(사용자 결정): 평양–원산은 추가령구조곡을 이용한다 = 평양–평산(평부선) – 평산–세포(청년이천선) – 세포–원산(강원선, 서울–원산과 같은 선로).
    # 새로 손대는 곳은 평산–세포뿐이다. 종전 경로(평라선·강원선 북쪽 길)는 비교용으로만 계산한다
    # v0.3.25(사용자 결정): 2단계는 경원선(서울–원산)만 고속전철, 나머지는 전부 일반열차(25‰)
    # v0.3.27(사용자 결정): 사리원–원산, 개성–평산 쪽은 최대한 곧게. 사리원–평산·개성–평산(평부선)을 직선화 대상에 넣고 세 구간은 허용 폭 5 km로 편다
    dict(code="P2-H", name="평양–원산(추가령구조곡 경유): 사리원–평산", lines="평부선", use="일반열차", grade="m", via=["사리원", "평산"], adopt="x", extra=[XL_LEVEL]),
    dict(code="P2-A", name="평양–원산(추가령구조곡 경유): 평산–세포", lines="청년이천선", use="일반열차", grade="m", via=["평산", "세포"], adopt="x", extra=[XL_LEVEL]),
    dict(code="P2-I", name="개성–평산", lines="평부선", use="일반열차", grade="m", via=["개성", "평산"], adopt="x", extra=[XL_LEVEL]),
    dict(code="P2-A0", name="평양–원산 종전 경로(비교용)", lines="평라선·강원선", use="일반열차", grade="m", via=["평양", "원산"], adopt="none"),
    dict(code="P2-B", name="서울–원산(북측: 군사분계선–평강–원산)", lines="경원선·강원선", use="고속전철", grade="f", via=["평강", "원산"], adopt="hs", extra=[HS_LEVEL]),
    dict(code="P2-C", name="신안주–강계", lines="개천선·만포선", use="일반열차", grade="m", via=["신안주", "강계"]),
    dict(code="P2-F", name="평양–남포–해주", lines="평남선·서해갑문선·은률선·황해청년선", use="일반열차", grade="m", via=["평양", "남포", "서해갑문", "철광", "해주"]),   # v0.3.25(사용자 결정)
    dict(code="P2-D", name="길주–혜산", lines="백두산청년선", use="일반열차", grade="m", via=["길주", "혜산"]),
]
# 압록강–두만강 국경 철도(v0.3.22, 사용자 결정 2026-12-27): 선형을 펴지 않는다. 기존 선형 위에서 노반 공사, 현대화, 용량 확대만 한다
BORDER = [
    dict(code="P2-E0", name="정주–청수", lines="평북선", via=["정주", "청수"]),   # v0.3.25: 신의주–만포 연결의 서쪽 부분
    dict(code="P2-E1", name="강계–만포", lines="만포선", via=["강계", "만포"]),
    dict(code="P2-E2", name="만포–혜산", lines="북부내륙선", via=["만포", "혜산"]),
    dict(code="P2-E3", name="혜산–삼지연", lines="삼지연선", via=["혜산", "삼지연"]),
    dict(code="P2-E6", name="백암–무산(개궤)", lines="백무선(협궤 762 mm → 표준궤)", via=["백암", "무산"], narrow=True),   # v0.3.23(사용자 결정)
    dict(code="P2-E4", name="무산–회령", lines="무산선·함북선", via=["무산", "회령"]),
    dict(code="P2-E5", name="회령–두만강", lines="함북선·홍의선", via=["회령", "두만강"]),
]
# 남측 연결(v0.3.22, 사용자 결정): 서울역·청량리역(경원선), 강릉역(동해선). 남측 기존선·건설 중 선로의 경로와 연장만 싣는다(계산·사업비 없음)
SOUTH = [
    dict(code="S-1", name="서울역–청량리역", lines="경원선(서울 시내)", via=["서울", "청량리"], to="서울–원산"),
    dict(code="S-2", name="청량리역–백마고지역", lines="경원선", via=["청량리", "백마고지"], to="서울–원산"),
    dict(code="S-4", name="서울역–도라산역", lines="경의선(고속전철 계획 구간)", via=["서울", "도라산"], to="경의고속철도(1단계)", use="남측고속"),   # v0.3.25(사용자 결정): 서울–개성은 고속전철
    dict(code="S-3", name="강릉역–제진역", lines="동해선(동해북부선)", via=["강릉", "제진"], to="동해선 축(1단계)"),
]
BORDER_GAP = ("삼지연", "무산")     # 곧바로 잇는 선로가 없는 구간. v0.3.23부터 백무선 개궤(백암–무산)로 돌아서 잇는다
AMNOK_LAM, AMNOK_R = 1.0, 1100.0   # 청수–만포 신설: 지형을 따르는 선(λ=1), 일반철도 곡선반경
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

    rows, trows, feats, adopted_geom = [], [], [], {}
    for ln in LINES:
        ex, tag = exist[ln["code"]], ln["grade"]
        for key, lab, tol, R in LEVELS + ln.get("extra", []):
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
            row = dict(code=ln["code"], name=ln["name"], lines=ln["lines"], use=ln["use"], towns=" · ".join(ln["towns"]), grade_permil=GRADE_LAB[tag], level=key, level_name=lab, adopted=key == ln.get("adopt", ADOPT),
                       tol_m=tol, radius_m=R, length_km=round(L, 1), exist_km=round(ex.length / 1000 + (gap.length / 1000 if ln["code"] == "P2-B" else 0), 1),
                       new_km=round(km(new), 1), dev_max_m=round(float(dev.max())), mount_share=round(ev["terrain"]["산지"], 3), elev_max_m=round(float(z.max())), tunnel_km=round(km(tun), 1), bridge_km=round(km(bri), 1),
                       tunnel_new_km=round(km(new & tun), 1), bridge_new_km=round(km(new & bri), 1), n_tunnel=len(tl), longest_tunnel_km=round(max((t[2] for t in tl), default=0.0), 1),
                       r_lt600_km=round(km(Rr < 600), 1), r_lt1100_km=round(km(Rr < 1100), 1), x_large=ev["x_large"], x_medium=ev["x_medium"],
                       town_km=round(line.intersection(built).length / 1000, 1), run_min=round(float((w / 1000 / np.minimum(V_MAX[ln["use"]], vc)).sum() * 60)),
                       cost_civil_tn=round(civ, 2), cost_bench_tn=round(L * BENCH_EOK_KM / B.m05.VAL["eok"], 2),
                       alt_grade_permil=GRADE_LAB[o], alt_tunnel_km=round(km((z - po) > B.CUT_TUNNEL), 1), alt_bridge_km=round(km((po - z) > B.FILL_BRIDGE), 1))
            rows.append(row)
            print(f"  {ln['code']} {key}: {row['length_km']} km(기존 {row['exist_km']}) 새 노반 {row['new_km']} 터널 {row['tunnel_km']}(새 {row['tunnel_new_km']}) 교량 {row['bridge_km']}(새 {row['bridge_new_km']}) "
                  f"최장 {row['longest_tunnel_km']} R<600 {row['r_lt600_km']} R<1100 {row['r_lt1100_km']} 노반 {row['cost_civil_tn']}조 벤치 {row['cost_bench_tn']}조 {row['run_min']}분", flush=True)
            if key == ln.get("adopt", ADOPT) and key == "as":
                feats.append(dict(type="Feature", properties=dict(code=ln["code"], name=ln["name"], lines=ln["lines"], use="그대로", adopted=True, kind="기존선 그대로 이용", keep_km=row["exist_km"]),
                                  geometry=mapping(B.to_wgs(line).simplify(0.0002))))
            elif key == ln.get("adopt", ADOPT):
                adopted_geom[ln["code"]] = line
                trows += [dict(code=ln["code"], from_km=round(t0, 1), to_km=round(t1, 1), length_km=round(Lt, 1), cover_max_m=round(d)) for t0, t1, Lt, d in tl]
                feats.append(dict(type="Feature", properties=dict(code=ln["code"], name=ln["name"], lines=ln["lines"], use=ln["use"], adopted=True, kind=f"기존선 직선화({ln['use']})",
                                                                  length_km=row["length_km"], exist_km=row["exist_km"], new_km=row["new_km"], tunnel_km=row["tunnel_km"], bridge_km=row["bridge_km"]),
                                  geometry=mapping(B.to_wgs(line).simplify(0.0002))))
    # 평양–원산(추가령구조곡 경유)의 구성: 평양–평산은 기존선 그대로, 세포–원산은 서울–원산 직선화 선형의 일부
    py_ps = B.graph_route(RG, rc, st, ["평양", "사리원"])
    sp_ws = B.graph_route(RG, rc, st, ["세포", "원산"])
    bline = adopted_geom["P2-B"]
    a_route = dict(py_sr_km=round(py_ps.length / 1000, 1), sr_ps_exist_km=round(exist["P2-H"].length / 1000, 1), sr_ps_new_km=round(adopted_geom["P2-H"].length / 1000, 1), ps_sp_exist_km=round(exist["P2-A"].length / 1000, 1), ps_sp_new_km=round(adopted_geom["P2-A"].length / 1000, 1),
                   sp_ws_exist_km=round(sp_ws.length / 1000, 1), sp_ws_new_km=round((bline.length - bline.project(st_m["세포"])) / 1000, 1),
                   old_km=round(exist["P2-A0"].length / 1000, 1), direct_km=round(st_m["평양"].distance(st_m["원산"]) / 1000, 1))
    feats.append(dict(type="Feature", properties=dict(code="P2-A1", name="평양–원산(추가령구조곡 경유): 평양–사리원", lines="평부선", use="그대로", adopted=True, kind="기존선 그대로 이용", keep_km=a_route["py_sr_km"]),
                      geometry=mapping(B.to_wgs(py_ps).simplify(0.0002))))
    print(f"  평양–원산 구성 {a_route}")
    for k, pt in {"사리원": st_m["사리원"], "개성": st_m["개성"], "남포": st_m["남포"], "해주": st_m["해주"], "평산": st_m["평산"], "세포": st_m["세포"], "평양": st_m["평양"], "원산": st_m["원산"], "평강": st_m["평강"], "신안주": st_m["신안주"], "강계": st_m["강계"], "혜산": st_m["혜산"], "길주": st_m["길주"],
                  "군사분계선(경원선)": mdl}.items():
        wp = B.to_wgs(pt)
        feats.append(dict(type="Feature", properties=dict(code="P2-N", name=k, kind="접속역"), geometry=dict(type="Point", coordinates=[round(wp.x, 5), round(wp.y, 5)])))
    # 국경 철도: 기존 선형 그대로(개량 대상)의 현황만 잰다
    urows = []
    NG, nc = B.m02.build_graph(B.m02.load("rail"), lambda t: t.get("railway") == "narrow_gauge")   # 협궤만의 그래프: 백무선 경로용
    for ln in BORDER:
        g = B.graph_route(NG, nc, st, ln["via"]) if ln.get("narrow") else B.graph_route(RG, rc, st, ln["via"])
        line = g.simplify(15.0)
        ev = B.evaluate_leg(line, dem, hyr, hyr_m, osm)
        ds, z = ev["profile"]["ds"], ev["profile"]["z"]
        w = np.gradient(ds)
        km = lambda m: float(w[m].sum() / 1000)
        seq = []
        for d in np.arange(0, g.length, 2000.0):
            nm, dk = near(g.interpolate(d))
            if dk < 2.5 and nm not in seq:
                seq.append(nm)
        pm = ev["profile"]["p_m"]
        urows.append(dict(code=ln["code"], name=ln["name"], lines=ln["lines"], gauge="762→1435" if ln.get("narrow") else "1435", towns=" · ".join(seq), length_km=round(g.length / 1000, 1),
                          tunnel_25_km=round(km((z - pm) > B.CUT_TUNNEL), 1), bridge_25_km=round(km((pm - z) > B.FILL_BRIDGE), 1),
                          direct_km=round(st_m[ln["via"][0]].distance(st_m[ln["via"][1]]) / 1000, 1), mount_share=round(ev["terrain"]["산지"], 3),
                          r_lt300_km=round(km(ev["R"] < 300), 1), r_lt600_km=round(km(ev["R"] < 600), 1), elev_min_m=round(float(z.min())), elev_max_m=round(float(z.max())),
                          x_large=ev["x_large"], x_medium=ev["x_medium"], town_km=round(line.intersection(built).length / 1000, 1)))
        print(f"  {ln['code']} {ln['name']}: {urows[-1]}", flush=True)
        feats.append(dict(type="Feature", properties=dict(code=ln["code"], name="국경 철도: " + ln["name"], lines=ln["lines"], use="국경", adopted=True, kind="협궤를 표준궤로 개궤" if ln.get("narrow") else "기존선 개량(노반·현대화·용량 확대)",
                                                          keep_km=urows[-1]["length_km"]), geometry=mapping(B.to_wgs(line).simplify(0.0002))))
    srows = []
    for ln in SOUTH:
        g = B.graph_route(RG, rc, st, ln["via"])
        srows.append(dict(code=ln["code"], name=ln["name"], lines=ln["lines"], length_km=round(g.length / 1000, 1), to=ln["to"]))
        print(f"  {ln['code']} {ln['name']}: {srows[-1]['length_km']} km")
        feats.append(dict(type="Feature", properties=dict(code=ln["code"], name="남측 연결: " + ln["name"], lines=ln["lines"], use=ln.get("use", "남측"), adopted=True, kind="남측 고속전철 계획(선은 기존 경의선 자리)" if ln.get("use") else "남측 선로(기존·건설 중)", keep_km=srows[-1]["length_km"]),
                          geometry=mapping(B.to_wgs(g).simplify(0.0002))))
    feats.append(dict(type="Feature", properties=dict(code="S-X", name="끊긴 구간: 백마고지–군사분계선(곧게 이은 선)", use="끊김", adopted=True, kind="선로 없음(남측 복원 대상)"),
                      geometry=mapping(B.to_wgs(LineString([st_m["백마고지"], mdl])))))
    for k in ("서울", "청량리", "백마고지", "강릉", "제진", "도라산"):
        wp = B.to_wgs(st_m[k])
        feats.append(dict(type="Feature", properties=dict(code="P2-N", name=k + "역", kind="접속역"), geometry=dict(type="Point", coordinates=[round(wp.x, 5), round(wp.y, 5)])))
    # 신의주–만포 연결(v0.3.25, 사용자 결정): 평북선 끝 청수에서 만포까지는 선로가 없어 새로 놓는다. 2단계에서 유일한 신설 구간
    ne = gpd.read_file(f"zip://{CACHE}/ne_10m_admin_0_countries.zip")
    AB = (124.6, 40.2, 126.6, 41.4)
    agrid = B.build_grid(dem, AB, B.to_m(ne.clip((AB[0] - 0.5, AB[1] - 0.5, AB[2] + 0.5, AB[3] + 0.5)).union_all()), kp_m, B.builtup_polygons(), None)
    aline, _ = B.straight_line(agrid, AMNOK_LAM, [(k, (st_m[k].x, st_m[k].y)) for k in ("청수", "만포")], AMNOK_R)
    aev = B.evaluate_leg(aline, dem, hyr, hyr_m, osm)
    aa = B.aggregate([aev])
    atl = [t[2] for t in aev["runs_m"]["터널 후보"]]
    amnok = dict(length_km=round(aev["length_km"], 1), direct_km=round(st_m["청수"].distance(st_m["만포"]) / 1000, 1), tunnel_km=round(aev["tunnel_km_m"], 1), bridge_km=round(aev["bridge_km_m"], 1),
                 n_tunnel=len(atl), longest_tunnel_km=round(max(atl, default=0.0), 1), mount_share=round(aev["terrain"]["산지"], 3), x_large=aev["x_large"], x_medium=aev["x_medium"],
                 cost_civil_tn=round(B.cost_structure(aa, "m"), 2), cost_terrain_tn=round(B.cost_terrain(aa), 2), lam=AMNOK_LAM, radius_m=AMNOK_R,
                 sinuiju_jeongju_km=round(B.graph_route(RG, rc, st, ["신의주", "정주"]).length / 1000, 1), now_km=round(B.graph_route(RG, rc, st, ["신의주", "만포"]).length / 1000, 1))
    print(f"  신의주–만포 신설(청수–만포) {amnok}")
    feats.append(dict(type="Feature", properties=dict(code="P2-G", name="신의주–만포 연결: 청수–만포(신설)", lines="새 선로", use="신설", adopted=True, kind="일반철도 신설 구상",
                                                      length_km=amnok["length_km"], exist_km=0, new_km=amnok["length_km"], tunnel_km=amnok["tunnel_km"], bridge_km=amnok["bridge_km"]),
                      geometry=mapping(B.to_wgs(aline).simplify(0.0003))))
    # 평양–남포–해주의 지름길(참고, 채택하지 않음): 신천–해주를 새로 이으면 은파로 도는 길이 줄어든다
    HB = (125.2, 37.85, 126.0, 38.6)
    hgrid = B.build_grid(dem, HB, B.to_m(ne.clip((HB[0] - 0.5, HB[1] - 0.5, HB[2] + 0.5, HB[3] + 0.5)).union_all()), kp_m, B.builtup_polygons(), None)
    hline, _ = B.straight_line(hgrid, AMNOK_LAM, [(k, (st_m[k].x, st_m[k].y)) for k in ("신천", "해주")], AMNOK_R)
    hev = B.evaluate_leg(hline, dem, hyr, hyr_m, osm)
    ha = B.aggregate([hev])
    shortcut = dict(length_km=round(hev["length_km"], 1), exist_km=round(B.graph_route(RG, rc, st, ["신천", "해주"]).length / 1000, 1), tunnel_km=round(hev["tunnel_km_m"], 1), bridge_km=round(hev["bridge_km_m"], 1),
                    cost_civil_tn=round(B.cost_structure(ha, "m"), 2), cost_terrain_tn=round(B.cost_terrain(ha), 2),
                    py_np_km=round(B.graph_route(RG, rc, st, ["평양", "남포"]).length / 1000, 1), np_hj_km=round(B.graph_route(RG, rc, st, ["남포", "서해갑문", "철광", "해주"]).length / 1000, 1),
                    np_hj_direct_km=round(st_m["남포"].distance(st_m["해주"]) / 1000, 1), py_hj_km=round(B.graph_route(RG, rc, st, ["평양", "해주"]).length / 1000, 1))
    print(f"  신천–해주 지름길(참고) {shortcut}")
    wp = B.to_wgs(st_m["청수"])
    feats.append(dict(type="Feature", properties=dict(code="P2-N", name="청수", kind="접속역"), geometry=dict(type="Point", coordinates=[round(wp.x, 5), round(wp.y, 5)])))
    ga, gb = st_m[BORDER_GAP[0]], st_m[BORDER_GAP[1]]
    bgap = dict(a=BORDER_GAP[0], b=BORDER_GAP[1], direct_km=round(ga.distance(gb) / 1000, 1), detour_km=round(B.graph_route(RG, rc, st, list(BORDER_GAP)).length / 1000, 1))
    feats.append(dict(type="Feature", properties=dict(code="P2-EX", name=f"곧바로 잇는 선로 없음: {bgap['a']}–{bgap['b']}(백암–무산 개궤로 돌아서 이음)", use="끊김", adopted=True, kind="선로 없음(이번에 그리지 않음)"),
                      geometry=mapping(B.to_wgs(LineString([ga, gb])))))
    for k in ("만포", "삼지연", "백암", "무산", "회령", "두만강"):
        wp = B.to_wgs(st_m[k])
        feats.append(dict(type="Feature", properties=dict(code="P2-N", name=k, kind="접속역"), geometry=dict(type="Point", coordinates=[round(wp.x, 5), round(wp.y, 5)])))
    pd.DataFrame(urows).to_csv(DATA / "phase2_border.csv", index=False, encoding="utf-8-sig")
    mw = B.to_wgs(mdl)
    pd.DataFrame(rows).to_csv(DATA / "phase2_lines.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(trows).to_csv(DATA / "phase2_tunnels.csv", index=False, encoding="utf-8-sig")
    (GIS / "phase2_lines.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=feats), ensure_ascii=False), encoding="utf-8")
    (DATA / "phase2_summary.json").write_text(json.dumps(dict(adopt=ADOPT, levels=[dict(key=k, name=n, tol_m=t, radius_m=r) for k, n, t, r in LEVELS], new_m=NEW_M,
                                                              south_km=round(south.length / 1000, 1), border_gap=bgap, amnok=amnok, shortcut=shortcut, hs_level=dict(key=HS_LEVEL[0], name=HS_LEVEL[1]), xl_level=dict(key=XL_LEVEL[0], name=XL_LEVEL[1], tol_m=XL_LEVEL[2], radius_m=XL_LEVEL[3]), a_route=a_route, south=srows, south_gap_km=round(south_gap / 1000, 1),
                                                              gap_km=round(gap.length / 1000, 1), mdl=[round(mw.x, 4), round(mw.y, 4)], bench_eok_km=round(BENCH_EOK_KM),
                                                              v_max=V_MAX), ensure_ascii=False, indent=1), encoding="utf-8")
    print("phase2 written")


if __name__ == "__main__":
    main()
