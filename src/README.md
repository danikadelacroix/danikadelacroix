# src

Source for the profile card and the generated lists in the root README.

| File | Does |
|------|------|
| `fetch_stats.py` | Pulls public GitHub stats via `gh api graphql` into `stats.json` |
| `generate_svg.py` | Draws `assets/card-{dark,light}.svg` |
| `build_readme.py` | Fills the `<!-- recent -->` block in README.md and `<!-- stats -->` in AGENTS.md |
| `art/logo.txt` | The ASCII art on the left of the card |

Build locally (needs Python 3.11+ and an authenticated `gh`):

```bash
python3 src/fetch_stats.py && python3 src/generate_svg.py && python3 src/build_readme.py
```

The Action in `.github/workflows/update-readme.yml` runs the same three steps nightly and commits only when something changed. If a run fails it opens an issue.
