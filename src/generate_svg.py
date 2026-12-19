#!/usr/bin/env python3
"""Draw the neofetch-style profile card as two self-contained SVGs.

assets/card-dark.svg (Catppuccin Mocha) and assets/card-light.svg (Latte).
No external fetches, so it renders through GitHub's camo proxy. Every text
segment carries an explicit x so columns stay aligned whatever monospace
font the viewer has.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
ASSETS = HERE.parent / "assets"

MOCHA = {
    "bg": "#1e1e2e", "bar": "#181825", "border": "#313244",
    "fg": "#cdd6f4", "dim": "#a6adc8", "muted": "#6c7086",
    "red": "#f38ba8", "green": "#a6e3a1", "yellow": "#f9e2af", "blue": "#89b4fa",
    "mauve": "#cba6f7", "teal": "#94e2d5", "peach": "#fab387", "pink": "#f5c2e7",
    "art": ["#585b70", "#a6adc8", "#cba6f7"],
}
LATTE = {
    "bg": "#eff1f5", "bar": "#e6e9ef", "border": "#ccd0da",
    "fg": "#4c4f69", "dim": "#6c6f85", "muted": "#9ca0b0",
    "red": "#d20f39", "green": "#40a02b", "yellow": "#df8e1d", "blue": "#1e66f5",
    "mauve": "#8839ef", "teal": "#179299", "peach": "#fe640b", "pink": "#ea76cb",
    "art": ["#bcc0cc", "#6c6f85", "#8839ef"],
}
SWATCH = ["red", "peach", "yellow", "green", "teal", "blue", "mauve", "pink"]

FS = 13
CW = FS * 0.6
LH = round(FS * 1.3)
PAD_X, PAD_TOP, PAD_BOT, TITLE_H = 24, 14, 18, 38
ART_COLS, GAP_COLS, INFO_COLS = 30, 3, 58
TOTAL_COLS = ART_COLS + GAP_COLS + INFO_COLS


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def uptime(created_at):
    s = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    n = datetime.now(timezone.utc)
    y, m, d = n.year - s.year, n.month - s.month, n.day - s.day
    if d < 0:
        m -= 1
        d += 30
    if m < 0:
        y -= 1
        m += 12
    return f"{y} years, {m} months, {d} days"


def build_info(st, P):
    key, val, mut = P["blue"], P["fg"], P["muted"]

    def kv(k, segs):
        if isinstance(segs, str):
            segs = [(segs, val)]
        vlen = sum(len(t) for t, _ in segs)
        ndots = INFO_COLS - len(k) - 1 - vlen - 1
        if ndots < 2:
            return [(k, key), (" ", val)] + segs
        return [(k, key), (" ", val), ("·" * ndots, mut), (" ", val)] + segs

    def rule(label):
        rest = INFO_COLS - 2 - len(label) - 1
        return [("─ ", mut), (label, P["mauve"]), (" ", val), ("─" * rest, mut)]

    rows = []
    head = "anushka@github"
    rows.append([("anushka", P["green"]), ("@", mut), ("github", P["green"]), (" ", val),
                 ("─" * (INFO_COLS - len(head) - 1), mut)])
    rows.append(kv("Host:", "Bengaluru, India"))
    rows.append(kv("Kernel:", "AI systems · agents · RAG · LLM infra"))
    rows.append(kv("Uptime:", uptime(st["created_at"])))
    rows.append(kv("Shell:", [("Python", val), (", ", mut), ("FastAPI", val), (", ", mut), ("React", val)]))
    rows.append(kv("Solver:", "OR-Tools CP-SAT"))
    rows.append(kv("Models:", [("Claude", val), (", ", mut), ("Qwen2.5 (DPO)", val)]))
    rows.append([])
    rows.append(rule("Projects"))
    for r in st["recent"][:4]:
        rows.append(kv(f"{r['name']}:", [(r["pushed_at"], P["dim"])]))
    rows.append([])
    rows.append(rule("Languages"))
    width = INFO_COLS - 2
    bar, used = [], 0
    for i, lang in enumerate(st["languages"][:6]):
        n = max(1, round(lang["pct"] / 100 * width))
        n = min(n, width - used)
        bar.append(("█" * n, P[SWATCH[i % len(SWATCH)]]))
        used += n
    if used < width:
        bar.append(("█" * (width - used), P["border"]))
    rows.append(bar)
    legend, used = [], 0
    for i, lang in enumerate(st["languages"][:4]):
        item = f"{lang['name']} {lang['pct']:.0f}%"
        if used + 2 + len(item) > INFO_COLS:
            break
        legend += [("● ", P[SWATCH[i % len(SWATCH)]]), (item + "  ", P["dim"])]
        used += 2 + len(item) + 2
    rows.append(legend)
    rows.append([])
    rows.append(rule("GitHub"))
    rows.append(kv("Repos:", f"{st['repos']:,}"))
    rows.append(kv("Stars:", [("★ ", P["yellow"]), (f"{st['stars']:,}", P["yellow"])]))
    rows.append(kv("Commits:", f"{st['commits_total']:,}"))
    rows.append(kv("Last 365 days:", f"{st['contributions_last_year']:,} contributions"))
    rows.append(kv("Followers:", f"{st['followers']:,}"))
    return rows


def art_rows(text, P):
    lo, mid, hi = P["art"]
    rows = []
    for line in text.rstrip("\n").split("\n"):
        segs, cur, run = [], None, []
        for ch in line:
            c = None if ch == " " else hi if ch in "◉▪▮>_()" else mid if ch in "─│╭╮╰╯┤├┬┴" else lo
            use = c or cur or lo
            if use != cur and run:
                segs.append(("".join(run), cur))
                run = []
            cur = use
            run.append(ch)
        if run:
            segs.append(("".join(run), cur))
        rows.append(segs)
    return rows


def text_el(x, y, segs):
    parts, col = [], 0
    for t, color in segs:
        if t:
            parts.append(f'<tspan x="{x + col * CW:.1f}" fill="{color}">{esc(t)}</tspan>')
        col += len(t)
    return f'<text y="{y:.1f}" class="t">{"".join(parts)}</text>' if parts else ""


def render(P, st, art_text):
    info = build_info(st, P)
    art = art_rows(art_text, P)
    body_rows = max(len(art), len(info) + 3)
    width = round(PAD_X * 2 + TOTAL_COLS * CW)
    height = round(TITLE_H + PAD_TOP + body_rows * LH + PAD_BOT)
    info_x = PAD_X + (ART_COLS + GAP_COLS) * CW
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
         f'viewBox="0 0 {width} {height}" role="img" aria-label="neofetch-style profile card for Anushka Rajput">',
         f"<style>.t{{font-family:'Fira Code','JetBrains Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace;"
         f"font-size:{FS}px;white-space:pre;}}</style>",
         f'<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="12" fill="{P["bg"]}" stroke="{P["border"]}" stroke-width="1.5"/>',
         f'<clipPath id="w"><rect x="1" y="1" width="{width-2}" height="{height-2}" rx="12"/></clipPath>',
         f'<g clip-path="url(#w)"><rect x="0" y="0" width="{width}" height="{TITLE_H}" fill="{P["bar"]}"/></g>']
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        o.append(f'<circle cx="{24 + i * 20}" cy="{TITLE_H / 2}" r="6" fill="{c}"/>')
    title = "anushka@github: ~"
    o.append(f'<text y="{TITLE_H / 2 + FS * 0.36}" class="t"><tspan x="{width / 2 - len(title) * CW / 2:.1f}" fill="{P["muted"]}">{esc(title)}</tspan></text>')
    y0 = TITLE_H + PAD_TOP + LH
    art_y0 = y0 + max(0, (body_rows - len(art)) // 2) * LH
    for i, s in enumerate(art):
        if s:
            o.append(text_el(PAD_X, art_y0 + i * LH, s))
    for i, s in enumerate(info):
        if s:
            o.append(text_el(info_x, y0 + i * LH, s))
    sw, sh, sy = CW * 3, LH * 0.8, y0 + (len(info) + 1) * LH - FS
    for j, name in enumerate(SWATCH):
        o.append(f'<rect x="{info_x + j * sw:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{sh:.1f}" fill="{P[name]}"/>')
    stamp = "refreshed " + st["fetched_at"][:10]
    o.append(f'<text y="{height - 8}" class="t"><tspan x="{width - PAD_X - len(stamp) * CW:.1f}" fill="{P["muted"]}">{stamp}</tspan></text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    st = json.loads((HERE / "stats.json").read_text())
    art = (HERE / "art" / "logo.txt").read_text()
    ASSETS.mkdir(exist_ok=True)
    for P, name in ((MOCHA, "dark"), (LATTE, "light")):
        svg = render(P, st, art)
        (ASSETS / f"card-{name}.svg").write_text(svg)
        print(f"card-{name}.svg: {len(svg):,} bytes")


if __name__ == "__main__":
    main()
