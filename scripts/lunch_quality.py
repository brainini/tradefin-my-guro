"""실습 C-1 · 02 데이터 진단 — 한빛식당 점심 기록 품질 진단.

원본 labs/day3/lab-c/hanbit_lunch_log.csv 는 읽기만 하고,
진단 결과를 workbench/day3/outputs/lunch_quality.md 에 쓴다.
실행: uv run python scripts/lunch_quality.py
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "labs/day3/lab-c/hanbit_lunch_log.csv"
OUT = ROOT / "workbench/day3/outputs/lunch_quality.md"

WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]
WEEKDAY_MAP = {
    **{k: i for i, k in enumerate(WEEKDAY_KO)},
    **{k + "요일": i for i, k in enumerate(WEEKDAY_KO)},
    **{k: i for i, k in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])},
}
STD_WEATHER = {"맑음", "흐림", "비", "눈"}
MENU_VARIANTS = ["돈까스", "카레라이스", "제육", "치킨마요덮밥", "김치 찌개"]
EVENT_VARIANTS = ["외부손님", "전사교육"]


def parse_date(s: str) -> tuple[date | None, str]:
    """진단용 날짜 해석. (날짜, 형식 이름)을 돌려준다."""
    s = s.strip()
    if m := re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s):
        return date(*map(int, m.groups())), "YYYY-MM-DD"
    if m := re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", s):
        return date(*map(int, m.groups())), "YYYY/MM/DD"
    if m := re.fullmatch(r"(\d{4})\.(\d{1,2})\.(\d{1,2})", s):
        return date(*map(int, m.groups())), "YYYY.M.D"
    if m := re.fullmatch(r"(\d{1,2})월\s*(\d{1,2})일", s):
        mo, d = map(int, m.groups())
        return date(2025 if mo >= 10 else 2026, mo, d), "M월 D일(연도 없음)"
    return None, "해석 불가"


def to_num(s: str) -> float | None:
    try:
        return float(s)
    except ValueError:
        return None


def ex(df: pd.DataFrame, col: str, n: int = 2) -> str:
    """예시 n개 — 원본 글자 그대로 + 원본 줄 번호."""
    items = [f"`{v}` (줄 {ln})" if v != "" else f"(빈칸) (줄 {ln})"
             for v, ln in zip(df[col].head(n), df["줄"].head(n))]
    return " · ".join(items) if items else "-"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    raw = pd.read_csv(SRC, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    df = raw.copy()
    df.insert(0, "줄", range(2, len(df) + 2))  # 헤더 = 줄 1

    parsed = df["날짜"].map(parse_date)
    df["_date"] = parsed.map(lambda t: t[0])
    df["_fmt"] = parsed.map(lambda t: t[1])
    df["wd_actual"] = df["_date"].map(lambda d: WEEKDAY_KO[d.weekday()] if d else None)
    df["_wd_written"] = df["요일"].map(lambda s: WEEKDAY_KO[WEEKDAY_MAP[s]] if s in WEEKDAY_MAP else None)
    holiday = df["비고"].str.strip() == "휴무"
    work = df[~holiday]

    # 1. 기본 정보
    n_rows = len(df)
    d_min, d_max = min(d for d in df["_date"] if d), max(d for d in df["_date"] if d)

    # 2. 엉망 종류별
    issues: list[tuple[str, pd.DataFrame, str, str]] = []  # (종류, 해당 줄, 예시 열, 메모)

    bad_date = df[df["_fmt"] != "YYYY-MM-DD"]
    fmt_cnt = bad_date["_fmt"].value_counts()
    issues.append(("날짜 형식 섞임", bad_date, "날짜",
                   " · ".join(f"{k} {v}" for k, v in fmt_cnt.items())))

    bad_wd_fmt = df[~df["요일"].isin(WEEKDAY_KO[:5])]
    wd_cnt = bad_wd_fmt["요일"].value_counts()
    issues.append(("요일 표기 섞임", bad_wd_fmt, "요일",
                   " · ".join(f"{k} {v}" for k, v in wd_cnt.items())))

    wd_wrong = df[df["_wd_written"].notna() & (df["_wd_written"] != df["wd_actual"])]
    issues.append(("(참고) 적힌 요일이 실제 요일과 다름", wd_wrong, "날짜",
                   " · ".join(f"{r.날짜} 적힘 {r.요일} → 실제 {r.wd_actual}" for r in wd_wrong.itertuples())))

    dup = df[df["_date"].duplicated(keep=False)]
    dup_groups = dup.groupby("_date")
    n_same = sum(1 for _, g in dup_groups if len(g.drop(columns=["줄"]).drop_duplicates()) == 1)
    issues.append(("같은 날짜가 두 줄", dup, "날짜",
                   f"{dup['_date'].nunique()}개 날짜 · 완전히 같은 두 줄 {n_same}쌍 · 값이 다른 두 줄 "
                   f"{dup['_date'].nunique() - n_same}쌍"))

    issues.append(("휴무 줄", df[holiday], "날짜", "출근예정 · 식수 0"))

    blank_meal = df[df["식수"].str.strip() == ""]
    issues.append(("식수 빈칸", blank_meal, "비고", ""))

    w = work.assign(_att=work["출근예정"].map(to_num), _meal=work["식수"].map(to_num))
    w = w[w["_att"].notna() & w["_meal"].notna()]
    imp = w[(w["_meal"] > w["_att"]) | (w["_meal"] < w["_att"] * 0.2)]
    issues.append(("불가능해 보이는 식수(출근예정보다 많거나 20% 미만)", imp, "식수",
                   " · ".join(f"{r.날짜}: 출근 {r.출근예정} / 식수 {r.식수}" for r in imp.itertuples())))

    wx_bad = work[(work["날씨"] != "") & ~work["날씨"].isin(STD_WEATHER)]
    issues.append(("날씨 표기 섞임", wx_bad, "날씨",
                   " · ".join(f"{k} {v}" for k, v in wx_bad["날씨"].value_counts().items())))
    wx_blank = work[work["날씨"] == ""]
    issues.append(("날씨 빈칸(휴무 제외)", wx_blank, "날짜", ""))

    t_unit = df[df["최고기온"].str.contains("℃|°C", regex=True)]
    n_c1 = df["최고기온"].str.contains("℃").sum()
    n_c2 = df["최고기온"].str.contains("°C").sum()
    issues.append(("최고기온 단위 붙음(℃ · °C)", t_unit, "최고기온", f"℃ {n_c1} · °C {n_c2}"))
    t_blank = work[work["최고기온"].str.strip() == ""]
    issues.append(("최고기온 빈칸(휴무 제외)", t_blank, "날짜", ""))

    menu_bad = df[df["메인메뉴"].isin(MENU_VARIANTS)]
    ev_bad = df[df["행사"].isin(EVENT_VARIANTS)]
    mix = pd.concat([menu_bad.assign(_v=menu_bad["메인메뉴"]), ev_bad.assign(_v=ev_bad["행사"])]).sort_values("줄")
    issues.append(("메뉴 · 행사 이름 섞임", mix, "_v",
                   "메뉴 " + " · ".join(f"{k} {v}" for k, v in menu_bad["메인메뉴"].value_counts().items())
                   + " / 행사 " + " · ".join(f"{k} {v}" for k, v in ev_bad["행사"].value_counts().items())))

    att_blank = work[work["출근예정"].str.strip() == ""]
    issues.append(("출근예정 빈칸", att_blank, "날짜", ""))

    # 3. 비고 열
    memo = df[df["비고"] != ""]["비고"].value_counts()

    # 4. 사람이 정할 줄
    decide = []
    for r in imp.itertuples():
        decide.append((r.줄, r.날짜, r.출근예정, r.식수, r.비고, "식수가 불가능해 보임 — 뺄지 · 고칠지"))
    for r in wd_wrong.itertuples():
        decide.append((r.줄, r.날짜, r.출근예정, r.식수, r.비고,
                       f"적힌 요일 '{r.요일}' ≠ 실제 '{r.wd_actual}' — 날짜가 맞는지"))
    for _, g in dup_groups:
        if len(g.drop(columns=["줄"]).drop_duplicates()) > 1:
            for r in g.itertuples():
                decide.append((r.줄, r.날짜, r.출근예정, r.식수, r.비고, "같은 날짜, 식수가 다름 — 어느 줄을 남길지"))
    decide.sort()

    # 보고서 쓰기
    L = []
    L.append("# 한빛식당 점심 기록 — 데이터 진단\n")
    L.append("> (가상) 한빛정밀(주) 본사 구내식당 · 원본 `labs/day3/lab-c/hanbit_lunch_log.csv` (읽기만 함)  ")
    L.append("> 만든 코드: `scripts/lunch_quality.py` — 이 문서의 숫자는 모두 이 코드가 센 값입니다. 줄 번호는 원본 파일 기준(헤더 = 줄 1).\n")
    L.append("## 1. 줄 수 · 열 이름 · 날짜 범위\n")
    L.append("| 항목 | 값 |\n|---|---|")
    L.append(f"| 데이터 줄 수(헤더 제외) | {n_rows} |")
    L.append(f"| 열 이름({len(raw.columns)}개) | {' · '.join(raw.columns)} |")
    L.append(f"| 날짜 범위 | {d_min} – {d_max} |")
    L.append(f"| 휴무 줄 제외 | {len(work)} |\n")
    L.append("## 2. 엉망인 곳 — 종류별\n")
    L.append("| 종류 | 줄 수 | 예시 2개(원본 글자 그대로) | 세부 |\n|---|---:|---|---|")
    for name, sub, col, note in issues:
        L.append(f"| {name} | {len(sub)} | {ex(sub, col)} | {note} |")
    L.append("\n- '불가능해 보이는 식수'·'날씨 빈칸'·'최고기온 빈칸'·'출근예정 빈칸'은 휴무 줄을 빼고 셌습니다.")
    L.append("- '같은 날짜가 두 줄'은 날짜를 해석한 뒤 같은 날짜인 줄을 모두 셌습니다(두 줄 = 2).")
    L.append("- '메뉴 · 행사 이름 섞임'은 메뉴와 행사를 따로 세어 더했습니다.\n")
    L.append("## 3. 비고 열에 나오는 글\n")
    L.append("| 비고 | 줄 수 |\n|---|---:|")
    for k, v in memo.items():
        L.append(f"| {k} | {v} |")
    L.append("")
    L.append("## 4. 사람이 정해야 할 줄\n")
    L.append("| 줄 | 날짜 | 출근예정 | 식수 | 비고 | 정할 것 |\n|---:|---|---:|---:|---|---|")
    for ln, d, a, m, b, why in decide:
        L.append(f"| {ln} | {d} | {a or '(빈칸)'} | {m or '(빈칸)'} | {b or '-'} | {why} |")
    L.append("\n이 문서는 진단만 합니다. 원본은 고치지 않았습니다.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")

    # 콘솔 요약
    print(f"줄 수 {n_rows} · 날짜 범위 {d_min} – {d_max}")
    for name, sub, _, _ in issues:
        print(f"  {name}: {len(sub)}")
    print("사람이 정할 줄:")
    for ln, d, a, m, b, why in decide:
        print(f"  줄 {ln} {d} 출근 {a or '(빈칸)'} 식수 {m or '(빈칸)'} 비고 {b or '-'} — {why}")
    print(f"→ {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
