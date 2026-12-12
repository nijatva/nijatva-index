# Nijatva Index

An India-first web index you can build for **₹0**.

There is no server, no database bill and no API key. A GitHub Action crawls a
reviewed seed list of Indian sites once a day, extracts the readable text, packs
it into one SQLite FTS5 file, and publishes that file as a release asset. The
Nijatva Search app downloads the pack and searches it **on the device**.

```
seeds/india.yaml → crawl → extract → docs.jsonl → pack → nijatva-index-YYYYMMDD.sqlite.gz
                                                                        │
                                                        GitHub Release asset
                                                                        │
                                                        Nijatva Search (offline)
```

## Why this shape

| Requirement | How it is met | Cost |
|---|---|---|
| Crawl Indian sites daily | GitHub Actions scheduled workflow (public repo = free minutes) | ₹0 |
| Store the index | One compressed SQLite file, a few tens of MB | ₹0 |
| Serve queries | The phone searches its own copy with FTS5 + BM25 | ₹0 |
| Works offline | The pack lives on the device | ₹0 |
| Scale to more pages | Bigger pack, not a bigger server | ₹0 |

The trade-off is honest: the pack is a snapshot, not live. Freshness is
"yesterday's crawl", which is fine for government pages, documentation and
reference, and wrong for breaking news — the app keeps its live engines for that.

## Run it locally

```bash
pip install -r requirements.txt
python -m pytest -q                 # 4 offline tests, no network
python run.py --max-hosts 5         # small crawl
python run.py --skip-crawl          # rebuild the pack from existing JSONL
```

Output in `build/`:

- `docs.jsonl` — one extracted document per line
- `nijatva-index-<date>.sqlite` — FTS5 database
- `nijatva-index-<date>.sqlite.gz` — what ships
- `manifest.json` — pages, domains, size, sha256, `min_app_version`

## Crawl policy

- `robots.txt` fetched once per host, obeyed including `crawl-delay`
- 1 request/second/host by default
- `User-Agent: NijatvaBot/1.0 (+https://nijatva.dev/bot)`
- Same-host links only, 20 pages per host
- No logins, no CAPTCHAs, no paywalls, no JavaScript rendering
- `blocked:` list in the seed file is never crawled

## Seed list

`seeds/india.yaml` — 119 hosts across government, education, news, technology,
reference and Indian open source. Every host is there because a human said why.
Changes go through a pull request.

## Pack format

```sql
CREATE TABLE pages (url TEXT PRIMARY KEY, domain TEXT, title TEXT, body TEXT,
                    lang TEXT, fetched_at INTEGER, quality REAL);
CREATE VIRTUAL TABLE pages_fts USING fts5(title, body, content='pages',
                    content_rowid='rowid',
                    tokenize="unicode61 remove_diacritics 2");
```

`unicode61` handles Devanagari; `remove_diacritics` keeps Latin accents
predictable. Ranking uses FTS5's built-in BM25 (`ORDER BY rank`).

## Roadmap

- [ ] App-side pack importer (download, verify sha256, query alongside the personal index)
- [ ] Hindi transliteration matching (kisan ≈ किसान)
- [ ] Selective JS rendering for domains whose HTML is empty
- [ ] Weekly packs for large categories, daily for news

## Licence

Nijatva is free software: you can redistribute it and/or modify it under the terms of the
GNU General Public License as published by the Free Software Foundation, either version 3 of
the License, or (at your option) any later version.

It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even
the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
[LICENSE](LICENSE) file for the full text.
