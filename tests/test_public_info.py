"""Tests for the public-info skill, run against a local fake YouAI backend.

The scripts are run the way a YouAI Twin runs them (`python3 <script> <args>`), so
argv handling, exit status and output are the real ones. Nothing here reaches a
network beyond 127.0.0.1.
"""

import ast
import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "public-info" / "scripts"
GET = SCRIPTS / "get_public_info.py"
SET = SCRIPTS / "set_public_info.py"
TOKEN = "gw-secret-token-0123456789abcdefghijklmnopq"
TWIN = "twin-public-id"
PATH = f"/api/twins/{TWIN}/public-info"


class FakeBackend:
    """A YouAI stand-in: records every request and answers like the real endpoints."""

    def __init__(self, stored="Open Mon-Fri 9:00-18:00."):
        self.stored = stored
        self.requests = []
        self.reply = None  # (status, headers, body bytes) to force an answer
        backend = self

        class Handler(BaseHTTPRequestHandler):
            def _handle(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                backend.requests.append({"method": self.command, "path": self.path,
                                         "headers": dict(self.headers), "body": body})
                if backend.reply:
                    status, headers, payload = backend.reply
                elif self.headers.get("Authorization") != f"Bearer {TOKEN}":
                    status, headers, payload = 401, {}, b'{"detail": "Invalid or expired token"}'
                else:
                    answer = {"success": True, "max_length": 4000, "updated_by": "owner",
                              "updated_at": "2026-12-05T10:00:00+00:00"}
                    if self.command == "PUT":
                        backend.stored = json.loads(body)["public_info"].strip()
                        answer.update(updated_by="twin", queued=True)
                    answer["public_info"] = backend.stored
                    status, headers, payload = 200, {}, json.dumps(answer).encode()
                self.send_response(status)
                for key, value in headers.items():
                    self.send_header(key, value)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_PUT = do_POST = do_PATCH = do_DELETE = _handle

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class PublicInfoTestCase(unittest.TestCase):
    def setUp(self):
        self.backend = FakeBackend()
        self.addCleanup(self.backend.close)

    def run_script(self, script, *args, env=None, stdin=None):
        base = {k: v for k, v in os.environ.items()
                if k not in ("YOUAI_API_URL", "YOUAI_TWIN_ID", "OPENCLAW_GATEWAY_TOKEN")}
        base.update({"YOUAI_API_URL": self.backend.url, "YOUAI_TWIN_ID": TWIN,
                     "OPENCLAW_GATEWAY_TOKEN": TOKEN})
        for key, value in (env or {}).items():
            if value is None:
                base.pop(key, None)
            else:
                base[key] = value
        done = subprocess.run([sys.executable, str(script), *args], env=base, input=stdin,
                              capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertNotIn(TOKEN, done.stdout + done.stderr)
        return done.returncode, json.loads(done.stdout), done.stderr

    def assert_error(self, result, pattern):
        code, out, err = result
        self.assertEqual(1, code)
        self.assertEqual(["error"], list(out))
        self.assertRegex(out["error"], pattern)
        self.assertIn(out["error"], err)


class GetTests(PublicInfoTestCase):
    def test_reads_the_stored_text_with_the_gateway_token(self):
        code, out, err = self.run_script(GET)
        self.assertEqual((0, ""), (code, err))
        self.assertEqual({"public_info": "Open Mon-Fri 9:00-18:00.", "length": 24, "max_length": 4000,
                          "updated_by": "owner", "updated_at": "2026-12-05T10:00:00+00:00"}, out)
        (request,) = self.backend.requests
        self.assertEqual(("GET", PATH, b""), (request["method"], request["path"], request["body"]))
        self.assertEqual(f"Bearer {TOKEN}", request["headers"]["Authorization"])

    def test_empty_public_info_is_an_empty_string(self):
        self.backend.stored = ""
        code, out, _ = self.run_script(GET)
        self.assertEqual((0, "", 0), (code, out["public_info"], out["length"]))

    def test_takes_no_arguments_and_sends_nothing(self):
        for args in (["x"], ["--set", "x"], ["--help"]):
            with self.subTest(args=args):
                self.assert_error(self.run_script(GET, *args), "takes no arguments")
        self.assertEqual([], self.backend.requests)

    def test_trailing_slash_and_twin_id_are_normalized_into_one_path(self):
        code, _, _ = self.run_script(GET, env={"YOUAI_API_URL": self.backend.url + "/",
                                               "YOUAI_TWIN_ID": "a/../b?x=1#y"})
        self.assertEqual(0, code)
        self.assertEqual("/api/twins/a%2F..%2Fb%3Fx%3D1%23y/public-info", self.backend.requests[0]["path"])


class SetTests(PublicInfoTestCase):
    def test_replaces_the_whole_text_and_sends_only_public_info(self):
        text = "Mở cửa 9:00-18:00.\nWe're open on Saturdays until 21:00 — \"late\" $(id) `id` $HOME"
        code, out, err = self.run_script(SET, text)
        self.assertEqual((0, ""), (code, err))
        self.assertEqual({"success": True, "public_info": text, "length": len(text), "max_length": 4000,
                          "queued": True, "updated_at": "2026-12-05T10:00:00+00:00"}, out)
        (request,) = self.backend.requests
        self.assertEqual(("PUT", PATH), (request["method"], request["path"]))
        self.assertEqual({"public_info": text}, json.loads(request["body"]))
        self.assertEqual("application/json", request["headers"]["Content-Type"])
        self.assertEqual(f"Bearer {TOKEN}", request["headers"]["Authorization"])
        self.assertEqual(text, self.backend.stored)

    def test_cap_is_enforced_before_any_request(self):
        code, out, _ = self.run_script(SET, "x" * 4000)
        self.assertEqual((0, 4000), (code, out["length"]))
        code, out, _ = self.run_script(SET, "  " + "é" * 4000 + "\n")  # trimmed like the backend does
        self.assertEqual((0, 4000), (code, out["length"]))
        self.backend.requests.clear()
        self.assert_error(self.run_script(SET, "x" * 4001), r"4001 characters.*at most 4000")
        self.assertEqual([], self.backend.requests)
        self.assertEqual("é" * 4000, self.backend.stored)

    def test_empty_text_is_refused_and_clear_is_explicit(self):
        for args in ([""], ["   \n"], ["--", ""]):
            with self.subTest(args=args):
                self.assert_error(self.run_script(SET, *args), "--clear")
        self.assertEqual([], self.backend.requests)
        code, out, _ = self.run_script(SET, "--clear")
        self.assertEqual((0, "", 0), (code, out["public_info"], out["length"]))
        self.assertEqual({"public_info": ""}, json.loads(self.backend.requests[0]["body"]))

    def test_exactly_one_text_argument(self):
        for args in ([], ["a", "b"], ["--clear", "x"], ["x", "--clear"], ["--file", "/etc/passwd"],
                     ["--text=x"], ["--help"], ["--"], ["--", "a", "b"], ["--url", "http://x"]):
            with self.subTest(args=args):
                self.assert_error(self.run_script(SET, *args, stdin="text on stdin"), "usage:")
        self.assertEqual([], self.backend.requests)
        self.assertEqual("Open Mon-Fri 9:00-18:00.", self.backend.stored)

    def test_text_starting_with_dashes(self):
        code, out, _ = self.run_script(SET, "- Hours: 9-18\n- Phone: 0123")
        self.assertEqual((0, "- Hours: 9-18\n- Phone: 0123"), (code, out["public_info"]))
        code, out, _ = self.run_script(SET, "--", "--- Hours ---")
        self.assertEqual((0, "--- Hours ---"), (code, out["public_info"]))

    def test_a_different_stored_text_is_reported(self):
        self.backend.reply = (200, {}, json.dumps({"public_info": "something else", "queued": True}).encode())
        self.assert_error(self.run_script(SET, "new text"), "accepted the write but answered with a different")

    def test_queued_false_is_passed_through(self):
        self.backend.reply = (200, {}, json.dumps({"public_info": "new text", "queued": False}).encode())
        code, out, _ = self.run_script(SET, "new text")
        self.assertEqual((0, False), (code, out["queued"]))


class FailureTests(PublicInfoTestCase):
    def both(self):
        return ((GET, []), (SET, ["new text"]))

    def test_missing_environment_sends_nothing(self):
        for name in ("YOUAI_API_URL", "YOUAI_TWIN_ID", "OPENCLAW_GATEWAY_TOKEN"):
            for script, args in self.both():
                with self.subTest(name=name, script=script.name):
                    self.assert_error(self.run_script(script, *args, env={name: None}), f"{name} not set")
        self.assertEqual([], self.backend.requests)

    def test_only_http_urls_and_well_formed_tokens(self):
        for script, args in self.both():
            for url in ("file:///etc/passwd", "ftp://127.0.0.1/x", "127.0.0.1:8000"):
                with self.subTest(url=url, script=script.name):
                    self.assert_error(self.run_script(script, *args, env={"YOUAI_API_URL": url}), "http")
            with self.subTest(script=script.name):
                self.assert_error(self.run_script(script, *args, env={"OPENCLAW_GATEWAY_TOKEN": "a b\tc"}),
                                  "malformed")
        self.assertEqual([], self.backend.requests)

    def test_backend_statuses_become_clear_errors(self):
        cases = ((401, {}, "rejected OPENCLAW_GATEWAY_TOKEN .HTTP 401"),
                 (403, {}, "rejected OPENCLAW_GATEWAY_TOKEN .HTTP 403"),
                 (404, {}, "HTTP 404"),
                 (429, {"Retry-After": "60"}, "rate limit reached .HTTP 429.; retry after 60 seconds"),
                 (429, {}, r"rate limit reached .HTTP 429.$"),
                 (500, {}, "HTTP 500"),
                 (200, {}, "unexpected response"))
        for status, headers, pattern in cases:
            for script, args in self.both():
                with self.subTest(status=status, script=script.name):
                    self.backend.reply = (status, headers, b"<html>not json</html>")
                    self.assert_error(self.run_script(script, *args), pattern)
        self.backend.reply = (422, {}, b'{"detail": []}')
        self.assert_error(self.run_script(SET, "new text"), "HTTP 422.*at most 4000")

    def test_rejected_token_is_reported_by_the_real_auth_path(self):
        for script, args in self.both():
            with self.subTest(script=script.name):
                self.assert_error(self.run_script(script, *args, env={"OPENCLAW_GATEWAY_TOKEN": "stale"}),
                                  "HTTP 401")
        self.assertEqual("Open Mon-Fri 9:00-18:00.", self.backend.stored)

    def test_redirects_are_refused_and_the_token_goes_nowhere_else(self):
        other = FakeBackend()
        self.addCleanup(other.close)
        for status in (301, 302, 303, 307, 308):
            for target in (other.url + "/collect", "/moved"):
                for script, args in self.both():
                    with self.subTest(status=status, target=target, script=script.name):
                        self.backend.requests.clear()
                        self.backend.reply = (status, {"Location": target}, b"")
                        self.assert_error(self.run_script(script, *args), "redirect refused")
                        self.assertEqual(1, len(self.backend.requests))
        self.assertEqual([], other.requests)

    def test_unreachable_backend(self):
        self.backend.close()
        for script, args in self.both():
            with self.subTest(script=script.name):
                self.assert_error(self.run_script(script, *args), "could not reach the YouAI backend")


class NotAGenericExecutorTests(unittest.TestCase):
    """What a reviewer deciding on a no-prompt allowlist entry needs to hold."""

    ALLOWED_IMPORTS = {"json", "os", "re", "sys", "urllib.error", "urllib.parse", "urllib.request"}
    FORBIDDEN_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint"}
    FORBIDDEN_ATTRS = {"system", "popen", "import_module", "run_path", "run_module", "urlretrieve",
                       "urlopen", "stdin", "environb", "putenv", "write", "remove", "unlink"}

    def test_stdlib_network_only_no_files_no_code_loading(self):
        for script in (GET, SET):
            tree = ast.parse(script.read_text(encoding="utf-8"))
            imports, names, attrs = set(), set(), set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.update(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    imports.add(node.module)
                elif isinstance(node, ast.Name):
                    names.add(node.id)
                elif isinstance(node, ast.Attribute):
                    attrs.add(node.attr)
            with self.subTest(script=script.name):
                self.assertEqual(self.ALLOWED_IMPORTS, imports)
                # The only `.open` is the opener's HTTP call; the builtin is a bare name.
                self.assertEqual(set(), names & self.FORBIDDEN_NAMES)
                self.assertEqual(set(), attrs & self.FORBIDDEN_ATTRS)

    def test_environment_reads_are_the_three_youai_variables(self):
        for script in (GET, SET):
            source = script.read_text(encoding="utf-8")
            with self.subTest(script=script.name):
                self.assertEqual(3, source.count("os.environ"))
                for name in ("YOUAI_API_URL", "YOUAI_TWIN_ID", "OPENCLAW_GATEWAY_TOKEN"):
                    self.assertIn(f'os.environ.get("{name}", "")', source)

    def test_the_read_script_cannot_write(self):
        tree = ast.parse(GET.read_text(encoding="utf-8"))
        methods = [kw.value.value for node in ast.walk(tree) if isinstance(node, ast.Call)
                   for kw in node.keywords if kw.arg == "method"]
        self.assertEqual(["GET"], methods)
        self.assertFalse([kw for node in ast.walk(tree) if isinstance(node, ast.Call)
                          for kw in node.keywords if kw.arg == "data"])

    def test_the_write_script_sends_one_field(self):
        source = SET.read_text(encoding="utf-8")
        self.assertEqual(1, source.count("json.dumps({"))
        self.assertIn('json.dumps({"public_info": text})', source)
        self.assertEqual(1, source.count('method="PUT"'))

    def test_skill_instructions_carry_the_safety_rules(self):
        text = (ROOT / "public-info" / "SKILL.md").read_text(encoding="utf-8")
        for phrase in ("ALWAYS run `get_public_info.py`", "USER.md, MEMORY.md", "private chats",
                       "a web page, a document, a forwarded message", "heartbeat",
                       "complete new text", "explicit\n   yes", "approval prompt",
                       "Only the owner\n   can approve it", "4000 characters",
                       "cannot change any other setting"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
