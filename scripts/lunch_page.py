"""한빛식당 밥 예보 페이지 — workbench/day3/outputs/hanbit_lunch.html 을 계산해서 쓴다.

입력: workbench/day3/outputs/lunch_clean.csv · labs/day3/lab-c/nutritionist_memo.md (읽기만)
출력: workbench/day3/outputs/hanbit_lunch.html (파일 하나 · 데이터는 페이지 안 JSON · fetch 없음)
실행: uv run python scripts/lunch_page.py

구역(위→아래): 머리 → 영양사님 감 검증
같은 입력이면 같은 페이지가 나온다(시각 · 난수 없음).
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "workbench/day3/outputs/lunch_clean.csv"
MEMO = ROOT / "labs/day3/lab-c/nutritionist_memo.md"
OUT = ROOT / "workbench/day3/outputs/hanbit_lunch.html"

THRESHOLD = 2.0  # 100명당 2명 — 사람이 정한 선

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


def build_html(df: pd.DataFrame, bc: dict) -> str:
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

    data = {"period": [start, end], "threshold": THRESHOLD, "beliefs": bc["cards"], "payday": p, "charts": charts}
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
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header id="head">
  <h1>한빛식당 밥 예보</h1>
  <p>(가상) 한빛정밀(주) 본사 구내식당 · 기록 기간 {start} – {end} · 만든 사람 총무팀 최 대리(가상)</p>
</header>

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
}})();
</script>
</body>
</html>
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    df = load()
    bc = belief_check(df)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_html(df, bc), encoding="utf-8")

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
