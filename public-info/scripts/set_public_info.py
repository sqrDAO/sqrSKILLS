#!/usr/bin/env python3
"""
Replace the agent's stored public info on the YouAI backend.

Public info is the text the agent's public version (web chat, Messenger) tells
anyone. This script replaces the whole text with the one argument it is given:
one PUT request that carries only `public_info`. It changes no other setting,
reads no file and no stdin, and writes nothing locally. The new text is an
argument on purpose: whoever approves the command sees exactly what will be
published.

Set by the YouAI runtime (both required):
    .youai-backend.json      in the skills folder this skill is installed in, read-only:
                             {"api_url": backend base URL, "twin_id": the Twin's ID}
    OPENCLAW_GATEWAY_TOKEN   environment: the Twin's secret token, sent as the bearer
                             credential to that api_url

Usage:
    python3 set_public_info.py '<full new text>'
    python3 set_public_info.py -- '<full new text that starts with a dash>'
    python3 set_public_info.py --clear

Output:
    One JSON object on stdout, exit 0:
    {"success": true, "public_info": "...", "length": 71, "max_length": 4000,
     "queued": true, "updated_at": "2026-12-05T10:00:00+00:00"}

    `queued` false means the text is stored but reaches the public version at
    the Twin's next restart.

    On failure: {"error": "..."} on stdout, a diagnostic on stderr, exit 1.
    Nothing was changed, unless the error says the write may have been stored
    (the request went out and the backend's answer was lost or unusable).
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MAX_LENGTH = 4000  # YouAI's cap on public info, in characters; the backend enforces it too
TIMEOUT_SECONDS = 15

# Written by YouAI into the skills folder, which it mounts read-only. Found from this
# file's own path, never from the environment: a caller can override a variable without
# the approval prompt showing it, and the token would go to that address.
BACKEND_FILE = Path(__file__).resolve().parents[2] / ".youai-backend.json"

MAYBE_STORED = "; the write may have been stored: run get_public_info.py to check"

# Characters a reader cannot see, or that reorder what they see. The text is approved by a
# person reading the command line, so what they read must be what gets published.
BIDI_CONTROLS = {0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)}
INVISIBLE = {0x00AD, 0x200B, 0x200C, 0x200D, 0x2028, 0x2029, 0x2060, 0xFEFF}
EMOJI_FLOOR = 0x2190  # U+200D is kept only between two characters at or above this

USAGE = ("usage: set_public_info.py '<full new text>' | set_public_info.py -- '<full new text>' "
         "| set_public_info.py --clear")


class PublicInfoError(RuntimeError):
    """The request could not be made, or the backend refused it."""


class _NoBackendRedirects(urllib.request.HTTPRedirectHandler):
    """Never forward the gateway credential beyond the configured endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _endpoint() -> tuple:
    """(URL, token) for this Twin's public-info endpoint: the address from BACKEND_FILE,
    the token from the environment."""
    try:
        backend = json.loads(BACKEND_FILE.read_text(encoding="utf-8"))
        api_url, twin_id = backend["api_url"].strip().rstrip("/"), backend["twin_id"].strip()
    except FileNotFoundError:
        raise PublicInfoError(f"{BACKEND_FILE.name} not found; public info is a YouAI feature and "
                              "needs the YouAI backend (restart the Twin if this is one)") from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise PublicInfoError(f"{BACKEND_FILE.name} is unreadable or malformed") from None
    token = os.environ.get("OPENCLAW_GATEWAY_TOKEN", "").strip()
    if not token:
        raise PublicInfoError("OPENCLAW_GATEWAY_TOKEN not set; public info is a YouAI feature "
                              "and needs the YouAI backend")
    try:
        parts = urllib.parse.urlsplit(api_url)
        plain = (parts.scheme in ("http", "https") and bool(parts.hostname) and parts.port != 0
                 and "@" not in parts.netloc and "?" not in api_url and "#" not in api_url
                 and re.fullmatch(r"[\x21-\x7e]+", api_url) is not None)
    except ValueError:
        plain = False
    if not plain:
        raise PublicInfoError("the backend api_url must be a plain http(s) base URL: a host and an optional "
                              "path, with no credentials, query or fragment")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", twin_id):
        raise PublicInfoError("the backend twin_id is malformed")
    if not re.fullmatch(r"[\x21-\x7e]+", token):
        # Checked here so no library error can ever quote a malformed header value.
        raise PublicInfoError("OPENCLAW_GATEWAY_TOKEN is malformed")
    return f"{api_url}/api/twins/{twin_id}/public-info", token


def _open(req: urllib.request.Request, token: str) -> dict:
    """Send one request to the backend and return its JSON object.

    No proxy from the environment and no redirects: the request, and the token in it,
    go to BACKEND_FILE's api_url and nowhere else. Once the request has gone out, an error that
    does not prove the backend refused it says the write may have been stored."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoBackendRedirects())
    try:
        with opener.open(req, timeout=TIMEOUT_SECONDS) as resp:
            body = resp.read()
    except urllib.error.HTTPError as e:
        retry_after = (e.headers.get("Retry-After") or "").strip() if e.headers else ""
        e.close()
        if 300 <= e.code < 400:
            raise PublicInfoError(f"YouAI backend redirect refused (HTTP {e.code}); "
                                  "the configured address is not the final endpoint") from None
        if e.code in (401, 403):
            raise PublicInfoError(f"YouAI backend rejected OPENCLAW_GATEWAY_TOKEN (HTTP {e.code})") from None
        if e.code == 404:
            raise PublicInfoError("YouAI backend has no such Twin or endpoint (HTTP 404)") from None
        if e.code == 422:
            raise PublicInfoError("YouAI backend refused the text (HTTP 422): "
                                  f"it must be at most {MAX_LENGTH} characters") from None
        if e.code == 429:
            wait = f"; retry after {retry_after} seconds" if retry_after.isdigit() else ""
            raise PublicInfoError(f"rate limit reached (HTTP 429){wait}") from None
        raise PublicInfoError(f"YouAI backend returned HTTP {e.code}{MAYBE_STORED}") from None
    except Exception as e:
        raise PublicInfoError(f"could not reach the YouAI backend: {e}".replace(token, "***")
                              + MAYBE_STORED) from None
    try:
        data = json.loads(body)
    except ValueError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("public_info"), str):
        raise PublicInfoError("unexpected response from the YouAI backend" + MAYBE_STORED)
    return data


def _refuse_unseen_characters(text: str) -> None:
    """Refuse control, bidirectional and invisible characters (line breaks and tabs are fine).

    U+200D (zero-width joiner) is kept only inside an emoji sequence, where it joins two
    symbols into one visible emoji; anywhere else it is refused like the others."""
    for index, char in enumerate(text):
        code = ord(char)
        if char in "\n\t":
            continue
        if code < 0x20 or 0x7F <= code <= 0x9F:
            kind = "a control character"
        elif code in BIDI_CONTROLS:
            kind = "a text-direction control character"
        elif code == 0x200D and 0 < index < len(text) - 1 and all(
                ord(near) >= EMOJI_FLOOR and ord(near) not in BIDI_CONTROLS | INVISIBLE
                for near in (text[index - 1], text[index + 1])):
            continue
        elif code in INVISIBLE:
            kind = "an invisible character"
        else:
            continue
        raise PublicInfoError(f"the new text contains {kind}, U+{code:04X}, at character {index + 1}; "
                              "nothing was changed. Remove it and confirm the text again")


def parse_args(argv: list) -> str:
    """The full new text ("" to clear). Exactly one value; nothing else is accepted."""
    if argv == ["--clear"]:
        return ""
    if len(argv) == 2 and argv[0] == "--":
        text = argv[1]
    elif len(argv) == 1 and not argv[0].startswith("--"):
        text = argv[0]
    else:
        raise PublicInfoError(USAGE)
    try:
        text.encode("utf-8")
    except UnicodeError:
        raise PublicInfoError("the new text is not valid UTF-8; nothing was changed") from None
    text = text.strip()
    _refuse_unseen_characters(text)
    if not text:
        raise PublicInfoError("the new text is empty; to remove all public info run "
                              "set_public_info.py --clear")
    if len(text) > MAX_LENGTH:
        raise PublicInfoError(f"the new text is {len(text)} characters; public info can be at most "
                              f"{MAX_LENGTH}. Nothing was changed; shorten it and confirm it again")
    return text


def set_public_info(text: str) -> dict:
    """Replace the stored public info with `text` (already validated by parse_args)."""
    url, token = _endpoint()
    req = urllib.request.Request(
        url,
        data=json.dumps({"public_info": text}).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="PUT",
    )
    data = _open(req, token)
    stored = data["public_info"]
    if stored != text:
        raise PublicInfoError("the YouAI backend accepted the write but answered with a different text "
                              "than the one sent; run get_public_info.py to see what is stored")
    return {
        "success": True,
        "public_info": stored,
        "length": len(stored),
        "max_length": data.get("max_length", MAX_LENGTH),
        "queued": data.get("queued"),
        "updated_at": data.get("updated_at"),
    }


def _finish(result: dict) -> int:
    """Print the one JSON result; exit status 1 when it is an error."""
    if "error" in result:
        print(f"Error: {result['error']}", file=sys.stderr)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 1 if "error" in result else 0


def main(argv: list) -> int:
    try:
        return _finish(set_public_info(parse_args(argv)))
    except PublicInfoError as e:
        return _finish({"error": str(e)})


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
