"""채택 선형(경의고속철도 K1, 동해선 축 K3)을 공구로 나누고 공구별 구성을 계산한다.

v0.2의 61개 개념 공구(W1-01 등)는 기존 철도 참조선을 균등하게 나눈 것이다. 이 스크립트는 v0.3에서
채택한 선형을 따로 나눈 '선형 공구'(K1-01, K3-01 …)를 만든다. 선별용이며 발주 구간이 아니다.

분할 규칙
  1. 경유역(구간 경계)은 항상 공구 경계다.
  2. 구간마다 공구 수 n = round(구간 연장 / TARGET_KM), 최소 1. 구간을 n등분한 점이 기준 경계다.
  3. 기준 경계에서 ±SHIFT_KM 안에서, 터널·교량 후보 구간과 그 앞뒤 CLEAR_STRUCT_KM, 대·중하천 교차점
     앞뒤 CLEAR_RIVER_KM를 피한 가장 가까운 측점으로 옮긴다. 그런 측점이 없으면 기준 경계를 그대로 쓴다.

입력  data/adopted_points_100m.csv(03b), data/alignment_crossings.csv(03b), OSM 지명 캐시(01)
산출  data/lot_register.csv     공구 요약(위치, 지형, 선형, 공종 구성, 하천, 노반·궤도 공사비)
      data/lot_structures.csv   공구별 터널·교량 후보 목록
      data/lot_crossings.csv    공구별 하천 교차 목록
      gis/lots.geojson          공구 선형(LineString)
"""
from __future__ import annotations

import gzip
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from common import CACHE, DATA, GIS, OSM_ATTRIBUTION

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("m05", HERE / "05_build_model.py")
m05 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m05)

TARGET_KM = 20.0          # 공구 목표 연장(v0.2 개념 공구 16~25 km와 같은 크기)
SHIFT_KM = 3.0            # 기준 경계를 옮길 수 있는 범위
CLEAR_STRUCT_KM = 0.3     # 터널·교량 후보 끝에서 띄울 거리
CLEAR_RIVER_KM = 0.5      # 대·중하천 교차점에서 띄울 거리
PLACE_KM = 5.0            # '인접 시·읍'으로 적는 거리
CANT_SUM = 260.0          # 03b와 같음: R = 11.8 V² / 260
LINE = {"서부": dict(code="K1", name="경의고속철도", vmax=350.0),
        "동부": dict(code="K3", name="동해선 축", vmax=260.0)}
DISP = {"MDL": "군사분계선", "국경": "두만강 국경", "고성": "고성(북)", "라선": "라선(라진)", "순안": "순안(평양국제공항)"}
OUT_OF_BASE = set()   # 기본 사업비 밖 구간(v0.3.6부터 없음: 라선–두만강 국경 포함)
UNIT = {k: m05.VAL[v] for k, v in dict(earth="civ_earth", bridge="civ_bridge", tunnel="civ_tunnel", track="civ_track").items()}


R_STD = {"서부": 6100, "동부": 2900}   # 원곡선 반경(03b의 R_FILLET_HSR, R_FILLET)
RAIL_UNIT = {c: m05.VAL[f"rail_{k}"] for c, k in (("flat", "flat"), ("hill", "hill"), ("mount", "mount"))}
ROAD_UNIT = {c: m05.VAL[f"road_{c}"] for c in ("flat", "hill", "mount")}
SUFFIX = ("로동자구", "구역", "시", "읍")


def short_name(n):
    for suf in SUFFIX:
        if n.endswith(suf) and len(n) - len(suf) >= 2:
            return n[:-len(suf)]
    return n


def kp_polygon():
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union
    with gzip.open(CACHE / "osm_border.json.gz", "rt", encoding="utf-8") as f:
        rel = json.load(f)["elements"][0]
    lines = [LineString([(g["lon"], g["lat"]) for g in m["geometry"]]) for m in rel["members"]
             if m["type"] == "way" and "geometry" in m and m.get("role") in ("outer", "")]
    return unary_union(list(polygonize(unary_union(lines))))


def places():
    with gzip.open(CACHE / "osm_places.json.gz", "rt", encoding="utf-8") as f:
        els = json.load(f)["elements"]
    rows = [(e["tags"].get("name:ko") or e["tags"].get("name"), e["lon"], e["lat"], e["tags"].get("place"))
            for e in els if e.get("tags", {}).get("name")]
    df = pd.DataFrame(rows, columns=["name", "lon", "lat", "place"])
    from shapely import contains_xy
    df["kp"] = contains_xy(kp_polygon(), df.lon.values, df.lat.values)   # 공구 이름은 북측 지명에서만 딴다
    return df


def km_between(lon, lat, lons, lats):
    """짧은 거리용 평면 근사(km)."""
    kx = 111.32 * math.cos(math.radians(lat))
    return np.hypot((np.asarray(lons) - lon) * kx, (np.asarray(lats) - lat) * 110.57)


def bearing_word(lon0, lat0, lon1, lat1):
    """(lon0,lat0)에서 본 (lon1,lat1)의 8방위."""
    ang = math.degrees(math.atan2((lon1 - lon0) * math.cos(math.radians(lat0)), lat1 - lat0)) % 360
    return ["북", "북동", "동", "남동", "남", "남서", "서", "북서"][int((ang + 22.5) // 45) % 8]


def runs_of(kind, lo, hi, depth):
    """같은 종류가 이어진 측점 묶음 → (종류, 시작 km, 끝 km, 최대 깊이)."""
    out, i, n = [], 0, len(kind)
    while i < n:
        if kind[i] == "토공":
            i += 1
            continue
        j = i
        while j + 1 < n and kind[j + 1] == kind[i]:
            j += 1
        out.append((kind[i], lo[i], hi[j], float(depth[i:j + 1].max())))
        i = j + 1
    return out


def lot_type(len_km, t, b):
    ts, bs = round(t / len_km, 3), round(b / len_km, 3)
    if ts + bs < 0.10:
        return "토공 위주"
    if ts + bs < 0.25:
        return "일반"
    if ts >= 0.25 and bs < 0.25:
        return "터널 집중"
    if bs >= 0.25 and ts < 0.25:
        return "교량 집중"
    return "터널·교량 혼합"


def main():
    P = pd.read_csv(DATA / "adopted_points_100m.csv")
    X = pd.read_csv(DATA / "alignment_crossings.csv")
    PL = places()
    reg, srows, xrows, feats = [], [], [], []
    for axis, info in LINE.items():
        A = P[P.axis == axis]
        alt = A.alt.iloc[0]
        XA = X[(X.axis == axis) & (X.alt == alt)]
        off, seq = 0.0, 0
        for leg in A.leg.drop_duplicates():
            G = A[A.leg == leg].reset_index(drop=True)
            ch = G.ch_km.values
            L = float(ch[-1])
            # 측점이 대표하는 범위: 앞뒤 측점과의 중간점까지(양 끝은 절반)
            mid = (ch[:-1] + ch[1:]) / 2
            lo, hi = np.r_[0.0, mid], np.r_[mid, L]
            w = hi - lo
            kind = G.kind.values
            xl = XA[XA.leg == leg]
            big = xl[xl.size_class != "소하천"].ch_km.values
            # 경계 후보: 측점 사이 중간점 가운데 구조물 후보와 대·중하천에서 떨어진 곳
            is_st = kind != "토공"
            st_ch = ch[is_st]
            ok = np.ones(len(mid), bool)
            for k, m_ in enumerate(mid):
                if len(st_ch) and np.abs(st_ch - m_).min() < CLEAR_STRUCT_KM + 0.05:
                    ok[k] = False
                elif len(big) and np.abs(big - m_).min() < CLEAR_RIVER_KM:
                    ok[k] = False
            n = max(1, round(L / TARGET_KM))
            cuts, notes = [0.0], []
            for k in range(1, n):
                nom = L * k / n
                d = np.abs(mid - nom)
                cand = np.where(ok & (d <= SHIFT_KM) & (mid > cuts[-1] + 5.0))[0]
                if len(cand):
                    c = float(mid[cand[d[cand].argmin()]])
                    notes.append("" if abs(c - nom) < 0.06 else f"기준 경계에서 {c - nom:+.1f} km 이동(구조물·하천 회피)")
                else:
                    c = float(mid[d.argmin()])
                    notes.append("회피할 자리가 없어 기준 경계 사용")
                cuts.append(c)
            cuts.append(L)
            notes.append("경유역")
            a_name, b_name = leg.split("–")
            for k in range(n):
                c0, c1 = cuts[k], cuts[k + 1]
                sel = (lo >= c0 - 1e-9) & (hi <= c1 + 1e-9)
                g, wk, kd = G[sel], w[sel], kind[sel]
                seq += 1
                lid = f"{info['code']}-{seq:02d}"
                ln = float(wk.sum())
                t_km, b_km = float(wk[kd == "터널 후보"].sum()), float(wk[kd == "교량 후보"].sum())
                # 표에 적는 값(소수 둘째 자리)으로 공사비를 계산해 엑셀 '선형공구' 시트의 수식과 같은 값이 되게 한다
                ln, t_km, b_km = round(ln, 2), round(t_km, 2), round(b_km, 2)
                e_km = round(ln - t_km - b_km, 2)
                dz = g.z.values - g.p.values          # +깎기, −쌓기
                rr = runs_of(kd, lo[sel], hi[sel], np.abs(dz))
                tun = [r for r in rr if r[0] == "터널 후보"]
                bri = [r for r in rr if r[0] == "교량 후보"]
                for j, (kn, s0, s1, dm) in enumerate(rr, 1):
                    i0 = int(np.abs(ch - (s0 + s1) / 2).argmin())
                    srows.append(dict(lot_id=lid, axis=axis, alt=alt, leg=leg, no=j, kind=kn,
                                      from_km=round(off + s0, 2), to_km=round(off + s1, 2), length_km=round(s1 - s0, 2),
                                      max_depth_m=round(dm, 1), lon=G.lon[i0], lat=G.lat[i0]))
                xs = xl[(xl.ch_km >= c0) & (xl.ch_km < c1 if k < n - 1 else xl.ch_km <= c1 + 1e-6)]
                for r in xs.itertuples():
                    xrows.append(dict(lot_id=lid, axis=axis, alt=alt, leg=leg, km=round(off + r.ch_km, 2),
                                      size_class=r.size_class, upland_km2=r.upland_km2,
                                      name=r.name if isinstance(r.name, str) else "", lon=r.lon, lat=r.lat, hyriv_id=r.hyriv_id))
                # 선형
                R = g.radius_m.values.astype(float)
                vlim = np.minimum(info["vmax"], np.sqrt(R * CANT_SUM / 11.8))
                grade = np.abs(np.diff(g.p.values) / np.diff(g.ch_km.values)) if len(g) > 1 else np.array([0.0])  # m/km = ‰
                earth = kd == "토공"
                cutm, fillm = earth & (dz > 0.5), earth & (dz < -0.5)
                # 지명
                # 경계 좌표: 경계 양쪽 측점의 중간(이웃 공구와 같은 점)
                i_a, i_b = int(np.where(sel)[0][0]), int(np.where(sel)[0][-1])
                lon0 = round(float((G.lon[max(i_a - 1, 0)] + G.lon[i_a]) / 2), 5)
                lat0 = round(float((G.lat[max(i_a - 1, 0)] + G.lat[i_a]) / 2), 5)
                lon1 = round(float((G.lon[min(i_b + 1, len(G) - 1)] + G.lon[i_b]) / 2), 5)
                lat1 = round(float((G.lat[min(i_b + 1, len(G) - 1)] + G.lat[i_b]) / 2), 5)
                dmin = np.full(len(PL), 1e9)
                for q in g.iloc[::5].itertuples():
                    dmin = np.minimum(dmin, km_between(q.lon, q.lat, PL.lon.values, PL.lat.values))
                near = PL.assign(d=dmin)[dmin <= PLACE_KM].sort_values("d")
                base = short_name(PL.assign(d=dmin)[PL.kp.values].sort_values("d").name.iloc[0])
                Rm = float(R.min())
                if R_STD[axis] * 0.93 <= Rm < 1e5:      # 100 m 측점 3점으로 잰 반경의 오차(곡선 시·종점) 범위 → 설계 반경
                    Rm = float(R_STD[axis])
                sh = {c: round(float(wk[g.terrain.values == t].sum() / ln), 3) for c, t in (("flat", "평지"), ("hill", "구릉"), ("mount", "산지"))}
                tot_sh = sum(sh.values())

                def end_name(lon, lat, station):
                    if station:
                        return DISP.get(station, station)
                    d = km_between(lon, lat, PL.lon.values, PL.lat.values)
                    i = int(d.argmin())
                    p = PL.iloc[i]
                    if d[i] <= 3.0:
                        return p["name"]
                    return f"{p['name']} {bearing_word(p.lon, p.lat, lon, lat)} {d[i]:.0f} km"
                s_from = end_name(lon0, lat0, a_name if k == 0 else None)
                s_to = end_name(lon1, lat1, b_name if k == n - 1 else None)
                named = sorted({r.name for r in xs.itertuples() if r.size_class == "대하천" and isinstance(r.name, str) and r.name})
                reg.append(dict(
                    lot_id=lid, lot_no=f"{info['name']} 제{seq}공구", lot_name=base, axis=axis, line=info["name"], alt=alt, leg=leg, seq=seq,
                    km_from=round(off + c0, 2), km_to=round(off + c1, 2), length_km=round(ln, 2),
                    from_name=s_from, to_name=s_to,
                    station_from=DISP.get(a_name, a_name) if k == 0 else "", station_to=DISP.get(b_name, b_name) if k == n - 1 else "",
                    start_lon=lon0, start_lat=lat0, end_lon=lon1, end_lat=lat1,
                    places="·".join(f"{r.name}({r.d:.1f} km)" for r in near.head(6).itertuples()),
                    lot_type=lot_type(ln, t_km, b_km),
                    terrain_flat=sh["flat"], terrain_hill=sh["hill"], terrain_mount=sh["mount"],
                    rail_unit_eok=round(sum(sh[c] * RAIL_UNIT[c] for c in sh) / tot_sh, 4),
                    road_unit_eok=round(sum(sh[c] * ROAD_UNIT[c] for c in sh) / tot_sh, 4),
                    relief_median_m=round(float(np.median(g.relief_m.values))),
                    ground_min_m=round(float(g.z.min())), ground_max_m=round(float(g.z.max())),
                    plan_min_m=round(float(g.p.min())), plan_max_m=round(float(g.p.max())),
                    plan_start_m=round(float(g.p.iloc[0])), plan_end_m=round(float(g.p.iloc[-1])),
                    max_grade_permil=round(float(grade.max()), 1),
                    min_radius_m=int(Rm) if Rm < 1e5 else 0,
                    curve_km=round(float(wk[R < 1e5].sum()), 2),
                    vlim_min_kmh=round(float(vlim.min())),
                    run_min=round(float((wk / vlim).sum() * 60), 2),
                    earth_km=round(e_km, 2), tunnel_km=round(t_km, 2), bridge_km=round(b_km, 2),
                    n_tunnel=len(tun), n_bridge=len(bri),
                    longest_tunnel_km=round(max((r[2] - r[1] for r in tun), default=0.0), 2),
                    longest_bridge_km=round(max((r[2] - r[1] for r in bri), default=0.0), 2),
                    max_cut_m=round(float(dz.max()), 1), max_fill_m=round(float(-dz.min()), 1),
                    earth_cut_km=round(float(wk[cutm].sum()), 2), earth_fill_km=round(float(wk[fillm].sum()), 2),
                    earth_cut_mean_m=round(float(np.average(dz[cutm], weights=wk[cutm])), 1) if cutm.any() else 0.0,
                    earth_fill_mean_m=round(float(np.average(-dz[fillm], weights=wk[fillm])), 1) if fillm.any() else 0.0,
                    x_large=int((xs.size_class == "대하천").sum()), x_medium=int((xs.size_class == "중하천").sum()),
                    x_small=int((xs.size_class == "소하천").sum()), major_rivers="·".join(named),
                    cost_earth_eok=round(e_km * UNIT["earth"], 1), cost_bridge_eok=round(b_km * UNIT["bridge"], 1),
                    cost_tunnel_eok=round(t_km * UNIT["tunnel"], 1), cost_track_eok=round(ln * UNIT["track"], 1),
                    in_base_cost="아니오" if leg in OUT_OF_BASE else "예",
                    boundary_note=notes[k], gate="G0 개념", status="미확정"))
                reg[-1]["cost_civil_eok"] = round(sum(reg[-1][f"cost_{c}_eok"] for c in ("earth", "bridge", "tunnel", "track")), 1)
                reg[-1]["cost_per_km_eok"] = round(reg[-1]["cost_civil_eok"] / ln)
                coords = [[float(a), float(b)] for a, b in zip(g.lon, g.lat)]
                # 이웃 공구와 이어지도록 경계 양쪽 측점을 한 점씩 겹친다
                i_first = int(np.where(sel)[0][0])
                if i_first > 0:
                    coords.insert(0, [float((G.lon[i_first - 1] + G.lon[i_first]) / 2), float((G.lat[i_first - 1] + G.lat[i_first]) / 2)])
                i_last = int(np.where(sel)[0][-1])
                if i_last < len(G) - 1:
                    coords.append([float((G.lon[i_last + 1] + G.lon[i_last]) / 2), float((G.lat[i_last + 1] + G.lat[i_last]) / 2)])
                feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=coords),
                                  properties={kk: reg[-1][kk] for kk in ("lot_id", "axis", "line", "leg", "km_from", "km_to", "length_km",
                                                                         "from_name", "to_name", "lot_type", "tunnel_km", "bridge_km",
                                                                         "x_large", "x_medium", "x_small", "cost_civil_eok")}))
            off += L
    R_ = pd.DataFrame(reg)
    # 공구 이름: 공구에서 가장 가까운 북측 시·읍. 같은 이름이 여럿이면 군사분계선 쪽부터 번호를 붙인다
    cnt, seen, names = R_.lot_name.value_counts(), {}, []
    for nme in R_.lot_name:
        seen[nme] = seen.get(nme, 0) + 1
        names.append(f"{nme}{seen[nme] if cnt[nme] > 1 else ''}공구")
    R_["lot_name"] = names
    # 개략 사업비(기본 시나리오 4): 연장 × 지형 가중 단가(철도·도로) + 기타 인프라(연장 비율 배분), 예비비 포함
    V = m05.VAL
    inb = (R_.in_base_cost == "예").values
    R_["base_rail_eok"] = (R_.length_km * R_.rail_unit_eok).round(1)
    R_["base_road_eok"] = (R_.length_km * R_.road_unit_eok).round(1)
    R_["base_other_eok"] = np.where(inb, V["other"] * V["eok"] * R_.length_km / R_.length_km[inb].sum(), 0.0).round(1)
    R_["base_total_eok"] = ((R_.base_rail_eok + R_.base_road_eok + R_.base_other_eok) * (1 + V["contingency"])).round(1)
    for f_ in feats:
        q = R_[R_.lot_id == f_["properties"]["lot_id"]].iloc[0]
        f_["properties"].update(lot_no=q.lot_no, lot_name=q.lot_name, base_total_eok=float(q.base_total_eok), in_base_cost=q.in_base_cost)
    R_.to_csv(DATA / "lot_register.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(srows).to_csv(DATA / "lot_structures.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(xrows).to_csv(DATA / "lot_crossings.csv", index=False, encoding="utf-8-sig")
    (GIS / "lots.geojson").write_text(json.dumps(dict(
        type="FeatureCollection", name="lots", attribution=OSM_ATTRIBUTION,
        warning="채택 선형을 나눈 선별용 선형 공구. 발주 구간·시공선형 아님.", features=feats), ensure_ascii=False), encoding="utf-8")
    for axis, g in R_.groupby("axis", sort=False):
        print(f"{axis}: {len(g)}개 공구, {g.length_km.sum():.1f} km, 공구 {g.length_km.min():.1f}~{g.length_km.max():.1f} km, "
              f"터널 {g.tunnel_km.sum():.1f} / 교량 {g.bridge_km.sum():.1f} km, 노반·궤도 {g.cost_civil_eok.sum() / 1e4:.2f}조 원, "
              f"개략 사업비 {g.base_total_eok[g.in_base_cost == '예'].sum() / 1e4:.2f}조 원(기본 반영분), 주행 {g.run_min.sum():.1f}분, 하천 {g.x_large.sum()}/{g.x_medium.sum()}/{g.x_small.sum()}")


if __name__ == "__main__":
    main()
