import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = "yoz0816"
TOKEN = os.environ["GITHUB_TOKEN"]
QUERY = """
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
    }
  }
}
"""

def fetch_calendar():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({
            "query": QUERY,
            "variables": {"login": USERNAME},
        }).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {payload['errors']}")
    return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]

def color_for(count):
    if count == 0:
        return "#142235"
    if count == 1:
        return "#174D46"
    if count <= 3:
        return "#237A69"
    if count <= 6:
        return "#36B394"
    return "#67E8C2"

def build_svg(calendar):
    weeks = calendar["weeks"]
    cells = []
    x0, y0, step, size = 28, 38, 13, 9
    for week_index, week in enumerate(weeks):
        for day_index, day in enumerate(week["contributionDays"]):
            x = x0 + week_index * step
            y = y0 + day_index * step
            count = day["contributionCount"]
            date = html.escape(day["date"])
            title = html.escape(f"{count} contributions on {day['date']}")
            delay = (week_index * 0.045 + day_index * 0.025) % 2.4
            cells.append(
                f'<rect x="{x}" y="{y}" width="{size}" height="{size}" '
                f'rx="2" fill="{color_for(count)}" '
                f'class="pulse" style="animation-delay:-{delay:.2f}s">'
                f'<title>{title}</title></rect>'
            )

    width = x0 * 2 + max(0, len(weeks) - 1) * step + size
    height = 145
    total = calendar["totalContributions"]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" role="img"
  aria-label="GitHub contribution calendar for {USERNAME}, {total} contributions in the last year"
  viewBox="0 0 {width} {height}" width="100%" height="auto">
  <title>{USERNAME} GitHub contribution activity</title>
  <desc>{total} contributions in the last year. Contribution squares pulse with a mint glow; brighter squares represent more activity.</desc>
  <defs>
    <filter id="glow" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="2.1" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <style>
    .pulse {{
      transform-box: fill-box;
      transform-origin: center;
      animation: mint-pulse 2.8s ease-in-out infinite;
    }}
    @keyframes mint-pulse {{
      0%, 100% {{ opacity: .76; filter: none; }}
      50% {{ opacity: 1; filter: url(#glow); }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .pulse {{ animation: none; }}
    }}
  </style>
  <rect width="100%" height="100%" rx="10" fill="#0D1524"/>
  <text x="28" y="20" fill="#67E8C2" font-family="Arial,sans-serif"
    font-size="12" font-weight="700">CONTRIBUTION ACTIVITY</text>
  <text x="{width - 28}" y="20" fill="#A8B3C7" font-family="Arial,sans-serif"
    font-size="10" text-anchor="end">{total} contributions · last year</text>
  <g>{''.join(cells)}</g>
  <g fill="#A8B3C7" font-family="Arial,sans-serif" font-size="9">
    <text x="28" y="137">Less</text>
    <rect x="57" y="128" width="9" height="9" rx="2" fill="#142235"/>
    <rect x="70" y="128" width="9" height="9" rx="2" fill="#174D46"/>
    <rect x="83" y="128" width="9" height="9" rx="2" fill="#237A69"/>
    <rect x="96" y="128" width="9" height="9" rx="2" fill="#36B394"/>
    <rect x="109" y="128" width="9" height="9" rx="2" fill="#67E8C2"/>
    <text x="124" y="137">More</text>
  </g>
</svg>
'''

if __name__ == "__main__":
    calendar = fetch_calendar()
    Path("contribution-pulse.svg").write_text(build_svg(calendar), encoding="utf-8")
