"""Generate stats.svg from the GitHub GraphQL API (no external card service)."""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

USER = os.environ.get("GH_USER", "P4NKK-TRYHARD")
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    name
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100, after: $after) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { stargazerCount }
    }
  }
}
"""


def gql(variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def main():
    stars, after = 0, None
    while True:
        u = gql({"login": USER, "after": after})
        repos = u["repositories"]
        stars += sum(n["stargazerCount"] for n in repos["nodes"])
        if not repos["pageInfo"]["hasNextPage"]:
            break
        after = repos["pageInfo"]["endCursor"]

    cc = u["contributionsCollection"]
    year = datetime.now(timezone.utc).year
    rows = [
        ("★", "Total stars", stars),
        ("⎇", f"Commits ({year})", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
        ("⇄", "Pull requests", u["pullRequests"]["totalCount"]),
        ("!", "Issues", u["issues"]["totalCount"]),
        ("◈", "Contributed to (last year)", u["repositoriesContributedTo"]["totalCount"]),
    ]

    lines = []
    for i, (icon, label, value) in enumerate(rows):
        y = 62 + i * 21
        lines.append(
            f'<text x="25" y="{y}" class="icon">{icon}</text>'
            f'<text x="45" y="{y}" class="label">{label}:</text>'
            f'<text x="240" y="{y}" class="value">{value}</text>'
        )

    name = (u["name"] or USER).replace("&", "&amp;").replace("<", "&lt;")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="330" height="165" viewBox="0 0 330 165">
<style>
  .title {{ font: 600 16px 'Segoe UI', Ubuntu, sans-serif; fill: #c4b5fd; }}
  .label {{ font: 600 13px 'Segoe UI', Ubuntu, sans-serif; fill: #ddd6fe; }}
  .value {{ font: 700 13px 'Segoe UI', Ubuntu, sans-serif; fill: #f5f3ff; }}
  .icon  {{ font: 700 13px 'Segoe UI', Ubuntu, sans-serif; fill: #e879f9; }}
</style>
<rect width="330" height="165" rx="6" fill="#0c0a14"/>
<text x="25" y="32" class="title">{name}'s GitHub Stats</text>
{''.join(lines)}
</svg>
"""
    with open("stats.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print("stats.svg written:", rows)


if __name__ == "__main__":
    main()
