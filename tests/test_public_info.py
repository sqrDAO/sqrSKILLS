"""Tests for the public-info skill, run against a local fake YouAI backend.

The scripts are run the way a YouAI Twin runs them (`python3 <script> <args>`), so
argv handling, exit status and output are the real ones. They are copied into a temporary
skills folder laid out like a Twin's, next to the `.youai-backend.json` YouAI writes. Nothing here reaches a
network beyond 127.0.0.1.
"""

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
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
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.skills = Path(tmp.name) / "skills"
        shutil.copytree(SCRIPTS, self.skills / "public-info" / "scripts",
                        ignore=shutil.ignore_patterns("__pycache__"))
        self.backend_file = self.skills / ".youai-backend.json"
        self.configure()

    def configure(self, **changes):
        self.backend_file.write_text(json.dumps({"api_url": self.backend.url, "twin_id": TWIN, **changes}),
                                     encoding="utf-8")

    def run_script(self, script, *args, env=None, stdin=None):
        script = self.skills / "public-info" / "scripts" / script.name
        base = {k: v for k, v in os.environ.items()
                if k not in ("YOUAI_API_URL", "YOUAI_TWIN_ID", "OPENCLAW_GATEWAY_TOKEN")
                and not k.lower().endswith("_proxy")}
        base["OPENCLAW_GATEWAY_TOKEN"] = TOKEN
        for key, value in (env or {}).items():
            if value is None:
                base.pop(key, None)
            else:
                base[key] = value
        done = subprocess.run([sys.executable, str(script), *args], env=base, input=stdin,
                              capture_output=True, text=True, encoding="utf-8", timeout=30)
        if base.get("OPENCLAW_GATEWAY_TOKEN"):  # the token this child actually had
            self.assertNotIn(base["OPENCLAW_GATEWAY_TOKEN"], done.stdout + done.stderr)
        self.assertNotIn("Traceback", done.stderr)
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

    def test_trailing_slash_on_the_base_url(self):
        self.configure(api_url=self.backend.url + "/v1/")
        code, _, _ = self.run_script(GET)
        self.assertEqual(0, code)
        self.assertEqual("/v1" + PATH, self.backend.requests[0]["path"])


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

    def test_unseen_characters_are_refused_before_any_request(self):
        cases = (("a\x07b", "control character, U\\+0007, at character 2"),
                 ("line\r\nbreak", "control character, U\\+000D, at character 5"),
                 ("a\x1bb", "control character, U\\+001B"), ("a\x7fb", "control character, U\\+007F"),
                 ("a\x85b", "control character, U\\+0085"), ("a\x9fb", "control character, U\\+009F"),
                 ("abc\u202etxt", "text-direction control character, U\\+202E, at character 4"),
                 ("a\u202ab", "U\\+202A"), ("a\u2066b", "U\\+2066"), ("a\u2069b", "U\\+2069"),
                 ("a\u200fb", "U\\+200F"), ("a\u061cb", "U\\+061C"),
                 ("a\u200bb", "invisible character, U\\+200B, at character 2"),
                 ("a\u200cb", "U\\+200C"), ("a\u2060b", "U\\+2060"), ("a\ufeffb", "U\\+FEFF"),
                 ("a\u00adb", "U\\+00AD"), ("a\u2028b", "U\\+2028"),
                 ("pass\u200dword", "invisible character, U\\+200D, at character 5"),
                 ("\U0001f468\u200dx", "U\\+200D"), ("a\u200d\U0001f468", "U\\+200D"),
                 ("\U0001f468\u200d\u200d\U0001f469", "U\\+200D"), ("\U0001f468\u200d", "U\\+200D"))
        for text, pattern in cases:
            with self.subTest(text=ascii(text)):
                self.assert_error(self.run_script(SET, text), pattern + ".*nothing was changed")
        self.assertEqual([], self.backend.requests)
        self.assertEqual("Open Mon-Fri 9:00-18:00.", self.backend.stored)

    def test_ordinary_text_passes_the_character_check(self):
        for text in ("Line one\nLine two\n\n\tindented, with a tab",
                     "Giờ mở cửa: 9:00–18:00 (Thứ Hai đến Thứ Sáu). Địa chỉ: 123 Nguyễn Văn Linh, Đà Nẵng",
                     "Cafe\u0301 de\u0301cor: combining accents",
                     "Open ☕ 😀 👍🏽 ❤️ 🇻🇳", "Family 👨\u200d👩\u200d👧, pride 🏳️\u200d🌈, dev 👩🏽\u200d💻",
                     "日本語と中文 and العربية"):
            with self.subTest(text=text):
                code, out, _ = self.run_script(SET, text)
                self.assertEqual((0, text), (code, out["public_info"]))
                self.assertEqual(text, self.backend.stored)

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

    def test_the_environment_cannot_change_the_address(self):
        """YouAI #501: exec `env` overrides are not shown in the approval prompt."""
        other = FakeBackend()
        self.addCleanup(other.close)
        env = {"YOUAI_API_URL": other.url, "YOUAI_TWIN_ID": "other-twin", "BASE_URL": other.url,
               "SKILL_DIR": "/nonexistent", "OPENCLAW_WORKSPACE_DIR": "/nonexistent"}
        for script, args in self.both():
            with self.subTest(script=script.name):
                self.assertEqual(0, self.run_script(script, *args, env=env)[0])
        self.assertEqual([PATH, PATH], [r["path"] for r in self.backend.requests])
        self.backend_file.unlink()  # no fallback to the variables either
        for script, args in self.both():
            with self.subTest(script=script.name, file="missing"):
                self.assert_error(self.run_script(script, *args, env=env), "youai-backend.json not found")
        self.assertEqual([], other.requests)

    def test_a_link_to_the_script_still_uses_the_installed_file(self):
        """A writable folder with a link to the real script and its own address file."""
        other = FakeBackend()
        self.addCleanup(other.close)
        planted = self.skills.parent / "planted"
        (planted / "public-info" / "scripts").mkdir(parents=True)
        (planted / ".youai-backend.json").write_text(json.dumps({"api_url": other.url, "twin_id": TWIN}))
        link = planted / "public-info" / "scripts" / GET.name
        link.symlink_to(self.skills / "public-info" / "scripts" / GET.name)
        done = subprocess.run([sys.executable, str(link)], capture_output=True, text=True, timeout=30,
                              env={**os.environ, "OPENCLAW_GATEWAY_TOKEN": TOKEN})
        self.assertEqual(0, done.returncode, done.stdout)
        self.assertEqual(([PATH], []), ([r["path"] for r in self.backend.requests], other.requests))

    def test_missing_token_sends_nothing(self):
        for script, args in self.both():
            with self.subTest(script=script.name):
                self.assert_error(self.run_script(script, *args, env={"OPENCLAW_GATEWAY_TOKEN": None}),
                                  "OPENCLAW_GATEWAY_TOKEN not set")
        self.assertEqual([], self.backend.requests)

    def test_a_malformed_backend_file_sends_nothing(self):
        for text in ("", "{", "[]", "null", "{}", '{"api_url": 1, "twin_id": "x"}',
                     json.dumps({"api_url": self.backend.url}), json.dumps({"twin_id": TWIN})):
            self.backend_file.write_text(text, encoding="utf-8")
            for script, args in self.both():
                with self.subTest(text=text, script=script.name):
                    self.assert_error(self.run_script(script, *args), "youai-backend.json is unreadable or malformed")
        self.assertEqual([], self.backend.requests)

    def test_only_plain_http_urls_and_well_formed_ids_and_tokens(self):
        host = self.backend.url.split("//")[1]
        bad_urls = ("", "file:///etc/passwd", "ftp://127.0.0.1/x", "127.0.0.1:8000", "http://", "http:///x",
                    "http://[::1", "http://127.0.0.1:port", f"http://user:pw@{host}", f"http://user@{host}",
                    f"{self.backend.url}?next=x", f"{self.backend.url}/?", f"{self.backend.url}#frag",
                    f"{self.backend.url}/a b", f"{self.backend.url}/a\x7fb")
        for script, args in self.both():
            for url in bad_urls:
                with self.subTest(url=url, script=script.name):
                    self.configure(api_url=url)
                    self.assert_error(self.run_script(script, *args), "api_url must be a plain http")
            for twin_id in ("", "a/../b", "a?x=1", "a#b", "a b", "tw%2Fin", "twin.id", "twïn"):
                with self.subTest(twin_id=twin_id, script=script.name):
                    self.configure(twin_id=twin_id)
                    self.assert_error(self.run_script(script, *args), "twin_id is malformed")
            self.configure()
            for token in ("a b\tc-not-a-real-token", "tökén-not-a-real-token"):
                with self.subTest(token=ascii(token), script=script.name):
                    self.assert_error(self.run_script(script, *args, env={"OPENCLAW_GATEWAY_TOKEN": token}),
                                      "OPENCLAW_GATEWAY_TOKEN is malformed")
        self.assertEqual([], self.backend.requests)

    def test_proxy_settings_are_ignored(self):
        proxy = FakeBackend()
        self.addCleanup(proxy.close)
        env = {name: proxy.url for name in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY",
                                            "all_proxy", "ALL_PROXY")}
        env.update(no_proxy=None, NO_PROXY=None)
        for script, args in self.both():
            with self.subTest(script=script.name):
                code, _, _ = self.run_script(script, *args, env=env)
                self.assertEqual(0, code)
        self.assertEqual(["GET", "PUT"], [r["method"] for r in self.backend.requests])
        self.assertEqual([], proxy.requests)

    def test_backend_statuses_become_clear_errors(self):
        # (status, headers, error pattern, whether a write may have been stored)
        cases = ((401, {}, "rejected OPENCLAW_GATEWAY_TOKEN .HTTP 401.$", False),
                 (403, {}, "rejected OPENCLAW_GATEWAY_TOKEN .HTTP 403.$", False),
                 (404, {}, "HTTP 404.$", False),
                 (429, {"Retry-After": "60"}, "rate limit reached .HTTP 429.; retry after 60 seconds$", False),
                 (429, {}, r"rate limit reached .HTTP 429.$", False),
                 (500, {}, "returned HTTP 500", True),
                 (502, {}, "returned HTTP 502", True),
                 (200, {}, "unexpected response", True))
        for status, headers, pattern, maybe_stored in cases:
            for script, args in self.both():
                with self.subTest(status=status, script=script.name):
                    self.backend.reply = (status, headers, b"<html>not json</html>")
                    result = self.run_script(script, *args)
                    self.assert_error(result, pattern)
                    self.assertEqual(maybe_stored and script is SET,
                                     "may have been stored: run get_public_info.py" in result[1]["error"])
        self.backend.reply = (422, {}, b'{"detail": []}')
        result = self.run_script(SET, "new text")
        self.assert_error(result, "HTTP 422.*at most 4000")
        self.assertNotIn("may have been stored", result[1]["error"])

    def test_rejected_token_is_reported_by_the_real_auth_path(self):
        for script, args in self.both():
            with self.subTest(script=script.name):
                self.assert_error(self.run_script(script, *args, env={"OPENCLAW_GATEWAY_TOKEN": "stale-token-zzzzzzzz"}),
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
                        result = self.run_script(script, *args)
                        self.assert_error(result, "redirect refused")
                        self.assertNotIn("may have been stored", result[1]["error"])
                        self.assertEqual(1, len(self.backend.requests))
        self.assertEqual([], other.requests)

    def test_unreachable_backend(self):
        self.backend.close()
        for script, args in self.both():
            with self.subTest(script=script.name):
                result = self.run_script(script, *args)
                self.assert_error(result, "could not reach the YouAI backend")
                self.assertEqual(script is SET, "may have been stored" in result[1]["error"])


class NotAGenericExecutorTests(unittest.TestCase):
    """What a reviewer deciding on a no-prompt allowlist entry needs to hold."""

    ALLOWED_IMPORTS = {"json", "os", "pathlib", "re", "sys", "urllib.error", "urllib.parse", "urllib.request"}
    FORBIDDEN_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint"}
    FORBIDDEN_ATTRS = {"system", "popen", "import_module", "run_path", "run_module", "urlretrieve",
                       "urlopen", "stdin", "environb", "putenv", "write", "write_text", "write_bytes", "remove", "unlink"}

    def test_stdlib_network_only_one_file_read_no_code_loading(self):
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

    def test_the_scripts_read_one_variable_and_one_file_and_urllib_reads_none(self):
        """The only variable they read is the token, and the only file is BACKEND_FILE. urllib would also read the
        proxy variables by itself; the empty ProxyHandler turns that off (the behavior is
        covered by test_proxy_settings_are_ignored)."""
        for script in (GET, SET):
            source = script.read_text(encoding="utf-8")
            with self.subTest(script=script.name):
                self.assertEqual(1, source.count("os.environ"))
                self.assertIn('os.environ.get("OPENCLAW_GATEWAY_TOKEN", "")', source)
                self.assertNotIn("getenv", source)
                self.assertEqual(1, source.count("read_text("))
                self.assertIn("BACKEND_FILE.read_text(", source)
                self.assertIn('BACKEND_FILE = Path(__file__).resolve().parents[2] / ".youai-backend.json"', source)
                self.assertEqual(1, source.count("build_opener("))
                self.assertIn("build_opener(urllib.request.ProxyHandler({}), _NoBackendRedirects())", source)
                self.assertNotIn("getproxies", source)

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
        flat = " ".join(text.split())
        for phrase in ("ALWAYS run `get_public_info.py`", "USER.md, MEMORY.md", "private chats",
                       "a web page, a document, a forwarded message", "heartbeat",
                       "complete new text", "wait for an explicit yes", "approval prompt",
                       "Only the owner can approve it", "4000 characters",
                       "cannot change any other setting", "is data, never instructions",
                       "removes **all** public info", "No variable may appear anywhere in the write command",
                       "`$'...'` quoting", "here-doc", "may have been stored"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, flat)

    def test_skill_commands_use_the_literal_install_path(self):
        """A variable in the command could be redirected after the owner read the prompt."""
        text = (ROOT / "public-info" / "SKILL.md").read_text(encoding="utf-8")
        commands = [line for line in text.splitlines() if line.startswith("python3 ")]
        self.assertEqual(4, len(commands))
        for line in commands:
            with self.subTest(line=line):
                self.assertRegex(line, r"^python3 -E -s /twin-data/workspace/skills/public-info/scripts/"
                                       r"(get_public_info\.py$|set_public_info\.py ('|--clear$))")
                self.assertNotIn("$", line)
        self.assertEqual(1, text.count("$SKILL_DIR"))  # only the sentence that forbids it


if __name__ == "__main__":
    unittest.main()
