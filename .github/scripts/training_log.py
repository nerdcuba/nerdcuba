#!/usr/bin/env python3
"""Render assets/training-log.svg: GitHub activity styled as an ML training run.

Env: GITHUB_TOKEN, GH_USER. Optional: MOCK=1 to render with fake data.
"""
import datetime as dt
import json
import os
import random
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "nerdcuba")
OUT = os.environ.get("OUT", "assets/training-log.svg")
FONT = "'JetBrains Mono','SF Mono','Cascadia Code',Consolas,'Liberation Mono',monospace"
VIO, CYA, YEL, BG, MUTED, TXT = "#8b5cf6", "#22d3ee", "#e6db74", "#0a0b14", "#64748b", "#e2e8f0"
MIX_COLORS = [VIO, CYA, YEL, "#f472b6", "#34d399", "#475569"]

QUERY = """
query($login:String!){
  user(login:$login){
    contributionsCollection{
      contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
    }
    repositories(ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC, first:100){
      nodes{ languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name } } } }
    }
  }
}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    u = data["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return cal["totalContributions"], days, langs


def mock():
    random.seed(3)
    start = dt.date.today() - dt.timedelta(days=364)
    days = []
    for i in range(365):
        d = start + dt.timedelta(days=i)
        base = 1 + i / 70
        days.append((d.isoformat(), max(0, int(random.gauss(base, 2.5))) if random.random() > 0.25 else 0))
    langs = {"TypeScript": 520000, "Python": 310000, "Shell": 120000, "JavaScript": 60000, "HTML": 30000, "CSS": 9000}
    return sum(c for _, c in days), days, langs


def streaks(days):
    counts = [c for _, c in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    cur, i = 0, len(counts) - 1
    if i >= 0 and counts[i] == 0:  # today not counted yet
        i -= 1
    while i >= 0 and counts[i] > 0:
        cur += 1
        i -= 1
    return cur, longest


def smooth_path(pts, floor=None):
    if len(pts) < 2:
        return ""
    d = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        if floor is not None:
            c1, c2 = (c1[0], min(c1[1], floor)), (c2[0], min(c2[1], floor))
        d.append(f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    return " ".join(d)


def render(total, days, langs):
    days = days[-364:]
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    wsum = [sum(c for _, c in w) for w in weeks]
    cur, longest = streaks(days)
    active = sum(1 for _, c in days if c > 0)
    best = max(wsum) if wsum else 0

    W, H = 1200, 460
    cx0, cx1, cy0, cy1 = 78, 770, 116, 380
    top = max(4, int(best * 1.15 + 0.999))
    n = len(wsum)
    pts = [(cx0 + (cx1 - cx0) * i / max(1, n - 1), cy1 - (cy1 - cy0) * v / top) for i, v in enumerate(wsum)]
    line = smooth_path(pts, cy1)
    area = f"{line} L{cx1},{cy1} L{cx0},{cy1} Z" if line else ""

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    s.append(f'''<defs>
<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{VIO}"/><stop offset="1" stop-color="{CYA}"/></linearGradient>
<linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{VIO}" stop-opacity=".35"/><stop offset="1" stop-color="{VIO}" stop-opacity="0"/></linearGradient>
<linearGradient id="bd" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{VIO}" stop-opacity=".7"/><stop offset="1" stop-color="{CYA}" stop-opacity=".3"/></linearGradient>
<linearGradient id="sh" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="mix"><rect x="820" y="354" width="340" height="12" rx="6"/></clipPath>
</defs>
<style>
@keyframes draw{{from{{stroke-dasharray:1;stroke-dashoffset:1}}to{{stroke-dasharray:1;stroke-dashoffset:0}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes pulse{{0%,100%{{opacity:.25}}50%{{opacity:.9}}}}
.ln{{animation:draw 2.2s ease-out}}
.ar{{animation:fade 2.4s ease-in}}
.tile{{animation:fade .8s ease-out}}
.pl{{animation:pulse 1.6s ease-in-out infinite}}
text{{font-family:{FONT}}}
</style>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="{BG}" stroke="url(#bd)" stroke-width="1.5"/>''')
    upd = dt.date.today().isoformat()
    dots = "".join(f'<tspan fill="#34d399" opacity=".15">.<animate attributeName="opacity" values=".15;1;.15" dur="1.5s" begin="{i*0.25}s" repeatCount="indefinite"/></tspan>' for i in range(3))
    s.append(f'''<circle cx="36" cy="41" r="5" fill="#34d399" class="pl"/>
<text x="52" y="47" font-size="18" fill="{TXT}">run: <tspan fill="{YEL}">{escape(USER)}/activity</tspan> <tspan fill="{MUTED}">· status:</tspan> <tspan fill="#34d399">training</tspan>{dots}</text>
<text x="{W-32}" y="47" font-size="14" fill="{MUTED}" text-anchor="end">updated {upd} · window: 52w</text>
<path d="M1,72 H{W-1}" stroke="#fff" stroke-opacity=".06"/>''')
    # chart
    s.append(f'<text x="{cx0}" y="102" font-size="14" fill="{MUTED}">train/contributions_per_week</text>')
    for k in range(5):
        y = cy1 - (cy1 - cy0) * k / 4
        s.append(f'<path d="M{cx0},{y:.1f} H{cx1}" stroke="#fff" stroke-opacity="{.10 if k == 0 else .045}"/>')
        s.append(f'<text x="{cx0-10}" y="{y+4:.1f}" font-size="14" fill="#475569" text-anchor="end">{round(top*k/4)}</text>')
    seen = set()
    for i, w in enumerate(weeks):
        m = dt.date.fromisoformat(w[0][0]).strftime("%b").lower()
        if m not in seen and i % 4 == 0 and i >= 2:
            seen.add(m)
            x = cx0 + (cx1 - cx0) * i / max(1, n - 1)
            s.append(f'<text x="{x:.1f}" y="{cy1+26}" font-size="14" fill="#475569" text-anchor="middle">{m}</text>')
    if line:
        s.append(f'<path d="{area}" fill="url(#a)" class="ar"/>')
        s.append(f'<path d="{line}" fill="none" stroke="url(#g)" stroke-width="2.5" stroke-linecap="round" pathLength="1" class="ln" id="curve"/>')
        s.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.08;.9;1" dur="7s" begin="2.4s" repeatCount="indefinite"/>'
                 f'<circle r="9" fill="{CYA}" opacity=".25"/><circle r="3.2" fill="#fff"/>'
                 f'<animateMotion dur="7s" begin="2.4s" repeatCount="indefinite"><mpath href="#curve"/></animateMotion></g>')
        lx, ly = pts[-1]
        s.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="9" fill="{CYA}" class="pl" opacity=".3"/><circle cx="{lx:.1f}" cy="{ly:.1f}" r="4" fill="{CYA}"/>')
    # tiles
    last30 = sum(c for _, c in days[-30:])
    prev30 = sum(c for _, c in days[-60:-30])
    trend = f"+{(last30-prev30)*100//prev30}% vs prev 30d" if prev30 and last30 > prev30 else "momentum"
    tiles = [("total_steps", f"{total:,}", "contributions · 1y"), ("last_30d", f"{last30:,}", trend),
             ("best_week", f"{best}", "peak throughput"), ("longest_streak", f"{longest}d", "consecutive days")]
    for i, (k, v, sub) in enumerate(tiles):
        x, y = 820 + (i % 2) * 178, 92 + (i // 2) * 114
        s.append(f'''<g class="tile"><rect x="{x}" y="{y}" width="162" height="102" rx="12" fill="#fff" fill-opacity=".03" stroke="#fff" stroke-opacity=".07"/>
<text x="{x+16}" y="{y+27}" font-size="14" fill="{MUTED}">{k}</text>
<text x="{x+16}" y="{y+66}" font-size="34" font-weight="700" fill="url(#g)">{v}</text>
<text x="{x+16}" y="{y+88}" font-size="12" fill="#475569">{sub}</text></g>''')
    # dataset mix
    tot = sum(langs.values()) or 1
    top5 = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    other = tot - sum(v for _, v in top5)
    parts = top5 + ([("Other", other)] if other > 0 else [])
    s.append(f'<text x="820" y="342" font-size="14" fill="{MUTED}">dataset_mix</text>')
    s.append(f'<g clip-path="url(#mix)"><rect x="820" y="354" width="340" height="12" fill="#1e2233"/>')
    x = 820.0
    for i, (name, v) in enumerate(parts):
        w = 340 * v / tot
        s.append(f'<rect x="{x:.1f}" y="354" width="{w+.5:.1f}" height="12" fill="{MIX_COLORS[i % len(MIX_COLORS)]}"/>')
        x += w
    s.append('<rect x="740" y="354" width="80" height="12" fill="url(#sh)"><animate attributeName="x" values="740;1160;1160" keyTimes="0;.4;1" dur="5s" begin="1.5s" repeatCount="indefinite"/></rect>')
    s.append('</g>')
    for i, (name, v) in enumerate(parts[:6]):
        lx, ly = 820 + (i % 2) * 178, 392 + (i // 2) * 24
        s.append(f'<circle cx="{lx+5}" cy="{ly-5}" r="5" fill="{MIX_COLORS[i % len(MIX_COLORS)]}"/>'
                 f'<text x="{lx+16}" y="{ly}" font-size="14" fill="#cbd5e1">{escape(name)} <tspan fill="#475569">{v*100/tot:.1f}%</tspan></text>')
    s.append("</svg>")
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w") as f:
        f.write("\n".join(s))
    print(f"wrote {OUT}: total={total} cur={cur} longest={longest} best_week={best}")


if __name__ == "__main__":
    render(*(mock() if os.environ.get("MOCK") else fetch()))
