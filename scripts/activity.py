"""Refresh the activity block in README.md from public GitHub data."""
import datetime as dt
import json
import os
import re
import urllib.request

USER = "MDPN23"
QUERY = """query($u:String!,$f:DateTime!){user(login:$u){contributionsCollection(from:$f){
 contributionCalendar{weeks{contributionDays{contributionCount}}}
 commitContributionsByRepository(maxRepositories:10){
  repository{nameWithOwner url isPrivate} contributions{totalCount}}}}}"""


def fetch():
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(weeks=12)).isoformat()
    body = json.dumps({"query": QUERY, "variables": {"u": USER, "f": since}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", body,
        {"Authorization": f"Bearer {os.environ['GH_TOKEN']}"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)["data"]["user"]["contributionsCollection"]


def render(data):
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"])
             for w in data["contributionCalendar"]["weeks"]][-12:]
    labels = ", ".join(f"W{i + 1}" for i in range(len(weeks)))
    repos = "\n".join(
        f"- [{r['repository']['nameWithOwner']}]({r['repository']['url']}): "
        f"{r['contributions']['totalCount']} commits"
        for r in data["commitContributionsByRepository"]
        if not r["repository"]["isPrivate"])
    return "\n".join([
        "<!-- ACT:START -->",
        "```mermaid",
        "xychart-beta",
        '  title "Contributions per week, last 12 weeks"',
        f"  x-axis [{labels}]",
        '  y-axis "Contributions"',
        f"  bar {weeks}",
        "```",
        "",
        "**Where the commits went**",
        "",
        repos,
        "<!-- ACT:END -->"])


if __name__ == "__main__":
    block = render(fetch())
    with open("README.md", encoding="utf-8") as f:
        text = f.read()
    text, found = re.subn(r"<!-- ACT:START -->.*?<!-- ACT:END -->",
                          lambda _: block, text, flags=re.S)
    if not found:
        raise SystemExit("ACT markers missing in README.md")
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(text)
