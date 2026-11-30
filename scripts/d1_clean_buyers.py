"""1일차 EDA용 분석 표 만들기 (메모리에서만 정리 · 원본과 파일은 바꾸지 않음)

사용: 노트북에서 `from scripts.d1_clean_buyers import load_buyers` → `df = load_buyers()`
단독 확인: uv run python scripts/d1_clean_buyers.py
입력(읽기만): data/day1/d1_buyers_raw.xlsx (buyers 시트)
             workbench/day1/outputs/d1_code_table.csv (결제조건 원래 표기 → 표준 코드)
근거: workbench/day1/outputs/d1_quality_report.md (1일차 진단)

정리 규칙 (EDA 차트 3개에 필요한 열만 정리 — 금액·통화·날짜 정제는 2일차 범위)
R1 중복 제거: buyer_id 기준 첫 행 유지 (B047 완전 중복 · B094 · B114 이름 표기만 다름) → 150행
R2 연체일수 숫자화: max_dpd_days 의 '90일' · '381 days' → 앞쪽 숫자 추출.
   '-' · '확인중'(B058 · B066)은 0으로 채우지 않고 결측(NaN)으로 둔다 → dpd_known=False
R3 연체 바이어: is_overdue = max_dpd_days > 0. 연체일수 결측이면 판정하지 않음(NA)
   → 비율 계산의 분모에서 제외하고, 제외 건수를 함께 보고한다.
R4 결제방식 표준 코드: payment_terms_raw 를 '글자 그대로' 코드표와 대조(코드표가 앞뒤 공백까지 구분해 만든 표).
   코드표에 없는 표기가 나오면 멈춘다(assert) — 추측으로 채우지 않는다.
R5 국가: country(오타·약어·한글 혼재 29종) 대신 country_code(ISO alpha-3, 정상)를 기준키로 쓰고,
   국가명은 코드에서 다시 만든다(COUNTRY_NAME).
"""
import re
import sys

import pandas as pd

SRC = "data/day1/d1_buyers_raw.xlsx"
CODE_TABLE = "workbench/day1/outputs/d1_code_table.csv"

# R5: country_code → 표시용 국가명 (원천 표기 중 정상 철자를 대표값으로)
COUNTRY_NAME = {
    "ARE": "United Arab Emirates", "BRA": "Brazil", "CHN": "China", "DEU": "Germany",
    "EGY": "Egypt", "GBR": "United Kingdom", "IDN": "Indonesia", "IND": "India",
    "JPN": "Japan", "MEX": "Mexico", "MYS": "Malaysia", "NGA": "Nigeria",
    "NLD": "Netherlands", "POL": "Poland", "SAU": "Saudi Arabia", "THA": "Thailand",
    "TUR": "Türkiye", "TWN": "Taiwan", "USA": "United States", "VNM": "Vietnam",
}

# 표준 코드 표시 순서 (data_dictionary codes 시트 payment_method 순)
PAY_ORDER = ["TT_ADV", "TT_SPLIT_30_70", "LC_SIGHT", "LC_USANCE", "DP", "DA", "OA"]


def parse_dpd(v):
    """R2: 숫자는 그대로, 글자는 앞쪽 정수만 추출, 숫자가 없으면 NaN."""
    if isinstance(v, (int, float)):
        return float(v)
    m = re.match(r"^\s*(\d+)", str(v))
    return float(m.group(1)) if m else float("nan")


def load_buyers() -> pd.DataFrame:
    raw = pd.read_excel(SRC, sheet_name="buyers", dtype=object)

    # R1
    df = raw.drop_duplicates(subset="buyer_id", keep="first").reset_index(drop=True)
    assert len(df) == 150, f"중복 제거 후 150행이어야 함: {len(df)}"

    # R2 · R3
    df["max_dpd_days_raw"] = df["max_dpd_days"]
    df["max_dpd_days"] = df["max_dpd_days_raw"].map(parse_dpd)
    df["dpd_known"] = df["max_dpd_days"].notna()
    df["is_overdue"] = (df["max_dpd_days"] > 0).astype("boolean")
    df.loc[~df["dpd_known"], "is_overdue"] = pd.NA

    # R4
    ct = pd.read_csv(CODE_TABLE, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    mapping = dict(zip(ct["원래 표기"], ct["표준 코드"]))
    df["pay_code"] = df["payment_terms_raw"].map(mapping)
    miss = df.loc[df["pay_code"].isna(), "payment_terms_raw"].unique().tolist()
    assert not miss, f"코드표에 없는 결제조건 표기: {miss}"
    bad = set(df["pay_code"]) - set(PAY_ORDER)
    assert not bad, f"표준 코드 7종이 아닌 값: {bad}"

    # R5
    df["country_name"] = df["country_code"].map(COUNTRY_NAME)
    assert df["country_name"].notna().all(), "COUNTRY_NAME 에 없는 국가코드"

    keep = ["buyer_id", "buyer_name", "country_code", "country_name", "region",
            "payment_terms_raw", "pay_code", "max_dpd_days_raw", "max_dpd_days",
            "dpd_known", "is_overdue"]
    return df[keep]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = load_buyers()
    print(f"행 {len(d)} · 연체일수 결측 {(~d.dpd_known).sum()} "
          f"({d.loc[~d.dpd_known, 'buyer_id'].tolist()}) · 연체 바이어 {int(d.is_overdue.sum())}")
    print(d.loc[d.max_dpd_days_raw.map(lambda v: isinstance(v, str)),
                ["buyer_id", "max_dpd_days_raw", "max_dpd_days"]].to_string(index=False))
    print(d.pay_code.value_counts().reindex(PAY_ORDER).to_dict())
