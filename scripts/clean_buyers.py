"""2일차 buyers 시트 정제 — workbench/day2/rules/정제규칙.md 1~7칸을 코드로 옮긴 것.

실행: uv run python scripts/clean_buyers.py
입력(읽기만): data/checkpoints/d2_start.xlsx (buyers · fx_at_ref), data/checkpoints/fx_krw_daily.csv
출력: workbench/day2/outputs/d2_buyers_clean.csv · workbench/day2/outputs/dq_report.md
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC_XLSX = ROOT / "data/checkpoints/d2_start.xlsx"
SRC_FX = ROOT / "data/checkpoints/fx_krw_daily.csv"
OUT_DIR = ROOT / "workbench/day2/outputs"
OUT_CSV = OUT_DIR / "d2_buyers_clean.csv"
OUT_MD = OUT_DIR / "dq_report.md"

ASOF = pd.Timestamp("2026-08-31")
UNIT_MULT = 10        # 4칸: 잔액 > 신용한도 × 10 → 단위 의심(교육용 가정)
UNIT_DIV = 1_000      # 4칸: 단위 의심이면 ÷1,000

# 1칸: 통화 매핑(raw → clean)
MAP_CCY = {"USD": "USD", "usd": "USD", "US$": "USD",
           "EUR": "EUR", "euro": "EUR",
           "JPY": "JPY", "yen": "JPY",
           "CNY": "CNY", "RMB": "CNY"}
# fx_at_ref · fx_krw_daily의 통화 표기와 1통화당 나눗수(엔화는 100엔당 값)
FX_KEY = {"USD": ("USD", "usd_krw", 1), "EUR": ("EUR", "eur_krw", 1),
          "CNY": ("CNY", "cny_krw", 1), "JPY": ("JPY100", "jpy100_krw", 100)}

BUCKETS = ["ar_current", "ar_1_30", "ar_31_60", "ar_61_90", "ar_91p"]
FIN5 = ["current_assets", "current_liabilities", "total_liabilities", "equity", "revenue"]
FIN7 = FIN5[:4] + ["accounts_receivable", "revenue", "operating_income"]
RATIOS = ["current_ratio", "debt_to_equity", "dso_buyer", "op_margin"]

OUT_COLS = ["buyer_id", "payment_method", "ccy_clean", "amt_num", "ar_balance_usd",
            "pct_current", "pct_ar_31p", "pct_91plus", "max_dpd", "avg_days_late",
            "late_ratio", "dpd_trend", "dispute_ratio", "current_ratio", "debt_to_equity",
            "dso_buyer", "op_margin", "fin_missing", "neg_equity", "country_risk",
            "crc_unclassified", "unit_flag", "fx_chg_30d", "fx_chg_30d_lag30", "late_30d"]


# ---------- 2칸: 숫자 변환 ----------
def to_num(v):
    """공백 · 쉼표 · 통화 글자 제거, k = ×1,000. 변환 못 하면 예외(조용히 NaN 금지)."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    s = str(v).strip().replace(",", "")
    s = re.sub(r"(?i)(US\$|USD|EUR|CNY|JPY|RMB)", "", s).strip()
    m = re.fullmatch(r"(?i)([\d.]+)\s*k", s)
    if m:
        return float(m.group(1)) * 1_000
    return float(s)


def embedded_ccy(v):
    if isinstance(v, str):
        m = re.search(r"(?i)(US\$|USD|EUR|CNY|JPY|RMB)", v)
        if m:
            return MAP_CCY.get(m.group(1), MAP_CCY.get(m.group(1).upper(), m.group(1).upper()))
    return None


def rate_on_or_before(fx: pd.DataFrame, day: pd.Timestamp, col: str):
    sub = fx.loc[fx["date"] <= day, ["date", col]].dropna()
    row = sub.iloc[-1]
    return row["date"], row[col]


def cell_profile(s: pd.Series) -> dict:
    def kind(v):
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return "blank"
        return "text" if isinstance(v, str) else "num"
    k = s.map(kind).value_counts()
    return {"num": int(k.get("num", 0)), "text": int(k.get("text", 0)), "blank": int(k.get("blank", 0))}


def main():
    raw = pd.read_excel(SRC_XLSX, sheet_name="buyers", dtype=object, engine="openpyxl")
    fx_ref = pd.read_excel(SRC_XLSX, sheet_name="fx_at_ref", engine="openpyxl")
    fx_daily = pd.read_csv(SRC_FX, parse_dates=["date"], encoding="utf-8-sig").sort_values("date")
    raw.insert(0, "_row", raw.index + 2)  # 엑셀 행 번호
    assert len(raw) == 150 and raw["buyer_id"].is_unique, "buyers 시트가 150개사 · 고유 ID가 아님"

    df = pd.DataFrame({"buyer_id": raw["buyer_id"], "payment_method": raw["payment_method"]})
    log = []  # (칸, buyer_id, 행, 내용)

    # ---------- 1칸: 통화 ----------
    unknown = set(raw["currency"]) - set(MAP_CCY)
    assert not unknown, f"매핑표에 없는 통화 표기: {unknown}"
    df["ccy_clean"] = raw["currency"].map(MAP_CCY)
    for i, v in raw["ar_balance"].items():
        e = embedded_ccy(v)
        if e:
            ok = e == df.at[i, "ccy_clean"]
            log.append(("1", raw.at[i, "buyer_id"], raw.at[i, "_row"],
                        f"ar_balance 원문 `{v}`의 통화 글자 {e} — currency 열({df.at[i, 'ccy_clean']})과 {'일치' if ok else '**불일치**'}"))
            assert ok, "원문 통화 글자와 currency 열 불일치"

    # ---------- 2칸: 숫자 변환 ----------
    num = {c: raw[c].map(to_num) for c in ["ar_balance"] + BUCKETS}
    bucket_sum = sum(num[c] for c in BUCKETS)
    for i in raw.index:
        b, s = num["ar_balance"][i], bucket_sum[i]
        if abs(b - s) > 0.5:
            log.append(("2", raw.at[i, "buyer_id"], raw.at[i, "_row"],
                        f"ar_balance `{raw.at[i, 'ar_balance']}` → {b:,.2f} ≠ 구간 합 {s:,.2f} (값은 바꾸지 않음)"))

    # ---------- 7칸: 환율(기준일 값) ----------
    ref = fx_ref[pd.to_datetime(fx_ref["ref_date"]) == ASOF].set_index("ccy")
    krw_per_unit = {c: ref.at[k, "krw_close"] / d for c, (k, _, d) in FX_KEY.items()}
    to_usd = df["ccy_clean"].map(lambda c: krw_per_unit[c] / krw_per_unit["USD"])

    # ---------- 4칸: 단위 의심 ----------
    amt = num["ar_balance"].copy()
    usd_before = amt * to_usd
    df["unit_flag"] = (usd_before > raw["credit_limit_usd"].astype(float) * UNIT_MULT).astype(int)
    for i in df.index[df["unit_flag"] == 1]:
        log.append(("4", raw.at[i, "buyer_id"], raw.at[i, "_row"],
                    f"USD 환산 {usd_before[i]:,.0f} > 한도 {raw.at[i, 'credit_limit_usd']:,} × {UNIT_MULT} "
                    f"({usd_before[i] / raw.at[i, 'credit_limit_usd']:.1f}배) → {amt[i]:,.0f} ÷ {UNIT_DIV:,} = {amt[i] / UNIT_DIV:,.0f} (구간 합 {bucket_sum[i]:,.0f})"))
        amt[i] = amt[i] / UNIT_DIV
    df["amt_num"] = amt
    df["ar_balance_usd"] = (amt * to_usd).round(2)

    # ---------- 파생: 잔액 구성비 (분모 = 연령 구간 합) ----------
    with np.errstate(divide="ignore", invalid="ignore"):
        den = bucket_sum.replace(0, np.nan)
        df["pct_current"] = num["ar_current"] / den
        df["pct_ar_31p"] = (num["ar_31_60"] + num["ar_61_90"] + num["ar_91p"]) / den
        df["pct_91plus"] = num["ar_91p"] / den

    # ---------- 파생: 연체 행태 ----------
    df["max_dpd"] = raw["max_dpd"].astype(float)
    df["avg_days_late"] = pd.to_numeric(raw["avg_days_late_12m"])  # 빈칸 처리 미정(3칸 확인필요) → 그대로
    inv = pd.to_numeric(raw["invoices_12m"]).replace(0, np.nan)
    df["late_ratio"] = pd.to_numeric(raw["late_invoices_12m"]) / inv
    df["dispute_ratio"] = pd.to_numeric(raw["dispute_cnt_12m"]) / inv
    df["dpd_trend"] = pd.to_numeric(raw["avg_dpd_last3m"]) - pd.to_numeric(raw["avg_dpd_prev3m"])

    # ---------- 3 · 5칸: 재무 비율 · 결측 · 자본잠식 ----------
    f = {c: pd.to_numeric(raw[c]) for c in FIN7}
    df["fin_missing"] = raw[FIN5].isna().any(axis=1).astype(int)
    df["neg_equity"] = (f["equity"] <= 0).astype(int)  # NaN <= 0 은 False
    df["current_ratio"] = f["current_assets"] / f["current_liabilities"]
    df["debt_to_equity"] = (f["total_liabilities"] / f["equity"]).where(df["neg_equity"] == 0)
    df["dso_buyer"] = f["accounts_receivable"] / f["revenue"] * 365
    df["op_margin"] = f["operating_income"] / f["revenue"]
    ratio_before = {c: (int(df[c].isna().sum()), float(df[c].median())) for c in RATIOS}
    for c in RATIOS:
        fill_mask = df[c].isna()
        if c == "debt_to_equity":
            fill_mask &= df["neg_equity"] == 0  # 자본잠식 빈칸은 그대로
        df.loc[fill_mask, c] = ratio_before[c][1]

    # ---------- 6칸: 국가위험 ----------
    crc = raw["oecd_crc"]
    df["crc_unclassified"] = (crc.astype(str).str.strip() == "-").astype(int)
    df["country_risk"] = pd.to_numeric(crc.where(df["crc_unclassified"] == 0, 0))

    # ---------- 7칸: 환율 변화 ----------
    chg30 = {c: ref.at[k, "chg_30d"] for c, (k, _, _) in FX_KEY.items()}
    lag = {}
    for c, (_, col, _) in FX_KEY.items():
        d30, r30 = rate_on_or_before(fx_daily, ASOF - pd.Timedelta(days=30), col)
        d60, r60 = rate_on_or_before(fx_daily, ASOF - pd.Timedelta(days=60), col)
        d0, r0 = rate_on_or_before(fx_daily, ASOF, col)
        lag[c] = {"d30": d30, "r30": r30, "d60": d60, "r60": r60, "val": r30 / r60 - 1,
                  "chk30": r0 / r30 - 1}
    df["fx_chg_30d"] = df["ccy_clean"].map(chg30)
    df["fx_chg_30d_lag30"] = df["ccy_clean"].map(lambda c: round(lag[c]["val"], 4))

    df["late_30d"] = pd.to_numeric(raw["late_30d"]).astype(int)
    df = df[OUT_COLS]

    # ---------- 검증 ----------
    assert len(df) == 150 and df.columns[0] == "buyer_id" and df.columns[-1] == "late_30d"
    numeric_cols = OUT_COLS[3:]
    assert all(pd.api.types.is_numeric_dtype(df[c]) for c in numeric_cols), "숫자 열에 글자가 남음"
    assert (df["ar_balance_usd"] <= raw["credit_limit_usd"].astype(float) * UNIT_MULT).all()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding="utf-8")
    write_report(raw, df, num, bucket_sum, ratio_before, chg30, lag, krw_per_unit, log)
    print(f"저장: {OUT_CSV.relative_to(ROOT)} ({df.shape[0]}행 × {df.shape[1]}열)")
    print(f"저장: {OUT_MD.relative_to(ROOT)}")
    print("빈칸 남은 열:", {c: int(n) for c, n in df.isna().sum().items() if n})


def write_report(raw, df, num, bucket_sum, ratio_before, chg30, lag, krw, log):
    L = []
    w = L.append
    w("# 2일차 buyers 정제 전·후 비교 (DQ 보고서)\n")
    w("- 원본(읽기만): `data/checkpoints/d2_start.xlsx` · `buyers` / `fx_at_ref`, `data/checkpoints/fx_krw_daily.csv`")
    w("- 규칙: `workbench/day2/rules/정제규칙.md` 1~7칸 · 진단: `workbench/day2/outputs/profile.md`")
    w("- 코드: `scripts/clean_buyers.py` — 실행 `uv run python scripts/clean_buyers.py`")
    w(f"- 결과: `workbench/day2/outputs/d2_buyers_clean.csv` ({df.shape[0]}행 × {df.shape[1]}열, `buyer_id` 첫 열 · `late_30d` 마지막 열)")
    w(f"- 기준일: {ASOF.date()} · 행 번호는 엑셀 행 번호(B001 = 2행)\n")

    w("## 1. 전·후 요약\n")
    w("| 항목 | 정제 전(원천) | 정제 후 |")
    w("|---|---|---|")
    txt_amt = sum(cell_profile(raw[c])["text"] for c in ["ar_balance"] + BUCKETS)
    w(f"| 행 수 · 고유 buyer_id | {len(raw)} · {raw['buyer_id'].nunique()} | {len(df)} · {df['buyer_id'].nunique()} |")
    w(f"| 통화 표기 종류 | {raw['currency'].nunique()}종 | {df['ccy_clean'].nunique()}종 ({', '.join(f'{k} {v}' for k, v in df['ccy_clean'].value_counts().items())}) |")
    w(f"| 금액 열의 텍스트 셀 | {txt_amt} | 0 (`amt_num` · `ar_balance_usd` 숫자형) |")
    crc_txt = cell_profile(raw['oecd_crc'])['text']
    w(f"| `oecd_crc` 텍스트(`\"-\"`) | {crc_txt} | 0 (`country_risk` = 0 + `crc_unclassified` = 1: {int(df['crc_unclassified'].sum())}곳) |")
    w(f"| 단위 의심(USD 잔액 > 한도 × {UNIT_MULT}) | {int(df['unit_flag'].sum())}곳 | 0곳 (`unit_flag` = 1 유지, ÷{UNIT_DIV:,}) |")
    w(f"| 재무 비율 빈칸 | " + " · ".join(f"{c} {ratio_before[c][0]}" for c in RATIOS)
      + " | " + " · ".join(f"{c} {int(df[c].isna().sum())}" for c in RATIOS) + " |")
    w(f"| `fin_missing` = 1 | — | {int(df['fin_missing'].sum())}곳 |")
    w(f"| `neg_equity` = 1 | `equity` ≤ 0: {int((pd.to_numeric(raw['equity']) <= 0).sum())}곳 | {int(df['neg_equity'].sum())}곳 (`debt_to_equity` 빈칸) |")
    w(f"| 잔액 합계(USD 환산) | {(num['ar_balance'] * df['ccy_clean'].map(lambda c: krw[c] / krw['USD'])).sum():,.0f} | {df['ar_balance_usd'].sum():,.0f} |")
    w("")

    w("## 2. 칸별 처리 기록\n")
    w("| 칸 | buyer_id | 행 | 내용 |")
    w("|---|---|---|---|")
    for k, b, r, t in log:
        w(f"| {k} | {b} | {r} | {t} |")
    w("")

    w("## 3. 재무 비율 중위수 대체 (3칸)\n")
    w("중위수 = 대체 전 150행 중 값이 있는 행의 중위수. `debt_to_equity`는 자본잠식 행을 빈칸으로 둔 뒤 계산했고, 그 빈칸은 채우지 않았습니다.\n")
    w("| 열 | 계산식 | 대체 전 빈칸 | 중위수 | 채운 수 | 대체 후 빈칸 |")
    w("|---|---|---|---|---|---|")
    form = {"current_ratio": "유동자산 ÷ 유동부채", "debt_to_equity": "총부채 ÷ 자기자본 (자기자본 ≤ 0이면 빈칸)",
            "dso_buyer": "매출채권 ÷ 매출 × 365", "op_margin": "영업이익 ÷ 매출"}
    for c in RATIOS:
        nb, med = ratio_before[c]
        na = int(df[c].isna().sum())
        w(f"| {c} | {form[c]} | {nb} | {med:.4f} | {nb - na} | {na} |")
    w("")

    w("## 4. 환율 (7칸)\n")
    w("USD 환산 = 금액 × (원/해당 통화) ÷ (원/USD), 엔화는 100엔당 값이라 ÷100. `fx_chg_30d_lag30` = (기준일−30일 환율) ÷ (기준일−60일 환율) − 1, 값이 없는 날은 직전 관측일.\n")
    w("| 통화 | 기준일 원/1단위 | `fx_chg_30d`(fx_at_ref) | −30일 관측일 · 환율 | −60일 관측일 · 환율 | `fx_chg_30d_lag30` | 대조: CSV로 다시 계산한 chg_30d |")
    w("|---|---|---|---|---|---|---|")
    for c in FX_KEY:
        g = lag[c]
        w(f"| {c} | {krw[c]:.4f} | {chg30[c]:.4f} | {g['d30'].date()} · {g['r30']} | {g['d60'].date()} · {g['r60']} | {g['val']:.4f} | {g['chk30']:.4f} |")
    w("")

    w("## 5. 규칙에 없어 이번에 정한 파생 열 정의 (확인 부탁)\n")
    w("| 열 | 계산식 | 빈칸이 생기는 경우 |")
    w("|---|---|---|")
    w(f"| amt_num | `ar_balance` 숫자 변환(2칸) 후 단위 보정(4칸), 청구 통화 | 없음 |")
    w(f"| pct_current | `ar_current` ÷ 연령 구간 합 | 잔액 0인 바이어 {int(df['pct_current'].isna().sum())}곳 |")
    w(f"| pct_ar_31p | (`ar_31_60` + `ar_61_90` + `ar_91p`) ÷ 연령 구간 합 | 위와 같음 |")
    w(f"| pct_91plus | `ar_91p` ÷ 연령 구간 합 | 위와 같음 |")
    w(f"| avg_days_late | `avg_days_late_12m` 그대로 | 12개월 거래 0건 {int(df['avg_days_late'].isna().sum())}곳 |")
    w(f"| late_ratio | `late_invoices_12m` ÷ `invoices_12m` | 거래 0건 {int(df['late_ratio'].isna().sum())}곳 |")
    w(f"| dispute_ratio | `dispute_cnt_12m` ÷ `invoices_12m` | 거래 0건 {int(df['dispute_ratio'].isna().sum())}곳 |")
    w(f"| dpd_trend | `avg_dpd_last3m` − `avg_dpd_prev3m` (양수 = 악화) | 둘 중 하나라도 빈칸 {int(df['dpd_trend'].isna().sum())}곳 |")
    w("")
    w("- 분모를 `ar_balance`가 아니라 연령 구간 합으로 둔 이유: 구간 합은 150행 모두 숫자였고, `ar_balance`에는 어림값(B141)과 단위 오류(B072)가 있었습니다.\n")

    w("## 6. 남은 빈칸과 확인필요\n")
    w("| 열 | 빈칸 | 사유 | 상태 |")
    w("|---|---|---|---|")
    reason = {"debt_to_equity": "자본잠식(5칸 — 채우지 않음)",
              "pct_current": "잔액 0 (분모 0)", "pct_ar_31p": "잔액 0 (분모 0)", "pct_91plus": "잔액 0 (분모 0)",
              "avg_days_late": "12개월 거래 0건", "late_ratio": "12개월 거래 0건", "dispute_ratio": "12개월 거래 0건",
              "dpd_trend": "최근 · 직전 3개월 창 안 만기 건 없음"}
    for c, n in df.isna().sum().items():
        if n:
            st = "규칙대로" if c == "debt_to_equity" else "**확인필요** — 채우는 방식 미정"
            w(f"| {c} | {int(n)} | {reason.get(c, '확인필요')} | {st} |")
    w("")
    w("- B141 `'47.0k'`는 47,000으로 변환했고, 구간 합 47,030과 30 차이를 그대로 두었습니다(2칸) — 원장 대조 **확인필요**.")
    w("- B029 소수 금액 `60187.68`은 그대로 두었습니다(2칸) — 센트 단위 실제값 여부 **확인필요**.")
    w("- `late_30d`는 라벨이므로 특성 계산에 쓰지 않았습니다(원천 그대로 복사).")
    w("\n> 본 보고서는 정제 결과 기록이며, 정제 규칙과 무역금융 판단은 담당자가 결정합니다.")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
