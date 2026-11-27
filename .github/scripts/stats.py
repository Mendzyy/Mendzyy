"""Regenerates the stats strip and the full-width contribution graph.

Writes assets/numbers-{light,dark}.svg and assets/contributions-{light,dark}.svg.
Run by .github/workflows/contributions.yml. Needs GITHUB_TOKEN and GH_LOGIN.
"""
import datetime, json, os, pathlib, urllib.request

LOGIN = os.environ.get("GH_LOGIN", "Mendzyy")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = pathlib.Path(__file__).resolve().parents[2] / "assets"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
  totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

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


def head(t, w, h, title, desc, ink_x2):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">
  <title id="t">{title}</title>
  <desc id="d">{desc}</desc>
  <defs>
    <linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['bg1']}"/><stop offset="1" stop-color="{t['bg2']}"/></linearGradient>
    <linearGradient id="ink" gradientUnits="userSpaceOnUse" x1="28" y1="0" x2="{ink_x2}" y2="0"><stop offset="0" stop-color="{t['acc']}"/><stop offset="1" stop-color="{t['acc2']}"/></linearGradient>
  </defs>
  <style>
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
    .rise {{ opacity: 0; animation: rise .9s cubic-bezier(.2,.7,.2,1) forwards; }}
    .d1 {{ animation-delay: .1s }} .d2 {{ animation-delay: .25s }} .d3 {{ animation-delay: .4s }} .d4 {{ animation-delay: .55s }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(14px) }} to {{ opacity: 1; transform: none }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} .rise {{ opacity: 1; }} }}
  </style>
"""


def card(t, w, h, rx=22):
    return f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{rx}" fill="url(#card)" stroke="{t["border"]}" stroke-opacity="0.10" stroke-width="1.5"/>'


def render_stats(t):
    def tile(x, big, label, n):
        return f"""  <g class="rise d{n}" transform="translate({x} 0)">
    {card(t, 588, 140)}
    <text x="30" y="76" class="sans" font-size="52" font-weight="700" letter-spacing="-1.5" fill="url(#ink)">{big}</text>
    <text x="30" y="110" class="sans" font-size="15" fill="{t['muted']}">{label}</text>
  </g>
"""
    return (head(t, 1200, 140, "HybFalcon Digital in numbers", "8+ years building hybrid apps. 4.9 stars average from 8 verified Upwork reviews.", 220)
            + tile(0, "8+", "years building hybrid apps with Ionic, Cordova and Capacitor", 1)
            + tile(612, "4.9★", "average from 8 verified Upwork reviews", 2) + "</svg>\n")


def streaks(days):
    today = datetime.date.today().isoformat()
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    past = [d for d in days if d["date"] <= today]
    if past and past[-1]["contributionCount"] == 0:
        past = past[:-1]          # today may simply not have happened yet
    current = 0
    for d in reversed(past):
        if not d["contributionCount"]:
            break
        current += 1
    return current, longest


def render_graph(t, cal):
    W, H = 1200, 420
    weeks = cal["weeks"][-53:]
    days = [d for w in weeks for d in w["contributionDays"]]
    total = cal["totalContributions"]
    current, longest = streaks(days)
    best = max(days, key=lambda d: d["contributionCount"])
    active = sum(1 for d in days if d["contributionCount"])

    pitch, cell = 20, 16
    gx, gy = 96, 176
    cells, months, last_month = [], [], None
    for wi, week in enumerate(weeks):
        first = datetime.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and wi < len(weeks) - 1:
            if last_month is not None or first.day <= 7:
                months.append(f'<text x="{gx + wi*pitch}" y="{gy - 12}" class="mono" font-size="12" fill="{t["dim"]}">{MONTHS[first.month-1]}</text>')
            last_month = first.month
        for day in week["contributionDays"]:
            row = (datetime.date.fromisoformat(day["date"]).weekday() + 1) % 7   # Sunday = row 0
            n = day["contributionCount"]
            cells.append(
                f'<rect x="{gx + wi*pitch}" y="{gy + row*pitch}" width="{cell}" height="{cell}" rx="3.5" fill="{t["cells"][LEVELS.index(day["contributionLevel"])]}">'
                f'<title>{n} contribution{"" if n == 1 else "s"} on {day["date"]}</title></rect>')
    day_labels = "".join(
        f'<text x="{gx - 12}" y="{gy + r*pitch + 12}" text-anchor="end" class="mono" font-size="12" fill="{t["dim"]}">{lab}</text>'
        for r, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")))

    lx = W - 56
    legend = (f'<text x="{lx}" y="76" text-anchor="end" class="mono" font-size="12" fill="{t["dim"]}">More</text>'
              + "".join(f'<rect x="{lx - 44 - (5-i)*20}" y="63" width="16" height="16" rx="3.5" fill="{c}"/>' for i, c in enumerate(t["cells"]))
              + f'<text x="{lx - 44 - 5*20 - 10}" y="76" text-anchor="end" class="mono" font-size="12" fill="{t["dim"]}">Less</text>')

    facts = [(f"{current}", "day current streak" if current != 1 else "day current streak"),
             (f"{longest}", "day longest streak"),
             (f"{active}", "active days"),
             (f"{best['contributionCount']}", f"on the best day, {best['date']}")]
    fact_svg = ""
    for i, (num, lab) in enumerate(facts):
        x = 56 + i * 272
        fact_svg += (f'<text x="{x}" y="382" class="sans" font-size="15" fill="{t["muted"]}">'
                     f'<tspan font-size="24" font-weight="700" fill="{t["text"]}">{num}</tspan><tspan dx="8">{lab}</tspan></text>')

    num_w = len(f"{total:,}") * 27
    return (head(t, W, H, "GitHub contributions", f"{total} contributions in the last year. Current streak {current} days, longest streak {longest} days, {active} active days.", 56 + num_w)
            + f"""  {card(t, W, H, 28)}
  <g class="rise d1">
    <circle cx="62" cy="52" r="5" fill="#2DA44E"/>
    <text x="80" y="57" class="mono" font-size="13" letter-spacing="2.2" fill="{t['muted']}">GITHUB ACTIVITY  ·  REFRESHED HOURLY</text>
  </g>
  <g class="rise d2">
    <text x="54" y="124" class="sans" font-size="58" font-weight="700" letter-spacing="-1.8" fill="url(#ink)">{total:,}</text>
    <text x="{56 + num_w + 14}" y="124" class="sans" font-size="20" fill="{t['muted']}">contributions in the last year</text>
    {legend}
  </g>
  <g class="rise d3">
    {''.join(months)}
    {day_labels}
    {''.join(cells)}
  </g>
  <g class="rise d4">
    <line x1="56" y1="340" x2="{W-56}" y2="340" stroke="{t['border']}" stroke-opacity="0.08"/>
    {fact_svg}
  </g>
</svg>
""")


if __name__ == "__main__":
    cal = fetch()
    for name, t in THEMES.items():
        (OUT / f"numbers-{name}.svg").write_text(render_stats(t))
        (OUT / f"contributions-{name}.svg").write_text(render_graph(t, cal))
    print(f"{cal['totalContributions']} contributions, {len(cal['weeks'])} weeks")
