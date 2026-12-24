"""HTML and CSS pieces of the dashboard (header, KPI cards, insight boxes).

Colours use semi-transparent greys and inherit the text colour, so the same HTML reads
well in Streamlit's light and dark themes. Animations are plain CSS: cards rise in one
after another, sparklines draw themselves, the header gradient drifts slowly.
"""
from __future__ import annotations

from html import escape

CSS = """
<style>
@keyframes rise {from {opacity: 0; transform: translateY(14px);} to {opacity: 1; transform: none;}}
@keyframes draw {to {stroke-dashoffset: 0;}}
@keyframes drift {0% {background-position: 0% 50%;} 50% {background-position: 100% 50%;} 100% {background-position: 0% 50%;}}
@keyframes pulse {0%, 100% {opacity: 1;} 50% {opacity: .35;}}

.block-container {padding-top: 2rem; max-width: 1400px;}

.hero {
  border-radius: 20px; padding: 26px 30px; margin-bottom: 18px; color: #fff;
  background: linear-gradient(120deg, #3B4CF5, #7A5CFF, #B061FF, #4F8BFF);
  background-size: 300% 300%; animation: drift 14s ease infinite, rise .6s ease both;
  box-shadow: 0 12px 30px rgba(79, 107, 255, .25);
}
.hero h1 {color: #fff; font-size: 2rem; font-weight: 800; margin: 0 0 4px 0; padding: 0; letter-spacing: -.02em;}
.hero p {margin: 0; opacity: .9; font-size: 1rem;}
.hero .chips {margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px;}
.hero .chip {background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.28); border-radius: 999px;
             padding: 4px 12px; font-size: .82rem; backdrop-filter: blur(4px);}
.hero .dot {display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #7CFFCB;
            margin-right: 6px; animation: pulse 2s ease-in-out infinite;}

.kpi-grid {display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 14px; margin: 4px 0 18px;}
@media (max-width: 1300px) {.kpi-grid {grid-template-columns: repeat(3, minmax(0, 1fr));}}
@media (max-width: 640px) {.kpi-grid {grid-template-columns: repeat(2, minmax(0, 1fr));}}
.kpi {
  position: relative; overflow: hidden; border-radius: 16px; padding: 16px 18px 12px;
  background: rgba(128, 128, 160, .08); border: 1px solid rgba(128, 128, 160, .22);
  animation: rise .55s ease both; transition: transform .2s ease, box-shadow .2s ease;
}
.kpi:hover {transform: translateY(-3px); box-shadow: 0 10px 24px rgba(79, 107, 255, .18);}
.kpi .top {display: flex; align-items: center; gap: 10px;}
.kpi .icon {width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center;
            color: #fff; font-size: 17px; font-weight: 700;}
.kpi .label {font-size: .74rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; opacity: .72; text-transform: uppercase; letter-spacing: .06em; font-weight: 600;}
.kpi .value {font-size: 1.5rem; white-space: nowrap; font-weight: 800; margin-top: 8px; letter-spacing: -.02em; line-height: 1.1;}
.kpi .sub {font-size: .78rem; opacity: .65; margin-top: 2px;}
.kpi svg {display: block; width: 100%; height: 34px; margin-top: 6px;}
.kpi svg path.line {fill: none; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round;
                    stroke-dasharray: 400; stroke-dashoffset: 400; animation: draw 1.6s ease forwards .3s;}

.insight {border-radius: 14px; padding: 14px 18px; margin: 6px 0 14px; animation: rise .6s ease both;
          background: rgba(79, 107, 255, .09); border: 1px solid rgba(79, 107, 255, .25); border-left: 5px solid #4F6BFF;}
.insight.warn {background: rgba(255, 138, 76, .10); border-color: rgba(255, 138, 76, .3); border-left-color: #FF8A4C;}
.insight b {font-weight: 700;}

/* charts and bordered panels fade in */
[data-testid="stPlotlyChart"], [data-testid="stVerticalBlockBorderWrapper"] {animation: rise .6s ease both;}
/* tabs as soft pills */
[data-baseweb="tab-list"] {gap: 6px;}
[data-baseweb="tab"] {border-radius: 999px; padding: 6px 16px; font-weight: 600;}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {display: none;}
[data-baseweb="tab"][aria-selected="true"] {background: rgba(79, 107, 255, .14);}
</style>
"""

ICON_STYLES = {
    "indigo": "linear-gradient(135deg,#4F6BFF,#7A5CFF)",
    "orange": "linear-gradient(135deg,#FF8A4C,#FF5C8A)",
    "teal": "linear-gradient(135deg,#22C3A6,#5AC8FA)",
    "violet": "linear-gradient(135deg,#B061FF,#7A5CFF)",
    "yellow": "linear-gradient(135deg,#FFC145,#FF8A4C)",
    "pink": "linear-gradient(135deg,#FF5C8A,#B061FF)",
}
LINE_COLORS = {"indigo": "#4F6BFF", "orange": "#FF8A4C", "teal": "#22C3A6",
               "violet": "#B061FF", "yellow": "#F0A020", "pink": "#FF5C8A"}


def sparkline(values: list[float], color: str) -> str:
    """Tiny line chart as inline SVG (100 x 30 units)."""
    vals = [float(v) for v in values if v == v]  # drop NaN
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    step = 100 / (len(vals) - 1)
    points = [(i * step, 28 - (v - lo) / span * 24) for i, v in enumerate(vals)]
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)
    area = d + f" L100,30 L0,30 Z"
    return (f'<svg viewBox="0 0 100 30" preserveAspectRatio="none">'
            f'<path d="{area}" fill="{color}" opacity="0.12"/>'
            f'<path class="line" d="{d}" fill="none" stroke="{color}"/></svg>')


def hero(title: str, subtitle: str, chips: list[str]) -> str:
    chip_html = "".join(f'<span class="chip">{escape(c)}</span>' for c in chips)
    return (f'<div class="hero"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p>'
            f'<div class="chips"><span class="chip"><span class="dot"></span>Live data model</span>{chip_html}</div></div>')


def kpi_cards(cards: list[dict]) -> str:
    """cards: dicts with label, value, sub, icon (a symbol), color (key of ICON_STYLES), trend (list of numbers)."""
    parts = []
    for i, c in enumerate(cards):
        color = c.get("color", "indigo")
        parts.append(
            f'<div class="kpi" style="animation-delay:{i * 0.08:.2f}s">'
            f'<div class="top"><div class="icon" style="background:{ICON_STYLES[color]}">{escape(c["icon"])}</div>'
            f'<div class="label">{escape(c["label"])}</div></div>'
            f'<div class="value">{escape(c["value"])}</div>'
            f'<div class="sub">{escape(c.get("sub", ""))}</div>'
            f'{sparkline(c.get("trend", []), LINE_COLORS[color])}</div>'
        )
    return f'<div class="kpi-grid">{"".join(parts)}</div>'


def insight(html_text: str, warn: bool = False) -> str:
    """html_text is written by us (may hold <b>), never user input."""
    return f'<div class="insight{" warn" if warn else ""}">{html_text}</div>'
