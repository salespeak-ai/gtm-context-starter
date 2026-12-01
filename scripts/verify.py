#!/usr/bin/env python3
"""Re-check quoted sentences in the fact files.

Python 3 standard library only. No account, no API key, no telemetry.

For each fact that has a source URL and a quote, fetch the URL once and
report one of:

  still there            the quote is still in the page text, word for word
  gone                   the page loaded and the quote is not in it
  page unreachable       the fetch failed, timed out, or returned an error
  page needs JavaScript  the page loaded, but it has almost no text and asks
                         for JavaScript, so the quote cannot be checked

Writes checks/YYYY-MM-DD.md. Exits 1 when any fact is gone or any page is
unreachable, 0 otherwise. The same files and the same --date produce the
same report.
"""

from __future__ import annotations

import argparse
import html
import re
import ssl
import sys
import urllib.error
import urllib.request
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

USER_AGENT = "gtm-context-starter/verify (local fact check; stdlib; no account)"
TIMEOUT_SECONDS = 20
STATUSES = (
    "still there",
    "gone",
    "page unreachable",
    "page needs JavaScript",
)
NOT_STATED = "not stated on any page read"
CERT_HINT = (
    "SSL certificate check failed. On macOS, open the Python folder and run "
    "Install Certificates.command, or run `pip install certifi`."
)
# Curly quotes, dashes, and the ellipsis character are straightened on both
# the page and the quote, so a straight apostrophe still matches a curly one.
STRAIGHTEN = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201b": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u201f": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u2212": "-",
    "\u2026": "...",
}

BLOCK_TAGS = (
    "address",
    "article",
    "aside",
    "blockquote",
    "br",
    "caption",
    "dd",
    "div",
    "dl",
    "dt",
    "figcaption",
    "figure",
    "footer",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hr",
    "li",
    "main",
    "nav",
    "ol",
    "p",
    "pre",
    "section",
    "table",
    "td",
    "th",
    "tr",
    "ul",
)

SCRIPT_RE = re.compile(r"(?is)<script\b[^>]*>.*?</script>")
STYLE_RE = re.compile(r"(?is)<style\b[^>]*>.*?</style>")
NOSCRIPT_RE = re.compile(r"(?is)<noscript\b[^>]*>.*?</noscript>")
COMMENT_RE = re.compile(r"(?s)<!--.*?-->")
BLOCK_RE = re.compile(
    r"(?i)</?(?:" + "|".join(BLOCK_TAGS) + r")\b[^>]*>"
)
TAG_RE = re.compile(r"(?s)<[^>]+>")
SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([.,;:!?])")
WS_RE = re.compile(r"\s+")
HEADING_RE = re.compile(r"^###\s+(\S+)\s*$")
FIELD_RE = re.compile(r"^-\s+([a-z_]+):\s?(.*)$")


def straighten(text: str) -> str:
    """Map curly quotes, dashes, and the ellipsis character to plain ASCII."""
    for src, dst in STRAIGHTEN.items():
        text = text.replace(src, dst)
    return text


def normalize_page(raw: str) -> str:
    """Turn a fetched body into the text a quote is checked against.

    Script and style are dropped. Tags become spaces. HTML entities are
    decoded. Curly quotes, dashes, and ellipses are straightened. Whitespace
    collapses to single spaces, including the space a tag can leave before
    punctuation, so "Hello <b>world</b>." matches the sentence "Hello world."
    """
    text = raw.replace("\x00", "")
    text = COMMENT_RE.sub(" ", text)
    text = SCRIPT_RE.sub(" ", text)
    text = STYLE_RE.sub(" ", text)
    text = BLOCK_RE.sub(" ", text)
    text = TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = text.replace("\xa0", " ")
    text = straighten(text)
    text = SPACE_BEFORE_PUNCT_RE.sub(r"\1", text)
    text = WS_RE.sub(" ", text).strip()
    return text


def normalize_quote(quote: str) -> str:
    """Apply the same straightening and whitespace rules to a stored quote."""
    text = straighten(html.unescape(quote.replace("\xa0", " ")))
    text = WS_RE.sub(" ", text).strip()
    return text


def looks_like_javascript_shell(raw: str, visible: str) -> bool:
    """True when a successful response has too little text to check a quote.

    A page that already contains the quote is never treated as a shell.
    The caller only uses this after the quote is missing.
    """
    if len(visible) >= 400:
        return False
    lowered = visible.lower()
    raw_lower = raw.lower()
    mentions_js = "javascript" in lowered or "javascript" in raw_lower
    asks_for_js = any(word in lowered for word in ("enable", "required", "need"))
    if mentions_js and asks_for_js:
        return True
    script_tags = len(re.findall(r"(?i)<script\b", raw))
    noscript = bool(NOSCRIPT_RE.search(raw))
    if script_tags >= 1 and len(visible) < 200:
        return True
    if noscript and len(visible) < 200:
        return True
    return False


def parse_fact_file(path: Path, root: Path) -> list[dict]:
    """Read fact blocks. A block starts at a ### id heading."""
    facts = []
    current = None
    try:
        rel = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel = path.as_posix()
    text = path.read_text(encoding="utf-8")
    for line in text.splitlines():
        heading = HEADING_RE.match(line)
        if heading:
            if current:
                facts.append(current)
            current = {
                "id": heading.group(1),
                "file": rel,
                "value": "",
                "source": "",
                "quote": "",
                "checked": "",
            }
            continue
        if current is None:
            continue
        field = FIELD_RE.match(line)
        if field:
            key, value = field.group(1), field.group(2).strip()
            if key == "quote":
                value = unwrap_quote(value)
            if key in ("value", "source", "quote", "checked", "status"):
                current[key] = value
            continue
        if line.strip() == "":
            continue
    if current:
        facts.append(current)
    return facts


def fact_files(root: Path) -> list[Path]:
    facts_dir = root / "facts"
    paths = sorted(facts_dir.glob("*.md")) if facts_dir.is_dir() else []
    conflicts = root / "CONFLICTS.md"
    if conflicts.is_file():
        paths.append(conflicts)
    return paths


def load_facts(root: Path) -> list[dict]:
    facts = []
    for path in fact_files(root):
        facts.extend(parse_fact_file(path, root))
    return facts


def unwrap_quote(value: str) -> str:
    """Fact files wrap the quote in double quotes. The check uses the inside."""
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return value[1:-1]
    return value


def should_check(fact: dict) -> bool:
    if fact.get("value", "").strip() == NOT_STATED:
        return False
    if not fact.get("quote", "").strip():
        return False
    return True


def ssl_context():
    """Use certifi's CA bundle when that package is installed. Otherwise None."""
    try:
        import certifi
    except ImportError:
        return None
    return ssl.create_default_context(cafile=certifi.where())


def is_cert_error(message: str) -> bool:
    lowered = message.lower()
    return (
        "certificate" in lowered
        or "cert_verify" in lowered
        or "sslcert" in lowered
    )


def fetch(url: str, timeout: float = TIMEOUT_SECONDS) -> tuple[str | None, str | None]:
    """Return (body, error). error is set when the page is unreachable."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    context = ssl_context()
    kwargs = {"timeout": timeout}
    if context is not None:
        kwargs["context"] = context
    try:
        with urllib.request.urlopen(request, **kwargs) as response:
            status = getattr(response, "status", 200)
            if status >= 400:
                return None, f"HTTP {status}"
            charset = response.headers.get_content_charset() or "utf-8"
            body = response.read().decode(charset, "replace")
            return body, None
    except urllib.error.HTTPError as exc:
        return None, f"HTTP {exc.code}"
    except urllib.error.URLError as exc:
        return None, str(exc.reason)
    except TimeoutError:
        return None, "timed out"
    except OSError as exc:
        return None, str(exc)


def classify(quote: str, body: str | None, error: str | None) -> str:
    if error is not None or body is None:
        return "page unreachable"
    visible = normalize_page(body)
    if normalize_quote(quote) in visible:
        return "still there"
    if looks_like_javascript_shell(body, visible):
        return "page needs JavaScript"
    return "gone"


def check_facts(facts: list[dict], timeout: float = TIMEOUT_SECONDS) -> list[dict]:
    """Check every quoted fact. Each URL is fetched once, in sorted order."""
    to_check = [fact for fact in facts if should_check(fact)]
    by_url: "OrderedDict[str, list[dict]]" = OrderedDict()
    for fact in sorted(to_check, key=lambda item: (item["source"], item["file"], item["id"])):
        by_url.setdefault(fact["source"], []).append(fact)

    results = []
    for url, group in by_url.items():
        if not url:
            body, error = None, "no source URL"
        else:
            body, error = fetch(url, timeout=timeout)
        for fact in group:
            status = classify(fact["quote"], body, error)
            results.append({**fact, "status": status, "error": error or ""})
    results.sort(key=lambda item: (item["file"], item["id"]))
    return results


def render_report(when: str, results: list[dict]) -> str:
    """One count line, then a line for every fact that is not still there.

    The date is the filename, checks/YYYY-MM-DD.md. Facts with no quote are
    not included. `when` is unused on purpose: the report body does not
    depend on anything but the pages and the fact files.
    """
    del when
    counts = {status: 0 for status in STATUSES}
    for result in results:
        counts[result["status"]] += 1
    checked = (
        counts["still there"] + counts["gone"] + counts["page needs JavaScript"]
    )
    line = (
        f"{len(results)} facts"
        f"  ·  {checked} checked"
        f"  ·  {counts['still there']} still there"
        f"  ·  {counts['gone']} gone"
        f"  ·  {counts['page unreachable']} page unreachable"
        f"  ·  {counts['page needs JavaScript']} page needs JavaScript"
    )
    lines = [line, ""]
    for status in ("gone", "page unreachable", "page needs JavaScript"):
        for item in results:
            if item["status"] != status:
                continue
            lines.append(f"{status}  {item['id']}  {item['source'] or '(none)'}")
    lines.append("")
    return "\n".join(lines)


def default_root() -> Path:
    return Path(__file__).resolve().parent.parent


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Re-check quoted sentences in the fact files.")
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root. Defaults to the parent of scripts/.",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Date for the report filename, YYYY-MM-DD. Defaults to today in UTC.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=TIMEOUT_SECONDS,
        help="Seconds to wait for each page.",
    )
    return parser.parse_args(argv)


def resolve_date(value: str | None) -> str:
    if value is None:
        return datetime.now(timezone.utc).date().isoformat()
    try:
        return datetime.strptime(value, "%Y-%m-%d").date().isoformat()
    except ValueError as exc:
        raise SystemExit(f"error: --date must be YYYY-MM-DD ({exc})") from exc


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    root = (args.root or default_root()).resolve()
    when = resolve_date(args.date)
    facts = load_facts(root)
    results = check_facts(facts, timeout=args.timeout)
    report = render_report(when, results)
    checks_dir = root / "checks"
    checks_dir.mkdir(parents=True, exist_ok=True)
    out_path = checks_dir / f"{when}.md"
    out_path.write_text(report, encoding="utf-8")
    counts = {status: 0 for status in STATUSES}
    for result in results:
        counts[result["status"]] += 1
    print(report, end="")
    if any(is_cert_error(item.get("error", "")) for item in results):
        print(CERT_HINT)
    print(f"wrote {out_path}")
    if counts["gone"] or counts["page unreachable"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
