"""Polite HTTP fetching: robots.txt first, one request at a time per host."""

from __future__ import annotations

import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

USER_AGENT = "NijatvaBot/1.0 (+https://nijatva.dev/bot)"
TIMEOUT = 15
MAX_BYTES = 3_000_000


class Fetcher:
    def __init__(self, delay: float = 1.0, timeout: int = TIMEOUT):
        self.delay = delay
        self.timeout = timeout
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self._last_hit: dict[str, float] = {}

    def allowed(self, url: str) -> bool:
        host = urllib.parse.urlsplit(url).netloc.lower()
        if host not in self._robots:
            parser = urllib.robotparser.RobotFileParser()
            robots_url = f"https://{host}/robots.txt"
            try:
                req = urllib.request.Request(robots_url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = resp.read(200_000).decode("utf-8", "replace")
                parser.parse(body.splitlines())
                self._robots[host] = parser
            except Exception:
                # No robots.txt (or unreachable): treat as allowed, but stay slow.
                self._robots[host] = None
        parser = self._robots[host]
        if parser is None:
            return True
        return parser.can_fetch(USER_AGENT, url)

    def get(self, url: str) -> tuple[str, str] | None:
        """Returns (content_type, text) or None."""
        # A link on a page can carry a raw space. urljoin and urlunsplit both put it straight
        # back, and http.client then refuses to send the request:
        #   InvalidURL: URL can't contain control characters
        # One such link killed the whole crawl. Encoding here rather than at the link site,
        # because this is the one place every request passes through.
        _parts = urllib.parse.urlsplit(url)
        if " " in url:
            url = urllib.parse.urlunsplit((
                _parts.scheme, _parts.netloc,
                urllib.parse.quote(_parts.path, safe="/%:@&=+$,;~()*'"),
                urllib.parse.quote(_parts.query, safe="/%:@&=+$,;~()*'?="),
                "",
            ))
        host = urllib.parse.urlsplit(url).netloc.lower()
        wait = self.delay - (time.time() - self._last_hit.get(host, 0.0))
        if wait > 0:
            time.sleep(wait)
        self._last_hit[host] = time.time()

        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                ctype = resp.headers.get("Content-Type", "")
                raw = resp.read(MAX_BYTES)
                if "html" not in ctype.lower():
                    return None
                charset = resp.headers.get_content_charset() or "utf-8"
                return ctype, raw.decode(charset, "replace")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
            return None
