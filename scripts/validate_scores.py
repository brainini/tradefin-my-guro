"""2일차 뉴스 점수 검증 — workbench/day2/prompts/news_score_v1.md 규칙을 지켰는지 본다.

실행: uv run python scripts/validate_scores.py
입력(읽기만): workbench/day2/outputs/news_scored.jsonl, data/checkpoints/d2_news.csv
출력: 위반 행 목록(화면). 위반이 있으면 종료 코드 1.

검사 항목
  1. 줄 수가 EXPECTED_LINES(100)인가
  2. news_sent_0_10이 0–10 정수인가
  3. label이 점수 대역과 맞는가 (0–2 severe, 3–4 high, 5 watch, 6–10 low)
  4. evidence가 같은 news_id의 원문 headline 또는 body_short 안에 글자 그대로 있는가
이 스크립트는 점수를 고치지 않는다. 위반 행은 사람이(또는 AI가 원문을 다시 읽고) 다시 채점한다.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCORED = ROOT / "workbench/day2/outputs/news_scored.jsonl"
NEWS = ROOT / "data/checkpoints/d2_news.csv"
EXPECTED_LINES = 100


def expected_label(score: int) -> str:
    if score <= 2:
        return "severe"
    if score <= 4:
        return "high"
    if score == 5:
        return "watch"
    return "low"


def main() -> int:
    with NEWS.open(encoding="utf-8-sig", newline="") as f:
        news = {r["news_id"]: r for r in csv.DictReader(f)}

    lines = SCORED.read_text(encoding="utf-8").splitlines()
    problems: list[tuple[int, str, str]] = []  # (줄 번호, news_id, 사유)

    if len(lines) != EXPECTED_LINES:
        problems.append((0, "-", f"줄 수 {len(lines)} (기대 {EXPECTED_LINES})"))

    for n, line in enumerate(lines, start=1):
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            problems.append((n, "-", f"JSON 해석 실패: {e}"))
            continue
        nid = r.get("news_id", "-")
        score = r.get("news_sent_0_10")

        # 2. 0–10 정수 (bool은 int의 하위형이라 따로 제외)
        score_ok = isinstance(score, int) and not isinstance(score, bool) and 0 <= score <= 10
        if not score_ok:
            problems.append((n, nid, f"점수 {score!r}가 0–10 정수가 아님"))

        # 3. 라벨 대역
        if score_ok and r.get("label") != expected_label(score):
            problems.append((n, nid, f"label {r.get('label')!r} ≠ 점수 {score}의 대역 {expected_label(score)!r}"))

        # 4. evidence 원문 일치
        src = news.get(nid)
        ev = r.get("evidence")
        if src is None:
            problems.append((n, nid, "원문 CSV에 없는 news_id"))
        elif not isinstance(ev, str) or not ev.strip():
            problems.append((n, nid, "evidence가 비어 있음"))
        elif ev not in src["headline"] and ev not in src["body_short"]:
            problems.append((n, nid, f"evidence가 원문에 그대로 없음: {ev!r}"))

    print(f"검사 파일: {SCORED.relative_to(ROOT)} ({len(lines)}줄)")
    if not problems:
        print("위반 0건 — 줄 수 · 점수 범위 · 라벨 대역 · evidence 원문 일치 모두 통과")
        return 0
    print(f"위반 {len(problems)}건")
    print("| 줄 | news_id | 사유 |")
    print("|---|---|---|")
    for n, nid, why in problems:
        print(f"| {n} | {nid} | {why} |")
    return 1


if __name__ == "__main__":
    sys.exit(main())
