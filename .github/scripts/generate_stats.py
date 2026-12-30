import json
import os
import urllib.request
from xml.sax.saxutils import escape

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "ruyan-lyu")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = "dist"

LANG_COLORS = {
    "Rust": "#dea584",
    "QML": "#44a51c",
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Kotlin": "#a97bff",
    "C#": "#178600",
    "Python": "#3572a5",
    "C++": "#f34b7d",
    "C": "#555555",
    "Go": "#00add8",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "Shell": "#89e051",
    "Vue": "#41b883",
    "Nix": "#7e7eff",
    "Lua": "#000080",
}

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


def fetch_graphql(login: str, token: str) -> dict:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "ruyan-lyu-profile-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def build_stats_svg(user: dict) -> str:
    repos = user["repositories"]
    total_stars = sum(r["stargazerCount"] for r in repos["nodes"])
    total_repos = repos["totalCount"]
    total_prs = user["pullRequests"]["totalCount"]
    total_issues = user["issues"]["totalCount"]
    total_contribs = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    rows = [
        ("Total Contributions (1Y)", str(total_contribs), "#7dd3fc"),
        ("Total Stars Earned", str(total_stars), "#c4b5fd"),
        ("Public Repositories", str(total_repos), "#7dd3fc"),
        ("Pull Requests", str(total_prs), "#a78bfa"),
        ("Issues Opened", str(total_issues), "#c4b5fd"),
    ]

    row_svg = []
    y = 66
    for label, val, dot_color in rows:
        row_svg.append(
            f'<g transform="translate(24, {y})">'
            f'<circle cx="5" cy="-4" r="3.5" fill="{dot_color}" />'
            f'<text x="18" y="0" fill="#cbd5e1" font-size="13" font-family="Segoe UI, Ubuntu, -apple-system, sans-serif">{escape(label)}</text>'
            f'<text x="392" y="0" text-anchor="end" fill="#f8fafc" font-size="13.5" font-weight="600" font-family="Segoe UI, Ubuntu, -apple-system, sans-serif">{escape(val)}</text>'
            f'</g>'
        )
        y += 26

    return f"""<svg width="440" height="190" viewBox="0 0 440 190" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="0.5" y="0.5" width="439" height="189" rx="10" fill="#0d1117" stroke="#21262d" />
  <text x="24" y="34" fill="#c4b5fd" font-size="16" font-weight="600" font-family="Segoe UI, Ubuntu, -apple-system, sans-serif">GitHub Stats</text>
  <line x1="24" y1="45" x2="416" y2="45" stroke="#1f2937" stroke-width="1" />
  {''.join(row_svg)}
</svg>
"""


def build_langs_svg(user: dict) -> str:
    totals = {}
    colors = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            size = edge["size"]
            totals[name] = totals.get(name, 0) + size
            if edge["node"].get("color"):
                colors[name] = edge["node"]["color"]

    sorted_langs = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:6]
    grand_total = sum(v for _, v in sorted_langs) or 1

    bar_width = 392.0
    bar_rects = []
    cur_x = 0.0
    for name, size in sorted_langs:
        w = (size / grand_total) * bar_width
        color = colors.get(name) or LANG_COLORS.get(name, "#a78bfa")
        bar_rects.append(f'<rect x="{cur_x:.2f}" y="0" width="{max(w, 1.5):.2f}" height="10" fill="{color}" />')
        cur_x += w

    legend_items = []
    for idx, (name, size) in enumerate(sorted_langs):
        pct = (size / grand_total) * 100.0
        col = idx % 2
        row = idx // 2
        x = 24 + col * 202
        y = 104 + row * 28
        color = colors.get(name) or LANG_COLORS.get(name, "#a78bfa")
        legend_items.append(
            f'<g transform="translate({x}, {y})">'
            f'<circle cx="5" cy="-4" r="4.5" fill="{color}" />'
            f'<text x="16" y="0" fill="#cbd5e1" font-size="13" font-family="Segoe UI, Ubuntu, -apple-system, sans-serif">{escape(name)}</text>'
            f'<text x="184" y="0" text-anchor="end" fill="#94a3b8" font-size="12.5" font-family="Segoe UI, Ubuntu, -apple-system, sans-serif">{pct:.1f}%</text>'
            f'</g>'
        )

    if not sorted_langs:
        legend_items.append(
            '<text x="24" y="108" fill="#94a3b8" font-size="13" font-family="Segoe UI, Ubuntu, sans-serif">No public language data yet</text>'
        )

    return f"""<svg width="440" height="190" viewBox="0 0 440 190" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="bar-clip">
      <rect x="0" y="0" width="392" height="10" rx="5" />
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="439" height="189" rx="10" fill="#0d1117" stroke="#21262d" />
  <text x="24" y="34" fill="#c4b5fd" font-size="16" font-weight="600" font-family="Segoe UI, Ubuntu, -apple-system, sans-serif">Most Used Languages</text>
  <line x1="24" y1="45" x2="416" y2="45" stroke="#1f2937" stroke-width="1" />
  <g transform="translate(24, 62)" clip-path="url(#bar-clip)">
    <rect x="0" y="0" width="392" height="10" fill="#161b22" />
    {''.join(bar_rects)}
  </g>
  {''.join(legend_items)}
</svg>
"""


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    user = fetch_graphql(OWNER, TOKEN)
    with open(os.path.join(OUT_DIR, "github-stats.svg"), "w", encoding="utf-8") as f:
        f.write(build_stats_svg(user))
    with open(os.path.join(OUT_DIR, "top-langs.svg"), "w", encoding="utf-8") as f:
        f.write(build_langs_svg(user))
    print("Generated dist/github-stats.svg and dist/top-langs.svg successfully.")


if __name__ == "__main__":
    main()
