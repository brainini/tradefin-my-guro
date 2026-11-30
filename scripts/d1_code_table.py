"""1일차: 결제조건 원천 표기 → 표준 코드 7종 매핑표 생성

실행: uv run python scripts/d1_code_table.py
입력: data/day1/d1_buyers_raw.xlsx (buyers 시트 payment_terms_raw) — 읽기만 한다.
출력: workbench/day1/outputs/d1_code_table.csv (utf-8-sig, 엑셀 한글 호환)

원칙
- 원래 표기는 글자 그대로(앞뒤 공백·대소문자 포함) 고유값마다 1행.
- 판정은 TRIM·UPPER 한 값에 키워드 규칙을 위에서부터 차례로 적용(먼저 맞는 규칙 우선).
- 표준 코드 7종에 딱 맞지 않거나 결제 시점이 표기에 없으면 '검토 필요' — 추측하지 않는다.
- 근거 사전: data/data_dictionary.xlsx codes 시트 payment_method
  (OA 비고: "T/T 60days처럼 T/T + 일수 표기는 사후송금 = O/A").
"""
import csv
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

SRC = "data/day1/d1_buyers_raw.xlsx"
OUT = "workbench/day1/outputs/d1_code_table.csv"
REVIEW = "검토 필요"

# (정규식 on TRIM·UPPER 값, 코드, 근거, 확신) — 순서가 중요: 예외·복합 표기를 먼저 잡는다.
RULES = [
    # 1) 7종 어디에도 딱 맞지 않는 복합 조건
    (r"10%.*ADVANCE.*90%.*O/?A", REVIEW,
     "'10% T/T advance' + '90% O/A' 복합 조건 — 30/70 분할 코드와 비율이 달라 7종에 해당 없음", "낮음"),
    # 2) 분할 송금 30/70
    (r"30%.*T/?T.*ADVANCE.*70%", "TT_SPLIT_30_70",
     "'30% T/T advance' + '70% within 30 days after B/L' — 코드 정의 문구와 동일", "높음"),
    (r"^T/?T 30\s*[/:]\s*70$", "TT_SPLIT_30_70",
     "'T/T' + '30/70'(또는 '30:70') 비율 표기 — 잔금 시점은 미기재이나 분할 비율이 코드와 일치", "높음"),
    # 3) 선수금
    (r"100%.*T/?T.*BEFORE SHIPMENT", "TT_ADV", "'100%' + 'before shipment' — 선적 전 전액 송금", "높음"),
    (r"T/?T.*IN ADVANCE", "TT_ADV", "'T/T in advance' — 선수금 송금", "높음"),
    # 4) 신용장 (일람불 / 기한부)
    (r"신용장\s*일람불", "LC_SIGHT", "'신용장'(L/C) + '일람불'(at sight)", "높음"),
    (r"L/?C.*AT SIGHT|SIGHT L/?C", "LC_SIGHT", "'L/C'(LC) + 'at sight' — 일람불 신용장", "높음"),
    (r"USANCE.*L/?C|L/?C.*USANCE", "LC_USANCE", "'usance' + 'L/C' — 기한부 신용장", "높음"),
    (r"^L/?C \d+ DAYS$", "LC_USANCE",
     "'L/C' + 'N days' — 일수가 붙어 기한부로 보이나 'usance' 단어가 없음", "낮음"),
    # 5) 추심 (D/A · D/P)
    (r"DOCUMENTS AGAINST ACCEPTANCE", "DA", "'Documents against acceptance' — D/A 정식 명칭", "높음"),
    (r"^D/?A ?\d+", "DA", "'D/A'(DA) + 일수 — 인수인도조건", "높음"),
    (r"^D/?P( AT)? SIGHT$", "DP", "'D/P'(DP) + 'sight' — 지급인도조건", "높음"),
    (r"^D/?P$", "DP", "'D/P' — 지급인도조건(기한 표기 없음, D/P는 원칙상 지급 시 인도)", "높음"),
    # 6) 사후송금 (오픈어카운트)
    (r"OPEN ACC(OUN)?T", "OA", "'Open account'('open acct') — 사후송금", "높음"),
    (r"(^|\s)O/?A ?\d+|\d+ DAYS O/?A", "OA", "'O/A'(OA) + 일수 — 사후송금", "높음"),
    (r"^NET \d+", "OA", "'Net N'(송장 후 N일 지급) — 사후송금(사전 OA 비고: Net30 포함)", "높음"),
    (r"^T/?T \d+ ?DAYS AFTER B/L$", "OA",
     "'T/T' + 'N days after B/L' — 선적 후 송금 = 사후송금(사전 OA 비고)", "높음"),
    (r"^T/?T \d+ ?DAYS$", "OA",
     "'T/T' + 'N days' — 사전 OA 비고('T/T 60days' = O/A)로 사후송금", "높음"),
    # 7) 시점 없는 단독 T/T
    (r"^T/?T$", REVIEW,
     "'TT' 단독 — 송금 방식만 있고 선적 전/후 시점이 없음(선수금인지 사후송금인지 판단 불가)", "낮음"),
]


def classify(raw: str):
    key = re.sub(r"\s+", " ", raw.strip().upper())
    for pat, code, why, conf in RULES:
        if re.search(pat, key):
            return code, why, conf
    return REVIEW, "규칙에 맞는 키워드 없음", "낮음"


df = pd.read_excel(SRC, sheet_name="buyers", dtype=object)
raws = df["payment_terms_raw"].dropna().astype(str)
uniq = raws.drop_duplicates().tolist()  # 원래 표기 그대로 고유값

rows = [(r, *classify(r)) for r in uniq]
table = pd.DataFrame(rows, columns=["원래 표기", "표준 코드", "판단 근거(어느 단어로)", "확신(높음/낮음)"])
order = ["TT_ADV", "TT_SPLIT_30_70", "LC_SIGHT", "LC_USANCE", "DP", "DA", "OA", REVIEW]
table["_o"] = table["표준 코드"].map(order.index)
table["_k"] = table["원래 표기"].str.strip().str.upper()
table = table.sort_values(["_o", "_k", "원래 표기"]).drop(columns=["_o", "_k"])

# 사람 판단 덮어쓰기 (2026-11-30 담당자 결정) — 정렬 뒤에 적용해 행 순서는 바꾸지 않는다.
# 키 = 원래 표기(글자 그대로), 값 = (표준 코드, 판단 근거). 확신 열은 그대로 둔다.
HUMAN = " (사람 판단)"
OVERRIDES = {
    "10% T/T advance + 90% O/A 90 days": ("OA", "90%의 OA이기 때문에 OA로 판정"),
    "TT": ("TT_ADV", "TT라고 단순히 쓰여있는 표기는 TT_ADV로 하기로 함"),
    "tt": ("TT_ADV", "TT라고 단순히 쓰여있는 표기는 TT_ADV로 하기로 함('TT'와 동일)"),
}
for raw, (code, why) in OVERRIDES.items():
    hit = table["원래 표기"] == raw
    assert hit.sum() == 1, f"덮어쓸 표기를 찾지 못함: {raw!r}"
    table.loc[hit, ["표준 코드", "판단 근거(어느 단어로)"]] = [code, why + HUMAN]

# 앞뒤 공백이 보이도록 모든 칸을 따옴표로 감싼다
table.to_csv(OUT, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_ALL)

# ---- 확인 출력 ----
final = dict(zip(table["원래 표기"], table["표준 코드"]))  # 사람 판단 반영 후
cnt = raws.map(final).value_counts()
print(f"고유 표기 {len(uniq)}종 / 전체 {len(raws)}행 → {OUT}")
print("코드별 고유 표기 수:", table["표준 코드"].value_counts().to_dict())
print("코드별 행 수(153행 기준):", cnt.to_dict())

# 과정 기본 코드표(payment_terms_map)와 대조 — 다른 판정·미등재만 출력
ref = pd.read_excel("data/data_dictionary.xlsx", sheet_name="payment_terms_map", header=2, dtype=str)
refmap = dict(zip(ref.raw_upper.str.strip(), ref.payment_method))
print("\n[과정 코드표 대조]")
for r, code in final.items():
    k = r.strip().upper()
    if k not in refmap:
        print(f"  미등재: {r!r} → 내 판정 {code}")
    elif refmap[k] != code:
        print(f"  불일치: {r!r} → 내 판정 {code} / 과정 코드표 {refmap[k]}")
