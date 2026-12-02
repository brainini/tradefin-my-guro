"""실습 C-1 · 03 정제 — workbench/day3/outputs/lunch_rules.md 의 규칙 표 그대로.

입력: labs/day3/lab-c/hanbit_lunch_log.csv (UTF-8 BOM, 읽기만 함)
출력: workbench/day3/outputs/lunch_clean.csv (UTF-8 BOM, 원본과 같은 10개 열)
      workbench/day3/outputs/lunch_clean_log.md (규칙별 고친/뺀 줄 수)
실행: uv run python scripts/lunch_clean.py
"""

from __future__ import annotations

import math
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "labs/day3/lab-c/hanbit_lunch_log.csv"
OUT_DIR = ROOT / "workbench/day3/outputs"
OUT_CSV = OUT_DIR / "lunch_clean.csv"
OUT_LOG = OUT_DIR / "lunch_clean_log.md"

# R6 '수기 집계' 줄 — 수강생 결정(프롬프트): "뺀다"
HANDWRITTEN_DECISION = "뺀다"  # "뺀다" 또는 "×10 보정"

WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]
WEEKDAY_MAP = {
    **{k: i for i, k in enumerate(WEEKDAY_KO)},
    **{k + "요일": i for i, k in enumerate(WEEKDAY_KO)},
    **{k: i for i, k in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])},
}
WEATHER_MAP = {
    "맑음": "맑음", "맑": "맑음", "sunny": "맑음",
    "흐림": "흐림", "구름많음": "흐림", "cloudy": "흐림",
    "비": "비", "rain": "비", "우천": "비", "소나기": "비", "흐리고 비": "비",
    "눈": "눈", "snow": "눈",
    "": "모름",
}
MENU_MAP = {"돈까스": "돈가스", "카레라이스": "카레", "제육": "제육볶음",
            "치킨마요덮밥": "치킨마요", "김치 찌개": "김치찌개"}
EVENT_MAP = {"외부손님": "외부 손님 방문", "전사교육": "전사 교육"}
COLS = ["날짜", "요일", "날씨", "최고기온", "메인메뉴", "행사", "월급날", "출근예정", "식수", "비고"]


def round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def parse_date(s: str) -> date:
    s = s.strip()
    if m := re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s):
        return date(*map(int, m.groups()))
    if m := re.fullmatch(r"(\d{1,2})월\s*(\d{1,2})일", s):
        mo, d = map(int, m.groups())
        return date(2025 if mo >= 10 else 2026, mo, d)
    raise ValueError(f"날짜를 해석할 수 없음: {s!r}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    df = pd.read_csv(SRC, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    assert list(df.columns) == COLS
    n_start = len(df)
    log: list[tuple[int, str, str, int, int]] = []  # (순서, 번호, 내용, 고친/뺀 줄, 남은 줄)

    # 1. R1 날짜
    new_date = df["날짜"].map(lambda s: parse_date(s).isoformat())
    n = int((new_date != df["날짜"]).sum())
    df["날짜"] = new_date
    log.append((1, "R1", "날짜를 YYYY-MM-DD로 (고침)", n, len(df)))

    # 2. R2 요일 — 실제 요일과 달랐던 줄만 셈
    actual = df["날짜"].map(lambda s: WEEKDAY_KO[date.fromisoformat(s).weekday()])
    written = df["요일"].map(lambda s: WEEKDAY_KO[WEEKDAY_MAP[s]] if s in WEEKDAY_MAP else None)
    n = int((written != actual).sum())
    df["요일"] = actual
    log.append((2, "R2", "요일을 날짜에서 다시 계산 (실제와 달랐던 줄)", n, len(df)))

    # 3. R3 휴무
    mask = df["비고"].str.strip() == "휴무"
    df = df[~mask]
    log.append((3, "R3", "휴무 줄 뺌", int(mask.sum()), len(df)))

    # 4. R4 같은 날짜 — 재집계 줄, 없으면 나중 줄
    df = df.reset_index(drop=True)
    df["_pos"] = range(len(df))
    df["_re"] = df["비고"].str.contains("재집계").astype(int)
    keep = df.sort_values(["날짜", "_re", "_pos"]).groupby("날짜").tail(1).index
    n = len(df) - len(keep)
    df = df.loc[sorted(keep)].drop(columns=["_pos", "_re"])
    log.append((4, "R4", "같은 날짜 두 줄 중 하나 뺌", n, len(df)))

    # 5. R5 식수 빈칸
    mask = df["식수"].str.strip() == ""
    df = df[~mask]
    log.append((5, "R5", "식수 빈칸 줄 뺌", int(mask.sum()), len(df)))

    # 6. R10 출근예정 빈칸 — 같은 요일 바로 앞 기록 4개(출근예정 있음)의 median, 반올림
    df = df.sort_values("날짜", kind="stable").reset_index(drop=True)
    n = 0
    for i in df.index[df["출근예정"].str.strip() == ""]:
        prev = df.loc[:i - 1]
        prev = prev[(prev["요일"] == df.at[i, "요일"]) & (prev["출근예정"].str.strip() != "")]
        vals = prev["출근예정"].astype(float).tail(4)
        if len(vals) < 4:
            raise ValueError(f"{df.at[i, '날짜']}: 같은 요일 앞 기록이 4개 미만 — 확인 필요")
        df.at[i, "출근예정"] = str(round_half_up(vals.median()))
        n += 1
    log.append((6, "R10", "출근예정 빈칸 채움", n, len(df)))

    # 7. R6 불가능한 식수 · '수기 집계'
    att = df["출근예정"].astype(float)
    meal = df["식수"].astype(float)
    hand = df["비고"].str.strip() == "수기 집계"
    n_hand = int(hand.sum())
    if HANDWRITTEN_DECISION == "×10 보정":
        df.loc[hand, "식수"] = (meal[hand] * 10).astype(int).astype(str)
        meal = df["식수"].astype(float)
        drop = ~hand & ((meal > att) | (meal < att * 0.2))
    else:  # 뺀다
        drop = hand | (meal > att) | (meal < att * 0.2)
    n = int(drop.sum()) + (n_hand if HANDWRITTEN_DECISION == "×10 보정" else 0)
    df = df[~drop]
    log.append((7, "R6", f"불가능한 식수 뺌 ('수기 집계' {n_hand}줄: {HANDWRITTEN_DECISION})", n, len(df)))

    # 8. R7 날씨
    unknown = set(df["날씨"]) - set(WEATHER_MAP)
    if unknown:
        raise ValueError(f"규칙에 없는 날씨 표기: {unknown}")
    new = df["날씨"].map(WEATHER_MAP)
    n = int((new != df["날씨"]).sum())
    df["날씨"] = new
    log.append((8, "R7", "날씨 4가지(+모름)로 (고침)", n, len(df)))

    # 9. R8 최고기온
    new = df["최고기온"].str.replace("℃", "", regex=False).str.replace("°C", "", regex=False).str.replace(" ", "", regex=False)
    n = int((new != df["최고기온"]).sum())
    df["최고기온"] = new
    log.append((9, "R8", "최고기온 단위 · 공백 뗌 (고침)", n, len(df)))

    # 10. R9 이름 통일 — 메뉴와 행사 따로 세어 더함
    n_menu = int(df["메인메뉴"].isin(MENU_MAP).sum())
    n_event = int(df["행사"].isin(EVENT_MAP).sum())
    df["메인메뉴"] = df["메인메뉴"].replace(MENU_MAP)
    df["행사"] = df["행사"].replace(EVENT_MAP)
    log.append((10, "R9", f"이름 통일 (메뉴 {n_menu} + 행사 {n_event})", n_menu + n_event, len(df)))

    # 마무리
    df["월급날"] = (df["월급날"].str.strip() == "Y").astype(int)
    df["출근예정"] = df["출근예정"].astype(float).round().astype(int)
    df["식수"] = df["식수"].astype(float).round().astype(int)
    df = df.sort_values("날짜", kind="stable")[COLS]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    L = ["# 한빛식당 점심 기록 — 정제 기록\n",
         "> 규칙 표: `lunch_rules.md` · 코드: `scripts/lunch_clean.py` · 결과: `lunch_clean.csv`  ",
         "> 세는 법: 그 규칙을 적용할 때 남아 있는 줄에서 셈. R2는 실제 요일과 달랐던 줄만, R9는 메뉴와 행사를 따로 세어 더함.\n",
         f"처음 줄 수 **{n_start}** → 남은 줄 수 **{len(df)}**\n",
         "| 적용 순서 | 규칙 | 내용 | 고친(뺀) 줄 | 적용 뒤 남은 줄 |", "|---:|---|---|---:|---:|"]
    L += [f"| {o} | {r} | {t} | {c} | {left} |" for o, r, t, c, left in log]
    L.append(f"\n'수기 집계' 줄: 수강생 결정 **{HANDWRITTEN_DECISION}** — 이유: 확인 필요(프롬프트에 이유가 적혀 있지 않음).")
    OUT_LOG.write_text("\n".join(L) + "\n", encoding="utf-8")

    print(f"처음 {n_start}줄 → 남은 {len(df)}줄 · 날짜 {df['날짜'].min()} – {df['날짜'].max()}")
    for o, r, t, c, left in log:
        print(f"  {o:>2}. {r:<3} {t}: {c} (남은 {left})")
    print(f"→ {OUT_CSV.relative_to(ROOT)} · {OUT_LOG.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
