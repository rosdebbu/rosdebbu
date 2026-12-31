import os
import re
import sys
import html
import json
import colorsys
import datetime
import subprocess
import urllib.error
import urllib.request

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
except ImportError:
    np = None

USER = "rosdebbu"
PORTFOLIO = "itzdebjijttt.vercel.app"

# -------------------------------------------------------------
# Portrait: turn assets/profile.jpg into a coloured ASCII portrait
# -------------------------------------------------------------
PHOTO = os.path.join("assets", "profile.jpg")
CROP = (860, 300, 1410, 985)   # head, neck and shoulders, in original photo pixels
COLS = 128                      # characters per row
CELL_W, CELL_H = 4.0, 8.0       # px per character cell (font-size 7px)
RAMP = " .`'^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"  # light -> dense
PALETTE_SIZE = 64
CARD_W, CARD_H = 1150, 672      # card size in px
RX = 550                        # left edge of the info column


def load_portrait():
    """Return (rows, cells) where each cell is (density 0..1, (r, g, b))."""
    img = Image.open(PHOTO).convert("RGB").crop(CROP)
    w, h = img.size
    rows = round(COLS * (h / w) * (CELL_W / CELL_H))

    # work at 4x the target grid, then average down so each char gets real detail
    big = img.resize((COLS * 4, rows * 4), Image.LANCZOS)

    # background mask: the foliage is green/yellow and saturated, skin/hair/shirt are not
    hsv = np.asarray(big.convert("HSV"), dtype=float)
    hue, sat, val = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    foliage = (hue > 44) & (hue < 180) & (sat > 0.14) & (val > 0.10)
    mask = Image.fromarray(np.where(foliage, 0, 255).astype("uint8"))
    # drop specks, then keep only the region connected to the face
    mask = mask.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    mask = mask.filter(ImageFilter.MedianFilter(9))
    ImageDraw.floodfill(mask, (mask.width // 2, int(mask.height * 0.5)), 128, thresh=0)
    mask = Image.fromarray(np.where(np.asarray(mask) == 128, 255, 0).astype("uint8"))
    mask = mask.filter(ImageFilter.GaussianBlur(2))
    cover = np.asarray(mask.resize((COLS, rows), Image.BOX), dtype=float) / 255.0
    cover = np.clip((cover - 0.25) / 0.5, 0, 1)
    # cells that are mostly leaf pixels fade out even if they touch the hair
    leaf = foliage.reshape(rows, 4, COLS, 4).mean(axis=(1, 3))
    cover *= 1 - np.clip((leaf - 0.08) / 0.30, 0, 1)
    cover = cover * cover * (3 - 2 * cover)  # smoothstep

    big = ImageEnhance.Color(big).enhance(1.05)
    big = big.filter(ImageFilter.UnsharpMask(radius=3, percent=140, threshold=2))
    small = big.resize((COLS, rows), Image.BOX)

    # stretch luminance over the subject only, so eyes, nose and moustache stand out
    lum = np.asarray(small.convert("L"), dtype=float) / 255.0
    lo, hi = np.percentile(lum[cover > 0.5], [2, 98])
    lum = np.clip((lum - lo) / (hi - lo), 0, 1)

    # unsharp-mask the cell grid so facial features separate from the skin
    lum_img = Image.fromarray((lum * 255).astype("uint8"))
    blur = np.asarray(lum_img.filter(ImageFilter.GaussianBlur(4)), dtype=float) / 255.0
    lum = np.clip(lum + 0.9 * (lum - blur), 0, 1)

    cells = []
    for y in range(rows):
        row = []
        for x in range(COLS):
            # gentle fade at the bottom edge so the crop doesn't end abruptly
            edge = min(1.0, (rows - y) / 6.0)
            dx, dy = (x + 0.5) / COLS - 0.5, (y + 0.5) / rows - 0.45
            oval = np.exp(-((dx / 0.72) ** 2 + (dy / 0.95) ** 2) ** 2)
            row.append((lum[y, x], small.getpixel((x, y)), cover[y, x] * edge * oval))
        cells.append(row)
    return rows, cells


ROWS, CELLS = None, None


def ensure_portrait():
    global ROWS, CELLS
    if ROWS is None or CELLS is None:
        if np is None:
            raise RuntimeError("numpy and Pillow are required to rebuild the ASCII portrait.")
        ROWS, CELLS = load_portrait()


def academic_year():
    """Compute current B.Tech year for Batch of '28 (started July 2024)."""
    now = datetime.datetime.now(datetime.timezone.utc)
    yr = now.year - 2024 + (1 if now.month >= 7 else 0)
    yr = max(1, min(4, yr))
    suffix = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th"}[yr]
    return f"B.Tech {suffix} Year (Batch of '28)"


def _gh_headers():
    h = {"User-Agent": "profile-card", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _gh_get(path):
    req = urllib.request.Request(f"https://api.github.com/{path}", headers=_gh_headers())
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def fetch_stats():
    """Fetch live GitHub stats (REST + GraphQL when token is set)."""
    stats = {
        "repos": 0,
        "owned": 0,
        "stars": 0,
        "followers": 0,
        "following": 0,
        "commits": None,
        "contributions": None,
        "prs": None,
        "issues": None,
    }
    user = _gh_get(f"users/{USER}")
    stats["repos"] = user["public_repos"]
    stats["followers"] = user["followers"]
    stats["following"] = user["following"]

    repos, page = [], 1
    while True:
        batch = _gh_get(f"users/{USER}/repos?per_page=100&page={page}")
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    stats["owned"] = sum(1 for r in repos if not r["fork"])
    stats["stars"] = sum(r["stargazers_count"] for r in repos)

    if os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"):
        query = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              contributionCalendar { totalContributions }
              totalCommitContributions
              totalPullRequestContributions
              totalIssueContributions
            }
          }
        }"""
        payload = json.dumps({"query": query, "variables": {"login": USER}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={**_gh_headers(), "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                cc = json.load(r)["data"]["user"]["contributionsCollection"]
            stats["contributions"] = cc["contributionCalendar"]["totalContributions"]
            stats["commits"] = cc["totalCommitContributions"]
            stats["prs"] = cc["totalPullRequestContributions"]
            stats["issues"] = cc["totalIssueContributions"]
        except (urllib.error.URLError, KeyError, TypeError):
            pass
    return stats


def build_ascii(is_dark):
    """Coloured <text> rows plus the CSS classes that colour them."""
    ensure_portrait()
    # per-cell colour tuned for the background
    colours = Image.new("RGB", (COLS, ROWS))
    dens = []
    for y in range(ROWS):
        drow = []
        for x in range(COLS):
            lum, (r, g, b), fade = CELLS[y][x]
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if is_dark:
                v = 0.55 + 0.45 * lum ** 0.8
                d = (0.18 + 0.82 * lum ** 0.85) * fade
                s *= 0.7
            else:
                v = 0.10 + 0.55 * lum ** 0.8
                d = (0.1 + 0.9 * (1 - lum) ** 0.9) * fade
                s *= 0.9
            colours.putpixel((x, y), tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, min(1, s), v)))
            drow.append(d)
        dens.append(drow)

    quant = colours.quantize(colors=PALETTE_SIZE, method=Image.MEDIANCUT)
    pal = quant.getpalette()
    css = "\n".join(
        f".c{i}{{fill:#{pal[i*3]:02x}{pal[i*3+1]:02x}{pal[i*3+2]:02x};}}" for i in range(PALETTE_SIZE)
    )

    top = (CARD_H - ROWS * CELL_H) / 2 + CELL_H - 2
    width = COLS * CELL_W
    lines = []
    for y in range(ROWS):
        runs = []
        cur_cls, cur_txt = None, ""
        for x in range(COLS):
            idx = min(len(RAMP) - 1, int(dens[y][x] * (len(RAMP) - 1) + 0.5))
            ch = RAMP[idx]
            cls = quant.getpixel((x, y))
            if ch == " " or cls == cur_cls:
                cur_txt += ch
                continue
            if cur_cls is not None:
                runs.append((cur_cls, cur_txt))
            cur_cls, cur_txt = cls, ch
        if cur_cls is not None:
            runs.append((cur_cls, cur_txt))
        elif cur_txt:
            runs.append((0, cur_txt))
        spans = "".join(f'<tspan class="c{c}">{html.escape(t)}</tspan>' for c, t in runs)
        lines.append(
            f'<text x="15" y="{top + y * CELL_H:.1f}" font-size="7px" '
            f'textLength="{width:.0f}" lengthAdjust="spacing">{spans}</text>'
        )
    return css, "\n".join(lines)


def build_right_block(stats):
    def build_kv(y, key, val, target_cols=58):
        # Plain text: ". " (2) + key + ":" (1) + dots + val
        used = 2 + len(key) + 1 + len(val)
        dot_count = max(3, target_cols - used)
        dots = " " + ("." * (dot_count - 2)) + " "
        return (f'<tspan x="{RX}" y="{y}" class="cc">. </tspan>'
                f'<tspan class="key">{html.escape(key)}</tspan>:'
                f'<tspan class="cc">{dots}</tspan>'
                f'<tspan class="value">{html.escape(val)}</tspan>')

    def build_header(y, title, char="-", target_cols=58):
        rem = target_cols - len(title) - 1
        dashes = " " + (char * max(4, rem))
        return f'<tspan x="{RX}" y="{y}">{html.escape(title)}</tspan><tspan class="cc">{dashes}</tspan>'

    def build_pair(y, k1, v1, k2, v2, target_cols=58):
        # Plain text: ". " (2) + k1 + ":" (1) + d1 + s1 + " | " (3) + k2 + ":" (1) + d2 + s2
        s1, s2 = str(v1), str(v2)
        left_used = 2 + len(k1) + 1 + len(s1)
        right_used = len(k2) + 1 + len(s2)
        avail = max(6, target_cols - left_used - right_used - 3)
        p1 = max(3, avail // 2)
        p2 = max(3, avail - p1)
        d1 = " " + ("." * max(1, p1 - 2)) + " "
        d2 = " " + ("." * max(1, p2 - 2)) + " "
        return (f'<tspan x="{RX}" y="{y}" class="cc">. </tspan>'
                f'<tspan class="key">{html.escape(k1)}</tspan>:<tspan class="cc">{d1}</tspan>'
                f'<tspan class="value">{html.escape(s1)}</tspan> | '
                f'<tspan class="key">{html.escape(k2)}</tspan>:<tspan class="cc">{d2}</tspan>'
                f'<tspan class="value">{html.escape(s2)}</tspan>')

    repos_line = build_pair(470, "Repos", f"{stats['repos']} (Owned {stats['owned']})", "Stars", stats["stars"])
    if stats.get("commits") is not None:
        row2 = build_pair(490, "Commits (1y)", f"{stats['commits']:,}", "Followers", stats["followers"])
    else:
        row2 = build_pair(490, "Followers", stats["followers"], "Following", stats["following"])

    if stats.get("contributions") is not None:
        total_c = f"{stats['contributions']:,}"
        prs = stats.get("prs", 0)
        issues = stats.get("issues", 0)
        pr_label = "PR" if prs == 1 else "PRs"
        issue_label = "Issue" if issues == 1 else "Issues"
        tail_plain = f"{total_c} ( {prs} {pr_label}, {issues} {issue_label} )"
        used = 2 + len("Contributions (1y)") + 1 + len(tail_plain)
        dot_count = max(3, 58 - used)
        dots = " " + ("." * (dot_count - 2)) + " "
        row3 = (f'<tspan x="{RX}" y="510" class="cc">. </tspan>'
                f'<tspan class="key">Contributions (1y)</tspan>:<tspan class="cc">{dots}</tspan>'
                f'<tspan class="value">{total_c}</tspan> '
                f'( <tspan class="addColor">{prs} {pr_label}</tspan>, <tspan class="value">{issues} {issue_label}</tspan> )')
    else:
        row3 = build_kv(510, "GitHub.Profile", f"github.com/{USER}")

    right_tspans = [
        build_header(30, "debjit@srmist", "-"),
        build_kv(50, "OS", "Linux (Ubuntu / Arch), Windows 11"),
        build_kv(70, "Uptime", academic_year()),
        build_kv(90, "Host", "SRMIST, Kattankulathur (CGPA 8.5)"),
        build_kv(110, "Kernel", "Full-Stack, AI & CFD Engineer"),
        build_kv(130, "Status", "Open to Internships"),
        build_kv(150, "Awards", "NASA Space Apps '26 Global Nominee"),
        build_kv(170, "Languages.Code", "TypeScript, Python, Rust, C++, Bash"),
        build_kv(190, "Languages.Markup", "HTML5, CSS3, SQL, GLSL, LaTeX"),
        build_kv(210, "Languages.Real", "English, Bengali, Hindi"),
        f'<tspan x="{RX}" y="230" class="cc">. </tspan>',
        build_kv(250, "Frameworks.Web", "React 19, Next.js, Vue 3, FastAPI"),
        build_kv(270, "Systems.3D & Cloud", "Three.js, WebGL, Postgres, Docker"),
        build_kv(290, "Research.Focus", "CFD (OpenFOAM), GNNs, Applied ML"),
        build_header(310, "- Contact", "-"),
        build_kv(330, "Email", "debjitsince90908@gmail.com"),
        build_kv(350, "LinkedIn", "debjit-das-6b0452327"),
        build_kv(370, "LeetCode", "debbjitttt"),
        build_kv(390, "Portfolio", PORTFOLIO),
        build_kv(410, "GitHub", USER),
        f'<tspan x="{RX}" y="430" class="cc">. </tspan>',
        build_header(450, "- GitHub Stats", "-"),
        repos_line,
        row2,
        row3,
    ]
    return "\n".join(right_tspans)


def create_svg(mode="dark", stats=None):
    is_dark = (mode == "dark")

    bg_color = "#0b101b" if is_dark else "#f6f8fa"
    border_color = "#1f2d45" if is_dark else "#d0d7de"
    text_color = "#f1f5f9" if is_dark else "#24292f"
    key_color = "#fbbf24" if is_dark else "#cf222e"
    val_color = "#22d3ee" if is_dark else "#0969da"
    dot_color = "#475569" if is_dark else "#8c959f"
    add_color = "#34d399" if is_dark else "#1a7f37"
    del_color = "#fb7185" if is_dark else "#cf222e"

    ascii_css, ascii_block = build_ascii(is_dark)
    right_block = build_right_block(stats or fetch_stats())

    svg = f"""<?xml version='1.0' encoding='UTF-8'?>
<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,monospace" width="{CARD_W}" height="{CARD_H}" viewBox="0 0 {CARD_W} {CARD_H}" font-size="16px" role="img" aria-label="Debjit (Ross) Das — Neofetch Profile Card">
<defs>
<linearGradient id="bg_neo" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#0b101b"/><stop offset="100%" stop-color="#111827"/></linearGradient>
</defs>
<style>
@font-face {{
src: local('Consolas'), local('Consolas Bold');
font-family: 'ConsolasFallback';
font-display: swap;
-webkit-size-adjust: 109%;
size-adjust: 109%;
}}
.key {{fill: {key_color};}}
.value {{fill: {val_color};}}
.addColor {{fill: {add_color};}}
.delColor {{fill: {del_color};}}
.cc {{fill: {dot_color};}}
text, tspan {{white-space: pre;}}
{ascii_css}
</style>
<rect width="{CARD_W}" height="{CARD_H}" fill="url(#bg_neo)" stroke="{border_color}" stroke-width="1.5" rx="16"/>
<g stroke="#22d3ee" stroke-opacity="0.45" stroke-width="1.25" fill="none"><path d="M10,20 V10 H20"/><path d="M1130,10 H1140 V20"/><path d="M10,652 V662 H20"/><path d="M1130,662 H1140 V652"/></g>
{ascii_block}
<text x="{RX}" y="30" fill="{text_color}" transform="translate(0,{(CARD_H - 540) // 2})">
{right_block}
</text>
</svg>"""
    return svg


def update_stats_in_svg(path, stats):
    """Update the info column, palette, and viewBox on an existing dark_mode.svg without numpy/PIL."""
    with open(path, "r", encoding="utf-8") as f:
        svg = f.read()
    svg = re.sub(
        r'<svg xmlns="http://www\.w3\.org/2000/svg"[^>]*>',
        f'<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,monospace" '
        f'width="{CARD_W}" height="{CARD_H}" viewBox="0 0 {CARD_W} {CARD_H}" font-size="16px" '
        f'role="img" aria-label="Debjit (Ross) Das — Neofetch Profile Card">',
        svg,
        count=1,
    )
    # Upgrade background & Aero-Telemetry palette cleanly (idempotent)
    if 'id="bg_neo"' not in svg:
        svg = svg.replace(
            "<style>",
            '<defs><linearGradient id="bg_neo" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0%" stop-color="#0b101b"/><stop offset="100%" stop-color="#111827"/>'
            '</linearGradient></defs>\n<style>',
            1,
        )
    for old, new in [
        (".key {fill: #ffa657;}", ".key {fill: #fbbf24;}"),
        (".value {fill: #a5d6ff;}", ".value {fill: #22d3ee;}"),
        (".addColor {fill: #3fb950;}", ".addColor {fill: #34d399;}"),
        (".delColor {fill: #f85149;}", ".delColor {fill: #fb7185;}"),
        (".cc {fill: #616e7f;}", ".cc {fill: #475569;}"),
    ]:
        svg = svg.replace(old, new)
    svg = re.sub(
        r'<rect width="1150(?:px)?" height="672(?:px)?" fill="[^"]+" stroke="[^"]+" stroke-width="1\.5" rx="\d+"/>',
        f'<rect width="{CARD_W}" height="{CARD_H}" fill="url(#bg_neo)" stroke="#1f2d45" stroke-width="1.5" rx="16"/>',
        svg,
        count=1,
    )
    if 'd="M10,20 V10 H20"' not in svg:
        svg = svg.replace(
            f'<rect width="{CARD_W}" height="{CARD_H}" fill="url(#bg_neo)" stroke="#1f2d45" stroke-width="1.5" rx="16"/>',
            f'<rect width="{CARD_W}" height="{CARD_H}" fill="url(#bg_neo)" stroke="#1f2d45" stroke-width="1.5" rx="16"/>\n'
            '<g stroke="#22d3ee" stroke-opacity="0.45" stroke-width="1.25" fill="none">'
            '<path d="M10,20 V10 H20"/><path d="M1130,10 H1140 V20"/>'
            '<path d="M10,652 V662 H20"/><path d="M1130,662 H1140 V652"/></g>',
            1,
        )
    new_right = build_right_block(stats)
    svg, count = re.subn(
        r'(<text x="550" y="30" fill="[^"]*" transform="translate\(0,\d+\)">\n).*?(\n</text>)',
        lambda m: f'<text x="{RX}" y="30" fill="#f1f5f9" transform="translate(0,{(CARD_H - 540) // 2})">\n{new_right}{m.group(2)}',
        svg,
        count=1,
        flags=re.DOTALL,
    )
    if count != 1:
        raise RuntimeError("Could not locate info column <text> block in existing SVG.")
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"{path} updated (stats-only)!")


TYPING_LINES = [
    "Full-Stack, AI & CFD Engineer",
    "NASA Space Apps '26 Global Nominee",
    "GNN & OpenFOAM Researcher",
    "Building OpenZess & WebGL Tools",
]


def build_typing_svg():
    """Self-hosted typing animation (SMIL), so the profile has no external dependency."""
    w, h, fs = 700, 60, 26
    cw = fs * 0.6                      # monospace advance
    n = len(TYPING_LINES)
    typing, hold, erase = 0.40 / n, 0.45 / n, 0.10 / n   # fractions of the whole cycle
    dur = 3.6 * n

    parts = []
    for i, line in enumerate(TYPING_LINES):
        tw = len(line) * cw
        x0 = (w - tw) / 2
        a = i / n
        t1, t2, t3 = a + typing, a + typing + hold, a + typing + hold + erase
        times = ([0.0] if a == 0 else [0.0, a]) + [t1, t2, t3, 1.0]
        widths = ([0] if a == 0 else [0, 0]) + [tw, tw, 0, 0]
        xs = ([x0] if a == 0 else [x0, x0]) + [x0 + tw, x0 + tw, x0, x0]
        fmt = lambda seq: ";".join(f"{v:.4f}".rstrip("0").rstrip(".") for v in seq)
        # cursor is visible from the slot start until the line has been erased
        ctimes = ([0.0, t3] if a == 0 else [0.0, a, t3])
        cvals = ([1, 0] if a == 0 else [0, 1, 0])
        parts.append(f"""  <clipPath id="clip{i}">
    <rect x="{x0:.1f}" y="0" width="0" height="{h}">
      <animate attributeName="width" dur="{dur}s" repeatCount="indefinite" keyTimes="{fmt(times)}" values="{fmt(widths)}"/>
    </rect>
  </clipPath>
  <text x="{x0:.1f}" y="{h / 2 + fs * 0.35:.1f}" textLength="{tw:.1f}" lengthAdjust="spacingAndGlyphs" class="t" clip-path="url(#clip{i})">{html.escape(line)}</text>
  <rect y="{h / 2 - fs * 0.62:.1f}" width="3" height="{fs * 1.2:.1f}" rx="1" class="cur" opacity="0">
    <animate attributeName="x" dur="{dur}s" repeatCount="indefinite" keyTimes="{fmt(times)}" values="{fmt(xs)}"/>
    <animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{fmt(ctimes)}" values="{fmt(cvals)}"/>
  </rect>""")

    body = "\n".join(parts)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(', '.join(TYPING_LINES))}">
  <title>{html.escape(' · '.join(TYPING_LINES))}</title>
  <style>
    text {{ font-family: 'Fira Code', Consolas, 'Cascadia Mono', Menlo, monospace; font-size: {fs}px; font-weight: 500; }}
    .t {{ fill: #0969da; }}
    .cur {{ fill: #8250df; }}
    @media (prefers-color-scheme: dark) {{ .t {{ fill: #22d3ee; }} .cur {{ fill: #a78bfa; }} }}
  </style>
{body}
</svg>"""


def render_preview(svg_name, png_name):
    edge_path = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
    if not os.path.exists(edge_path):
        return
    cwd = os.getcwd()
    svg_path = os.path.join(cwd, "assets", svg_name).replace("\\", "/")
    out_path = os.path.join(cwd, "assets", png_name)
    profile = os.path.join(os.environ.get("TEMP", "."), "edge_preview_profile")
    cmd = [edge_path, '--headless', '--disable-gpu', f'--user-data-dir={profile}',
           f'--screenshot={out_path}', '--window-size=1190,720', f'file:///{svg_path}']
    subprocess.run(cmd, capture_output=True, text=True)
    print(f"assets/{png_name} generated!")


def main():
    os.makedirs("assets", exist_ok=True)
    stats = fetch_stats()
    stats_only = "--stats-only" in sys.argv or np is None

    svg_path = os.path.join("assets", "dark_mode.svg")
    if stats_only and os.path.exists(svg_path):
        update_stats_in_svg(svg_path, stats)
    else:
        for mode in ("dark",):  # one dark terminal card looks right on light and dark pages
            out = os.path.join("assets", f"{mode}_mode.svg")
            with open(out, "w", encoding="utf-8") as f:
                f.write(create_svg(mode, stats))
            print(f"{out} created!")

    with open(os.path.join("assets", "typing.svg"), "w", encoding="utf-8") as f:
        f.write(build_typing_svg())
    print("assets/typing.svg created!")

    render_preview("dark_mode.svg", "preview.png")


if __name__ == "__main__":
    main()
