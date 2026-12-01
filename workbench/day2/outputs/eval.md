# 2일차 뉴스 점수 평가 (news_score_v1)

- 예측: `workbench/day2/outputs/news_scored.jsonl` (프롬프트 `workbench/day2/prompts/news_score_v1.md`, AI가 원문을 직접 읽고 채점)
- 정답: `data/checkpoints/d2_news_answer.csv` 20건 · 비교 가능 20건
- 계산 코드: `scripts/eval_news_scores.py`

## 지표

| 지표 | 계산식 | 값 |
|---|---|---|
| MAE | Σ\|예측−정답\| / n = 8 / 20 | **0.40** |
| ±2 이내 비율 | #(\|차이\| ≤ 2) / n = 20 / 20 | **100%** |
| 라벨 일치율 | #(label 일치) / n = 19 / 20 | **95%** |
| 치우침(참고) | Σ(예측−정답) / n = -4 / 20 | -0.20 |

## 행별 비교

| news_id | 예측 | 정답 | 차이 | 예측 label | 정답 label | confidence |
|---|---|---|---|---|---|---|
| N01383 | 7 | 7 | +0 | low | low | 0.85 |
| N01381 | 9 | 9 | +0 | low | low | 0.9 |
| N01374 | 2 | 2 | +0 | severe | severe | 0.85 |
| N01371 | 4 | 3 | +1 | high | high | 0.6 |
| N01361 | 7 | 8 | -1 | low | low | 0.9 |
| N01360 | 8 | 9 | -1 | low | low | 0.6 |
| N01357 | 7 | 7 | +0 | low | low | 0.6 |
| N01356 | 7 | 8 | -1 | low | low | 0.8 |
| N01354 | 0 | 0 | +0 | severe | severe | 0.9 |
| N01351 | 9 | 9 | +0 | low | low | 0.75 |
| N01347 | 9 | 10 | -1 | low | low | 0.8 |
| N01343 | 5 | 5 | +0 | watch | watch | 0.65 |
| N01339 | 4 | 5 | -1 | high ✗ | watch | 0.55 |
| N01334 | 5 | 5 | +0 | watch | watch | 0.75 |
| N01327 | 7 | 7 | +0 | low | low | 0.6 |
| N01321 | 7 | 8 | -1 | low | low | 0.9 |
| N01311 | 0 | 0 | +0 | severe | severe | 0.9 |
| N01312 | 7 | 7 | +0 | low | low | 0.6 |
| N01314 | 4 | 3 | +1 | high | high | 0.6 |
| N01295 | 7 | 7 | +0 | low | low | 0.6 |

## 차이가 가장 큰 2건

최대 |차이|는 1점이고 같은 크기가 8건이다. 고르는 순서: 라벨 불일치 먼저 → 정답 점수가 낮은(위험한) 뉴스 먼저 → news_id 순.

### 1. N01339 (B032, 2026-08-15) — 예측 4(high) vs 정답 5(watch)

> Nilora Water & Wastewater Authority warns margins will narrow on higher input costs  
> Management expects operating margin to fall by about 19 points this year.

(원문 위치: `data/checkpoints/d2_news.csv` news_id=N01339, headline · body_short)

- 이유: 이익률 약 19%p 하락이라는 '폭'을 보고 4로 낮췄으나, 규칙표는 원가 상승·실적 둔화 '전망'을 크기와 무관하게 5(watch)로 둔다 — 크기를 과하게 반영해 라벨까지 어긋났다.

### 2. N01314 (B088, 2026-08-03) — 예측 4(high) vs 정답 3(high)

> Tareon Contracting LLC loses its largest customer contract  
> The contract accounted for about 5% of revenue.

(원문 위치: `data/checkpoints/d2_news.csv` news_id=N01314, headline · body_short)

- 이유: 계약 비중이 매출의 약 5%라 한 단계 감해 4로 매겼으나, 정답은 '주요 고객 이탈' 앵커 3을 그대로 적용 — 같은 high 라벨이라 판단 방향은 맞고 강도만 차이.
