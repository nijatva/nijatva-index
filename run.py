#!/usr/bin/env python3
"""One command: seeds -> crawl -> extract -> SQLite FTS5 pack + manifest."""

from __future__ import annotations

import argparse
import pathlib
import sys

from nijatva_index import crawl, pack, seeds


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a Nijatva Index pack.")
    parser.add_argument("--seeds", default="seeds/india.yaml")
    parser.add_argument("--out", default="build")
    parser.add_argument("--pages-per-host", type=int, default=20)
    parser.add_argument("--max-hosts", type=int, default=None)
    parser.add_argument("--delay", type=float, default=1.0)
    parser.add_argument("--skip-crawl", action="store_true", help="rebuild the pack from existing JSONL")
    parser.add_argument("--version", default=None)
    args = parser.parse_args()

    out_dir = pathlib.Path(args.out)
    jsonl = out_dir / "docs.jsonl"

    if not args.skip_crawl:
        seed_list = seeds.load(args.seeds)
        print(f"seeds: {len(seed_list.seeds)} hosts, {len(seed_list.blocked)} blocked")
        stats = crawl.run(
            seed_list,
            jsonl,
            pages_per_host=args.pages_per_host,
            max_hosts=args.max_hosts,
            delay=args.delay,
        )
        print(f"crawl: {stats}")

    if not jsonl.exists():
        print("no docs.jsonl — nothing to pack", file=sys.stderr)
        return 1

    docs = crawl.read_docs(jsonl)
    manifest = pack.build(docs, out_dir, version=args.version)
    print(f"pack: {manifest['pages']} pages, {manifest['domains']} domains, "
          f"{manifest['pack_bytes'] / 1e6:.1f} MB gzipped")
    print(f"sha256: {manifest['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
