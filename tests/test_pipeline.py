"""Offline tests: extraction, language detection, packing and FTS search."""

from __future__ import annotations

import pathlib
import sqlite3

from nijatva_index import extract, pack, seeds

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def test_extract_english_page():
    html = (FIXTURES / "gov.html").read_text(encoding="utf-8")
    page = extract.extract("https://pmkisan.gov.in/status", html)
    assert "PM Kisan" in page.title
    assert "six thousand rupees" in page.text
    assert "color:red" not in page.text          # style stripped
    assert "var a=1" not in page.text            # script stripped
    assert "Copyright Government" not in page.text  # footer stripped
    assert page.lang == "en"


def test_extract_hindi_page():
    html = (FIXTURES / "hindi.html").read_text(encoding="utf-8")
    page = extract.extract("https://pmkisan.gov.in/hi", html)
    assert page.lang == "hi"
    assert "किसान" in page.text


def test_pack_builds_and_searches(tmp_path):
    docs = [
        {
            "url": "https://pmkisan.gov.in/status",
            "domain": "pmkisan.gov.in",
            "title": "PM Kisan beneficiary status",
            "text": "The PM Kisan scheme pays six thousand rupees a year to farmer families. " * 6,
            "lang": "en",
        },
        {
            "url": "https://iitb.ac.in/admissions",
            "domain": "iitb.ac.in",
            "title": "IIT Bombay admissions",
            "text": "Admission to undergraduate programmes is through JEE Advanced. " * 6,
            "lang": "en",
        },
    ]
    manifest = pack.build(docs, tmp_path, version="test")
    assert manifest["pages"] == 2
    assert manifest["domains"] == 2
    assert manifest["pack_bytes"] > 0

    db = sqlite3.connect(tmp_path / "nijatva-index-test.sqlite")
    rows = db.execute(
        "SELECT p.url FROM pages_fts f JOIN pages p ON p.rowid = f.rowid "
        "WHERE pages_fts MATCH 'kisan' ORDER BY rank"
    ).fetchall()
    assert rows and rows[0][0].endswith("/status")
    db.close()


def test_seed_list_loads():
    seed_list = seeds.load(pathlib.Path(__file__).parents[1] / "seeds" / "india.yaml")
    assert len(seed_list.seeds) > 50
    assert any(s.host == "india.gov.in" for s in seed_list.seeds)
    assert "facebook.com" in seed_list.blocked


def test_seed_with_path_uses_host_for_robots_and_links():
    """A seed like github.com/zerodha must keep its path but robots on the host."""
    from nijatva_index.crawl import _same_host_links

    links = [
        "/zerodha/kite",
        "https://github.com/frappe/erpnext",   # different org on same host
        "https://example.com/x",
        "#anchor",
    ]
    out = _same_host_links(links, "https://github.com/zerodha", "github.com", 10)
    assert "https://github.com/zerodha/kite" in out
    assert all(u.startswith("https://github.com/") for u in out)
    assert not any("example.com" in u for u in out)
