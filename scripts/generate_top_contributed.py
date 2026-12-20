
import html
import json
import os
import urllib.request

USERNAME = "patilpareshh31"
TOKEN = os.environ["GH_TOKEN"]
API = "https://api.github.com/graphql"


def graphql(query, variables):
    payload = json.dumps({
        "query": query,
        "variables": variables
    }).encode()

    request = urllib.request.Request(
        API,
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json"
        }
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)

    if result.get("errors"):
        raise RuntimeError(result["errors"])

    return result["data"]


years_query = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionYears
    }
  }
}
"""

data = graphql(years_query, {"login": USERNAME})
user = data.get("user")

if not user:
    raise RuntimeError("GitHub user not found")

years = user["contributionsCollection"]["contributionYears"]

query = """
query($login: String!, $from: DateTime!, $to: DateTime!, $cursor: String) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      repositoryContributions(first: 100, after: $cursor) {
        pageInfo {
          hasNextPage
          endCursor
        }
        nodes {
          repository {
            nameWithOwner
            url
          }
          contributions {
            totalCount
          }
        }
      }
    }
  }
}
"""

totals = {}

for year in years:
    cursor = None

    while True:
        result = graphql(query, {
            "login": USERNAME,
            "from": f"{year}-01-01T00:00:00Z",
            "to": f"{year}-12-31T23:59:59Z",
            "cursor": cursor
        })

        connection = result["user"]["contributionsCollection"][
            "repositoryContributions"
        ]

        for node in connection["nodes"]:
            repo = node["repository"]["nameWithOwner"]
            totals[repo] = totals.get(repo, 0) + node[
                "contributions"
            ]["totalCount"]

        if not connection["pageInfo"]["hasNextPage"]:
            break

        cursor = connection["pageInfo"]["endCursor"]

top = sorted(
    totals.items(),
    key=lambda item: item[1],
    reverse=True
)[:5]

rows = []

for index, (repo, count) in enumerate(top, start=1):
    safe_repo = html.escape(repo)
    y = 85 + index * 55

    rows.append(
        f'<text x="25" y="{y}" class="name">'
        f'{index}. {safe_repo}</text>'
        f'<text x="650" y="{y}" class="count" '
        f'text-anchor="end">{count}</text>'
    )

if not rows:
    rows.append(
        '<text x="25" y="110" class="name">'
        'No repository contributions found.</text>'
    )

height = 100 + len(rows) * 55

svg = f"""
<svg xmlns="http://www.w3.org/2000/svg"
width="680" height="{height}" viewBox="0 0 680 {height}">
<style>
.title {{font:bold 21px Arial;fill:#c0caf5}}
.name {{font:14px Arial;fill:#c0caf5}}
.count {{font:bold 14px Arial;fill:#9ece6a}}
</style>
<rect width="100%" height="100%" rx="14" fill="#1a1b26"/>
<text x="25" y="40" class="title">
Top Contributed Repositories
</text>
{"".join(rows)}
</svg>
"""

os.makedirs("profile", exist_ok=True)

with open(
    "profile/top-contributed.svg",
    "w",
    encoding="utf-8"
) as file:
    file.write(svg)
