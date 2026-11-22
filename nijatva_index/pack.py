"""Build the downloadable SQLite FTS5 pack."""

from __future__ import annotations

import gzip
import hashlib
import json
import pathlib
import sqlite3
import time

SCHEMA = """
CREATE TABLE pages (
    url        TEXT PRIMARY KEY,
    domain     TEXT NOT NULL,
    title      TEXT NOT NULL,
    body       TEXT NOT NULL,
    lang       TEXT NOT NULL,
    fetched_at INTEGER NOT NULL,
    quality    REAL NOT NULL DEFAULT 0.5
);
CREATE VIRTUAL TABLE pages_fts USING fts5(
    title, body,
    content='pages',
    content_rowid='rowid',
    tokenize="unicode61 remove_diacritics 2"
);
CREATE TRIGGER pages_ai AFTER INSERT ON pages BEGIN
    INSERT INTO pages_fts(rowid, title, body) VALUES (new.rowid, new.title, new.body);
END;
CREATE TRIGGER pages_ad AFTER DELETE ON pages BEGIN
    INSERT INTO pages_fts(pages_fts, rowid, title, body)
    VALUES ('delete', old.rowid, old.title, old.body);
END;
"""


def build(docs: list[dict], out_dir: pathlib.Path, version: str | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = version or time.strftime("%Y%m%d")
    db_path = out_dir / f"nijatva-index-{stamp}.sqlite"

    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)

    inserted = 0
    domains: set[str] = set()
    for doc in docs:
        body = (doc.get("text") or "").strip()
        if len(body) < 200:
            continue
        domain = doc["domain"]
        domains.add(domain)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO pages (url, domain, title, body, lang, fetched_at, quality) "
                "VALUES (?,?,?,?,?,?,?)",
                (
                    doc["url"],
                    domain,
                    (doc.get("title") or doc["url"])[:300],
                    body[:100_000],
                    doc.get("lang") or "en",
                    int(doc.get("fetched_at") or time.time()),
                    float(doc.get("quality", 0.5)),
                ),
            )
            inserted += 1
        except sqlite3.Error:
            continue

    conn.execute("INSERT INTO pages_fts(pages_fts) VALUES('optimize')")
    conn.commit()
    conn.execute("PRAGMA optimize")
    conn.commit()
    conn.close()

    gz_path = db_path.with_suffix(".sqlite.gz")
    with open(db_path, "rb") as src, gzip.open(gz_path, "wb", compresslevel=9) as dst:
        while chunk := src.read(1 << 20):
            dst.write(chunk)

    digest = hashlib.sha256(gz_path.read_bytes()).hexdigest()
    manifest = {
        "version": stamp,
        "built_at": int(time.time()),
        "pages": inserted,
        "domains": len(domains),
        "db_bytes": db_path.stat().st_size,
        "pack_bytes": gz_path.stat().st_size,
        "sha256": digest,
        "file": gz_path.name,
        "min_app_version": "1.5.0",
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
