"""design.md 토큰의 글자/바탕 대비(WCAG 2.x 상대 휘도)를 계산한다.

실행: uv run python scripts/design_contrast.py
"""

COLORS = {
    "bg": "#F6F6F4",
    "surface": "#FFFFFF",
    "border": "#E2E2DE",
    "text": "#1B1B1A",
    "muted": "#5E5E59",
    "accent": "#0E5A6B",
    "grade_s": "#1B7340",
    "grade_a": "#5C6E12",
    "grade_b": "#9A5600",
    "grade_c": "#B3261E",
    "on_grade": "#FFFFFF",
}

PAIRS = [
    ("본문 글자", "text", "bg"),
    ("본문 글자", "text", "surface"),
    ("보조 글자", "muted", "bg"),
    ("보조 글자", "muted", "surface"),
    ("강조(링크 · 슬라이더 값)", "accent", "surface"),
    ("강조(링크 · 슬라이더 값)", "accent", "bg"),
    ("등급 라벨 S", "on_grade", "grade_s"),
    ("등급 라벨 A", "on_grade", "grade_a"),
    ("등급 라벨 B", "on_grade", "grade_b"),
    ("등급 라벨 C", "on_grade", "grade_c"),
]


def lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(fg: str, bg: str) -> float:
    a, b = sorted([lum(fg), lum(bg)], reverse=True)
    return (a + 0.05) / (b + 0.05)


if __name__ == "__main__":
    print("| 쓰는 곳 | 글자 | 바탕 | 대비 | 4.5 이상 |")
    print("|---|---|---|---:|---|")
    for name, fg, bg in PAIRS:
        r = ratio(COLORS[fg], COLORS[bg])
        ok = "예" if r >= 4.5 else "아니오"
        print(f"| {name} | `{fg}` {COLORS[fg]} | `{bg}` {COLORS[bg]} | {r:.2f} : 1 | {ok} |")
