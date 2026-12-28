import datetime as dt
import html
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USER = "yoz0816"
TOKEN = os.environ["GITHUB_TOKEN"]
BG = "#0D1524"
PANEL = "#111D30"
ACCENT = "#67E8C2"
WHITE = "#FFFFFF"
MUTED = "#A8B3C7"
BLUE = "#4F8FEA"


def api(url, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def get_profile_data():
    user = api(f"https://api.github.com/users/{USER}")
    repos = []
    page = 1
    while True:
        batch = api(
            f"https://api.github.com/users/{USER}/repos"
            f"?type=owner&per_page=100&page={page}"
        )
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    stars = sum(repo["stargazers_count"] for repo in repos)
    forks = sum(repo["forks_count"] for repo in repos)
    languages = {}
    for repo in repos:
        if repo["fork"]:
            continue
        try:
            for language, amount in api(repo["languages_url"]).items():
                languages[language] = languages.get(language, 0) + amount
        except (urllib.error.HTTPError, urllib.error.URLError):
            continue

    contributions = None
    now = dt.datetime.now(dt.timezone.utc)
    start = now - dt.timedelta(days=365)
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
        }
      }
    }
    """
    try:
        result = api(
            "https://api.github.com/graphql",
            method="POST",
            payload={
                "query": query,
                "variables": {
                    "login": USER,
                    "from": start.isoformat(),
                    "to": now.isoformat(),
                },
            },
        )
        collection = result["data"]["user"]["contributionsCollection"]
        contributions = sum(collection.values())
    except (KeyError, TypeError, urllib.error.HTTPError, urllib.error.URLError):
        pass

    return {
        "repos": len(repos),
        "stars": stars,
        "forks": forks,
        "followers": user["followers"],
        "contributions": contributions,
        "languages": languages,
    }


def svg_text(x, y, value, size=13, color=WHITE, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
        f'font-weight="{weight}" text-anchor="{anchor}">'
        f'{html.escape(str(value))}</text>'
    )


def write_stats(data):
    contribution_value = (
        f'{data["contributions"]:,}' if data["contributions"] is not None else "—"
    )
    metrics = [
        ("PUBLIC REPOSITORIES", f'{data["repos"]:,}'),
        ("TOTAL STARS", f'{data["stars"]:,}'),
        ("TOTAL FORKS", f'{data["forks"]:,}'),
        ("FOLLOWERS", f'{data["followers"]:,}'),
    ]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="495" height="180" viewBox="0 0 495 180">',
        '<rect x="1" y="1" width="493" height="178" rx="10" fill="#0D1524" stroke="#26364D"/>',
        svg_text(22, 30, "GitHub Statistics", 17, ACCENT, 700),
        svg_text(473, 29, "YOZ0816", 10, MUTED, 600, "end"),
        '<path d="M22 43H473" stroke="#26364D"/>',
    ]
    positions = [(25, 83), (265, 83), (25, 139), (265, 139)]
    for (label, value), (x, y) in zip(metrics, positions):
        parts.append(svg_text(x, y, value, 25, WHITE, 700))
        parts.append(svg_text(x, y + 19, label, 9, MUTED, 600))
    parts.append(svg_text(473, 164, f"Last updated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d} UTC", 8, MUTED, 400, "end"))
    parts.append("</svg>")
    Path("github-stats.svg").write_text("\n".join(parts), encoding="utf-8")


def write_languages(languages):
    ranked = sorted(languages.items(), key=lambda item: item[1], reverse=True)[:6]
    total = sum(amount for _, amount in ranked) or 1
    colors = [ACCENT, BLUE, "#C792EA", "#F6C177", "#E06C75", "#8BD5CA"]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="495" height="180" viewBox="0 0 495 180">',
        '<rect x="1" y="1" width="493" height="178" rx="10" fill="#0D1524" stroke="#26364D"/>',
        svg_text(22, 30, "Most Used Languages", 17, ACCENT, 700),
        '<path d="M22 43H473" stroke="#26364D"/>',
    ]
    if not ranked:
        parts.append(svg_text(22, 90, "No language data available yet.", 13, MUTED))
    else:
        bar_x, bar_y, bar_width = 22, 58, 451
        cursor = bar_x
        for index, (_, amount) in enumerate(ranked):
            width = bar_width * amount / total
            parts.append(
                f'<rect x="{cursor:.2f}" y="{bar_y}" width="{width:.2f}" '
                f'height="7" fill="{colors[index % len(colors)]}"/>'
            )
            cursor += width
        for index, (language, amount) in enumerate(ranked):
            col = index % 2
            row = index // 2
            x = 24 + col * 230
            y = 94 + row * 27
            percent = amount / total * 100
            color = colors[index % len(colors)]
            parts.append(f'<circle cx="{x}" cy="{y - 4}" r="4" fill="{color}"/>')
            parts.append(svg_text(x + 12, y, language, 11, WHITE, 600))
            parts.append(svg_text(x + 210, y, f"{percent:.1f}%", 10, MUTED, 500, "end"))
    parts.append(svg_text(473, 164, "By repository language bytes · Top 6", 8, MUTED, 400, "end"))
    parts.append("</svg>")
    Path("top-languages.svg").write_text("\n".join(parts), encoding="utf-8")


if __name__ == "__main__":
    profile = get_profile_data()
    write_stats(profile)
    write_languages(profile["languages"])
