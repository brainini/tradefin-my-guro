"""바이어 리스크 보드 v1 — CSV를 읽어 계산하고 HTML 한 장을 쓴다.

입력: labs/day3/lab-d/buyer_board.csv (읽기만)
출력: workbench/day3/outputs/buyer_board.html
실행: uv run python scripts/board_page.py

같은 입력이면 같은 결과가 나온다. 모양 값은 맨 위 TOKENS(= workbench/day3/outputs/design.md)만 쓴다.
"""

import json
import sys
from pathlib import Path

import pandas as pd

# ── design.md 토큰(이 dict 한 곳에서만 모양 값을 정한다) ──────────────────────
TOKENS = {
    # 색 6개
    "bg": "#F6F6F4",
    "surface": "#FFFFFF",
    "border": "#E2E2DE",
    "text": "#1B1B1A",
    "muted": "#5E5E59",
    "accent": "#0E5A6B",
    # 등급 색 4개 + 라벨 글자
    "grade-s": "#1B7340",
    "grade-a": "#5C6E12",
    "grade-b": "#9A5600",
    "grade-c": "#B3261E",
    "on-grade": "#FFFFFF",
    # 글꼴
    "font": "'Noto Sans KR', sans-serif",
    # 글자 크기 6단계
    "fs-xs": "12px",
    "fs-sm": "14px",
    "fs-md": "16px",
    "fs-lg": "20px",
    "fs-xl": "28px",
    "fs-2xl": "40px",
    # 간격(4의 배수)
    "sp-1": "4px",
    "sp-2": "8px",
    "sp-3": "12px",
    "sp-4": "16px",
    "sp-6": "24px",
    "sp-8": "32px",
    "sp-12": "48px",
    # 모서리 · 그림자
    "radius-sm": "4px",
    "radius-md": "8px",
    "shadow": "none",
    # 선 · 레이아웃
    "line": "1px",
    "page-max": "1200px",
}
BP_MOBILE = "600px"  # design.md 2-7 bp-mobile (미디어 쿼리용 상수)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "labs/day3/lab-d/buyer_board.csv"
OUT = ROOT / "workbench/day3/outputs/buyer_board.html"

BASE_LINE = 17  # 처음 위험 선(%)
AS_OF = "2026-09-30"

COUNTRY_KO = {
    "ARE": "아랍에미리트", "BRA": "브라질", "CHN": "중국", "DEU": "독일",
    "EGY": "이집트", "GBR": "영국", "IDN": "인도네시아", "IND": "인도",
    "JPN": "일본", "MEX": "멕시코", "MYS": "말레이시아", "NGA": "나이지리아",
    "NLD": "네덜란드", "POL": "폴란드", "SAU": "사우디아라비아", "THA": "태국",
    "TUR": "튀르키예", "TWN": "대만", "USA": "미국", "VNM": "베트남",
}


def grade_of(pd_bp: int, line_pct: int) -> str:
    """등급 규칙(C부터 검사). 소수 오차를 피하려고 정수(bp)로 비교한다. JS의 gradeOf와 같은 식."""
    t = line_pct * 100
    if pd_bp >= t:
        return "C"
    if 2 * pd_bp >= t:
        return "B"
    if 4 * pd_bp >= t:
        return "A"
    return "S"


def clean(v):
    """pandas 빈칸(NaN) → None(JSON null), numpy 수 → 파이썬 수."""
    if pd.isna(v):
        return None
    if hasattr(v, "item"):
        return v.item()
    return v


def load() -> pd.DataFrame:
    df = pd.read_csv(SRC, encoding="utf-8-sig")
    unknown = sorted(set(df["country_code"]) - set(COUNTRY_KO))
    if unknown:
        sys.exit(f"한글 이름이 없는 country_code: {unknown} — 확인 필요")
    df["pd_bp"] = (df["pd_30d"] * 10000).round().astype(int)
    df["grade17"] = df["pd_bp"].map(lambda b: grade_of(b, BASE_LINE))
    return df


def report(df: pd.DataFrame) -> None:
    match = int((df["grade17"] == df["grade"]).sum())
    print(f"grade 열 일치(17% 규칙): {match}/{len(df)}")
    if match != len(df):
        print(df.loc[df["grade17"] != df["grade"], ["buyer_id", "pd_30d", "grade", "grade17"]].to_string())
    counts = df["grade17"].value_counts().reindex(list("SABC"), fill_value=0)
    print("등급별 곳 수:", " · ".join(f"{g} {n}" for g, n in counts.items()))
    total = int(df["open_ar_usd"].sum())
    c_ar = int(df.loc[df["grade17"] == "C", "open_ar_usd"].sum())
    print(f"C등급 채권: ${c_ar:,} / 전체 채권: ${total:,} ({c_ar / total * 100:.1f}%)")
    od = df[df["overdue_usd"] > 0]
    print(f"연체 금액: ${int(od['overdue_usd'].sum()):,} ({len(od)}곳)")


def page_data(df: pd.DataFrame) -> list[dict]:
    rows = []
    for r in df.sort_values("buyer_id").itertuples(index=False):
        rows.append({
            "id": r.buyer_id,
            "name": clean(r.buyer_name),
            "country": COUNTRY_KO[r.country_code],
            "region": clean(r.region),
            "ar": clean(r.open_ar_usd),
            "overdue": clean(r.overdue_usd),
            "pd_bp": int(r.pd_bp),
            "signal": clean(r.signal_1),
        })
    return rows


CSS = """
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0; background: var(--bg); color: var(--text);
  font-family: var(--font); font-size: var(--fs-md); line-height: 1.5;
  word-break: keep-all; overflow-wrap: break-word;
}
.page { max-width: var(--page-max); margin: 0 auto; padding: var(--sp-12) var(--sp-6); }
section { margin-top: var(--sp-12); }
h1 { margin: 0; font-size: var(--fs-xl); font-weight: 700; color: var(--text); }
h2 { margin: 0 0 var(--sp-4); font-size: var(--fs-lg); font-weight: 700; color: var(--text); }
p { margin: 0; }
.num { font-variant-numeric: tabular-nums; white-space: nowrap; text-align: right; }
.muted { color: var(--muted); }
.card {
  background: var(--surface); border: var(--line) solid var(--border);
  border-radius: var(--radius-md); box-shadow: var(--shadow); padding: var(--sp-6);
}

/* 1 머리 */
.head { display: flex; justify-content: space-between; align-items: baseline; gap: var(--sp-4); flex-wrap: wrap; }
.head .asof { font-size: var(--fs-sm); color: var(--muted); white-space: nowrap; }
.head-sub { margin-top: var(--sp-1); font-size: var(--fs-sm); color: var(--muted); }

/* 2 KPI */
.kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--sp-6); margin-top: var(--sp-8); }
.kpi .label { font-size: var(--fs-sm); color: var(--muted); }
.kpi .value {
  margin-top: var(--sp-1); font-size: var(--fs-2xl); font-weight: 700; color: var(--text);
  font-variant-numeric: tabular-nums; white-space: nowrap; overflow: hidden; line-height: 1.2;
}
.kpi .sub { margin-top: var(--sp-1); font-size: var(--fs-sm); color: var(--muted); white-space: nowrap; }

/* 3·4 등급 분포 + 슬라이더 */
.split { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: var(--sp-6); }
.gbar { display: flex; height: var(--sp-6); border-radius: var(--radius-sm); overflow: hidden; background: var(--border); }
.gbar span { display: block; height: 100%; }
.legend { list-style: none; margin: var(--sp-4) 0 0; padding: 0; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sp-3) var(--sp-6); }
.legend li { display: flex; align-items: center; gap: var(--sp-2); min-width: 0; }
.legend .cnt { color: var(--text); font-size: var(--fs-sm); }
.legend .amt { margin-left: auto; font-size: var(--fs-sm); color: var(--text); }
.chip {
  display: inline-block; min-width: var(--sp-6); padding: 0 var(--sp-2); border-radius: var(--radius-sm);
  font-size: var(--fs-sm); font-weight: 700; color: var(--on-grade); text-align: center; line-height: 1.5;
}
.g-S { background: var(--grade-s); } .g-A { background: var(--grade-a); }
.g-B { background: var(--grade-b); } .g-C { background: var(--grade-c); }
.slider-label { display: flex; justify-content: space-between; align-items: baseline; font-size: var(--fs-sm); color: var(--muted); }
.slider-label .now { font-size: var(--fs-lg); font-weight: 700; color: var(--accent); }
input[type=range] { width: 100%; margin: var(--sp-4) 0 var(--sp-1); accent-color: var(--accent); }
input[type=range]:focus-visible { outline: var(--line) solid var(--accent); outline-offset: var(--sp-1); }
.ends { display: flex; justify-content: space-between; font-size: var(--fs-xs); color: var(--muted); }
.delta { margin-top: var(--sp-4); font-size: var(--fs-sm); color: var(--text); font-variant-numeric: tabular-nums; }
.rule { margin-top: var(--sp-2); font-size: var(--fs-xs); color: var(--muted); }

/* 5 위험 상위 10 */
table { width: 100%; border-collapse: collapse; font-size: var(--fs-sm); }
th { text-align: left; font-size: var(--fs-xs); font-weight: 500; color: var(--muted); padding: var(--sp-2) var(--sp-3); border-bottom: var(--line) solid var(--border); white-space: nowrap; }
td { padding: var(--sp-3); border-bottom: var(--line) solid var(--border); color: var(--text); vertical-align: top; }
th.num, td.num { text-align: right; }
tbody tr:last-child td { border-bottom: none; }
.top-cards { display: none; list-style: none; margin: 0; padding: 0; }
.top-cards li { padding: var(--sp-4) 0; border-bottom: var(--line) solid var(--border); }
.top-cards li:last-child { border-bottom: none; }
.tc-row { display: flex; align-items: baseline; gap: var(--sp-2); }
.tc-name { font-weight: 700; color: var(--text); min-width: 0; }
.tc-score { margin-left: auto; font-weight: 700; color: var(--text); }
.tc-meta { margin-top: var(--sp-1); display: flex; flex-wrap: wrap; gap: var(--sp-1) var(--sp-4); font-size: var(--fs-sm); color: var(--muted); }
.tc-meta b { color: var(--text); font-weight: 500; }
.tc-signal { margin-top: var(--sp-1); font-size: var(--fs-sm); color: var(--text); }

/* 6 지역별 채권 */
.regions { list-style: none; margin: 0; padding: 0; display: grid; gap: var(--sp-4); }
.region { display: grid; grid-template-columns: minmax(0, 8em) minmax(0, 1fr) auto; gap: var(--sp-4); align-items: center; }
.region .rname { font-size: var(--fs-sm); color: var(--text); }
.region .track { height: var(--sp-4); }
.region .tot { display: flex; height: 100%; background: var(--border); border-radius: var(--radius-sm); overflow: hidden; }
.region .cpart { height: 100%; background: var(--grade-c); }
.region .rnum { font-size: var(--fs-sm); color: var(--text); }
.region .rnum .muted { font-size: var(--fs-xs); }
.rlegend { margin-top: var(--sp-4); display: flex; gap: var(--sp-4); flex-wrap: wrap; font-size: var(--fs-xs); color: var(--muted); }
.sw { display: inline-block; width: var(--sp-3); height: var(--sp-3); border-radius: var(--radius-sm); vertical-align: middle; margin-right: var(--sp-1); }

/* 7 바닥글 */
footer { margin-top: var(--sp-12); padding-top: var(--sp-4); border-top: var(--line) solid var(--border); font-size: var(--fs-xs); color: var(--muted); }

/* 휴대폰 */
@media (max-width: BP_MOBILE) {
  .page { padding: var(--sp-8) var(--sp-4); }
  section { margin-top: var(--sp-8); }
  .card { padding: var(--sp-4); }
  .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sp-3); margin-top: var(--sp-6); }
  .kpi .value { font-size: var(--fs-xl); }
  .kpi .sub { white-space: normal; }
  .split { grid-template-columns: minmax(0, 1fr); gap: var(--sp-4); }
  .legend { grid-template-columns: minmax(0, 1fr); }
  .top-table { display: none; }
  .top-cards { display: block; }
  .region { grid-template-columns: minmax(0, 1fr) auto; gap: var(--sp-1) var(--sp-3); }
  .region .track { grid-column: 1 / -1; order: 3; }
}
"""

JS = r"""
(function () {
  const DATA = JSON.parse(document.getElementById('board-data').textContent);
  const BASE = __BASE__;
  const GRADES = ['S', 'A', 'B', 'C'];
  const $ = (id) => document.getElementById(id);

  function gradeOf(bp, line) {           // board_page.py의 grade_of와 같은 식(C부터 검사)
    const t = line * 100;
    if (bp >= t) return 'C';
    if (2 * bp >= t) return 'B';
    if (4 * bp >= t) return 'A';
    return 'S';
  }
  const money = (n) => (n == null ? '–' : '$' + Math.round(n).toLocaleString('en-US'));
  const pct1 = (x) => (Math.round(x * 10) / 10).toFixed(1) + '%';
  const score = (bp) => (Math.round(bp / 10) / 10).toFixed(1) + '%';
  const signed = (n, f) => (n > 0 ? '+' : n < 0 ? '−' : '+') + f(Math.abs(n));
  const esc = (s) => String(s == null ? '–' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const chip = (g) => '<span class="chip g-' + g + '">' + g + '</span>';

  const TOTAL_AR = DATA.reduce((s, r) => s + (r.ar || 0), 0);
  const OD = DATA.filter((r) => (r.overdue || 0) > 0);
  const TOP10 = DATA.slice().sort((a, b) => b.pd_bp - a.pd_bp || (a.id < b.id ? -1 : 1)).slice(0, 10);
  const REGIONS = (function () {
    const m = new Map();
    DATA.forEach((r) => m.set(r.region, (m.get(r.region) || 0) + (r.ar || 0)));
    return Array.from(m, ([name, ar]) => ({ name, ar })).sort((a, b) => b.ar - a.ar || (a.name < b.name ? -1 : 1));
  })();

  function cStats(line) {
    let n = 0, ar = 0;
    DATA.forEach((r) => { if (gradeOf(r.pd_bp, line) === 'C') { n++; ar += r.ar || 0; } });
    return { n, ar };
  }
  const BASE_C = cStats(BASE);

  // 고정 KPI(선과 무관)
  $('k-total').textContent = money(TOTAL_AR);
  $('k-total-sub').textContent = DATA.length + '곳';
  $('k-od').textContent = money(OD.reduce((s, r) => s + r.overdue, 0));
  $('k-od-sub').textContent = '연체 있는 곳 ' + OD.length + '곳';

  function render(line) {
    const g = {}; GRADES.forEach((k) => (g[k] = { n: 0, ar: 0 }));
    const regionC = new Map();
    DATA.forEach((r) => {
      const k = gradeOf(r.pd_bp, line);
      g[k].n++; g[k].ar += r.ar || 0;
      if (k === 'C') regionC.set(r.region, (regionC.get(r.region) || 0) + (r.ar || 0));
    });

    // 2 KPI
    $('k-c').textContent = g.C.n + '곳';
    $('k-c-sub').textContent = '위험 선 ' + line + '% 이상';
    $('k-car').textContent = money(g.C.ar);
    $('k-car-sub').textContent = '전체 채권의 ' + pct1(TOTAL_AR ? g.C.ar / TOTAL_AR * 100 : 0);

    // 3 등급 분포
    $('gbar').innerHTML = GRADES.map((k) =>
      '<span class="g-' + k + '" style="width:' + (TOTAL_AR ? (g[k].ar / TOTAL_AR * 100) : 0).toFixed(3) + '%"></span>').join('');
    $('gbar').setAttribute('aria-label', GRADES.map((k) => k + '등급 ' + g[k].n + '곳 ' + money(g[k].ar)).join(', '));
    $('legend').innerHTML = GRADES.map((k) =>
      '<li>' + chip(k) + '<span class="cnt num">' + g[k].n + '곳</span><span class="amt num">' + money(g[k].ar) + '</span></li>').join('');

    // 4 슬라이더 문구
    $('line-now').textContent = line + '%';
    $('delta').textContent = '처음 ' + BASE + '%보다 C등급 ' + signed(g.C.n - BASE_C.n, (x) => x + '곳') + ' · ' + signed(g.C.ar - BASE_C.ar, money);
    $('rule').textContent = '위험 점수가 ' + line + '% 이상이면 C · ' + (line / 2) + '% 이상 B · ' + (line / 4) + '% 이상 A · 나머지 S';

    // 5 위험 상위 10
    $('top-body').innerHTML = TOP10.map((r) => {
      const k = gradeOf(r.pd_bp, line);
      return '<tr><td>' + esc(r.name) + '</td><td>' + esc(r.country) + '</td><td>' + chip(k) + '</td>' +
        '<td class="num">' + score(r.pd_bp) + '</td><td class="num">' + money(r.ar) + '</td><td class="num">' + money(r.overdue) + '</td>' +
        '<td>' + esc(r.signal) + '</td></tr>';
    }).join('');
    $('top-cards').innerHTML = TOP10.map((r) => {
      const k = gradeOf(r.pd_bp, line);
      return '<li><div class="tc-row">' + chip(k) + '<span class="tc-name">' + esc(r.name) + '</span><span class="tc-score num">' + score(r.pd_bp) + '</span></div>' +
        '<div class="tc-meta"><span>' + esc(r.country) + '</span><span>채권 <b class="num">' + money(r.ar) + '</b></span><span>연체 <b class="num">' + money(r.overdue) + '</b></span></div>' +
        '<p class="tc-signal">' + esc(r.signal) + '</p></li>';
    }).join('');

    // 6 지역별 채권
    const maxAr = REGIONS.length ? REGIONS[0].ar : 0;
    $('regions').innerHTML = REGIONS.map((x) => {
      const c = regionC.get(x.name) || 0;
      const w = maxAr ? x.ar / maxAr * 100 : 0;
      const cw = x.ar ? c / x.ar * 100 : 0;
      return '<li class="region"><span class="rname">' + esc(x.name) + '</span>' +
        '<div class="track"><div class="tot" style="width:' + w.toFixed(3) + '%"><div class="cpart" style="width:' + cw.toFixed(3) + '%"></div></div></div>' +
        '<span class="rnum num">' + money(x.ar) + ' <span class="muted">C ' + money(c) + '</span></span></li>';
    }).join('');

    fitNumbers();
  }

  // 숫자는 한 줄 — 칸보다 넓으면 글자를 한 단계씩 줄인다(토큰 안에서)
  const STEPS = ['var(--fs-2xl)', 'var(--fs-xl)', 'var(--fs-lg)'];
  function fitNumbers() {
    document.querySelectorAll('.kpi .value').forEach((el) => {
      el.style.fontSize = '';
      const start = window.matchMedia('(max-width: __BP__)').matches ? 1 : 0;  // 휴대폰은 fs-xl에서 시작
      for (let i = start; el.scrollWidth > el.clientWidth && i < STEPS.length - 1; ) {
        i++; el.style.fontSize = STEPS[i];
      }
    });
  }

  const slider = $('line');
  slider.addEventListener('input', () => render(Number(slider.value)));
  window.addEventListener('resize', fitNumbers);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitNumbers);
  render(Number(slider.value));
})();
"""

HTML = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>바이어 리스크 한눈에</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap">
<style>
:root {
__ROOT__
}
__CSS__
</style>
</head>
<body>
<main class="page">

  <header>
    <div class="head">
      <h1>바이어 리스크 한눈에</h1>
      <span class="asof">기준일 __ASOF__</span>
    </div>
    <p class="head-sub">(가상) 한빛정밀(주) 바이어 __N__곳 · 합성 데이터</p>
  </header>

  <div class="kpis">
    <div class="card kpi"><p class="label">위험 바이어(C등급)</p><p class="value" id="k-c"></p><p class="sub" id="k-c-sub"></p></div>
    <div class="card kpi"><p class="label">C등급 채권</p><p class="value" id="k-car"></p><p class="sub" id="k-car-sub"></p></div>
    <div class="card kpi"><p class="label">전체 채권</p><p class="value" id="k-total"></p><p class="sub" id="k-total-sub"></p></div>
    <div class="card kpi"><p class="label">연체 금액</p><p class="value" id="k-od"></p><p class="sub" id="k-od-sub"></p></div>
  </div>

  <section class="split" aria-label="등급 분포와 위험 선">
    <div class="card">
      <h2>신호등 등급 분포</h2>
      <div class="gbar" id="gbar" role="img"></div>
      <ul class="legend" id="legend"></ul>
    </div>
    <div class="card">
      <h2>위험 선</h2>
      <label class="slider-label" for="line"><span>위험 점수가 이 선 이상이면 C등급</span><span class="now num" id="line-now"></span></label>
      <input type="range" id="line" min="5" max="30" step="1" value="__BASE__">
      <div class="ends"><span>5%</span><span>30%</span></div>
      <p class="delta" id="delta"></p>
      <p class="rule" id="rule"></p>
    </div>
  </section>

  <section class="card" aria-label="위험 상위 10">
    <h2>위험 상위 10 · 이번 주 전화할 곳</h2>
    <table class="top-table">
      <thead><tr><th>바이어</th><th>나라</th><th>등급</th><th class="num">위험 점수</th><th class="num">채권</th><th class="num">연체</th><th>위험 신호</th></tr></thead>
      <tbody id="top-body"></tbody>
    </table>
    <ul class="top-cards" id="top-cards"></ul>
  </section>

  <section class="card" aria-label="지역별 채권">
    <h2>지역별 채권</h2>
    <ul class="regions" id="regions"></ul>
    <div class="rlegend"><span><i class="sw" style="background:var(--border)"></i>지역 채권 합</span><span><i class="sw" style="background:var(--grade-c)"></i>그중 지금 C등급 몫</span></div>
  </section>

  <footer>(가상) 합성 데이터 · 기준일 __ASOF__ · 위험 점수는 판단을 돕는 값이고 결정은 사람이 합니다</footer>
</main>
<script type="application/json" id="board-data">__DATA__</script>
<script>
__JS__
</script>
</body>
</html>
"""


def build(df: pd.DataFrame) -> str:
    root = "\n".join(f"  --{k}: {v};" for k, v in TOKENS.items())
    data = json.dumps(page_data(df), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (HTML
            .replace("__ROOT__", root)
            .replace("__CSS__", CSS.replace("BP_MOBILE", BP_MOBILE).strip())
            .replace("__JS__", JS.replace("__BASE__", str(BASE_LINE)).replace("__BP__", BP_MOBILE).strip())
            .replace("__DATA__", data)
            .replace("__BASE__", str(BASE_LINE))
            .replace("__ASOF__", AS_OF)
            .replace("__N__", str(len(df))))


def main() -> None:
    df = load()
    report(df)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(df), encoding="utf-8", newline="\n")
    print(f"썼다: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
