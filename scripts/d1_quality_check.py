"""1일차: 바이어 원천 데이터 품질 진단 (읽기 전용 · 정제하지 않음)

실행: uv run python scripts/d1_quality_check.py
입력: data/day1/d1_buyers_raw.xlsx (buyers 시트) — 원본은 읽기만 한다.
출력: 화면 출력만. 보고서는 workbench/day1/outputs/d1_quality_report.md 에 사람이 정리.
엑셀 행 번호(row) = DataFrame index + 2 (1행은 머리글).
"""
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 80)

SRC = "data/day1/d1_buyers_raw.xlsx"
df = pd.read_excel(SRC, sheet_name="buyers", dtype=object)
df.insert(0, "row", range(2, len(df) + 2))
cols = df.columns[1:]


def section(t):
    print(f"\n===== {t} =====")


# 1) 열별 프로파일: 셀 유형 · 결측 · 고유값 · 앞뒤 공백
section("열별 프로파일")
for c in cols:
    s = df[c]
    kinds = s.dropna().map(lambda v: type(v).__name__).value_counts().to_dict()
    strs = s[s.map(lambda v: isinstance(v, str))]
    ws = (strs != strs.str.strip()).sum()
    print(f"{c:24s} 결측={s.isna().sum():3d} 고유={s.nunique():3d} 유형={kinds} 앞뒤공백={ws}")

# 2) 중복
section("buyer_id 중복")
dup = df[df.buyer_id.duplicated(keep=False)]
print(dup[["row", "buyer_id", "buyer_name"]].to_string(index=False))
full = df.drop(columns="row").duplicated(keep=False)
print("완전 중복 행:", df.loc[full, "row"].tolist())
rest = df.drop(columns=["row", "buyer_name"]).duplicated(keep=False)
print("buyer_name만 다른 행:", df.loc[rest & ~full, "row"].tolist())

# 3) 숫자여야 하는데 글자로 들어간 셀
section("숫자 열의 글자 셀")
numcols = ["ar_balance", "max_dpd_days", "overdue_amount", "pay_score", "oecd_crc",
           "revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025",
           "dso_fy2025", "op_margin_fy2025"]
for c in numcols:
    t = df[df[c].map(lambda v: isinstance(v, str))]
    if len(t):
        print(c, len(t), t[c].value_counts().to_dict() if c == "oecd_crc"
              else list(zip(t.row, t.buyer_id, t[c])))

# 4) 날짜 형식
section("since_date 형식")
PATS = [(r"^\d{4}-\d{2}-\d{2}$", "YYYY-MM-DD"), (r"^\d{4}\.\d{1,2}\.\d{1,2}$", "YYYY.M.D"),
        (r"^\d{2}/\d{2}/\d{4}$", "DD/MM/YYYY"), (r"^[A-Z][a-z]{2} \d{1,2} \d{4}$", "Mon D YYYY")]


def fmt(v):
    if not isinstance(v, str):
        return f"엑셀날짜({type(v).__name__})"
    return next((n for p, n in PATS if re.match(p, v.strip())), "기타")


f = df.since_date.map(fmt)
for k, n in f.value_counts().items():
    print(k, n, df.since_date[f == k].head(3).tolist())
dm = df.since_date[f == "DD/MM/YYYY"].str.split("/", expand=True).astype(int)
print("DD/MM: 앞자리>12 =", (dm[0] > 12).sum(), "· 뒷자리>12 =", (dm[1] > 12).sum(),
      "· 둘 다 ≤12(일/월 모호) =", ((dm[0] <= 12) & (dm[1] <= 12)).sum())
dt = pd.to_datetime(df.since_date, format="mixed", dayfirst=True, errors="coerce")
print("범위:", dt.min().date(), "~", dt.max().date(), "· 해석 실패:", dt.isna().sum(),
      "· 기준일(2026-09-30) 이후:", (dt > "2026-09-30").sum())

# 5) 범주 열 표기
section("범주 열 값 분포")
for c in ["country", "ar_currency", "buyer_type", "segment", "industry", "ksure_insured"]:
    print(c, df[c].fillna("<결측>").value_counts().to_dict())
pt = df.payment_terms_raw
print("payment_terms_raw 고유(원문) =", pt.nunique(),
      "· TRIM·UPPER 후 =", pt.str.strip().str.upper().nunique())
ptmap = pd.read_excel("data/data_dictionary.xlsx", sheet_name="payment_terms_map", header=2, dtype=str)
up = pt.str.strip().str.upper()
miss = ~up.isin(set(ptmap.raw_upper.str.strip()))
print("코드표 미등재:", up[miss].nunique(), "종 ·", miss.sum(), "행 →", sorted(up[miss].unique()))

# 6) 열 간 정합성
section("열 간 정합성")
num = lambda s: pd.to_numeric(s, errors="coerce")
a, o, d = num(df.ar_balance), num(df.overdue_amount), num(df.max_dpd_days)
print("국가명→코드 다대일:", df.groupby("country_code")["country"].unique().map(list).to_dict())
print("국가별 통화:", pd.crosstab(df.country_code, df.ar_currency).to_string(), sep="\n")
print("overdue > ar:", (o > a).sum(), "· dpd>0 & overdue=0:", ((d > 0) & (o == 0)).sum(),
      "· dpd=0 & overdue>0:", ((d == 0) & (o > 0)).sum())
print("industry 결측 행:", df.loc[df.industry.isna(), ["row", "buyer_id", "segment"]].values.tolist())
fin = ["revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025", "dso_fy2025", "op_margin_fy2025"]
nr = df.fin_summary_text.str.contains("not received")
print("재무제표 미수령 문구:", nr.sum(), "· 재무 5열 모두 결측:", df[fin].isna().all(axis=1).sum(),
      "· 'not disclosed' 문구:", df.fin_summary_text.str.contains("not disclosed").sum())
print("D/E 음수:", df.loc[num(df.debt_to_equity_fy2025) < 0, ["row", "buyer_id"]].values.tolist())
print("pay_score < 50:", df.loc[num(df.pay_score) < 50, ["row", "buyer_id", "pay_score", "max_dpd_days"]].values.tolist())
print("소수점 금액:", df.loc[df.ar_balance.map(lambda v: isinstance(v, float) and v == v), ["row", "buyer_id", "ar_balance", "overdue_amount"]].values.tolist())

# 7) 관측 범위 (데이터 사전 '허용값·범위' 근거) — 숫자 셀만, 텍스트 셀은 제외
section("관측 범위(숫자 셀만)")
for c in ["ar_balance", "overdue_amount", "max_dpd_days", "pay_score", "revenue_usd_fy2025",
          "current_ratio_fy2025", "debt_to_equity_fy2025", "dso_fy2025", "op_margin_fy2025"]:
    v = df[c][df[c].map(lambda x: isinstance(x, (int, float)) and x == x)].astype(float)
    print(f"{c:24s} n={len(v):3d} min={v.min():,.4f} max={v.max():,.4f}")
oc = df.oecd_crc[df.oecd_crc.map(lambda x: isinstance(x, int))]
print("oecd_crc 숫자 범위:", oc.min(), "~", oc.max())
cr = num(df.current_ratio_fy2025)
print("유동비율 < 1:", (cr < 1).sum(), "· 영업이익률 < 0:", (num(df.op_margin_fy2025) < 0).sum(),
      "· D/E > 2:", (num(df.debt_to_equity_fy2025) > 2).sum(), "· DSO > 90:", (num(df.dso_fy2025) > 90).sum())
