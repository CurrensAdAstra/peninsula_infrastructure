# 북한 지역 국가 기간 인프라 구축 프로젝트

**v0.3.15 / 개념계획 / 2026-12-26** · 웹페이지: https://currensadastra.github.io/peninsula_infrastructure/

독립적으로 관리하기 위한 민간 재건 프로젝트 파일 모음이다. 정식 실시설계나 타당성 보고서가 아니다. v0.2는 OpenStreetMap(OSM) 기반 참조선과 공개 지형·하천 자료로 v0.1의 개념 가정을 구체화했다. v0.3은 선형 대안(직선화, 경의고속철도·동해선 축 경로안)을 비교하고 남측 시설 현황을 공식 자료와 대조했다. v0.3.1에서 해주·함흥 미경유로 경로를 정했다. v0.3.2에서 바다 위를 지나던 해안 선형 오류를 고치고, 경의고속철도를 신안주에서 꺾게 했으며, 노선 상세 웹페이지를 추가했다. v0.3.3에서 고친 수치로 함흥 미경유를 다시 확정했다. v0.3.4에서 채택 선형을 공구 50개로 나누고 공구별 웹페이지를 추가했다. v0.3.5에서 기준 미달 곡선을 고치고, 공구에 이름을 붙이고, 기본 사업비를 채택 선형 공구 기준으로 바꿨다. v0.3.6에서 라선–두만강 국경 구간과 중국 단둥 국제연결 비용을 기본 사업비에 넣었다.

## v0.3 요약

| 항목 | v0.3.15 | v0.2 |
|---|---|---|
| 선형 대안 | 36개(기존 철도·AH 도로 회랑, 직선화 λ 4단계 × 경유 조건, 경로안 4개) | 참조선만 |
| 서부 채택 경로(북측) | 경의고속철도(해주 미경유, 신안주 경유) 354 km, 노반·궤도 4.97조 원(기존 철도 회랑 428 km). 고속 여객·화물 공용(낮 여객, 밤 화물), 최대 기울기 12.5‰(v0.3.14) | – |
| 동부 채택 경로(국경까지) | 동해선 축(AH6 회랑, 함흥 미경유) 638 km, 10.43조 원(기존 철도 회랑 796 km, 10.30조 원) | 라선까지 |
| 경유 도시 | 해주·함흥 미경유(v0.3.1), 신안주 경유(v0.3.2). 원산은 지형상 통과점, 사리원은 비용 최적 통로. 함흥은 경유하는 쪽이 0.16조 원 적지만 미경유 재확정(v0.3.3) | – |
| 역 | 북측 12곳: 개성·사리원·평양·신안주·정주·신의주, 고성·원산·함흥·단천·청진·라선. 함흥역·단천역은 노선을 바꾸지 않고 더함(v0.3.12). 목록 `data/station_register.csv` | – |
| 소요시간 | 모든 역 정차(역당 2분, 가감속 포함): 군사분계선–신의주 96분, 군사분계선–두만강 국경 178분. 정차 없이 61분 / 148분. 동해선 축 최고속도는 KTX-이음에 맞춘 260 km/h(v0.3.15, 종전 200 km/h에서 217분) | – |
| 변전소·관리소 | 변전소 25, 구분소 27, 보조구분소 76, 관리소 25곳 배치 후보. 목록 `data/facility_register.csv`(v0.3.10) | – |
| 전원 | 황해도 지방에 대규모 태양광 발전단지(v0.3.10, 규모 미정, 사업비 밖) | – |
| 채택 선형 공구 | 50개(경의고속철도 K1-01~18, 동해선 축 K3-01~32), 약 20 km 단위, 공구별 웹페이지(v0.3.4). 공구 이름(K1-05 광명공구 등)과 개략 사업비(v0.3.5). 공구별 지도(경위도 눈금)·좌표표·좌표 파일(v0.3.7) | – |
| 터널 후보 | 114곳, 89.7 km(경의 28곳 10.4 km, 동해선 86곳 79.3 km). 최장 4.5 km. 기준은 깎기 50 m 초과(v0.3.14, 종전 25 m), 그보다 얕으면 깎음. 목록 `data/tunnel_register.csv` | – |
| 곡선 | 모든 원곡선이 기준 반경 충족(경의 6,100 m, 동해선 2,900 m, v0.3.5) | – |
| V01 | 남측 시설 공식 자료 대조(일부 미확인) | 웹 조사 |
| 기본 사업비 | 153.31조 원(채택 선형 공구 992.1 km, 두만강 국경까지. 국제연결(중국 단둥) 0.41조 원 포함, v0.3.6) | 160.85조 원(1,050 km) |

v0.2에서는 OSM 참조선(철도 1,282.5 km), 공구 61개(`W1-01` 형식), 하천 교차 후보 294곳, 지형 가중 단가, 단계 승인 G0~G5를 도입했다.

## 파일

| 파일 | 내용 |
|---|---|
| `docs/01_master_plan.md` / `.pdf` | 기본계획 본문 / 열람용 PDF |
| `docs/02_validation_plan.md` | 검증 실행계획: 단계 승인, V01–V08 세부 작업, 데이터 한계, 수치 이력 |
| `docs/03_sources.md` | 출처: 기준, 공간 데이터 라이선스, 단가 벤치마크, 남측 시설 현황 |
| `data/segments.csv` | 7개 구간: 계획·직선·OSM 참조선 연장, 남측 연장, 지형 비율, 하천 교차 수 |
| `data/package_register.csv` | 61개 개념 공구: 위치(km), 남북 위치, 지형, 하천 교차, v0.1 ID 대응, 단계 |
| `data/river_crossings.csv` | 하천 교차 후보 600곳(철도·도로 참조선) |
| `data/alignment_alternatives.csv` | 선형 대안 36개: 연장, 지형, 하천 교차, 터널·교량 후보, 주행시간, 공사비, 경유 도시와의 거리, 바다 구간(`sea_km`), 경로 결정 |
| `data/alignment_alternatives_legs.csv` | 대안별 경유역 사이 구간 값 |
| `data/alignment_profiles.json` | 대안별 종단(지반고·계획고, 1 km 간격) |
| `data/alignment_structures.csv` | 대안별 터널·교량 후보 구간(구간 내 위치, 길이, 최대 깎기·쌓기 깊이) |
| `data/alignment_crossings.csv` | 대안별 하천 교차(위치, 규모, 유역면적, 이름) |
| `data/adopted_points_100m.csv` | 채택 선형(K1·K3) 100 m 측점: 좌표, 지반고, 계획고, 곡선 반경, 공종, 지형 구분 |
| `data/lot_register.csv` | 채택 선형 공구 50개: 위치, 지형, 선형, 공종 구성, 하천 교차, 노반·궤도 공사비 |
| `data/lot_structures.csv` / `lot_crossings.csv` | 공구별 터널·교량 후보 목록 / 하천 교차 목록 |
| `data/model_summary.json` | 사업비 모델 결과 요약(문서·웹페이지 수치 출처) |
| `gis/` | 참조선·공구·교차점·경계 GeoJSON, 개요·상세 지도(SVG), 대화형 지도(`map.html`). `gis/README.md` 참고 |
| `models/planning_model.xlsx` | 가정(파란색) → 구간 → 사업비 → 재원·철도자재. 공구·하천교차·노선대안·단가근거·검증 시트 포함 |
| `scripts/` | 데이터 수집부터 웹사이트까지 재현 스크립트 |
| `site/` | GitHub Pages로 배포되는 정적 웹사이트(스크립트 07이 생성). 노선 상세 `lines.html`, 공구 구성 `lots.html`과 공구별 `lot-K1-01.html` 등 포함 |

## 사용 순서

PDF나 웹페이지로 전체 계획을 읽고 Markdown에서 수정한다. Excel에서 파란색 가정(지형별 단가, 연장 시나리오, 투자기간 등)을 바꿔 사업비와 재원조달을 검토한다. `gis/map.html`은 파일을 더블클릭하면 인터넷 없이 열린다. GeoJSON은 QGIS에서 열 수 있다. 참조선은 기존 선로를 따른 기준선이며 실제 노선이 아니다. 공구별 위치와 구조물 수량은 전문 조사와 승인 이후 확정한다.

## 다시 만들기

```bash
python -m venv .venv && .venv/bin/pip install -r scripts/requirements.txt
export PI_CACHE=/tmp/pi_cache
for s in 01_fetch_osm 02_build_alignments 03_packages_rivers_terrain 03b_alignment_alternatives 03c_lots 04_maps 04b_lot_maps 05_build_model 06_build_pdf 07_build_site; do
  .venv/bin/python scripts/$s.py
done
```

`main` 브랜치에 올리면 GitHub Actions(`.github/workflows/pages.yml`)가 `site/`를 GitHub Pages로 배포한다. 버전 이력은 git 태그(`v0.1`, `v0.2`, `v0.3`, `v0.3.1`, `v0.3.2`, `v0.3.3`, `v0.3.4`, `v0.3.5`, `v0.3.6`, `v0.3.7`, `v0.3.8`, `v0.3.9`, `v0.3.10`, `v0.3.11`, `v0.3.12`, `v0.3.13`, `v0.3.14`, `v0.3.15`)로 관리한다.

## 적용 범위

민간 인프라, 자발적 유급 고용, 안전·환경·권리 보장을 다룬다. 토지보상비는 본 계산에서 제외하지만 무보상 수용을 가정하지 않는다. 강제동원·군용 자산 배치·정밀 시공좌표는 포함하지 않으며, OSM 수집에서도 군용 선로는 제외했다.

## 데이터 출처와 라이선스

- 참조선·공구·교차점·경계: © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/). 이 파생 데이터도 ODbL을 따른다.
- 하천: HydroRIVERS v1.0 (Lehner & Grill, 2013), 지형: Copernicus DEM GLO-90 (© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA), 배경: Natural Earth(퍼블릭 도메인).
- `gis/vendor/leaflet/`: Leaflet 1.9.4, BSD-2-Clause.
- 문서·스크립트 자체의 라이선스는 아직 정하지 않았다.
