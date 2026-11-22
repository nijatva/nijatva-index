# How to put this on GitHub

This folder **is** the repository. Create an empty repo named `nijatva-index`
(**public** — free Actions minutes; private repos are capped), then upload the
contents of this folder, not the zip.

## Upload from a computer

```bash
cd nijatva-index
git init -b main
git add .
git commit -m "Nijatva Index 0.1.1"
git remote add origin https://github.com/<your-user>/nijatva-index.git
git push -u origin main
```

## Upload from a phone / browser

1. Extract the zip so you see `nijatva_index/`, `seeds/`, `tests/`, `run.py`.
2. Repo → **Add file → Upload files** → drop everything inside the folder.
3. `.github/workflows/index.yml` must be included, or nothing runs.
4. **Actions** tab → *Build index pack* → **Run workflow** with `max_hosts = 10`
   for the first test run.
5. When it passes, run again with `max_hosts` empty for the full crawl.
6. The release contains `manifest.json` + `nijatva-index-<date>.sqlite.gz`.
   Copy the manifest link and paste it into the app:
   **Settings → Nijatva Index → Install an index pack**.

## What must be in the repo

| Path | Why |
|---|---|
| `nijatva_index/` | fetcher, extractor, pack builder, crawler |
| `seeds/india.yaml` | 119 Indian hosts, the whole point |
| `tests/` | 5 offline tests, run before every crawl |
| `run.py` | one command: seeds → crawl → pack |
| `requirements.txt` | PyYAML only |
| `.github/workflows/index.yml` | nightly crawl + release |
| `README.md`, `.gitignore` | Housekeeping |

## What must NOT be uploaded

- `build/` — generated each run
- `__pycache__/`, `.pytest_cache/` — local junk
