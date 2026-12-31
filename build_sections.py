"""Builds the Aero-Telemetry GitHub profile SVG suite:
  - hero_cfd.svg      (animated Navier-Stokes NACA airfoil wind tunnel banner)
  - link_*.svg        (4 Bento action tiles with vector icons & status accents)
  - building.svg      (01 // Flagship Mission: OpenZess with live waveform & stars)
  - projects.svg      (02 // Selected Work: 3-column bento with animated mini-visuals)
  - stats.svg         (03 // Live Telemetry: real 12-month velocity chart, streaks, KPIs, languages)
  - stack.svg         (04 // Technical Matrix)
  - research.svg      (05 // Research & Recognition)

Uses only Python stdlib + GitHub REST/GraphQL APIs (GITHUB_TOKEN optional, recommended).
"""
import datetime
import html
import json
import math
import os
import textwrap
import urllib.error
import urllib.request
from collections import Counter, defaultdict

USER = "rosdebbu"
PORTFOLIO = "itzdebjijttt.vercel.app"
W = 1150

# Aero-Telemetry Design Tokens
BG_TOP, BG_BOT = "#0b101b", "#111827"
PANEL, PANEL_ALT = "#131b2c", "#182235"
BORDER, BORDER_HI = "#1f2d45", "#2d4063"
TEXT, SUB, DIM = "#f1f5f9", "#94a3b8", "#64748b"
CYAN, VIOLET, AMBER, GREEN, ROSE = "#22d3ee", "#a78bfa", "#fbbf24", "#34d399", "#fb7185"

FONT_SANS = "'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
FONT_MONO = "'JetBrains Mono', 'Fira Code', Consolas, 'Cascadia Mono', Menlo, monospace"

BRAND = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#4b8bbe", "Rust": "#dea584",
    "C++": "#f34b7d", "Java": "#b07219", "SQL": "#e38c00", "Bash": "#89e051",
    "React 19": "#61dafb", "Next.js": "#f8fafc", "Vue 3": "#41b883", "Three.js": "#f8fafc",
    "WebGL": "#fb7185", "Tailwind CSS": "#06b6d4", "Vite": "#a78bfa",
    "FastAPI": "#05998b", "Node.js": "#6cc24a", "Express": "#cbd5e1", "WebSockets": "#fbbf24",
    "PostgreSQL": "#60a5fa", "Prisma": "#818cf8", "Docker": "#38bdf8",
    "PyTorch": "#ee4c2c", "Scikit-learn": "#f7931e", "OpenFOAM": "#22d3ee",
    "ParaView": "#60a5fa", "ESP32": "#f87171", "Linux": "#facc15",
}
LANG_COLORS = {
    "Python": "#3572a5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "HTML": "#e34c26",
    "CSS": "#563d7c", "SCSS": "#c6538c", "C++": "#f34b7d", "C": "#94a3b8", "Java": "#b07219",
    "Jupyter Notebook": "#da5b0b", "Shell": "#89e051", "Dart": "#00b4ab", "Kotlin": "#a97bff",
    "PHP": "#4f5d95", "Go": "#00add8", "Rust": "#dea584", "Vue": "#41b883", "Makefile": "#427819",
    "Dockerfile": "#384d54", "Swift": "#f05138", "R": "#198ce7", "SQL": "#e38c00",
}

esc = lambda s: html.escape(str(s), quote=True)


def base_defs(uid, extra_defs=""):
    return f"""<defs>
  <linearGradient id="bg_{uid}" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="{BG_TOP}"/>
    <stop offset="100%" stop-color="{BG_BOT}"/>
  </linearGradient>
  <linearGradient id="acc_{uid}" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="{CYAN}"/>
    <stop offset="55%" stop-color="{VIOLET}"/>
    <stop offset="100%" stop-color="{AMBER}"/>
  </linearGradient>
  <pattern id="grid_{uid}" width="28" height="28" patternUnits="userSpaceOnUse">
    <path d="M 28 0 L 0 0 0 28" fill="none" stroke="#94a3b8" stroke-opacity="0.055" stroke-width="1"/>
  </pattern>
  {extra_defs}
</defs>"""


def hud_corners(w, h, pad=10, size=10):
    return (
        f'<g stroke="{CYAN}" stroke-opacity="0.45" stroke-width="1.25" fill="none">'
        f'<path d="M{pad},{pad + size} V{pad} H{pad + size}"/>'
        f'<path d="M{w - pad - size},{pad} H{w - pad} V{pad + size}"/>'
        f'<path d="M{pad},{h - pad - size} V{h - pad} H{pad + size}"/>'
        f'<path d="M{w - pad - size},{h - pad} H{w - pad} V{h - pad - size}"/>'
        f'</g>'
    )


def section_header(index, title, right_tag="", w=W):
    label = f"{index} // {title}"
    line_x = 34 + len(label) * 8.6 + 18
    right_svg = ""
    line_end = w - 34
    if right_tag:
        right_svg = f'<text x="{w - 34}" y="42" text-anchor="end" class="mono dim" font-size="12px">{esc(right_tag)}</text>'
        line_end = w - 34 - len(right_tag) * 7.5 - 16
    return (
        f'<text x="34" y="42" class="mono b" font-size="13px" letter-spacing="1.2">'
        f'<tspan fill="{CYAN}">{esc(index)}</tspan>'
        f'<tspan fill="{DIM}"> // </tspan>'
        f'<tspan fill="{TEXT}">{esc(title)}</tspan></text>'
        f'<line x1="{line_x:.0f}" y1="38" x2="{max(line_x + 20, line_end):.0f}" y2="38" '
        f'stroke="{BORDER_HI}" stroke-dasharray="2 5" stroke-linecap="round"/>'
        f'{right_svg}'
    )


def shell(uid, w, h, label, body, extra_css="", extra_defs="", grid=True, corners=True):
    grid_rect = f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="url(#grid_{uid})"/>' if grid else ""
    corner_el = hud_corners(w, h) if corners else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">
{base_defs(uid, extra_defs)}
<style>
  .sans {{ font-family: {FONT_SANS}; }}
  .mono {{ font-family: {FONT_MONO}; }}
  .b {{ font-weight: 700; }}
  .sb {{ font-weight: 600; }}
  .txt {{ fill: {TEXT}; }}
  .sub {{ fill: {SUB}; }}
  .dim {{ fill: {DIM}; }}
  .cyan {{ fill: {CYAN}; }}
  .violet {{ fill: {VIOLET}; }}
  .amber {{ fill: {AMBER}; }}
  .green {{ fill: {GREEN}; }}
  @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
  .pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
  {extra_css}
</style>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="16" fill="url(#bg_{uid})" stroke="{BORDER}" stroke-width="1.5"/>
{grid_rect}
{corner_el}
{body}
</svg>"""


# ---------------------------------------------------------------------------
# 0. HERO: Animated Navier-Stokes CFD Wind Tunnel Banner
# ---------------------------------------------------------------------------
def _airfoil_points(cx, cy, chord=205, angle_deg=6.0, samples=44):
    """Generate a NACA 2412 airfoil polygon rotated by angle_deg."""
    m, p, t = 0.02, 0.4, 0.12
    rad = math.radians(angle_deg)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    upper, lower = [], []
    for i in range(samples + 1):
        beta = math.pi * i / samples
        xc = 0.5 * (1 - math.cos(beta))
        yt = 5 * t * (0.2969 * math.sqrt(xc) - 0.1260 * xc - 0.3516 * xc**2 + 0.2843 * xc**3 - 0.1015 * xc**4)
        if xc < p:
            yc = (m / p**2) * (2 * p * xc - xc**2)
            dyc = (2 * m / p**2) * (p - xc)
        else:
            yc = (m / (1 - p) ** 2) * ((1 - 2 * p) + 2 * p * xc - xc**2)
            dyc = (2 * m / (1 - p) ** 2) * (p - xc)
        theta = math.atan(dyc)
        for sign, arr in ((1, upper), (-1, lower)):
            px = (xc - sign * yt * math.sin(theta) - 0.38) * chord
            py = -(yc + sign * yt * math.cos(theta)) * chord
            rx = cx + px * cos_a - py * sin_a
            ry = cy + px * sin_a + py * cos_a
            arr.append((rx, ry))
    pts = upper + list(reversed(lower[1:-1]))
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def _streamline_path(y0, cx, cy, x_start=585, x_end=1132, steps=48):
    """Smooth potential-flow + wake-vortex deflected streamline around airfoil."""
    pts = []
    dy0 = y0 - cy
    r_eff = 36.0
    for i in range(steps + 1):
        x = x_start + (x_end - x_start) * i / steps
        dx = x - cx
        dist2 = (dx / 1.85) ** 2 + dy0**2 + 950.0
        # Deflection over/under airfoil
        sign = -1.0 if dy0 < 0 else 1.0
        bump = sign * (r_eff * 1550.0) / dist2 * math.exp(-abs(dy0) / 88.0)
        # Gentle Karman wake oscillation downstream (x > cx + 70)
        wake = 0.0
        if dx > 55 and abs(dy0) < 62:
            decay = math.exp(-abs(dy0) / 34.0) * min(1.0, (dx - 55) / 60.0)
            wake = 7.5 * decay * math.sin((dx - 55) * 0.052 + (0.6 if dy0 > 0 else -0.6))
        y = y0 + bump + wake
        pts.append((x, y))
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for x, y in pts[1:]:
        d += f" L{x:.1f},{y:.1f}"
    return d


def hero_cfd():
    w, h = W, 276
    cx, cy = 838, 134
    foil_pts = _airfoil_points(cx, cy, chord=195, angle_deg=7.0)

    streamlines_svg = []
    y_levels = [36, 58, 80, 102, 122, 146, 168, 190, 212, 234]
    for idx, y0 in enumerate(y_levels):
        d = _streamline_path(y0, cx, cy)
        is_core = abs(y0 - cy) < 55
        if y0 < cy - 10:
            color = CYAN
        elif y0 > cy + 10:
            color = VIOLET
        else:
            color = AMBER
        op_base = 0.22 if is_core else 0.13
        op_flow = 0.85 if is_core else 0.45
        dur = 2.6 + (idx % 4) * 0.45
        delay = -(idx * 0.37)
        streamlines_svg.append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-opacity="{op_base:.2f}" stroke-width="1.2"/>'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-opacity="{op_flow:.2f}" '
            f'stroke-width="{1.8 if is_core else 1.2}" stroke-linecap="round" '
            f'stroke-dasharray="28 110" class="flow" style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>'
        )

    # Subtle Karman vortex rings shedding behind trailing edge
    vortices = [
        (965, 118, 14, CYAN, 3.2),
        (1022, 152, 17, VIOLET, 3.6),
        (1082, 122, 13, CYAN, 3.4),
    ]
    vortex_svg = "".join(
        f'<circle cx="{vx}" cy="{vy}" r="{vr}" fill="none" stroke="{vc}" stroke-opacity="0.32" '
        f'stroke-width="1.2" stroke-dasharray="6 5" class="spin" style="transform-origin:{vx}px {vy}px;animation-duration:{vd}s"/>'
        for vx, vy, vr, vc, vd in vortices
    )

    extra_defs = f"""
  <radialGradient id="glow_foil" cx="50%" cy="50%" r="50%">
    <stop offset="0%" stop-color="{CYAN}" stop-opacity="0.22"/>
    <stop offset="60%" stop-color="{VIOLET}" stop-opacity="0.08"/>
    <stop offset="100%" stop-color="{BG_TOP}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="foil_fill" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#1e293b"/>
    <stop offset="100%" stop-color="#0f172a"/>
  </linearGradient>
  <clipPath id="wt_clip">
    <rect x="580" y="16" width="554" height="244" rx="12"/>
  </clipPath>"""

    extra_css = """
  @keyframes flowMove { from { stroke-dashoffset: 138; } to { stroke-dashoffset: 0; } }
  .flow { animation: flowMove 2.8s linear infinite; }
  @keyframes spinSlow { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
  .spin { animation: spinSlow 4s linear infinite; }"""

    body = f"""
  <!-- Right: Animated Wind-Tunnel Viewport -->
  <rect x="580" y="16" width="554" height="244" rx="12" fill="#090e18" stroke="{BORDER_HI}" stroke-width="1"/>
  <g clip-path="url(#wt_clip)">
    <ellipse cx="{cx}" cy="{cy}" rx="210" ry="110" fill="url(#glow_foil)"/>
    {''.join(streamlines_svg)}
    {vortex_svg}
    <polygon points="{foil_pts}" fill="url(#foil_fill)" stroke="{CYAN}" stroke-width="1.6"/>
    <!-- Chord reference & stagnation dot -->
    <circle cx="{cx - 72}" cy="{cy - 9}" r="3" fill="{AMBER}" class="pulse"/>
  </g>
  <!-- Wind-Tunnel HUD overlay -->
  <text x="596" y="36" class="mono dim" font-size="11px">CFD://WIND-TUNNEL · NACA 2412</text>
  <text x="1118" y="36" text-anchor="end" class="mono" font-size="11px">
    <tspan fill="{GREEN}" class="pulse">●</tspan><tspan fill="{SUB}"> SOLVER LIVE</tspan>
  </text>
  <rect x="592" y="232" width="530" height="20" rx="5" fill="#0d1424" fill-opacity="0.82" stroke="{BORDER}"/>
  <text x="604" y="246" class="mono dim" font-size="11px">
    Re = <tspan fill="{CYAN}">2400</tspan>  ·  U∞ = <tspan fill="{CYAN}">1.0 m/s</tspan>  ·  α = <tspan fill="{AMBER}">7.0°</tspan>  ·  <tspan fill="{VIOLET}">OpenFOAM / WebGL</tspan>
  </text>

  <!-- Left: Editorial Identity & Status -->
  <rect x="34" y="26" width="234" height="24" rx="12" fill="{PANEL}" stroke="{BORDER_HI}"/>
  <circle cx="49" cy="38" r="4" fill="{GREEN}" class="pulse"/>
  <text x="61" y="42" class="mono sb" font-size="11px" fill="{GREEN}">OPEN TO INTERNSHIPS</text>
  <text x="210" y="42" class="mono dim" font-size="11px">· '28</text>

  <text x="34" y="102" class="sans b txt" font-size="40px" letter-spacing="-0.8">Debjit (Ross) Das</text>
  <rect x="34" y="114" width="168" height="3" rx="1.5" fill="url(#acc_hero)"/>

  <text x="34" y="146" class="sans sb" font-size="17px" fill="{CYAN}">Full-Stack, AI &amp; CFD Engineer</text>
  <text x="34" y="176" class="sans sub" font-size="14px">3rd-year B.Tech CSE (Data Science) at SRMIST · CGPA 8.5</text>
  <text x="34" y="198" class="sans sub" font-size="14px">Building production web apps, WebGL fluid simulators &amp; applied AI.</text>

  <!-- Recognition Pills -->
  <rect x="34" y="220" width="268" height="28" rx="8" fill="{PANEL}" stroke="{AMBER}" stroke-opacity="0.45"/>
  <text x="168" y="238" text-anchor="middle" class="mono sb" font-size="11px" fill="{AMBER}">★ NASA Space Apps '26 Global Nominee</text>

  <rect x="312" y="220" width="252" height="28" rx="8" fill="{PANEL}" stroke="{VIOLET}" stroke-opacity="0.45"/>
  <text x="438" y="238" text-anchor="middle" class="mono sb" font-size="11px" fill="{VIOLET}">◆ Published Zenodo &amp; GNN Researcher</text>
"""
    return shell("hero", w, h, "Debjit (Ross) Das — Full-Stack, AI & CFD Engineer · Animated Wind Tunnel Hero", body, extra_css, extra_defs)


# ---------------------------------------------------------------------------
# 1. LINK TILES (4 Bento Action Tiles with Vector Icons)
# ---------------------------------------------------------------------------
TILE_ICONS = {
    "portfolio": '<circle cx="10" cy="10" r="7.5" fill="none" stroke="{c}" stroke-width="1.5"/><ellipse cx="10" cy="10" rx="3.5" ry="7.5" fill="none" stroke="{c}" stroke-width="1.2"/><line x1="2.5" y1="10" x2="17.5" y2="10" stroke="{c}" stroke-width="1.2"/>',
    "linkedin": '<rect x="2.5" y="2.5" width="15" height="15" rx="3" fill="none" stroke="{c}" stroke-width="1.5"/><circle cx="6.5" cy="6.8" r="1.1" fill="{c}"/><line x1="6.5" y1="9.2" x2="6.5" y2="14" stroke="{c}" stroke-width="1.6" stroke-linecap="round"/><path d="M10 14 V9.5 M10 11 C10 9.4 13.5 9.2 13.5 11.2 V14" fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round"/>',
    "leetcode": '<path d="M7.5 5.5 L3.5 10 L7.5 14.5 M12.5 5.5 L16.5 10 L12.5 14.5 M11 4.5 L9 15.5" fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
    "email": '<rect x="2.5" y="4.5" width="15" height="11" rx="2" fill="none" stroke="{c}" stroke-width="1.5"/><path d="M3.2 5.5 L10 11 L16.8 5.5" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
}


def tile(kind, handle, accent, hint):
    w, h = 280, 106
    icon = TILE_ICONS[kind].format(c=accent)
    body = f"""
  <rect x="20" y="1" width="64" height="3" rx="1.5" fill="{accent}"/>
  <g transform="translate(20, 22)">{icon}</g>
  <text x="48" y="36" class="mono dim" font-size="11.5px" letter-spacing="1">{esc(kind.upper())}</text>
  <text x="20" y="66" class="mono sb txt" font-size="13.5px">{esc(handle)}</text>
  <text x="20" y="88" class="mono" font-size="11.5px" fill="{accent}">{esc(hint)}  -&gt;</text>
"""
    return shell(f"tile_{kind}", w, h, f"{kind} — {handle}", body, grid=False, corners=False)


# ---------------------------------------------------------------------------
# 2. CHIPS HELPER
# ---------------------------------------------------------------------------
def chips(items, x, y, max_x=W - 34):
    out = ""
    for name in items:
        w = 24 + len(name) * 7.8 + 14
        if x + w > max_x:
            raise ValueError(f"Chip '{name}' overflows card width ({x + w:.0f} > {max_x})")
        out += (
            f'<rect x="{x:.0f}" y="{y - 19}" width="{w:.0f}" height="28" rx="8" fill="{PANEL_ALT}" stroke="{BORDER_HI}"/>'
            f'<circle cx="{x + 13:.0f}" cy="{y - 5}" r="4" fill="{BRAND[name]}"/>'
            f'<text x="{x + 24:.0f}" y="{y - 1}" class="mono txt" font-size="12.5px">{esc(name)}</text>'
        )
        x += w + 9
    return out


# ---------------------------------------------------------------------------
# 3. 01 // FLAGSHIP MISSION (OpenZess)
# ---------------------------------------------------------------------------
def building(openzess_stars=3):
    desc = textwrap.wrap(
        "An open-source AI agent workspace combining a React 19 web dashboard, terminal UI, and "
        "FastAPI/Rust execution backend with real-time WebSocket telemetry, PostgreSQL persistence, "
        "Docker Compose orchestration, CI with 86 passing tests, and VitePress docs.",
        104,
    )
    # Animated telemetry waveform path
    wave = "M680,82 L712,82 L722,68 L732,94 L742,60 L752,90 L762,82 L794,82 L804,72 L814,88 L824,82 L860,82"
    extra_css = """
  @keyframes waveRun { from { stroke-dashoffset: 180; } to { stroke-dashoffset: 0; } }
  .wave { animation: waveRun 2.4s linear infinite; }"""

    y_desc = 148
    desc_svg = "".join(
        f'<text x="34" y="{y_desc + i * 25}" class="sans sub" font-size="15px">{esc(line)}</text>'
        for i, line in enumerate(desc)
    )
    y_chips = y_desc + len(desc) * 25 + 26
    h = y_chips + 34

    body = f"""
  {section_header("01", "FLAGSHIP MISSION", "OPEN-SOURCE · ACTIVE")}
  <text x="34" y="92" class="sans b txt" font-size="30px">OpenZess</text>
  <rect x="192" y="70" width="92" height="24" rx="12" fill="{PANEL_ALT}" stroke="{AMBER}" stroke-opacity="0.45"/>
  <text x="238" y="86" text-anchor="middle" class="mono sb" font-size="11.5px" fill="{AMBER}">★ {openzess_stars} stars</text>

  <!-- Live animated telemetry ECG waveform -->
  <path d="{wave}" fill="none" stroke="{CYAN}" stroke-opacity="0.22" stroke-width="1.5"/>
  <path d="{wave}" fill="none" stroke="{CYAN}" stroke-width="2" stroke-linecap="round"
        stroke-dasharray="48 132" class="wave"/>

  <rect x="880" y="68" width="236" height="26" rx="13" fill="{PANEL_ALT}" stroke="{GREEN}" stroke-opacity="0.45"/>
  <circle cx="896" cy="81" r="4" fill="{GREEN}" class="pulse"/>
  <text x="908" y="85" class="mono sb" font-size="11.5px" fill="{GREEN}">250+ COMMITS · 86 TESTS</text>

  <text x="34" y="120" class="sans sb" font-size="16px" fill="{CYAN}">Open-Source AI Agent Workspace &amp; Live Telemetry Studio</text>
  {desc_svg}
  {chips(["React 19", "TypeScript", "FastAPI", "Rust", "WebSockets", "PostgreSQL", "Docker"], 34, y_chips, max_x=820)}
  <text x="{W - 34}" y="{y_chips - 1}" text-anchor="end" class="mono" font-size="13px" fill="{CYAN}">github.com/{USER}/openzess -&gt;</text>
"""
    return shell("building", W, h, "01 // Flagship Mission — OpenZess", body, extra_css)


# ---------------------------------------------------------------------------
# 4. 02 // SELECTED ENGINEERING WORK (3-Column Visual Bento)
# ---------------------------------------------------------------------------
def projects():
    items = [
        (
            "OpenZess Studio & FoamTwin",
            "2D/3D WebGL CFD · OpenFOAM",
            CYAN,
            "Browser Navier-Stokes & thermal simulators streaming Python solvers to Three.js/WebGL with ParaView export.",
            "rosdebbu/openn_fOam",
            # Mini animated streamline icon
            '<path d="M0,10 Q14,2 28,10 T56,10" fill="none" stroke="#22d3ee" stroke-width="1.5" stroke-dasharray="12 10" class="mflow"/>'
            '<path d="M0,18 Q14,26 28,18 T56,18" fill="none" stroke="#a78bfa" stroke-width="1.5" stroke-dasharray="12 10" class="mflow"/>',
        ),
        (
            "GeoHarmonix",
            "NASA Space Apps '26 Nominee",
            AMBER,
            "Harmonizing 26 years of NASA MODIS & VIIRS FIRMS active-fire satellite data into an interactive calendar and globe.",
            "rosdebbu/GeoHarmonix",
            # Mini orbital globe + satellite dot
            '<circle cx="28" cy="14" r="10" fill="none" stroke="#fbbf24" stroke-opacity="0.5" stroke-width="1.3"/>'
            '<ellipse cx="28" cy="14" rx="18" ry="6" fill="none" stroke="#fbbf24" stroke-width="1.2" transform="rotate(-18 28 14)"/>'
            '<circle cx="44" cy="9" r="2.6" fill="#22d3ee" class="pulse"/>',
        ),
        (
            "SatyaPay & AgroTech ML",
            "Fintech (<5ms) · Zenodo Paper",
            VIOLET,
            "Zero-latency local EMI cost detector Chrome extension, plus 99.55% crop ML platform with published Zenodo audit.",
            "rosdebbu/SatyaPay",
            # Mini neural / telemetry pulse
            '<polyline points="2,14 14,14 20,5 26,23 32,10 38,14 54,14" fill="none" stroke="#a78bfa" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
            '<circle cx="20" cy="5" r="2.5" fill="#34d399" class="pulse"/>',
        ),
    ]

    extra_css = """
  @keyframes mflow { from { stroke-dashoffset: 22; } to { stroke-dashoffset: 0; } }
  .mflow { animation: mflow 1.8s linear infinite; }"""

    gap = 18
    card_w = (W - 68 - 2 * gap) / 3
    wrapped_all = [textwrap.wrap(desc, 36) for _, _, _, desc, _, _ in items]
    max_lines = max(len(w) for w in wrapped_all)
    card_h = 112 + max_lines * 22 + 38
    total_h = 66 + card_h + 24

    panels = []
    for i, ((title, tag, accent, _, repo, icon_svg), wrapped) in enumerate(zip(items, wrapped_all)):
        x = 34 + i * (card_w + gap)
        y = 66
        lines_svg = "".join(
            f'<text x="{x + 20:.0f}" y="{y + 98 + j * 22}" class="sans sub" font-size="13.5px">{esc(line)}</text>'
            for j, line in enumerate(wrapped)
        )
        panels.append(f"""
  <rect x="{x:.0f}" y="{y}" width="{card_w:.0f}" height="{card_h}" rx="12" fill="{PANEL}" stroke="{BORDER_HI}"/>
  <rect x="{x + 20:.0f}" y="{y + 1}" width="54" height="3" rx="1.5" fill="{accent}"/>
  <g transform="translate({x + card_w - 74:.0f}, {y + 18})">{icon_svg}</g>
  <text x="{x + 20:.0f}" y="{y + 32}" class="mono" font-size="11px" fill="{accent}">[0{i + 1}] {esc(tag)}</text>
  <text x="{x + 20:.0f}" y="{y + 62}" class="sans b txt" font-size="17px">{esc(title)}</text>
  <line x1="{x + 20:.0f}" y1="{y + 74}" x2="{x + card_w - 20:.0f}" y2="{y + 74}" stroke="{BORDER}"/>
  {lines_svg}
  <text x="{x + 20:.0f}" y="{y + card_h - 18}" class="mono sb" font-size="12px" fill="{accent}">{esc(repo)} -&gt;</text>""")

    body = section_header("02", "SELECTED ENGINEERING WORK", "CLICK TO EXPLORE PORTFOLIO") + "".join(panels)
    return shell("projects", W, total_h, "02 // Selected Engineering Work", body, extra_css)


# ---------------------------------------------------------------------------
# 5. 03 // LIVE ENGINEERING TELEMETRY (Real 12-Month Velocity + Streaks + KPIs)
# ---------------------------------------------------------------------------
def _headers():
    h = {"User-Agent": "profile-telemetry", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def get(path):
    req = urllib.request.Request(f"https://api.github.com/{path}", headers=_headers())
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def get_all_repos(user):
    repos, page = [], 1
    while True:
        batch = get(f"users/{user}/repos?per_page=100&page={page}")
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def get_contributions(user):
    """Fetch GraphQL contribution calendar weeks & totals when GITHUB_TOKEN is set."""
    if not (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")):
        return None
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
        }
      }
    }"""
    payload = json.dumps({"query": query, "variables": {"login": user}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={**_headers(), "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)["data"]["user"]["contributionsCollection"]
    except (urllib.error.URLError, KeyError, TypeError):
        return None


def _compute_calendar_metrics(contrib):
    """Compute monthly totals (last 12 months), current streak, and longest streak."""
    if not contrib:
        return [], 0, 0
    days = [
        d
        for w in contrib["contributionCalendar"]["weeks"]
        for d in w["contributionDays"]
    ]
    # Monthly buckets
    monthly = defaultdict(int)
    for d in days:
        monthly[d["date"][:7]] += d["contributionCount"]
    sorted_months = sorted(monthly.items())[-12:]

    # Streaks
    longest, cur = 0, 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    # Current streak allowing today to still be 0 if yesterday had commits
    active = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        active += 1
        idx -= 1
    return sorted_months, active, longest


def _smooth_curve(pts):
    """Catmull-Rom / cubic Bezier SVG path through (x, y) points."""
    if len(pts) < 2:
        return ""
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = p1[1] + (p2[1] - p0[1]) / 6.0
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = p2[1] - (p3[1] - p1[1]) / 6.0
        d += f" C{c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def stats(user=None, repos=None, contrib=None):
    user = user or get(f"users/{USER}")
    repos = repos if repos is not None else get_all_repos(USER)
    contrib = contrib if contrib is not None else get_contributions(USER)

    langs = Counter(r["language"] for r in repos if r["language"] and not r["fork"]).most_common(6)
    total_lang = sum(n for _, n in langs) or 1
    total_stars = sum(r["stargazers_count"] for r in repos)
    monthly, active_streak, longest_streak = _compute_calendar_metrics(contrib)

    h = 342
    # --- Left Panel: 12-Month Velocity Chart (x=34..494, y=66..298) ---
    cx0, cy0, cw, ch = 34, 66, 460, 232
    chart_svg = f'<rect x="{cx0}" y="{cy0}" width="{cw}" height="{ch}" rx="12" fill="{PANEL}" stroke="{BORDER_HI}"/>'
    chart_svg += f'<text x="{cx0 + 18}" y="{cy0 + 28}" class="mono sb" font-size="11.5px" fill="{CYAN}">CONTRIBUTION VELOCITY (12M)</text>'

    if monthly:
        max_v = max(v for _, v in monthly) or 1
        gx0, gy0, gw, gh = cx0 + 24, cy0 + 54, cw - 48, 134
        # Gridlines
        for frac in (0.0, 0.5, 1.0):
            gy = gy0 + gh * (1 - frac)
            chart_svg += f'<line x1="{gx0}" y1="{gy:.1f}" x2="{gx0 + gw}" y2="{gy:.1f}" stroke="{BORDER}" stroke-dasharray="2 4"/>'
        pts = []
        peak_i = 0
        for i, (ym, val) in enumerate(monthly):
            px = gx0 + (gw * i / max(1, len(monthly) - 1))
            py = gy0 + gh - (gh * val / max_v)
            pts.append((px, py))
            if val >= monthly[peak_i][1]:
                peak_i = i
        line_d = _smooth_curve(pts)
        area_d = f"{line_d} L{pts[-1][0]:.1f},{gy0 + gh:.1f} L{pts[0][0]:.1f},{gy0 + gh:.1f} Z"
        chart_svg += f'<path d="{area_d}" fill="url(#area_vel)"/>'
        chart_svg += f'<path d="{line_d}" fill="none" stroke="url(#acc_stats)" stroke-width="2.4" stroke-linecap="round"/>'
        # Month ticks & dots
        months_abbr = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        for i, ((ym, val), (px, py)) in enumerate(zip(monthly, pts)):
            m_idx = int(ym.split("-")[1])
            if i % 2 == (len(monthly) - 1) % 2:
                chart_svg += f'<text x="{px:.1f}" y="{gy0 + gh + 20}" text-anchor="middle" class="mono dim" font-size="10.5px">{months_abbr[m_idx]}</text>'
            if i == peak_i:
                chart_svg += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="8" fill="{CYAN}" fill-opacity="0.22" class="pulse"/>'
                chart_svg += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.8" fill="{CYAN}" stroke="{BG_TOP}" stroke-width="1.5"/>'
            else:
                chart_svg += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.2" fill="{VIOLET}"/>'
        peak_ym, peak_val = monthly[peak_i]
        peak_label = f"PEAK {months_abbr[int(peak_ym.split('-')[1])]}: {peak_val}"
        chart_svg += f'<text x="{cx0 + cw - 18}" y="{cy0 + 28}" text-anchor="end" class="mono" font-size="11px" fill="{AMBER}">{peak_label}</text>'
    else:
        chart_svg += f'<text x="{cx0 + cw // 2}" y="{cy0 + ch // 2}" text-anchor="middle" class="mono dim" font-size="12px">Set GITHUB_TOKEN for live velocity curve</text>'

    # --- Middle Panel: 2x3 KPI Metric Tiles (x=512..784, y=66..298) ---
    total_c = contrib["contributionCalendar"]["totalContributions"] if contrib else "—"
    prs_c = contrib["totalPullRequestContributions"] if contrib else "—"
    kpis = [
        ("CONTRIBUTIONS", f"{total_c:,}" if isinstance(total_c, int) else total_c, CYAN),
        ("BEST STREAK", f"{longest_streak}d" if longest_streak else "—", AMBER),
        ("PUBLIC REPOS", str(user["public_repos"]), VIOLET),
        ("TOTAL STARS", str(total_stars), AMBER),
        ("FOLLOWERS", str(user["followers"]), GREEN),
        ("PRs OPENED", str(prs_c), CYAN),
    ]
    kx0, ky0 = 512, 66
    kw, kh, kgap = 130, 70, 11
    kpi_svg = ""
    for idx, (klabel, kval, kcol) in enumerate(kpis):
        col_i, row_i = idx % 2, idx // 2
        tx = kx0 + col_i * (kw + kgap)
        ty = ky0 + row_i * (kh + kgap)
        kpi_svg += (
            f'<rect x="{tx}" y="{ty}" width="{kw}" height="{kh}" rx="10" fill="{PANEL}" stroke="{BORDER_HI}"/>'
            f'<rect x="{tx + 12}" y="{ty + 1}" width="32" height="2.5" rx="1.2" fill="{kcol}"/>'
            f'<text x="{tx + 14}" y="{ty + 25}" class="mono dim" font-size="10px" letter-spacing="0.6">{klabel}</text>'
            f'<text x="{tx + 14}" y="{ty + 54}" class="mono b" font-size="22px" fill="{kcol}">{esc(kval)}</text>'
        )

    # --- Right Panel: Language Spectrum (x=800..1116, y=66..298) ---
    lx0, ly0, lw, lh = 800, 66, 316, 232
    lang_svg = f'<rect x="{lx0}" y="{ly0}" width="{lw}" height="{lh}" rx="12" fill="{PANEL}" stroke="{BORDER_HI}"/>'
    lang_svg += f'<text x="{lx0 + 18}" y="{ly0 + 28}" class="mono sb" font-size="11.5px" fill="{VIOLET}">LANGUAGE SPECTRUM</text>'

    # Stacked spectrum bar
    bar_x, bar_y, bar_w = lx0 + 18, ly0 + 42, lw - 36
    lang_svg += f'<clipPath id="spec_clip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="10" rx="5"/></clipPath>'
    seg_x = bar_x
    segs = ""
    for lang, n in langs:
        sw = bar_w * n / total_lang
        segs += f'<rect x="{seg_x:.1f}" y="{bar_y}" width="{sw + 0.6:.1f}" height="10" fill="{LANG_COLORS.get(lang, "#94a3b8")}"/>'
        seg_x += sw
    lang_svg += f'<g clip-path="url(#spec_clip)">{segs}</g>'

    for i, (lang, n) in enumerate(langs):
        ry = ly0 + 76 + i * 26
        pct = round(100 * n / total_lang)
        col = LANG_COLORS.get(lang, "#94a3b8")
        lang_svg += (
            f'<circle cx="{lx0 + 23}" cy="{ry - 4}" r="4" fill="{col}"/>'
            f'<text x="{lx0 + 36}" y="{ry}" class="sans txt" font-size="13px">{esc(lang)}</text>'
            f'<rect x="{lx0 + 168}" y="{ry - 10}" width="92" height="7" rx="3.5" fill="{PANEL_ALT}"/>'
            f'<rect x="{lx0 + 168}" y="{ry - 10}" width="{max(6, 92 * n / total_lang):.0f}" height="7" rx="3.5" fill="{col}"/>'
            f'<text x="{lx0 + lw - 18}" y="{ry}" text-anchor="end" class="mono dim" font-size="12px">{pct}%</text>'
        )

    updated = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    footer = (
        f'<text x="34" y="{h - 16}" class="mono dim" font-size="11px">'
        f'ACTIVE STREAK: <tspan fill="{GREEN}">{active_streak}d</tspan>  ·  SOURCE: GITHUB GRAPHQL + REST API</text>'
        f'<text x="{W - 34}" y="{h - 16}" text-anchor="end" class="mono dim" font-size="11px">'
        f'SYNCED {updated} UTC · AUTO-UPDATED DAILY</text>'
    )

    extra_defs = f"""
  <linearGradient id="area_vel" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="{CYAN}" stop-opacity="0.32"/>
    <stop offset="100%" stop-color="{VIOLET}" stop-opacity="0.02"/>
  </linearGradient>"""

    body = section_header("03", "LIVE ENGINEERING TELEMETRY", f"@{USER}") + chart_svg + kpi_svg + lang_svg + footer
    return shell("stats", W, h, "03 // Live Engineering Telemetry", body, extra_defs=extra_defs)


# ---------------------------------------------------------------------------
# 6. 04 // TECHNICAL MATRIX
# ---------------------------------------------------------------------------
def stack():
    groups = [
        ("LANGUAGES", CYAN, ["TypeScript", "JavaScript", "Python", "Rust", "C++", "Java", "SQL", "Bash"]),
        ("FRONTEND / 3D", VIOLET, ["React 19", "Next.js", "Vue 3", "Three.js", "WebGL", "Tailwind CSS", "Vite"]),
        ("BACKEND / SYS", GREEN, ["FastAPI", "Node.js", "Express", "WebSockets", "PostgreSQL", "Prisma", "Docker"]),
        ("AI-ML / CFD", AMBER, ["PyTorch", "Scikit-learn", "OpenFOAM", "ParaView", "ESP32", "Linux"]),
    ]
    rows_svg = ""
    for i, (name, accent, items) in enumerate(groups):
        y = 94 + i * 52
        rows_svg += (
            f'<rect x="34" y="{y - 19}" width="3.5" height="28" rx="1.7" fill="{accent}"/>'
            f'<text x="48" y="{y - 1}" class="mono sb" font-size="12.5px" fill="{accent}">{esc(name)}</text>'
            + chips(items, 196, y)
        )
    h = 94 + len(groups) * 52 - 6
    body = section_header("04", "TECHNICAL MATRIX", "FULL-STACK · 3D · SCIENTIFIC") + rows_svg
    return shell("stack", W, h, "04 // Technical Matrix", body)


# ---------------------------------------------------------------------------
# 7. 05 // RESEARCH & RECOGNITION
# ---------------------------------------------------------------------------
def research():
    items = [
        (
            "CFD & WebGL Lab",
            "OPENFOAM · NAVIER-STOKES",
            CYAN,
            "Python/Rust numerical solvers streaming live velocity, pressure & vorticity fields into 60fps Three.js/GLSL viewports with ParaView export.",
        ),
        (
            "GNN & Published ML Audit",
            "SRMIST · ZENODO DOI",
            VIOLET,
            "Co-authoring SRMIST GNN benchmark paper + published dataset robustness audit on Zenodo (DOI: 10.5281/zenodo.24333948, 99.55% crop ML).",
        ),
        (
            "ShoreSense IoT & NASA",
            "ESP32 · SPACE APPS '26",
            AMBER,
            "Custom ESP32 coastal sensor stick field-tested across 100m at Elliot's Beach, Chennai, plus NASA Space Apps '26 Global Nominee (GeoHarmonix).",
        ),
    ]
    gap = 18
    card_w = (W - 68 - 2 * gap) / 3
    wrapped_all = [textwrap.wrap(desc, 37) for _, _, _, desc in items]
    max_lines = max(len(w) for w in wrapped_all)
    card_h = 92 + max_lines * 22 + 18
    total_h = 66 + card_h + 24

    panels = []
    for i, ((title, sub, accent, _), wrapped) in enumerate(zip(items, wrapped_all)):
        x = 34 + i * (card_w + gap)
        y = 66
        lines_svg = "".join(
            f'<text x="{x + 20:.0f}" y="{y + 88 + j * 22}" class="sans sub" font-size="13.5px">{esc(line)}</text>'
            for j, line in enumerate(wrapped)
        )
        panels.append(f"""
  <rect x="{x:.0f}" y="{y}" width="{card_w:.0f}" height="{card_h}" rx="12" fill="{PANEL}" stroke="{BORDER_HI}"/>
  <text x="{x + 20:.0f}" y="{y + 30}" class="mono" font-size="11px" fill="{accent}">[0{i + 1}] {esc(sub)}</text>
  <text x="{x + 20:.0f}" y="{y + 58}" class="sans b txt" font-size="17px">{esc(title)}</text>
  <line x1="{x + 20:.0f}" y1="{y + 68}" x2="{x + card_w - 20:.0f}" y2="{y + 68}" stroke="{BORDER}"/>
  {lines_svg}""")

    body = section_header("05", "RESEARCH & RECOGNITION", "DOI: 10.5281/ZENODO.24333948") + "".join(panels)
    return shell("research", W, total_h, "05 // Research & Recognition", body)


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    user_data = get(f"users/{USER}")
    repos_data = get_all_repos(USER)
    contrib_data = get_contributions(USER)
    openzess_stars = next((r["stargazers_count"] for r in repos_data if r["name"].lower() == "openzess"), 3)

    for kind, handle, accent, hint in [
        ("portfolio", PORTFOLIO, VIOLET, "explore live"),
        ("linkedin", "debjit-das-6b0452327", "#38bdf8", "connect"),
        ("leetcode", "debbjitttt", AMBER, "view solves"),
        ("email", "debjitsince90908@gmail.com", GREEN, "say hello"),
    ]:
        with open(os.path.join("assets", f"link_{kind}.svg"), "w", encoding="utf-8") as f:
            f.write(tile(kind, handle, accent, hint))
        print(f"assets/link_{kind}.svg created!")

    outputs = [
        ("hero_cfd", hero_cfd()),
        ("building", building(openzess_stars)),
        ("projects", projects()),
        ("stats", stats(user_data, repos_data, contrib_data)),
        ("stack", stack()),
        ("research", research()),
    ]
    for name, content in outputs:
        with open(os.path.join("assets", f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(content)
        print(f"assets/{name}.svg created!")
