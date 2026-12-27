# 공간정보

모든 레이어는 WGS84 경위도(EPSG:4326)다. QGIS에서 바로 열 수 있다. 길이와 면적은 UTM 52N(EPSG:32652)에서 계산했다.

| 파일 | 내용 |
|---|---|
| `reference_alignments.geojson` | 구간별 철도·도로 참조선(14개). 속성: 연장, 남측 연장, 보간 연장, 구성 노선 |
| `packages.geojson` | 61개 개념 공구(철도 참조선 균등 등분). 속성은 `data/package_register.csv`와 같다 |
| `river_crossings.geojson` | 하천 교차 후보 600곳(철도 294, 도로 306). 유역면적·Strahler 차수·평균유량·규모 구분 |
| `border_kp.geojson` | 군사분계선 부근 남북 경계(OSM 행정경계에서 추출) |
| `corridor_overview.svg` | 개요도(본문 제1부) |
| `map_west.svg`, `map_east.svg` | 축별 상세도: 공구 지형, 하천 교차 |
| `alignment_alternatives.geojson` | 선형 대안 36개(서부 22, 동부 14)와 경유역. 속성: 대안 ID, λ, 경유 조건, 북측·남측 구분, 대표안 여부(`rep`), 경로 결정(`decision`: 채택/제외) |
| `alternatives_west.svg`, `alternatives_east.svg` | 축별 선형 대안 지도: 기존 철도·AH 도로 회랑, 최대 직선화, 채택 경로(경의고속철도 해주 미경유, 동해선 축 함흥 미경유) |
| `alternatives_tradeoff.svg` | 직선화 정도(λ)에 따른 연장과 노반·궤도 공사비 |
| `line_west.svg`, `line_east.svg` | 채택 경로 상세도: 음영기복(Copernicus GLO-90), 터널·교량 후보 구간, 대하천 교차, 50 km 거리표, 미경유 도시 |
| `lots.geojson` | 채택 선형 공구 50개(K1-01~18, K3-01~32)의 선. 속성: 공구 이름, 위치(km), 시점·종점 이름, 유형, 터널·교량 후보 연장, 하천 교차 수, 노반·궤도 공사비, 개략 사업비. 전체 속성은 `data/lot_register.csv` |
| `facilities.geojson`, `data/station_register.csv`(역과 시간표) | 변전소·구분소·보조구분소·관리소 배치 후보(점). 속성은 `data/facility_register.csv`와 같다 |
| `lot_maps/<공구>.svg` | 공구별 위치도: 음영기복, OSM 하천·기존 철도·지명, 터널·교량 후보, 대·중하천 교차, 5 km 거리표, 경위도 눈금(WGS84) |
| `map.html` | 대화형 지도. 파일을 더블클릭해 열면 인터넷 없이 작동한다. 선형 대안은 레이어 목록에서 켜고 끈다. `map.html#west`, `#east`로 열면 채택 경로로, `map.html#K1-05`처럼 공구 ID로 열면 그 공구로 확대한다 |
| `map_data.js` | 대화형 지도의 주제도 데이터(참조선·공구·하천 교차·경계) |
| `map_basemap.js` | 오프라인 배경지도: 내려받은 OSM 철도·도로·지명, HydroRIVERS 주요 하천(유역 300 km² 이상), Natural Earth 육지 |
| `vendor/leaflet/` | Leaflet 1.9.4(BSD-2-Clause) 로컬 사본 |

## 만든 방법

1. **참조선:** OSM 철도망(운영·건설 중·폐선, 군용 제외)과 도로망(motorway·trunk·primary)에서 시점역과 종점역 사이 최단 경로를 찾았다. DMZ처럼 OSM에 연결이 없는 짧은 틈은 직선으로 보간했고, 그 길이를 `gap_km`에 기록했다.
2. **남측 연장:** OSM의 북한 행정경계(admin_level=2) 다각형 밖에 있는 길이다.
3. **공구:** 철도 참조선을 구간별 공구 수로 균등하게 나눴다.
4. **하천 교차:** HydroRIVERS v1.0 하천(유역 10 km² 이상)과 참조선의 교차점이다. 같은 하천과 300 m 안에서 다시 교차하면 하나로 합쳤다. 이름은 1 km 안에서 교차하는 OSM 하천에서 가져왔다.
5. **지형:** Copernicus GLO-90 DEM을 참조선 좌우 0, ±500, ±1,000 m에서 200 m 간격으로 읽었다. 1 km 구간 기복이 30 m 미만이면 평지, 30~100 m는 구릉, 100 m 이상은 산지다.
6. **선형 대안(`scripts/03b_alignment_alternatives.py`):**
   - DEM을 300 m UTM 격자로 바꾸고, 육지이면서 북측 경계 안인 셀만 통행 가능하게 했다. Natural Earth 해안선은 일반화되어 바다가 섞이므로, 90 m DEM에 0 m(바다) 화소가 하나라도 있는 셀도 막았다(v0.3.2). 대안별 바다 구간 길이는 `sea_km`에 있다. 직선화·경로안은 모두 1 km 이하다. 동부 기존 철도·도로 회랑(OSM)은 해안에 바짝 붙어 있어 2~4 km가 나오며, 실제로 바다를 지나는 것은 아니다.
   - 셀 비용은 1 + λ × (1.5 km 창 기복 m ÷ 100)이다. 16방향 격자 그래프에서 최단경로(Dijkstra)를 찾고, 비용을 늘리지 않는 범위에서 꼭짓점을 건너뛰어 곧게 폈다. 꺾이는 점에는 원곡선(250 km/h급 2,900 m, 350 km/h급 6,100 m)을 넣었다. 인접 직선이 짧아 원곡선이 들어가지 않는 꺾임은 이웃 꺾임과 합쳐 기준 반경을 지키게 했다(v0.3.5). 경유역 꼭짓점은 합치지 않는다.
   - 100 m 간격 지반고에 최대 기울기를 지키는 종단선을 선형계획으로 맞췄다. 깎기 50 m 초과는 터널 후보(v0.3.14, 종전 25 m), 쌓기 12 m 초과는 교량 후보다. 연속 구간은 `data/alignment_structures.csv`, 하천 교차는 `data/alignment_crossings.csv`에 있다.
   - **시가지·수면 가중(v0.3.17):** 셀 비용에 시가지 칸은 11배, 수면 칸은 11배를 곱한다. 시가지는 OSM `landuse=residential` 면(`01_fetch_osm.py builtup`)을 100 m로 묶어 100 ha가 넘는 덩어리와 도시·읍 지명점 둘레(도시 2.5 km, 읍 1 km)이고, 둘레 300 m를 더 막는다. 수면은 `water_corridor.geojson`(직전 선형 3 km 안, 5 ha 이상)이다. 수면 파일이 직전 선형에서 나오므로 `01b`와 `03b`를 선형이 바뀌지 않을 때까지 번갈아 돌린다.
   - **채택 경로안의 도시 구간(v0.3.17):** 역이 있는 도시에서는 역 앞뒤로 시가지를 벗어날 때까지(최대 8 km) OSM 기존 철도 선형을 그대로 따른다. 평양은 력포–평양–순안, 곽산은 곽산역 앞뒤 3.5 km씩이다. 순안–신안주는 AH1 도로 중심선을 300 m로 단순화한 꼭짓점을 쓰고, 20 ha가 넘는 저수지를 100 m 넘게 가로지르면 가장 가까운 도로 위 점을 고정점으로 더한다. 접속부는 반경 1,500 m 원곡선으로 잇는다. 구간 목록은 `data/corridor_sections.csv`다. 직선화 대안(S)과 제외한 경로안은 도시 안도 새로 놓는 선형이다.
   - **공구 단위 기존 철도 구간(v0.3.19):** 경의고속철도는 군사분계선–개성, 사리원역 남쪽 18.7 km, 평양역 남쪽 38.9 km(황주)–평양–순안–신안주, 신안주역 서쪽 20.7 km도 OSM 기존 철도 선형을 그대로 따른다(`03b`의 `RAIL_PTS`, `first="rail"`). v0.3.17~18의 순안–신안주 AH1 도로 회랑 구간은 쓰지 않는다.
   - **2단계 기존선 직선화(v0.3.21):** `08_phase2.py`가 OSM 철도망의 기존선 네 노선을 시가지 밖에서 곧게 펴 `gis/phase2_lines.geojson`을 만든다(허용 폭 1 km·R 1,100 m 채택). 대화형 지도에서는 `map.html#phase2`로 켠다.
   - **고속도로 선형(v0.3.26):** `03e_expressway.py`가 채택 철도 선형에서 역 14곳 둘레만 떼어 시가지 밖으로 도는 도로 선형을 만들어 `gis/expressway.geojson`(나란히·분리·나들목)에 쓴다. 대화형 지도의 `고속도로(역 근처 분리)` 층.
   - **KMZ 뷰어(v0.3.28):** `gis/kmz_viewer.html`(사이트에서는 `kmz.html`). KMZ·KML 파일을 브라우저 안에서 풀어(서버 전송 없음) 폴더 트리, 선·점·면, 이름 찾기로 보여 준다. `kmz.html?src=주소`로 같은 사이트나 CORS가 열린 주소의 파일을 바로 열 수 있다. v0.3.29부터 주소 없이 열면 사이트에 함께 올린 한국 철도 자료(`downloads/KoreaRailroad_Ver2021.04.kmz`)를 연다.
   - **함흥–장진 검토(v0.3.26):** `10_jangjin.py`가 표고 격자 위에서 기울기 제한 최소비용 탐색으로 황초령 오르막 선형 셋(25‰, 35‰, 톱니궤도)을 찾아 `gis/jangjin_options.geojson`에 쓴다. `map.html#jangjin`으로 연다. 검토용이며 채택한 선형이 아니다.
   - **기존 철도노선(v0.3.23):** `09_existing_rail.py`가 사용자가 넣은 `data/KoreaRailroad_Ver2021.04.kmz`(KOREA RAILROAD DB, Zermoth; 커뮤니티 자료, v0.3.29부터 저장소에 올림)에서 북측 영업선을 뽑아 `gis/existing_rail_kp.geojson`(표시용)을 만든다. 국경선은 Natural Earth, 중국 기존 철도는 OSM에서 `04_maps.py`가 뽑는다.
   - **지형도 배경(v0.3.20):** `04_maps.py`의 `terrain_files()`가 Copernicus GLO-90을 1°당 400화소로 줄여 고도 채색·음영 그림 `map_terrain.jpg`(웹 메르카토르, 124–131°E·37–43°N)와 약 1 km 고도 격자 `map_terrain.js`를 만든다. 두 파일이 있으면 다시 만들지 않는다.
   - 남측 구간(경로안)과 라선–두만강 기존선은 OSM 철도망 최단경로다. 도로 회랑은 AH1·AH6 노선번호 도로를 우선했다.

## 대화형 지도의 배경

OpenStreetMap 타일 서버는 Referer 헤더가 없는 요청을 막는다. 그래서 `map.html`을 파일(file://)로 열면 OSM 타일이 403 오류를 낸다. OSM 이용 정책은 타일 대량 다운로드도 금지한다. 그래서 `map.html`은 이미 Overpass API로 내려받은 OSM 벡터 데이터로 만든 **오프라인 기본도**를 기본으로 쓴다. 웹(https)으로 배포한 경우에는 OSM 타일을 기본으로 쓰고, 타일이 실패하면 오프라인 기본도로 자동 전환한다. 우상단 레이어 선택에서 바꿀 수 있다.

## 한계

참조선은 기존 선로·도로를 따른 기준선이다. 선형 대안은 90 m DEM에서 만든 선별용 선형이다. 둘 다 신규 시공선형, 하천 횡단 위치, 공구 경계, 시공 좌표로 쓸 수 없다. OSM은 북한 지역을 주로 위성영상으로 그렸으므로 시설 상태와 규격은 알 수 없다. 하천 교차 후보는 교량·암거 수량이 아니다. `docs/02_validation_plan.md`의 검증을 수행하기 전에는 수량 산출이나 착공 판단에 사용하지 않는다.

## 라이선스

참조선, 공구, 교차점, 경계는 OpenStreetMap 자료에서 만든 파생 데이터베이스다. **© OpenStreetMap contributors, ODbL 1.0**을 따른다. 하천 속성은 HydroRIVERS(Lehner & Grill, 2013), 지형은 Copernicus DEM GLO-90, 지도 배경은 Natural Earth(퍼블릭 도메인)를 썼다.

## 다시 만들기

```bash
python -m venv .venv && .venv/bin/pip install -r scripts/requirements.txt
export PI_CACHE=/tmp/pi_cache    # 원본 다운로드 캐시(약 30 MB)
.venv/bin/python scripts/01_fetch_osm.py
.venv/bin/python scripts/02_build_alignments.py
.venv/bin/python scripts/03_packages_rivers_terrain.py   # HydroRIVERS 90 MB 내려받은 뒤 한반도만 남김
.venv/bin/python scripts/03b_alignment_alternatives.py    # DEM 원격 판독, 수 분 소요
.venv/bin/python scripts/03c_lots.py                     # 채택 선형 공구 분할(03b의 100 m 측점 사용)
.venv/bin/python scripts/01b_fetch_water.py              # 채택 선형 주변 수면(OSM) → gis/water_corridor.geojson
.venv/bin/python scripts/03d_facilities.py               # 변전소·구분소·관리소 배치 후보(간격 규칙)
.venv/bin/python scripts/04_maps.py                      # Natural Earth 배경(5 MB) 자동 다운로드, 상세도 음영기복용 DEM 축소판 원격 판독
.venv/bin/python scripts/04b_lot_maps.py                 # 공구별 위치도(DEM 원격 판독)
.venv/bin/python scripts/05_build_model.py
```

DEM 서버가 느리면 필요한 타일(`Copernicus_DSM_COG_30_N37_00_E124_00_DEM.tif` 형식)을 `$PI_CACHE/dem/`에 미리 받아 두면 03·03b·04b가 그 파일을 쓴다.

`05_build_model.py`는 LibreOffice가 있으면 수식을 재계산해 저장한다. OSM은 계속 편집되므로 다시 추출하면 값이 조금 달라질 수 있다.
