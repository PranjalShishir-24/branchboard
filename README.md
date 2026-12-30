# BranchBoard

GitHub Pages deployment: [BranchBoard](https://pranjalshishir-24.github.io/branchboard/).

The existing Pages workflow builds on pushes to `main`, runs at minute 23 of each hour, and supports manual runs. Company careers data comes from the employer job-board feeds in `build.py`. The **Other websites** tab is a separate curated index. Its cards are compact factual metadata linking to individual original listings, not full descriptions or live mirror feeds. The site offers external searches for all eight websites even when a source has no public listings indexed.

## Curated data

`openings.json` contains public, individually verified openings. For each row provide the original detail URL, source, title, company, location, true/false internship, stable first-added timestamp (`found`, ISO 8601), and `expires` (source closing time or a conservative seven-day recheck/removal cutoff, whichever is earlier). Optionally include `posted` only for an explicitly reported publication date, and short `discipline` keywords to improve branch matching if the title is generic. Remove confirmed closed posts and do not reset `found` on rechecks. Do not add search results pages, private alerts, scraped descriptions, inferred posting dates, or listings that require bypassing access controls. First-added and source posting dates are intentionally separate. A zero count does not mean a platform has no openings.

Run `python3 build.py` to build, and serve `site/` to preview, e.g. `python3 -m http.server --directory site`.
