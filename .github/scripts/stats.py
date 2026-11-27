"""Regenerates assets/stats-{light,dark}.svg with a live contribution graph.

Run by .github/workflows/contributions.yml. Needs GITHUB_TOKEN and GH_LOGIN.
"""
import json, os, pathlib, urllib.request

LOGIN = os.environ.get("GH_LOGIN", "Mendzyy")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = pathlib.Path(__file__).resolve().parents[2] / "assets"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
  totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]

SANS = "'Bricolage Grotesque', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"

THEMES = {
    "dark": dict(bg1="#0F1217", bg2="#161B23", border="#FFFFFF", text="#F2F4F8", muted="#A3ADBD", dim="#727E90",
                 acc="#6F8BFF", acc2="#8FC8FF", cells=["#1F2630", "#0E4429", "#006D32", "#26A641", "#39D353"]),
    "light": dict(bg1="#FFFFFF", bg2="#F4F6FA", border="#0E1016", text="#0E1016", muted="#4A5265", dim="#7A8396",
                  acc="#1B37F0", acc2="#3D7BFF", cells=["#E6E9EF", "#9BE9A8", "#40C463", "#30A14E", "#216E39"]),
}


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "User-Agent": "profile-readme-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def tile(t, x, w, big, label, n):
    return f"""  <g class="rise d{n}" transform="translate({x} 0)">
    <rect x="1" y="1" width="{w-2}" height="138" rx="22" fill="url(#card)" stroke="{t['border']}" stroke-opacity="0.10" stroke-width="1.5"/>
    <text x="28" y="76" class="sans" font-size="52" font-weight="700" letter-spacing="-1.5" fill="url(#ink)">{big}</text>
    <text x="28" y="110" class="sans" font-size="14.5" fill="{t['muted']}">{label}</text>
  </g>
"""


def render(t, cal):
    weeks = cal["weeks"][-53:]
    total = cal["totalContributions"]
    X0, W = 572, 628
    pitch, cell = 11, 9
    gx = (W - (len(weeks) * pitch - 2)) / 2
    gy = 48
    cells = []
    for wi, week in enumerate(weeks):
        for day in week["contributionDays"]:
            # weekday from date keeps partial first/last weeks aligned (Sunday = row 0)
            y, m, d = map(int, day["date"].split("-"))
            import datetime
            row = (datetime.date(y, m, d).weekday() + 1) % 7
            lvl = LEVELS.index(day["contributionLevel"])
            n = day["contributionCount"]
            cells.append(
                f'<rect x="{gx + wi*pitch:.1f}" y="{gy + row*pitch}" width="{cell}" height="{cell}" rx="2" fill="{t["cells"][lvl]}">'
                f'<title>{n} contribution{"" if n == 1 else "s"} on {day["date"]}</title></rect>'
            )
    legend = "".join(
        f'<rect x="{W - 24 - 34 - (5 - i) * 12}" y="22" width="9" height="9" rx="2" fill="{c}"/>' for i, c in enumerate(t["cells"])
    )
    graph = f"""  <g class="rise d3" transform="translate({X0} 0)">
    <rect x="1" y="1" width="{W-2}" height="138" rx="22" fill="url(#card)" stroke="{t['border']}" stroke-opacity="0.10" stroke-width="1.5"/>
    <text x="{gx:.1f}" y="31" class="sans" font-size="14.5" fill="{t['muted']}"><tspan font-weight="700" fill="{t['text']}">{total:,}</tspan> contributions in the last year</text>
    <text x="{W - 24 - 34 - 5*12 - 8}" y="31" text-anchor="end" class="mono" font-size="10.5" fill="{t['dim']}">Less</text>
    {legend}
    <text x="{W - 24}" y="31" text-anchor="end" class="mono" font-size="10.5" fill="{t['dim']}">More</text>
    {''.join(cells)}
  </g>
"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 140" width="1200" height="140" role="img" aria-labelledby="t d">
  <title id="t">HybFalcon Digital in numbers</title>
  <desc id="d">8+ years building hybrid apps. 4.9 stars from 8 verified Upwork reviews. {total} GitHub contributions in the last year.</desc>
  <defs>
    <linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['bg1']}"/><stop offset="1" stop-color="{t['bg2']}"/></linearGradient>
    <linearGradient id="ink" gradientUnits="userSpaceOnUse" x1="28" y1="0" x2="200" y2="0"><stop offset="0" stop-color="{t['acc']}"/><stop offset="1" stop-color="{t['acc2']}"/></linearGradient>
  </defs>
  <style>
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
    .rise {{ opacity: 0; animation: rise .9s cubic-bezier(.2,.7,.2,1) forwards; }}
    .d1 {{ animation-delay: .1s }} .d2 {{ animation-delay: .25s }} .d3 {{ animation-delay: .4s }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(14px) }} to {{ opacity: 1; transform: none }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} .rise {{ opacity: 1; }} }}
  </style>
{tile(t, 0, 262, "8+", "years building hybrid apps", 1)}{tile(t, 286, 262, "4.9★", "from 8 verified Upwork reviews", 2)}{graph}</svg>
"""


if __name__ == "__main__":
    cal = fetch()
    for name, t in THEMES.items():
        (OUT / f"stats-{name}.svg").write_text(render(t, cal))
    print(f"{cal['totalContributions']} contributions, {len(cal['weeks'])} weeks")
