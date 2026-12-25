# 북한 지역 국가 기간 인프라 구축 프로젝트

**v0.2 / 개념계획 / 2026-12-25** · 웹페이지: https://currensadastra.github.io/peninsula_infrastructure/

독립적으로 관리하기 위한 민간 재건 프로젝트 파일 모음이다. 정식 실시설계나 타당성 보고서가 아니다. v0.2는 OpenStreetMap(OSM) 기반 참조선과 공개 지형·하천 자료로 v0.1의 개념 가정을 구체화했다.

## v0.2 요약

| 항목 | v0.2 | v0.1 |
|---|---|---|
| 노선 표현 | OSM 기존 철도·도로를 따른 참조선(철도 1,282.5 km) | 도시 간 직선 |
| 남측 중복(V01) | 110.0 km 산정, 남측 시설 현황 조사 | 미확인 |
| 공구 | 61개, 위치(km)·지형·하천 교차 부여, ID `W1-01` 형식 | ID만 존재 |
| 하천 교차 | 후보 294곳(대 12 / 중 58 / 소 224), 수량 아님 | 교량 후보 1,678(폐기) |
| 사업비 | 지형 가중 단가, 기본 160.85조 원(비교 174.10 / 188.70) | 148.32조 원 |
| 검증 | 단계 승인 G0~G5, 과제별 실행계획 | 과제 목록 |

## 파일

| 파일 | 내용 |
|---|---|
| `docs/01_master_plan.md` / `.pdf` | 기본계획 본문 / 열람용 PDF |
| `docs/02_validation_plan.md` | 검증 실행계획: 단계 승인, V01–V08 세부 작업, 데이터 한계, 수치 이력 |
| `docs/03_sources.md` | 출처: 기준, 공간 데이터 라이선스, 단가 벤치마크, 남측 시설 현황 |
| `data/segments.csv` | 7개 구간: 계획·직선·OSM 참조선 연장, 남측 연장, 지형 비율, 하천 교차 수 |
| `data/package_register.csv` | 61개 개념 공구: 위치(km), 남북 위치, 지형, 하천 교차, v0.1 ID 대응, 단계 |
| `data/river_crossings.csv` | 하천 교차 후보 600곳(철도·도로 참조선) |
| `data/model_summary_v02.json` | 사업비 모델 결과 요약(문서·웹페이지 수치 출처) |
| `gis/` | 참조선·공구·교차점·경계 GeoJSON, 개요·상세 지도(SVG), 대화형 지도(`map.html`). `gis/README.md` 참고 |
| `models/planning_model.xlsx` | 가정(파란색) → 구간 → 사업비 → 재원·철도자재. 공구·하천교차·단가근거·검증 시트 포함 |
| `scripts/` | 데이터 수집부터 웹사이트까지 재현 스크립트 |
| `site/` | GitHub Pages로 배포되는 정적 웹사이트(스크립트 07이 생성) |

## 사용 순서

PDF나 웹페이지로 전체 계획을 읽고 Markdown에서 수정한다. Excel에서 파란색 가정(지형별 단가, 연장 시나리오, 투자기간 등)을 바꿔 사업비와 재원조달을 검토한다. `gis/map.html`은 파일을 더블클릭하면 인터넷 없이 열린다. GeoJSON은 QGIS에서 열 수 있다. 참조선은 기존 선로를 따른 기준선이며 실제 노선이 아니다. 공구별 위치와 구조물 수량은 전문 조사와 승인 이후 확정한다.

## 다시 만들기

```bash
python -m venv .venv && .venv/bin/pip install -r scripts/requirements.txt
export PI_CACHE=/tmp/pi_cache
for s in 01_fetch_osm 02_build_alignments 03_packages_rivers_terrain 04_maps 05_build_model 06_build_pdf 07_build_site; do
  .venv/bin/python scripts/$s.py
done
```

`main` 브랜치에 올리면 GitHub Actions(`.github/workflows/pages.yml`)가 `site/`를 GitHub Pages로 배포한다. 버전 이력은 git 태그(`v0.1`, `v0.2`)로 관리한다.

## 적용 범위

민간 인프라, 자발적 유급 고용, 안전·환경·권리 보장을 다룬다. 토지보상비는 본 계산에서 제외하지만 무보상 수용을 가정하지 않는다. 강제동원·군용 자산 배치·정밀 시공좌표는 포함하지 않으며, OSM 수집에서도 군용 선로는 제외했다.

## 데이터 출처와 라이선스

- 참조선·공구·교차점·경계: © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/). 이 파생 데이터도 ODbL을 따른다.
- 하천: HydroRIVERS v1.0 (Lehner & Grill, 2013), 지형: Copernicus DEM GLO-90 (© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA), 배경: Natural Earth(퍼블릭 도메인).
- `gis/vendor/leaflet/`: Leaflet 1.9.4, BSD-2-Clause.
- 문서·스크립트 자체의 라이선스는 아직 정하지 않았다.
