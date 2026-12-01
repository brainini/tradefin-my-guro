"""1일차 A-2: Halden(가상) 연차보고서 위험 신호 보조 계산.

원문 수치는 data/day1/reports/halden_fictional_annual_report.md 의 [H2]·[H6]·[H7]·[H8]에서 옮겼다.
단위: £'000 (KPI·주석 수치는 £m를 £'000로 환산).
실행: uv run python scripts/d1_halden_ratios.py
"""

# [H6] 손익계산서
rev = {"2026": 86_420, "2025": 92_950}
cogs = {"2026": 68_790, "2025": 71_570}
gp = {"2026": 17_630, "2025": 21_380}
op = {"2026": -920, "2025": 3_500}
net = {"2026": -1_770, "2025": 1_890}

# [H7] 재무상태표
inv = {"2026": 19_450, "2025": 19_860}
tr = {"2026": 18_700, "2025": 14_940}
cash = {"2026": 1_140, "2025": 2_860}
ca = {"2026": 40_500, "2025": 39_000}
cl = {"2026": 28_920, "2025": 16_450}
tp = {"2026": 16_580, "2025": 12_160}
bank = {"2026": 8_370, "2025": 9_000}
tl = {"2026": 34_070, "2025": 31_770}
eq = {"2026": 21_110, "2025": 22_880}
share_cap = 2_000

# [H2]·[H8] 주석
ebitda = {"2026": 1_100, "2025": 5_500}
facility_limit_new = 11_000          # 주석 15 (i)
min_ebitda_cov = 2_500               # 주석 15 (iii)
scf_used, scf_limit_new = 7_600, 3_000  # 주석 16
past_due_60 = {"2026": 2_600, "2025": 900}  # 주석 13
loss_allow = {"2026": 400, "2025": 300}
equity_injection = 4_000             # 주석 24


def pct(a, b):
    return a / b * 100


rows = []
for y in ("2026", "2025"):
    nd = bank[y] - cash[y]
    rows += [
        (f"매출 증감률 FY{y[-2:]}", pct(rev["2026"] - rev["2025"], rev["2025"]) if y == "2026" else None, "%"),
        (f"매출총이익률 FY{y[-2:]}", pct(gp[y], rev[y]), "%"),
        (f"영업이익률 FY{y[-2:]}", pct(op[y], rev[y]), "%"),
        (f"유동비율 FY{y[-2:]}", ca[y] / cl[y], "배"),
        (f"당좌비율 FY{y[-2:]}", (ca[y] - inv[y]) / cl[y], "배"),
        (f"현금비율 FY{y[-2:]}", cash[y] / cl[y], "배"),
        (f"부채비율(총부채/자본) FY{y[-2:]}", pct(tl[y], eq[y]), "%"),
        (f"자기자본비율 FY{y[-2:]}", pct(eq[y], tl[y] + eq[y]), "%"),
        (f"순차입금(리스 제외) FY{y[-2:]}", nd, "£'000"),
        (f"순차입금/EBITDA FY{y[-2:]}", nd / ebitda[y], "배"),
        (f"매출채권회전일수 FY{y[-2:]}", tr[y] / rev[y] * 365, "일"),
        (f"매입채무회전일수 FY{y[-2:]}", tp[y] / cogs[y] * 365, "일"),
        (f"60일 초과 연체/총매출채권 FY{y[-2:]}", pct(past_due_60[y], tr[y] + loss_allow[y]), "%"),
    ]

rows += [
    ("자본/자본금 FY26 (1배 미만이면 자본잠식)", eq["2026"] / share_cap, "배"),
    ("한도 여유(축소 한도 11.0m - 인출 8.37m)", facility_limit_new - bank["2026"], "£'000"),
    ("EBITDA 부족분(약정 2.5m - FY26 1.1m)", min_ebitda_cov - ebitda["2026"], "£'000"),
    ("공급망금융 초과분(사용 7.6m - 새 한도 3.0m)", scf_used - scf_limit_new, "£'000"),
    ("증자 후 순차입금(단순 가정: 현금 +4.0m)", bank["2026"] - cash["2026"] - equity_injection, "£'000"),
]

print(f"{'지표':<44}{'값':>12}  단위")
for name, val, unit in rows:
    if val is None:
        continue
    fmt = f"{val:,.0f}" if unit == "£'000" else f"{val:,.2f}"
    print(f"{name:<44}{fmt:>12}  {unit}")
