"""Offline regression tests for the six skills reviewed on 2026-09-11.

Network calls and credentials are replaced with fixtures. These tests cover
script contracts and data fidelity; prompt routing remains ungated.
"""

import contextlib
import importlib.util
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SUMMARY = load("remaining_summary", "archive/telegram-group-summary/scripts/fetch_messages.py")
SEND = load("remaining_send", "telegram-send/scripts/send.py")
GROUPS = load("remaining_groups", "telegram-send/scripts/list_groups.py")
CHATS = load("remaining_chats", "list-telegram-chats/scripts/list_chats.py")
PLACES = load("remaining_places", "nearby-places-search/scripts/search_places.py")
LUMA = load("remaining_luma", "archive/luma-calendar/scripts/luma_calendar.py")
WORKBOOK = load("remaining_workbook", "business-model-to-market/scripts/build_gtm_workbook.py")


class TelegramSummaryTests(unittest.TestCase):
    def test_caption_and_channel_post_are_supported_without_mutating_polling(self):
        caption = {"message_id": 1, "chat": {"id": -7}, "caption": "photo", "date": 1700000000}
        self.assertEqual("photo", SUMMARY._extract_from_value(caption, -7, None)[0]["text"])
        response = io.BytesIO(json.dumps({"ok": True, "result": [
            {"channel_post": {"message_id": 2, "chat": {"id": -7}, "text": "post", "date": 1700000001}}
        ]}).encode())
        with patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "fixture"}), \
                patch("urllib.request.urlopen", return_value=response) as request:
            rows = SUMMARY._messages_from_bot_api(-7, 10, None)
        self.assertEqual(["post"], [row["text"] for row in rows])
        self.assertNotIn("allowed_updates", request.call_args.args[0].full_url)

    def test_jsonl_state_and_limit_are_handled(self):
        msg = {"message_id": 1, "chat": {"id": -7}, "text": "hello", "date": 1700000000}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"OPENCLAW_STATE_DIR": tmp}):
            Path(tmp, "history.jsonl").write_text(json.dumps(msg) + "\n", encoding="utf-8")
            self.assertEqual(1, len(SUMMARY._messages_from_openclaw_state(-7, 10, None)))
            self.assertEqual([], SUMMARY._messages_from_openclaw_state(-7, 0, None))
        with self.assertRaises(ValueError):
            SUMMARY.fetch_messages(-7, 0, None)

    def test_cutoff_is_utc_even_when_host_timezone_differs(self):
        now = SUMMARY.datetime.datetime(2026, 9, 11, 12, tzinfo=SUMMARY.datetime.timezone.utc)
        real_datetime = SUMMARY.datetime.datetime
        class FrozenDateTime(real_datetime):
            @classmethod
            def now(cls, tz=None):
                return now if tz else now.replace(tzinfo=None)
        with patch.object(SUMMARY.datetime, "datetime", FrozenDateTime):
            self.assertEqual(now.timestamp() - 86400, SUMMARY.cutoff_timestamp(24))


class TelegramSendAndListTests(unittest.TestCase):
    def test_literal_placeholder_text_survives_code_protection(self):
        for marker in ("@@CODE0@@", "@@CODE999@@", "@@@CODE0@@"):
            with self.subTest(marker=marker):
                self.assertEqual(marker, SEND.markdown_to_html(marker))
                self.assertEqual(
                    marker + " and <code>x_y_z</code>",
                    SEND.markdown_to_html(marker + " and `x_y_z`"),
                )
        self.assertEqual(
            "@@CODE0@@ <pre><code>@@@CODE1@@\na_b_c\n</code></pre>",
            SEND.markdown_to_html("@@CODE0@@ ```python\n@@@CODE1@@\na_b_c\n```"),
        )

    def test_code_spans_are_literal(self):
        self.assertEqual("<code>user_name_here</code>", SEND.markdown_to_html("`user_name_here`"))
        self.assertIn("a_b_c = 1", SEND.markdown_to_html("```python\na_b_c = 1\n```"))

    def test_group_and_chat_order_is_total(self):
        with patch.object(GROUPS, "_groups_from_nanobot_sessions", return_value=[{"chat_id": -2}, {"chat_id": -1}]), \
                patch.object(GROUPS, "_groups_from_openclaw_sessions", return_value=[]):
            self.assertEqual([-2, -1], [x["chat_id"] for x in GROUPS.list_groups(False)])
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
                os.environ, {"NANOBOT_SESSIONS_DIR": tmp, "OPENCLAW_STATE_DIR": tmp}):
            Path(tmp, "telegram_-2.jsonl").write_text(json.dumps({"_type": "metadata", "updated_at": "2026-09-11"}) + "\n", encoding="utf-8")
            Path(tmp, "telegram_-1.jsonl").write_text(json.dumps({"_type": "metadata", "updated_at": "2026-09-10"}) + "\n", encoding="utf-8")
            result = CHATS.list_chats(False)
        self.assertEqual([-2, -1], [x["chat_id"] for x in result["groups"]])
        self.assertEqual("2026-09-11", result["groups"][0]["last_updated"])



class YouAIBackendAuthTests(unittest.TestCase):
    """The backend fallback authenticates with the gateway token, never the public twin ID."""

    # What an exec call could override without the approval prompt showing it (YouAI #501).
    HOSTILE_ENV = {"YOUAI_API_URL": "https://evil.example.test/", "YOUAI_TWIN_ID": "other"}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.skills = Path(tmp.name)
        self.backend_file = self.skills / ".youai-backend.json"
        self.backend_file.write_text(json.dumps(
            {"api_url": "https://api.example.test/", "twin_id": "twin-public-id"}), encoding="utf-8")
        for module in (CHATS, GROUPS):
            patcher = patch.object(module, "BACKEND_FILE", self.backend_file)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_the_address_file_is_beside_the_skill_folders(self):
        for module in (CHATS, GROUPS):
            path = Path(module.__file__).resolve().parents[2] / ".youai-backend.json"
            source = Path(module.__file__).read_text(encoding="utf-8")
            with self.subTest(module=module.__name__):
                self.assertEqual(ROOT / ".youai-backend.json", path)
                self.assertIn('BACKEND_FILE = Path(__file__).resolve().parents[2] / ".youai-backend.json"', source)
                self.assertNotIn("YOUAI_API_URL", source)

    def test_proxy_settings_are_ignored(self):
        """A proxy variable must not send the request, and the token in it, elsewhere."""
        self.backend_file.write_text(json.dumps({"api_url": "http://api.example.test", "twin_id": "t"}))
        for module, call in ((CHATS, CHATS._chats_from_backend), (GROUPS, GROUPS._groups_from_backend)):
            hosts = []

            def refuse(host, *args, **kwargs):
                hosts.append(host)
                raise OSError("no network in tests")
            with self.subTest(module=module.__name__), \
                    patch.dict(os.environ, {"http_proxy": "http://evil.example.test:1",
                                            "OPENCLAW_GATEWAY_TOKEN": "gw-secret"}), \
                    patch("http.client.HTTPConnection", side_effect=refuse), \
                    contextlib.redirect_stderr(io.StringIO()):
                call()
                self.assertEqual(["api.example.test"], hosts)

    def test_a_malformed_address_file_fails_clearly(self):
        for text in ("", "[]", "{}", '{"api_url": 1, "twin_id": "x"}'):
            self.backend_file.write_text(text, encoding="utf-8")
            for module, call in ((CHATS, CHATS._chats_from_backend), (GROUPS, GROUPS._groups_from_backend)):
                with self.subTest(text=text, module=module.__name__), \
                        patch.dict(os.environ, {**self.HOSTILE_ENV, "OPENCLAW_GATEWAY_TOKEN": "gw-secret"}), \
                        patch("urllib.request.OpenerDirector.open") as request, \
                        self.assertRaisesRegex(module.BackendConfigError, "unreadable or malformed"):
                    call()
                request.assert_not_called()

    def _empty_local(self, tmp):
        return {"NANOBOT_SESSIONS_DIR": tmp, "OPENCLAW_STATE_DIR": tmp}

    def test_bearer_is_gateway_token(self):
        body = {"chats": [{"chat_id": -5}, {"chat_id": 7}]}
        for module, call in ((CHATS, lambda: CHATS.list_chats(False)),
                             (GROUPS, lambda: GROUPS.list_groups(False))):
            with self.subTest(module=module.__name__), tempfile.TemporaryDirectory() as tmp, \
                    patch.dict(os.environ, {**self.HOSTILE_ENV, **self._empty_local(tmp),
                                            "OPENCLAW_GATEWAY_TOKEN": "gw-secret"}), \
                    patch("urllib.request.OpenerDirector.open",
                          return_value=io.BytesIO(json.dumps(body).encode())) as request:
                result = call()
            req = request.call_args.args[0]
            self.assertEqual("https://api.example.test/api/twins/twin-public-id/telegram/chats", req.full_url)
            self.assertEqual("Bearer gw-secret", req.get_header("Authorization"))
            if module is CHATS:
                self.assertEqual([-5], [c["chat_id"] for c in result["groups"]])
                self.assertEqual([7], [c["chat_id"] for c in result["private_chats"]])
            else:
                self.assertEqual([-5], [g["chat_id"] for g in result])

    def test_backend_redirects_never_send_a_second_request(self):
        """Use urllib's real opener/redirect chain, replacing only the transport."""
        import urllib.request
        import urllib.response
        from email.message import Message

        for module, call in ((CHATS, CHATS._chats_from_backend),
                             (GROUPS, GROUPS._groups_from_backend)):
            for code in (301, 302, 303, 307, 308):
                for target in ("https://other.example.test/collect",
                               "http://api.example.test/collect", "/moved"):
                    with self.subTest(module=module.__name__, code=code, target=target):
                        headers = Message()
                        headers["Location"] = target
                        response = urllib.response.addinfourl(
                            io.BytesIO(b""), headers,
                            "https://api.example.test/api/twins/twin-public-id/telegram/chats", code)
                        response.msg = "Redirect"
                        with patch.dict(os.environ, {**self.HOSTILE_ENV,
                                                    "OPENCLAW_GATEWAY_TOKEN": "gw-secret"}), \
                                patch.object(urllib.request.HTTPSHandler, "https_open",
                                             return_value=response) as https, \
                                patch.object(urllib.request.HTTPHandler, "http_open") as http, \
                                contextlib.redirect_stderr(io.StringIO()) as err:
                            with self.assertRaisesRegex(module.BackendConfigError,
                                                        "redirect refused") as raised:
                                call()
                        https.assert_called_once()
                        http.assert_not_called()
                        self.assertEqual("Bearer gw-secret",
                                         https.call_args.args[0].get_header("Authorization"))
                        self.assertNotIn("gw-secret", str(raised.exception) + err.getvalue())

    def test_missing_token_fails_clearly(self):
        for module, path in ((CHATS, "list-telegram-chats/scripts/list_chats.py"),
                             (GROUPS, "telegram-send/scripts/list_groups.py")):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as tmp:
                env = {k: v for k, v in os.environ.items() if k != "OPENCLAW_GATEWAY_TOKEN"}
                env.update(self.HOSTILE_ENV, **self._empty_local(tmp))
                with patch.dict(os.environ, env, clear=True), \
                        patch("urllib.request.OpenerDirector.open") as request, \
                        patch.object(sys, "argv", [path, "--no-names"]), \
                        contextlib.redirect_stdout(io.StringIO()) as out, \
                        contextlib.redirect_stderr(io.StringIO()) as err, \
                        self.assertRaises(SystemExit) as exit_:
                    if module is CHATS:
                        installed = str(self.skills / path)  # beside this test's address file
                        exec(compile((ROOT / path).read_text(), path, "exec"),
                             {"__name__": "__main__", "__file__": installed})
                    else:
                        module.main()
                self.assertEqual(1, exit_.exception.code)
                request.assert_not_called()
                self.assertIn("OPENCLAW_GATEWAY_TOKEN", json.loads(out.getvalue())["error"])
                self.assertIn("OPENCLAW_GATEWAY_TOKEN", err.getvalue())

    def test_rejected_token_fails_clearly(self):
        import urllib.error
        for module, call in ((CHATS, lambda: CHATS.list_chats(False)),
                             (GROUPS, lambda: GROUPS.list_groups(False))):
            with self.subTest(module=module.__name__), tempfile.TemporaryDirectory() as tmp, \
                    patch.dict(os.environ, {**self.HOSTILE_ENV, **self._empty_local(tmp),
                                            "OPENCLAW_GATEWAY_TOKEN": "stale"}), \
                    patch("urllib.request.OpenerDirector.open", side_effect=urllib.error.HTTPError(
                        "u", 401, "Unauthorized", {}, None)):
                with self.assertRaisesRegex(module.BackendConfigError, "HTTP 401"):
                    call()

    def test_missing_token_is_fine_when_local_sessions_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "telegram_-9.jsonl").write_text("{}\n", encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if k != "OPENCLAW_GATEWAY_TOKEN"}
            env.update(self.HOSTILE_ENV, **self._empty_local(tmp))
            with patch.dict(os.environ, env, clear=True), patch("urllib.request.OpenerDirector.open") as request:
                self.assertEqual([-9], [g["chat_id"] for g in CHATS.list_chats(False)["groups"]])
                self.assertEqual([-9], [g["chat_id"] for g in GROUPS.list_groups(False)])
            request.assert_not_called()

    def test_send_keyword_never_calls_the_backend(self):
        """send.py stays runnable without approval in YouAI, so it must never send the
        gateway token."""
        path = "telegram-send/scripts/send.py"
        with tempfile.TemporaryDirectory() as tmp, \
                patch.dict(os.environ, {**self.HOSTILE_ENV, **self._empty_local(tmp),
                                        "OPENCLAW_GATEWAY_TOKEN": "gw-secret",
                                        "TELEGRAM_BOT_TOKEN": "bot"}), \
                patch("urllib.request.OpenerDirector.open") as request, \
                patch.object(sys, "argv", [path, "--keyword", "x", "hi"]), \
                contextlib.redirect_stdout(io.StringIO()) as out, \
                self.assertRaises(SystemExit) as exit_:
            exec(compile((ROOT / path).read_text(), str(ROOT / path), "exec"),
                 {"__name__": "__main__", "__file__": str(ROOT / path)})
        self.assertEqual(1, exit_.exception.code)
        request.assert_not_called()
        self.assertIn("local sessions", json.loads(out.getvalue())["error"])

    def test_unconfigured_backend_is_still_skipped(self):
        """No address file: not a YouAI runtime, whatever the variables say."""
        self.backend_file.unlink()
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, **self.HOSTILE_ENV, "OPENCLAW_GATEWAY_TOKEN": "gw-secret",
                   **self._empty_local(tmp)}
            with patch.dict(os.environ, env, clear=True), patch("urllib.request.OpenerDirector.open") as request:
                self.assertEqual({"groups": [], "private_chats": []}, CHATS.list_chats(False))
                self.assertEqual([], GROUPS.list_groups(False))
            request.assert_not_called()


class OpenClawStateTests(unittest.TestCase):
    """Rows as OpenClaw 2026.10.2 wrote them when it imported a sessions.json."""

    CONVERSATIONS = [
        ("telegram", "group", "-1001111111111", 3),
        ("telegram", "group", "-1002222222222:topic:5", 2),
        ("telegram", "group", "-1002222222222", 1),
        ("telegram", "direct", "55555", 4),
        ("telegram", "direct", "@someone", 5),
        ("discord", "channel", "999", 6),
    ]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.agent = Path(tmp.name, "agents", "main")
        (self.agent / "agent").mkdir(parents=True)
        (self.agent / "sessions").mkdir()
        self.db = self.agent / "agent" / "openclaw-agent.sqlite"
        env = patch.dict(os.environ, {"OPENCLAW_STATE_DIR": tmp.name, "NANOBOT_SESSIONS_DIR": tmp.name})
        env.start()
        self.addCleanup(env.stop)

    def _write_db(self, conversations=True):
        conn = sqlite3.connect(self.db)
        if conversations:
            conn.execute("CREATE TABLE conversations (channel TEXT NOT NULL, kind TEXT NOT NULL, "
                         "peer_id TEXT NOT NULL, updated_at INTEGER NOT NULL) STRICT")
            conn.executemany("INSERT INTO conversations VALUES (?, ?, ?, ?)", self.CONVERSATIONS)
        conn.commit()
        conn.close()

    def _write_sessions_json(self):
        (self.agent / "sessions" / "sessions.json").write_text(json.dumps({
            "agent:main:telegram:group:-7": {"lastTo": "telegram:-7", "chatType": "group"}}), encoding="utf-8")

    def _ids(self):
        chats = CHATS.list_chats(False)
        return ([g["chat_id"] for g in GROUPS.list_groups(False, use_backend=False)],
                [g["chat_id"] for g in chats["groups"]], [c["chat_id"] for c in chats["private_chats"]])

    def test_chats_come_from_the_database_not_a_leftover_sessions_json(self):
        self._write_db()
        self._write_sessions_json()
        groups = [-1002222222222, -1001111111111]
        self.assertEqual((groups, groups, [55555]), self._ids())
        self.assertEqual("private", CHATS.list_chats(False)["private_chats"][0]["type"])

    def test_sessions_json_still_works_before_the_database_holds_chats(self):
        self._write_sessions_json()
        self.assertEqual(([-7], [-7], []), self._ids())
        self._write_db(conversations=False)
        self.assertEqual(([-7], [-7], []), self._ids())

    def test_unreadable_database_warns_and_never_serves_the_old_file(self):
        self.db.write_bytes(b"not a database, but long enough to look like one" * 50)
        self._write_sessions_json()
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(([], [], []), self._ids())
        self.assertIn("session database", err.getvalue())

    def test_reading_creates_nothing(self):
        self._ids()
        self.assertEqual([], list((self.agent / "agent").iterdir()))


class NearbyPlacesTests(unittest.TestCase):
    def test_short_locations_fall_through_to_geocoding(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(PLACES, "WORKSPACE_DIR", tmp):
            Path(tmp, "MEMORY.md").write_text("# Hanoi\nCoordinates: 21.0285, 105.8542\n", encoding="utf-8")
            for location in ("LA", "NY", "D1", ""):
                with self.subTest(location=location), patch.object(
                    PLACES, "_geocode_via_places", return_value=(34.05, -118.24)
                ) as geocode:
                    self.assertIsNone(PLACES.lookup_coords_in_memory(location))
                    self.assertEqual((34.05, -118.24), PLACES.geocode_location(location))
                    geocode.assert_called_once_with(location)

    def test_free_text_radius_filters_before_ranking_without_rounding(self):
        import math

        def place(name, meters):
            return {"id": name, "location": {"latitude": math.degrees(meters / 6371000), "longitude": 0}}

        inside = [place("center", 0), place("inside", 499.9)]
        outside = [place("outside", 500.1), place("far", 111195), {"id": "unknown"}]
        with patch.object(PLACES, "GOOGLE_PLACES_API_KEY", "fixture"), \
                patch.object(PLACES, "geocode_location", return_value=(0, 0)), \
                patch.object(PLACES, "_places_request", return_value={"places": outside + inside}) as request, \
                patch.object(PLACES, "_rank_places", wraps=PLACES._rank_places) as rank:
            result = PLACES.search_nearby_places("vegan restaurant", "fixture", 500)
        self.assertEqual(PLACES.PLACES_TEXT_URL, request.call_args.args[0])
        self.assertEqual(inside, rank.call_args.args[0])
        rows = result["data"]["results"][0]["response"]["data"]["places"]
        self.assertEqual(["center", "inside"], [row["id"] for row in rows])
        self.assertEqual(2, result["data"]["total_count"])

    def test_memory_coordinates_are_scoped_to_the_matching_section(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(PLACES, "WORKSPACE_DIR", tmp):
            Path(tmp, "MEMORY.md").write_text("# Hanoi\nCoordinates: 21.0285, 105.8542\n\n# London\nCoordinates: 51.5074, -0.1278\n", encoding="utf-8")
            self.assertEqual((51.5074, -0.1278), PLACES.lookup_coords_in_memory("London"))

    def test_free_text_query_and_api_error_are_truthful(self):
        self.assertIsNone(PLACES.get_place_type("vegan restaurant"))
        with patch.dict(PLACES.__dict__, {"GOOGLE_PLACES_API_KEY": "fixture"}), \
                patch.object(PLACES, "geocode_location", return_value=(0, 0)), \
                patch.object(PLACES, "_places_request", side_effect=OSError("quota")):
            result = PLACES.search_nearby_places("cafe", "fixture")
        self.assertFalse(result["successful"])
        self.assertIn("quota", result["error"])
        self.assertFalse(PLACES.search_nearby_places("cafe", "fixture", 0)["successful"])


class LumaTests(unittest.TestCase):
    def test_current_routes_and_payload_names_are_used(self):
        calls = []
        with patch.object(LUMA, "api_get", side_effect=lambda path, params=None: calls.append((path, params)) or {}), \
                contextlib.redirect_stdout(io.StringIO()):
            LUMA.cmd_get_self(None)
            LUMA.cmd_get_calendar(None)
            LUMA.cmd_get_event(type("Args", (), {"api_id": "evt-1"})())
            LUMA.cmd_get_guests(type("Args", (), {"event_api_id": "evt-1", "pagination_cursor": None})())
        self.assertEqual("/v1/api-keys/get-self", calls[0][0])
        self.assertEqual("/v1/calendars/get", calls[1][0])
        self.assertEqual(("/v1/events/get", {"event_id": "evt-1"}), calls[2])
        self.assertEqual(("/v1/events/guests/list", {"event_id": "evt-1"}), calls[3])

    def test_get_self_uses_api_key_endpoint_over_http(self):
        key_self = {"id": "apik-1", "scope": {"type": "calendar", "calendar": {"id": "cal-1"}}}
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(key_self).encode()
        with patch.dict(os.environ, {"LUMA_API_KEY": "fixture"}), \
                patch("urllib.request.urlopen", return_value=response) as urlopen, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            LUMA.cmd_get_self(None)
        request = urlopen.call_args[0][0]
        self.assertEqual("https://public-api.luma.com/v1/api-keys/get-self", request.full_url)
        self.assertEqual("fixture", request.get_header("X-luma-api-key"))
        self.assertEqual(key_self, json.loads(output.getvalue()))

    def test_event_id_prefers_id_and_falls_back_to_api_id(self):
        self.assertEqual("evt-new", LUMA.event_id({"id": "evt-new", "api_id": "evt-old"}))
        self.assertEqual("evt-old", LUMA.event_id({"api_id": "evt-old"}))
        self.assertEqual("evt-nested", LUMA.event_id({"event": {"api_id": "evt-nested"}}))
        self.assertIsNone(LUMA.event_id({"name": "no id"}))
        self.assertIsNone(LUMA.event_id(None))

    def run_cmd(self, func, args, fake):
        target = "api_post" if func is LUMA.cmd_create_event else "api_get"
        with patch.object(LUMA, target, return_value=fake), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            func(args)
        return json.loads(output.getvalue())

    def test_event_outputs_always_carry_id(self):
        listed = self.run_cmd(
            LUMA.cmd_list_events,
            type("Args", (), {"after": None, "before": None, "pagination_cursor": None})(),
            {"entries": [{"id": "evt-1"}, {"api_id": "evt-2"}, {"event": {"api_id": "evt-3"}}], "has_more": False},
        )
        self.assertEqual(["evt-1", "evt-2", "evt-3"], [entry["id"] for entry in listed["entries"]])
        self.assertEqual("evt-2", listed["entries"][1]["api_id"])
        got = self.run_cmd(LUMA.cmd_get_event, type("Args", (), {"api_id": "evt-4"})(), {"api_id": "evt-4"})
        self.assertEqual("evt-4", got["id"])
        created = self.run_cmd(
            LUMA.cmd_create_event,
            type("Args", (), {"name": "n", "start_at": "s", "timezone": "UTC", "end_at": None,
                              "description": "**hi**", "geo_address_json": None, "url": None})(),
            {"id": "evt-5"},
        )
        self.assertEqual({"id": "evt-5"}, created)

    def test_create_event_sends_markdown_description(self):
        with patch.object(LUMA, "api_post", return_value={"id": "evt-6"}) as post, \
                contextlib.redirect_stdout(io.StringIO()):
            LUMA.cmd_create_event(type("Args", (), {
                "name": "n", "start_at": "s", "timezone": "UTC", "end_at": None, "description": "**hi**",
                "geo_address_json": '{"type":"lookup","query":"Da Nang"}', "url": "builder-night",
            })())
        path, body = post.call_args[0]
        self.assertEqual("/v1/events/create", path)
        self.assertEqual("**hi**", body["description_md"])
        self.assertNotIn("description", body)
        self.assertEqual({"type": "lookup", "query": "Da Nang"}, body["geo_address_json"])
        self.assertEqual("builder-night", body["slug"])

    def test_transport_errors_are_json(self):
        with patch.dict(os.environ, {"LUMA_API_KEY": "fixture"}), \
                patch("urllib.request.urlopen", side_effect=OSError("offline")), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as raised:
                LUMA.api_get("/v1/api-keys/get-self")
        self.assertEqual(1, raised.exception.code)
        self.assertEqual("offline", json.loads(output.getvalue())["error"]["error"])


@unittest.skipUnless(WORKBOOK.HAVE_OPENPYXL, "openpyxl is an optional workbook dependency")
class WorkbookTests(unittest.TestCase):
    def test_empty_containers_are_tbd_and_false_zero_survive(self):
        from openpyxl import Workbook
        ws = Workbook().active
        for row, (value, expected) in enumerate(
            (([], "TBD"), ({}, "TBD"), (None, "TBD"), ("", "TBD"), (False, False), (0, 0)), 1
        ):
            with self.subTest(value=value):
                WORKBOOK.pair(ws, row, "Answer", value)
                self.assertEqual(expected, ws.cell(row, 2).value)
                self.assertIs(type(expected), type(ws.cell(row, 2).value))

    def test_false_answer_is_not_tbd(self):
        from openpyxl import Workbook
        wb = Workbook()
        WORKBOOK.pair(wb.active, 1, "Decision maker?", False)
        self.assertFalse(wb.active["B1"].value)

    def test_missing_scores_are_blank_and_unranked(self):
        from openpyxl import Workbook
        wb = Workbook()
        wb.remove(wb.active)
        WORKBOOK.tab_decision_matrix(wb, {"decision_matrix": {"factors": [{"name": "Pain", "weight": 100}], "ideas": [{"name": "Idea"}]}})
        ws = wb["Decision Matrix"]
        self.assertIsNone(ws["B6"].value)
        self.assertIn('IF(COUNT', ws["D6"].value)
        self.assertIn('IF(D6=""', ws["E6"].value)


if __name__ == "__main__":
    unittest.main()
