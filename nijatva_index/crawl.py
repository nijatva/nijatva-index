"""Crawl the seed list into a JSONL of extracted documents."""

from __future__ import annotations

import json
import pathlib
import time
import urllib.parse

from .extract import extract
from .fetch import Fetcher
from .seeds import SeedList


def _same_host_links(page_links: list[str], base_url: str, host: str, limit: int) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for href in page_links:
        absolute = urllib.parse.urljoin(base_url, href)
        parts = urllib.parse.urlsplit(absolute)
        if parts.scheme not in ("http", "https"):
            continue
        if parts.netloc.lower() != host:
            continue
        # A link on a page can carry a raw space, and urlunsplit puts it straight back into
        # the URL. http.client then refuses to send it: "URL can't contain control characters".
        # One such link is enough to kill a whole crawl, which is what happened on
        # ".../Advertisement for the post of Director, IIT Delhi.pdf".
        safe_path = urllib.parse.quote(parts.path, safe="/%:@&=+$,;~()*'")
        clean = urllib.parse.urlunsplit((parts.scheme, parts.netloc, safe_path, "", ""))
        if clean in seen:
            continue
        seen.add(clean)
        out.append(clean)
        if len(out) >= limit:
            break
    return out


def run(
    seed_list: SeedList,
    out_path: pathlib.Path,
    pages_per_host: int = 20,
    max_hosts: int | None = None,
    delay: float = 1.0,
    log=print,
) -> dict:
    fetcher = Fetcher(delay=delay)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    blocked = tuple(seed_list.blocked)

    stats = {"hosts": 0, "pages": 0, "skipped": 0, "failed": 0}
    seeds = seed_list.by_priority()
    if max_hosts:
        seeds = seeds[:max_hosts]

    with open(out_path, "w", encoding="utf-8") as sink:
        for seed in seeds:
            raw = seed.host.lower().strip("/")
            netloc, _, prefix = raw.partition("/")
            if any(netloc.endswith(b) for b in blocked):
                stats["skipped"] += 1
                continue
            # Seeds may point at a section of a site (github.com/zerodha), so the
            # start URL keeps the path while robots and link checks use the host.
            start = f"https://{netloc}/"
            if prefix:
                start = f"https://{netloc}/{prefix}/"
            if not fetcher.allowed(start):
                log(f"robots: skip {raw}")
                stats["skipped"] += 1
                continue

            fetched = 0
            queue = [start]
            visited: set[str] = set()
            while queue and fetched < pages_per_host:
                url = queue.pop(0)
                if url in visited:
                    continue
                visited.add(url)
                result = fetcher.get(url)
                if result is None:
                    stats["failed"] += 1
                    continue
                _, html = result
                page = extract(url, html)
                if len(page.text) < 200:
                    stats["skipped"] += 1
                    continue
                record = {
                    "url": page.url,
                    "domain": urllib.parse.urlsplit(page.url).netloc.lower(),
                    "title": page.title,
                    "text": page.text,
                    "lang": page.lang,
                    "fetched_at": int(time.time()),
                    "category": seed.category,
                    "quality": 0.6 if seed.priority == 1 else 0.5,
                }
                sink.write(json.dumps(record, ensure_ascii=False) + "\n")
                fetched += 1
                stats["pages"] += 1
                queue.extend(_same_host_links(page.links, page.url, netloc, 4))

            stats["hosts"] += 1
            log(f"{raw}: {fetched} pages")

    return stats


def read_docs(path: pathlib.Path) -> list[dict]:
    docs = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                docs.append(json.loads(line))
    return docs
