"""Builds the README section cards (about, building, stack, research, stats) as
self-hosted terminal-style SVGs that match assets/dark_mode.svg. Uses the public
GitHub REST API (and GraphQL when GITHUB_TOKEN is set)."""
import datetime
import html
import json
import os
import textwrap
import urllib.error
import urllib.request
from collections import Counter

USER = "rosdebbu"
W = 1150
CW = 9.6  # px per character at 16px (Consolas, size-adjusted like the profile card)
BG, BORDER, TEXT = "#161b22", "#30363d", "#c9d1d9"
KEY, VAL, DIM, GREEN, CHIP = "#ffa657", "#a5d6ff", "#616e7f", "#3fb950", "#21262d"

STYLE = f"""
@font-face {{ src: local('Consolas'), local('Consolas Bold'); font-family: 'ConsolasFallback';
  font-display: swap; -webkit-size-adjust: 109%; size-adjust: 109%; }}
text, tspan {{ white-space: pre; fill: {TEXT}; }}
.key {{ fill: {KEY}; }} .val {{ fill: {VAL}; }} .dim {{ fill: {DIM}; }} .grn {{ fill: {GREEN}; }}
.lg {{ font-size: 18px; }} .b {{ font-weight: bold; }}
.cursor {{ fill: {VAL}; animation: blink 1s steps(2, start) infinite; }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}"""

BRAND = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#4b8bbe", "Rust": "#dea584",
    "C++": "#f34b7d", "Java": "#b07219", "SQL": "#e38c00", "Bash": "#89e051",
    "React 19": "#61dafb", "Next.js": "#ffffff", "Vue 3": "#41b883", "Three.js": "#ffffff",
    "WebGL": "#990000", "Tailwind CSS": "#06b6d4", "Vite": "#a78bfa",
    "FastAPI": "#05998b", "Node.js": "#6cc24a", "Express": "#c9d1d9", "WebSockets": "#f59e0b",
    "PostgreSQL": "#5b8def", "Prisma": "#7f8cff", "Docker": "#2496ed",
    "PyTorch": "#ee4c2c", "Scikit-learn": "#f7931e", "OpenFOAM": "#38bdf8",
    "ParaView": "#60a5fa", "ESP32": "#e7352c", "Linux": "#fcc624",
}
LANG_COLORS = {
    "Python": "#3572a5", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "HTML": "#e34c26",
    "CSS": "#563d7c", "SCSS": "#c6538c", "C++": "#f34b7d", "C": "#8b949e", "Java": "#b07219",
    "Jupyter Notebook": "#da5b0b", "Shell": "#89e051", "Dart": "#00b4ab", "Kotlin": "#a97bff",
    "PHP": "#4f5d95", "Go": "#00add8", "Rust": "#dea584", "Vue": "#41b883", "Makefile": "#427819",
    "Dockerfile": "#384d54", "Swift": "#f05138", "R": "#198ce7", "SQL": "#e38c00",
}

esc = lambda s: html.escape(str(s), quote=True)


def rich(s):
    """'**x**' marks a highlighted value."""
    return "".join(f'<tspan class="val">{esc(p)}</tspan>' if i % 2 else esc(p) for i, p in enumerate(s.split("**")))


def header(title, w=W):
    x = 30 + len(title) * CW + 12
    return (f'<text x="30" y="44">{esc(title)}</text>'
            f'<line x1="{x:.0f}" y1="39" x2="{w - 30}" y2="39" stroke="{DIM}" stroke-dasharray="2 5" stroke-linecap="round"/>')


def card(h, body, label, w=W, head=True):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-size="16px" font-family="ConsolasFallback,Consolas,monospace" role="img" aria-label="{esc(label)}">
<style>{STYLE}</style>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="15" fill="{BG}" stroke="{BORDER}" stroke-width="1.5"/>
{header(label.split(' — ')[0], w) if head else ''}
{body}
</svg>"""


PORTFOLIO = "itzdebjijttt.vercel.app"


def tile(kind, handle, accent, hint):
    body = (f'<rect x="22" y="26" width="4" height="64" rx="2" fill="{accent}"/>'
            f'<text x="40" y="42" class="dim">// {esc(kind)}</text>'
            f'<text x="40" y="68" class="val b" font-size="14px">{esc(handle)}</text>'
            f'<text x="40" y="94" class="dim">{esc(hint)} -&gt;</text>')
    return card(116, body, f"{kind} — {handle}", w=280, head=False)


def chips(items, x, y, max_x=W - 30):
    out = ""
    for name in items:
        w = 26 + len(name) * 8.4 + 14
        if x + w > max_x:
            raise ValueError(f"Chip '{name}' overflows card width ({x + w:.0f} > {max_x})")
        out += (f'<rect x="{x:.0f}" y="{y - 20}" width="{w:.0f}" height="30" rx="8" fill="{CHIP}" stroke="{BORDER}"/>'
                f'<circle cx="{x + 14:.0f}" cy="{y - 5}" r="4.5" fill="{BRAND[name]}"/>'
                f'<text x="{x + 26:.0f}" y="{y}" font-size="14px">{esc(name)}</text>')
        x += w + 10
    return out


def about():
    lines = [
        "3rd-year B.Tech CSE (**Data Science**) at **SRMIST**, Kattankulathur ('28 · **Open to Internships**)",
        "**NASA Space Apps 2026 Global Nominee** &amp; **Published Zenodo Researcher**",
        "Engineering **full-stack products**, **browser-native CFD (OpenFOAM / WebGL)** &amp; **applied AI**",
        "Co-authoring **Graph Neural Networks (GNN)** research · Always **building • learning • shipping**",
    ]
    body = '<text x="30" y="86" class="dim">$ whoami</text>'
    for i, line in enumerate(lines):
        # Avoid double-escaping &amp; in source strings
        raw = line.replace("&amp;", "&")
        body += f'<text x="30" y="{124 + i * 34}" class="lg"><tspan class="key">&gt; </tspan>{rich(raw)}</text>'
    end = 124 + len(lines) * 34 + 6
    body += f'<text x="30" y="{end}" class="dim">$ <tspan class="cursor">█</tspan></text>'
    return card(end + 34, body, "about")


def building():
    desc = textwrap.wrap(
        "An open-source AI agent workspace combining a React 19 web dashboard, terminal UI, and "
        "FastAPI/Rust execution backend with real-time WebSocket telemetry, PostgreSQL persistence, "
        "Docker Compose, CI with 86 passing tests, and VitePress docs.",
        98,
    )
    body = (f'<text x="30" y="92" class="val b" font-size="28px">OpenZess</text>'
            f'<text x="{W - 30}" y="90" text-anchor="end"><tspan class="grn">● </tspan>250+ commits · 86 tests passing</text>'
            f'<text x="30" y="124" class="key lg">Open-Source AI Agent Workspace &amp; Live Telemetry Studio</text>')
    for i, line in enumerate(desc):
        body += f'<text x="30" y="{160 + i * 28}" class="lg">{esc(line)}</text>'
    y = 160 + len(desc) * 28 + 26
    body += chips(["React 19", "TypeScript", "Python", "FastAPI", "Rust", "PostgreSQL", "Docker"], 30, y)
    body += f'<text x="{W - 30}" y="{y}" text-anchor="end" class="dim">github.com/{USER}/openzess -&gt;</text>'
    return card(y + 36, body, "currently.building — OpenZess")


def projects():
    items = [
        (
            "OpenZess Studio & FoamTwin",
            "2D/3D WebGL CFD · OpenFOAM",
            "Browser Navier-Stokes & thermal simulators streaming Python solvers to Three.js/WebGL with ParaView export.",
            "rosdebbu/openn_fOam",
        ),
        (
            "GeoHarmonix",
            "NASA Space Apps '26 Nominee",
            "Harmonizing 26 years of NASA MODIS & VIIRS FIRMS active-fire satellite data into an interactive calendar and globe.",
            "rosdebbu/GeoHarmonix",
        ),
        (
            "SatyaPay & AgroTech ML",
            "Fintech (<5ms) · Zenodo Paper",
            "Zero-latency local EMI cost detector Chrome extension, plus 99.55% crop ML platform with published Zenodo dataset audit.",
            "rosdebbu/SatyaPay",
        ),
    ]
    col = (W - 60) / 3
    wrapped_all = [textwrap.wrap(desc, 31) for _, _, desc, _ in items]
    max_lines = max(len(w) for w in wrapped_all)
    repo_y = 144 + max_lines * 25 + 16
    body = ""
    for i, ((title, tag, _, repo), wrapped) in enumerate(zip(items, wrapped_all)):
        x = 30 + i * col + (24 if i else 0)
        body += (f'<text x="{x:.0f}" y="84" class="dim">[0{i + 1}] {esc(tag)}</text>'
                 f'<text x="{x:.0f}" y="112" class="val lg b">{esc(title)}</text>')
        for j, line in enumerate(wrapped):
            body += f'<text x="{x:.0f}" y="{144 + j * 25}">{esc(line)}</text>'
        body += f'<text x="{x:.0f}" y="{repo_y}" class="key" font-size="14px">{esc(repo)} -&gt;</text>'
    for i in (1, 2):
        body = f'<line x1="{30 + i * col:.0f}" y1="70" x2="{30 + i * col:.0f}" y2="{repo_y + 6}" stroke="{BORDER}"/>' + body
    return card(repo_y + 34, body, "selected.work")


def stack():
    groups = {
        "languages": ["TypeScript", "JavaScript", "Python", "Rust", "C++", "Java", "SQL", "Bash"],
        "frontend/3d": ["React 19", "Next.js", "Vue 3", "Three.js", "WebGL", "Tailwind CSS", "Vite"],
        "backend/sys": ["FastAPI", "Node.js", "Express", "WebSockets", "PostgreSQL", "Prisma", "Docker"],
        "ai-ml/cfd": ["PyTorch", "Scikit-learn", "OpenFOAM", "ParaView", "ESP32", "Linux"],
    }
    body = ""
    for i, (name, items) in enumerate(groups.items()):
        y = 96 + i * 54
        body += f'<text x="30" y="{y}" class="key">{esc(name)}</text>' + chips(items, 200, y)
    return card(96 + len(groups) * 54 - 8, body, "stack")


def research():
    items = [
        (
            "CFD & WebGL Lab",
            "Python/Rust Navier-Stokes solvers, OpenFOAM meshing, and 60fps Three.js & GLSL scientific viewports with ParaView export.",
        ),
        (
            "GNN & Applied ML",
            "Co-authoring SRMIST GNN benchmark paper + published Zenodo dataset audit (DOI: 10.5281/zenodo.24333948, 99.55% crop ML).",
        ),
        (
            "ShoreSense IoT",
            "Custom ESP32 multi-sensor smart stick field-tested across 100m at Elliot's Beach, Chennai with fuzzy-logic ML telemetry.",
        ),
    ]
    col = (W - 60) / 3
    body = ""
    max_lines = 0
    for i, (title, desc) in enumerate(items):
        x = 30 + i * col + (24 if i else 0)
        wrapped = textwrap.wrap(desc, 31)
        max_lines = max(max_lines, len(wrapped))
        body += f'<text x="{x:.0f}" y="84" class="dim">[0{i + 1}]</text><text x="{x:.0f}" y="112" class="key lg b">{esc(title)}</text>'
        for j, line in enumerate(wrapped):
            body += f'<text x="{x:.0f}" y="{146 + j * 26}">{esc(line)}</text>'
    bottom_y = 146 + max_lines * 26
    for i in (1, 2):
        body = f'<line x1="{30 + i * col:.0f}" y1="70" x2="{30 + i * col:.0f}" y2="{bottom_y}" stroke="{BORDER}"/>' + body
    return card(bottom_y + 28, body, "research.systems")


def _headers():
    h = {"User-Agent": "profile-cards", "Accept": "application/vnd.github+json"}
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
    """Return GraphQL contribution stats dict if GITHUB_TOKEN is available, else None."""
    if not (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")):
        return None
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar { totalContributions }
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          totalRepositoriesWithContributedCommits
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
            data = json.load(r)
        return data["data"]["user"]["contributionsCollection"]
    except (urllib.error.URLError, KeyError, TypeError):
        return None


def stats():
    user = get(f"users/{USER}")
    repos = get_all_repos(USER)
    contrib = get_contributions(USER)
    langs = Counter(r["language"] for r in repos if r["language"] and not r["fork"]).most_common(6)
    total = sum(n for _, n in langs) or 1
    rows = [
        ("Repos", user["public_repos"]),
        ("Stars", sum(r["stargazers_count"] for r in repos)),
        ("Followers", user["followers"]),
        ("Following", user["following"]),
    ]
    if contrib:
        rows.append(("Contributions.1y", contrib["contributionCalendar"]["totalContributions"]))
        rows.append(("PRs.opened", contrib["totalPullRequestContributions"]))
    else:
        rows.append(("Member.since", user["created_at"][:4]))

    body = '<text x="30" y="86" class="dim">$ gh stats --user ' + USER + '</text>'
    for i, (k, v) in enumerate(rows):
        dots = "." * max(2, 34 - len(k) - len(str(v)) - 4)
        body += (f'<text x="30" y="{128 + i * 36}" class="lg"><tspan class="dim">. </tspan><tspan class="key">{esc(k)}</tspan>'
                 f'<tspan class="dim"> {dots} </tspan><tspan class="val b">{esc(v)}</tspan></text>')
    line_end = 128 + max(len(rows), len(langs)) * 36 - 20
    body += f'<line x1="540" y1="70" x2="540" y2="{line_end}" stroke="{BORDER}"/>'
    body += '<text x="570" y="86" class="dim">$ top languages (by repo)</text>'
    for i, (lang, n) in enumerate(langs):
        y = 128 + i * 36
        w = max(8, 300 * n / total)
        body += (f'<text x="570" y="{y}" class="lg">{esc(lang)}</text>'
                 f'<rect x="760" y="{y - 14}" width="300" height="14" rx="7" fill="{CHIP}"/>'
                 f'<rect x="760" y="{y - 14}" width="{w:.0f}" height="14" rx="7" fill="{LANG_COLORS.get(lang, "#8b949e")}"/>'
                 f'<text x="1072" y="{y}" class="dim">{round(100 * n / total)}%</text>')
    updated = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    h = 128 + max(len(rows), len(langs)) * 36 + 16
    body += f'<text x="{W - 30}" y="{h - 14}" text-anchor="end" font-size="12px" class="dim">updated {updated} UTC</text>'
    return card(h, body, "github.stats")


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    for kind, handle, accent, hint in [("portfolio", PORTFOLIO, "#a78bfa", "visit site"),
                                       ("linkedin", "debjit-das-6b0452327", "#58a6ff", "connect"),
                                       ("leetcode", "debbjitttt", "#ffa116", "see my solves"),
                                       ("email", "debjitsince90908@gmail.com", "#ea4335", "get in touch")]:
        with open(os.path.join("assets", f"link_{kind}.svg"), "w", encoding="utf-8") as f:
            f.write(tile(kind, handle, accent, hint))
        print(f"assets/link_{kind}.svg created!")
    for name, fn in [
        ("about", about),
        ("building", building),
        ("projects", projects),
        ("stack", stack),
        ("research", research),
        ("stats", stats),
    ]:
        with open(os.path.join("assets", f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(fn())
        print(f"assets/{name}.svg created!")
