"""2일차 마무리 피처 — 실습 A 정제 결과 + 미납·누적연체 + 뉴스 30일 집계를 buyer_id로 합친다.

실행: uv run python scripts/build_end_features.py
입력(읽기만)
  workbench/day2/outputs/d2_buyers_clean.csv   실습 A 결과(150행, buyer_id … fx_chg_30d_lag30, late_30d)
  workbench/day2/outputs/news_scored.jsonl     뉴스 점수(news_score_v1)
  data/checkpoints/d2_news.csv                 뉴스 원문(창 안 기사가 모두 채점됐는지 대조용)
  data/checkpoints/d2_start.xlsx               buyer_features_raw(ref_date = 2026-08-31 행만) · fx_at_ref
출력
  workbench/day2/outputs/d2_end_features.csv   150행 × 32열 (buyer_id 첫 열, late_30d 끝 열)

계산
  창          : (2026-08-01, 2026-08-31] — 기사 date 기준, 8/1 제외 · 8/31 포함
  news_cnt_30d        = 창 안 기사 수
  news_sent_0_10_30d  = 창 안 점수 평균,  news_sent_min_30d = 창 안 점수 최솟값
  news_risk_30d       = 10 − news_sent_0_10_30d
  뉴스 0건            → news_sent_0_10_30d = 5, news_sent_min_30d = 5(중립 대체), news_risk_30d = 5, no_news_flag = 1
  overdue_usd         = overdue_amount × (원/해당 통화) ÷ (원/USD)  — 기준일 2026-08-31 fx_at_ref, 엔화는 100엔당 값이라 ÷100
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "workbench/day2/outputs/d2_buyers_clean.csv"
SCORED = ROOT / "workbench/day2/outputs/news_scored.jsonl"
NEWS = ROOT / "data/checkpoints/d2_news.csv"
XLSX = ROOT / "data/checkpoints/d2_start.xlsx"
OUT = ROOT / "workbench/day2/outputs/d2_end_features.csv"

ASOF = pd.Timestamp("2026-08-31")
WIN_START = pd.Timestamp("2026-08-01")  # 열린 끝(제외)
NEUTRAL = 5
FX_KEY = {"USD": ("USD", 1), "EUR": ("EUR", 1), "CNY": ("CNY", 1), "JPY": ("JPY100", 100)}
NEWS_COLS = ["news_cnt_30d", "news_sent_0_10_30d", "news_sent_min_30d", "news_risk_30d", "no_news_flag"]


def main() -> None:
    clean = pd.read_csv(CLEAN, encoding="utf-8-sig")
    base_cols = [c for c in clean.columns if c != "late_30d"]
    assert base_cols[0] == "buyer_id" and base_cols[-1] == "fx_chg_30d_lag30", "실습 A 열 순서가 예상과 다름"

    # ---------- 뉴스 30일 창 ----------
    scored = pd.DataFrame([json.loads(l) for l in SCORED.read_text(encoding="utf-8").splitlines() if l.strip()])
    scored["date"] = pd.to_datetime(scored["date"])
    news = pd.read_csv(NEWS, encoding="utf-8-sig", parse_dates=["date"])

    in_win = lambda d: (d > WIN_START) & (d <= ASOF)
    win = scored[in_win(scored["date"])]
    src_win = news[in_win(news["date"])]
    unscored = set(src_win["news_id"]) - set(win["news_id"])
    assert not unscored, f"창 안 기사 중 점수가 없는 건: {sorted(unscored)}"

    n_sep = int((win["date"] > ASOF).sum())
    assert n_sep == 0, f"9월(기준일 이후) 기사가 창에 {n_sep}건 섞임"
    print(f"[검사] 창 ({WIN_START.date()}, {ASOF.date()}] 기사 {len(win)}건 · 9월 이후 기사 {n_sep}건 "
          f"(원문 전체의 9월 기사 {int((news['date'] > ASOF).sum())}건은 제외됨)")

    agg = (win.groupby("buyer_id")["news_sent_0_10"]
              .agg(news_cnt_30d="count", news_sent_0_10_30d="mean", news_sent_min_30d="min")
              .reset_index())

    # ---------- 미납 · 누적연체 (기준일 08-31) ----------
    feat = pd.read_excel(XLSX, sheet_name="buyer_features_raw", engine="openpyxl")
    feat = feat[pd.to_datetime(feat["ref_date"]) == ASOF]
    assert len(feat) == 150 and feat["buyer_id"].is_unique, "buyer_features_raw 08-31 행이 150개 고유가 아님"
    fx = pd.read_excel(XLSX, sheet_name="fx_at_ref", engine="openpyxl")
    fx = fx[pd.to_datetime(fx["ref_date"]) == ASOF].set_index("ccy")["krw_close"]
    krw_per_unit = {c: fx[k] / d for c, (k, d) in FX_KEY.items()}
    unknown = set(feat["overdue_ccy"]) - set(krw_per_unit)
    assert not unknown, f"환율이 없는 미납 통화: {unknown}"
    feat = feat.assign(overdue_usd=(feat["overdue_amount"]
                                    * feat["overdue_ccy"].map(krw_per_unit) / krw_per_unit["USD"]).round(2))
    print("[환율] 기준일 2026-08-31 USD 환산 계수:",
          {c: round(v / krw_per_unit["USD"], 6) for c, v in krw_per_unit.items()})

    # ---------- LEFT JOIN ----------
    out = (clean[base_cols]
           .merge(feat[["buyer_id", "overdue_usd", "cum_dpd_days"]], on="buyer_id", how="left", validate="1:1")
           .merge(agg, on="buyer_id", how="left", validate="1:1"))
    out["no_news_flag"] = out["news_cnt_30d"].isna().astype(int)
    out["news_cnt_30d"] = out["news_cnt_30d"].fillna(0).astype(int)
    out["news_sent_0_10_30d"] = out["news_sent_0_10_30d"].fillna(NEUTRAL).round(4)
    out["news_sent_min_30d"] = out["news_sent_min_30d"].fillna(NEUTRAL).astype(int)
    out["news_risk_30d"] = (10 - out["news_sent_0_10_30d"]).round(4)
    out = out.merge(clean[["buyer_id", "late_30d"]], on="buyer_id", how="left", validate="1:1")

    cols = base_cols + ["overdue_usd", "cum_dpd_days"] + NEWS_COLS + ["late_30d"]
    out = out[cols]

    # ---------- 검사 ----------
    assert len(out) == 150, f"행 수 {len(out)} ≠ 150"
    assert out["buyer_id"].is_unique, "buyer_id 중복"
    assert out.shape[1] == 32, f"열 수 {out.shape[1]} ≠ 32"
    assert out.columns[0] == "buyer_id" and out.columns[-1] == "late_30d"
    assert out[["overdue_usd", "cum_dpd_days", "late_30d"]].notna().all().all(), "JOIN 후 결측"
    assert out["news_cnt_30d"].sum() == len(win), "뉴스 건수 합이 창 기사 수와 다름"
    print(f"[검사] 행 {len(out)} · 열 {out.shape[1]} · buyer_id 중복 {out['buyer_id'].duplicated().sum()}건 — 통과")
    print(f"[뉴스] 뉴스 있는 바이어 {int((out.no_news_flag == 0).sum())}곳 · 없는 바이어 {int(out.no_news_flag.sum())}곳 "
          f"· 창 기사 합 {out['news_cnt_30d'].sum()}건")

    out.to_csv(OUT, index=False, encoding="utf-8-sig")
    print(f"저장: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
