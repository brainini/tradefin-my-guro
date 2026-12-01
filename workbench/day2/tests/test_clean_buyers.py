"""2일차 정제 결과 검증 — workbench/day2/outputs/d2_buyers_clean.csv

실행: uv run pytest workbench/day2/tests -q
(결과 CSV는 scripts/clean_buyers.py가 만든다. 먼저 uv run python scripts/clean_buyers.py)
"""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
CLEAN = ROOT / "workbench/day2/outputs/d2_buyers_clean.csv"


@pytest.fixture(scope="module")
def df():
    assert CLEAN.exists(), f"결과 파일 없음: {CLEAN} — scripts/clean_buyers.py를 먼저 실행"
    return pd.read_csv(CLEAN)


def test_row_count(df):
    assert len(df) == 150


def test_buyer_id_unique(df):
    assert df["buyer_id"].notna().all()
    assert df["buyer_id"].is_unique
    assert df.columns[0] == "buyer_id"


def test_currency_four_kinds(df):
    assert set(df["ccy_clean"]) == {"USD", "EUR", "JPY", "CNY"}
    assert df["ccy_clean"].notna().all()


@pytest.mark.parametrize("col", ["amt_num", "ar_balance_usd"])
def test_amount_non_negative(df, col):
    assert pd.api.types.is_numeric_dtype(df[col]), f"{col}에 글자가 남음"
    assert df[col].notna().all()
    assert (df[col] >= 0).all(), df.loc[df[col] < 0, ["buyer_id", col]].to_string()


def test_b072_unit_flag(df):
    row = df.loc[df["buyer_id"] == "B072"].iloc[0]
    assert row["unit_flag"] == 1
    assert row["amt_num"] == pytest.approx(8_320)  # 8,320,000 ÷ 1,000 = 구간 합 8,320
    # 단위 플래그는 B072 한 곳뿐(진단 profile.md 3-2)
    assert df.loc[df["unit_flag"] == 1, "buyer_id"].tolist() == ["B072"]
