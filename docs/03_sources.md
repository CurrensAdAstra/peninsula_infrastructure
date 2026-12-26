# 참고자료 및 출처

확인일: 2026-12-26(v0.3). 기술 기준의 최신 적용 판본은 착공 전 재확인한다. 남측 시설 현황은 v0.3에서 공식 자료와 대조했다. 단가 벤치마크는 언론·공공기관 2차 자료를 포함하므로 V07에서 다시 확인한다.

## 기준·방법

- **R1** 국가철도공단 철도건설기준 운영체계: https://www.kr.or.kr/sub/info.do?m=04130101
- **R2** 국가건설기준센터 철도시설 설치 및 유지관리 설계: https://www.kcsc.re.kr/standardCode/viewer/KDS%2047%2090%2010%3A2024-12-31
- **R3** FHWA Prefabricated Bridge Elements and Systems: https://www.fhwa.dot.gov/bridge/prefab/index.cfm
- **R6** ILO 대한민국 비준 협약 목록(C029 포함): https://normlex.ilo.org/dyn/nrmlx_en/f?p=NORMLEXPUB%3A11200%3A0%3A%3ANO%3A%3AP11200_COUNTRY_ID%3A103123
- **R10** 국토교통부고시 「철도의 건설기준에 관한 규정」(제2025-244호, 2025-05-16 시행): https://www.law.go.kr/행정규칙/철도의건설기준에관한규정 (본문 https://www.law.go.kr/LSW/admRulLsInfoR.do?admRulSeq=2100000259150). 국토교통부령 「철도건설규칙」(제1480호) 제4조가 세부 수치를 이 고시에 위임한다: https://www.law.go.kr/법령/철도건설규칙
- **R11** KDI 공공투자관리센터 「예비타당성조사 수행을 위한 세부지침 도로·철도부문 연구」(2021.5): https://pimac.kdi.re.kr/study/study_view.jsp?pub_no=17190&pageNo=2&classcd=F7
- **R14** 신압록강대교(국제연결 교량 단가 벤치마크): 총연장 3,026 m, 폭 33 m, 왕복 4차로 사장교, 약 22억 위안(약 4,430억 원, 중국 부담), 2014년 완공, 2026-10-15 개통. 경향신문 2026-10-15: https://www.khan.co.kr/article/202610151129001/ . 조중친선다리 길이 0.95 km와 접속 거리는 OpenStreetMap(way 288979790, 45763861, 485636800)에서 쟀다
- **R15** 터널: 「철도시설의 기술기준」(국토교통부고시 제2023-434호, 터널 방재) https://www.codil.or.kr/filebank/moct2014//202307/MOCT3092_0.PDF?nserialno=3092 . 복선 터널 내공단면적 사례: 경부 107 m², 호남 96.7 m², 중앙선 63.4~66 m²(한국철도기술연구원 2015, https://www.codil.or.kr/filebank/original/RK/OTKCRK160124/OTKCRK160124.pdf), 경강선 68.0 m²(https://www.codil.or.kr/filebank/original/RK/OTKCRK220201/OTKCRK220201.pdf)

### 선형 기준(R10, 대안 분석에 적용)

| 설계속도(km/h) | 최소 곡선반경, 자갈도상(m) | 콘크리트도상(m) |
|---:|---:|---:|
| 350 | 6,100 | 4,700 |
| 300 | 4,500 | 3,500 |
| 250 | 2,900 | 2,400 |
| 200 | 1,900 | 1,600 |
| 150 | 1,100 | 900 |

최대 기울기(제10조): 여객전용선 35‰(연속 10 km 평균 25‰ 이하, 35‰ 연속 6 km 이하), 여객화물혼용선 25‰. 새로 놓는 선로는 모두 여객전용이므로 35‰를 기본으로 쓴다(v0.3.18). 화물 운행을 고려한 12.5‰와 혼용선 25‰는 비교값으로 남겼다(v0.3.14~17은 12.5‰가 기본).

### 공종 단가(R11, 복선 일반부, 2019년 가격, 억 원/km)

| 공종 | 단가 | 비고 |
|---|---:|---|
| 토공(일반) | 105 | 표 Ⅲ-65. 연약지반 136 |
| 교량(직접기초) | 317 | 표 Ⅲ-72. 말뚝기초 425 |
| 터널(NATM) | 194 | 표 Ⅲ-76. 10 km 이상 초장대터널은 본선 169 + 경사갱 144 + 방재비 별도 |
| 궤도 | 20.1 | 표 Ⅲ-83 |

노반·궤도 공사비만이다. 용지비, 전력·신호·통신·전차선, 역사는 별도다. 참고로 국토교통부 정책 Q&A(2011년 가격)는 일반철도 복선전철을 일반부 362억 원/km(노반 211)로 제시한다: https://www.molit.go.kr/USR/policyTarget/dtl.jsp?idx=464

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
| 철도 | 동해북부선 강릉–제진(단선) | 110.9 | 35,436 | 320 | https://www.kr.or.kr/sub/info.do?m=05010302 |

## 남측 시설 현황(V01, 공식 자료 대조)

v0.3에서 아래 공식 자료를 직접 열어 대조했다(2026-12-26).

| 시설 | 확인 내용 | 공식 출처 |
|---|---|---|
| 경의선 서울–도라산 | 영업거리 56.0 km. 복선(DMC–문산 2009-07, 전 구간 2014-12). 전철화 문산–임진강 2020-03-28, 임진강–도라산 2021-11-27 | 코레일 https://info.korail.com/info/contents.do?key=1612 ; 국가철도공단 https://www.kr.or.kr/boardCnts/view.do?boardID=52&boardSeq=1115856 , https://www.kr.or.kr/boardCnts/view.do?boardID=52&boardSeq=1117411 |
| 서울–문산 고속도로 | 35.2 km, 왕복 4~6차로, 총투자비 2조 1,190억 원, 2020-11-07 개통 | 국토교통부 https://www.molit.go.kr/USR/NEWS/m_71/dtl.jsp?lcmspage=1&id=95084709 |
| 문산–도라산 고속도로 | 10.75 km, 시행 한국도로공사. 2019-12 "'20년 착공 예정" → 2020-06 "설계 보완 중으로 공정 순연". 이후 착공 공식 자료 없음 | 환경영향평가정보 https://www.eiass.go.kr/partcptn/choan/choanEiassView.do?EIA_CD=ME2020E001&EIA_SEQ=44241&TAB_GUBUN=1 ; 국토교통부 https://www.molit.go.kr/USR/NEWS/m_71/dtl.jsp?lcmspage=1&id=95083186 , https://www.molit.go.kr/USR/NEWS/m_71/dtl.jsp?lcmspage=1&id=95083971 |
| 경의선 남북연결도로 | 통일대교 북단–군사분계선 5.1 km, 4차선. 남측 2003-10-31 완료, 2004-12-01 이용 | 국가기록원 https://www.archives.go.kr/next/newsearch/listSubjectDescription.do?id=010264 ; 통일부 자료(공유마당) https://gongu.copyright.or.kr/gongu/wrt/wrt/view.do?wrtSn=12856164&menuNo=200019 |
| 동해북부선 강릉–제진 | 110.9 km 단선전철(2023 공단 보도 기준 111.7 km). 사업기간 2021–2029, 공정률 23.4%(2026-09), 총사업비 3조 5,436억 원. 예타 면제 2020-04-24, 기본계획 고시 2020-12-23 | 국가철도공단 https://www.kr.or.kr/sub/info.do?m=05010302 ; 국토교통부 https://www.molit.go.kr/USR/NEWS/m_71/dtl.jsp?lcmspage=1&id=95083820 |
| 동해선 제진–군사분계선 | 7 km 단선. 2002-09 착공, 2005-12 본공사 완료, 2007-05-17 시험운행 | 국가기록원 https://www.archives.go.kr/next/newsearch/listSubjectDescription.do?id=006434 ; 통일부 자료(공유마당) https://gongu.copyright.or.kr/gongu/wrt/wrt/view.do?wrtSn=12856233&menuNo=200019 |
| 속초–고성 고속도로 | 41.4 km, 총사업비 2조 3,431억 원. 제3차 고속도로 건설계획(2026–2030) 반영 확정(2026-12-16), 예타 전 | 국토교통부 https://www.molit.go.kr/USR/NEWS/m_71/dtl.jsp?lcmspage=1&id=95092744 |
| 동해선 남북연결도로 | 송현리–군사분계선 4.2 km, 2차선. 2004-10 연결, 2004-12-01 이용 | 통일부 북한정보포털 https://nkinfo.unikorea.go.kr/nkp/knwldg/view/relKnwldg.do?menuId=KNWLDG_DICARY&knwldgNo=456 (연구용역 결과물, 통일부 공식 견해와 다를 수 있음) |
| 연결역 | 도라산역–군사분계선 1.8 km(통일부 2002), 2018-12-26 착공식 특별열차 서울–도라산–판문 운행 | 국토교통부 https://www.molit.go.kr/USR/NEWS/m_71/dtl.jsp?lcmspage=1&id=95081742 |

공식 자료로 확인하지 못한 것(2차 자료만 있음):

- 문산–도라산 고속도로 예타 면제(2018)와 2023~24년 예산 미집행: https://biz.heraldcorp.com/article/10533741
- 동해북부선 "2029-12 개통" 목표와 2027년 예산 부족: https://www.kwnews.co.kr/article/20261130501337 , https://www.kwnews.co.kr/article/20260909501397
- 동해북부선 설계속도 250 km/h: 강원특별자치도 공약관리카드 https://state.gwd.go.kr/page/gwprovin/download/pledge/2024/03/4-90강릉~제진동해북부선철도건설.pdf
- 국도 7호선 고성 구간 4차로: 공식 보도자료 파일을 열지 못함
- 2024-10 북측 연결도로 폭파 보도: https://www.khan.co.kr/article/202410151744001

## 선형 대안 경로(v0.3)

- **경의고속철도 예상 경로:** 나무위키 '경의선' 문서의 고속화 항목. 사용자가 편집하는 위키의 예상 경로이며 정부 확정 노선이 아니다. 해주는 같은 항목에서 괄호로 표시된 선택 경유지다. 이 계획은 해주 경유안(2안)과 미경유안(1안)을 비교한 뒤 미경유로 정했다(v0.3.1). 위키 경로의 '안주'는 v0.3.2에서 신안주(신안주청년역, OSM 노드 3517397755)로 바꿨다. 근거로 인용된 보도는 동아일보 2018-04-30 「서울~신의주 고속철 신설 등 '한반도 통합철도망' 구상 단계」다. https://namu.wiki/w/%EA%B2%BD%EC%9D%98%EC%84%A0
- **아시안 하이웨이(AH1·AH6):** UNESCAP 「Intergovernmental Agreement on the Asian Highway Network」 부속서 I. AH6은 Busan – Gyeongju – Gangneung – Ganseong – Kosong – Wonsan (– Pyongyang) – Chongjin – Sonbong – Khasan이다. https://www.unescap.org/sites/default/d8files/AH%20Agreement%20with%20Amended%20Annex%20I-%202020_EN.pdf , Asian Highway Handbook https://www.unescap.org/sites/default/files/Full%20version.pdf
- **OSM 노선번호:** 도로 회랑은 OSM `ref` 태그에 AH1·AH6이 있는 도로를 우선해 찾았다(가중 0.85). 두만강 철교(조러 친선교, OSM way 42510186)는 궤간 `1435;1520`으로 표시되어 있다.

## 북측 노선 연장 대조

참조선 검증에 쓴 공개 연장이다. 출처마다 1~5% 차이가 있다.

- 평부선 187.3 km, 평의선 225.1 km, 평라선 역표: https://en.wikipedia.org/wiki/Rail_transport_in_North_Korea , https://en.wikipedia.org/wiki/Pyongra_Line
- 강원선, 금강산청년선: https://en.wikipedia.org/wiki/Kangwon_Line , https://en.wikipedia.org/wiki/Kumgangsan_Chongnyon_Line
- 2018 남북 철도 공동조사: https://m.korea.kr/briefing/pressReleaseView.do?newsId=156306049

기존 대화의 수량·공기·단가는 검증된 공식 통계가 아니므로 보고서에서는 개념 가정으로만 취급한다.
