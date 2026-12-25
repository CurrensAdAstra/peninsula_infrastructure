"""공통 설정: 경로, 좌표계, 구간 정의.

모든 스크립트는 프로젝트 루트에서 실행한다.
원본 다운로드 캐시는 환경변수 PI_CACHE(기본 gis/_cache)에 둔다.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path(os.environ.get("PI_CACHE", ROOT / "gis" / "_cache"))
CACHE.mkdir(parents=True, exist_ok=True)
GIS = ROOT / "gis"
DATA = ROOT / "data"

# 분석 범위(남, 서, 북, 동) — 서울~라선, 블라디보스토크 구간은 별도 사업이므로 제외
BBOX = (37.40, 124.10, 42.80, 130.80)

# 길이·버퍼 계산용 투영 좌표계 (UTM 52N, 한반도 중부)
METRIC_CRS = "EPSG:32652"
WGS84 = "EPSG:4326"

USER_AGENT = "infra-planning-research/0.2 (concept study; low-volume)"

# 구간 정의: 새 ID 체계 (구간 SEG-*, 공구 W1-01 형식)
# start/end 는 OSM 역(station) 이름 후보 → 없으면 도시 중심점 사용
SEGMENTS = [
    # seg_id, 축, 구간명, 계획연장 v0.1, 공구수, 시점, 종점
    ("SEG-W1", "서부", "서울–개성", 70, 4, "서울", "개성"),
    ("SEG-W2", "서부", "개성–평양", 160, 8, "개성", "평양"),
    ("SEG-W3", "서부", "평양–신의주", 190, 10, "평양", "신의주"),
    ("SEG-E1", "동부", "속초–원산", 190, 10, "속초", "원산"),
    ("SEG-E2", "동부", "원산–함흥", 100, 5, "원산", "함흥"),
    ("SEG-E3", "동부", "함흥–청진", 365, 19, "함흥", "청진"),
    ("SEG-E4", "동부", "청진–라선", 85, 5, "청진", "라선"),
]

# v0.1 공구 ID → v0.2 공구 ID 매핑 생성 규칙: 축 내 순번을 구간별 순번으로 재부여
LEGACY_PREFIX = {"서부": "W", "동부": "E"}

OSM_ATTRIBUTION = "© OpenStreetMap contributors (ODbL 1.0)"
