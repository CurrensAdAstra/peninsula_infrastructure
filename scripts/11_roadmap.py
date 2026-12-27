"""단계별 개발계획(v0.3.28): 1단계는 최대한 빨리, 2단계는 20년에 걸쳐 천천히.

사용자 결정(2026-12-27)
  우선순위는 경의선, 동해선, 그 다음 2단계. 1단계는 최대한 빨리, 2단계는 20년에 걸쳐서.

방법(전부 가정이다. 공기 실증 전의 개념 일정)
  1단계  공구마다 준비 → 노반·구조물 → (개통 구간 단위로) 궤도·전력·신호 → 시운전.
         노반·구조물 공기 = max(토공, 가장 긴 교량, 가장 긴 터널). 24시간 3교대.
         준비 착수는 우선순위 순서로 석 달씩 늦춘다(조사·설계 인력을 경의선부터 넣는다).
  2단계  1단계 동해선 축이 열린 다음 해부터 20년. 묶음별 착수·완료 연차는 아래 P2에 손으로 정했다.
         순서의 근거: 앞선 사업이 있어야 하는 것(선로 공유·접근), 이어지는 노선의 값어치, 지형.

입력  data/lot_register.csv, data/model_summary.json, data/phase2_lines.csv, data/phase2_border.csv, data/phase2_summary.json
출력  data/roadmap_phase1.csv, data/roadmap_sections.csv, data/roadmap_phase2.csv, data/roadmap_annual.csv, data/roadmap_summary.json
"""
from __future__ import annotations

import json
import math

import pandas as pd

from common import DATA

# ---- 1단계 가정
EARTH_M = 24.0                      # 토공 위주 공구(약 20 km)의 노반 공기(월)
BRIDGE_BASE_M, BRIDGE_PER_KM = 12.0, 6.0   # 교량: 기본 + 가장 긴 교량 km당
BRIDGE_RIVER_M = 6.0                # 대하천 교차가 있으면 더한다(물이 적은 철에만 기초를 놓는다)
TUN_PORTAL_M, TUN_FINISH_M = 6.0, 6.0      # 터널: 갱구·진입 준비, 라이닝·마감
TUN_RATE = 100.0                    # 막장 하나의 굴진(m/월). 발파 굴착(NATM) 3교대
ADIT_KM = 2.0                       # 이 길이마다 사갱 하나(막장 둘)를 더 낸다
SYSTEM_M, TEST_M = 12.0, 6.0        # 궤도·전력·신호(구간의 마지막 노반이 끝난 뒤), 시운전
ROAD_AFTER_M = 6.0                  # 고속도로 포장·부대: 노반 끝난 뒤
SHARE = dict(prep=0.08, civil=0.72, system=0.20)   # 사업비를 단계에 나누는 비율
# 개통 구간: (기호, 축, 이름, 첫 공구, 끝 공구, 준비 착수 월, 준비 기간 월)
SECTIONS = [
    ("W1", "서부", "경의고속철도 군사분계선–평양", "K1-01", "K1-09", 0, 12),
    ("W2", "서부", "경의고속철도 평양–신의주", "K1-10", "K1-19", 3, 12),
    ("E1", "동부", "동해선 축 군사분계선–원산", "K3-01", "K3-05", 6, 12),
    ("E3", "동부", "동해선 축 함흥–청진", "K3-12", "K3-27", 6, 15),
    ("E2", "동부", "동해선 축 원산–함흥", "K3-06", "K3-11", 9, 12),
    ("E4", "동부", "동해선 축 청진–두만강 국경", "K3-28", "K3-33", 12, 15),
]
# ---- 2단계: (순서, 기호, 이름, 하는 일, 착수 연차, 완료 연차, 근거). 연차는 2단계 1~20년차
P2_YEARS = 20
P2 = [
    (1, "P2-F1", "평양–남포", "일반열차, 직선화", 1, 3, "평양과 남포항을 잇는 짧은 평지 구간입니다. 1단계 자재가 들어오던 항만 연결을 먼저 고칩니다"),
    (2, "P2-B", "서울–원산(경원선, 북측)", "고속전철로 직선화", 1, 5, "2단계에서 하나뿐인 고속전철이고 서울과 동해선 축을 바로 잇습니다. 세포–원산을 평양–원산이 함께 쓰므로 먼저 해야 합니다"),
    (3, "P2-C", "신안주–강계", "일반열차, 직선화", 3, 9, "북부 내륙으로 들어가는 세로 축입니다. 강계–만포와 만포–혜산 개량의 자재 길이 됩니다"),
    (4, "P2-H", "사리원–평산", "일반열차, 직선화", 4, 6, "평양–원산 동서 연결의 서쪽입니다. 경의고속철도 사리원역에서 갈라집니다"),
    (5, "P2-A", "평산–세포", "일반열차, 직선화", 4, 9, "평양–원산 동서 연결의 가운데입니다. 서울–원산이 끝나 세포–원산이 열린 뒤에 이어 붙습니다"),
    (6, "P2-E0", "정주–청수", "기존 선형 개량", 5, 7, "신의주–만포 연결의 서쪽입니다. 청수–만포 신설보다 먼저 고칩니다"),
    (7, "P2-F2", "남포–해주", "일반열차, 직선화", 7, 11, "황해남도를 도는 긴 구간입니다. 평양–해주는 사리원 경유 기존선이 있어 급하지 않습니다"),
    (8, "P2-I", "개성–평산", "일반열차, 직선화", 8, 10, "개성에서 평산–세포–원산으로 이어지는 길을 만듭니다. 평산–세포가 끝날 무렵에 맞춥니다"),
    (9, "P2-D", "길주–혜산", "일반열차, 직선화", 8, 12, "개마고원으로 들어가는 길입니다. 백암–무산 개궤와 혜산–삼지연 개량이 이 선에 기대므로 그보다 먼저 합니다"),
    (10, "P2-E1", "강계–만포", "기존 선형 개량", 10, 11, "신안주–강계가 끝난 뒤에 이어 고칩니다"),
    (11, "P2-E2", "만포–혜산", "기존 선형 개량", 11, 16, "압록강 쪽 국경 철도입니다. 양 끝(만포, 혜산)이 먼저 열려야 자재가 들어갑니다"),
    (12, "P2-E3", "혜산–삼지연", "기존 선형 개량", 13, 14, "길주–혜산이 끝난 뒤에 합니다"),
    (13, "P2-E6", "백암–무산(개궤)", "협궤를 표준궤로", 13, 18, "길주–혜산의 백암역에서 갈라집니다. 지형이 가장 험해 뒤로 둡니다"),
    (14, "P2-G", "청수–만포", "일반철도 신설", 14, 20, "2단계에서 하나뿐인 신설이고 가장 비쌉니다. 착수 전에 수요를 확인하는 관문을 둡니다"),
    (15, "P2-E4", "무산–회령", "기존 선형 개량", 15, 18, "두만강 쪽 국경 철도입니다. 백암–무산 개궤와 맞물립니다"),
    (16, "P2-E5", "회령–두만강", "기존 선형 개량", 16, 20, "두만강 하류 쪽입니다. 1단계 동해선 축의 라선과 가까워 급하지 않습니다"),
]


def civil_months(r):
    earth = EARTH_M
    bridge = BRIDGE_BASE_M + BRIDGE_PER_KM * r.longest_bridge_km + (BRIDGE_RIVER_M if r.x_large > 0 else 0.0) if r.longest_bridge_km > 0 or r.x_large > 0 else 0.0
    faces = 2 + 2 * int(math.floor(r.longest_tunnel_km / ADIT_KM))
    tunnel = TUN_PORTAL_M + r.longest_tunnel_km * 1000.0 / (faces * TUN_RATE) + TUN_FINISH_M if r.longest_tunnel_km > 0 else 0.0
    m = max(earth, bridge, tunnel)
    why = "토공" if m == earth else ("교량" if m == bridge else "터널")
    return round(m, 1), why, round(bridge, 1), round(tunnel, 1), faces if r.longest_tunnel_km > 0 else 0


def spread(annual, key, t0, t1, amount):
    """amount를 [t0, t1) 월 구간에 고르게 나눠 연차별로 더한다."""
    if t1 <= t0 or amount == 0:
        return
    y = int(t0 // 12)
    while y * 12 < t1:
        a, b = max(t0, y * 12), min(t1, (y + 1) * 12)
        if b > a:
            annual.setdefault(y + 1, {}).setdefault(key, 0.0)
            annual[y + 1][key] += amount * (b - a) / (t1 - t0)
        y += 1


def main():
    L = pd.read_csv(DATA / "lot_register.csv")
    M = json.loads((DATA / "model_summary.json").read_text(encoding="utf-8"))
    scale = {ax: M["by_axis"][ax]["total"] / (L[L.axis == ax].base_total_eok.sum() / 1e4) for ax in ("서부", "동부")}   # 공구 합계를 축 사업비에 맞춘다(국제연결 등 포함)
    annual, lrows, srows = {}, [], []
    for code, axis, name, a, b, p0, pm in SECTIONS:
        g = L[(L.lot_id >= a) & (L.lot_id <= b) & (L.axis == axis)]
        rows = []
        for r in g.itertuples():
            cm, why, bm, tm, faces = civil_months(r)
            rows.append(dict(section=code, lot_id=r.lot_id, lot_name=r.lot_name, axis=axis, length_km=r.length_km, prep_from=p0, prep_to=p0 + pm, civil_from=p0 + pm, civil_to=round(p0 + pm + cm, 1), civil_months=cm, critical=why,
                             bridge_months=bm, tunnel_months=tm, tunnel_faces=faces, longest_tunnel_km=r.longest_tunnel_km, longest_bridge_km=r.longest_bridge_km, x_large=r.x_large,
                             cost_tn=round(r.base_total_eok / 1e4 * scale[axis], 3)))
        civ_end = max(q["civil_to"] for q in rows)
        sys_to, open_m = civ_end + SYSTEM_M, civ_end + SYSTEM_M + TEST_M
        crit = max(rows, key=lambda q: q["civil_to"])
        for q in rows:
            q.update(system_from=q["civil_to"], system_to=sys_to, open_month=open_m)
            spread(annual, axis, q["prep_from"], q["prep_to"], q["cost_tn"] * SHARE["prep"])
            spread(annual, axis, q["civil_from"], q["civil_to"], q["cost_tn"] * SHARE["civil"])
            spread(annual, axis, q["civil_to"], open_m, q["cost_tn"] * SHARE["system"])
        lrows += rows
        srows.append(dict(section=code, axis=axis, name=name, lots=f"{a}~{b}", n_lots=len(rows), length_km=round(g.length_km.sum(), 1), cost_tn=round(sum(q["cost_tn"] for q in rows), 2),
                          prep_from=p0, civil_from=p0 + pm, civil_to=civ_end, road_open=civ_end + ROAD_AFTER_M, system_to=sys_to, open_month=open_m, open_year=round(open_m / 12, 1),
                          critical_lot=crit["lot_id"], critical_lot_name=crit["lot_name"], critical_why=crit["critical"], critical_months=crit["civil_months"]))
    S = pd.DataFrame(srows)
    w_open, e_open = S[S.axis == "서부"].open_month.max(), S[S.axis == "동부"].open_month.max()
    p1_years = int(math.ceil(e_open / 12))          # 1단계가 끝나는 연차
    # ---- 2단계
    P = pd.read_csv(DATA / "phase2_lines.csv")
    A = P[P.adopted].set_index("code")
    U = pd.read_csv(DATA / "phase2_border.csv").set_index("code")
    S2 = json.loads((DATA / "phase2_summary.json").read_text(encoding="utf-8"))
    bench = S2["bench_eok_km"] / 1e4
    f_share = S2["shortcut"]["py_np_km"] / A.loc["P2-F"].exist_km     # 평양–남포가 평양–남포–해주에서 차지하는 몫(기존 연장 기준)
    prow = []
    for order, code, name, work, y0, y1, why in P2:
        if code in ("P2-F1", "P2-F2"):
            r, k = A.loc["P2-F"], (f_share if code == "P2-F1" else 1 - f_share)
            km, lo, hi, basis = r.length_km * k, r.cost_civil_tn * k, r.cost_bench_tn * k, "평양–남포–해주를 기존 연장 비율로 나눔"
        elif code in A.index:
            r = A.loc[code]
            km, lo, hi, basis = r.length_km, r.cost_civil_tn, r.cost_bench_tn, "노반·궤도 ~ 국내 선형개량 사례 단가"
        elif code == "P2-G":
            am = S2["amnok"]
            km, lo, hi, basis = am["length_km"], am["cost_civil_tn"], am["cost_terrain_tn"], "노반·궤도 ~ 지형 단가(예비비 포함)"
        else:
            km = U.loc[code].length_km
            lo, hi, basis = None, km * bench, "셈하지 않음 ~ 선형까지 고친 사례 단가(상한)"
        kind = "신설" if code == "P2-G" else ("개량" if code.startswith("P2-E") else ("고속전철" if code == "P2-B" else "직선화"))
        prow.append(dict(order=order, code=code, name=name, work=work, kind=kind, length_km=round(km, 1), p2_from=y0, p2_to=y1, year_from=p1_years + y0, year_to=p1_years + y1,
                         cost_low_tn="" if lo is None else round(lo, 2), cost_high_tn=round(hi, 2), cost_basis=basis, why=why))
        spread(annual, "2단계(개량 상한)" if kind == "개량" else "2단계", (p1_years + y0 - 1) * 12, (p1_years + y1) * 12, hi)
    P2D = pd.DataFrame(prow)
    keys = ["서부", "동부", "2단계", "2단계(개량 상한)"]
    arows = [dict(year=y, **{k: round(annual.get(y, {}).get(k, 0.0), 2) for k in keys}) for y in range(1, p1_years + P2_YEARS + 1)]
    AN = pd.DataFrame(arows)
    AN["total"] = AN[keys].sum(axis=1).round(2)
    pd.DataFrame(lrows).to_csv(DATA / "roadmap_phase1.csv", index=False, encoding="utf-8-sig")
    S.to_csv(DATA / "roadmap_sections.csv", index=False, encoding="utf-8-sig")
    P2D.to_csv(DATA / "roadmap_phase2.csv", index=False, encoding="utf-8-sig")
    AN.to_csv(DATA / "roadmap_annual.csv", index=False, encoding="utf-8-sig")
    p1 = AN[AN.year <= p1_years]
    p2 = AN[AN.year > p1_years]
    summ = dict(west_open_month=float(w_open), east_open_month=float(e_open), first_open_month=float(S.open_month.min()), p1_years=p1_years, p2_years=P2_YEARS, total_years=p1_years + P2_YEARS,
                p1_total_tn=round(float(p1[["서부", "동부"]].sum().sum()), 2), p1_peak_tn=round(float(p1.total.max()), 2), p1_peak_year=int(p1.loc[p1.total.idxmax()].year),
                p2_low_tn=round(float(pd.to_numeric(P2D.cost_low_tn, errors="coerce").sum()), 2), p2_high_tn=round(float(P2D.cost_high_tn.sum()), 2),
                p2_high_wo_border_tn=round(float(P2D[P2D.kind != "개량"].cost_high_tn.sum()), 2), p2_border_km=round(float(P2D[P2D.kind == "개량"].length_km.sum()), 1), p2_km=round(float(P2D.length_km.sum()), 1),
                p2_annual_mean_tn=round(float(p2.total.mean()), 2), p2_annual_max_tn=round(float(p2.total.max()), 2), p2_annual_min_tn=round(float(p2.total.min()), 2),
                model_period=dict(서부=M["by_axis"]["서부"]["period"], 동부=M["by_axis"]["동부"]["period"]), model_peak_tn=M["peak_annual"],
                assume=dict(earth_m=EARTH_M, bridge_base_m=BRIDGE_BASE_M, bridge_per_km=BRIDGE_PER_KM, bridge_river_m=BRIDGE_RIVER_M, tun_portal_m=TUN_PORTAL_M, tun_finish_m=TUN_FINISH_M, tun_rate=TUN_RATE, adit_km=ADIT_KM,
                            system_m=SYSTEM_M, test_m=TEST_M, road_after_m=ROAD_AFTER_M, share=SHARE, bench_tn_km=bench))
    (DATA / "roadmap_summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    print(S[["section", "name", "n_lots", "length_km", "cost_tn", "prep_from", "civil_from", "civil_to", "road_open", "open_month", "critical_lot", "critical_why", "critical_months"]].to_string(index=False))
    print(P2D[["order", "code", "name", "kind", "length_km", "year_from", "year_to", "cost_low_tn", "cost_high_tn"]].to_string(index=False))
    print(AN.to_string(index=False))
    print(json.dumps({k: v for k, v in summ.items() if k != "assume"}, ensure_ascii=False))
    print("roadmap written")


if __name__ == "__main__":
    main()
