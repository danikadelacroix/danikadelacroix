#!/usr/bin/env python3
"""Pull live public GitHub stats for the profile card into src/stats.json.

Uses the `gh` CLI (authenticated locally, or via GH_TOKEN in the Action).
Only public, owner-affiliated repositories are counted so local and CI runs
agree. Language bytes come from the REST languages endpoint per repo.
"""

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

USER = "anushkarajput-dev"
HERE = Path(__file__).parent


def gh(*args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"gh {' '.join(args[:2])} failed: {out.stderr[:400]}")
    return json.loads(out.stdout)


def gql(query, **variables):
    cmd = ["api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        cmd += ["-F" if isinstance(v, int) else "-f", f"{k}={v}"]
    return gh(*cmd)["data"]


def base():
    q = """
    query($login: String!) {
      user(login: $login) {
        createdAt
        followers { totalCount }
        repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER,
                     isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
          totalCount
          nodes {
            name description url pushedAt stargazerCount isArchived
            primaryLanguage { name }
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name } }
            }
            releases(first: 1, orderBy: {field: CREATED_AT, direction: DESC}) {
              nodes { name tagName url publishedAt }
            }
          }
        }
      }
    }"""
    return gql(q, login=USER)["user"]


def commits_all_time(created_at):
    q = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          totalCommitContributions
          contributionCalendar { totalContributions }
        }
      }
    }"""
    start = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    commits = 0
    year = start
    while year < now:
        end = min(year.replace(year=year.year + 1), now)
        cc = gql(q, login=USER, **{"from": year.isoformat(), "to": end.isoformat()})
        commits += cc["user"]["contributionsCollection"]["totalCommitContributions"]
        year = end
    # rolling-365-day total, the number GitHub shows on the profile graph
    last = gql(q, login=USER, **{"from": (now.replace(year=now.year - 1)).isoformat(),
                                 "to": now.isoformat()})
    yearly = last["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    return commits, yearly


def main():
    u = base()
    repos = [r for r in u["repositories"]["nodes"] if not r["isArchived"] and r["name"] != USER]
    lang_bytes = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            lang_bytes[e["node"]["name"]] = lang_bytes.get(e["node"]["name"], 0) + e["size"]
    total = sum(lang_bytes.values()) or 1
    languages = sorted(
        ({"name": k, "pct": round(100 * v / total, 1)} for k, v in lang_bytes.items()),
        key=lambda x: -x["pct"],
    )
    commits, yearly = commits_all_time(u["createdAt"])
    stats = {
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "created_at": u["createdAt"],
        "followers": u["followers"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "commits_total": commits,
        "contributions_last_year": yearly,
        "languages": languages[:8],
        "recent": [
            {
                "name": r["name"], "url": r["url"], "description": r["description"],
                "pushed_at": r["pushedAt"][:10], "language": (r["primaryLanguage"] or {}).get("name"),
                "release": (r["releases"]["nodes"] or [None])[0],
            }
            for r in repos[:12]
        ],
    }
    (HERE / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps({k: v for k, v in stats.items() if k != "recent"}, indent=2))


if __name__ == "__main__":
    main()
