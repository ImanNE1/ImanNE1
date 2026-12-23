#!/usr/bin/env python3
"""
Persona 3 Reload — Authentic Print-Poster GitHub Profile Generator
Zero external dependencies (Python 3 stdlib only) so GitHub Actions updates
calendar date, real astronomical moon phase, live GitHub stats, and featured
project star counts automatically every 12 hours.
"""

import base64
import datetime
import json
import math
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "p3"
SRC_DIR = OUT_DIR / "src"
OUT_DIR.mkdir(parents=True, exist_ok=True)

GITHUB_USER = os.environ.get("GITHUB_USER", "ImanNE1")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

FONT_SANS = "'Segoe UI', 'Trebuchet MS', 'Helvetica Neue', Arial, 'Hiragino Sans', 'Yu Gothic', sans-serif"
FONT_SERIF = "Georgia, 'Times New Roman', 'Yu Mincho', 'Hiragino Mincho ProN', serif"
FONT_MONO = "'Cascadia Code', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

THEMES = {
    "dark": {
        "canvas": "#0B1B38",
        "canvas2": "#102854",
        "canvas3": "#18438A",
        "cerulean": "#2E84C9",
        "sky": "#74B8E8",
        "paper": "#F0F4F9",
        "panel": "#11264C",
        "panel2": "#163161",
        "panel_hi": "#1D3E78",
        "ink": "#070E1C",
        "text": "#F2F6FC",
        "text_sub": "#BDD1EB",
        "text_muted": "#7F9EC4",
        "border": "#2D5BA0",
        "border_bold": "#E6EEF8",
        "crimson": "#C81F2F",
        "crimson_txt": "#F05865",
        "crimson_ink": "#8E121E",
        "amber": "#D98A30",
        "amber_txt": "#F2AE52",
        "slate_green": "#3E9B8F",
        "dot_main": "#4C9BE0",
        "dot_paper": "#D6E6F7",
        "poles_op": "0.18",
        "circle_stroke": "#5AA4E0",
        "velvet_bg": "#09183D",
        "velvet_gold": "#E2B659",
    },
    "light": {
        "canvas": "#E8EFF7",
        "canvas2": "#D6E4F4",
        "canvas3": "#1B55B0",
        "cerulean": "#2578C2",
        "sky": "#66ACE2",
        "paper": "#FFFFFF",
        "panel": "#FFFFFF",
        "panel2": "#EDF3FA",
        "panel_hi": "#DCE8F7",
        "ink": "#0A1730",
        "text": "#0A1730",
        "text_sub": "#294674",
        "text_muted": "#5C78A3",
        "border": "#9BB6D9",
        "border_bold": "#0B2459",
        "crimson": "#C41E2D",
        "crimson_txt": "#B51726",
        "crimson_ink": "#85101B",
        "amber": "#CE741F",
        "amber_txt": "#B86012",
        "slate_green": "#217A70",
        "dot_main": "#2A7EC7",
        "dot_paper": "#164A9E",
        "poles_op": "0.13",
        "circle_stroke": "#1B55B0",
        "velvet_bg": "#113378",
        "velvet_gold": "#E6BC63",
    },
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# REAL-TIME WIB CALENDAR, ASTRONOMICAL MOON PHASE & LIVE GITHUB TELEMETRY
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def compute_wib_and_moon() -> dict:
    wib = datetime.timezone(datetime.timedelta(hours=7))
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    now_wib = now_utc.astimezone(wib)

    # Synodic month from known New Moon epoch: 2000-01-06 18:14:00 UTC
    epoch = datetime.datetime(2000, 1, 6, 18, 14, 0, tzinfo=datetime.timezone.utc)
    synodic = 29.53058867
    days_since = (now_utc - epoch).total_seconds() / 86400.0
    age = days_since % synodic
    frac = age / synodic  # 0.0 = New, 0.25 = First Q, 0.5 = Full, 0.75 = Last Q

    if age < 1.85 or age >= 27.68:
        phase_name = "NEW MOON"
    elif age < 5.54:
        phase_name = "WAXING CRESCENT"
    elif age < 9.23:
        phase_name = "HALF MOON"
    elif age < 12.92:
        phase_name = "WAXING GIBBOUS"
    elif age < 16.61:
        phase_name = "FULL MOON"
    elif age < 20.30:
        phase_name = "WANING GIBBOUS"
    elif age < 23.99:
        phase_name = "HALF MOON"
    else:
        phase_name = "WANING CRESCENT"

    full_age = synodic / 2.0
    days_to_full = (full_age - age) % synodic
    if phase_name == "FULL MOON" or days_to_full < 0.7 or days_to_full > synodic - 0.7:
        full_countdown = "TONIGHT!"
        days_int = 0
    else:
        days_int = int(round(days_to_full))
        full_countdown = f"{days_int}D"

    illum = int(round((1.0 - math.cos(2.0 * math.pi * frac)) * 50.0))

    return {
        "month_abbr": now_wib.strftime("%b").upper(),
        "day_num": now_wib.strftime("%d").lstrip("0") or "1",
        "weekday": now_wib.strftime("%a").upper(),
        "year": now_wib.strftime("%Y"),
        "sync_label": now_wib.strftime("%b %d, %Y").upper(),
        "month_year": now_wib.strftime("%b %Y").upper(),
        "phase_name": phase_name,
        "phase_frac": frac,
        "illum_pct": illum,
        "full_countdown": full_countdown,
        "days_to_full": days_int,
    }


def gh_api_json(url: str):
    headers = {
        "User-Agent": "ImanNE1-P3-Profile-Updater",
        "Accept": "application/vnd.github+json",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_contributions_calendar() -> dict:
    """Fetches real 365-day contribution totals and streaks directly from GitHub."""
    fallback = {
        "contributions_1y": 403,
        "active_days": 78,
        "longest_streak": 10,
        "current_streak": 1,
    }
    try:
        req = urllib.request.Request(
            f"https://github.com/users/{GITHUB_USER}/contributions",
            headers={"User-Agent": "ImanNE1-P3-Profile-Updater"},
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            html = resp.read().decode("utf-8", errors="ignore")

        m = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html, re.S)
        total_1y = int(m.group(1).replace(",", "")) if m else fallback["contributions_1y"]

        pairs = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html)
        if not pairs:
            return {**fallback, "contributions_1y": total_1y}

        pairs.sort()
        active_days, run, max_s = 0, 0, 0
        for _, lv in pairs:
            if int(lv) > 0:
                active_days += 1
                run += 1
                if run > max_s:
                    max_s = run
            else:
                run = 0

        cur_s = 0
        for idx, (dt, lv) in enumerate(reversed(pairs)):
            if int(lv) > 0:
                cur_s += 1
            elif cur_s == 0 and idx == 0:
                continue
            else:
                break

        return {
            "contributions_1y": total_1y,
            "active_days": active_days,
            "longest_streak": max_s,
            "current_streak": cur_s,
        }
    except Exception as e:
        print(f"Contributions fetch unavailable ({e}); using fallback.")
        return fallback


def fetch_github_telemetry() -> dict:
    contrib = fetch_contributions_calendar()
    fallback = {
        "public_repos": 11,
        "total_stars": 6,
        "followers": 7,
        "following": 6,
        "since_year": "2023",
        "company": "Brawijaya University",
        "portfolio": "portofolio-immanuelkp.space",
        "email": "immanuelkristiandika@gmail.com",
        "last_repo": "cmlabs-hris-team5",
        "last_push": "2026-02",
        "repo_stars": {
            "cmlabs-hris-team5": 0,
            "iot_itvokasi_immanuel": 3,
            "IoT_Web_and_Mobile_SensorPh_and_SensorTemperature": 1,
            "product-management": 0,
        },
        "top_langs": [
            ("TypeScript", 56.3),
            ("Blade", 21.7),
            ("PHP", 17.6),
            ("Lua", 1.9),
            ("Other", 2.5),
        ],
        **contrib,
    }
    try:
        user = gh_api_json(f"https://api.github.com/users/{GITHUB_USER}")
        repos = gh_api_json(f"https://api.github.com/users/{GITHUB_USER}/repos?sort=pushed&per_page=100")
        own_repos = [r for r in repos if not r.get("fork")]
        code_repos = [r for r in own_repos if r.get("name") != GITHUB_USER]

        total_stars = sum(int(r.get("stargazers_count", 0)) for r in own_repos)
        repo_stars = {r["name"]: int(r.get("stargazers_count", 0)) for r in own_repos}

        lang_totals: dict[str, int] = {}
        for r in code_repos[:14]:
            l_url = r.get("languages_url")
            if not l_url:
                continue
            try:
                l_data = gh_api_json(l_url)
                for k, v in l_data.items():
                    lang_totals[k] = lang_totals.get(k, 0) + int(v)
            except Exception:
                pass

        if lang_totals:
            total_b = sum(lang_totals.values())
            sorted_l = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)
            top4 = [(k, round(v * 100.0 / total_b, 1)) for k, v in sorted_l[:4]]
            rest_pct = round(max(0.0, 100.0 - sum(p for _, p in top4)), 1)
            if rest_pct >= 0.5 and len(sorted_l) > 4:
                top4.append(("Other", rest_pct))
            top_langs = top4
        else:
            top_langs = fallback["top_langs"]

        last_repo = code_repos[0]["name"] if code_repos else fallback["last_repo"]
        last_push = (code_repos[0].get("pushed_at", "")[:7] or fallback["last_push"]) if code_repos else fallback["last_push"]

        return {
            "public_repos": int(user.get("public_repos", fallback["public_repos"])),
            "total_stars": total_stars,
            "followers": int(user.get("followers", fallback["followers"])),
            "following": int(user.get("following", fallback["following"])),
            "since_year": (user.get("created_at") or "2023")[:4],
            "company": (user.get("company") or fallback["company"]).lstrip("@"),
            "portfolio": fallback["portfolio"],
            "email": fallback["email"],
            "last_repo": last_repo,
            "last_push": last_push,
            "repo_stars": repo_stars,
            "top_langs": top_langs,
            **contrib,
        }
    except Exception as e:
        print(f"GitHub API unavailable ({e}); using fallback telemetry.")
        return fallback


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SHARED SVG PRIMITIVES (Authentic Persona 3 Print-Poster Grammar)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def esc(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def load_b64_img(path: Path) -> str:
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def slant(x: float, y: float, w: float, h: float, sk: float = 10) -> str:
    return f"M {x+sk},{y} H {x+w} L {x+w-sk},{y+h} H {x} Z"


def rect_shadow(x: float, y: float, w: float, h: float, dx: float, dy: float, fill: str, op: str = "0.5") -> str:
    return f'<rect x="{x+dx}" y="{y+dy}" width="{w}" height="{h}" fill="{fill}" opacity="{op}"/>'


def slant_shadow(x: float, y: float, w: float, h: float, sk: float, dx: float, dy: float, fill: str, op: str = "0.5") -> str:
    return f'<path d="{slant(x+dx, y+dy, w, h, sk)}" fill="{fill}" opacity="{op}"/>'


def halftone_fade(
    x0: float,
    y0: float,
    cols: int,
    rows: int,
    step: float,
    max_r: float,
    color: str,
    direction: str = "left",
    stagger: bool = True,
    opacity: float = 0.35,
    anim_class: str = "",
) -> str:
    dots = []
    for r in range(rows):
        for c in range(cols):
            ox = (step * 0.5) if (stagger and r % 2 == 1) else 0
            cx = x0 + c * step + ox
            cy = y0 + r * step
            if direction == "left":
                t = 1.0 - (c / max(1, cols - 1))
            elif direction == "right":
                t = c / max(1, cols - 1)
            elif direction == "diag_tl":
                t = 1.0 - 0.55 * (c / max(1, cols - 1)) - 0.55 * (r / max(1, rows - 1))
            elif direction == "diag_br":
                t = 0.55 * (c / max(1, cols - 1)) + 0.55 * (r / max(1, rows - 1)) - 0.1
            elif direction == "diag_tr":
                t = 0.55 * (c / max(1, cols - 1)) + 0.55 * (1.0 - r / max(1, rows - 1)) - 0.1
            elif direction == "diag_bl":
                t = 0.55 * (1.0 - c / max(1, cols - 1)) + 0.55 * (r / max(1, rows - 1)) - 0.1
            elif direction == "bottom":
                t = r / max(1, rows - 1)
            else:
                t = 0.7
            rad = max_r * max(0.0, min(1.0, t))
            if rad >= 0.75:
                dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.2f}"/>')
    cls = f' class="{anim_class}"' if anim_class else ""
    return f'<g fill="{color}" opacity="{opacity:.2f}"{cls}>{"".join(dots)}</g>'


def bg_dot_pattern(pat_id: str, color: str, step: int = 16, r: float = 2.0, op: float = 0.20) -> str:
    return f'''
      <pattern id="{pat_id}" width="{step}" height="{step}" patternUnits="userSpaceOnUse">
        <circle cx="{step*0.25}" cy="{step*0.25}" r="{r}" fill="{color}" fill-opacity="{op}"/>
        <circle cx="{step*0.75}" cy="{step*0.75}" r="{r*0.82:.2f}" fill="{color}" fill-opacity="{op*0.85:.2f}"/>
      </pattern>'''


def id_flag(x: float, y: float, w: float = 16, h: float = 10, border: str = "#0A1730") -> str:
    return f'''
    <g transform="translate({x},{y})">
      <rect x="0" y="0" width="{w}" height="{h/2}" fill="#CE1126"/>
      <rect x="0" y="{h/2}" width="{w}" height="{h/2}" fill="#FFFFFF"/>
      <rect x="0" y="0" width="{w}" height="{h}" fill="none" stroke="{border}" stroke-width="0.6"/>
    </g>'''


def moon_disc(cx: float, cy: float, r: float, frac: float, lit_c: str, dark_c: str, rim_c: str) -> str:
    """Draws real astronomical lunar phase (frac 0=New, 0.25=First Q, 0.5=Full, 0.75=Last Q)."""
    # Compute illuminated limb path cleanly with two elliptical arcs
    k = math.cos(2.0 * math.pi * frac)  # +1 new, 0 quarter, -1 full
    rx = abs(k) * r
    waxing = frac < 0.5
    if abs(frac - 0.5) < 0.03:
        inner = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{lit_c}"/>'
    elif frac < 0.03 or frac > 0.97:
        inner = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{dark_c}"/>'
    else:
        # Outer semicircle (right half if waxing, left half if waning)
        sweep_outer = 1 if waxing else 0
        # Inner terminator ellipse arc
        if waxing:
            sweep_inner = 0 if k > 0 else 1
        else:
            sweep_inner = 1 if k > 0 else 0
        d = (
            f"M {cx},{cy-r:.2f} "
            f"A {r:.2f},{r:.2f} 0 0,{sweep_outer} {cx},{cy+r:.2f} "
            f"A {rx:.2f},{r:.2f} 0 0,{sweep_inner} {cx},{cy-r:.2f} Z"
        )
        inner = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{dark_c}"/><path d="{d}" fill="{lit_c}"/>'
    return f'<g>{inner}<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{rim_c}" stroke-width="1.3"/></g>'


def p3_moon_clock(cx: float, cy: float, r: float, ring_c: str, face_c: str, hand_c: str, red_c: str) -> str:
    ticks = []
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        r1 = r * (0.72 if i % 3 == 0 else 0.80)
        r2 = r * 0.90
        ticks.append(
            f'<line x1="{cx+r1*math.cos(ang):.1f}" y1="{cy+r1*math.sin(ang):.1f}" '
            f'x2="{cx+r2*math.cos(ang):.1f}" y2="{cy+r2*math.sin(ang):.1f}" '
            f'stroke="{red_c if i==0 else ring_c}" stroke-width="{2.2 if i%3==0 else 1.1}"/>'
        )
    return f'''
    <g>
      <circle cx="{cx+3}" cy="{cy+3}" r="{r}" fill="#070E1C" opacity="0.45"/>
      <circle cx="{cx}" cy="{cy}" r="{r}" fill="{face_c}" stroke="{ring_c}" stroke-width="2.2"/>
      <circle cx="{cx}" cy="{cy}" r="{r*0.64:.1f}" fill="none" stroke="{ring_c}" stroke-width="0.9" stroke-dasharray="4 3" opacity="0.6"/>
      {"".join(ticks)}
      <text x="{cx}" y="{cy - r*0.42:.1f}" text-anchor="middle" class="serif" font-size="{r*0.26:.1f}" font-weight="700" fill="{red_c}">XII</text>
      <text x="{cx + r*0.50:.1f}" y="{cy + r*0.09:.1f}" text-anchor="middle" class="serif" font-size="{r*0.22:.1f}" font-weight="700" fill="{ring_c}">III</text>
      <text x="{cx}" y="{cy + r*0.58:.1f}" text-anchor="middle" class="serif" font-size="{r*0.22:.1f}" font-weight="700" fill="{ring_c}">VI</text>
      <text x="{cx - r*0.50:.1f}" y="{cy + r*0.09:.1f}" text-anchor="middle" class="serif" font-size="{r*0.22:.1f}" font-weight="700" fill="{ring_c}">IX</text>
      <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - r*0.60:.1f}" stroke="{red_c}" stroke-width="2.2" stroke-linecap="round"
            style="transform-origin: {cx}px {cy}px; animation: handTick 22s linear infinite;"/>
      <line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - r*0.38:.1f}" stroke="{hand_c}" stroke-width="2.4" stroke-linecap="round"
            style="transform-origin: {cx}px {cy}px; animation: handSlow 120s linear infinite;"/>
      <circle cx="{cx}" cy="{cy}" r="3.2" fill="{hand_c}"/>
    </g>'''


def p3_bubbles(pts: list[tuple[float, float, float, float, float]], color: str) -> str:
    return "\n".join(
        f'<g style="animation: bubbleFloat {dur}s linear {delay}s infinite;">'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="1.6"/>'
        f'<circle cx="{cx - r*0.28:.1f}" cy="{cy - r*0.28:.1f}" r="{max(1.0, r*0.22):.1f}" fill="{color}" opacity="0.8"/>'
        f'</g>'
        for cx, cy, r, dur, delay in pts
    )


def svg_open(w: int, h: int, defs: str = "", css: str = "") -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">
<style>
  .sans {{ font-family: {FONT_SANS}; }}
  .serif {{ font-family: {FONT_SERIF}; }}
  .mono {{ font-family: {FONT_MONO}; }}
  @keyframes dotDrift {{
    0%, 100% {{ transform: translate(0px, 0px); }}
    50% {{ transform: translate(8px, -6px); }}
  }}
  @keyframes dotPulse {{
    0%, 100% {{ opacity: 0.30; }}
    50% {{ opacity: 0.54; }}
  }}
  @keyframes spinSlow {{
    from {{ transform: rotate(0deg); }}
    to {{ transform: rotate(360deg); }}
  }}
  @keyframes spinRev {{
    from {{ transform: rotate(360deg); }}
    to {{ transform: rotate(0deg); }}
  }}
  @keyframes handTick {{
    from {{ transform: rotate(0deg); }}
    to {{ transform: rotate(360deg); }}
  }}
  @keyframes handSlow {{
    from {{ transform: rotate(30deg); }}
    to {{ transform: rotate(390deg); }}
  }}
  @keyframes bubbleFloat {{
    0% {{ transform: translateY(0px); opacity: 0; }}
    18% {{ opacity: 0.65; }}
    80% {{ opacity: 0.55; }}
    100% {{ transform: translateY(-88px); opacity: 0; }}
  }}
  @keyframes pulseRec {{
    0%, 100% {{ opacity: 1; }}
    50% {{ opacity: 0.35; }}
  }}
  @keyframes ribbonSlide {{
    0% {{ transform: translateX(-180px); opacity: 0; }}
    18% {{ opacity: 0.22; }}
    82% {{ opacity: 0.22; }}
    100% {{ transform: translateX(1260px); opacity: 0; }}
  }}
  @keyframes cardFloat {{
    0%, 100% {{ transform: translateY(0px); }}
    50% {{ transform: translateY(-6px); }}
  }}
  .drift {{ animation: dotDrift 9s ease-in-out infinite; }}
  .drift2 {{ animation: dotDrift 12s ease-in-out infinite reverse; }}
  .dpulse {{ animation: dotPulse 6s ease-in-out infinite; }}
  {css}
</style>
<defs>
{defs}
</defs>'''


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 1. HERO POSTER (1200 x 380) — Auto-Updated Live P3 Calendar & Moon Phase!
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_hero(theme_name: str, makoto_uri: str, poles_uri: str, cal: dict) -> str:
    t = THEMES[theme_name]
    w, h = 1200, 380
    defs = f'''
      {bg_dot_pattern("heroDots", t["dot_main"], step=18, r=2.3, op=0.22 if theme_name=="dark" else 0.14)}
      <clipPath id="mkCut"><polygon points="810,0 1200,0 1200,380 715,380"/></clipPath>
      <clipPath id="innerClip"><rect x="6" y="6" width="{w-12}" height="{h-12}"/></clipPath>
    '''
    rings = f'''
      <g transform="translate(220, 210)" opacity="{'0.22' if theme_name=='dark' else '0.13'}">
        <g style="animation: spinSlow 54s linear infinite;">
          <circle r="215" fill="none" stroke="{t['circle_stroke']}" stroke-width="2" stroke-dasharray="60 18 14 18"/>
          <circle r="176" fill="none" stroke="{t['circle_stroke']}" stroke-width="14" stroke-dasharray="28 140"/>
        </g>
        <g style="animation: spinRev 40s linear infinite;">
          <circle r="140" fill="none" stroke="{t['circle_stroke']}" stroke-width="1.5" stroke-dasharray="18 10"/>
          <circle r="102" fill="none" stroke="{t['crimson']}" stroke-width="3" stroke-dasharray="42 220"/>
        </g>
      </g>
    '''
    dots_tl = halftone_fade(12, 16, 22, 10, 18, 5.2, t["dot_main"], direction="diag_tl", opacity=0.32 if theme_name=="dark" else 0.22, anim_class="drift")
    dots_bl = halftone_fade(18, 250, 30, 8, 17, 5.5, t["dot_paper"] if theme_name=="dark" else t["dot_main"], direction="diag_bl", opacity=0.22 if theme_name=="dark" else 0.20, anim_class="drift2")
    dots_mid = halftone_fade(540, 18, 16, 22, 16, 4.6, t["dot_main"], direction="right", opacity=0.28, anim_class="dpulse")

    cal_bg = t["ink"] if theme_name == "dark" else t["canvas3"]
    moon_lit = "#F6D46B" if cal["phase_name"] == "FULL MOON" else "#F2F6FC"

    body = f'''
  <g clip-path="url(#innerClip)">
    <rect width="{w}" height="{h}" fill="{t['canvas']}"/>
    <polygon points="0,0 855,0 755,380 0,380" fill="{t['canvas2']}"/>
    <image x="0" y="0" width="900" height="{h}" xlink:href="{poles_uri}" preserveAspectRatio="xMidYMid slice" opacity="{t['poles_op']}"/>
    <rect width="{w}" height="{h}" fill="url(#heroDots)"/>
    {dots_tl}
    {dots_bl}
    {dots_mid}
    {rings}
    <text x="-12" y="366" class="sans" font-size="112" font-weight="900" font-style="italic" letter-spacing="4"
          fill="{t['ink'] if theme_name=='dark' else t['cerulean']}" opacity="{'0.32' if theme_name=='dark' else '0.10'}">PERSONA 3</text>
    <polygon points="0,0 88,0 -6,380 -94,380" fill="{t['paper']}" style="animation: ribbonSlide 11s ease-in-out infinite;"/>

    <g clip-path="url(#mkCut)">
      <rect x="710" y="0" width="490" height="{h}" fill="#1E90DF"/>
      <image x="665" y="-6" width="555" height="392" xlink:href="{makoto_uri}" preserveAspectRatio="xMidYMid slice"/>
      {halftone_fade(720, 210, 14, 10, 16, 4.4, "#071633", direction="diag_bl", opacity=0.22)}
    </g>

    <polygon points="810,0 828,0 733,380 715,380" fill="{t['paper']}"/>
    <polygon points="798,0 810,0 715,380 703,380" fill="{t['ink']}"/>
    <line x1="794" y1="0" x2="699" y2="380" stroke="{t['crimson']}" stroke-width="4.5"/>

    <!-- LIVE AUTO-UPDATED PERSONA 3 CALENDAR & ASTRONOMICAL MOON WIDGET -->
    <g transform="translate(30, 22)">
      {rect_shadow(0, 0, 286, 60, 5, 5, t['ink'], '0.55')}
      <rect x="0" y="0" width="286" height="60" fill="{cal_bg}" stroke="{t['paper']}" stroke-width="2"/>
      <rect x="0" y="0" width="64" height="60" fill="{t['crimson']}"/>
      <text x="32" y="24" text-anchor="middle" class="mono" font-size="11" font-weight="900" letter-spacing="1" fill="#FFFFFF">{esc(cal['month_abbr'])}</text>
      <text x="32" y="51" text-anchor="middle" class="sans" font-size="30" font-weight="900" font-style="italic" fill="#FFFFFF">{esc(cal['day_num'])}</text>
      {moon_disc(260, 30, 14, cal['phase_frac'], moon_lit, "#0B1B38", "#9BCBF2")}
      <text x="76" y="22" class="mono" font-size="9.6" font-weight="800" letter-spacing="0.8" fill="#9BCBF2">{esc(cal['weekday'])} · {esc(cal['phase_name'])}</text>
      <circle cx="80" cy="40" r="4" fill="#FF3D4E" style="animation: pulseRec 1.8s ease-in-out infinite;"/>
      <text x="91" y="44" class="sans" font-size="12.5" font-weight="900" font-style="italic" letter-spacing="0.6" fill="#FFFFFF">FULL: {esc(cal['full_countdown'])}</text>
    </g>

    {p3_moon_clock(360, 52, 31, t['paper'], t['canvas3'] if theme_name=='light' else t['panel'], t['paper'], t['crimson'])}

    <g transform="translate(408, 36)">
      {slant_shadow(0, 0, 286, 30, 9, 4, 4, t['ink'], '0.5')}
      <path d="{slant(0, 0, 286, 30, 9)}" fill="{t['paper']}"/>
      <text x="143" y="20" text-anchor="middle" class="mono" font-size="10.4" font-weight="900" letter-spacing="1.2" fill="#0B1B38">S.E.E.S. // 0 · THE FOOL · WILD CARD</text>
    </g>

    <g transform="translate(1006, 18)">
      {slant_shadow(0, 0, 168, 28, 8, 4, 4, t['ink'], '0.6')}
      <path d="{slant(0, 0, 168, 28, 8)}" fill="{t['paper']}"/>
      <text x="84" y="18.5" text-anchor="middle" class="mono" font-size="10.8" font-weight="900" letter-spacing="1.4" fill="#0A1730">PERSONA 3 RELOAD</text>
    </g>

    <g transform="translate(36, 118)">
      <text x="4" y="54" class="sans" font-size="45" font-weight="900" font-style="italic" letter-spacing="-0.5" fill="{t['ink']}" opacity="0.65">IMMANUEL KRISTIANDIKA</text>
      <text x="0" y="50" class="sans" font-size="45" font-weight="900" font-style="italic" letter-spacing="-0.5" fill="{'#FFFFFF' if theme_name=='dark' else '#0A1730'}">IMMANUEL KRISTIANDIKA</text>

      {slant_shadow(0, 62, 438, 42, 10, 5, 5, t['ink'], '0.6')}
      <path d="{slant(0, 62, 438, 42, 10)}" fill="{t['canvas3'] if theme_name=='light' else t['paper']}"/>
      <text x="22" y="92" class="sans" font-size="28" font-weight="900" font-style="italic" letter-spacing="2.2" fill="{'#FFFFFF' if theme_name=='light' else '#0A1730'}">PUTRA</text>
      <line x1="158" y1="71" x2="152" y2="95" stroke="{t['crimson']}" stroke-width="3"/>
      <text x="170" y="89" class="mono" font-size="16" font-weight="900" fill="{'#CFE3FA' if theme_name=='light' else '#18438A'}">@ImanNE1 · 一期一会</text>
    </g>

    <g transform="translate(36, 240)">
      {slant_shadow(0, 0, 260, 34, 9, 4, 4, t['ink'], '0.55')}
      <path d="{slant(0, 0, 260, 34, 9)}" fill="{t['panel']}" stroke="{t['border_bold']}" stroke-width="1.6"/>
      <polygon points="8,0 16,0 8,34 0,34" fill="{t['cerulean']}"/>
      <text x="26" y="21.5" class="mono" font-size="11.2" font-weight="900" letter-spacing="0.6" fill="{t['text']}">FULL-STACK · MOBILE · CLOUD</text>

      {slant_shadow(274, 0, 198, 34, 9, 4, 4, t['ink'], '0.55')}
      <path d="{slant(274, 0, 198, 34, 9)}" fill="{t['panel']}" stroke="{t['border_bold']}" stroke-width="1.6"/>
      {id_flag(290, 12, 16, 10, t['border_bold'])}
      <text x="314" y="21.5" class="mono" font-size="11.2" font-weight="900" fill="{t['text']}">INDONESIA · UTC+7</text>

      {slant_shadow(486, 0, 168, 34, 9, 4, 4, t['ink'], '0.55')}
      <path d="{slant(486, 0, 168, 34, 9)}" fill="{t['crimson']}"/>
      <text x="570" y="21.5" text-anchor="middle" class="mono" font-size="11" font-weight="900" letter-spacing="0.8" fill="#FFFFFF">● OPEN TO COLLAB</text>
    </g>

    <g transform="translate(36, 294)">
      {rect_shadow(0, 0, 626, 48, 5, 5, t['ink'], '0.5')}
      <rect x="0" y="0" width="626" height="48" fill="{t['paper'] if theme_name=='light' else t['ink']}" stroke="{t['cerulean']}" stroke-width="1.8"/>
      <rect x="0" y="0" width="8" height="48" fill="{t['crimson']}"/>
      <text x="22" y="21" class="mono" font-size="9.5" font-weight="900" letter-spacing="2" fill="{t['crimson_txt']}">MEMENTO MORI // 死を想え</text>
      <text x="22" y="38" class="serif" font-size="13.5" font-style="italic" font-weight="700" fill="{'#0A1730' if theme_name=='light' else '#FFFFFF'}">Burn your dread — craft clean architecture, and build systems that endure.</text>
    </g>

    <g transform="translate(946, 330)">
      {slant_shadow(0, 0, 224, 30, 8, 4, 4, t['ink'], '0.65')}
      <path d="{slant(0, 0, 224, 30, 8)}" fill="{t['ink']}"/>
      <polygon points="0,0 10,0 2,30 -8,30" fill="{t['crimson']}"/>
      <text x="114" y="19.5" text-anchor="middle" class="mono" font-size="11" font-weight="900" letter-spacing="1.4" fill="#FFFFFF">MAKOTO YUKI // 結城 理</text>
    </g>

    {p3_bubbles([(180,368,6,7.0,0.4),(465,374,5,6.4,1.9),(650,366,7,5.8,1.0),(1120,362,5,7.4,0.2)], "#FFFFFF" if theme_name=="dark" else t["cerulean"])}
  </g>
  <rect x="3" y="3" width="{w-6}" height="{h-6}" fill="none" stroke="{t['border_bold']}" stroke-width="5"/>
  <rect x="9" y="9" width="{w-18}" height="{h-18}" fill="none" stroke="{t['cerulean']}" stroke-width="1.5" opacity="0.65"/>
</svg>'''
    return svg_open(w, h, defs) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 2. INTERACTIVE COMMAND MENU BUTTONS (7 Clickable Slanted P3 Nav Buttons, 164 x 38)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_nav_btn(theme_name: str, num: str, label: str, featured: bool = False) -> str:
    t = THEMES[theme_name]
    w, h = 164, 38
    bg = t["crimson"] if featured else (t["paper"] if theme_name == "light" else t["panel"])
    fg = "#FFFFFF" if featured else t["text"]
    num_bg = t["ink"] if featured else t["crimson"]
    body = f'''
  {slant_shadow(2, 2, w-7, h-7, 8, 3, 3, t['ink'], '0.5')}
  <path d="{slant(2, 2, w-7, h-7, 8)}" fill="{bg}" stroke="{t['border_bold']}" stroke-width="1.8"/>
  <path d="{slant(2, 2, 42, h-7, 8)}" fill="{num_bg}"/>
  <text x="23" y="23" text-anchor="middle" class="mono" font-size="11" font-weight="900" fill="#FFFFFF">{esc(num)}</text>
  <text x="50" y="23.5" class="sans" font-size="12.5" font-weight="900" font-style="italic" letter-spacing="0.8" fill="{fg}">{esc(label)}</text>
</svg>'''
    return svg_open(w, h) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 3. LIVE DARK HOUR TELEMETRY RAIL (194 x 282) — Paired w/ p3-title-menu.gif (498 x 282)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_title_rail(theme_name: str, cal: dict, gh: dict) -> str:
    t = THEMES[theme_name]
    w, h = 194, 282
    pad_l = 10
    cw = w - pad_l - 3
    defs = f'''
      {bg_dot_pattern("trDots", t["dot_main"], step=14, r=1.8, op=0.22 if theme_name=="dark" else 0.14)}
      <clipPath id="trClip"><rect x="{pad_l}" y="3" width="{cw}" height="{h-6}"/></clipPath>
    '''
    moon_lit = "#F6D46B" if cal["phase_name"] == "FULL MOON" else "#FFFFFF"
    stats_rows = [
        ("PUBLIC REPOS", str(gh["public_repos"]), t["sky"] if theme_name=="dark" else t["canvas3"]),
        ("TOTAL STARS", f"★ {gh['total_stars']}", t["amber_txt"]),
        ("BASE CAMPUS", "VOKASI UB", t["text"]),
        ("AVAILABILITY", "OPEN", t["slate_green"]),
    ]
    rows_svg = []
    for i, (k, v, vc) in enumerate(stats_rows):
        ry = 128 + i * 32
        rows_svg.append(f'''
        <g transform="translate({pad_l+12},{ry})">
          <path d="{slant(0, 0, cw-24, 26, 6)}" fill="{t['paper'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="1.1"/>
          <text x="12" y="16.5" class="mono" font-size="8.4" font-weight="800" fill="{t['text_muted']}">{esc(k)}</text>
          <text x="{cw-34}" y="16.8" text-anchor="end" class="mono" font-size="10" font-weight="900" fill="{vc}">{esc(v)}</text>
        </g>''')

    body = f'''
  <g clip-path="url(#trClip)">
    <rect x="{pad_l}" y="3" width="{cw}" height="{h-6}" fill="{t['canvas2']}"/>
    <rect x="{pad_l}" y="3" width="{cw}" height="{h-6}" fill="url(#trDots)"/>
    {halftone_fade(pad_l+10, 176, 10, 5, 15, 3.6, t['dot_main'], direction="bottom", opacity=0.18, anim_class="dpulse")}

    <rect x="{pad_l}" y="3" width="{cw}" height="48" fill="{t['canvas3'] if theme_name=='light' else t['ink']}"/>
    <rect x="{pad_l}" y="48" width="{cw}" height="4" fill="{t['crimson']}"/>
    <text x="{pad_l+14}" y="21" class="mono" font-size="8.8" font-weight="900" letter-spacing="1.2" fill="#9BCBF2">● AUTO-SYNCED WIB</text>
    <text x="{pad_l+14}" y="40" class="sans" font-size="14.5" font-weight="900" font-style="italic" letter-spacing="0.6" fill="#FFFFFF">DARK HOUR LOG</text>

    <!-- Live Moon Phase Card -->
    <g transform="translate({pad_l+12}, 62)">
      <rect x="0" y="0" width="{cw-24}" height="56" fill="{t['ink']}" stroke="{t['cerulean']}" stroke-width="1.3"/>
      {moon_disc(23, 28, 13, cal['phase_frac'], moon_lit, "#0B1B38", "#9BCBF2")}
      <text x="44" y="19" class="mono" font-size="7.8" font-weight="900" fill="#9BCBF2">{esc(cal['phase_name'])}</text>
      <text x="44" y="35" class="sans" font-size="11.5" font-weight="900" font-style="italic" fill="#FFFFFF">FULL: {esc(cal['full_countdown'])}</text>
      <text x="44" y="49" class="mono" font-size="7.8" font-weight="700" fill="#F05865">ILLUM {cal['illum_pct']}% · 00:00</text>
    </g>

    {"".join(rows_svg)}

    <rect x="{pad_l+12}" y="255" width="{cw-24}" height="17" fill="{t['ink']}" opacity="0.88"/>
    <text x="{pad_l + cw/2}" y="267" text-anchor="middle" class="mono" font-size="8" font-weight="900" letter-spacing="0.8" fill="#CFE3FA">SYNC · {esc(cal['sync_label'])}</text>
  </g>
  <rect x="{pad_l}" y="3" width="{cw}" height="{h-6}" fill="none" stroke="{t['border_bold']}" stroke-width="3.2"/>
</svg>'''
    return svg_open(w, h, defs) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 4. SECTION HEADERS (1200 x 54)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_section_bar(theme_name: str, num: str, label: str, sub_en: str, jp: str) -> str:
    t = THEMES[theme_name]
    w, h = 1200, 54
    full_label = f"{label}  /  {sub_en}"
    est_w = sum(16.0 if ord(ch) > 127 else 11.4 for ch in full_label)
    ht_start = min(650, int(118 + est_w + 16))
    ht_cols = max(12, int((955 - ht_start) / 15))
    body = f'''
  <g>
    {slant_shadow(4, 10, 62, 34, 11, 4, 4, t['ink'], '0.55')}
    <path d="{slant(4, 10, 62, 34, 11)}" fill="{t['crimson']}"/>
    <text x="35" y="33" text-anchor="middle" class="sans" font-size="16" font-weight="900" font-style="italic" fill="#FFFFFF">{esc(num)}</text>

    {slant_shadow(64, 10, max(280, ht_start-64), 34, 11, 4, 4, t['ink'], '0.45')}
    <path d="{slant(64, 10, max(280, ht_start-64), 34, 11)}" fill="{t['canvas3'] if theme_name=='light' else t['paper']}"/>
    <text x="90" y="32.5" class="sans" font-size="15.5" font-weight="900" font-style="italic" letter-spacing="1.4" fill="{'#FFFFFF' if theme_name=='light' else '#0A1730'}">{esc(label)} <tspan font-weight="700" font-style="normal" fill="{'#B9DCFA' if theme_name=='light' else '#18438A'}">/ {esc(sub_en)}</tspan></text>

    {halftone_fade(ht_start + 12, 16, ht_cols, 3, 13, 3.8, t['dot_main'], direction="left", stagger=True, opacity=0.65, anim_class="dpulse")}

    {slant_shadow(970, 11, 224, 32, 10, 4, 4, t['ink'], '0.5')}
    <path d="{slant(970, 11, 224, 32, 10)}" fill="{t['ink'] if theme_name=='dark' else t['paper']}" stroke="{t['border_bold']}" stroke-width="2"/>
    <text x="1082" y="31.5" text-anchor="middle" class="sans" font-size="12.5" font-weight="900" letter-spacing="1.2" fill="{t['sky'] if theme_name=='dark' else t['canvas3']}">{esc(jp)}</text>
  </g>
</svg>'''
    return svg_open(w, h) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 5. SECTION 01 LEFT: OFFICIAL PERSONA 3 "0 · THE FOOL" TAROT CARD (300 x 420)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_velvet_card(theme_name: str, fool_uri: str) -> str:
    t = THEMES[theme_name]
    w, h = 300, 420
    gold = t["velvet_gold"]
    bg = t["velvet_bg"]
    defs = f'''
      {bg_dot_pattern("vrDots", "#4C9BE0", step=14, r=1.8, op=0.22)}
      <clipPath id="vrClip"><rect x="3" y="3" width="{w-6}" height="{h-6}"/></clipPath>
    '''
    card_w, card_h = 192, 272
    cx = (w - card_w) / 2
    cy = 34
    body = f'''
  <g clip-path="url(#vrClip)">
    <rect x="3" y="3" width="{w-6}" height="{h-6}" fill="{bg}"/>
    <rect x="3" y="3" width="{w-6}" height="{h-6}" fill="url(#vrDots)"/>
    {halftone_fade(12, 235, 18, 12, 16, 4.6, "#2E84C9", direction="bottom", opacity=0.35, anim_class="drift")}
    {halftone_fade(12, 14, 18, 8, 16, 4.2, gold, direction="diag_tl", opacity=0.18, anim_class="dpulse")}

    <!-- Subtle Rotating Velvet Room Ring Behind the Official Tarot Card -->
    <g transform="translate(150, 170)" opacity="0.45">
      <g style="animation: spinSlow 52s linear infinite;">
        <circle r="128" fill="none" stroke="{gold}" stroke-width="1.3" stroke-dasharray="18 8 4 8"/>
      </g>
      <g style="animation: spinRev 38s linear infinite;">
        <circle r="112" fill="none" stroke="#74B8E8" stroke-width="1" stroke-dasharray="8 6"/>
      </g>
    </g>

    <!-- Thin Inner Velvet Room Gold Rule -->
    <rect x="13" y="13" width="{w-26}" height="{h-26}" fill="none" stroke="{gold}" stroke-width="1.4" opacity="0.75"/>

    <!-- Official Persona 3 Fool-0 Tarot Card with Soft Floating Motion -->
    <g style="animation: cardFloat 5.2s ease-in-out infinite;">
      <rect x="{cx+7:.1f}" y="{cy+7:.1f}" width="{card_w}" height="{card_h}" fill="#040B1A" opacity="0.65"/>
      <image x="{cx:.1f}" y="{cy:.1f}" width="{card_w}" height="{card_h}" xlink:href="{fool_uri}" preserveAspectRatio="xMidYMid meet"/>
      <rect x="{cx:.1f}" y="{cy:.1f}" width="{card_w}" height="{card_h}" fill="none" stroke="#F0F4F9" stroke-width="1.6"/>
    </g>

    <!-- Bottom Authentic Arcana Caption -->
    <text x="150" y="336" text-anchor="middle" class="serif" font-size="16.5" font-weight="700" letter-spacing="2.4" fill="#FFFFFF">0 · THE FOOL</text>
    <text x="150" y="354" text-anchor="middle" class="mono" font-size="9" font-weight="800" letter-spacing="1.4" fill="{gold}">WILD CARD · INFINITE POTENTIAL</text>

    <g transform="translate(36, 366)">
      <path d="{slant(0, 0, 228, 24, 6)}" fill="#163573" stroke="{gold}" stroke-width="1"/>
      <text x="114" y="15.8" text-anchor="middle" class="serif" font-size="10.2" font-style="italic" font-weight="700" letter-spacing="0.8" fill="#F0F4F9">"Between dream &amp; reality."</text>
    </g>
  </g>
  <rect x="3" y="3" width="{w-6}" height="{h-6}" fill="none" stroke="{t['border_bold']}" stroke-width="3.2"/>
</svg>'''
    return svg_open(w, h, defs) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 6. SECTION 01 RIGHT: DOSSIER (700 x 420)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_dossier(theme_name: str, gh: dict) -> str:
    t = THEMES[theme_name]
    w, h = 700, 420
    pad_l = 14
    cw = w - pad_l - 6
    defs = f'''
      {bg_dot_pattern("dosDots", t["dot_main"], step=16, r=2.0, op=0.20 if theme_name=="dark" else 0.13)}
      <clipPath id="dClip"><rect x="{pad_l}" y="3" width="{cw}" height="{h-9}"/></clipPath>
    '''
    items = [
        ("NAME", "Immanuel Kristiandika Putra", t["cerulean"], False),
        ("BASE", "Indonesia (UTC+07:00)", t["crimson"], True),
        ("AFFILIATION", gh["company"], t["amber"], False),
        ("SPECIALIZATION", "Full-Stack · Mobile · Cloud", t["cerulean"], False),
        ("HOBBIES", "Automation · Photo · Music · Game", t["slate_green"], False),
        ("STATUS", "S.E.E.S. Lv. 99 · Open to Collab", t["crimson"], False),
    ]
    grid = []
    for i, (lbl, val, col, flag) in enumerate(items):
        r, c = i // 2, i % 2
        ix = pad_l + 20 + c * 324
        iy = 72 + r * 66
        fs = "13.0" if len(val) > 27 else "14.2"
        fg = id_flag(18, 31, 15, 10, t["border_bold"]) if flag else ""
        vx = 40 if flag else 18
        grid.append(f'''
        <g transform="translate({ix},{iy})">
          {slant_shadow(0, 0, 312, 54, 8, 4, 4, t['ink'], '0.45')}
          <path d="{slant(0, 0, 312, 54, 8)}" fill="{t['panel']}" stroke="{t['border_bold']}" stroke-width="1.5"/>
          <polygon points="8,0 16,0 8,54 0,54" fill="{col}"/>
          <text x="20" y="19" class="mono" font-size="9.5" font-weight="900" letter-spacing="1.4" fill="{t['text_muted']}">{esc(lbl)}</text>
          {fg}
          <text x="{vx}" y="41" class="sans" font-size="{fs}" font-weight="800" fill="{t['text']}">{esc(val)}</text>
        </g>''')

    body = f'''
  <g clip-path="url(#dClip)">
    <rect x="{pad_l}" y="3" width="{cw}" height="{h-9}" fill="{t['canvas2']}"/>
    <rect x="{pad_l}" y="3" width="{cw}" height="{h-9}" fill="url(#dosDots)"/>
    {halftone_fade(pad_l + cw - 240, 220, 15, 12, 16, 5.2, t['dot_main'], direction="diag_br", opacity=0.32, anim_class="drift")}

    <text x="{pad_l+cw-16}" y="396" text-anchor="end" class="sans" font-size="68" font-weight="900" font-style="italic"
          fill="{t['ink'] if theme_name=='dark' else t['cerulean']}" opacity="{'0.34' if theme_name=='dark' else '0.10'}">STATUS</text>

    <rect x="{pad_l}" y="3" width="{cw}" height="52" fill="{t['canvas3'] if theme_name=='light' else t['ink']}"/>
    <rect x="{pad_l}" y="52" width="{cw}" height="4" fill="{t['crimson']}"/>
    <circle cx="{pad_l+28}" cy="29" r="5" fill="#FF3D4E" style="animation: pulseRec 1.8s ease-in-out infinite;"/>
    <text x="{pad_l+42}" y="34" class="sans" font-size="16" font-weight="900" font-style="italic" letter-spacing="1.2" fill="#FFFFFF">S.E.E.S. MEMBER FILE <tspan class="mono" font-size="11.5" font-style="normal" fill="#9BCBF2">// IMN-P3R</tspan></text>
    <text x="{pad_l+cw-20}" y="33.5" text-anchor="end" class="mono" font-size="10.5" font-weight="900" letter-spacing="1" fill="#F2F6FC">CONTRACT SEALED</text>

    {"".join(grid)}

    <g transform="translate({pad_l+20}, 276)">
      {rect_shadow(0, 0, 310, 72, 4, 4, t['ink'], '0.5')}
      <rect x="0" y="0" width="310" height="72" fill="{t['paper'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="1.6"/>
      <rect x="0" y="0" width="96" height="18" fill="{t['cerulean']}"/>
      <text x="48" y="13" text-anchor="middle" class="mono" font-size="9" font-weight="900" letter-spacing="1.2" fill="#FFFFFF">POLICY 01</text>
      <text x="16" y="42" class="serif" font-size="15.5" font-weight="700" fill="{t['text']}">「怠惰は革新の母」</text>
      <text x="16" y="61" class="sans" font-size="11.5" font-style="italic" fill="{t['text_sub']}">Laziness is the mother of innovation.</text>

      {rect_shadow(324, 0, 312, 72, 4, 4, t['ink'], '0.5')}
      <rect x="324" y="0" width="312" height="72" fill="{t['paper'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="1.6"/>
      <rect x="324" y="0" width="96" height="18" fill="{t['crimson']}"/>
      <text x="372" y="13" text-anchor="middle" class="mono" font-size="9" font-weight="900" letter-spacing="1.2" fill="#FFFFFF">POLICY 02</text>
      <text x="340" y="42" class="serif" font-size="15.5" font-weight="700" fill="{t['text']}">「継続は力なり」</text>
      <text x="340" y="61" class="sans" font-size="11.5" font-style="italic" fill="{t['text_sub']}">Continuity is power.</text>
    </g>

    <g transform="translate({pad_l+20}, 366)">
      <text x="0" y="14" class="sans" font-size="13" font-weight="900" font-style="italic" fill="{t['text']}">HP</text>
      <text x="28" y="14" class="mono" font-size="12" font-weight="900" fill="{t['sky'] if theme_name=='dark' else t['cerulean']}">999 / 999</text>
      <path d="{slant(0, 20, 294, 12, 5)}" fill="{t['ink']}" opacity="0.35"/>
      <path d="{slant(0, 19, 294, 10, 5)}" fill="{t['slate_green']}"/>

      <text x="324" y="14" class="sans" font-size="13" font-weight="900" font-style="italic" fill="{t['text']}">SP</text>
      <text x="352" y="14" class="mono" font-size="12" font-weight="900" fill="{t['crimson_txt']}">999 / 999</text>
      <text x="636" y="14" text-anchor="end" class="mono" font-size="10" font-weight="900" fill="{t['amber_txt']}">THEURGY MAX</text>
      <path d="{slant(324, 20, 312, 12, 5)}" fill="{t['ink']}" opacity="0.35"/>
      <path d="{slant(324, 19, 312, 10, 5)}" fill="{t['cerulean']}"/>
    </g>
  </g>
  <rect x="{pad_l}" y="3" width="{cw}" height="{h-9}" fill="none" stroke="{t['border_bold']}" stroke-width="3.2"/>
</svg>'''
    return svg_open(w, h, defs) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 7. SECTION 02: PERSONA CARDS W/ OFFICIAL P3 TAROT ARTWORK (1200 x 296)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_skills(theme_name: str, tarot_uris: dict) -> str:
    t = THEMES[theme_name]
    w, h = 1200, 296
    defs = f'''
      {bg_dot_pattern("skDots", t["dot_main"], step=16, r=2.0, op=0.18 if theme_name=="dark" else 0.12)}
      <clipPath id="skClip"><rect x="3" y="3" width="{w-9}" height="{h-9}"/></clipPath>
    '''
    personas = [
        ("0", "THE FOOL", "ORPHEUS", "オルフェウス", "Frontend & Mobile", "React · Next.js · Vue · Angular · Flutter",
         "Composes clean, responsive,", "friction-free web & mobile UI.", "fool", t["cerulean"], "SP 12"),
        ("XIII", "DEATH", "THANATOS", "タナトス", "Backend & Automation", "Node.js · Go · Python · FastAPI · Laravel",
         "Cuts down manual toil with", "resilient APIs & automation.", "death", t["crimson"], "SP 24"),
        ("XX", "JUDGEMENT", "MESSIAH", "メサイア", "Cloud & Architecture", "AWS · GCP · Docker · PostgreSQL · Linux",
         "Anchors scale, reliability,", "and calm cloud architecture.", "judgement", t["amber"], "THEURGY"),
    ]
    cards = []
    for i, (roman, arc, name, jp, role, stack, d1, d2, tk, acc, cost) in enumerate(personas):
        cx, cy, cw, ch = 22 + i * 392, 20, 368, 252
        card_bg = t["paper"] if theme_name == "light" else t["panel"]
        aff_col = t["crimson_txt"] if acc == t["crimson"] else (t["sky"] if theme_name == "dark" and acc == t["cerulean"] else (t["amber_txt"] if acc == t["amber"] else acc))
        tx, ty, tw, th = cx + 18, cy + 48, 82, 116
        cards.append(f'''
        <g>
          {rect_shadow(cx, cy, cw, ch, 6, 6, t['ink'], '0.55')}
          <rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" fill="{card_bg}" stroke="{t['border_bold']}" stroke-width="2.4"/>
          <rect x="{cx+6}" y="{cy+6}" width="{cw-12}" height="{ch-12}" fill="none" stroke="{acc}" stroke-width="1.1" opacity="0.65"/>
          <rect x="{cx}" y="{cy}" width="{cw}" height="34" fill="{acc}"/>
          <text x="{cx+16}" y="{cy+22}" class="serif" font-size="14" font-weight="700" letter-spacing="1.8" fill="#FFFFFF">{esc(roman)} · {esc(arc)}</text>
          <path d="{slant(cx+cw-86, cy+6, 76, 22, 6)}" fill="{t['ink']}"/>
          <text x="{cx+cw-48}" y="{cy+21}" text-anchor="middle" class="mono" font-size="9.8" font-weight="900" fill="#FFFFFF">{esc(cost)}</text>

          {halftone_fade(cx+cw-118, cy+136, 7, 7, 15, 4.2, acc, direction="diag_br", opacity=0.22)}

          <!-- Authentic Official Persona 3 Tarot Mini-Card -->
          <rect x="{tx+4}" y="{ty+4}" width="{tw}" height="{th}" fill="{t['ink']}" opacity="0.55"/>
          <image x="{tx}" y="{ty}" width="{tw}" height="{th}" xlink:href="{tarot_uris[tk]}" preserveAspectRatio="xMidYMid meet"/>
          <rect x="{tx}" y="{ty}" width="{tw}" height="{th}" fill="none" stroke="{t['border_bold']}" stroke-width="1.3"/>

          <!-- Persona Identity & Description -->
          <text x="{cx+114}" y="{cy+72}" class="sans" font-size="25" font-weight="900" font-style="italic" fill="{t['text']}">{esc(name)}</text>
          <text x="{cx+114}" y="{cy+92}" class="sans" font-size="11.5" font-weight="800" fill="{aff_col}">{esc(jp)} · {esc(role)}</text>
          <line x1="{cx+114}" y1="{cy+103}" x2="{cx+cw-18}" y2="{cy+103}" stroke="{t['border']}" stroke-width="1.1"/>
          <text x="{cx+114}" y="{cy+124}" class="sans" font-size="12.4" fill="{t['text_sub']}">{esc(d1)}</text>
          <text x="{cx+114}" y="{cy+142}" class="sans" font-size="12.4" fill="{t['text_sub']}">{esc(d2)}</text>
          <text x="{cx+114}" y="{cy+161}" class="mono" font-size="9.4" font-weight="900" letter-spacing="1" fill="{aff_col}">★ ★ ★ ★ ★ MAX</text>

          <!-- Full-Width Tech Stack Bar -->
          <path d="{slant(cx+18, cy+182, cw-36, 32, 7)}" fill="{t['panel2']}" stroke="{t['border']}" stroke-width="1"/>
          <text x="{cx+cw/2}" y="{cy+202.5}" text-anchor="middle" class="mono" font-size="10.8" font-weight="800" fill="{t['text']}">{esc(stack)}</text>
          <text x="{cx+cw/2}" y="{cy+234}" text-anchor="middle" class="mono" font-size="9.2" font-weight="800" letter-spacing="1.4" fill="{t['text_muted']}">ARCANA AFFINITY // PERSONA EQUIPPED</text>
        </g>''')

    body = f'''
  <g clip-path="url(#skClip)">
    <rect x="3" y="3" width="{w-9}" height="{h-9}" fill="{t['canvas2']}"/>
    <rect x="3" y="3" width="{w-9}" height="{h-9}" fill="url(#skDots)"/>
    {"".join(cards)}
  </g>
  <rect x="3" y="3" width="{w-9}" height="{h-9}" fill="none" stroke="{t['border_bold']}" stroke-width="3"/>
</svg>'''
    return svg_open(w, h, defs) + body


def build_parameters(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 585, 310
    pad_r = 14
    cw = w - pad_r - 6
    cx, cy, R = 138, 178, 82
    axes = [("WEB", 0.95), ("CLOUD", 0.88), ("AUTO", 0.94), ("UI/UX", 0.90), ("MOBILE", 0.90)]

    def poly_pts(scale: float, vals=None) -> str:
        pts = []
        for idx, (_, v) in enumerate(axes):
            ang = math.radians(idx * 72 - 90)
            rr = R * scale * (v if vals else 1.0)
            pts.append(f"{cx + rr * math.cos(ang):.1f},{cy + rr * math.sin(ang):.1f}")
        return " ".join(pts)

    grid_polys = "\n".join(
        f'<polygon points="{poly_pts(s)}" fill="none" stroke="{t["border_bold"]}" stroke-width="1" opacity="{0.22+s*0.38:.2f}"/>'
        for s in (0.33, 0.66, 1.0)
    )
    spokes, labels = [], []
    for idx, (lbl, _) in enumerate(axes):
        ang = math.radians(idx * 72 - 90)
        ex, ey = cx + R * math.cos(ang), cy + R * math.sin(ang)
        lx, ly = cx + (R + 23) * math.cos(ang), cy + (R + 20) * math.sin(ang)
        spokes.append(f'<line x1="{cx}" y1="{cy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{t["border"]}" stroke-width="1"/>')
        labels.append(f'<text x="{lx:.1f}" y="{ly+4:.1f}" text-anchor="middle" class="mono" font-size="10" font-weight="900" fill="{t["text"]}">{lbl}</text>')

    bars = [
        ("ACADEMICS", "Arch", "LV 6 · GENIUS", 6, t["cerulean"], t["sky"] if theme_name=="dark" else t["cerulean"]),
        ("COURAGE", "Cloud", "LV 5 · BADASS", 5, t["crimson"], t["crimson_txt"]),
        ("CHARM", "UI/UX", "LV 6 · POPULAR", 6, t["amber"], t["amber_txt"]),
        ("MASTERY", "Auto", "LV 6 · MAX", 6, t["slate_green"], t["slate_green"]),
    ]
    bar_svg = []
    for i, (stat, sub, rank, lv, fill_c, txt_c) in enumerate(bars):
        by, bx, bw = 76 + i * 56, 276, 266
        segs = "".join(
            f'<path d="{slant(s_i*45, 20, 38, 13, 5)}" fill="{fill_c if s_i < lv else t["panel2"]}" stroke="{t["border_bold"] if s_i < lv else t["border"]}" stroke-width="1"/>'
            for s_i in range(6)
        )
        bar_svg.append(f'''
        <g transform="translate({bx},{by})">
          <text x="0" y="13" class="sans" font-size="12" font-weight="900" font-style="italic" fill="{t['text']}">{esc(stat)} <tspan class="mono" font-size="9" font-style="normal" font-weight="700" fill="{t['text_muted']}">· {esc(sub)}</tspan></text>
          <text x="{bw}" y="13" text-anchor="end" class="mono" font-size="9.6" font-weight="900" fill="{txt_c}">{esc(rank)}</text>
          {segs}
        </g>''')

    defs = f'''
      {bg_dot_pattern("pmDots", t["dot_main"], step=16, r=2.0, op=0.18 if theme_name=="dark" else 0.12)}
      <clipPath id="pmClip"><rect x="3" y="3" width="{cw}" height="{h-9}"/></clipPath>
    '''
    body = f'''
  <g clip-path="url(#pmClip)">
    <rect x="3" y="3" width="{cw}" height="{h-9}" fill="{t['canvas2']}"/>
    <rect x="3" y="3" width="{cw}" height="{h-9}" fill="url(#pmDots)"/>
    {halftone_fade(10, 195, 11, 7, 15, 4.5, t['dot_main'], direction="diag_bl", opacity=0.25, anim_class="drift2")}

    <rect x="3" y="3" width="{cw}" height="48" fill="{t['canvas3'] if theme_name=='light' else t['ink']}"/>
    <rect x="3" y="48" width="{cw}" height="4" fill="{t['cerulean']}"/>
    <text x="20" y="32" class="sans" font-size="15.5" font-weight="900" font-style="italic" letter-spacing="1.2" fill="#FFFFFF">SOCIAL STATS <tspan class="mono" font-size="11" font-style="normal" fill="#9BCBF2">// PARAMETERS</tspan></text>
    <text x="{cw-16}" y="31.5" text-anchor="end" class="mono" font-size="10" font-weight="900" fill="#FFE0E3">RANK MAX</text>

    {grid_polys}
    {"".join(spokes)}
    <polygon points="{poly_pts(1.0, vals=True)}" fill="{t['cerulean']}" fill-opacity="0.34" stroke="{t['border_bold']}" stroke-width="2.4"/>
    {"".join(labels)}
    <circle cx="{cx}" cy="{cy}" r="3.5" fill="{t['crimson']}"/>

    <line x1="258" y1="70" x2="258" y2="284" stroke="{t['border']}" stroke-width="1.4" stroke-dasharray="4 4"/>
    {"".join(bar_svg)}
  </g>
  <rect x="3" y="3" width="{cw}" height="{h-9}" fill="none" stroke="{t['border_bold']}" stroke-width="3.2"/>
</svg>'''
    return svg_open(w, h, defs) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 8. SECTION 03 (NEW!): FEATURED MISSIONS / ELIZABETH'S REQUESTS (594 x 168 each, 2x2 clickable!)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_quest_card(
    theme_name: str,
    req_no: str,
    title: str,
    subtitle: str,
    desc: str,
    tags: list[str],
    badge: str,
    acc_key: str,
    pad_side: str = "right",
) -> str:
    t = THEMES[theme_name]
    acc = t[acc_key]
    w, h = 594, 168
    px = 0 if pad_side == "right" else 10
    cw = w - 16
    defs = f'''
      {bg_dot_pattern("qDots", t["dot_main"], step=14, r=1.8, op=0.16 if theme_name=="dark" else 0.11)}
      <clipPath id="qClip"><rect x="{px+3}" y="3" width="{cw}" height="{h-11}"/></clipPath>
    '''
    chips = []
    tx = px + 22
    for tg in tags:
        tw = max(62, int(len(tg) * 7.4 + 22))
        chips.append(
            f'<path d="{slant(tx, 118, tw, 24, 5)}" fill="{t["panel2"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="{tx + tw/2:.1f}" y="134" text-anchor="middle" class="mono" font-size="9.6" font-weight="800" fill="{t["text"]}">{esc(tg)}</text>'
        )
        tx += tw + 8

    body = f'''
  {rect_shadow(px+3, 3, cw, h-11, 5, 5, t['ink'], '0.5')}
  <g clip-path="url(#qClip)">
    <rect x="{px+3}" y="3" width="{cw}" height="{h-11}" fill="{t['paper'] if theme_name=='light' else t['panel']}"/>
    <rect x="{px+3}" y="3" width="{cw}" height="{h-11}" fill="url(#qDots)"/>
    {halftone_fade(px+cw-165, 38, 11, 8, 15, 4.4, acc, direction="diag_br", opacity=0.25)}

    <!-- Top Request Header Strip -->
    <rect x="{px+3}" y="3" width="{cw}" height="34" fill="{acc}"/>
    <path d="{slant(px+12, 8, 92, 24, 6)}" fill="{t['ink']}"/>
    <text x="{px+58}" y="24" text-anchor="middle" class="mono" font-size="10.2" font-weight="900" letter-spacing="1.2" fill="#FFFFFF">{esc(req_no)}</text>
    <text x="{px+114}" y="24.5" class="mono" font-size="10.2" font-weight="900" letter-spacing="1.2" fill="#FFFFFF">{esc(subtitle)}</text>

    <path d="{slant(px+cw-114, 8, 108, 24, 6)}" fill="{t['paper']}"/>
    <text x="{px+cw-60}" y="24" text-anchor="middle" class="mono" font-size="9.6" font-weight="900" fill="#0A1730">{esc(badge)}</text>

    <!-- Project Title & Description -->
    <text x="{px+22}" y="72" class="sans" font-size="22" font-weight="900" font-style="italic" fill="{t['text']}">{esc(title)}</text>
    <text x="{px+22}" y="98" class="sans" font-size="12.6" font-weight="600" fill="{t['text_sub']}">{esc(desc)}</text>

    {"".join(chips)}

    <text x="{px+cw-18}" y="135" text-anchor="end" class="mono" font-size="10" font-weight="900" letter-spacing="1" fill="{t['crimson_txt'] if acc_key=='crimson' else (t['sky'] if theme_name=='dark' and acc_key=='cerulean' else (t['amber_txt'] if acc_key=='amber' else acc))}">OPEN REPO ↗</text>
  </g>
  <rect x="{px+3}" y="3" width="{cw}" height="{h-11}" fill="none" stroke="{t['border_bold']}" stroke-width="2.6"/>
</svg>'''
    return svg_open(w, h, defs) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 9. SECTION 04: EQUIP / ARSENAL (1200 x 396)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_arsenal(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 1200, 396
    defs = f'''
      {bg_dot_pattern("arDots", t["dot_main"], step=16, r=2.0, op=0.18 if theme_name=="dark" else 0.11)}
      <clipPath id="arClip"><rect x="3" y="3" width="{w-9}" height="{h-9}"/></clipPath>
    '''
    categories = [
        ("LANGUAGES", "言語 · 06", t["cerulean"], [
            ("JavaScript", "#D4B300"), ("TypeScript", "#2B6FB8"), ("Python", "#2E6A99"),
            ("Go", "#008EA8"), ("PHP", "#666AA3"), ("Java", "#CC5F00"),
        ]),
        ("FRONTEND", "フロントエンド · 05", t["canvas3"] if theme_name=="light" else t["sky"], [
            ("React", "#2EA3C4"), ("Next.js", t["text"]), ("Vue", "#319468"),
            ("Angular", "#C41E2D"), ("Tailwind CSS", "#0891B2"),
        ]),
        ("BACKEND", "バックエンド · 04", t["crimson"], [
            ("Node.js", "#4B833C"), ("Laravel", "#D9261C"),
            ("FastAPI", "#007F73"), ("Express", t["text_sub"]),
        ]),
        ("MOBILE", "モバイル · 03", t["amber"], [
            ("Flutter", "#02569B"), ("React Native", "#2EA3C4"), ("Android", "#2EA363"),
        ]),
        ("DATABASE & CLOUD", "DB & クラウド · 06", t["cerulean"], [
            ("MongoDB", "#39823A"), ("MySQL", "#39688A"), ("PostgreSQL", "#3358B8"),
            ("Docker", "#1B7AC4"), ("AWS", "#CC7A00"), ("GCP", "#2E6CD4"),
        ]),
        ("TOOLS & WORKSPACE", "ツール · 04", t["slate_green"], [
            ("Git", "#CC3D24"), ("VS Code", "#0064AD"), ("Figma", "#D43C15"), ("Linux", "#B58900"),
        ]),
    ]
    mods = []
    for idx, (en, jp, acc, items) in enumerate(categories):
        col_i, row_i = idx % 3, idx // 3
        mx, my, mw, mh = 22 + col_i * 392, 22 + row_i * 182, 368, 162
        chips = []
        cx, cy = 16, 58
        for name, dot_c in items:
            chw = max(68, int(len(name) * 7.8 + 30))
            if cx + chw > mw - 16:
                cx = 16
                cy += 44
            chips.append(f'''
            <g transform="translate({mx+cx},{my+cy})">
              {slant_shadow(0, 0, chw, 32, 6, 2.5, 2.5, t['ink'], '0.35')}
              <path d="{slant(0, 0, chw, 32, 6)}" fill="{t['panel2']}" stroke="{t['border_bold']}" stroke-width="1"/>
              <rect x="11" y="11" width="10" height="10" fill="{dot_c}"/>
              <text x="28" y="20.5" class="sans" font-size="12" font-weight="800" fill="{t['text']}">{esc(name)}</text>
            </g>''')
            cx += chw + 9
        mods.append(f'''
        <g>
          {rect_shadow(mx, my, mw, mh, 5, 5, t['ink'], '0.45')}
          <rect x="{mx}" y="{my}" width="{mw}" height="{mh}" fill="{t['paper'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="2"/>
          <rect x="{mx}" y="{my}" width="{mw}" height="38" fill="{acc}"/>
          <text x="{mx+16}" y="{my+24}" class="sans" font-size="13.5" font-weight="900" font-style="italic" letter-spacing="1.2" fill="#FFFFFF">{esc(en)}</text>
          <text x="{mx+mw-16}" y="{my+24}" text-anchor="end" class="sans" font-size="11" font-weight="800" fill="#F0F5FC">{esc(jp)}</text>
          {"".join(chips)}
        </g>''')

    body = f'''
  <g clip-path="url(#arClip)">
    <rect x="3" y="3" width="{w-9}" height="{h-9}" fill="{t['canvas2']}"/>
    <rect x="3" y="3" width="{w-9}" height="{h-9}" fill="url(#arDots)"/>
    {"".join(mods)}
  </g>
  <rect x="3" y="3" width="{w-9}" height="{h-9}" fill="none" stroke="{t['border_bold']}" stroke-width="3"/>
</svg>'''
    return svg_open(w, h, defs) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 10. SECTION 05: BATTLE HEADER (520 x 260) & COHESIVE P3 LIVE TELEMETRY (1200 x 236)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_battle_header(theme_name: str, gh: dict) -> str:
    t = THEMES[theme_name]
    w, h = 520, 260
    pad_l = 14
    cw = w - pad_l - 6
    defs = f'''
      {bg_dot_pattern("bhDots", t["dot_main"], step=15, r=2.0, op=0.22 if theme_name=="dark" else 0.14)}
      <clipPath id="bhClip"><rect x="{pad_l}" y="3" width="{cw}" height="{h-9}"/></clipPath>
    '''
    body = f'''
  <g clip-path="url(#bhClip)">
    <rect x="{pad_l}" y="3" width="{cw}" height="{h-9}" fill="{t['canvas2']}"/>
    <rect x="{pad_l}" y="3" width="{cw}" height="{h-9}" fill="url(#bhDots)"/>
    <polygon points="{pad_l+255},0 {w},0 {w},{h} {pad_l+175},{h}" fill="{t['crimson']}" opacity="0.90"/>
    {halftone_fade(pad_l+185, 16, 17, 15, 16, 4.8, "#0A1730", direction="right", opacity=0.30, anim_class="drift")}

    <rect x="{pad_l}" y="3" width="12" height="{h-9}" fill="{t['crimson']}"/>

    <g transform="translate({pad_l+28}, 22)">
      {slant_shadow(0, 0, 172, 28, 8, 3, 3, t['ink'], '0.55')}
      <path d="{slant(0, 0, 172, 28, 8)}" fill="{t['ink']}"/>
      <text x="86" y="18.5" text-anchor="middle" class="mono" font-size="11" font-weight="900" letter-spacing="1.4" fill="#FFFFFF">HOLD UP! · 1 MORE</text>
    </g>
    <text x="{pad_l+cw-16}" y="40" text-anchor="end" class="mono" font-size="10.5" font-weight="900" fill="#FFFFFF">TARTARUS · F264</text>

    <text x="{pad_l+31}" y="99" class="sans" font-size="35" font-weight="900" font-style="italic" fill="{t['ink']}" opacity="0.6">ALL-OUT ATTACK</text>
    <text x="{pad_l+28}" y="95" class="sans" font-size="35" font-weight="900" font-style="italic" fill="#FFFFFF">ALL-OUT ATTACK</text>
    <text x="{pad_l+30}" y="122" class="mono" font-size="12.5" font-weight="900" letter-spacing="1.5" fill="{'#F0F6FC' if theme_name=='dark' else '#0A1730'}">DONE AND DUSTED // <tspan fill="#FFFFFF">戦績記録</tspan></text>

    <g transform="translate({pad_l+28}, 148)">
      {rect_shadow(0, 0, 212, 46, 3, 3, t['ink'], '0.5')}
      <rect x="0" y="0" width="212" height="46" fill="{t['paper'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="1.6"/>
      <text x="14" y="18" class="mono" font-size="9" font-weight="900" fill="{t['text_muted']}">LATEST DEPLOY</text>
      <text x="14" y="36" class="mono" font-size="11.5" font-weight="900" fill="{t['sky'] if theme_name=='dark' else t['cerulean']}">{esc(gh['last_repo'][:18])}</text>

      {rect_shadow(224, 0, 212, 46, 3, 3, t['ink'], '0.5')}
      <rect x="224" y="0" width="212" height="46" fill="{t['ink']}"/>
      <text x="238" y="18" class="mono" font-size="9" font-weight="900" fill="#A7C4E8">COMMIT ETHOS</text>
      <text x="238" y="36" class="mono" font-size="12" font-weight="900" fill="#FFFFFF">CLEAN · DAILY · SHIP</text>
    </g>

    <rect x="{pad_l+28}" y="210" width="320" height="28" fill="{t['paper']}"/>
    <text x="{pad_l+40}" y="229" class="serif" font-size="12.5" font-weight="700" font-style="italic" fill="#0A1730">「数字は嘘をつかない」— Numbers don't lie.</text>
  </g>
  <rect x="{pad_l}" y="3" width="{cw}" height="{h-9}" fill="none" stroke="{t['border_bold']}" stroke-width="3.2"/>
</svg>'''
    return svg_open(w, h, defs) + body


def build_telemetry(theme_name: str, cal: dict, gh: dict) -> str:
    """100% Self-Hosted Persona 3 Matte Print Live GitHub Stats, Streaks & Language Bar."""
    t = THEMES[theme_name]
    w, h = 1200, 246
    defs = f'''
      {bg_dot_pattern("tmDots", t["dot_main"], step=16, r=2.0, op=0.18 if theme_name=="dark" else 0.11)}
      <clipPath id="tmClip"><rect x="3" y="3" width="{w-9}" height="{h-9}"/></clipPath>
    '''
    cur_txt = f"CURRENT: {gh['current_streak']}D" if gh["current_streak"] > 0 else f"SYNC {cal['month_abbr']} {cal['day_num']}"
    kpis = [
        ("CONTRIBUTIONS (1Y)", str(gh["contributions_1y"]), f"{gh['active_days']} ACTIVE DAYS", t["cerulean"]),
        ("LONGEST STREAK", f"{gh['longest_streak']}D", cur_txt, t["crimson"]),
        ("PUBLIC REPOS", str(gh["public_repos"]), f"SINCE {gh['since_year']}", t["canvas3"] if theme_name=="light" else t["sky"]),
        ("STARS EARNED", f"★ {gh['total_stars']}", "RECOGNITION", t["amber"]),
        ("FOLLOWERS", str(gh["followers"]), f"FOLLOWING {gh['following']}", t["slate_green"]),
    ]
    kpi_svg = []
    for i, (lbl, val, sub, acc) in enumerate(kpis):
        kx = 24 + i * 232
        sub_c = t["crimson_txt"] if acc == t["crimson"] else (t["sky"] if theme_name == "dark" and acc == t["cerulean"] else (t["amber_txt"] if acc == t["amber"] else acc))
        kpi_svg.append(f'''
        <g transform="translate({kx}, 22)">
          {rect_shadow(0, 0, 218, 96, 4, 4, t['ink'], '0.45')}
          <rect x="0" y="0" width="218" height="96" fill="{t['paper'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="2"/>
          <rect x="0" y="0" width="7" height="96" fill="{acc}"/>
          <text x="18" y="23" class="mono" font-size="9.2" font-weight="900" letter-spacing="1.1" fill="{t['text_muted']}">{esc(lbl)}</text>
          <text x="18" y="62" class="sans" font-size="33" font-weight="900" font-style="italic" fill="{t['text']}">{esc(val)}</text>
          <text x="18" y="83" class="mono" font-size="9" font-weight="800" letter-spacing="0.8" fill="{sub_c}">{esc(sub)}</text>
        </g>''')

    p3_lang_colors = ["#1B55B0", "#2E84C9", "#C81F2F", "#D98A30", "#3E9B8F"]
    bar_x, bar_y, bar_w, bar_h = 24, 158, 1146, 22
    segs, legends = [], []
    cur_x, leg_x = bar_x, 24
    for idx, (lname, pct) in enumerate(gh["top_langs"]):
        col = p3_lang_colors[idx % len(p3_lang_colors)]
        sw = max(8.0, bar_w * pct / 100.0)
        if idx == len(gh["top_langs"]) - 1:
            sw = max(8.0, (bar_x + bar_w) - cur_x)
        segs.append(f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{sw:.1f}" height="{bar_h}" fill="{col}"/>')
        cur_x += sw
        legends.append(f'''
        <g transform="translate({leg_x}, 198)">
          <rect x="0" y="0" width="12" height="12" fill="{col}" stroke="{t['border_bold']}" stroke-width="1"/>
          <text x="19" y="10.5" class="mono" font-size="11.2" font-weight="900" fill="{t['text']}">{esc(lname)} <tspan fill="{t['text_muted']}" font-weight="700">{pct:.1f}%</tspan></text>
        </g>''')
        leg_x += max(155, len(lname) * 10 + 95)

    body = f'''
  <g clip-path="url(#tmClip)">
    <rect x="3" y="3" width="{w-9}" height="{h-9}" fill="{t['canvas2']}"/>
    <rect x="3" y="3" width="{w-9}" height="{h-9}" fill="url(#tmDots)"/>
    {halftone_fade(910, 124, 18, 7, 16, 4.4, t['dot_main'], direction="diag_br", opacity=0.26)}

    {"".join(kpi_svg)}

    <text x="24" y="146" class="mono" font-size="10.2" font-weight="900" letter-spacing="1.6" fill="{t['text']}">MOST USED LANGUAGES // <tspan fill="{t['sky'] if theme_name=='dark' else t['cerulean']}">SELF-HOSTED LIVE TELEMETRY (ZERO DOWNTIME)</tspan></text>
    <text x="{w-30}" y="146" text-anchor="end" class="mono" font-size="9.5" font-weight="800" fill="{t['text_muted']}">LAST PUSH: {esc(gh['last_push'])} · {esc(gh['last_repo'])}</text>

    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="{t['ink']}" opacity="0.35"/>
    {"".join(segs)}
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="none" stroke="{t['border_bold']}" stroke-width="1.8"/>

    {"".join(legends)}
  </g>
  <rect x="3" y="3" width="{w-9}" height="{h-9}" fill="none" stroke="{t['border_bold']}" stroke-width="3"/>
</svg>'''
    return svg_open(w, h, defs) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 11. SECTION 06: SOCIAL LINK CARD (700 x 420)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_slink_card(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 700, 420
    pad_l = 14
    cw = w - pad_l - 6
    defs = f'''
      <linearGradient id="slBand" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#D98A30"/>
        <stop offset="50%" stop-color="#2E84C9"/>
        <stop offset="100%" stop-color="#0F3C8A"/>
      </linearGradient>
      {bg_dot_pattern("slDots", t["dot_main"], step=16, r=2.0, op=0.18 if theme_name=="dark" else 0.12)}
      <clipPath id="slClip"><rect x="{pad_l}" y="3" width="{cw}" height="{h-9}"/></clipPath>
    '''
    swatches = [
        ("#0B1B38", "PRUSSIAN NIGHT", "Matte Dark Hour"),
        ("#1B55B0", "ROYAL COBALT", "P3 Graphic Base"),
        ("#2E84C9", "CERULEAN SKY", "Original P3 Blue"),
        ("#F0F4F9", "PRINT PAPER", "High-Contrast Ink"),
        ("#C81F2F", "S.E.E.S. CRIMSON", "Armband Accent"),
        ("#D98A30", "SUNSET OCHRE", "Aigis Train Sky"),
    ]
    sw = []
    for i, (hx, nm, desc) in enumerate(swatches):
        r, c = i // 2, i % 2
        sx, sy = pad_l + 20 + c * 324, 104 + r * 58
        sw.append(f'''
        <g transform="translate({sx},{sy})">
          {rect_shadow(0, 0, 310, 48, 3, 3, t['ink'], '0.45')}
          <rect x="0" y="0" width="310" height="48" fill="{t['paper'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="1.4"/>
          <rect x="9" y="9" width="30" height="30" fill="{hx}" stroke="{t['border_bold']}" stroke-width="1"/>
          <text x="50" y="21.5" class="mono" font-size="10.8" font-weight="900" fill="{t['text']}">{esc(nm)}</text>
          <text x="50" y="36.5" class="mono" font-size="9.5" fill="{t['text_muted']}">{esc(hx)} · {esc(desc)}</text>
        </g>''')

    interests = [
        ("自動化", "Automation", t["cerulean"]),
        ("写真", "Photography", t["amber"]),
        ("音楽", "Music", t["crimson"]),
        ("学習", "Learning", t["slate_green"]),
        ("ゲーム", "Gaming", t["canvas3"] if theme_name=="light" else t["sky"]),
    ]
    int_svg = []
    ix_cur = pad_l + 20
    for jp, en, col in interests:
        iw = 119
        int_svg.append(f'''
        <g transform="translate({ix_cur}, 314)">
          {rect_shadow(0, 0, iw, 56, 3, 3, t['ink'], '0.45')}
          <rect x="0" y="0" width="{iw}" height="56" fill="{t['paper'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="1.4"/>
          <rect x="0" y="0" width="{iw}" height="6" fill="{col}"/>
          <text x="{iw/2}" y="30" text-anchor="middle" class="sans" font-size="14" font-weight="900" fill="{t['text']}">{esc(jp)}</text>
          <text x="{iw/2}" y="46" text-anchor="middle" class="mono" font-size="9.2" font-weight="700" fill="{t['text_muted']}">{esc(en)}</text>
        </g>''')
        ix_cur += iw + 10

    stars = " ".join(
        f'<polygon points="{pad_l+466+i*18},44 {pad_l+471+i*18},52 {pad_l+461+i*18},52" fill="{t["amber"] if i < 5 else "#FFFFFF"}"/>'
        for i in range(10)
    )
    body = f'''
  <g clip-path="url(#slClip)">
    <rect x="{pad_l}" y="3" width="{cw}" height="{h-9}" fill="{t['canvas2']}"/>
    <rect x="{pad_l}" y="3" width="{cw}" height="{h-9}" fill="url(#slDots)"/>
    {halftone_fade(pad_l+4, 150, 12, 16, 16, 4.4, t['amber'], direction="diag_bl", opacity=0.20, anim_class="drift2")}

    <rect x="{pad_l}" y="3" width="{cw}" height="66" fill="url(#slBand)"/>
    <text x="{pad_l+20}" y="29" class="mono" font-size="10.2" font-weight="900" letter-spacing="1.4" fill="#FFF3E0">SOCIAL LINK // 0 · THE FOOL → XXI · THE WORLD</text>
    <text x="{pad_l+20}" y="55" class="sans" font-size="22" font-weight="900" font-style="italic" fill="#FFFFFF">AESTHETIC &amp; MEMORIES <tspan font-size="13.5" font-style="normal" font-weight="700" fill="#E6F2FF">· 色彩と趣味</tspan></text>
    <text x="{pad_l+cw-22}" y="29" text-anchor="end" class="mono" font-size="10" font-weight="900" letter-spacing="1.2" fill="#FFFFFF">RANK MAX · 10 / 10</text>
    {stars}

    <text x="{pad_l+22}" y="94" class="mono" font-size="10.2" font-weight="900" letter-spacing="1.4" fill="{t['text']}">AUTHENTIC P3 PRINT PALETTE</text>
    {"".join(sw)}

    <line x1="{pad_l+20}" y1="286" x2="{pad_l+cw-20}" y2="286" stroke="{t['border']}" stroke-width="1.2"/>
    <text x="{pad_l+22}" y="305" class="mono" font-size="10.2" font-weight="900" letter-spacing="1.4" fill="{t['amber_txt']}">IWATODAI DORM // OFF-DUTY INTERESTS</text>
    {"".join(int_svg)}

    <text x="{pad_l + cw/2}" y="396" text-anchor="middle" class="serif" font-size="12.5" font-weight="700" font-style="italic" fill="{t['text_sub']}">"Until the train reaches its final stop, every line of code is a bond worth keeping."</text>
  </g>
  <rect x="{pad_l}" y="3" width="{cw}" height="{h-9}" fill="none" stroke="{t['border_bold']}" stroke-width="3.2"/>
</svg>'''
    return svg_open(w, h, defs) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 12. SECTION 07: PRIMARY UPLINKS (PORTFOLIO + DIRECT EMAIL, 594 x 72 each) & SOCIAL BUTTONS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_primary_uplink(
    theme_name: str,
    tab: str,
    sub: str,
    main_text: str,
    cta: str,
    tab_acc_key: str,
    pad_side: str = "right",
) -> str:
    t = THEMES[theme_name]
    acc = t[tab_acc_key]
    w, h = 594, 72
    px = 0 if pad_side == "right" else 10
    cw = w - 16
    fs = "15.5" if len(main_text) > 26 else "17.5"
    body = f'''
  {slant_shadow(px+4, 4, cw, h-12, 12, 5, 5, t['ink'], '0.55')}
  <path d="{slant(px+4, 4, cw, h-12, 12)}" fill="{t['canvas3'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="2.2"/>
  <path d="{slant(px+4, 4, 134, h-12, 12)}" fill="{acc}"/>
  {halftone_fade(px+360, 12, 8, 4, 14, 3.2, t['dot_main'], direction="right", opacity=0.30)}
  <text x="{px+71}" y="38.5" text-anchor="middle" class="mono" font-size="11" font-weight="900" letter-spacing="1.2" fill="#FFFFFF">{esc(tab)}</text>
  <text x="{px+150}" y="27" class="mono" font-size="9.2" font-weight="800" letter-spacing="1.3" fill="#9BCBF2">{esc(sub)}</text>
  <text x="{px+150}" y="49" class="sans" font-size="{fs}" font-weight="900" font-style="italic" fill="#FFFFFF">{esc(main_text)}</text>
  <path d="{slant(px+cw-114, 16, 100, 34, 8)}" fill="{t['paper']}"/>
  <text x="{px+cw-64}" y="37.5" text-anchor="middle" class="mono" font-size="10.5" font-weight="900" letter-spacing="1" fill="#0A1730">{esc(cta)}</text>
</svg>'''
    return svg_open(w, h) + body


def build_btn(theme_name: str, ch: str, plat: str, handle: str, accent_key: str) -> str:
    t = THEMES[theme_name]
    acc = t[accent_key]
    w, h = 276, 66
    fs = "13" if len(handle) > 17 else "15.2"
    body = f'''
  {slant_shadow(3, 3, w-9, h-9, 10, 4, 4, t['ink'], '0.55')}
  <path d="{slant(3, 3, w-9, h-9, 10)}" fill="{t['paper'] if theme_name=='light' else t['panel']}" stroke="{t['border_bold']}" stroke-width="2"/>
  <polygon points="15,3 24,3 14,60 5,60" fill="{acc}"/>
  {halftone_fade(w-76, 12, 4, 3, 12, 3.0, acc, direction="right", opacity=0.35)}
  <text x="29" y="24" class="mono" font-size="9.8" font-weight="900" letter-spacing="1.2" fill="{acc}">{esc(ch)} // {esc(plat)}</text>
  <text x="27" y="47" class="sans" font-size="{fs}" font-weight="900" font-style="italic" fill="{t['text']}">{esc(handle)}</text>
  <text x="{w-24}" y="53" text-anchor="end" class="mono" font-size="9" font-weight="900" fill="{t['text_muted']}">LINK ↗</text>
</svg>'''
    return svg_open(w, h) + body


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 13. FULL-WIDTH FOOTER (1200 x 196) — No Duplicate Avatar GIF!
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def build_footer(theme_name: str, poles_uri: str, cal: dict) -> str:
    t = THEMES[theme_name]
    w, h = 1200, 196
    defs = f'''
      {bg_dot_pattern("ftDots", t["dot_main"], step=16, r=2.0, op=0.18 if theme_name=="dark" else 0.12)}
      <clipPath id="fClip"><rect x="3" y="3" width="{w-6}" height="{h-6}"/></clipPath>
    '''
    body = f'''
  <g clip-path="url(#fClip)">
    <rect x="3" y="3" width="{w-6}" height="{h-6}" fill="{t['canvas2']}"/>
    <image x="3" y="0" width="{w-6}" height="{h}" xlink:href="{poles_uri}" preserveAspectRatio="xMidYMid slice" opacity="{t['poles_op']}"/>
    <rect x="3" y="3" width="{w-6}" height="{h-6}" fill="url(#ftDots)"/>
    {halftone_fade(760, 14, 26, 11, 17, 4.8, t['dot_main'], direction="right", opacity=0.30, anim_class="drift")}

    <rect x="3" y="3" width="14" height="{h-6}" fill="{t['crimson']}"/>
    {p3_moon_clock(104, 98, 54, t['border_bold'], t['panel'], t['text'], t['crimson'])}

    <g transform="translate(192, 28)">
      <text x="0" y="19" class="mono" font-size="10.8" font-weight="900" letter-spacing="2" fill="{t['sky'] if theme_name=='dark' else t['cerulean']}">DARK HOUR LOGOFF // <tspan fill="{t['crimson_txt']}">S.E.E.S. TERMINAL</tspan></text>
      <text x="2" y="61" class="sans" font-size="34" font-weight="900" font-style="italic" fill="{t['ink']}" opacity="{'0.6' if theme_name=='dark' else '0.14'}">ありがとう — Thank You For Visiting</text>
      <text x="0" y="59" class="sans" font-size="34" font-weight="900" font-style="italic" fill="{t['text']}">ありがとう — Thank You For Visiting</text>
      <text x="0" y="90" class="serif" font-size="14.5" font-weight="700" fill="{t['amber_txt']}">「七転八起」— Fall seven times, rise eight.   <tspan fill="{t['cerulean']}">·</tspan>   <tspan fill="{t['text']}">「一期一会」— One moment, one meeting.</tspan></text>

      <line x1="0" y1="108" x2="780" y2="108" stroke="{t['border_bold']}" stroke-width="1.2" opacity="0.45"/>
      <text x="0" y="132" class="mono" font-size="11.5" font-weight="800" letter-spacing="0.8" fill="{t['text_sub']}">IMMANUEL KRISTIANDIKA PUTRA (@ImanNE1)  ·  INDONESIA</text>
      {id_flag(384, 122, 16, 10, t['border_bold'])}
      <text x="408" y="132" class="mono" font-size="11.5" font-weight="800" letter-spacing="0.8" fill="{t['text_sub']}">·  SYNCED {esc(cal['month_year'])}</text>
      <text x="0" y="152" class="serif" font-size="12" font-style="italic" fill="{t['text_muted']}">"Memento Mori — Remember, every commit counts. See you in the next Dark Hour."</text>
    </g>

    <!-- Right-side subtle live moon badge -->
    <g transform="translate(1062, 54)">
      {rect_shadow(0, 0, 106, 88, 4, 4, t['ink'], '0.45')}
      <rect x="0" y="0" width="106" height="88" fill="{t['ink']}" stroke="{t['border_bold']}" stroke-width="1.8"/>
      {moon_disc(53, 34, 18, cal['phase_frac'], "#F6D46B" if cal['phase_name']=="FULL MOON" else "#F2F6FC", "#0B1B38", "#9BCBF2")}
      <text x="53" y="68" text-anchor="middle" class="mono" font-size="8.6" font-weight="900" fill="#9BCBF2">{esc(cal['month_abbr'])} {esc(cal['day_num'])}</text>
      <text x="53" y="80" text-anchor="middle" class="mono" font-size="8" font-weight="800" fill="#FFFFFF">FULL: {esc(cal['full_countdown'])}</text>
    </g>

    {p3_bubbles([(960,185,6,6.2,0.2),(1020,192,4.5,7.0,1.4),(1140,184,7,5.8,0.8)], "#FFFFFF" if theme_name=="dark" else t["cerulean"])}
  </g>
  <rect x="3" y="3" width="{w-6}" height="{h-6}" fill="none" stroke="{t['border_bold']}" stroke-width="3.6"/>
</svg>'''
    return svg_open(w, h, defs) + body


def main():
    cal = compute_wib_and_moon()
    gh = fetch_github_telemetry()
    print(f"WIB Date: {cal['month_abbr']} {cal['day_num']} ({cal['weekday']}) | Moon: {cal['phase_name']} ({cal['illum_pct']}%, Full: {cal['full_countdown']})")
    print(f"GitHub: {gh['public_repos']} repos, {gh['total_stars']} stars, top langs={gh['top_langs']}")

    uri_makoto = load_b64_img(SRC_DIR / "makoto.jpg")
    uri_poles = load_b64_img(SRC_DIR / "poles.jpg")
    uri_fool = load_b64_img(SRC_DIR / "fool_tarot.png")
    tarot_uris = {
        "fool": uri_fool,
        "death": load_b64_img(SRC_DIR / "death_tarot.png"),
        "judgement": load_b64_img(SRC_DIR / "judgement_tarot.png"),
    }

    navs = [
        ("nav-01", "01", "STATUS", False),
        ("nav-02", "02", "PERSONA", False),
        ("nav-03", "03", "MISSIONS", True),
        ("nav-04", "04", "EQUIP", False),
        ("nav-05", "05", "TARTARUS", False),
        ("nav-06", "06", "SOCIAL", False),
        ("nav-07", "07", "COMMS", False),
    ]
    sections = [
        ("sec-01", "01", "STATUS", "S.E.E.S. DOSSIER", "人物記録 · PROFILE"),
        ("sec-02", "02", "PERSONA", "WILD CARD & STATS", "ペルソナ · SKILLS"),
        ("sec-03", "03", "REQUESTS", "FEATURED MISSIONS", "依頼記録 · PROJECTS"),
        ("sec-04", "04", "EQUIP", "ARSENAL & LOADOUT", "装備構成 · STACK"),
        ("sec-05", "05", "TARTARUS", "BATTLE TELEMETRY", "戦績記録 · RECORDS"),
        ("sec-06", "06", "SOCIAL", "LINK & MEMORIES", "記憶の記録 · ARCHIVE"),
        ("sec-07", "07", "COMMS", "TERMINAL UPLINK", "通信接続 · CONNECT"),
    ]
    s_iot1 = gh["repo_stars"].get("iot_itvokasi_immanuel", 3)
    s_iot2 = gh["repo_stars"].get("IoT_Web_and_Mobile_SensorPh_and_SensorTemperature", 1)
    quests = [
        ("quest-01", "REQ. 01", "cmlabs-hris-team5", "WEB PLATFORM · VERCEL",
         "Modern team HRIS web application for attendance & employee ops.",
         ["TypeScript", "Next.js", "Vercel"], "LIVE DEMO", "cerulean", "right"),
        ("quest-02", "REQ. 02", "iot_itvokasi_immanuel", "VOKASI UB · IOT SYSTEM",
         "IoT monitoring & progress reporting platform for Fakultas Vokasi UB.",
         ["Laravel", "Blade", "PHP", "C++"], f"★ {s_iot1} · IOT", "crimson", "left"),
        ("quest-03", "REQ. 03", "IoT Sensor Web & Mobile", "TELEMETRY · PH & TEMP",
         "Real-time pH & temperature sensor dashboard across web and mobile.",
         ["PHP", "JavaScript", "IoT API"], f"★ {s_iot2} · DUAL", "amber", "right"),
        ("quest-04", "REQ. 04", "product-management", "FULL-STACK · BNSP SUITE",
         "End-to-end product catalog & inventory platform with Laravel REST API.",
         ["TypeScript", "Laravel", "REST"], "FULL-STACK", "slate_green", "left"),
    ]
    btns = [
        ("btn-x", "CH-02", "X / TWITTER", "@Neiko68438496", "cerulean"),
        ("btn-linkedin", "CH-03", "LINKEDIN", "Immanuel KP", "amber_txt"),
        ("btn-instagram", "CH-04", "INSTAGRAM", "@immanuelkristiandika", "crimson_txt"),
        ("btn-stackoverflow", "CH-05", "STACK OVERFLOW", "Immanuel K. Putra", "slate_green"),
    ]

    for theme in ("dark", "light"):
        outputs = {
            f"hero-{theme}.svg": build_hero(theme, uri_makoto, uri_poles, cal),
            f"title-rail-{theme}.svg": build_title_rail(theme, cal, gh),
            f"velvet-card-{theme}.svg": build_velvet_card(theme, uri_fool),
            f"dossier-{theme}.svg": build_dossier(theme, gh),
            f"skills-{theme}.svg": build_skills(theme, tarot_uris),
            f"parameters-{theme}.svg": build_parameters(theme),
            f"arsenal-{theme}.svg": build_arsenal(theme),
            f"battle-header-{theme}.svg": build_battle_header(theme, gh),
            f"telemetry-{theme}.svg": build_telemetry(theme, cal, gh),
            f"slink-card-{theme}.svg": build_slink_card(theme),
            f"btn-portfolio-{theme}.svg": build_primary_uplink(
                theme, "PORTFOLIO", "CH-00 // PERSONAL WEBSITE", gh["portfolio"], "VISIT ↗", "crimson", "right"
            ),
            f"btn-email-{theme}.svg": build_primary_uplink(
                theme, "DIRECT MAIL", "CH-01 // OPEN TO COLLAB", gh["email"], "EMAIL ↗", "cerulean", "left"
            ),
            f"footer-{theme}.svg": build_footer(theme, uri_poles, cal),
        }
        for n_id, num, lbl, feat in navs:
            outputs[f"{n_id}-{theme}.svg"] = build_nav_btn(theme, num, lbl, feat)
        for s_id, num, lbl, sub, jp in sections:
            outputs[f"{s_id}-{theme}.svg"] = build_section_bar(theme, num, lbl, sub, jp)
        for q_id, rno, title, sub, desc, tags, bdg, ak, pside in quests:
            outputs[f"{q_id}-{theme}.svg"] = build_quest_card(theme, rno, title, sub, desc, tags, bdg, ak, pside)
        for b_id, ch, plat, handle, ak in btns:
            if theme == "dark" and ak == "cerulean":
                ak = "sky"
            outputs[f"{b_id}-{theme}.svg"] = build_btn(theme, ch, plat, handle, ak)

        for fname, xml_str in outputs.items():
            ET.fromstring(xml_str)
            (OUT_DIR / fname).write_text(xml_str, encoding="utf-8")

    print(f"Generated & XML-validated {len(list(OUT_DIR.glob('*.svg')))} SVGs in {OUT_DIR}")


if __name__ == "__main__":
    main()
