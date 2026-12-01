"""2일차 뉴스 점수 평가 — news_scored.jsonl을 정답 20건과 비교한다.

실행: uv run python scripts/eval_news_scores.py
입력(읽기만): workbench/day2/outputs/news_scored.jsonl, data/checkpoints/d2_news_answer.csv, data/checkpoints/d2_news.csv
출력: workbench/day2/outputs/eval.md

지표 (n = 정답과 news_id가 겹치는 행 수)
  MAE        = Σ|예측 - 정답| / n
  ±2 이내    = #(|예측 - 정답| ≤ 2) / n
  라벨 일치율 = #(예측 label == label_true) / n
  치우침     = Σ(예측 - 정답) / n   (음수면 정답보다 보수적으로 = 낮게 매김)

차이 큰 2건 고르는 순서: |차이| 큰 순 → 라벨 불일치 먼저 → 정답 점수 낮은(위험한) 뉴스 먼저 → news_id 순.
REASONS는 채점자(AI)가 원문을 다시 읽고 쓴 한 줄 설명이다. 계산 결과가 아니다.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCORED = ROOT / "workbench/day2/outputs/news_scored.jsonl"
ANSWER = ROOT / "data/checkpoints/d2_news_answer.csv"
NEWS = ROOT / "data/checkpoints/d2_news.csv"
OUT_MD = ROOT / "workbench/day2/outputs/eval.md"
PROMPT = "workbench/day2/prompts/news_score_v1.md"

REASONS = {
    "N01339": "이익률 약 19%p 하락이라는 '폭'을 보고 4로 낮췄으나, 규칙표는 원가 상승·실적 둔화 '전망'을 크기와 무관하게 5(watch)로 둔다 — 크기를 과하게 반영해 라벨까지 어긋났다.",
    "N01314": "계약 비중이 매출의 약 5%라 한 단계 감해 4로 매겼으나, 정답은 '주요 고객 이탈' 앵커 3을 그대로 적용 — 같은 high 라벨이라 판단 방향은 맞고 강도만 차이.",
}


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    pred = {r["news_id"]: r for r in map(json.loads, SCORED.read_text(encoding="utf-8").splitlines())}
    news = {r["news_id"]: r for r in read_csv(NEWS)}
    answers = read_csv(ANSWER)

    rows, missing = [], []
    for a in answers:
        p = pred.get(a["news_id"])
        if p is None:
            missing.append(a["news_id"])
            continue
        t = int(a["news_sent_0_10_true"])
        s = p["news_sent_0_10"]
        rows.append({"id": a["news_id"], "pred": s, "true": t, "diff": s - t,
                     "plabel": p["label"], "tlabel": a["label_true"],
                     "conf": p["confidence"], "evidence": p["evidence"]})

    n = len(rows)
    abs_sum = sum(abs(r["diff"]) for r in rows)
    within2 = sum(abs(r["diff"]) <= 2 for r in rows)
    lab_ok = sum(r["plabel"] == r["tlabel"] for r in rows)
    bias = sum(r["diff"] for r in rows) / n

    top = sorted(rows, key=lambda r: (-abs(r["diff"]), r["plabel"] == r["tlabel"], r["true"], r["id"]))[:2]

    L = [
        "# 2일차 뉴스 점수 평가 (news_score_v1)",
        "",
        f"- 예측: `{SCORED.relative_to(ROOT).as_posix()}` (프롬프트 `{PROMPT}`, AI가 원문을 직접 읽고 채점)",
        f"- 정답: `{ANSWER.relative_to(ROOT).as_posix()}` {len(answers)}건 · 비교 가능 {n}건"
        + (f" · 예측 없음 {len(missing)}건({', '.join(missing)})" if missing else ""),
        "- 계산 코드: `scripts/eval_news_scores.py`",
        "",
        "## 지표",
        "",
        "| 지표 | 계산식 | 값 |",
        "|---|---|---|",
        f"| MAE | Σ\\|예측−정답\\| / n = {abs_sum} / {n} | **{abs_sum / n:.2f}** |",
        f"| ±2 이내 비율 | #(\\|차이\\| ≤ 2) / n = {within2} / {n} | **{within2 / n:.0%}** |",
        f"| 라벨 일치율 | #(label 일치) / n = {lab_ok} / {n} | **{lab_ok / n:.0%}** |",
        f"| 치우침(참고) | Σ(예측−정답) / n = {sum(r['diff'] for r in rows)} / {n} | {bias:+.2f} |",
        "",
        "## 행별 비교",
        "",
        "| news_id | 예측 | 정답 | 차이 | 예측 label | 정답 label | confidence |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        mark = "" if r["plabel"] == r["tlabel"] else " ✗"
        L.append(f"| {r['id']} | {r['pred']} | {r['true']} | {r['diff']:+d} | {r['plabel']}{mark} | {r['tlabel']} | {r['conf']} |")

    max_abs = abs(top[0]["diff"])
    ties = sum(abs(r["diff"]) == max_abs for r in rows)
    L += [
        "",
        "## 차이가 가장 큰 2건",
        "",
        f"최대 |차이|는 {max_abs}점이고 같은 크기가 {ties}건이다. "
        "고르는 순서: 라벨 불일치 먼저 → 정답 점수가 낮은(위험한) 뉴스 먼저 → news_id 순.",
        "",
    ]
    for i, r in enumerate(top, 1):
        src = news[r["id"]]
        L += [
            f"### {i}. {r['id']} ({src['buyer_id']}, {src['date']}) — 예측 {r['pred']}({r['plabel']}) vs 정답 {r['true']}({r['tlabel']})",
            "",
            f"> {src['headline']}  ",
            f"> {src['body_short']}",
            "",
            f"(원문 위치: `data/checkpoints/d2_news.csv` news_id={r['id']}, headline · body_short)",
            "",
            f"- 이유: {REASONS.get(r['id'], '확인 필요 — 설명이 아직 없음')}",
            "",
        ]

    OUT_MD.write_text("\n".join(L), encoding="utf-8")
    print(f"n={n} MAE={abs_sum / n:.2f} within2={within2 / n:.0%} label={lab_ok / n:.0%} bias={bias:+.2f}")
    print("top2:", [(r["id"], r["pred"], r["true"]) for r in top], f"(|차이|={max_abs} 동점 {ties}건)")
    print(f"저장: {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
