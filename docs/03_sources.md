# 참고자료 및 출처

확인일: 2026-12-25. 기술 기준의 최신 적용 판본은 착공 전 재확인한다. 단가와 시설 현황은 언론·공공기관 2차 자료를 포함하므로 V01·V07에서 공식 자료로 다시 확인한다.

## 기준·방법

- **R1** 국가철도공단 철도건설기준 운영체계: https://www.kr.or.kr/sub/info.do?m=04130101
- **R2** 국가건설기준센터 철도시설 설치 및 유지관리 설계: https://www.kcsc.re.kr/standardCode/viewer/KDS%2047%2090%2010%3A2024-12-31
- **R3** FHWA Prefabricated Bridge Elements and Systems: https://www.fhwa.dot.gov/bridge/prefab/index.cfm
- **R6** ILO 대한민국 비준 협약 목록(C029 포함): https://normlex.ilo.org/dyn/nrmlx_en/f?p=NORMLEXPUB%3A11200%3A0%3A%3ANO%3A%3AP11200_COUNTRY_ID%3A103123

## 공간 데이터

| ID | 자료 | 용도 | 라이선스·표기 |
|---|---|---|---|
| R8 | OpenStreetMap (Overpass API, 2026-12-25 추출) | 철도·도로 참조선, 역, 하천명, 남북 경계 | © OpenStreetMap contributors, ODbL 1.0. 파생 자료(`gis/*.geojson`, `data/*.csv`)도 ODbL을 따른다. https://www.openstreetmap.org/copyright |
| R4 | HydroRIVERS v1.0 (Lehner & Grill, 2013) | 하천 교차 후보와 유역 규모 | 출처 표기 조건으로 무료 사용. https://www.hydrosheds.org/products/hydrorivers |
| R5 | HydroSHEDS Core Products | 유역 자료 후보 | https://www.hydrosheds.org/hydrosheds-core-downloads |
| R7 | Copernicus DEM GLO-90 (AWS Open Data) | 지형 구분 | © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA. https://registry.opendata.aws/copernicus-dem/ |
| R9 | Natural Earth 1:10m Admin 0 | 지도 배경 | 퍼블릭 도메인. https://www.naturalearthdata.com/ |

## 단가 벤치마크

km당 단가는 총사업비를 연장으로 나눈 명목값이다. 가격 기준년도와 보상비 포함 여부가 사업마다 다르다.

| 구분 | 사업 | 연장(km) | 총사업비(억 원) | 억 원/km | 출처 |
|---|---|---:|---:|---:|---|
| 도로 | 영월–삼척 | 70.3 | 56,167 | 799 | https://www.fnnews.com/news/202501231409020582 |
| 도로 | 제천–영월 | 29.9 | 17,165 | 574 | https://www.hankookilbo.com/News/Read/A2024120911030005462 |
| 도로 | 완도–강진 | 38.9 | 15,849 | 407 | https://www.newspim.com/news/view/20240822000963 |
| 도로 | 강진–광주 | 51.1 | 21,601 | 423 | https://www.fnnews.com/news/202612220813300246 |
| 도로 | 새만금–전주 | 55.1 | 27,424 | 498 | https://www.khan.co.kr/article/202511201338001 |
| 도로 | 포항–영덕 | 30.92 | 16,115 | 521 | https://www.koit.co.kr/news/articleView.html?idxno=203412 |
| 도로 | 서울–문산(민자) | 35.2 | 21,190 | 602(보상비 제외 약 294) | https://www.paju.go.kr/news/user/BD_newsView.do?q_ctgCd=1001&newsSeq=350 |
| 도로 | 문산–도라산(계획) | 10.75 | 5,683 | 529 | https://biz.newdaily.co.kr/site/data/html/2021/09/06/2021090600005.html |
| 도로 | 제3차 고속도로 건설계획 강원 노선(속초–고성 등) | – | – | 566–754 | https://www.kado.net/news/articleView.html?idxno=2091809 |
| 철도 | 서해선 홍성–서화성 | 90.01 | 41,217 | 458 | https://www.korea.kr/briefing/policyBriefingView.do?newsId=148703972 |
| 철도 | 중앙선 도담–영천 | 145.1 | 43,413 | 299 | https://www.korea.kr/news/policyNewsView.do?newsId=148937707 |
| 철도 | 원주–강릉 | 120.7 | 37,597 | 311 | https://www.hankookilbo.com/news/article/201711271567147071 |
| 철도 | 동해선 울산–포항 | 76.5 | 26,765 | 350 | http://m.ksmnews.co.kr/view.php?idx=363079 |
| 철도 | 경강선 여주–원주 | 22.2 | 10,935 | 493 | https://www.kyeongin.com/article/1673249 |
| 철도 | 대구–경북 광역철도 | 70.06 | 31,813 | 454 | https://www.hankyung.com/article/2026082647991 |
| 철도 | 동해북부선 강릉–제진(단선) | 110.9 | 35,463 | 320 | https://www.kr.or.kr/sub/info.do?m=05010301 |

## 남측 시설 현황(V01)

- 경의선 노선·영업거리: https://ko.wikipedia.org/wiki/경의선 , https://www.kr.or.kr/boardCnts/view.do?boardID=52&page=29&boardSeq=1115856
- 서울–문산 고속도로 개통: https://zdnet.co.kr/view/?no=20201106110947
- 문산–도라산 고속도로 예산 미집행: https://biz.heraldcorp.com/article/10533741
- 경의선 남북연결도로: https://www.archives.go.kr/next/newsearch/listSubjectDescription.do?id=010264&sitePage=
- 동해선 철도 제진–군사분계선: https://ko.wikipedia.org/wiki/동해선
- 동해북부선 강릉–제진 공정·예산: https://www.kado.net/news/articleView.html?idxno=2092371 , https://www.kwnews.co.kr/article/20261130501337
- 동해고속도로 속초–고성: https://www.kwnews.co.kr/article/202511160010283
- 국도 7호선: https://ko.wikipedia.org/wiki/국도_제7호선
- 동해선 남북연결도로: https://www.hankookilbo.com/news/article/200412010092596219
- 2018 착공식과 2024 연결도로 폭파: https://www.etnews.com/20181226000321 , https://www.khan.co.kr/article/202410151744001

## 북측 노선 연장 대조

참조선 검증에 쓴 공개 연장이다. 출처마다 1~5% 차이가 있다.

- 평부선 187.3 km, 평의선 225.1 km, 평라선 역표: https://en.wikipedia.org/wiki/Rail_transport_in_North_Korea , https://en.wikipedia.org/wiki/Pyongra_Line
- 강원선, 금강산청년선: https://en.wikipedia.org/wiki/Kangwon_Line , https://en.wikipedia.org/wiki/Kumgangsan_Chongnyon_Line
- 2018 남북 철도 공동조사: https://m.korea.kr/briefing/pressReleaseView.do?newsId=156306049

기존 대화의 수량·공기·단가는 검증된 공식 통계가 아니므로 보고서에서는 개념 가정으로만 취급한다.
