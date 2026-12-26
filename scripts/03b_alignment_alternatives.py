"""선형 대안 비교: 기존 철도 회랑(A), 도로 회랑(B), 지형 가중 최소비용 직선화 선형(S0~S3).

질문
  1. 기존 선형을 얼마나 더 직선화할 수 있는가? 직선화하면 무엇이 늘어나는가?
  2. 사리원(서부), 원산·함흥(동부)은 반드시 지나야 하는 지점인가?
  3. 경의고속철도 예상 경로(광명–서울–행신–문산–도라산/판문점–개성–(해주)–신사리원–신평양–안주–정주–신의주)
     로 그으면 어떻게 되는가? (출처: 나무위키 '경의선' 고속화 항목의 예상 경로, 근거 보도 동아일보 2018-04-30.
     정부 확정 노선 아님. 신사리원·신평양은 위치 미정이라 기존 사리원청년역·평양역 좌표로 대신한다.)
  4. 동해안 축(고성–원산–청진–라선–두만강 국경, AH6 회랑)은 어떻게 되는가?

경로 결정(2026-12-26, 사용자): 해주·함흥 미경유. K1(해주 미경유)과 K3(함흥 미경유)을 채택하고,
K2(해주 경유)는 비교 근거로만 남긴다(decision 열: 채택/제외).
경유역 결정(2026-12-26, 사용자): 안주 일대는 신안주(신안주청년역)에서 꺾는다. 평양–정주 직결안(K1A)은 비교용(제외).

방법(선별용, 설계 아님)
  1. 축별로 Copernicus GLO-90 DEM을 300 m UTM 격자로 재표본한다. 통행 가능 범위는
     Natural Earth 육지 ∩ OSM 북측 행정경계 내부 ∩ DEM 0 m 초과다(바다·중국·러시아 제외).
     Natural Earth 해안선이 일반화되어 있어 DEM 0 m(바다) 화소가 하나라도 있는 칸을 따로 뺀다.
  2. 격자 비용 = 1 + λ × (국지 기복 m / 100). λ=0이면 지형을 무시한 육상 최단선(직선화 한계),
     λ가 클수록 계곡을 따라 돈다.
  3. 16방향 격자 최소비용 경로(Dijkstra) → 비용을 늘리지 않는 범위에서 꼭짓점을 건너뛰는 끈당기기 →
     원곡선(반경 R_FILLET, 고속철도 경로안은 R_FILLET_HSR) 삽입.
  4. 경유 조건: '자유'는 시종점과 고정 도시만, '경유'는 사리원 또는 원산·함흥을 추가로 지난다.
  5. 모든 대안을 같은 방법으로 평가한다: 남북 경계 이북 연장, 지형 구분(03과 동일), 하천 교차(03과 동일),
     종단 선형(최대 기울기 GRADES: 혼용 12.5‰ 기본·25‰ 민감도, 여객전용 35‰, 선형계획)으로 구한
     깎기·쌓기 깊이 → 터널·교량 후보 연장,
     곡선 반경에 따른 제한 속도와 주행시간, 개략 사업비(지형 단가, 구조물 보정).

산출
  gis/alignment_alternatives.geojson    대안 선형(북측·남측 구분)과 경유역
  data/alignment_alternatives.csv       축 × 대안 요약(rep=지도·문서에 쓰는 대표안, decision=경로안 채택/제외)
  data/alignment_alternatives_legs.csv  대안 × 구간(경유 도시 사이) 상세
  data/alignment_profiles.json          종단(지반고·계획고) 1 km 간격
  data/alignment_structures.csv         대안 × 구간별 터널·교량 후보 구간(기준 기울기, 100 m 측점)
  data/adopted_points_100m.csv          채택 대표 선형(K1·K3)의 100 m 측점: 좌표, 지반고, 계획고, 곡선 반경, 지형 구분
  data/alignment_crossings.csv          대안 × 구간별 하천 교차점(HydroRIVERS, 이름은 1 km 이내 OSM 하천)
"""
from __future__ import annotations

import gzip
import importlib.util
import json
import math
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from affine import Affine
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.ops import polygonize, substring, unary_union

from common import CACHE, DATA, GIS, METRIC_CRS, OSM_ATTRIBUTION, WGS84

HERE = Path(__file__).resolve().parent


def _module(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


m02 = _module("02_build_alignments.py", "m02")          # OSM 철도·도로 그래프와 경로 탐색
m03 = _module("03_packages_rivers_terrain.py", "m03")   # DEM, 지형 구분, 하천 교차
m05 = _module("05_build_model.py", "m05")               # 단가·예비비 가정(엑셀 모형과 동일 값)

# ---------------------------------------------------------------- 선별용 가정
RES = 300.0                       # 경로 탐색 격자(m)
LAMBDAS = [0.0, 0.1, 0.3, 1.0]    # 지형 가중치. 셀 비용 = 1 + λ × 국지 기복(m)/100
RELIEF_WIN = 5                    # 국지 기복 창(격자 5×5 = 1.5 km)
# 선형 기준: 국토교통부고시 「철도의 건설기준에 관한 규정」(제2025-244호) 제6조·제10조
R_FILLET = 2900.0                 # 직선화 선형(S·K3) 원곡선 반경: 설계속도 250 km/h 자갈도상 최소 곡선반경
R_FILLET_HSR = 6100.0             # 고속철도 경로안(K1·K2): 설계속도 350 km/h 자갈도상 최소 곡선반경
GRADES = {                        # 종단 최대 기울기(선형계획 제약)
    "f": (0.0125, None),          # 여객·화물 혼용, 화물 운행 고려 설계 가정(법정 상한보다 완만) — 기본
    "m": (0.025, None),           # 여객·화물 혼용 법정 최대 25‰ — 민감도
    "h": (0.035, 0.025),          # 여객전용 35‰, 연속 10 km 평균 25‰ 이하
}
BASE_GRADE = {"mix": "h", "hsr": "h"}     # v0.3.18(사용자 결정): 새 선로는 전부 여객전용 고속철도, 화물·일반열차는 기존선. 35‰. 12.5‰(f)는 비교용으로 남긴다(v0.3.14~17은 f)
CUT_TUNNEL = 50.0                 # 깎기 깊이가 이 값을 넘으면 터널 후보(m). v0.3.14에서 25 → 50: 어지간한 곳은 터널 대신 깎는다(사용자 결정)
FILL_BRIDGE = 12.0                # 쌓기 높이가 이 값을 넘으면 교량 후보(m)
VMAX = 260.0                      # 주행시간 산정 최고속도(km/h): KTX-이음 최고속도(v0.3.15, 종전 200)
VMAX_HSR = 350.0                  # 고속철도 최고속도(km/h)
VMAX_SOUTH = 150.0                # 경의고속철도 경로안의 남측 기존선 구간 최고속도 가정
CANT_SUM = 260.0                  # 설정캔트 160 + 부족캔트 100 mm: R = 11.8 V²/합 (고시 표값과 3% 이내 일치)
PIN_REP = {("서부", "K1"): 0.3, ("동부", "K3"): 1.0}   # 채택 선형의 λ 고정: 기준을 바꿔도 노선은 바꾸지 않는다(v0.3.14)
REP_TOL = 0.02                    # 대표안 선정: 최저 공사비의 2% 안에서는 가장 짧은 선형
STEP = 100.0                      # 종단·곡선 측점 간격(m)

STATION = {  # OSM 역 노드(02와 동일 기준; 사리원은 사리원청년역, 정주는 정주청년역)
    "개성": 14472624311, "사리원": 14472624361, "평양": 32539105, "신의주": 2283935456,
    "원산": 2927856756, "함흥": 1918920175, "청진": 1994158759, "라선": 1847090508,
    "해주": 5265331786, "안주": 4834645005, "신안주": 3517397755, "정주": 3517453090,
    "광명": 2847440772, "서울": 5772099311, "행신": 5442185227, "문산": 1565727595, "도라산": 368636173,
    "제진": 2272337436, "고성": 5632076094, "두만강": 4260775818,
    "력포": 14472624441, "순안": 2927398756, "숙천": 1874780196, "곽산": 343230557, "로하": 343230586,
}
BUILT_JOIN_M, BUILT_MIN_HA = 100.0, 100.0   # 시가지: 주거지를 이 거리로 묶은 덩어리 가운데 넓이가 이만큼(ha) 넘는 것
PLACE_R_M = {"city": 2500.0, "town": 1000.0}   # 지명점 둘레를 시가지로 보는 반경(m)
WATER_PEN, WATER_MIN_HA = 10.0, 5.0   # 수면 칸 비용 배수와 대상 넓이(ha). 수면은 01b가 직전 선형 3 km 안에서 받은 것만 안다
BUILT_PEN = 10.0                  # 시가지 칸을 지날 때 비용 배수(신설 구간이 읍·시가지를 돌아가게 한다)
BUILT_MARGIN_M = 300.0            # 시가지 둘레에 두는 여유(곡선을 맞추다 시가지를 스치지 않게)
# 역이 있는 도시: 역 앞뒤로 시가지를 벗어날 때까지 기존 철도 자리를 따른다(v0.3.17). 길이는 시가지 다각형에서 자동으로 잡는다
URBAN_CAP_M, URBAN_GAP_M, URBAN_OUT_M = 8000.0, 500.0, 300.0     # 최대 길이, 시가지가 끊겼다고 보는 틈, 시가지를 벗어난 뒤 더 가는 길이
# 최소 길이(m, 앞·뒤): 순안 읍내는 다각형이 작아 직접 준다. 신안주는 역 서쪽 3 km의 청천강을 기존 철교 자리에서 곧게 건너도록 4 km까지 따른다
URBAN_MIN = {"순안": (0.0, 3500.0), "신안주": (0.0, 4000.0)}
# 공구 단위로 기존 철도 자리를 따르는 구간의 끝점(v0.3.19): 이름 → (기존선 경로의 두 역, 기준 역, 기준 역에서 잰 거리 m. 음수는 앞쪽)
# 거리는 v0.3.18 공구 경계에 맞췄다: 사리원1공구 18.7 km, 황주·평양공구 38.9 km, 신안주2공구 20.7 km
RAIL_PTS = {"사리원남": (("개성", "사리원"), "사리원", -18700.0), "황주남": (("사리원", "평양"), "평양", -38900.0), "신안주서": (("신안주", "정주"), "신안주", 20700.0)}
KWAKSAN_HALF_M = 3500.0           # 곽산 시가지: 곽산역 앞뒤로 기존 철도를 따르는 길이(m)
JOIN_LEN, JOIN_R = 800.0, 1500.0  # 신설 구간과 기존 회랑 구간이 만나는 곳을 잇는 곡선(접속부 길이 m, 반경 상한 m)
AVOID_HA, AVOID_MIN_M, AVOID_NEAR_M, AVOID_PIN_GAP_M, AVOID_TRIES = 20.0, 100.0, 3000.0, 1500.0, 6   # 도로 회랑 구간이 피할 수면(넓이 ha 이상)과 고정점 규칙
ROAD_TOL = 300.0                  # 도로 회랑을 따를 때 도로 중심선에서 허용하는 단순화 폭(m)
POINT = {"국경": (130.6430, 42.4160)}  # 두만강 조러 친선교(OSM way 42510186) 북측 끝

AXES = [
    dict(axis="서부", segs=["SEG-W1", "SEG-W2", "SEG-W3"], bbox=(124.25, 37.80, 126.95, 40.25),
         south_from="서울", road_ref="AH1", road_wps=["서울", "개성", "평양", "신의주"], ext=None,
         variants={"자유": ["개성", "평양", "신의주"], "경유": ["개성", "사리원", "평양", "신의주"]},
         optional=["사리원"], report=["사리원", "안주", "신안주", "정주", "해주"]),
    dict(axis="동부", segs=["SEG-E1", "SEG-E2", "SEG-E3", "SEG-E4"], bbox=(127.15, 38.55, 130.75, 42.45),
         south_from="제진", road_ref="AH6", road_wps=["제진", "고성", "원산", "함흥", "청진", "라선", "국경"],
         ext=("라선", "국경"),
         variants={"자유": ["청진", "라선", "국경"], "경유": ["원산", "함흥", "청진", "라선", "국경"]},
         optional=["원산", "함흥"], report=["원산", "함흥"]),
]

# 사용자 지정 경로안(K). south: 남측 기존선 경로 탐색 경유역, north: 북측 직선화 경유역,
# decision: 사용자 경로 결정(2026-12-26, 해주·함흥 미경유)
ROUTES = [
    dict(axis="서부", code="K1", name="경의고속철도 1안(해주 미경유)", std="hsr", decision="채택",
         south=["광명", "서울", "행신", "문산", "도라산", "개성"],
         north=["개성", "사리원", "평양", "순안", "신안주", "정주", "신의주"],
         # plan(v0.3.17, 사용자 결정): (이름, 역 st / 통과점 pt, 다음 점까지 가는 방법 lcp 신설 / rail 기존 철도 / road AH1 도로 회랑)
         #   평양 시내는 기존 철도 자리에 다시 짓는다(건물 철거를 줄임). 순안에 평양국제공항 역. 순안–숙천은 댐을 피해 AH1 회랑. 곽산 시가지도 기존 철도 자리.
         # v0.3.19(사용자 결정): 개성1·사리원1·황주·평양·순안2·신안주1·신안주2 공구는 기존 철도(평부선·평의선) 자리를 따른다
         first="rail",
         plan=[("개성", "st", "lcp"), ("사리원남", "pt", "rail"), ("사리원", "st", "lcp"), ("황주남", "pt", "rail"), ("평양", "st", "rail"),
               ("순안", "st", "rail"), ("신안주", "st", "rail"), ("신안주서", "pt", "lcp"), ("정주", "st", "lcp"), ("곽산동", "pt", "rail"), ("곽산서", "pt", "lcp"), ("신의주", "st", None)],
         note="나무위키 '경의선' 고속화 항목 예상 경로. 신사리원은 사리원청년역 좌표로 대리. 군사분계선–개성, 사리원 남쪽 19 km, 황주–평양–순안–신안주–신안주 서쪽 21 km와 곽산 시가지는 기존 철도 자리(v0.3.19). "
              "v0.3.17~18의 순안–신안주 AH1 도로 회랑은 쓰지 않는다. 안주는 신안주청년역에서 꺾는다(2026-12-26 결정)"),
    dict(axis="서부", code="K2", name="경의고속철도 2안(해주 경유)", std="hsr", decision="제외",
         south=["광명", "서울", "행신", "문산", "도라산", "개성"],
         north=["개성", "해주", "사리원", "평양", "신안주", "정주", "신의주"],
         note="위와 같음. 해주는 위 항목에서 괄호로 표시된 선택 경유지"),
    dict(axis="서부", code="K1A", name="경의고속철도 비교안(평양–정주 직결, 신안주 미경유)", std="hsr", decision="제외",
         south=["광명", "서울", "행신", "문산", "도라산", "개성"],
         north=["개성", "사리원", "평양", "정주", "신의주"],
         note="안주 경유 필요성 비교(2026-12-26). 사용자 결정은 신안주에서 꺾는 1안이므로 비교용"),
    dict(axis="동부", code="K3", name="동해선 축(AH6 회랑, 함흥 미경유)", std="mix", decision="채택",
         south=["제진", "고성"],
         north=["고성", "원산", "청진", "라선", "국경"],
         plan=[("고성", "st", "lcp"), ("원산", "st", "lcp"), ("청진", "st", "lcp"), ("라선", "st", "lcp"), ("국경", "st", None)],
         note="AH6(UNESCAP 협정 부속서 I: 간성–고성–원산–청진–선봉–하산)과 같은 회랑. 함흥은 경유 조건 없음. 러시아 구간 제외"),
]

STD = {"mix": dict(R=R_FILLET, label="여객·화물 혼용(250 km/h 곡선 2,900 m, 기울기 12.5‰ 기본·25‰ 민감도)"),
       "hsr": dict(R=R_FILLET_HSR, label="고속·화물 공용(350 km/h 곡선 6,100 m, 기울기 12.5‰ 기본, 여객전용 35‰는 비교)")}


# ---------------------------------------------------------------- 공통 자료
def kp_polygon():
    with gzip.open(CACHE / "osm_border.json.gz", "rt", encoding="utf-8") as f:
        rel = json.load(f)["elements"][0]
    lines = [LineString([(g["lon"], g["lat"]) for g in m["geometry"]]) for m in rel["members"]
             if m["type"] == "way" and "geometry" in m and m.get("role") in ("outer", "")]
    return unary_union(list(polygonize(unary_union(lines))))


def stations():
    with gzip.open(CACHE / "osm_stations.json.gz", "rt", encoding="utf-8") as f:
        els = {e["id"]: e for e in json.load(f)["elements"]}
    out = {k: (els[v]["lon"], els[v]["lat"]) for k, v in STATION.items()}
    out.update(POINT)
    return out


def to_m(geom):
    return gpd.GeoSeries([geom], crs=WGS84).to_crs(METRIC_CRS).iloc[0]


def to_wgs(geom):
    return gpd.GeoSeries([geom], crs=METRIC_CRS).to_crs(WGS84).iloc[0]


# ---------------------------------------------------------------- 격자
def build_grid(dem, bbox, land_m, kp_m, built=None, water=None):
    from rasterio.features import rasterize
    from rasterio.warp import Resampling, reproject, transform_bounds
    from scipy import ndimage

    w, s, e, n = bbox
    xmin, ymin, xmax, ymax = transform_bounds(WGS84, METRIC_CRS, w, s, e, n)
    W, H = int((xmax - xmin) / RES) + 1, int((ymax - ymin) / RES) + 1
    tr = Affine(RES, 0, xmin, 0, -RES, ymax)
    z = np.full((H, W), np.nan, "float32")
    zmin = np.full((H, W), np.nan, "float32")
    for la in range(math.floor(s), math.floor(n) + 1):
        for lo in range(math.floor(w), math.floor(e) + 1):
            t = dem._tile(la + 0.5, lo + 0.5)
            if t is None:
                continue
            arr, stc = t
            tmp = np.full((H, W), np.nan, "float32")
            reproject(arr, tmp, src_transform=stc, src_crs=WGS84, dst_transform=tr, dst_crs=METRIC_CRS,
                      resampling=Resampling.average, dst_nodata=np.nan)
            z = np.where(np.isnan(z), tmp, z)
            tmp = np.full((H, W), np.nan, "float32")
            reproject(arr, tmp, src_transform=stc, src_crs=WGS84, dst_transform=tr, dst_crs=METRIC_CRS,
                      resampling=Resampling.min, dst_nodata=np.nan)
            zmin = np.where(np.isnan(zmin), tmp, zmin)
    land = rasterize([(land_m, 1)], out_shape=z.shape, transform=tr, fill=0).astype(bool)
    kp = rasterize([(kp_m, 1)], out_shape=z.shape, transform=tr, fill=0).astype(bool)
    # Natural Earth 해안선은 일반화되어 실제 바다 띠(수백 m~1 km)를 육지로 포함한다. Copernicus DEM은
    # 바다를 0 m로 두므로, 300 m 칸 안에 0 m 이하 화소(90 m)가 하나라도 있으면 통행 불가로 한다.
    # 평균값만 쓰면 해안선에 걸친 칸이 남아 선형이 물가를 따라 바다 위로 나간다(v0.3.2 수정).
    valid = land & kp & ~np.isnan(z) & (zmin > 0)
    zz = np.where(np.isnan(z), 0, z)
    relief = ndimage.maximum_filter(zz, RELIEF_WIN) - ndimage.minimum_filter(zz, RELIEF_WIN)
    print(f"  grid {z.shape}, 통행 가능 {valid.mean():.1%} (DEM 해상·해안 칸 제외 {(land & kp & ~np.isnan(z) & ~(zmin > 0)).sum():,}칸)")
    bu = [(p.buffer(BUILT_MARGIN_M), 1) for p in (built or []) if not p.is_empty]
    bl = rasterize(bu, out_shape=z.shape, transform=tr, fill=0).astype("float32") if bu else np.zeros(z.shape, "float32")
    print(f"  시가지 칸 {int(bl.sum()):,}개")
    wa = [(p, 1) for p in (water or []) if not p.is_empty]
    wl = rasterize(wa, out_shape=z.shape, transform=tr, fill=0).astype("float32") if wa else np.zeros(z.shape, "float32")
    print(f"  수면 칸 {int(wl.sum()):,}개")
    return dict(tr=tr, valid=valid, relief=relief, built=bl, water=wl)


def cost_grid(grid, lam):
    """경로 탐색 비용: 지형 기복 가중에, 시가지(OSM landuse=residential을 묶은 100 ha 이상 덩어리) 칸은 BUILT_PEN배를,
    수면(호수·저수지·넓은 하천) 칸은 WATER_PEN배를 더한다(v0.3.17: 시가지는 돌아가고 강은 짧게 건넌다)."""
    return np.where(grid["valid"], (1.0 + lam * grid["relief"] / 100.0) * (1.0 + BUILT_PEN * grid["built"]) * (1.0 + WATER_PEN * grid["water"]), np.inf)


def builtup_polygons():
    """시가지 다각형(미터 좌표). 01_fetch_osm.py builtup → osm_builtup.json.gz"""
    f = CACHE / "osm_builtup.json.gz"
    els = []
    if f.exists():
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            els = json.load(fh)["elements"]
    else:
        print("  osm_builtup.json.gz 없음: 지명점만으로 시가지를 잡음")
    out = []
    for el in els:
        rings = [el.get("geometry", [])] if el["type"] == "way" else [m.get("geometry", []) for m in el.get("members", []) if m.get("role") != "inner"]
        for g in rings:
            c = [(p["lon"], p["lat"]) for p in g]
            if len(c) >= 4 and c[0] == c[-1]:
                out.append(Polygon(c))
    geoms = list(gpd.GeoSeries(out, crs=WGS84).to_crs(METRIC_CRS).buffer(BUILT_JOIN_M)) if out else []   # 가까운 주거지를 한 덩어리로
    # 큰 도시는 OSM에 주거지 면이 빠진 곳이 많다(개성·함흥 등). 도시·읍 지명점 둘레의 원도 시가지로 본다
    pl = [(e["lon"], e["lat"], PLACE_R_M.get(e.get("tags", {}).get("place"), 0.0)) for e in m02.load("places")]
    pl = [x for x in pl if x[2]]
    if pl:
        pp = gpd.GeoSeries([Point(x[0], x[1]) for x in pl], crs=WGS84).to_crs(METRIC_CRS)
        geoms += [g.buffer(r) for g, (_, _, r) in zip(pp, pl)]
    if not geoms:
        return []
    u = unary_union(geoms)
    return [g for g in getattr(u, "geoms", [u]) if g.area >= BUILT_MIN_HA * 1e4]                       # 읍·시 크기만 남긴다(마을은 제외)


def rc_of(grid, xy):
    tr, valid = grid["tr"], grid["valid"]
    c, r = ~tr * xy
    r, c = int(r), int(c)
    if 0 <= r < valid.shape[0] and 0 <= c < valid.shape[1] and valid[r, c]:
        return r, c
    k = 30  # 가장 가까운 통행 가능 셀로 이동(역이 해안·경계에 붙은 경우)
    r0, c0 = max(r - k, 0), max(c - k, 0)
    rr, cc = np.nonzero(valid[r0:r + k + 1, c0:c + k + 1])
    i = np.argmin((rr + r0 - r) ** 2 + (cc + c0 - c) ** 2)
    return int(rr[i] + r0), int(cc[i] + c0)


# ---------------------------------------------------------------- 최소비용 경로와 평활화
OFFSETS = [(0, 1), (1, -1), (1, 0), (1, 1), (1, -2), (1, 2), (2, -1), (2, 1)]  # 16방향(무향 그래프의 절반)


def grid_graph(grid):
    """통행 가능 셀을 노드로 하는 16방향 격자 그래프. 2칸 이동은 사이 셀 두 곳도 통행 가능해야 한다."""
    valid = grid["valid"]
    H, W = valid.shape
    idx = -np.ones((H, W), np.int64)
    idx[valid] = np.arange(int(valid.sum()))
    rows, cols = np.nonzero(valid)

    def ok_at(r, c):
        inside = (r >= 0) & (r < H) & (c >= 0) & (c < W)
        out = np.zeros(len(r), bool)
        out[inside] = valid[r[inside], c[inside]]
        return out

    I, J, D = [], [], []
    for dr, dc in OFFSETS:
        r2, c2 = rows + dr, cols + dc
        ok = ok_at(r2, c2)
        if abs(dc) == 2:
            ok &= ok_at(rows, cols + dc // 2) & ok_at(rows + dr, cols + dc // 2)
        if abs(dr) == 2:
            ok &= ok_at(rows + dr // 2, cols) & ok_at(rows + dr // 2, cols + dc)
        I.append(idx[rows[ok], cols[ok]])
        J.append(idx[r2[ok], c2[ok]])
        D.append(np.full(int(ok.sum()), RES * math.hypot(dr, dc)))
    grid.update(idx=idx, rows=rows, cols=cols, I=np.concatenate(I), J=np.concatenate(J), D=np.concatenate(D), csr={})


def least_cost_leg(grid, lam, cost, a_xy, b_xy):
    from scipy import sparse
    from scipy.sparse.csgraph import dijkstra

    if "idx" not in grid:
        grid_graph(grid)
    if lam not in grid["csr"]:
        c = cost[grid["rows"], grid["cols"]]
        data = grid["D"] * (c[grid["I"]] + c[grid["J"]]) / 2
        n = len(grid["rows"])
        grid["csr"][lam] = sparse.coo_matrix((data, (grid["I"], grid["J"])), shape=(n, n)).tocsr()
    s, e = rc_of(grid, a_xy), rc_of(grid, b_xy)
    si, ei = int(grid["idx"][s]), int(grid["idx"][e])
    _, pred = dijkstra(grid["csr"][lam], directed=False, indices=si, return_predecessors=True)
    path, k = [ei], ei
    while k != si:
        k = int(pred[k])
        if k < 0:
            raise RuntimeError("경로 없음")
        path.append(k)
    path = path[::-1]
    rc = np.stack([grid["rows"][path], grid["cols"][path]], axis=1)
    return string_pull(rc, cost, grid["tr"], a_xy, b_xy)


def string_pull(path, cost, tr, a_xy, b_xy):
    """경로 비용을 늘리지 않는 범위에서 꼭짓점을 건너뛴다(8방향 격자의 계단 효과 제거)."""
    pts = np.array([tr * (c + 0.5, r + 0.5) for r, c in path])
    pts[0], pts[-1] = a_xy, b_xy
    cc = cost[path[:, 0], path[:, 1]]
    seg = np.hypot(*np.diff(pts, axis=0).T) * (cc[:-1] + cc[1:]) / 2
    cum = np.concatenate([[0.0], np.cumsum(seg)])

    def line_cost(p, q):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        m = max(int(L / (RES / 3)), 2)
        t = (np.arange(m) + 0.5) / m
        cols = ((p[0] + (q[0] - p[0]) * t - tr.c) / tr.a).astype(int)
        rows = ((p[1] + (q[1] - p[1]) * t - tr.f) / tr.e).astype(int)
        ok = (rows >= 0) & (rows < cost.shape[0]) & (cols >= 0) & (cols < cost.shape[1])
        if not ok.all():
            return math.inf
        v = cost[rows, cols]
        if not np.isfinite(v).all():
            return math.inf
        return float(v.mean()) * L

    def fits(i, j):
        return line_cost(pts[i], pts[j]) <= (cum[j] - cum[i]) * (1 + 1e-9)

    out, i, n = [0], 0, len(pts)
    while i < n - 1:
        step = max(1, (n - 1 - i) // 120)
        best = i + 1
        for j in range(n - 1, i + 1, -step):       # 먼 점부터 성긴 탐색
            if fits(i, j):
                best = j
                break
        for j in range(min(best + step, n - 1), best, -1):  # 찾은 점 너머 세밀 탐색
            if fits(i, j):
                best = j
                break
        out.append(best)
        i = best
    return [tuple(pts[k]) for k in out]


def fit_radius(coords, R, keep=()):
    """꺾인 점마다 반경 R 원곡선이 온전히 들어가도록 꼭짓점을 정리한다(v0.3.5).

    꼭짓점의 접선장 T = R·tan(편각/2)가 양옆 직선 길이의 0.49배를 넘으면 반경을 줄여야 한다. 그런 곳에서는
    짧은 직선 양 끝의 두 꼭짓점을 하나로 합친다. 같은 방향으로 꺾이면 바깥 두 직선의 교점으로 바꾸고,
    반대 방향(S자)이거나 교점이 멀면 편각이 작은 쪽을 지운다. keep(경유역) 꼭짓점은 지우지 않는다.
    """
    P = [np.array(c, float) for c in coords]
    keep = {tuple(np.round(np.array(k, float), 3)) for k in keep}

    def is_keep(p):
        return tuple(np.round(p, 3)) in keep

    def defl(k):
        a, b, c = P[k - 1], P[k], P[k + 1]
        u, v = b - a, c - b
        cr = u[0] * v[1] - u[1] * v[0]
        return math.atan2(cr, float(u @ v))            # 부호 있는 편각

    while len(P) > 2:
        n = len(P)
        seg = [float(np.linalg.norm(P[k + 1] - P[k])) for k in range(n - 1)]
        d = [0.0] + [defl(k) for k in range(1, n - 1)] + [0.0]
        T = [R * math.tan(abs(x) / 2) for x in d]
        worst, wk = 0.0, None
        for k in range(1, n - 1):
            for j in (k - 1, k):                       # 왼쪽·오른쪽 직선
                over = T[k] - 0.49 * seg[j]
                if over > worst:
                    worst, wk = over, (k, j)
        if wk is None:
            break
        k, j = wk
        o = j if j < k else k + 1                      # 짧은 직선 건너편 꼭짓점
        lo, hi = min(k, o), max(k, o)
        if 1 <= lo and hi <= n - 2 and d[lo] * d[hi] > 0 and abs(d[lo] + d[hi]) < math.radians(150) \
                and not is_keep(P[lo]) and not is_keep(P[hi]):
            a, u = P[lo - 1], P[lo] - P[lo - 1]
            c, v = P[hi + 1], P[hi] - P[hi + 1]
            den = u[0] * v[1] - u[1] * v[0]
            if abs(den) > 1e-9:
                t = ((c[0] - a[0]) * v[1] - (c[1] - a[1]) * v[0]) / den
                X = a + u * t
                if t > 0 and np.linalg.norm(X - P[lo]) < 3 * (seg[lo] + R):
                    P[lo:hi + 1] = [X]
                    continue
        cand = [i for i in (lo, hi) if 1 <= i <= n - 2 and not is_keep(P[i])]
        if not cand:
            cand = [i for i in (lo - 1, hi + 1) if 1 <= i <= n - 2 and not is_keep(P[i])]
        if not cand:
            break                                      # 경유역끼리 너무 가까움: 반경 축소를 받아들인다
        del P[min(cand, key=lambda i: abs(d[i]))]
    return [tuple(p) for p in P]


def fillet(coords, R, step=100.0):
    """꺾인 점마다 반경 R 원곡선 삽입(인접 직선 길이가 부족하면 반경 축소)."""
    P = [np.array(c, float) for c in coords]
    out = [P[0]]
    for k in range(1, len(P) - 1):
        a, b, c = P[k - 1], P[k], P[k + 1]
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        if la < 1 or lc < 1:
            continue
        u, v = (a - b) / la, (c - b) / lc
        th = math.acos(max(-1.0, min(1.0, float(u @ v))))  # 내각
        dfl = math.pi - th
        if dfl < 1e-3:
            out.append(b)
            continue
        T = min(R * math.tan(dfl / 2), 0.49 * la, 0.49 * lc)
        Re = T / math.tan(dfl / 2)
        p1, p2 = b + u * T, b + v * T
        bis = (u + v) / np.linalg.norm(u + v)
        ctr = b + bis * (Re / math.sin(th / 2))
        a1, a2 = math.atan2(*(p1 - ctr)[::-1]), math.atan2(*(p2 - ctr)[::-1])
        da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        m = max(int(abs(da) * Re / step), 2)
        for t in np.linspace(0, 1, m + 1):
            ang = a1 + da * t
            out.append(ctr + Re * np.array([math.cos(ang), math.sin(ang)]))
    out.append(P[-1])
    return LineString([tuple(p) for p in out])


# ---------------------------------------------------------------- 평가
def vprofile(ds, z, g, g_avg=None, avg_len=10000.0):
    """최대 기울기 g(와 연속 avg_len 평균 기울기 g_avg)를 지키며 지반고와의 차이(깎기+쌓기 깊이 합)를
    최소로 하는 종단선(선형계획)."""
    from scipy import sparse
    from scipy.optimize import linprog

    n = len(z)
    dd = np.diff(ds)
    wgt = np.zeros(n)
    wgt[:-1] += dd / 2
    wgt[1:] += dd / 2
    I = sparse.identity(n, format="csr")
    D = sparse.diags([-np.ones(n - 1), np.ones(n - 1)], [0, 1], shape=(n - 1, n), format="csr")
    Z = sparse.csr_matrix((n - 1, n))
    A_eq = sparse.hstack([I, I, -I], format="csr")          # p + u − v = z
    A_ub = sparse.vstack([sparse.hstack([D, Z, Z]), sparse.hstack([-D, Z, Z])], format="csr")
    b_ub = np.concatenate([g * dd, g * dd])
    k = int(round(avg_len / max(float(np.median(dd)), 1.0)))
    if g_avg is not None and n > k:
        m = n - k
        Dk = sparse.coo_matrix((np.r_[-np.ones(m), np.ones(m)], (np.r_[np.arange(m), np.arange(m)],
                                np.r_[np.arange(m), np.arange(m) + k])), shape=(m, n)).tocsr()
        Zk = sparse.csr_matrix((m, n))
        span = ds[k:] - ds[:m]
        A_ub = sparse.vstack([A_ub, sparse.hstack([Dk, Zk, Zk]), sparse.hstack([-Dk, Zk, Zk])], format="csr")
        b_ub = np.concatenate([b_ub, g_avg * span, g_avg * span])
    c = np.concatenate([np.zeros(n), wgt, wgt])
    bounds = [(None, None)] * n + [(0, None)] * (2 * n)
    bounds[0] = (z[0], z[0])
    bounds[n - 1] = (z[-1], z[-1])
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=z, bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(res.message)
    return res.x[:n]


def radii(line, ds, h=200.0):
    L = line.length

    def xy(d):
        return np.array([(p.x, p.y) for p in (line.interpolate(v) for v in np.clip(d, 0, L))])
    P, A, B = xy(ds), xy(ds - h), xy(ds + h)
    a = np.linalg.norm(P - A, axis=1)
    b = np.linalg.norm(B - P, axis=1)
    c = np.linalg.norm(B - A, axis=1)
    cross = np.abs((P[:, 0] - A[:, 0]) * (B[:, 1] - A[:, 1]) - (P[:, 1] - A[:, 1]) * (B[:, 0] - A[:, 0]))
    with np.errstate(divide="ignore", invalid="ignore"):
        R = np.where(cross > 1e-6, a * b * c / (2 * cross), np.inf)
    return R


def runs(mask, ds, w, depth):
    """연속 구간: (시작 km, 끝 km, 연장 km, 최대 깊이 m). 연장 합은 터널·교량 후보 합계와 같다."""
    out, i, n = [], 0, len(mask)
    while i < n:
        if not mask[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and mask[j + 1]:
            j += 1
        s0 = max(ds[i] - w[i] / 2, 0.0) / 1000
        ln = float(w[i:j + 1].sum()) / 1000
        out.append((round(s0, 2), round(s0 + ln, 2), round(ln, 2), round(float(depth[i:j + 1].max()), 1)))
        i = j + 1
    return out


def evaluate_leg(line_m, dem, hyr, hyr_m, osm=None):
    L = line_m.length
    # 지형 구분(03과 같은 방법)
    win = m03.terrain_profile(line_m, dem)
    shares = {c: float((win.cls == c).mean()) for c in ("평지", "구릉", "산지")}
    # 하천 교차(03과 같은 방법)
    xs = m03.crossings(None, line_m, hyr, hyr_m, "hyr")
    xcls = [m03.classify(float(hyr.iloc[i].UPLAND_SKM), m03.RIVER_CLASS) for _, i, _ in xs]
    ox = m03.crossings(None, line_m, osm[0], osm[1], "osm") if osm is not None else []
    xpts = gpd.GeoSeries([p for _, _, p in xs], crs=METRIC_CRS).to_crs(WGS84) if xs else []
    xings = []
    for k, ((ch, i, _), cls) in enumerate(zip(xs, xcls)):
        near = [(abs(och - ch), osm[0].name.iloc[oi]) for och, oi, _ in ox
                if abs(och - ch) < 1000 and osm[0].name.iloc[oi]]
        h = hyr.iloc[i]
        xings.append(dict(ch_km=round(ch / 1000, 2), size_class=cls, upland_km2=round(float(h.UPLAND_SKM)),
                          name=min(near)[1] if near else "", lon=round(float(xpts.iloc[k].x), 5),
                          lat=round(float(xpts.iloc[k].y), 5), hyriv_id=int(h.HYRIV_ID)))
    # 종단: 100 m 측점 지반고(3점 중앙값으로 건물·수목 잡음 완화)
    ds = np.linspace(0, L, max(int(L / STEP), 2) + 1)
    pts = gpd.GeoSeries([line_m.interpolate(d) for d in ds], crs=METRIC_CRS).to_crs(WGS84)
    z = dem.sample(pts.x.values, pts.y.values).astype(float)
    z = np.where(np.isnan(z), 0.0, z)
    zm = pd.Series(z).rolling(3, center=True, min_periods=1).median().values
    w = np.gradient(ds)
    out = dict(length_km=L / 1000, terrain=shares, relief_median_m=float(win.relief.median()),
               sea_km=float(w[z <= 0].sum() / 1000),
               x_large=xcls.count("대하천"), x_medium=xcls.count("중하천"), x_small=xcls.count("소하천"))
    out["profile"] = dict(ds=ds, z=zm)
    out["pts"] = (pts.x.values, pts.y.values)
    out["win"] = win
    out["xings"] = xings
    for tag, (g, g_avg) in GRADES.items():
        p = vprofile(ds, zm, g, g_avg)
        cut, fill = zm - p, p - zm
        out[f"tunnel_km_{tag}"] = float(w[cut > CUT_TUNNEL].sum() / 1000)
        out[f"bridge_km_{tag}"] = float(w[fill > FILL_BRIDGE].sum() / 1000)
        out["profile"][f"p_{tag}"] = p
        out[f"runs_{tag}"] = {"터널 후보": runs(cut > CUT_TUNNEL, ds, w, cut),
                              "교량 후보": runs(fill > FILL_BRIDGE, ds, w, fill)}
    # 곡선과 제한 속도
    R = radii(line_m, ds)
    vc = np.sqrt(R * CANT_SUM / 11.8)
    for tag, vmax in (("260", VMAX), ("350", VMAX_HSR)):
        v = np.minimum(vmax, vc)
        out[f"run_min_{tag}"] = float((w / 1000 / v).sum() * 60)
    out["R"] = R
    out["curve_lt_v150_km"] = float(w[vc < 150].sum() / 1000)
    out["curve_lt_v200_km"] = float(w[vc < 200].sum() / 1000)
    return out


SUM_KEYS = ("sea_km", "x_large", "x_medium", "x_small", *[f"{k}_km_{t}" for t in GRADES for k in ("tunnel", "bridge")],
            "curve_lt_v150_km", "curve_lt_v200_km", "run_min_260", "run_min_350")


def aggregate(legs):
    L = sum(x["length_km"] for x in legs)
    out = dict(length_km=L)
    for c in ("평지", "구릉", "산지"):
        out[f"terrain_{c}"] = sum(x["terrain"][c] * x["length_km"] for x in legs) / L
    for k in SUM_KEYS:
        out[k] = sum(x[k] for x in legs)
    out["relief_median_m"] = float(np.median([x["relief_median_m"] for x in legs]))
    return out


# ---------------------------------------------------------------- 사업비
def cost_terrain(row):
    """v0.2 모형과 같은 방법: 연장 × 지형 구분별 철도 단가 × (1+예비비). 철도만(대안 비교 대상)."""
    V = m05.VAL
    unit = {"평지": V["rail_flat"], "구릉": V["rail_hill"], "산지": V["rail_mount"]}
    eok = row["length_km"] * sum(row[f"terrain_{c}"] * unit[c] for c in unit)
    return eok * (1 + V["contingency"]) / V["eok"]


# 공종 단가법(노반+궤도): KDI 공공투자관리센터 「예비타당성조사 수행을 위한 세부지침 도로·철도부문 연구」
# (2021.5) 복선 일반부, 2019년 가격, 억 원/km. 교량은 직접기초(말뚝기초 425), 터널은 NATM.
# 전력·신호·통신·역사·용지비 제외 → 연장에 비례하는 항목이 빠지므로 짧은 대안에 불리한(보수적) 비교값.
STRUCT_UNIT = dict(earth=m05.VAL["civ_earth"], bridge=m05.VAL["civ_bridge"], tunnel=m05.VAL["civ_tunnel"],
                   track=m05.VAL["civ_track"])   # 값은 05의 가정(엑셀 '가정' 시트)과 같다


def cost_structure(row, tag):
    t, b = row[f"tunnel_km_{tag}"], row[f"bridge_km_{tag}"]
    e = max(row["length_km"] - t - b, 0.0)
    U = STRUCT_UNIT
    eok = e * U["earth"] + b * U["bridge"] + t * U["tunnel"] + row["length_km"] * U["track"]
    return eok / m05.VAL["eok"]


# ---------------------------------------------------------------- 실행
def concat(lines):
    coords = []
    for ln in lines:
        c = list(ln.coords)
        if coords and Point(coords[-1]).distance(Point(c[-1])) < Point(coords[-1]).distance(Point(c[0])):
            c = c[::-1]
        coords += c if not coords else c[1:]
    return LineString(coords)


def first_crossing(line, kp_m):
    inter = line.intersection(kp_m.boundary)
    pts = [inter] if inter.geom_type == "Point" else list(getattr(inter, "geoms", []))
    return min(line.project(p) for p in pts)


def graph_route(G, cc, st, names):
    """그래프(OSM 철도·도로) 위에서 경유역을 차례로 잇는 최단경로(미터 좌표)."""
    coords = []
    for a, b in zip(names, names[1:]):
        na, _ = m02.nearest_node(G, cc, *st[a])
        nb, _ = m02.nearest_node(G, cc, *st[b])
        line, _ = m02.route(G, cc, na, nb)
        c = list(line.coords)
        coords += c if not coords else c[1:]
    return to_m(LineString(coords))


def straight_line(grid, lam, nodes, R):
    """경유점(이름, xy) 목록 → 지형 가중 최소비용 직선화 선형과 경유점 사이 다리(leg)."""
    cost = cost_grid(grid, lam)
    verts = []
    for (_, pa), (_, pb) in zip(nodes, nodes[1:]):
        v = least_cost_leg(grid, lam, cost, pa, pb)
        verts += v if not verts else v[1:]
    verts = fit_radius(verts, R, keep=[p for _, p in nodes])
    line = fillet(verts, R)
    cuts = [0.0] + [line.project(Point(p)) for _, p in nodes[1:-1]] + [line.length]
    return line, [(f"{na}–{nb}", substring(line, d1, d2))
                  for (na, _), (nb, _), d1, d2 in zip(nodes, nodes[1:], cuts, cuts[1:])]


def blend(line, dj, L0=JOIN_LEN, R=JOIN_R):
    """선형의 dj 지점(신설 구간과 기존 회랑 구간의 접속부)을 앞뒤 L0 구간의 원곡선으로 바꾼다."""
    if dj - L0 <= 0 or dj + L0 >= line.length:
        return line
    a, j, b = (line.interpolate(d).coords[0] for d in (dj - L0, dj, dj + L0))
    arc = fillet([a, j, b], R)
    c = list(substring(line, 0, dj - L0).coords)[:-1] + list(arc.coords) + list(substring(line, dj + L0, line.length).coords)[1:]
    return LineString(c)


def planned_line(grid, lam, mdl_xy, plan, R, st, st_m, RG, rc, DG, dc, avoid=(), first_rail=None):
    """경유점 사이를 신설(lcp)·기존 철도(rail)·도로 회랑(road)으로 이어 붙인 선형과 역 사이 다리(leg).

    avoid(넓은 수면 다각형)를 도로 회랑 구간이 AVOID_MIN_M 넘게 가로지르면, 그 수면에 가장 가까운 도로 위의 점을
    고정점으로 더해 다시 맞춘다. 도로 자체가 수면을 건너는 곳(교량)은 그대로 둔다.
    """
    cost = cost_grid(grid, lam)
    nodes = [("MDL", "st", "lcp", mdl_xy)] + [(n, k, m, (st_m[n].x, st_m[n].y)) for n, k, m in plan]
    rail, raw, lcp = {}, {}, {}
    if first_rail is not None:                       # 군사분계선에서 첫 역까지 기존 철도 자리(v0.3.19)
        rail[0] = first_rail.simplify(15.0)
    for i, (n, _, m, _) in enumerate(nodes[:-1]):
        if i in rail:
            continue
        if m == "rail":                              # 기존 철도 자리 그대로
            rail[i] = graph_route(RG, rc, st, [n, nodes[i + 1][0]]).simplify(15.0)
        elif m == "road":                            # 도로 회랑: 중심선을 단순화한 꼭짓점만 쓰고 곡선은 신설 구간과 함께 맞춘다
            raw[i] = graph_route(DG, dc, st, [n, nodes[i + 1][0]])
    spans = []                                       # (종류, 시작 좌표, 끝 좌표): 기존 철도 자리·도로 회랑을 따르는 구간
    pins = {i: [] for i in raw}                      # 도로 구간마다 더한 고정점(도로 위)

    def build():
        coords, joins, i = [], [], 0
        spans.clear()

        def add(c):
            c = [tuple(x) for x in c]
            if coords:
                joins.append(len(coords) - 1)
                c = c[(1 if c[0] == coords[-1] else 0):]
            coords.extend(c)
        while i < len(nodes) - 1:
            if i in rail:
                add(list(rail[i].coords))
                spans.append(("기존 철도 자리", rail[i].coords[0], rail[i].coords[-1]))
                i += 1
                continue
            j = i
            while j < len(nodes) - 1 and j not in rail:
                j += 1                                   # i..j: 신설(lcp)·도로 회랑으로 잇는 점들
            start = coords[-1] if coords else nodes[i][3]                    # 앞 구간이 끝난 자리에서 출발
            end = tuple(rail[j].coords[0]) if j in rail else nodes[j][3]     # 다음 기존 철도 구간이 시작하는 자리까지
            verts, keep = [start], [start, end]
            for k in range(i, j):
                pb = end if k == j - 1 else nodes[k + 1][3]
                if k in raw:
                    rd = sorted(set(list(raw[k].simplify(ROAD_TOL).coords) + pins[k]), key=lambda c: raw[k].project(Point(c)))
                    v = [verts[-1]] + rd[1:-1] + [pb if nodes[k + 1][1] == "st" or k == j - 1 else rd[-1]]
                    keep += pins[k]
                    spans.append(("도로 회랑", raw[k].coords[0], raw[k].coords[-1]))
                else:
                    if (k, verts[-1], pb) not in lcp:
                        lcp[(k, verts[-1], pb)] = least_cost_leg(grid, lam, cost, verts[-1], pb)
                    v = lcp[(k, verts[-1], pb)]
                verts += [tuple(x) for x in v[1:]]
                if nodes[k + 1][1] == "st":
                    keep.append(tuple(verts[-1]))
            verts = fit_radius(verts, R, keep=keep)
            add(list(fillet(verts, R).coords))
            i = j
        line = LineString(coords)
        for d in sorted((line.project(Point(coords[k])) for k in joins), reverse=True):
            line = blend(line, d)
        return line

    line = build()
    for _ in range(AVOID_TRIES if raw else 0):
        hit = False
        for w in avoid:
            if w.intersection(line).length <= AVOID_MIN_M:
                continue
            for i, rd in raw.items():
                if rd.distance(w) > AVOID_NEAR_M or rd.intersection(w).length > AVOID_MIN_M:
                    continue                             # 이 도로 구간과 먼 수면이거나 도로가 건너는 수면
                c = w.intersection(line).centroid
                q = tuple(rd.interpolate(rd.project(c)).coords[0])
                if all(Point(q).distance(Point(o)) > AVOID_PIN_GAP_M for o in pins[i]):
                    pins[i].append(q)
                    hit = True
        if not hit:
            break
        line = build()
    sn = [(n, xy) for n, k, _, xy in nodes if k == "st"]
    cuts = [0.0] + [line.project(Point(xy)) for _, xy in sn[1:-1]] + [line.length]
    assert all(b > a for a, b in zip(cuts, cuts[1:])), cuts
    sect = [(kind, line.project(Point(a)) / 1000, line.project(Point(b)) / 1000) for kind, a, b in spans]
    return line, [(f"{na}–{nb}", substring(line, d1, d2)) for (na, _), (nb, _), d1, d2 in zip(sn, sn[1:], cuts, cuts[1:])], sect


def urban_plan(plan, south_prev, st, st_m, RG, rc, towns, first="lcp"):
    """역이 시가지 안에 있으면 역 앞뒤로 시가지를 벗어날 때까지 기존 철도 자리를 따르도록 계획에 통과점(역이름+앞/뒤)을 끼운다."""
    names = [south_prev] + [n for n, k, _ in plan if k == "st"]
    out, prev_mode = [], first
    for n, k, m in plan:
        bef = aft = 0.0
        if k == "st" and n in STATION:
            i = names.index(n)
            ur = graph_route(RG, rc, st, [x for x in (names[i - 1], n, names[i + 1] if i + 1 < len(names) else None) if x])
            s0 = ur.project(st_m[n])
            near = [t for t in towns if t.distance(ur.interpolate(s0)) < 1000.0]
            U = unary_union(near).buffer(100.0) if near else None

            def ext(sign):
                if U is None:
                    return 0.0
                d, last = 0.0, 0.0
                while d <= URBAN_CAP_M and 0 < s0 + sign * d < ur.length:
                    if U.contains(ur.interpolate(s0 + sign * d)):
                        last = d
                    elif d - last > URBAN_GAP_M:
                        break
                    d += 100.0
                return min(last + URBAN_OUT_M, URBAN_CAP_M) if last > 0 else 0.0
            bef, aft = ext(-1), ext(1)
            bef, aft = max(bef, URBAN_MIN.get(n, (0, 0))[0]), max(aft, URBAN_MIN.get(n, (0, 0))[1])
            if prev_mode == "rail" or s0 - bef <= 0:
                bef = 0.0
            if m in (None, "rail") or s0 + aft >= ur.length:
                aft = 0.0
            for tag, off in (("앞", -bef), ("뒤", aft)):
                if off:
                    st_m[n + tag] = ur.interpolate(s0 + off)
                    w_ = to_wgs(st_m[n + tag])
                    st[n + tag] = (w_.x, w_.y)
            print(f"  {n}: 기존 철도 자리 앞 {bef / 1000:.1f} km, 뒤 {aft / 1000:.1f} km")
        if bef:
            out.append((n + "앞", "pt", "rail"))
        if aft:
            out += [(n, k, "rail"), (n + "뒤", "pt", m)]
        else:
            out.append((n, k, m))
        prev_mode = m
    return out


def main():
    ref = gpd.read_file(GIS / "reference_alignments.geojson").to_crs(METRIC_CRS)
    kp_m = to_m(kp_polygon())
    ne = gpd.read_file(f"zip://{CACHE}/ne_10m_admin_0_countries.zip")
    st = stations()
    st_m = {k: to_m(Point(v)) for k, v in st.items()}
    hyr = m03.load_hydrorivers()
    hyr_m = hyr.to_crs(METRIC_CRS)
    osm_riv = m03.load_osm_rivers()
    osm = (osm_riv, osm_riv.to_crs(METRIC_CRS))
    dem = m03.DEM()
    RG, rc, _ = m02.build_rail_graph()
    wf = GIS / "water_corridor.geojson"                        # 01b가 직전 선형 둘레에서 받아 둔 수면. 도로 회랑 구간이 넓은 저수지를 피하는 데 쓴다
    all_water = list(gpd.GeoSeries([shape(f["geometry"]).buffer(0) for f in json.loads(wf.read_text(encoding="utf-8"))["features"]], crs=WGS84).to_crs(METRIC_CRS)) if wf.exists() else []
    all_water = [w for w in all_water if w.area >= WATER_MIN_HA * 1e4]      # 경로 탐색에서 가중을 주는 수면
    big_water = [w for w in all_water if w.area >= AVOID_HA * 1e4]          # 도로 회랑 구간이 피하는 넓은 저수지
    kw = graph_route(RG, rc, st, ["정주", "로하"])              # 곽산 시가지: 곽산역 앞뒤 기존 철도 구간의 양 끝
    ks = kw.project(st_m["곽산"])
    for nm, off in (("곽산동", -KWAKSAN_HALF_M), ("곽산서", KWAKSAN_HALF_M)):
        st_m[nm] = kw.interpolate(ks + off)
        w_ = to_wgs(st_m[nm])
        st[nm] = (w_.x, w_.y)

    for nm, (pair, base, off) in RAIL_PTS.items():
        rr = graph_route(RG, rc, st, list(pair))
        st_m[nm] = rr.interpolate(min(max(rr.project(st_m[base]) + off, 0.0), rr.length))
        w_ = to_wgs(st_m[nm])
        st[nm] = (w_.x, w_.y)

    built = builtup_polygons()
    feats, rows, leg_rows, profiles, sect_rows = [], [], [], {}, []
    struct_rows, xing_rows, detail = [], [], {}
    for ax in AXES:
        print(f"== {ax['axis']}축")
        w, s, e, n = ax["bbox"]
        land_m = to_m(ne.clip((w - 0.5, s - 0.5, e + 0.5, n + 0.5)).union_all())
        grid = build_grid(dem, ax["bbox"], land_m, kp_m, built, all_water)
        DG, dc, _ = m02.build_road_graph(prefer_ref=ax["road_ref"])
        alts = {}

        # A: 기존 철도 참조선(v0.2)의 경계 이북 부분 + (동부) 라선–국경 연장
        segl = [ref[(ref.seg_id == sid) & (ref["mode"] == "rail")].geometry.iloc[0] for sid in ax["segs"]]
        d0 = first_crossing(segl[0], kp_m)
        legs = [(ax["segs"][0], substring(segl[0], d0, segl[0].length))] + list(zip(ax["segs"][1:], segl[1:]))
        if ax["ext"]:
            legs.append(("–".join(ax["ext"]), graph_route(RG, rc, st, list(ax["ext"]))))
        mdl = segl[0].interpolate(d0)
        alts["A"] = dict(name="기존 철도 회랑", lam=None, variant="기존", via="–", std="mix", legs=legs)

        # B: 아시안 하이웨이(AH1·AH6) 도로 회랑을 따르는 선형
        rl = graph_route(DG, dc, st, ax["road_wps"])
        rd0 = first_crossing(rl, kp_m)
        alts["B"] = dict(name=f"도로 회랑({ax['road_ref']})", lam=None, variant="도로", via="–", std="mix",
                         legs=[(f"{ax['road_ref']} 경계 이북", substring(rl, rd0, rl.length))])

        # S: 지형 가중 최소비용 직선화(경유 자유 / 경유 고정)
        for vname, wps in ax["variants"].items():
            nodes = [("MDL", (mdl.x, mdl.y))] + [(k, (st_m[k].x, st_m[k].y)) for k in wps]
            for li, lam in enumerate(LAMBDAS):
                line, legs = straight_line(grid, lam, nodes, R_FILLET)
                via = "·".join(k for k in wps if k in ax["optional"]) or "고정 도시만"
                alts[f"S{li}-{vname}"] = dict(name=f"직선화 S{li}({vname})", lam=lam, variant=vname, via=via,
                                              std="mix", legs=legs)

        # K: 사용자 지정 경로안
        for rt in [r for r in ROUTES if r["axis"] == ax["axis"]]:
            south = graph_route(RG, rc, st, rt["south"])
            sd0 = first_crossing(south, kp_m)
            south_m = substring(south, 0, sd0)
            sev = dict(length_km=south_m.length / 1000)
            R = radii(south_m, np.linspace(0, south_m.length, max(int(south_m.length / STEP), 2) + 1))
            dd = south_m.length / max(len(R) - 1, 1)
            sev["run_min"] = float((dd / 1000 / np.minimum(VMAX_SOUTH, np.sqrt(R * CANT_SUM / 11.8))).sum() * 60)
            kmdl = south.interpolate(sd0)
            nodes = [("MDL", (kmdl.x, kmdl.y))] + [(k, (st_m[k].x, st_m[k].y)) for k in rt["north"]]
            for li, lam in enumerate(LAMBDAS):
                if rt.get("plan"):
                    if "xplan" not in rt:
                        rt["xplan"] = urban_plan(rt["plan"], rt["south"][-2], st, st_m, RG, rc, built, first=rt.get("first", "lcp"))
                    line, legs, sect = planned_line(grid, lam, (kmdl.x, kmdl.y), rt["xplan"], STD[rt["std"]]["R"], st, st_m, RG, rc, DG, dc, avoid=big_water,
                                                     first_rail=substring(south, sd0, south.project(st_m[rt["plan"][0][0]])) if rt.get("first") == "rail" else None)
                    if rt["decision"] == "채택" and PIN_REP.get((ax["axis"], rt["code"])) == lam:
                        sect_rows += [dict(axis=ax["axis"], alt=f"{rt['code']}-S{li}", kind=k, km_from=round(a, 2), km_to=round(b, 2), length_km=round(b - a, 2)) for k, a, b in sect]
                        for tw in built:                 # 새로 놓는 구간이 시가지를 지나는 곳(기존 철도 자리 구간 밖)
                            ix = tw.intersection(line)
                            for part in getattr(ix, "geoms", [ix]):
                                if part.is_empty or part.length < 100:
                                    continue
                                a_, b_ = sorted((line.project(Point(part.coords[0])) / 1000, line.project(Point(part.coords[-1])) / 1000))
                                if not any(k == "기존 철도 자리" and x - 0.3 <= (a_ + b_) / 2 <= y + 0.3 for k, x, y in sect):
                                    sect_rows.append(dict(axis=ax["axis"], alt=f"{rt['code']}-S{li}", kind="시가지 통과(신설)", km_from=round(a_, 2), km_to=round(b_, 2), length_km=round(part.length / 1000, 2)))
                else:
                    line, legs = straight_line(grid, lam, nodes, STD[rt["std"]]["R"])
                alts[f"{rt['code']}-S{li}"] = dict(name=rt["name"], lam=lam, variant=rt["code"],
                                                    via="·".join(rt["north"]), std=rt["std"], legs=legs,
                                                    decision=rt["decision"],
                                                    south=(south_m, sev, "·".join(rt["south"])), note=rt["note"])

        for code, a in alts.items():
            ev = []
            for lname, lg in a["legs"]:
                r = evaluate_leg(lg, dem, hyr, hyr_m, osm)
                ev.append(r)
                leg_rows.append(dict(axis=ax["axis"], alt=code, leg=lname, length_km=round(r["length_km"], 1),
                                     sea_km=round(r["sea_km"], 1),
                                     mount_share=round(r["terrain"]["산지"], 2),
                                     **{f"{k}_km_{t}": round(r[f"{k}_km_{t}"], 1) for t in GRADES for k in ("tunnel", "bridge")},
                                     x_large=r["x_large"], x_medium=r["x_medium"], x_small=r["x_small"],
                                     run_min_260=round(r["run_min_260"], 1), run_min_350=round(r["run_min_350"], 1)))
            profiles[f"{ax['axis']}|{code}"] = [(lname, r["profile"]) for (lname, _), r in zip(a["legs"], ev)]
            if a.get("decision") == "채택":
                detail[(ax["axis"], code)] = [(lname, r) for (lname, _), r in zip(a["legs"], ev)]
            agg = aggregate(ev)
            line = concat([lg for _, lg in a["legs"]])
            near = {k: round(line.distance(st_m[k]) / 1000, 1) for k in ax.get("report", ax["optional"])}
            row = dict(axis=ax["axis"], alt=code, name=a["name"], variant=a["variant"], lam=a["lam"], via=a["via"],
                       std=a["std"], decision=a.get("decision", ""),
                       **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in agg.items()},
                       **{f"dist_{k}_km": v for k, v in near.items()})
            for tag in GRADES:
                row[f"structure_share_{tag}"] = round((agg[f"tunnel_km_{tag}"] + agg[f"bridge_km_{tag}"]) / agg["length_km"], 3)
                row[f"cost_civil_{tag}_tn"] = round(cost_structure(agg, tag), 2)
            bg = BASE_GRADE[a["std"]]
            row["base_grade"] = bg
            row["tunnel_km"], row["bridge_km"] = round(agg[f"tunnel_km_{bg}"], 1), round(agg[f"bridge_km_{bg}"], 1)
            row["structure_share"] = row[f"structure_share_{bg}"]
            row["cost_terrain_tn"] = round(cost_terrain(agg), 2)
            row["cost_struct_tn"] = row[f"cost_civil_{bg}_tn"]
            for (lname, _), r in zip(a["legs"], ev):
                for kind, rr in r[f"runs_{bg}"].items():
                    struct_rows += [dict(axis=ax["axis"], alt=code, leg=lname, grade=bg, kind=kind, from_km=s0,
                                         to_km=s1, length_km=ln, max_depth_m=dm) for s0, s1, ln, dm in rr]
                xing_rows += [dict(axis=ax["axis"], alt=code, leg=lname, **x) for x in r["xings"]]
            if "south" in a:
                sm, sev, sv = a["south"]
                row.update(south_via=sv, south_km=round(sev["length_km"], 1), south_run_min=round(sev["run_min"], 1))
            rows.append(row)
            print(f"  {code:9s} {agg['length_km']:6.1f} km 해상 {agg['sea_km']:4.1f} km 산지 {agg['terrain_산지']:.0%} "
                  f"터널/교량 12.5‰ {agg['tunnel_km_f']:5.1f}/{agg['bridge_km_f']:5.1f} "
                  f"25‰ {agg['tunnel_km_m']:5.1f}/{agg['bridge_km_m']:5.1f} 35‰ {agg['tunnel_km_h']:5.1f}/{agg['bridge_km_h']:5.1f} "
                  f"노반 {row['cost_struct_tn']:.2f}조 "
                  f"교차 {agg['x_large']}/{agg['x_medium']}/{agg['x_small']} "
                  f"시간 {agg['run_min_260']:5.1f}/{agg['run_min_350']:5.1f}분 "
                  f"지형단가 {row['cost_terrain_tn']:.2f}조 | " + ", ".join(f"{k} {v}km" for k, v in near.items()))
            props = dict(axis=ax["axis"], alt=code, name=a["name"], variant=a["variant"], lam=a["lam"], via=a["via"],
                         std=a["std"], decision=a.get("decision", ""), length_km=round(agg["length_km"], 1), part="북측",
                         warning="선별용 대안 선형. 시공선형 아님.",
                         source="Copernicus GLO-90 / HydroRIVERS / " + OSM_ATTRIBUTION)
            feats.append(dict(type="Feature", properties=props,
                              geometry=json.loads(gpd.GeoSeries([to_wgs(line).simplify(0.0002)]).to_json())["features"][0]["geometry"]))
            if "south" in a:
                feats.append(dict(type="Feature", properties=dict(props, part="남측(기존선)", length_km=row["south_km"]),
                                  geometry=json.loads(gpd.GeoSeries([to_wgs(a["south"][0]).simplify(0.0002)]).to_json())["features"][0]["geometry"]))

    # 대표안: 같은 계열(S-자유, S-경유, K1…) 안에서 구조물 보정 사업비가 가장 작은 λ. 최저값의 2% 안이면 가장 짧은 것(단가 미정이면 λ=0.3)
    df = pd.DataFrame(rows)
    df["family"] = df.alt.str.replace(r"^S\d-", "S-", regex=True).str.replace(r"-S\d$", "", regex=True)
    df["rep"] = df.alt.isin(["A", "B"])
    for (axn, fam), g in df[~df.alt.isin(["A", "B"])].groupby(["axis", "family"]):
        key = "cost_struct_tn" if g.cost_struct_tn.notna().all() else None
        if (axn, fam) in PIN_REP:
            best = g.loc[(g.lam - PIN_REP[(axn, fam)]).abs().idxmin()]
        elif key:   # 공사비가 최저값의 2% 안이면 선별 오차 범위로 보고 그중 가장 짧은 선형을 대표로 한다(v0.3.5)
            near = g[g[key] <= g[key].min() * (1 + REP_TOL)]
            best = near.loc[near.length_km.idxmin()]
        else:
            best = g.loc[(g.lam - 0.3).abs().idxmin()]
        df.loc[best.name, "rep"] = True
    df.to_csv(DATA / "alignment_alternatives.csv", index=False, encoding="utf-8-sig")
    reps = set(zip(df[df.rep].axis, df[df.rep].alt))
    for f in feats:
        f["properties"]["rep"] = (f["properties"]["axis"], f["properties"]["alt"]) in reps
    for k in sorted({w for ax in AXES for w in ax["road_wps"] + sum(ax["variants"].values(), [])}
                    | {w for r in ROUTES for w in r["south"] + r["north"]}):
        lon, lat = st[k]
        feats.append(dict(type="Feature", properties=dict(kind="waypoint", name=k),
                          geometry=dict(type="Point", coordinates=[lon, lat])))
    pd.DataFrame(leg_rows).to_csv(DATA / "alignment_alternatives_legs.csv", index=False, encoding="utf-8-sig")
    sdf = pd.DataFrame(struct_rows).sort_values(["axis", "alt", "leg", "from_km"], kind="stable")
    leg_order = {(r["axis"], r["alt"], r["leg"]): k for k, r in enumerate(leg_rows)}
    sdf = sdf.assign(_o=[leg_order[k] for k in zip(sdf.axis, sdf.alt, sdf.leg)]).sort_values(["_o", "from_km"]).drop(columns="_o")
    sdf.to_csv(DATA / "alignment_structures.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(xing_rows).to_csv(DATA / "alignment_crossings.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(sect_rows, columns=["axis", "alt", "kind", "km_from", "km_to", "length_km"]).to_csv(DATA / "corridor_sections.csv", index=False, encoding="utf-8-sig")
    # 채택 대표 선형의 100 m 측점 자료(공구 분할 03c의 입력): 좌표, 지반고, 기준 기울기 계획고, 곡선 반경, 지형 구분
    pts_rows = []
    for (axn, code), legs_ in detail.items():
        if (axn, code) not in reps:
            continue
        bg = df[(df.axis == axn) & (df.alt == code)].base_grade.iloc[0]
        for lname, r in legs_:
            p, (lon, lat), win = r["profile"], r["pts"], r["win"]
            wi = np.minimum((p["ds"] // 1000).astype(int), win.index.max())
            pts_rows.append(pd.DataFrame(dict(
                axis=axn, alt=code, leg=lname, ch_km=np.round(p["ds"] / 1000, 4), w_km=np.round(np.gradient(p["ds"]) / 1000, 5),
                lon=np.round(lon, 5), lat=np.round(lat, 5), z=np.round(p["z"], 1), p=np.round(p[f"p_{bg}"], 3),
                radius_m=np.where(np.isfinite(r["R"]), np.round(np.minimum(r["R"], 1e6)), 1e6).astype(int),
                kind=np.where(p["z"] - p[f"p_{bg}"] > CUT_TUNNEL, "터널 후보",
                              np.where(p[f"p_{bg}"] - p["z"] > FILL_BRIDGE, "교량 후보", "토공")),
                terrain=win.cls.reindex(wi).values, relief_m=np.round(win.relief.reindex(wi).values))))
    pd.concat(pts_rows).to_csv(DATA / "adopted_points_100m.csv", index=False, encoding="utf-8-sig")
    prof = {k: [dict(leg=ln, ch=[round(float(x) / 1000, 2) for x in p["ds"][::10]],
                     z=[round(float(x)) for x in p["z"][::10]],
                     **{f"p_{t}": [round(float(x)) for x in p[f"p_{t}"][::10]] for t in GRADES})
                for ln, p in v] for k, v in profiles.items()}
    (DATA / "alignment_profiles.json").write_text(json.dumps(prof, ensure_ascii=False), encoding="utf-8")

    def rnd(o):
        if isinstance(o, float):
            return round(o, 5)
        if isinstance(o, list):
            return [rnd(x) for x in o]
        if isinstance(o, dict):
            return {k: rnd(v) for k, v in o.items()}
        return o
    (GIS / "alignment_alternatives.geojson").write_text(json.dumps(rnd(dict(
        type="FeatureCollection", name="alignment_alternatives", attribution=OSM_ATTRIBUTION,
        features=feats)), ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
