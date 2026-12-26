"""변전소·구분소·관리소 배치(선별용).

채택 선형(K1·K3)의 위치(km)를 따라 전철 전력 설비와 유지보수 거점의 자리를 규칙으로 잡는다. 설계가 아니라 배치 후보다.

규칙(모두 가정, 아래 상수)
  변전소(SS)      노선을 SS_MAX_KM 이하의 같은 길이 급전 구간으로 나누고 구간 가운데에 하나씩 둔다.
  구분소(SP)      이웃한 변전소의 가운데, 그리고 노선의 양 끝(남측 계통·국경 쪽과의 구분).
  보조구분소(SSP) 변전소와 구분소 사이를 AT_KM 이하로 나눈 점(단권변압기 병렬 설치).
  관리소          역마다 하나, 역 사이가 DEPOT_MAX_KM을 넘으면 같은 간격으로 더 둔다(선로·전기·신호 유지보수 거점).
자리 고르기
  기준 위치에서 ±이동 한계(자리가 없으면 두 배) 안의 100 m 측점 가운데, 앞뒤 300 m가 모두 토공이고 깎기·쌓기가 얕은 곳을 고른다.
  변전소와 관리소는 가까운 역(±STATION_SNAP_KM)이 있으면 역 구내에 둔다. 중간 관리소는 가까운 변전소 자리와 함께 쓴다.

입력  data/lot_register.csv, data/adopted_points_100m.csv
출력  data/facility_register.csv, gis/facilities.geojson
"""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
from pyproj import Transformer

from common import DATA, GIS

SS_MAX_KM = 40.0          # 변전소 간격 상한(AC 25 kV AT 급전, 가정)
AT_KM = 10.0              # 단권변압기 설치 간격 상한
DEPOT_MAX_KM = 50.0       # 관리소 간격 상한(가정)
STATION_SNAP_KM = 5.0     # 이 거리 안에 역이 있으면 역 구내에 둔다
SHIFT = {"변전소": 3.0, "구분소": 2.0, "보조구분소": 1.5, "관리소": 3.0}
CLEAR_KM = 0.3            # 터널·교량 후보에서 띄우는 거리
SHARE_KM = 5.0            # 중간 관리소가 변전소 자리를 함께 쓰는 거리
CODE = {"변전소": "SS", "구분소": "SP", "보조구분소": "SSP", "관리소": "MO"}
LINE = {"서부": ("K1", "경의고속철도"), "동부": ("K3", "동해선 축")}
UTM = Transformer.from_crs(4326, 32652, always_xy=True)


def load():
    reg = pd.read_csv(DATA / "lot_register.csv").fillna("")
    pts = pd.read_csv(DATA / "adopted_points_100m.csv")
    pts["abs_km"] = 0.0
    for axis in pts.axis.unique():
        off = 0.0
        for leg in pts[pts.axis == axis].leg.drop_duplicates():
            m = (pts.axis == axis) & (pts.leg == leg)
            pts.loc[m, "abs_km"] = off + pts.loc[m, "ch_km"]
            off += float(pts.loc[m, "ch_km"].max())
    return reg, pts


def stations(g):
    """[(이름, km)] 북측 경유역(군사분계선·국경 제외)."""
    out = []
    for r in g.itertuples():
        if r.station_to and r.station_to not in ("군사분계선", "두만강 국경"):
            out.append((r.station_to.replace("(북)", "").replace("(라진)", ""), float(r.km_to)))
    return out


def pick(P, clear, km, shift):
    """기준 위치 km에서 ±shift 안의 가장 알맞은 측점 색인과 이동 거리."""
    a = P.abs_km.values
    depth = np.abs(P.z.values - P.p.values)
    best, score = None, 1e9
    for relax, mult in ((False, 1.0), (False, 2.0), (True, 1.0)):      # 자리가 없으면 한계를 두 배로, 그래도 없으면 구조물 구간 허용
        idx = np.where(np.abs(a - km) <= shift * mult)[0]
        for i in idx:
            if not relax and not clear[i]:
                continue
            s = abs(a[i] - km) + 0.3 * max(0.0, depth[i] - 5.0) + (1.0 if P.terrain.values[i] == "산지" else 0.0) + (50.0 if not clear[i] else 0.0)
            if s < score:
                best, score = i, s
        if best is not None:
            break
    return best, a[best] - km


def main():
    reg, pts = load()
    rows = []
    for axis, (code, line) in LINE.items():
        g = reg[reg.axis == axis]
        P = pts[pts.axis == axis].sort_values("abs_km").reset_index(drop=True)
        L = float(g.km_to.max())
        earth = (P.kind == "토공").values
        n_c = int(round(CLEAR_KM / 0.1))
        clear = np.array([earth[max(0, i - n_c):i + n_c + 1].all() for i in range(len(P))])
        st = stations(g)

        def site(kind, km, snap=True):
            near = min(st, key=lambda s: abs(s[1] - km)) if st else None
            if snap and near and abs(near[1] - km) <= STATION_SNAP_KM:
                i = int(np.argmin(np.abs(P.abs_km.values - near[1])))
                return i, near[1] - km, f"{near[0]}역 구내"
            i, d = pick(P, clear, km, SHIFT[kind])
            if not clear[i] and kind == "변전소" and near and abs(near[1] - km) <= 2 * STATION_SNAP_KM:     # 토공 자리가 없으면 조금 먼 역이라도 쓴다
                i = int(np.argmin(np.abs(P.abs_km.values - near[1])))
                return i, near[1] - km, f"{near[0]}역 구내"
            return i, d, ("" if clear[i] else "토공 자리가 없어 구조물 후보 구간에 놓임")

        fac = []
        # 변전소: 같은 길이 급전 구간의 가운데
        n = math.ceil(L / SS_MAX_KM)
        sec = L / n
        ss = []
        for k in range(n):
            nom = (k + 0.5) * sec
            i, d, note = site("변전소", nom)
            ss.append(float(P.abs_km[i]))
            fac.append(("변전소", nom, i, d, note))
        # 구분소: 노선 양 끝과 이웃 변전소의 가운데
        sp = []
        for nom in [0.0] + [(a + b) / 2 for a, b in zip(ss, ss[1:])] + [L]:
            end = nom in (0.0, L)
            i, d, note = site("구분소", min(max(nom, 0.2), L - 0.2), snap=False)
            if end:
                note = ("남측 전력 계통과의 구분" if nom == 0.0 else ("중국 측 계통과의 구분" if axis == "서부" else "러시아 측 계통과의 구분")) + ("; " + note if note else "")
            sp.append(float(P.abs_km[i]))
            fac.append(("구분소", nom, i, d, note))
        # 보조구분소: 변전소–구분소 사이
        pairs = sorted(ss + sp)
        for a, b in zip(pairs, pairs[1:]):
            m = math.ceil((b - a) / AT_KM)
            for k in range(1, m):
                nom = a + (b - a) * k / m
                i, d, note = site("보조구분소", nom, snap=False)
                fac.append(("보조구분소", nom, i, d, note))
        # 관리소: 역마다, 역 사이가 길면 더
        for nm, km in st:
            i = int(np.argmin(np.abs(P.abs_km.values - km)))
            fac.append(("관리소", km, i, 0.0, f"{nm}역 구내"))
        sk = [0.0] + [km for _, km in st] + ([L] if L - st[-1][1] > DEPOT_MAX_KM else [])
        for a, b in zip(sk, sk[1:]):
            m = math.ceil((b - a) / DEPOT_MAX_KM)
            for k in range(1, m):
                nom = a + (b - a) * k / m
                near = min(ss, key=lambda s: abs(s - nom))
                if abs(near - nom) <= SHARE_KM:
                    i = int(np.argmin(np.abs(P.abs_km.values - near)))
                    fac.append(("관리소", nom, i, near - nom, "변전소 자리와 함께 씀"))
                else:
                    i, d, note = site("관리소", nom, snap=False)
                    fac.append(("관리소", nom, i, d, note))
        fac.sort(key=lambda f: (float(P.abs_km[f[2]]), list(CODE).index(f[0])))
        cnt = {k: 0 for k in CODE}
        for kind, nom, i, d, note in fac:
            cnt[kind] += 1
            q = P.iloc[i]
            km = float(q.abs_km)
            lot = g[(g.km_from <= km + 1e-6) & (g.km_to >= km - 1e-6)].iloc[0]
            x, y = UTM.transform(q.lon, q.lat)
            base = note.split("역 구내")[0] if "역 구내" in note else lot.lot_name.replace("공구", "")
            rows.append(dict(
                facility_id=f"{code}-{CODE[kind]}{cnt[kind]:02d}", axis=axis, line=line, kind=kind,
                name=(f"{base} {kind}" if kind in ("변전소", "관리소") else f"{code}-{CODE[kind]}{cnt[kind]:02d}"),
                km=round(km, 1), nominal_km=round(nom, 1), shift_km=round(float(d), 1), lot_id=lot.lot_id, lot_name=lot.lot_name, leg=lot.leg,
                lat=round(float(q.lat), 5), lon=round(float(q.lon), 5), utm52n_x=round(x), utm52n_y=round(y),
                ground_m=round(float(q.z)), plan_m=round(float(q.p), 1), cut_fill_m=round(float(q.z - q.p), 1), terrain=q.terrain,
                site=("역 구내" if "역 구내" in note else ("변전소와 공용" if "함께" in note else "선로변")), note=note))
    d = pd.DataFrame(rows)
    d.to_csv(DATA / "facility_register.csv", index=False, encoding="utf-8-sig")
    feats = [dict(type="Feature", properties={k: (v if not isinstance(v, (np.integer, np.floating)) else float(v)) for k, v in r.items() if k not in ("lat", "lon")},
                  geometry=dict(type="Point", coordinates=[r["lon"], r["lat"]])) for r in rows]
    (GIS / "facilities.geojson").write_text(json.dumps(dict(type="FeatureCollection", name="facilities", features=feats), ensure_ascii=False), encoding="utf-8")
    for axis in LINE:
        g = d[d.axis == axis]
        ss = g[g.kind == "변전소"].km.values
        mo = g[g.kind == "관리소"].km.values
        print(f"{axis}: " + ", ".join(f"{k} {int((g.kind == k).sum())}" for k in CODE) +
              f" · 변전소 간격 {np.diff(ss).min():.1f}~{np.diff(ss).max():.1f} km · 관리소 간격 최대 {np.diff(mo).max():.1f} km"
              f" · 구조물 구간에 놓인 곳 {int(g.note.str.contains('구조물').sum())}")


if __name__ == "__main__":
    main()
