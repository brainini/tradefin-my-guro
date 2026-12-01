# Halden Industrial Supplies Ltd.(가상) — 대금 지급 위험 신호 점검

| 항목 | 내용 |
|---|---|
| 원문 | `data/day1/reports/halden_fictional_annual_report.md` (가상 · 교육용, FY2026: 2025-07-01 ~ 2026-06-30) |
| 관점 | 수출기업 신용관리 분석가 — 60일 O/A(사후송금) 수출 지속 여부 판단 자료 |
| 계산 코드 | `scripts/d1_halden_ratios.py` (`uv run python scripts/d1_halden_ratios.py`) |
| 작성일 | 2026-11-30 · 보고서 승인일(2026-09-24) 이후의 변화는 반영되지 않음 → **최신 현황 확인 필요** |
| 결정 | 이 문서는 판단 보조 자료이며, 거래 여부 결정은 담당자가 합니다 |

---

## 1. 체크리스트 8개 유형 점검 결과

| # | 유형 | 결과 | 심각도 |
|---|---|---|---|
| 1 | 계속기업 불확실성 | 감사인·이사회 모두 "material uncertainty" 명시 | **상** |
| 2 | 유동성 부족 | 현금 £2.86m → £1.14m, 최저 여유 £0.9m(2026년 11월), 공급망금융 한도 축소 | **상** |
| 3 | 차입 약정 위반 | 2026-03-31 레버리지 약정 위반 → 면제(waiver), 조건 강화 | **상** |
| 4 | 차입 만기 | RCF 2027-03-31 만기, 갱신 조건 미합의, 유동부채로 재분류 | **상** |
| 5 | 매출 감소·영업손실 | 매출 -7.0%, 영업손실 £0.9m, 매출총이익률 23.0% → 20.4% | **중** |
| 6 | 자본잠식 | **명시되지 않음** (자본 £21.1m, 자본금 £2.0m의 10.6배) | — |
| 7 | 결제조건 변경 | 아시아 공급사 결제기간 60 → 90일, L/C → O/A 전환(매입의 약 35%) | **상** |
| 8 | 구조조정 | **명시되지 않음** ("decisive action on costs"라는 표현만 있고 구조조정 계획·비용은 없음) | — |

## 2. 위험 신호 표

| 신호 | 원문 인용 | 위치 | 심각도 |
|---|---|---|---|
| ① 계속기업 불확실성(감사인) | "these events or conditions, along with the other matters set out in note 2, indicate that a material uncertainty exists that may cast significant doubt on the Company's ability to continue as a going concern." | [H5] 감사보고서 p.14 | **상** |
| ① 계속기업 불확실성(이사회) | "These conditions indicate the existence of a material uncertainty which may cast significant doubt on the Company's ability to continue as a going concern." | [H8] 주석 2 p.21 | **상** |
| ① 하방 시나리오에서 약정 미충족 | "In a reasonably possible downside scenario, in which revenue is 5% below the base case, the Company would not meet the minimum EBITDA covenant at 31 December 2026 and would require a further waiver from the bank." | [H8] 주석 2 p.21 | **상** |
| ② 유동성 여유 극히 작음 | "In the base case the Company operates within its facilities, with minimum headroom of £0.9 million in November 2026." | [H8] 주석 2 p.21 | **상** |
| ② 현금 감소 | "Cash and cash equivalents \| 1,140 \| 2,860" (£'000) | [H7] 재무상태표 p.19 | **상** |
| ② 영업현금흐름 축소·운전자본 의존 | "Net cash generated from operating activities was £1.9 million (2025: £4.6 million), of which working capital initiatives contributed £4.4 million." | [H3] p.5 | **중** |
| ② 공급망금융 한도 대폭 축소 | "Following its annual review, the bank reduced the programme limit from £10.0 million to £3.0 million with effect from 1 August 2026." | [H8] 주석 16 p.31 | **상** |
| ③ 레버리지 약정 위반 | "The Company did not meet the leverage covenant (net debt to EBITDA of not more than 3.0 times) at the 31 March 2026 test date." | [H8] 주석 15 p.30 | **상** |
| ③ 면제 조건: 한도 축소·금리 인상 | "(i) the facility limit was reduced from £15.0 million to £11.0 million; (ii) the margin increased from 2.25% to 3.75% over SONIA" | [H8] 주석 15 p.30 | **상** |
| ③ 새 약정: 최소 EBITDA £2.5m | "the leverage covenant is replaced by a minimum EBITDA covenant of £2.5 million for the twelve months to 31 December 2026" | [H8] 주석 15 p.30 | **상** |
| ④ 차입 만기 임박·갱신 미합의 | "The facility expires on 31 March 2027. Discussions on a renewal have commenced, but no terms had been agreed at the date of approval of these financial statements." | [H8] 주석 15 p.30 | **상** |
| ④ 차입금 유동부채 재분류 | "Accordingly, the amount drawn of £8.4 million is presented within current liabilities (2025: £9.0 million, within non-current liabilities)." | [H8] 주석 15 p.30 | **상** |
| ④ 은행의 전 자산 담보권 | "is secured by a fixed and floating charge over all of the Company's assets." | [H8] 주석 15 p.30 | **중** |
| ⑤ 매출 감소 | "Revenue was £86.4 million (2025: £93.0 million), a decrease of 7.0%" | [H1] p.3 | **중** |
| ⑤ 영업손실 전환 | "we reported an operating loss of £0.9 million (2025: operating profit of £3.5 million)." | [H1] p.3 | **중** |
| ⑤ 매출총이익률 하락 | "Gross margin was 20.4% (2025: 23.0%), reflecting price competition and the higher cost of US dollar-denominated purchases." | [H1] p.3 | **중** |
| ⑦ 공급사 결제기간 연장·L/C → O/A 전환 | "extending standard payment terms from 60 to 90 days from the bill of lading date and replacing documentary letters of credit with open account terms for suppliers representing approximately 35% of our purchases." | [H3] p.5 | **상** |
| ⑦ 매입채무 지급 지연 | "Creditor days increased to 88 (2025: 62)." | [H3] p.5 | **상** |
| ⑦ 결제기간 연장이 공급망금융에 기대고 있음 | "Certain suppliers agreed to extended payment terms on the basis that early payment would be available under the programme." | [H8] 주석 16 p.31 | **상** |
| ⑦ 결제조건 유지가 계속기업 전제 | "that current supplier payment terms are maintained." | [H8] 주석 2 p.21 | **상** |
| ⑦ 최대 고객 결제기간 90일로 연장 | "mainly reflecting the move of our largest customer to 90-day payment terms from January 2026" | [H3] p.5 | **중** |
| 기타 — 매출채권 연체 증가 | "Trade receivables more than 60 days past due were £2.6 million (2025: £0.9 million)." | [H8] 주석 13 p.28 | **중** |
| 기타 — 고객 집중 심화 | "Our largest customer accounted for 31% of revenue (2025: 24%) and our three largest customers for 52% (2025: 44%)." | [H4] p.7 | **중** |
| 기타 — 배당 제한 | "(iv) no dividends may be paid until the facility is refinanced." | [H8] 주석 15 p.30 | **하** |

**찾지 못한 유형**

| 유형 | 결과 | 참고 |
|---|---|---|
| ⑥ 자본잠식 | 명시되지 않음 | 자본 £21,110k > 자본금 £2,000k. 다만 순자산은 £22,880k → £21,110k로 감소 |
| ⑧ 구조조정 | 명시되지 않음 | "We have taken decisive action on costs and working capital" ([H1] p.3)만 있음. 오히려 관리비는 £11,870k → £12,310k로 증가 ([H6] p.18) |

## 3. 보조 계산 (코드: `scripts/d1_halden_ratios.py`, 단위 £'000)

| 지표 | 계산식 | FY2026 | FY2025 |
|---|---|---:|---:|
| 매출 증감률 | (86,420 − 92,950) ÷ 92,950 | −7.03% | — |
| 유동비율 | 유동자산 ÷ 유동부채 = 40,500 ÷ 28,920 | 1.40배 | 2.37배 |
| 당좌비율 | (유동자산 − 재고) ÷ 유동부채 = 21,050 ÷ 28,920 | 0.73배 | 1.16배 |
| 현금비율 | 현금 ÷ 유동부채 = 1,140 ÷ 28,920 | 0.04배 | 0.17배 |
| 부채비율 | 총부채 ÷ 자본 = 34,070 ÷ 21,110 | 161.4% | 138.9% |
| 순차입금/EBITDA | (8,370 − 1,140) ÷ 1,100 | 6.57배 (약정 3.0배) | 1.12배 |
| 매출채권회전일수 | 18,700 ÷ 86,420 × 365 | 79.0일 | 58.7일 |
| 매입채무회전일수 | 16,580 ÷ 68,790 × 365 | 88.0일 | 62.0일 |
| 60일 초과 연체율 | 2,600 ÷ (18,700 + 400) | 13.6% | 5.9% |
| 자본/자본금 | 21,110 ÷ 2,000 (1배 미만이면 잠식) | 10.6배 | — |
| EBITDA 약정 부족분 | 2,500 − 1,100 (FY26 실적 기준) | 1,400 | — |
| 공급망금융 초과분 | 사용 7,600 − 새 한도 3,000 | 4,600 | — |
| 한도 여유(장부 기준) | 새 한도 11,000 − 인출 8,370 | 2,630 | — |

## 4. 안심 요소 표

| 안심 요소 | 원문 인용 | 위치 | 한계 |
|---|---|---|---|
| 모회사 £4.0m 증자 | "On 5 September 2026, Altmoor Holdings Ltd, the Company's parent company, subscribed £4.0 million in cash for 4,000,000 new ordinary shares of £1 each." | [H8] 주석 24 p.34 | 공급망금융 초과분 £4.6m보다 작음. 이사회는 이를 반영하고도 불확실성을 명시 |
| 감사의견 적정 | "In our opinion the financial statements give a true and fair view" / "Our opinion is not modified in respect of this matter." | [H5] p.14 | 회계 처리가 적정하다는 뜻이며 지급 능력을 보증하지는 않음 |
| 은행이 약정 위반을 면제 | "On 12 May 2026 the bank agreed to waive the covenant breach for the March and June 2026 test dates" | [H3] p.5 | 한도 축소·금리 인상 등 조건이 강화됨 |
| 기본 시나리오상 한도 내 운영 | "In the base case the Company operates within its facilities" | [H8] 주석 2 p.21 | 최저 여유 £0.9m, 매출 5% 하락 시 약정 미충족 |
| 매출채권 신용보험 가입 | "91% of gross trade receivables (2025: 89%) were covered by trade credit insurance" | [H8] 주석 13 p.28 | Halden의 매출채권 보호이며 우리 수출채권을 보호하지 않음 |
| 대손 규모 작음 | "impairment losses recognised on trade receivables were £0.1 million (2025: £0.1 million)." | [H8] 주석 13 p.28 | 60일 초과 연체는 약 2.9배로 증가 |
| 자본 양(+), 자본잠식 없음 | "Net assets \| 21,110 \| 22,880" (£'000) | [H7] p.19 | 자산 중 재고 £19.5m·영업권 등 £4.0m 비중이 큼 |
| 업황 요인 설명 | "as destocking by automotive and general engineering customers continued through most of the year." | [H1] p.3 | 회사 측 설명이며 회복 시점은 제시되지 않음 |

## 5. 우리 거래에 대한 시사점 (분석가 의견 · 결정은 담당자)

- **우리가 제시한 60일 조건과 바이어의 움직임이 반대 방향입니다.** Halden은 아시아 공급사에 90일(B/L 기준)과 O/A 전환을 요구해 왔고, 이를 계속기업 전제(“current supplier payment terms are maintained”)로 삼고 있습니다. 60일 조건 유지 요청 시 마찰이 예상되며, 결제기간 연장 요청이 들어올 가능성이 높습니다.
- **만기 일정이 겹칩니다.** 오늘(2026-11-30) 선적 시 B/L 기준 60일 만기는 2027년 1월 말로, 최소 EBITDA 약정 시험일(2026-12-31)과 RCF 만기(2027-03-31) 사이에 놓입니다. 유동성 최저점도 2026년 11월로 예상되었습니다.
- **우리 채권은 후순위입니다.** 은행이 전 자산에 고정·유동 담보를 갖고 있어 지급 불능 시 무담보 외상채권의 회수 가능성은 낮습니다.
- **확인 필요:** ① RCF 갱신 협상 결과 ② 2026-12-31 EBITDA 약정 충족 여부 ③ 공급망금융 한도 축소 후 Halden의 실제 지급 행태(우리 채권 연체 일수) ④ 무역보험(K-SURE 단기수출보험 등) 인수 가능 여부와 한도 ⑤ 2026-09-24 이후 발표된 반기 실적.

## 6. 세 줄 요약

1. 감사인과 이사회가 모두 **계속기업 불확실성**을 명시했고, 그 원인은 **약정 위반 후 강화된 은행 조건 + 2027-03-31 만기 미갱신 RCF**입니다.
2. 현금 £1.1m, 당좌비율 0.73배, 공급망금융 한도 £10.0m → £3.0m 축소로 **유동성이 공급사 결제조건(90일·O/A)에 의존**하는 구조이며, 이는 우리 같은 아시아 공급사의 외상 위험으로 직결됩니다.
3. 모회사 증자 £4.0m와 신용보험은 완충 요인이지만 충분하지 않습니다. 자본잠식과 구조조정은 명시되지 않았습니다. **60일 O/A를 무보험·무담보로 계속할지는 위 '확인 필요' 항목을 본 뒤 담당자가 결정해야 합니다.**
