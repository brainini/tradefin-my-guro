"""한빛식당 밥 예보 페이지 — workbench/day3/outputs/hanbit_lunch.html 을 계산해서 쓴다.

입력: workbench/day3/outputs/lunch_clean.csv · labs/day3/lab-c/nutritionist_memo.md (읽기만)
출력: workbench/day3/outputs/hanbit_lunch.html (파일 하나 · 데이터는 페이지 안 JSON · fetch 없음)
실행: uv run python scripts/lunch_page.py

구역(위→아래): 머리 → 다음 주 예보 → 예보 성적표 → 영양사님 감 검증
같은 입력이면 같은 페이지가 나온다(시각 없음 · 난수는 random_state=42로 고정).
"""

from __future__ import annotations

import html
import json
import math
import re
import sys
from pathlib import Path

import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.linear_model import LinearRegression

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "workbench/day3/outputs/lunch_clean.csv"
PLAN = ROOT / "labs/day3/lab-c/next_week_plan.csv"
MEMO = ROOT / "labs/day3/lab-c/nutritionist_memo.md"
OUT = ROOT / "workbench/day3/outputs/hanbit_lunch.html"

THRESHOLD = 2.0  # 100명당 2명 — 사람이 정한 선

# 예보관 시험 설정 (안내서 「7」)
TEST_START = "2026-09-14"
TEXT_COLS = ["요일", "날씨", "메인메뉴", "행사"]
NUM_COLS = ["최고기온", "월급날", "출근예정"]
MENU_MULT = {"돈가스": 1.1, "카레": 1.1, "샐러드": 0.9}  # 나머지 1.0
BUFFER = 10  # AI 준비 = 예보 + 10
COST = 4500  # 1인분 원가(가정)
MARKS = {"2026-09-23": "추석 연휴 전날 · 돈가스", "2026-09-30": "비 오는 수요일 · 카레"}

# 색: 배경 흰색/연회색 + 강조 1색 + 경고 1색 (회색은 '반만' · 비교 막대)
ACCENT = "#1d5fbf"
WARN = "#c2410c"
GRAY = "#8a929c"
GRAY_LIGHT = "#c9ced5"


# ---------------------------------------------------------------- 데이터
def load() -> pd.DataFrame:
    df = pd.read_csv(CLEAN, encoding="utf-8-sig", dtype={"행사": str, "비고": str})
    df["행사"] = df["행사"].fillna("")
    df["rate"] = df["식수"] / df["출근예정"] * 100
    return df


def memo_beliefs() -> dict[int, str]:
    """감 노트의 믿음 글(번호 → 글, 굵은 글씨 표시는 뗀다)."""
    text = MEMO.read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"^(\d)\.\s+(.+)$", text, flags=re.M):
        out[int(m.group(1))] = m.group(2).replace("**", "").strip()
    return out


def r1(x: float) -> float:
    return round(float(x), 1)


def judge(diff: float) -> str:
    """diff = 믿음 방향으로 잰 차이(양수 = 믿음대로)."""
    if diff >= THRESHOLD:
        return "맞음"
    if diff <= -THRESHOLD:
        return "틀림"
    return "반만"


# ---------------------------------------------------------------- 감 검증 계산
def belief_check(df: pd.DataFrame) -> dict:
    base = df[(df["행사"] == "") & (df["월급날"] == 0)]  # 행사 없고 월급날 아닌 날
    memo = memo_beliefs()
    cards = []

    def pair(no, label_a, a, label_b, b, sign, note=""):
        """sign=+1: 믿음은 a > b, sign=-1: 믿음은 a < b."""
        va, vb = r1(a["rate"].mean()), r1(b["rate"].mean())
        diff = r1((va - vb) * sign)
        cards.append({
            "no": no, "belief": memo[no], "kind": "pair",
            "labels": [label_a, label_b], "values": [va, vb], "days": [len(a), len(b)],
            "gap": r1(abs(va - vb)), "verdict": judge(diff), "note": note,
        })

    pair(1, "비 오는 날", base[base["날씨"] == "비"], "맑은 날", base[base["날씨"] == "맑음"], +1)
    pair(2, "금요일", base[base["요일"] == "금"], "월–목", base[base["요일"].isin(["월", "화", "수", "목"])], -1)

    menu = base.groupby("메인메뉴")["rate"].agg(["mean", "size"]).sort_values("mean", ascending=False)
    menu["mean"] = menu["mean"].map(r1)
    top, second = menu.index[0], menu.index[1]
    if top == "돈가스":
        v3 = "맞음" if r1(menu.loc[top, "mean"] - menu.loc[second, "mean"]) >= THRESHOLD else "반만"
    elif r1(menu.loc[top, "mean"] - menu.loc["돈가스", "mean"]) < THRESHOLD:
        v3 = "반만"
    else:
        v3 = "틀림"
    dk_rank = list(menu.index).index("돈가스") + 1
    cards.append({
        "no": 3, "belief": memo[3], "kind": "menu",
        "labels": list(menu.index), "values": list(menu["mean"]), "days": [int(x) for x in menu["size"]],
        "verdict": v3, "top": top, "second": second, "dk_rank": dk_rank,
        "dk_value": float(menu.loc["돈가스", "mean"]), "top_value": float(menu.loc[top, "mean"]),
        "second_value": float(menu.loc[second, "mean"]),
    })

    t = base["최고기온"]
    hot, warm = base[t >= 31], base[(t >= 25) & (t < 31)]
    pair(4, "31도 이상", hot, "25도 이상 31도 미만", warm, -1, note=f"31도 이상인 날 {len(hot)}일")
    pair(5, "월요일", base[base["요일"] == "월"], "화–목", base[base["요일"].isin(["화", "수", "목"])], -1)

    pay, normal = df[df["월급날"] == 1], base
    vp, vn = r1(pay["rate"].mean()), r1(normal["rate"].mean())
    payday = {
        "no": 0, "belief": "월급날(월급날인 날 모두) vs 보통 날(행사 없고 월급날 아닌 날)", "kind": "pair",
        "labels": ["월급날", "보통 날"], "values": [vp, vn], "days": [len(pay), len(normal)],
        "gap": r1(abs(vp - vn)),
        "verdict": "메모에 없음",
        "finding": ("월급날에 덜 옴" if vp - vn <= -THRESHOLD else "월급날에 더 옴" if vp - vn >= THRESHOLD else "차이 2명 안쪽"),
    }
    return {"cards": cards, "payday": payday, "base_days": len(base)}


# ---------------------------------------------------------------- 예보관 시험
class Features:
    """배우는 기간에서 정한 재료 만들기(빈칸 처리 · 열 목록)를 시험 · 예보 때도 그대로 쓴다."""

    def __init__(self, train: pd.DataFrame):
        self.temp_median = float(train["최고기온"].median())
        self.columns = list(self._raw(train).columns)

    def _raw(self, d: pd.DataFrame) -> pd.DataFrame:
        x = d[TEXT_COLS + NUM_COLS].copy()
        x["최고기온"] = x["최고기온"].fillna(self.temp_median)
        x["행사"] = x["행사"].replace("", "없음").fillna("없음")
        return pd.get_dummies(x, columns=TEXT_COLS, dtype=float)  # drop_first 없이

    def make(self, d: pd.DataFrame) -> pd.DataFrame:
        return self._raw(d).reindex(columns=self.columns, fill_value=0.0).astype(float)


def formula(history: pd.DataFrame, day: str, weekday: str, menu: str) -> float:
    """영양사님 공식: 그날 전 같은 요일 실제 식수 4개(가장 가까운 날부터) 평균 × 메뉴 배수."""
    prev = history[(history["날짜"] < day) & (history["요일"] == weekday)].sort_values("날짜").tail(4)
    if len(prev) < 4:
        raise ValueError(f"{day}: 같은 요일 앞 기록이 4개 미만 — 확인 필요")
    return float(prev["식수"].mean()) * MENU_MULT.get(menu, 1.0)


def forecast_test(df: pd.DataFrame) -> dict:
    train, test = df[df["날짜"] < TEST_START], df[df["날짜"] >= TEST_START].copy()
    feat = Features(train)
    Xtr, ytr, Xte = feat.make(train), train["식수"], feat.make(test)

    models = {
        "선형 회귀": LinearRegression(),
        "LightGBM": LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=15,
                                  min_child_samples=5, random_state=42, verbose=-1),
    }
    preds, scores = {}, {}
    for name, m in models.items():
        m.fit(Xtr, ytr)
        preds[name] = m.predict(Xte)
        scores[name] = float((test["식수"] - preds[name]).abs().mean())
    chosen = min(scores, key=scores.get)

    test["ai"] = preds[chosen]
    test["formula"] = [formula(df, r.날짜, r.요일, r.메인메뉴) for r in test.itertuples()]
    test["ai_prep"] = test["ai"] + BUFFER
    test["f_prep"] = test["formula"]

    def outcome(prep: pd.Series) -> dict:
        left = (prep - test["식수"]).clip(lower=0)
        short = (test["식수"] - prep).clip(lower=0)
        return {"left": float(left.sum()), "left_won": float(left.sum()) * COST,
                "short": float(short.sum()), "short_days": int((short > 0).sum())}

    ai_mae = scores[chosen]
    f_mae = float((test["식수"] - test["formula"]).abs().mean())
    days = [{"date": r.날짜, "weekday": r.요일, "menu": r.메인메뉴, "weather": r.날씨,
             "actual": int(r.식수), "ai": round(float(r.ai), 1), "formula": round(float(r.formula), 1),
             "mark": MARKS.get(r.날짜, "")} for r in test.itertuples()]
    return {
        "train_days": len(train), "test_days": len(test), "test_period": [test["날짜"].min(), test["날짜"].max()],
        "scores": {k: round(v, 1) for k, v in scores.items()}, "chosen": chosen,
        "mae": {"ai": round(ai_mae, 1), "formula": round(f_mae, 1)},
        "ai": outcome(test["ai_prep"]), "formula": outcome(test["f_prep"]),
        "days": days, "features": feat, "model": models[chosen], "models": models,
    }


# ---------------------------------------------------------------- 다음 주 예보
def round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def next_week(df: pd.DataFrame, fc: dict, bc: dict) -> dict:
    plan = pd.read_csv(PLAN, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    q = pd.DataFrame({
        "날짜": plan["날짜"], "요일": plan["요일"], "메인메뉴": plan["메인메뉴"],
        "날씨": plan["날씨예보"], "최고기온": pd.to_numeric(plan["최고기온예보"], errors="coerce"),
        "행사": plan["행사"], "월급날": (plan["월급날"].str.strip() == "Y").astype(int),
        "출근예정": plan["출근예정"].astype(int),
    })
    raw = fc["model"].predict(fc["features"].make(q))  # 배울 때와 같은 열 · 같은 빈칸 처리

    # 코멘트 근거: 감 검증에서 계산한 100명당 차이
    cards = {c["no"]: c for c in bc["cards"]}
    rain_gap = r1(cards[1]["values"][0] - cards[1]["values"][1])
    fri_gap = r1(cards[2]["values"][1] - cards[2]["values"][0])
    pay_gap = r1(bc["payday"]["values"][1] - bc["payday"]["values"][0])

    days = []
    for r, p in zip(q.itertuples(), raw):
        fcst = round_half_up(float(p))
        f = round_half_up(formula(df, r.날짜, r.요일, r.메인메뉴))
        prep = fcst + BUFFER
        notes = [f"{r.요일}요일 · {r.날씨}, 메뉴는 {r.메인메뉴}입니다."]
        if r.날씨 == "비":
            notes.append(f"비 오는 날은 맑은 날보다 출근 100명당 {rain_gap}명 더 오셨습니다.")
        if r.요일 == "금":
            notes.append(f"금요일은 월–목보다 100명당 {fri_gap}명 덜 오셨습니다.")
        if r.월급날 == 1:
            notes.append(f"월급날이라 보통 날보다 100명당 {pay_gap}명 덜 오셨던 날입니다.")
        if r.행사:
            notes.append(f"{r.행사} 일정이 있어 출근 예정이 {r.출근예정}명입니다.")
        if r.월급날 == 0 and not r.행사 and r.날씨 != "비" and r.요일 != "금":
            notes.append("특별한 일정은 없습니다.")
        mult = MENU_MULT.get(r.메인메뉴)
        if mult:
            notes.append(f"공식은 {r.메인메뉴}라 {mult}배로 잡은 값입니다.")
        diff = prep - f
        if diff == 0:
            cmp = f"준비 {prep}인분은 영양사님 공식과 같습니다."
        else:
            cmp = f"준비 {prep}인분은 영양사님 공식({f}인분)보다 {abs(diff)}인분 {'많습니다' if diff > 0 else '적습니다'}."
        days.append({
            "date": r.날짜, "weekday": r.요일, "menu": r.메인메뉴, "weather": r.날씨, "temp": r.최고기온,
            "event": r.행사, "payday": int(r.월급날), "attend": int(r.출근예정),
            "raw": round(float(p), 2), "forecast": fcst, "prep": prep, "formula": f, "diff": diff,
            "comment": "영양사님, " + " ".join(notes) + " " + cmp,
        })
    hi = max(days, key=lambda d: d["forecast"])["date"]
    lo = min(days, key=lambda d: d["forecast"])["date"]
    for d in days:
        d["tag"] = "이번 주 가장 많은 날" if d["date"] == hi else "이번 주 가장 적은 날" if d["date"] == lo else ""
    return {"days": days, "hi": hi, "lo": lo, "model": fc["chosen"]}


def week_section(nw: dict) -> str:
    cards = []
    for d in nw["days"]:
        badges = [d["weather"], d["menu"]] + ([d["event"]] if d["event"] else []) + (["월급날"] if d["payday"] else [])
        tag_cls = " hi" if d["date"] == nw["hi"] else " lo" if d["date"] == nw["lo"] else ""
        tag = f'<span class="tag">{esc(d["tag"])}</span>' if d["tag"] else ""
        cards.append(f"""
    <article class="day{tag_cls}">
      {tag}
      <div class="when"><b>{d['date'][5:].replace('-', '/')}</b> {d['weekday']}요일</div>
      <div class="big">{d['forecast']}<small>명</small></div>
      <div class="prep">준비 <b>{d['prep']}</b>인분</div>
      <div class="fx">영양사님 공식이면 {d['formula']}인분</div>
      <div class="chips">{''.join(f'<span class="chip">{esc(b)}</span>' for b in badges)}</div>
      <p class="cmt">{esc(d['comment'])}</p>
    </article>""")
    return f"""
<section id="nextweek">
  <h2>다음 주 예보</h2>
  <p class="lead">{nw['days'][0]['date']} – {nw['days'][-1]['date']} · 우리 예보관({esc(nw['model'])})에게 물었습니다. 준비 인분 = 예보 + {BUFFER}인분. 준비량은 영양사님이 정하십니다.</p>
  <div class="week">{''.join(cards)}
  </div>
</section>"""


WEEK_CSS = """
.week { display:grid; gap:12px; grid-template-columns:1fr; }
@media (min-width: 900px) { .week { grid-template-columns:repeat(5, minmax(0, 1fr)); } }
.day { position:relative; background:var(--card); border:1px solid var(--line); border-radius:14px; padding:16px;
       display:flex; flex-direction:column; gap:6px; min-width:0; }
.day.hi { border:2px solid var(--accent); }
.day.lo { border:2px solid var(--warn); }
.day .tag { align-self:flex-start; font-size:14px; font-weight:700; padding:1px 10px; border-radius:999px; color:#fff; background:var(--accent); }
.day.lo .tag { background:var(--warn); }
.day .when { font-size:15px; color:var(--sub); }
.day .when b { color:var(--ink); font-size:17px; }
.day .big { font-size:44px; font-weight:700; line-height:1.1; font-variant-numeric:tabular-nums; }
.day .big small { font-size:18px; font-weight:500; margin-left:2px; }
.day .prep { font-size:16px; }
.day .prep b { font-size:20px; }
.day .fx { font-size:14px; color:var(--sub); }
.chips { display:flex; flex-wrap:wrap; gap:6px; }
.chip { font-size:14px; padding:1px 8px; border-radius:6px; background:#eef0f3; color:var(--ink); }
.day .cmt { margin:4px 0 0; font-size:14px; color:var(--sub); }
"""


# ---------------------------------------------------------------- HTML
CSS = f"""
:root {{ --bg:#f4f5f7; --card:#fff; --ink:#1c2026; --sub:#5b6470; --line:#e3e6ea;
        --accent:{ACCENT}; --warn:{WARN}; --gray:{GRAY}; }}
* {{ box-sizing:border-box; }}
html {{ -webkit-text-size-adjust:100%; }}
body {{ margin:0; background:var(--bg); color:var(--ink); font-family:'Noto Sans KR',sans-serif;
        font-size:16px; line-height:1.6; word-break:keep-all; overflow-wrap:break-word; }}
.wrap {{ max-width:1080px; margin:0 auto; padding:24px 16px 48px; }}
header h1 {{ margin:0 0 4px; font-size:28px; letter-spacing:-0.02em; }}
header p {{ margin:0; color:var(--sub); font-size:15px; }}
section {{ margin-top:32px; }}
section > h2 {{ font-size:21px; margin:0 0 4px; }}
section > .lead {{ margin:0 0 16px; color:var(--sub); font-size:15px; }}
.grid {{ display:grid; gap:16px; grid-template-columns:repeat(auto-fill, minmax(min(100%, 320px), 1fr)); }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px;
         display:flex; flex-direction:column; gap:10px; min-width:0; }}
.card.wide {{ grid-column:1 / -1; }}
.card .top {{ display:flex; justify-content:space-between; align-items:flex-start; gap:8px; }}
.card .no {{ font-size:14px; color:var(--sub); }}
.card .belief {{ margin:0; font-size:16px; font-weight:500; }}
.badge {{ flex:none; font-size:14px; font-weight:700; padding:2px 10px; border-radius:999px; color:#fff; white-space:nowrap; }}
.b-맞음 {{ background:var(--accent); }}
.b-반만 {{ background:var(--gray); }}
.b-틀림 {{ background:var(--warn); }}
.b-메모에없음 {{ background:#fff; color:var(--sub); border:1px solid var(--gray); }}
.nums {{ display:flex; gap:12px; flex-wrap:wrap; }}
.num {{ flex:1 1 120px; }}
.num b {{ display:block; font-size:26px; line-height:1.2; font-variant-numeric:tabular-nums; }}
.num span {{ font-size:14px; color:var(--sub); }}
.chart {{ position:relative; width:100%; }}
.say {{ margin:0; font-size:15px; color:var(--sub); }}
.foot {{ margin-top:16px; font-size:14px; color:var(--sub); }}
details {{ font-size:14px; color:var(--sub); }}
table {{ border-collapse:collapse; width:100%; font-size:14px; }}
td, th {{ border-bottom:1px solid var(--line); padding:4px 6px; text-align:left; }}
td.r, th.r {{ text-align:right; font-variant-numeric:tabular-nums; }}
"""


def esc(s) -> str:
    return html.escape(str(s))


def pair_card(c: dict, idx: str, extra_cls: str = "") -> str:
    badge_cls = "b-" + c["verdict"].replace(" ", "")
    head = f"믿음 {c['no']}" if c["no"] else "메모에 없던 규칙"
    if c["no"]:
        say = (f"100명당 {c['gap']}명 차이 — " +
               {"맞음": "믿음대로 차이가 있습니다.", "반만": "차이가 2명보다 작습니다.",
                "틀림": "믿음과 반대로 차이가 있습니다."}[c["verdict"]])
    else:
        say = f"100명당 {c['gap']}명 차이 — {c['finding']}."
    note = f" · {esc(c['note'])}" if c.get("note") else ""
    rows = "".join(f"<tr><td>{esc(l)}</td><td class='r'>{v}</td><td class='r'>{d}일</td></tr>"
                   for l, v, d in zip(c["labels"], c["values"], c["days"]))
    return f"""
<article class="card {extra_cls}">
  <div class="top"><span class="no">{head}</span><span class="badge {badge_cls}">{esc(c['verdict'])}</span></div>
  <p class="belief">{esc(c['belief'])}</p>
  <div class="nums">
    <div class="num"><b>{c['values'][0]}</b><span>{esc(c['labels'][0])} · {c['days'][0]}일</span></div>
    <div class="num"><b>{c['values'][1]}</b><span>{esc(c['labels'][1])} · {c['days'][1]}일</span></div>
  </div>
  <div class="chart" style="height:120px"><canvas id="{idx}" aria-label="{esc(c['labels'][0])} {c['values'][0]}, {esc(c['labels'][1])} {c['values'][1]}"></canvas></div>
  <p class="say">{say}{note}</p>
  <details><summary>표로 보기</summary><table><tr><th>구분</th><th class="r">100명당</th><th class="r">날 수</th></tr>{rows}</table></details>
</article>"""


def menu_card(c: dict, idx: str) -> str:
    badge_cls = "b-" + c["verdict"]
    if c["top"] == "돈가스":
        say = f"돈가스가 1등({c['dk_value']}명), 2등 {esc(c['second'])}({c['second_value']}명)과 {r1(c['dk_value'] - c['second_value'])}명 차이."
    else:
        say = f"1등은 {esc(c['top'])}({c['top_value']}명). 돈가스는 {c['dk_rank']}등({c['dk_value']}명), 1등과 {r1(c['top_value'] - c['dk_value'])}명 차이."
    rows = "".join(f"<tr><td>{esc(l)}</td><td class='r'>{v}</td><td class='r'>{d}일</td></tr>"
                   for l, v, d in zip(c["labels"], c["values"], c["days"]))
    h = 34 * len(c["labels"]) + 30
    return f"""
<article class="card">
  <div class="top"><span class="no">믿음 3</span><span class="badge {badge_cls}">{esc(c['verdict'])}</span></div>
  <p class="belief">{esc(c['belief'])}</p>
  <div class="nums">
    <div class="num"><b>{c['dk_value']}</b><span>돈가스 · {c['dk_rank']}등</span></div>
    <div class="num"><b>{c['top_value'] if c['top'] != '돈가스' else c['second_value']}</b><span>{esc(c['top'] if c['top'] != '돈가스' else c['second'])} · {1 if c['top'] != '돈가스' else 2}등</span></div>
  </div>
  <div class="chart" style="height:{h}px"><canvas id="{idx}" aria-label="메뉴별 출근 100명당 식수"></canvas></div>
  <p class="say">{say}</p>
  <details><summary>표로 보기</summary><table><tr><th>메뉴</th><th class="r">100명당</th><th class="r">날 수</th></tr>{rows}</table></details>
</article>"""


def fmt_int(x: float) -> str:
    return f"{int(math.floor(x + 0.5)):,}"


def scorecard_section(fc: dict) -> str:
    chosen = fc["chosen"]
    other = [k for k in fc["scores"] if k != chosen][0]
    model_cards = "".join(f"""
    <div class="mcard{' picked' if k == chosen else ''}">
      <span class="mname">{esc(k)}</span>
      <b>{v}<small>인분</small></b>
      <span class="msub">하루 평균 차이{' · 우리 예보관' if k == chosen else ''}</span>
    </div>""" for k, v in fc["scores"].items())

    a, f = fc["ai"], fc["formula"]
    cmp_cards = f"""
    <article class="card">
      <span class="no">하루 평균 몇 인분 차이(예보 vs 실제)</span>
      <div class="vs"><div><span class="who">AI</span><b>{fc['mae']['ai']}</b><span class="unit">인분</span></div>
      <div><span class="who">영양사님 공식</span><b>{fc['mae']['formula']}</b><span class="unit">인분</span></div></div>
    </article>
    <article class="card">
      <span class="no">남은 밥(20일 합계)</span>
      <div class="vs"><div><span class="who">AI 준비(예보 + {BUFFER})</span><b>{fmt_int(a['left'])}</b><span class="unit">인분 · {fmt_int(a['left_won'])}원</span></div>
      <div><span class="who">영양사님 공식</span><b>{fmt_int(f['left'])}</b><span class="unit">인분 · {fmt_int(f['left_won'])}원</span></div></div>
    </article>
    <article class="card">
      <span class="no">모자란 밥(= 컵라면을 드신 분)</span>
      <div class="vs"><div><span class="who">AI 준비(예보 + {BUFFER})</span><b>{fmt_int(a['short'])}</b><span class="unit">인분 · 모자란 날 {a['short_days']}일</span></div>
      <div><span class="who">영양사님 공식</span><b>{fmt_int(f['short'])}</b><span class="unit">인분 · 모자란 날 {f['short_days']}일</span></div></div>
    </article>"""

    marks = "".join(
        f"<li><b>{d['date'][5:].replace('-', '/')}</b> {esc(d['mark'])} — 실제 {d['actual']}명 · "
        f"AI 예보 {fmt_int(d['ai'])}명 · 공식 {fmt_int(d['formula'])}인분</li>"
        for d in fc["days"] if d["mark"])
    rows = "".join(
        f"<tr><td>{d['date'][5:]}({d['weekday']})</td><td>{esc(d['menu'])}</td><td class='r'>{d['actual']}</td>"
        f"<td class='r'>{fmt_int(d['ai'])}</td><td class='r'>{fmt_int(d['formula'])}</td></tr>" for d in fc["days"])
    p0, p1 = fc["test_period"]
    return f"""
<section id="scorecard">
  <h2>예보 성적표</h2>
  <p class="lead">{TEST_START} 전 {fc['train_days']}일로 배우고, 그 뒤 {fc['test_days']}일({p0} – {p1})로 시험했습니다. 시험 기간은 배울 때 쓰지 않았습니다.</p>
  <div class="models">{model_cards}
  </div>
  <p class="say"><b>{esc(chosen)}</b>가 {esc(other)}보다 하루 평균 {r1(fc['scores'][other] - fc['scores'][chosen])}인분 덜 틀려 '우리 예보관'으로 골랐습니다.
  복잡한 쪽이 늘 이기지는 않는다 — 시험으로 고른다. (예보관 설정은 모두 같은 결과를 보려고 고정)</p>

  <article class="card wide" style="margin-top:16px">
    <span class="no">시험 {fc['test_days']}일 — 실제 · 우리 예보관({esc(chosen)}) · 영양사님 공식</span>
    <div class="chart" style="height:300px"><canvas id="testline" aria-label="시험 기간 실제 식수와 예보 비교"></canvas></div>
    <ul class="marks">{marks}</ul>
    <details><summary>표로 보기</summary><table><tr><th>날짜</th><th>메뉴</th><th class="r">실제</th><th class="r">AI 예보</th><th class="r">공식</th></tr>{rows}</table></details>
  </article>

  <div class="grid" style="margin-top:16px">{cmp_cards}
  </div>
  <p class="foot">AI 준비 = 우리 예보관의 예보 + {BUFFER}인분, 영양사님 준비 = 공식(그날 전 같은 요일 4번의 평균 × 돈가스 · 카레 1.1 / 샐러드 0.9 / 나머지 1.0).
  남은 밥 = 준비 − 실제, 모자란 밥 = 실제 − 준비(0보다 작으면 0). 1인분 원가 {COST:,}원(가정).</p>
</section>"""


SCORE_CSS = f"""
.models {{ display:grid; gap:12px; grid-template-columns:repeat(auto-fit, minmax(min(100%, 220px), 1fr)); margin-bottom:12px; }}
.mcard {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px; }}
.mcard.picked {{ border:2px solid var(--accent); }}
.mcard .mname {{ display:block; font-weight:700; }}
.mcard b {{ display:block; font-size:32px; line-height:1.2; font-variant-numeric:tabular-nums; }}
.mcard b small {{ font-size:15px; font-weight:400; margin-left:4px; color:var(--sub); }}
.mcard .msub {{ font-size:14px; color:var(--sub); }}
.mcard.picked .msub {{ color:var(--accent); font-weight:700; }}
.vs {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
.vs > div {{ min-width:0; }}
.vs .who {{ display:block; font-size:14px; color:var(--sub); }}
.vs b {{ display:block; font-size:28px; line-height:1.2; font-variant-numeric:tabular-nums; }}
.vs .unit {{ font-size:14px; color:var(--sub); }}
.marks {{ margin:0; padding-left:18px; font-size:15px; }}
.marks li {{ margin:2px 0; }}
"""


def build_html(df: pd.DataFrame, bc: dict, fc: dict, nw: dict) -> str:
    start, end = df["날짜"].min(), df["날짜"].max()
    cards_html, charts = [], []
    for c in bc["cards"]:
        cid = f"belief{c['no']}"
        if c["kind"] == "menu":
            cards_html.append(menu_card(c, cid))
            colors = [ACCENT if l == "돈가스" else GRAY_LIGHT for l in c["labels"]]
            charts.append({"id": cid, "type": "menu", "labels": c["labels"], "values": c["values"], "colors": colors})
        else:
            cards_html.append(pair_card(c, cid))
            charts.append({"id": cid, "type": "pair", "labels": c["labels"], "values": c["values"],
                           "colors": [ACCENT, GRAY_LIGHT]})
    p = bc["payday"]
    cards_html.append(pair_card(p, "payday"))
    charts.append({"id": "payday", "type": "pair", "labels": p["labels"], "values": p["values"],
                   "colors": [ACCENT, GRAY_LIGHT]})

    test_line = {
        "labels": [f"{d['date'][5:].replace('-', '/')}({d['weekday']})" for d in fc["days"]],
        "actual": [d["actual"] for d in fc["days"]],
        "ai": [d["ai"] for d in fc["days"]],
        "formula": [d["formula"] for d in fc["days"]],
        "marks": [d["date"][5:].replace("-", "/") if d["mark"] else "" for d in fc["days"]],
        "chosen": fc["chosen"],
    }
    data = {"period": [start, end], "threshold": THRESHOLD, "beliefs": bc["cards"], "payday": p, "charts": charts,
            "test": {k: v for k, v in fc.items() if k not in ("features", "model", "models", "days")},
            "test_line": test_line, "next_week": nw}
    data_json = json.dumps(data, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>한빛식당 밥 예보</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>{CSS}{WEEK_CSS}{SCORE_CSS}</style>
</head>
<body>
<div class="wrap">
<header id="head">
  <h1>한빛식당 밥 예보</h1>
  <p>(가상) 한빛정밀(주) 본사 구내식당 · 기록 기간 {start} – {end} · 만든 사람 총무팀 최 대리(가상)</p>
</header>
{week_section(nw)}
{scorecard_section(fc)}

<section id="beliefs">
  <h2>영양사님 감 검증</h2>
  <p class="lead">출근 인원이 다른 날도 견줄 수 있게 '출근 100명당 식수'(식수 ÷ 출근예정 × 100)로 비교했습니다.
  행사가 없고 월급날이 아닌 날 {bc['base_days']}일만 썼습니다. 100명당 {THRESHOLD:g}명 이상 차이 나면 '차이 있음'으로 봅니다(사람이 정한 선).</p>
  <div class="grid">{''.join(cards_html)}
  </div>
  <p class="foot">배지: 맞음 = 믿음대로 2명 이상 차이 · 반만 = 차이 2명 안쪽 · 틀림 = 믿음과 반대로 2명 이상 차이. 숫자는 소수 첫째 자리까지 반올림했습니다.</p>
</section>
</div>

<script type="application/json" id="page-data">{data_json}</script>
<script>
(function () {{
  const DATA = JSON.parse(document.getElementById('page-data').textContent);
  if (!window.Chart) return;
  Chart.defaults.font.family = "'Noto Sans KR', sans-serif";
  Chart.defaults.font.size = 14;
  Chart.defaults.color = '#5b6470';
  DATA.charts.forEach(function (c) {{
    const el = document.getElementById(c.id);
    if (!el) return;
    const max = Math.max.apply(null, c.values);
    new Chart(el, {{
      type: 'bar',
      data: {{ labels: c.labels, datasets: [{{ data: c.values, backgroundColor: c.colors,
               borderRadius: 4, borderSkipped: 'start', barThickness: c.type === 'menu' ? 18 : 22 }}] }},
      options: {{
        indexAxis: 'y', responsive: true, maintainAspectRatio: false, animation: false,
        plugins: {{ legend: {{ display: false }},
          tooltip: {{ callbacks: {{ label: function (ctx) {{ return '100명당 ' + ctx.parsed.x + '명'; }} }} }} }},
        scales: {{
          x: {{ min: 0, suggestedMax: Math.ceil(max / 10) * 10, grid: {{ color: '#eceef1' }}, border: {{ display: false }} }},
          y: {{ grid: {{ display: false }}, border: {{ display: false }} }}
        }}
      }}
    }});
  }});

  // 예보 성적표 — 시험 기간 선 그래프
  const T = DATA.test_line;
  const markLines = {{
    id: 'markLines',
    afterDatasetsDraw: function (chart) {{
      const ctx = chart.ctx, x = chart.scales.x, area = chart.chartArea;
      ctx.save();
      T.marks.forEach(function (m, i) {{
        if (!m) return;
        const px = x.getPixelForValue(i);
        ctx.strokeStyle = '{WARN}'; ctx.setLineDash([4, 4]); ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(px, area.top); ctx.lineTo(px, area.bottom); ctx.stroke();
        ctx.setLineDash([]); ctx.fillStyle = '{WARN}'; ctx.font = "700 14px 'Noto Sans KR', sans-serif";
        ctx.textAlign = px > area.right - 40 ? 'right' : 'left';
        ctx.fillText(m, px + (ctx.textAlign === 'left' ? 4 : -4), area.top + 14);
      }});
      ctx.restore();
    }}
  }};
  const lineEl = document.getElementById('testline');
  if (lineEl) new Chart(lineEl, {{
    type: 'line',
    data: {{ labels: T.labels, datasets: [
      {{ label: '실제', data: T.actual, borderColor: '#1c2026', backgroundColor: '#1c2026', borderWidth: 2, pointRadius: 3 }},
      {{ label: '우리 예보관(' + T.chosen + ')', data: T.ai, borderColor: '{ACCENT}', backgroundColor: '{ACCENT}', borderWidth: 2, pointRadius: 3 }},
      {{ label: '영양사님 공식', data: T.formula, borderColor: '{GRAY}', backgroundColor: '{GRAY}', borderWidth: 2, borderDash: [6, 4], pointRadius: 3 }}
    ] }},
    options: {{
      responsive: true, maintainAspectRatio: false, animation: false,
      interaction: {{ mode: 'index', intersect: false }},
      plugins: {{ legend: {{ position: 'bottom', labels: {{ boxWidth: 14, boxHeight: 2 }} }},
        tooltip: {{ callbacks: {{ label: function (c) {{ return c.dataset.label + ' ' + Math.round(c.parsed.y) + '명'; }} }} }} }},
      scales: {{
        x: {{ grid: {{ display: false }}, ticks: {{ maxRotation: 0, autoSkip: true, autoSkipPadding: 8 }} }},
        y: {{ grid: {{ color: '#eceef1' }}, border: {{ display: false }} }}
      }}
    }},
    plugins: [markLines]
  }});
}})();
</script>
</body>
</html>
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    df = load()
    bc = belief_check(df)
    fc = forecast_test(df)
    nw = next_week(df, fc, bc)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_html(df, bc, fc, nw), encoding="utf-8")

    print(f"[다음 주 예보] 우리 예보관: {nw['model']}")
    for d in nw["days"]:
        print(f"  {d['date']}({d['weekday']}) {d['menu']}: 예보 {d['forecast']}명(원값 {d['raw']}) · 준비 {d['prep']}인분 · "
              f"공식 {d['formula']}인분{' · ' + d['tag'] if d['tag'] else ''}")
        print(f"    {d['comment']}")

    print("[예보 성적표]")
    print("  시험 성적(하루 평균 몇 인분 차이): " + " · ".join(f"{k} {v}" for k, v in fc["scores"].items())
          + f" → 우리 예보관: {fc['chosen']}")
    for d in fc["days"]:
        if d["mark"]:
            print(f"  {d['date']} {d['mark']}: 실제 {d['actual']} · AI 예보 {d['ai']} · 공식 {d['formula']}")
    a, f = fc["ai"], fc["formula"]
    print(f"  하루 평균 차이: AI {fc['mae']['ai']} · 공식 {fc['mae']['formula']}")
    print(f"  남은 밥: AI {fmt_int(a['left'])}인분({fmt_int(a['left_won'])}원) · 공식 {fmt_int(f['left'])}인분({fmt_int(f['left_won'])}원)")
    print(f"  모자란 밥: AI {fmt_int(a['short'])}인분 {a['short_days']}일 · 공식 {fmt_int(f['short'])}인분 {f['short_days']}일")
    print("[영양사님 감 검증]")

    print(f"기준 날(행사 없음 · 월급날 아님): {bc['base_days']}일")
    for c in bc["cards"]:
        if c["kind"] == "menu":
            ranks = " · ".join(f"{l} {v}" for l, v in zip(c["labels"], c["values"]))
            print(f"믿음 3: {ranks} → {c['verdict']}")
        else:
            extra = f" ({c['note']})" if c.get("note") else ""
            print(f"믿음 {c['no']}: {c['labels'][0]} {c['values'][0]} vs {c['labels'][1]} {c['values'][1]} → {c['verdict']}{extra}")
    p = bc["payday"]
    print(f"월급날: {p['values'][0]} ({p['days'][0]}일) vs 보통 날 {p['values'][1]} ({p['days'][1]}일) → {p['finding']}")
    print(f"→ {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
