"""HTML → title, readable text, language. No external dependencies."""

from __future__ import annotations

import re
from dataclasses import dataclass
from html.parser import HTMLParser

SKIP_TAGS = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg"}
BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "h4", "td", "blockquote", "pre"}
DROP_LINE = re.compile(r"^(home|menu|skip to|sign in|log in|subscribe|cookie|share|advertisement)\b", re.I)


@dataclass
class Page:
    url: str
    title: str
    text: str
    lang: str
    links: list[str]


class _Extractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.h1 = ""
        self.chunks: list[str] = []
        self.links: list[str] = []
        self.lang = ""
        self._skip_depth = 0
        self._in_title = False
        self._in_h1 = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in SKIP_TAGS:
            self._skip_depth += 1
            return
        if tag == "html":
            for key, value in attrs:
                if key.lower() == "lang" and value:
                    self.lang = value.split("-")[0].lower()
        elif tag == "title":
            self._in_title = True
        elif tag == "h1":
            self._in_h1 = True
        elif tag == "a":
            for key, value in attrs:
                if key.lower() == "href" and value:
                    self.links.append(value)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False
        elif tag == "h1":
            self._in_h1 = False
        elif tag in BLOCK_TAGS:
            self.chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        text = data.strip()
        if not text:
            return
        if self._in_title:
            self.title += (" " if self.title else "") + text
            return
        if self._in_h1 and not self.h1:
            self.h1 = text
        self.chunks.append(text + " ")


def extract(url: str, html: str, max_chars: int = 60_000) -> Page:
    parser = _Extractor()
    try:
        parser.feed(html)
        parser.close()
    except Exception:
        pass

    raw = "".join(parser.chunks)
    lines = []
    for line in raw.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if len(line) < 25 or DROP_LINE.match(line):
            continue
        lines.append(line)

    text = "\n".join(lines)[:max_chars]
    title = re.sub(r"\s+", " ", parser.title).strip() or parser.h1 or url
    lang = parser.lang or _guess_lang(text)
    return Page(url=url, title=title[:300], text=text, lang=lang, links=parser.links)


def _guess_lang(text: str) -> str:
    devanagari = sum(1 for ch in text[:4000] if "\u0900" <= ch <= "\u097F")
    sample = max(1, len(text[:4000]))
    return "hi" if devanagari / sample > 0.15 else "en"
