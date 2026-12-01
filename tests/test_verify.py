"""Local checks for scripts/verify.py. No network except 127.0.0.1."""

from __future__ import annotations

import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import verify  # noqa: E402


STILL = "The starter plan is free forever."
GONE_PAGE = (
    "This page has a long explanation of the product, the team, the office, "
    "and the support hours. It names no plan prices and it does not repeat "
    "the sentence the fact file quoted. The paragraph is long enough that "
    "the checker treats the page as real text rather than a script shell."
)
JS_PAGE = """<!DOCTYPE html>
<html>
<head><title>App</title></head>
<body>
<script src="/app.js"></script>
<noscript>You need to enable JavaScript to run this app.</noscript>
</body>
</html>
"""
BOLD_PAGE = "<p>Price is <b>$2,000</b> per month.</p>"
ENTITY_PAGE = "<p>Research &amp; development stays in house.</p>"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        routes = {
            "/still": ("200", "text/html", f"<html><body><p>{STILL}</p></body></html>"),
            "/gone": ("200", "text/html", f"<html><body><p>{GONE_PAGE}</p></body></html>"),
            "/js": ("200", "text/html", JS_PAGE),
            "/bold": ("200", "text/html", BOLD_PAGE),
            "/entity": ("200", "text/html", ENTITY_PAGE),
            "/missing": ("404", "text/plain", "missing"),
        }
        status, ctype, body = routes.get(self.path, ("404", "text/plain", "missing"))
        payload = body.encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        return


class Server:
    def __init__(self):
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base(self) -> str:
        host, port = self.httpd.server_address
        return f"http://{host}:{port}"

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def write_facts(root: Path, blocks: str) -> None:
    facts = root / "facts"
    facts.mkdir(parents=True, exist_ok=True)
    (facts / "company.md").write_text(blocks, encoding="utf-8")


class VerifyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = Server()

    @classmethod
    def tearDownClass(cls):
        cls.server.close()

    def setUp(self):
        self.tmp = Path(self.id().replace(".", "_"))
        # isolate under the system temp via TemporaryDirectory-like path in test
        import tempfile

        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        (self.root / "facts").mkdir()

    def tearDown(self):
        self._td.cleanup()

    def _run(self, *extra: str) -> subprocess.CompletedProcess:
        cmd = [
            sys.executable,
            str(ROOT / "scripts" / "verify.py"),
            "--root",
            str(self.root),
            "--date",
            "2026-11-17",
            "--timeout",
            "5",
            *extra,
        ]
        return subprocess.run(cmd, capture_output=True, text=True)

    def test_each_status_and_exit_code(self):
        base = self.server.base
        write_facts(
            self.root,
            "\n".join(
                [
                    "### still.one",
                    "- value: free forever",
                    f"- source: {base}/still",
                    f'- quote: "{STILL}"',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                    "### gone.one",
                    "- value: a sentence that is not on the page",
                    f"- source: {base}/gone",
                    '- quote: "The starter plan is free forever."',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                    "### js.one",
                    "- value: hidden behind a script",
                    f"- source: {base}/js",
                    '- quote: "The starter plan is free forever."',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                    "### down.one",
                    "- value: nobody home",
                    "- source: http://127.0.0.1:1/",
                    '- quote: "The starter plan is free forever."',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                    "### skip.one",
                    "- value: not stated on any page read",
                    "- source:",
                    "- quote:",
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                ]
            ),
        )
        result = self._run()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = (self.root / "checks" / "2026-11-17.md").read_text(encoding="utf-8")
        self.assertIn(
            "4 facts  ·  3 checked  ·  1 still there  ·  1 gone  ·  1 page unreachable  ·  1 page needs JavaScript",
            report,
        )
        self.assertIn("gone  gone.one", report)
        self.assertIn("page needs JavaScript  js.one", report)
        self.assertIn("page unreachable  down.one", report)
        self.assertNotIn("still.one", report)
        self.assertNotIn("skip.one", report)

        again = self._run()
        self.assertEqual(again.returncode, 1)
        second = (self.root / "checks" / "2026-11-17.md").read_text(encoding="utf-8")
        self.assertEqual(report, second)

    def test_unreachable_exits_nonzero(self):
        base = self.server.base
        write_facts(
            self.root,
            "\n".join(
                [
                    "### still.one",
                    "- value: free forever",
                    f"- source: {base}/still",
                    f'- quote: "{STILL}"',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                    "### down.one",
                    "- value: nobody home",
                    "- source: http://127.0.0.1:1/",
                    '- quote: "The starter plan is free forever."',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                ]
            ),
        )
        result = self._run()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = (self.root / "checks" / "2026-11-17.md").read_text(encoding="utf-8")
        self.assertIn(
            "2 facts  ·  1 checked  ·  1 still there  ·  0 gone  ·  1 page unreachable  ·  0 page needs JavaScript",
            report,
        )

    def test_exit_zero_only_when_every_quote_was_checked(self):
        base = self.server.base
        write_facts(
            self.root,
            "\n".join(
                [
                    "### still.one",
                    "- value: free forever",
                    f"- source: {base}/still",
                    f'- quote: "{STILL}"',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                ]
            ),
        )
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = (self.root / "checks" / "2026-11-17.md").read_text(encoding="utf-8")
        self.assertIn(
            "1 facts  ·  1 checked  ·  1 still there  ·  0 gone  ·  0 page unreachable  ·  0 page needs JavaScript",
            report,
        )

    def test_html_tags_entities_and_http_error(self):
        base = self.server.base
        bold = verify.normalize_page(BOLD_PAGE)
        entity = verify.normalize_page(ENTITY_PAGE)
        self.assertIn("Price is $2,000 per month.", bold)
        self.assertIn("Research & development stays in house.", entity)
        write_facts(
            self.root,
            "\n".join(
                [
                    "### price.one",
                    "- value: $2,000 per month",
                    f"- source: {base}/bold",
                    '- quote: "Price is $2,000 per month."',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                    "### amp.one",
                    "- value: research and development",
                    f"- source: {base}/entity",
                    '- quote: "Research & development stays in house."',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                    "### missing.one",
                    "- value: missing page",
                    f"- source: {base}/missing",
                    '- quote: "Price is $2,000 per month."',
                    "- checked: 2026-11-17",
                    "- status: ok",
                    "",
                ]
            ),
        )
        result = self._run()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = (self.root / "checks" / "2026-11-17.md").read_text(encoding="utf-8")
        self.assertIn(
            "3 facts  ·  2 checked  ·  2 still there  ·  0 gone  ·  1 page unreachable  ·  0 page needs JavaScript",
            report,
        )
        self.assertIn("page unreachable  missing.one", report)

    def test_straight_apostrophe_matches_curly_page(self):
        page = "<p>Omer led the company\u2019s go-to-market strategy.</p>"
        quote = "Omer led the company's go-to-market strategy."
        self.assertEqual(verify.classify(quote, page, None), "still there")
        dashed = "<p>Month to month\u2014cancel anytime\u2026</p>"
        self.assertEqual(
            verify.classify("Month to month-cancel anytime...", dashed, None),
            "still there",
        )

    def test_cert_hint_names_the_macos_fix(self):
        self.assertTrue(verify.is_cert_error("[SSL: CERTIFICATE_VERIFY_FAILED]"))
        self.assertFalse(verify.is_cert_error("timed out"))
        self.assertIn("Install Certificates.command", verify.CERT_HINT)
        self.assertIn("pip install certifi", verify.CERT_HINT)

    def test_example_company_is_fictional(self):
        example = ROOT / "examples" / "northwind-analytics"
        self.assertTrue(example.is_dir())
        self.assertFalse((ROOT / "examples" / "salespeak-ai").exists())
        text = []
        for path in example.rglob("*"):
            if path.is_file():
                text.append(path.read_text(encoding="utf-8"))
        blob = "\n".join(text)
        self.assertNotIn("salespeak", blob.lower())
        self.assertNotIn("llms-full", blob.lower())
        self.assertIn("Northwind Analytics is fictional", (example / "CONFLICTS.md").read_text(encoding="utf-8"))
        self.assertEqual(blob.count("status: conflict"), 4)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Northwind Analytics is a fictional company.", readme)
        self.assertIn("salespeak-ai/gtm-context-starter", readme)
        self.assertNotIn("llms-full", readme.lower())


if __name__ == "__main__":
    unittest.main()
