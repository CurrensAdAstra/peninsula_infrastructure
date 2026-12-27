"""기획 모델(models/planning_model.xlsx) v0.2 생성.

파란색 = 수정 가능한 가정, 회색 = GIS 산출값(스크립트 02·03), 검정 = 수식.
수식과 같은 계산을 파이썬으로도 수행해 data/model_summary.json 에 기록한다(문서 수치 출처).
"""
from __future__ import annotations

import json
import math

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from common import DATA, ROOT

HEAD_FILL = PatternFill("solid", fgColor="FF21445B")
HEAD_FONT = Font(name="Carlito", bold=True, color="FFFFFFFF", size=11)
BASE = Font(name="Carlito", size=11)
BLUE = Font(name="Carlito", size=11, color="FF1565B0")
GIS_F = Font(name="Carlito", size=11, color="FF5F6B76")
BOLD = Font(name="Carlito", size=11, bold=True)
WRAP = Alignment(wrap_text=True, vertical="top")

# ---------------------------------------------------------------- 가정(입력)
ASSUMPTIONS = [
    # key, label, value, unit, note
    ("road_flat", "도로 단가 – 평지", 400, "억 원/km", "벤치마크: 완도–강진 407, 강진–광주 423 (총사업비÷연장, 명목). 단가근거 시트"),
    ("road_hill", "도로 단가 – 구릉", 500, "억 원/km", "벤치마크: 새만금–전주 498, 포항–영덕 521"),
    ("road_mount", "도로 단가 – 산지", 700, "억 원/km", "벤치마크: 제천–영월 574 ~ 영월–삼척 799, 강원 계획노선 566–754"),
    ("rail_flat", "철도 단가 – 평지", 400, "억 원/km", "복선전철. 벤치마크: 울산–포항 350(2003 착공), 대구–경북 454(2026 예타)"),
    ("rail_hill", "철도 단가 – 구릉", 450, "억 원/km", "v0.1 단일 단가 유지. 서해선 458(교량·터널 65%)"),
    ("rail_mount", "철도 단가 – 산지", 550, "억 원/km", "여주–원주 493(공사 중) + 산악 터널 비중 가산. 가정"),
    ("comp_deduct", "벤치마크 보상비 차감률", 0.0, "%", "벤치마크에 보상비 포함 가능(서울–문산 51%, 문산–도라산 16%). 기본 0%=보수적"),
    ("other", "기타 통합 인프라", 25, "조 원", "전력·통신·가설·물류 일괄 가정(v0.1 유지)"),
    ("contingency", "예비비율", 0.2, "%", "가정; 설계 후 조정"),
    ("scenario", "연장 시나리오", 4, "1/2/3/4", "1=v0.1 계획 연장, 2=OSM 철도 참조선 연장, 3=계획 연장−남측 연장(v0.2~v0.3.4 기본), "
     "4=채택 선형 공구(선형공구 시트, v0.3.5부터 기본, v0.3.6부터 라선–두만강 국경과 국제연결(중국) 포함; 구간 시트의 적용 연장은 3과 같게 표시)"),
    ("period_w", "서부 투자기간", 5, "년", "정책 범위 3–5년의 상한; 확정 공기 아님"),
    ("period_e", "동부 투자기간", 7, "년", "정책 범위 5–7년의 상한; 확정 공기 아님"),
    ("tracks", "선로 수", 2, "개", "복선 가정"),
    ("rails", "선로당 레일 수", 2, "개", "산술 모형"),
    ("rail_kg", "레일 중량", 60, "kg/m", "가정; 실제 규격 검증 필요"),
    ("sleeper", "침목 간격", 0.6, "m", "가정; 실제 궤도 설계 필요"),
    ("eok", "억 원/조 원", 10000, "억/조", "단위 환산"),
    ("m_km", "m/km", 1000, "m/km", "단위 환산"),
    ("kg_t", "kg/톤", 1000, "kg/t", "단위 환산"),
    ("t_flat", "지형 기준: 평지 상한(기복)", 30, "m", "참조선 ±1 km, 1 km 구간 기복. 분석 기준(참고 표시; 변경 시 스크립트 03 재실행)"),
    ("t_mount", "지형 기준: 산지 하한(기복)", 100, "m", "위와 같음"),
    ("civ_earth", "공종 단가 – 토공(복선)", 105, "억 원/km",
     "KDI 공공투자관리센터 예타 세부지침 도로·철도부문(2021.5) 표 Ⅲ-65, 일반부, 2019년 가격, 노반만"),
    ("civ_bridge", "공종 단가 – 교량(복선)", 317, "억 원/km", "같은 지침 표 Ⅲ-72 직접기초(말뚝기초 425)"),
    ("civ_tunnel", "공종 단가 – 터널(복선)", 194, "억 원/km", "같은 지침 표 Ⅲ-76 NATM(10 km 이상 초장대터널 별도)"),
    ("civ_track", "공종 단가 – 궤도(복선)", 20.1, "억 원/km", "같은 지침 표 Ⅲ-83"),
    ("intl_rail_km", "국제연결(중국) – 철도 접속선", 0.66, "km", "신의주역(채택 선형 종점)–조중친선다리 북단 직선거리(OSM). 평지 철도 단가 적용"),
    ("intl_bridge_km", "국제연결(중국) – 국경 철도교", 0.95, "km", "조중친선다리 OSM 길이(북측 0.54 + 중국 측 0.41). 복선 철도교를 나란히 신설한다고 가정"),
    ("intl_bridge_share", "국경 철도교 북측 분담률", 0.5, "%", "가정(양측 절반씩). 협의 대상"),
    ("intl_bridge_unit", "국경 장대교 단가", 1464, "억 원/km", "벤치마크: 신압록강대교 3.026 km, 22억 위안(약 4,430억 원), 4차로 사장교, 2014 완공·2026-10-15 개통, 중국 부담. 철도교에 그대로 적용(가정)"),
    ("intl_road_km", "국제연결(중국) – 도로 접속선", 6.2, "km", "채택 선형(남신의주 부근)–신압록강대교 북단 직선거리(OSM). 평지 도로 단가 적용. 교량은 기존 시설 사용"),
]
REF = {k: f"'가정'!$B${i + 2}" for i, (k, *_) in enumerate(ASSUMPTIONS)}
VAL = {k: v for k, _, v, *_ in ASSUMPTIONS}

V01_ROAD, V01_RAIL = 400, 450  # v0.1 단일 단가(비교용)

ROAD_BENCH = [
    ("영월–삼척", 70.3, 56167, "예타 통과 2025.1", "산악; B/C 0.27 극단값", "https://www.fnnews.com/news/202501231409020582"),
    ("제천–영월", 29.9, 17165, "타당성재조사 2024.12", "산악; 2020 예타 대비 +56%", "https://www.hankookilbo.com/News/Read/A2024120911030005462"),
    ("완도–강진", 38.9, 15849, "예타 2024.8", "지형 미기재", "https://www.newspim.com/news/view/20240822000963"),
    ("강진–광주", 51.1, 21601, "개통 2026.12 (2017 착공)", "지형 미기재", "https://www.fnnews.com/news/202612220813300246"),
    ("새만금–전주", 55.1, 27424, "개통 2025.11 (2018 착공)", "지형 미기재", "https://www.khan.co.kr/article/202511201338001"),
    ("포항–영덕", 30.92, 16115, "개통 2025.11 (2016 착공)", "터널 14·교량 37개소(보도)", "https://www.koit.co.kr/news/articleView.html?idxno=203412"),
    ("서울–문산(민자)", 35.2, 21190, "개통 2020.11", "보상비 1조847억(51%) 포함; 제외 시 약 294억/km", "https://www.paju.go.kr/news/user/BD_newsView.do?q_ctgCd=1001&newsSeq=350"),
    ("문산–도라산(계획)", 10.75, 5683, "착공 확인 공식자료 없음(2020 설계 보완·순연)", "보상비 900억 포함(보도); 연장은 환경영향평가 사업규모", "https://biz.newdaily.co.kr/site/data/html/2021/09/06/2021090600005.html"),
]
RAIL_BENCH = [
    ("서해선 홍성–서화성(복선)", 90.01, 41217, "개통 2024.11 (2015 착공)", "교량 43 km + 터널 16 km(65%)", "https://www.korea.kr/briefing/policyBriefingView.do?newsId=148703972"),
    ("중앙선 도담–영천(복선)", 145.1, 43413, "개통 2024.12 (2015 착공)", "기존 단선 선형개량", "https://www.korea.kr/news/policyNewsView.do?newsId=148937707"),
    ("원주–강릉(복선)", 120.7, 37597, "개통 2017.12 (2012 착공)", "터널 63%", "https://www.hankookilbo.com/news/article/201711271567147071"),
    ("동해선 울산–포항(복선)", 76.5, 26765, "개통 2021.12 (2003~)", "200 km/h급", "http://m.ksmnews.co.kr/view.php?idx=363079"),
    ("경강선 여주–원주(복선)", 22.2, 10935, "공사 중(공정 35%)", "단선안 241억/km → 복선 변경", "https://www.kyeongin.com/article/1673249"),
    ("대구–경북 광역철도(복선)", 70.06, 31813, "예타 통과 2026.8", "180 km/h", "https://www.hankyung.com/article/2026082647991"),
    ("동해북부선 강릉–제진(단선)", 110.9, 35436, "공사 중(공정 23.4%, 2026.9), 사업기간 2021–2029", "단선전철; 국가철도공단 사업현황 총사업비", "https://www.kr.or.kr/sub/info.do?m=05010302"),
]


def header(ws, cols, widths):
    for j, (c, w) in enumerate(zip(cols, widths), start=1):
        cell = ws.cell(row=1, column=j, value=c)
        cell.fill, cell.font = HEAD_FILL, HEAD_FONT
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "A2"


def put(ws, r, c, v, font=BASE, fmt=None, align=None):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = font
    if fmt:
        cell.number_format = fmt
    if align:
        cell.alignment = align
    return cell


def main():
    seg = pd.read_csv(DATA / "segments.csv")
    pk = pd.read_csv(DATA / "package_register.csv")
    rx = pd.read_csv(DATA / "river_crossings.csv")
    wb = Workbook()

    # ---------------- 가정
    ws = wb.active
    ws.title = "가정"
    header(ws, ["입력 항목", "값", "단위", "근거 / 상태"], [30, 12, 10, 90])
    for i, (k, lab, v, unit, note) in enumerate(ASSUMPTIONS, start=2):
        put(ws, i, 1, lab)
        is_input = k not in ("eok", "m_km", "kg_t", "t_flat", "t_mount")
        put(ws, i, 2, v, BLUE if is_input else BASE, "0%" if unit == "%" else None)
        put(ws, i, 3, unit)
        put(ws, i, 4, note)

    # ---------------- 구간
    ws = wb.create_sheet("구간")
    cols = ["ID", "축", "구간", "v0.1 계획 연장(km)", "개념 공구 수", "직선거리(km)", "OSM 철도 참조선(km)",
            "남측 연장(km, 철도)", "OSM 도로 참조선(km)", "평지 비율", "구릉 비율", "산지 비율",
            "하천교차 대", "하천교차 중", "하천교차 소", "적용 연장(km)", "도로 단가(억/km)", "철도 단가(억/km)",
            "도로 사업비(조 원)", "철도 사업비(조 원)", "상태"]
    header(ws, cols, [9, 6, 13, 12, 9, 10, 12, 12, 12, 9, 9, 9, 9, 9, 9, 12, 12, 12, 12, 12, 28])
    n = len(seg)
    py_rows = []
    for i, s in enumerate(seg.itertuples(), start=2):
        put(ws, i, 1, s.seg_id)
        put(ws, i, 2, s.axis)
        put(ws, i, 3, s.segment)
        put(ws, i, 4, int(s.plan_km_v01), BLUE)
        put(ws, i, 5, int(s.packages), BLUE)
        shares = [getattr(s, f"rail_terrain_{c}_share") for c in ("평지", "구릉", "산지")]
        vals = [s.straight_km, s.rail_km, s.rail_south_km, s.road_km, *shares,
                int(s.rail_x_large), int(s.rail_x_medium), int(s.rail_x_small)]
        for j, v in enumerate(vals, start=6):
            put(ws, i, j, v, GIS_F, "0%" if 10 <= j <= 12 else ("0.0" if j <= 9 else None))
        a = REF
        put(ws, i, 16, f"=CHOOSE({a['scenario']},D{i},G{i},D{i}-H{i},D{i}-H{i})", fmt="#,##0.0")
        dd = f"(1-{a['comp_deduct']})"
        put(ws, i, 17, f"=(J{i}*{a['road_flat']}+K{i}*{a['road_hill']}+L{i}*{a['road_mount']})/(J{i}+K{i}+L{i})*{dd}", fmt="#,##0")
        put(ws, i, 18, f"=(J{i}*{a['rail_flat']}+K{i}*{a['rail_hill']}+L{i}*{a['rail_mount']})/(J{i}+K{i}+L{i})*{dd}", fmt="#,##0")
        put(ws, i, 19, f"=P{i}*Q{i}/{a['eok']}", fmt="#,##0.00")
        put(ws, i, 20, f"=P{i}*R{i}/{a['eok']}", fmt="#,##0.00")
        put(ws, i, 21, "참조선 기반 산출; 미측량")
        # 파이썬 동일 계산
        L = {1: s.plan_km_v01, 2: s.rail_km, 3: s.plan_km_v01 - s.rail_south_km, 4: s.plan_km_v01 - s.rail_south_km}
        tot = sum(shares)
        ru = (shares[0] * VAL["road_flat"] + shares[1] * VAL["road_hill"] + shares[2] * VAL["road_mount"]) / tot * (1 - VAL["comp_deduct"])
        lu = (shares[0] * VAL["rail_flat"] + shares[1] * VAL["rail_hill"] + shares[2] * VAL["rail_mount"]) / tot * (1 - VAL["comp_deduct"])
        py_rows.append(dict(seg_id=s.seg_id, axis=s.axis, segment=s.segment, L=L, road_unit=ru, rail_unit=lu,
                            plan=s.plan_km_v01, south=s.rail_south_km))
    t = n + 2
    put(ws, t, 3, "합계", BOLD)
    for j in (4, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20):
        c = get_column_letter(j)
        put(ws, t, j, f"=SUM({c}2:{c}{t - 1})", BOLD, "#,##0.0" if j in (6, 7, 8, 9, 16) else ("#,##0.00" if j >= 19 else None))
    put(ws, t, 17, f"=S{t}*{REF['eok']}/P{t}", BOLD, "#,##0")
    put(ws, t, 18, f"=T{t}*{REF['eok']}/P{t}", BOLD, "#,##0")
    put(ws, t, 21, "가중평균 단가; 중복 구간 처리는 시나리오에 따름")
    SEG_T = t

    # ---------------- 사업비
    ws = wb.create_sheet("사업비")
    header(ws, ["비용 항목", "금액(조 원)", "산정 기준 / 제외사항"], [30, 14, 80])
    a = REF
    # 시나리오 4: 선형공구 시트(채택 선형 K1·K3, 기본 반영 공구만)
    lot = pd.read_csv(DATA / "lot_register.csv").fillna("")
    LN = len(lot) + 1
    LQ = "'선형공구'!"
    inb = f'{LQ}$Y$2:$Y${LN},"예"'
    lot_sum = lambda col: f"SUMIF({inb},{LQ}${col}$2:${col}${LN})"
    lot_axis = lambda line, col: f'SUMIFS({LQ}${col}$2:${col}${LN},{LQ}$C$2:$C${LN},"{line}",{inb})'
    s4 = f"{a['scenario']}=4"
    INTL = (f"({a['intl_rail_km']}*{a['rail_flat']}+{a['intl_road_km']}*{a['road_flat']}"
            f"+{a['intl_bridge_km']}*{a['intl_bridge_share']}*{a['intl_bridge_unit']})/{a['eok']}")
    rows = [
        ("고속도로", f"=IF({s4},{lot_sum('AC')}/{a['eok']},'구간'!S{SEG_T})", "적용 연장 × 지형 가중 단가. 시나리오 4는 선형공구 시트 합계"),
        ("철도", f"=IF({s4},{lot_sum('AB')}/{a['eok']},'구간'!T{SEG_T})", "적용 연장 × 지형 가중 단가(복선전철). 시나리오 4는 선형공구 시트 합계"),
        ("기타 인프라", f"={a['other']}", "통합 전력·통신·가설·물류(일괄)"),
        ("국제연결(중국 단둥)", f"=IF({s4},{INTL},0)",
         "신의주역–압록강 국경: 철도 접속선 + 국경 철도교 북측 분담분 + 신압록강대교 도로 접속선(가정 시트). 국경역·통관 시설 제외. 시나리오 4에만 반영"),
        ("소계", "=SUM(B2:B5)", ""),
        ("예비비", f"=B6*{a['contingency']}", "소계 × 예비비율"),
        ("총계", "=B6+B7", "토지보상·발전소·차량·금융·국경역·통관·중국·러시아 측 구간·남측 국내사업 제외"),
        ("서부 총계(예비비 포함)",
         f"=IF({s4},{lot_axis('경의고속철도', 'AE')}/{a['eok']}+B5*(1+{a['contingency']}),(SUMIF('구간'!B2:B{SEG_T-1},\"서부\",'구간'!S2:S{SEG_T-1})+SUMIF('구간'!B2:B{SEG_T-1},\"서부\",'구간'!T2:T{SEG_T-1})"
         f"+{a['other']}*SUMIF('구간'!B2:B{SEG_T-1},\"서부\",'구간'!P2:P{SEG_T-1})/'구간'!P{SEG_T})*(1+{a['contingency']}))",
         "기타 인프라는 적용 연장 비율로 배분. 시나리오 4는 국제연결(중국) 포함"),
        ("동부 총계(예비비 포함)",
         f"=IF({s4},{lot_axis('동해선 축', 'AE')}/{a['eok']},(SUMIF('구간'!B2:B{SEG_T-1},\"동부\",'구간'!S2:S{SEG_T-1})+SUMIF('구간'!B2:B{SEG_T-1},\"동부\",'구간'!T2:T{SEG_T-1})"
         f"+{a['other']}*SUMIF('구간'!B2:B{SEG_T-1},\"동부\",'구간'!P2:P{SEG_T-1})/'구간'!P{SEG_T})*(1+{a['contingency']}))",
         "기타 인프라는 적용 연장 비율로 배분"),
        ("서부 연평균", f"=B9/{a['period_w']}", "서부 투자기간 균등 분할; 실제 집행 아님"),
        ("동부 연평균", f"=B10/{a['period_e']}", "동부 투자기간 균등 분할"),
        ("동시 착수 시 연간 최대", "=B11+B12", "서부·동부 병행 기간의 연간 합계"),
    ]
    for i, (lab, f, note) in enumerate(rows, start=2):
        put(ws, i, 1, lab, BOLD if lab in ("총계",) else BASE)
        put(ws, i, 2, f, BOLD if lab in ("총계",) else BASE, "#,##0.00")
        put(ws, i, 3, note)
    r0 = len(rows) + 3
    put(ws, r0, 1, "연장 시나리오별 총계(현재 단가 기준)", BOLD)
    sc = [("1. v0.1 계획 연장", f"D2:D{SEG_T-1}"), ("2. OSM 철도 참조선", f"G2:G{SEG_T-1}"),
          ("3. 계획 연장−남측(v0.3.4까지 기본)", f"D2:D{SEG_T-1}-'구간'!H2:H{SEG_T-1}")]
    for k, (lab, rng) in enumerate(sc, start=1):
        r = r0 + k
        put(ws, r, 1, lab)
        f = (f"=(SUMPRODUCT('구간'!{rng},'구간'!Q2:Q{SEG_T-1}+'구간'!R2:R{SEG_T-1})/{a['eok']}+{a['other']})"
             f"*(1+{a['contingency']})")
        put(ws, r, 2, f, fmt="#,##0.00")
        put(ws, r, 3, "도로+철도 지형 가중 단가 × 시나리오 연장 + 기타, 예비비 포함")
    put(ws, r0 + 4, 1, "4. 채택 선형 공구(기본)")
    put(ws, r0 + 4, 2, f"=(({lot_sum('AB')}+{lot_sum('AC')}+{lot_sum('AD')})/{a['eok']}+{INTL})*(1+{a['contingency']})", fmt="#,##0.00")
    put(ws, r0 + 4, 3, "선형공구 시트: 공구 연장 × 공구별 지형 가중 단가(도로+철도) + 기타 + 국제연결(중국), 예비비 포함. 라선–두만강 국경 2개 공구 포함(v0.3.6)")
    put(ws, r0 + 5, 1, "   그중 라선–두만강 국경(K3-31·32)")
    put(ws, r0 + 5, 2, f'=SUMIFS({LQ}$AE$2:$AE${LN},{LQ}$D$2:$D${LN},"라선–국경")/{a['eok']}', fmt="#,##0.00")
    put(ws, r0 + 5, 3, "도로+철도+기타 인프라 배분, 예비비 포함")
    put(ws, r0 + 6, 1, "   그중 국제연결(중국 단둥)")
    put(ws, r0 + 6, 2, f"={INTL}*(1+{a['contingency']})", fmt="#,##0.00")
    put(ws, r0 + 6, 3, "철도 접속선 + 국경 철도교 북측 분담분 + 도로 접속선, 예비비 포함")
    r = r0 + 8
    put(ws, r, 1, "v0.1 기준 재현(단일 단가)")
    put(ws, r, 2, f"=('구간'!D{SEG_T}*({V01_ROAD}+{V01_RAIL})/{a['eok']}+{a['other']})*(1+{a['contingency']})", fmt="#,##0.00")
    put(ws, r, 3, f"1,160 km × ({V01_ROAD}+{V01_RAIL})억/km + 기타 25조, 예비비 20% = 148.32 확인용")
    put(ws, r + 1, 1, "v0.1 대비 증감(현재 총계)")
    put(ws, r + 1, 2, f"=B8-B{r}", fmt="#,##0.00")

    # ---------------- 재원
    ws = wb.create_sheet("재원")
    header(ws, ["시나리오", "국내 조달률", "국내(조 원)", "해외(조 원)", "국내 연평균(조 원)"], [16, 12, 14, 14, 18])
    for i, (lab, d) in enumerate((("전액 국내", 1.0), ("해외 30%", 0.7), ("해외 70%", 0.3)), start=2):
        put(ws, i, 1, lab)
        put(ws, i, 2, d, BLUE, "0%")
        put(ws, i, 3, f"='사업비'!$B$8*B{i}", fmt="#,##0.00")
        put(ws, i, 4, f"='사업비'!$B$8-C{i}", fmt="#,##0.00")
        put(ws, i, 5, f"=C{i}/MAX({REF['period_w']},{REF['period_e']})", fmt="#,##0.00")
    put(ws, 6, 1, "연평균은 전체 기간(서부·동부 중 긴 기간) 균등 분할. 해외 비중은 약정이 아님.", align=WRAP)

    # ---------------- 철도자재
    ws = wb.create_sheet("철도자재")
    header(ws, ["항목", "산술 수량", "단위", "한계"], [16, 14, 10, 44])
    mat = [("노선 연장", f"=IF({REF['scenario']}=4,SUMIF('선형공구'!$Y$2:$Y${LN},\"예\",'선형공구'!$I$2:$I${LN}),'구간'!P{SEG_T})", "km", "적용 연장(시나리오)"),
           ("궤도 연장", f"=B2*{REF['tracks']}", "track-km", "복선 가정"),
           ("레일 중량", f"=B3*{REF['rails']}*{REF['rail_kg']}*{REF['m_km']}/{REF['kg_t']}", "톤", "교체·분기기·예비분 미반영"),
           ("침목", f"=ROUNDUP(B3*{REF['m_km']}/{REF['sleeper']},0)", "개", "전 구간 자갈도상 가정; 슬래브궤도 미반영")]
    for i, (lab, f, u, note) in enumerate(mat, start=2):
        put(ws, i, 1, lab)
        put(ws, i, 2, f, fmt="#,##0")
        put(ws, i, 3, u)
        put(ws, i, 4, note)

    # ---------------- 공구
    ws = wb.create_sheet("공구")
    pcols = [("package_id", "공구", 8), ("legacy_id", "v0.1 ID", 8), ("segment", "구간", 12),
             ("ch_start_km", "시점(km)", 9), ("ch_end_km", "종점(km)", 9), ("ref_length_km", "참조 연장(km)", 11),
             ("location", "위치", 9), ("terrain_class", "지형", 7), ("relief_median_m", "기복 중앙값(m)", 12),
             ("elev_mean_m", "평균 표고(m)", 11), ("x_large", "하천 대", 7), ("x_medium", "하천 중", 7),
             ("x_small", "하천 소", 7), ("major_rivers", "주요 하천", 26), ("priority", "우선순위", 14),
             ("v01_overlap", "V01 확인", 36), ("gate", "단계", 8)]
    header(ws, [c[1] for c in pcols], [c[2] for c in pcols])
    for i, r in enumerate(pk.itertuples(), start=2):
        for j, (k, *_ ) in enumerate(pcols, start=1):
            v = getattr(r, k)
            put(ws, i, j, None if pd.isna(v) else v, GIS_F if j in range(4, 14) else BASE)
    put(ws, len(pk) + 3, 1, "참조 철도선을 구간별 공구 수로 균등 등분한 개념 공구. 실제 공구 경계·물량 아님.")

    # ---------------- 하천교차
    ws = wb.create_sheet("하천교차")
    header(ws, ["구간", "참조선", "대(≥1,000 km²)", "중(100–1,000)", "소(10–100)", "합계"], [14, 10, 14, 14, 12, 10])
    rr = 2
    for s in seg.itertuples():
        for mode, lab in (("rail", "철도"), ("road", "도로")):
            q = rx[(rx.seg_id == s.seg_id) & (rx["mode"] == mode)]
            vals = [int((q.size_class == c).sum()) for c in ("대하천", "중하천", "소하천")]
            put(ws, rr, 1, s.segment)
            put(ws, rr, 2, lab)
            for j, v in enumerate(vals, start=3):
                put(ws, rr, j, v, GIS_F)
            put(ws, rr, 6, f"=SUM(C{rr}:E{rr})")
            rr += 1
    put(ws, rr, 1, "합계(철도)", BOLD)
    for j in (3, 4, 5, 6):
        c = get_column_letter(j)
        put(ws, rr, j, f'=SUMIF(B2:B{rr-1},"철도",{c}2:{c}{rr-1})', BOLD)
    put(ws, rr + 1, 1, "합계(도로)", BOLD)
    for j in (3, 4, 5, 6):
        c = get_column_letter(j)
        put(ws, rr + 1, j, f'=SUMIF(B2:B{rr-1},"도로",{c}2:{c}{rr-1})', BOLD)
    put(ws, rr + 3, 1, "HydroRIVERS v1.0(유역 10 km² 이상 하천)과 참조선의 교차 후보. 300 m 이내 중복 병합. "
                       "교량·암거 수량이 아니며, 유역 10 km² 미만 배수로·소규모 암거는 포함하지 않음.", align=WRAP)

    # ---------------- 노선대안(03b 산출)
    alt_rows = []
    alt_csv = DATA / "alignment_alternatives.csv"
    if alt_csv.exists():
        alt = pd.read_csv(alt_csv)
        ws = wb.create_sheet("노선대안")
        cols = ["축", "ID", "대안", "λ", "경유", "대표안", "북측 연장(km)", "평지 비율", "구릉 비율", "산지 비율",
                "터널 후보(km)", "교량 후보(km)", "토공(km)", "노반·궤도 공사비(조 원, 2019)",
                "지형 단가 철도 사업비(조 원, 예비비 포함)", "주행시간 최고 260(분)", "주행시간 최고 350(분)",
                "남측 기존선(km)", "종단 기준", "경로 결정"]
        header(ws, cols, [6, 9, 28, 6, 30, 7, 11, 8, 8, 8, 10, 10, 9, 16, 18, 12, 12, 11, 18, 9])
        A_ = REF
        for i, r in enumerate(alt.itertuples(index=False), start=2):
            vals = [r.axis, r.alt, r.name, None if pd.isna(r.lam) else r.lam, r.via, "예" if r.rep else "",
                    round(r.length_km, 1), round(r.terrain_평지, 3), round(r.terrain_구릉, 3), round(r.terrain_산지, 3),
                    r.tunnel_km, r.bridge_km]
            for j, v in enumerate(vals, start=1):
                put(ws, i, j, v, GIS_F if j >= 7 else BASE, "0.0%" if j in (8, 9, 10) else ("#,##0.0" if j >= 7 else None))
            put(ws, i, 13, f"=MAX(G{i}-K{i}-L{i},0)", fmt="#,##0.0")
            put(ws, i, 14, f"=(M{i}*{A_['civ_earth']}+L{i}*{A_['civ_bridge']}+K{i}*{A_['civ_tunnel']}"
                           f"+G{i}*{A_['civ_track']})/{A_['eok']}", fmt="#,##0.00")
            put(ws, i, 15, f"=G{i}*(H{i}*{A_['rail_flat']}+I{i}*{A_['rail_hill']}+J{i}*{A_['rail_mount']})"
                           f"*(1+{A_['contingency']})/{A_['eok']}", fmt="#,##0.00")
            put(ws, i, 16, round(r.run_min_260, 1), GIS_F, "#,##0.0")
            put(ws, i, 17, round(r.run_min_350, 1), GIS_F, "#,##0.0")
            put(ws, i, 18, None if pd.isna(r.south_km) else r.south_km, GIS_F, "#,##0.0")
            put(ws, i, 19, {"f": "혼용 12.5‰(화물 고려)", "h": "여객전용 35‰(10 km 평균 25‰)"}[r.base_grade])
            dec = "" if pd.isna(r.decision) else r.decision
            put(ws, i, 20, dec or None)
            # 파이썬 검산용(엑셀 수식과 동일)
            civ = ((max(r.length_km - r.tunnel_km - r.bridge_km, 0) * VAL["civ_earth"] + r.bridge_km * VAL["civ_bridge"]
                    + r.tunnel_km * VAL["civ_tunnel"] + r.length_km * VAL["civ_track"]) / VAL["eok"])
            alt_rows.append(dict(axis=r.axis, alt=r.alt, name=r.name, lam=None if pd.isna(r.lam) else r.lam,
                                 rep=bool(r.rep), decision=dec, length_km=round(r.length_km, 1), tunnel_km=r.tunnel_km,
                                 bridge_km=r.bridge_km, civil_tn=round(civ, 2),
                                 run_min_260=round(r.run_min_260, 1), run_min_350=round(r.run_min_350, 1),
                                 south_km=None if pd.isna(r.south_km) else r.south_km))
        n = len(alt) + 1
        put(ws, n + 2, 1, "회색 값은 scripts/03b_alignment_alternatives.py 산출(GIS). 공사비 수식은 가정 시트의 공종 단가를 참조. "
                          "노반·궤도 공사비는 전력·신호·통신·역사·용지비를 제외한 비교용 값. 터널·교량 후보는 DEM 90 m 종단 "
                          "선형계획에서 깎기 50 m·쌓기 12 m 초과 구간으로, 구조물 수량이 아님. "
                          "경로 결정(2026-12-26): 해주·함흥 미경유, 신안주 경유 — K1·K3 채택, K2(해주 경유)·K1A(평양–정주 직결) 제외. "
                          "v0.3.2: DEM 0 m(바다) 화소가 섞인 해안 칸을 막아 다시 계산(sea_km 1 km 이하).", align=WRAP)

    # ---------------- 선형공구(03c 산출): 채택 선형 K1·K3을 나눈 공구. 시나리오 4의 사업비 근거
    ws = wb.create_sheet("선형공구")
    cols = ["공구", "공구명", "노선", "구간", "시점", "종점", "시점(km)", "종점(km)", "연장(km)", "유형", "평지 비율", "구릉 비율", "산지 비율",
            "터널 후보(km)", "교량 후보(km)", "토공(km)", "터널 후보(곳)", "교량 후보(곳)", "하천 대", "하천 중", "하천 소",
            "주행(분)", "노반·궤도(억 원, 2019)", "노반·궤도 km당(억 원)", "기본 사업비 반영", "철도 단가(억/km)", "도로 단가(억/km)",
            "철도 사업비(억 원)", "도로 사업비(억 원)", "기타 인프라 배분(억 원)", "개략 사업비(억 원, 예비비 포함)"]
    header(ws, cols, [8, 12, 12, 13, 22, 22, 9, 9, 9, 13, 8, 8, 8, 10, 10, 9, 9, 9, 7, 7, 7, 8, 14, 12, 10, 10, 10, 12, 12, 12, 14])
    A_ = REF
    dd = f"(1-{A_['comp_deduct']})"
    for i, r in enumerate(lot.itertuples(index=False), start=2):
        vals = [r.lot_id, r.lot_name, r.line, r.leg, r.from_name, r.to_name, r.km_from, r.km_to, r.length_km, r.lot_type,
                r.terrain_flat, r.terrain_hill, r.terrain_mount, r.tunnel_km, r.bridge_km]
        for j, v in enumerate(vals, start=1):
            put(ws, i, j, v, GIS_F if j >= 7 else BASE, "0.0%" if j in (11, 12, 13) else ("#,##0.00" if j >= 7 and j != 10 else None))
        put(ws, i, 16, f"=MAX(I{i}-N{i}-O{i},0)", fmt="#,##0.00")
        for j, v in enumerate([r.n_tunnel, r.n_bridge, r.x_large, r.x_medium, r.x_small], start=17):
            put(ws, i, j, int(v), GIS_F)
        put(ws, i, 22, r.run_min, GIS_F, "#,##0.0")
        put(ws, i, 23, f"=P{i}*{A_['civ_earth']}+O{i}*{A_['civ_bridge']}+N{i}*{A_['civ_tunnel']}+I{i}*{A_['civ_track']}", fmt="#,##0")
        put(ws, i, 24, f"=W{i}/I{i}", fmt="#,##0")
        put(ws, i, 25, r.in_base_cost, BLUE)
        put(ws, i, 26, f"=(K{i}*{A_['rail_flat']}+L{i}*{A_['rail_hill']}+M{i}*{A_['rail_mount']})/(K{i}+L{i}+M{i})*{dd}", fmt="#,##0")
        put(ws, i, 27, f"=(K{i}*{A_['road_flat']}+L{i}*{A_['road_hill']}+M{i}*{A_['road_mount']})/(K{i}+L{i}+M{i})*{dd}", fmt="#,##0")
        put(ws, i, 28, f"=I{i}*Z{i}", fmt="#,##0")
        put(ws, i, 29, f"=I{i}*AA{i}", fmt="#,##0")
        put(ws, i, 30, f'=IF(Y{i}="예",{A_["other"]}*{A_["eok"]}*I{i}/SUMIF($Y$2:$Y${LN},"예",$I$2:$I${LN}),0)', fmt="#,##0")
        put(ws, i, 31, f"=(AB{i}+AC{i}+AD{i})*(1+{A_['contingency']})", fmt="#,##0")
    for k, (lab, crit) in enumerate((("합계(경의고속철도, 기본 반영)", "경의고속철도"), ("합계(동해선 축, 기본 반영)", "동해선 축")), start=1):
        rr = LN + k
        put(ws, rr, 1, lab, BOLD)
        for j in (9, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 28, 29, 30, 31):
            c = get_column_letter(j)
            put(ws, rr, j, f'=SUMIFS({c}2:{c}{LN},$C$2:$C${LN},"{crit}",$Y$2:$Y${LN},"예")', BOLD, "#,##0" if j >= 17 and j != 22 else "#,##0.0")
        put(ws, rr, 24, f"=W{rr}/I{rr}", BOLD, "#,##0")
    put(ws, LN + 4, 1, "채택 선형(경의고속철도 K1, 동해선 축 K3)을 경유역 사이에서 약 20 km씩 나눈 선별용 공구. 발주 구간이 아니다. "
                       "개략 사업비는 사업비 시트 시나리오 4의 근거다: 공구 연장 × 공구별 지형 가중 단가(철도·도로는 같은 회랑·같은 연장 가정) + "
                       "기타 인프라(연장 비율 배분), 예비비 포함. '기본 사업비 반영'을 예/아니오로 바꾸면 합계가 바뀐다. "
                       "노반·궤도는 KDI 공종 단가로 계산한 대안 비교용 값이며 개략 사업비와 다른 방법이다.", align=WRAP)

    # ---------------- 단가근거
    ws = wb.create_sheet("단가근거")
    header(ws, ["구분", "사업", "연장(km)", "총사업비(억 원)", "억 원/km", "시점", "비고", "출처"],
           [8, 26, 9, 14, 10, 26, 34, 60])
    r = 2
    for kind, bench in (("도로", ROAD_BENCH), ("철도", RAIL_BENCH)):
        for name, L, cost, when, note, url in bench:
            put(ws, r, 1, kind)
            put(ws, r, 2, name)
            put(ws, r, 3, L)
            put(ws, r, 4, cost, fmt="#,##0")
            put(ws, r, 5, f"=D{r}/C{r}", fmt="#,##0")
            put(ws, r, 6, when)
            put(ws, r, 7, note)
            put(ws, r, 8, url)
            r += 1
    put(ws, r + 1, 1, "km당 단가는 총사업비÷연장으로 계산한 명목값이며 가격 기준년도·보상비 포함 여부가 사업마다 다름. "
                      "웹 조사 2026-12-25(언론·공공기관 2차 출처 포함), 독립 검증 필요.", align=WRAP)
    r += 3
    put(ws, r, 1, "공종 단가(노선대안 비교용)", BOLD)
    for k, (name, url) in {"civ_earth": ("토공", ""), "civ_bridge": ("교량(직접기초)", ""), "civ_tunnel": ("터널(NATM)", ""),
                           "civ_track": ("궤도", "")}.items():
        r += 1
        put(ws, r, 1, "철도")
        put(ws, r, 2, f"복선 {name}")
        put(ws, r, 5, f"={REF[k]}", fmt="#,##0.0")
        put(ws, r, 6, "2019년 가격")
        put(ws, r, 7, "노반·궤도만; 용지·전력·신호·통신·역사 별도")
        put(ws, r, 8, "https://pimac.kdi.re.kr/study/study_view.jsp?pub_no=17190&pageNo=2&classcd=F7")

    # ---------------- 검증
    ws = wb.create_sheet("검증")
    header(ws, ["검증 항목", "상태(v0.3.28)", "자료 / 출처"], [26, 40, 70])
    checks = [
        ("V01 남측 중복 구간", "남측 연장 철도 110.0 km(OSM). 시설 현황 공식 자료 대조 완료(일부 미확인)", "03 문서 '남측 시설 현황(V01)' — 국토부·국가철도공단·코레일·통일부·국가기록원"),
        ("회랑 대안(G1 조건)", "축별 대안 비교 완료: 기존 철도·AH 도로·직선화(λ 4단계×경유 2)·경로안. "
         "경로 결정: 경의고속철도 해주 미경유·신안주 경유, 동해선 축 함흥 미경유(v0.3.3 재확정, 함흥 경유가 노반·궤도 0.16조 원 적음). 역은 경의 7곳, 동해선 7곳(함흥역·단천역 v0.3.12, 순안역 v0.3.17, 고원역 v0.3.27 추가. 노선 불변). 소요시간은 모든 역 정차·역당 2분 가정", "노선대안 시트, data/alignment_alternatives.csv"),
        ("노선·공구 경계", "참조선 기반 균등 등분(개념) 61개. 채택 선형 기준 선형 공구 51개(K1 18, K3 33)로 나눔(v0.3.4, 선별용. v0.3.17 노선 변경 반영). v0.3.5부터 기본 사업비는 선형 공구 합계, v0.3.6부터 라선–두만강 국경 2개 공구와 국제연결(중국) 포함",
         "gis/packages.geojson, 선형공구 시트, data/lot_register.csv; 측량 전"),
        ("하천 교차(A형·C형 후보)", "선별 완료, 수량 미산정", "HydroRIVERS v1.0 + OSM 하천명"),
        ("지형 구분", "선별 완료(DEM 90 m)", "Copernicus GLO-90; 신규 선형 미반영"),
        ("단가", "벤치마크 1차 수집 + KDI 공종 단가(노선대안 비교용)", "단가근거 시트; 기준년도·보상비 정리 필요"),
        ("장비·해상운송", "미산정", "공급사 실사 필요"),
        ("교량 후보 1,678(v0.1 이전)", "폐기", "하천 교차 후보 294(철도 참조선)로 대체, 수량 아님"),
        ("OpenStreetMap", "참고", "https://www.openstreetmap.org/copyright"),
        ("HydroRIVERS", "참고", "https://www.hydrosheds.org/products/hydrorivers"),
        ("Copernicus DEM GLO-90", "참고", "https://registry.opendata.aws/copernicus-dem/"),
    ]
    for i, row in enumerate(checks, start=2):
        for j, v in enumerate(row, start=1):
            put(ws, i, j, v)

    out = ROOT / "models" / "planning_model.xlsx"
    wb.save(out)

    # ---------------- 파이썬 동일 계산 → 요약 JSON
    lot_b = lot[lot.in_base_cost == "예"]

    def lot_units(g):
        tot = g.terrain_flat + g.terrain_hill + g.terrain_mount
        ded = 1 - VAL["comp_deduct"]
        road = (g.length_km * (g.terrain_flat * VAL["road_flat"] + g.terrain_hill * VAL["road_hill"] + g.terrain_mount * VAL["road_mount"]) / tot * ded).sum()
        rail = (g.length_km * (g.terrain_flat * VAL["rail_flat"] + g.terrain_hill * VAL["rail_hill"] + g.terrain_mount * VAL["rail_mount"]) / tot * ded).sum()
        return float(road) / VAL["eok"], float(rail) / VAL["eok"]

    intl_parts = dict(rail=VAL["intl_rail_km"] * VAL["rail_flat"], road=VAL["intl_road_km"] * VAL["road_flat"],
                      bridge=VAL["intl_bridge_km"] * VAL["intl_bridge_share"] * VAL["intl_bridge_unit"])
    INTL_V = sum(intl_parts.values()) / VAL["eok"]

    def totals(sc):
        if sc == 4:
            road, rail = lot_units(lot_b)
            sub = road + rail + VAL["other"] + INTL_V
            return dict(length_km=round(float(lot_b.length_km.sum()), 1), road=round(road, 2), rail=round(rail, 2),
                        other=VAL["other"], intl=round(INTL_V, 2), subtotal=round(sub, 2), contingency=round(sub * VAL["contingency"], 2),
                        total=round(sub * (1 + VAL["contingency"]), 2))
        road = sum(r["L"][sc] * r["road_unit"] for r in py_rows) / VAL["eok"]
        rail = sum(r["L"][sc] * r["rail_unit"] for r in py_rows) / VAL["eok"]
        sub = road + rail + VAL["other"]
        return dict(length_km=round(sum(r["L"][sc] for r in py_rows), 1), road=round(road, 2), rail=round(rail, 2),
                    other=VAL["other"], subtotal=round(sub, 2), contingency=round(sub * VAL["contingency"], 2),
                    total=round(sub * (1 + VAL["contingency"]), 2))
    sc = VAL["scenario"]
    by_axis = {}
    Ltot = sum(r["L"][sc] for r in py_rows)
    for ax_, per in (("서부", VAL["period_w"]), ("동부", VAL["period_e"])):
        if sc == 4:
            g = lot_b[lot_b.axis == ax_]
            road, rail = lot_units(g)
            tot = (road + rail + VAL["other"] * float(g.length_km.sum() / lot_b.length_km.sum()) + (INTL_V if ax_ == "서부" else 0)) * (1 + VAL["contingency"])
            by_axis[ax_] = dict(length_km=round(float(g.length_km.sum()), 1), total=round(tot, 2), period=per, annual=round(tot / per, 2))
            continue
        rs = [r for r in py_rows if r["axis"] == ax_]
        direct = sum(r["L"][sc] * (r["road_unit"] + r["rail_unit"]) for r in rs) / VAL["eok"]
        oth = VAL["other"] * sum(r["L"][sc] for r in rs) / Ltot
        tot = (direct + oth) * (1 + VAL["contingency"])
        by_axis[ax_] = dict(length_km=round(sum(r["L"][sc] for r in rs), 1), total=round(tot, 2),
                            period=per, annual=round(tot / per, 2))
    summary = dict(
        scenario=sc, scenarios={k: totals(k) for k in (1, 2, 3, 4)},
        border_ext=dict(length_km=round(float(lot[lot.leg == "라선–국경"].length_km.sum()), 1),
                        total=round(float(lot[lot.leg == "라선–국경"].base_total_eok.sum()) / VAL["eok"], 2)),
        intl=dict(rail_km=VAL["intl_rail_km"], road_km=VAL["intl_road_km"], bridge_km=VAL["intl_bridge_km"],
                  bridge_share=VAL["intl_bridge_share"], bridge_unit=VAL["intl_bridge_unit"],
                  rail_eok=round(intl_parts["rail"]), road_eok=round(intl_parts["road"]), bridge_eok=round(intl_parts["bridge"]),
                  subtotal_eok=round(INTL_V * VAL["eok"]), total=round(INTL_V * (1 + VAL["contingency"]), 2)),
        by_axis=by_axis,
        peak_annual=round(sum(v["annual"] for v in by_axis.values()), 2),
        v01_total=round((1160 * (V01_ROAD + V01_RAIL) / 10000 + 25) * 1.2, 2),
        segments=[dict(seg_id=r["seg_id"], segment=r["segment"], road_unit=round(r["road_unit"]),
                       rail_unit=round(r["rail_unit"]), applied_km=round(r["L"][sc], 1)) for r in py_rows],
        funding={lab: dict(domestic=round(totals(sc)["total"] * d, 2), foreign=round(totals(sc)["total"] * (1 - d), 2))
                 for lab, d in (("100%", 1.0), ("70%", 0.7), ("30%", 0.3))},
        alternatives=alt_rows,
        rail_material=dict(track_km=round(totals(sc)["length_km"] * 2, 1),
                           rail_t=round(totals(sc)["length_km"] * 2 * 2 * 60, 0),
                           sleepers=int(math.ceil(round(totals(sc)["length_km"] * 2 * 1000 / 0.6, 6)))),
    )
    (DATA / "model_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "alternatives"}, ensure_ascii=False, indent=1))


def recalc_with_libreoffice():
    """LibreOffice가 있으면 재계산해 캐시값을 저장(미리보기·뷰어에서 값이 보이도록)."""
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path
    exe = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    if not Path(exe).exists():
        print("LibreOffice 없음: 수식은 Excel에서 열 때 계산됨")
        return
    src = ROOT / "models" / "planning_model.xlsx"
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([exe, "--headless", "--calc", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
                        "--outdir", td, str(src)], check=True, capture_output=True)
        shutil.copy(Path(td) / src.name, src)
    print("recalculated with LibreOffice")


if __name__ == "__main__":
    main()
    recalc_with_libreoffice()
