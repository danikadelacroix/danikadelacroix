#!/usr/bin/env python3
"""Fill the marker blocks in README.md and AGENTS.md from src/stats.json."""

import json
import re
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent


def replace_block(text, marker, body):
    pat = re.compile(rf"<!-- {marker} starts -->.*?<!-- {marker} ends -->", re.S)
    new = f"<!-- {marker} starts -->\n{body}\n<!-- {marker} ends -->"
    assert pat.search(text), f"marker {marker} missing"
    return pat.sub(lambda _: new, text)


def main():
    st = json.loads((HERE / "stats.json").read_text())
    recent = [r for r in st["recent"] if r["description"]][:6]
    lines = ["### Recently pushed", ""]
    for r in recent:
        lines.append(f"- [{r['name']}]({r['url']}) · {r['pushed_at']}  \n  {r['description']}")
    readme = ROOT / "README.md"
    readme.write_text(replace_block(readme.read_text(), "recent", "\n".join(lines)))

    stats = [
        f"- Public repositories: {st['repos']}",
        f"- Stars received: {st['stars']}",
        f"- Commits (all time, public): {st['commits_total']:,}",
        f"- Contributions in the last 365 days: {st['contributions_last_year']:,}",
        "- Languages by bytes: " + ", ".join(f"{l['name']} {l['pct']:.0f}%" for l in st["languages"][:5]),
        f"- Last refreshed: {st['fetched_at']}",
    ]
    agents = ROOT / "AGENTS.md"
    agents.write_text(replace_block(agents.read_text(), "stats", "\n".join(stats)))
    print("README.md and AGENTS.md updated")


if __name__ == "__main__":
    main()
