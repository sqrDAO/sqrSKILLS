#!/usr/bin/env python3
"""
Replace the agent's stored public info on the YouAI backend.

Public info is the text the agent's public version (web chat, Messenger) tells
anyone. This script replaces the whole text with the one argument it is given:
one PUT request that carries only `public_info`. It changes no other setting,
reads no file and no stdin, and writes nothing locally. The new text is an
argument on purpose: whoever approves the command sees exactly what will be
published.

Environment (all required):
    YOUAI_API_URL            YouAI backend base URL
    YOUAI_TWIN_ID            the agent's Twin ID
    OPENCLAW_GATEWAY_TOKEN   the Twin's secret token, sent as the bearer credential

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
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

MAX_LENGTH = 4000  # YouAI's cap on public info, in characters; the backend enforces it too
TIMEOUT_SECONDS = 15

USAGE = ("usage: set_public_info.py '<full new text>' | set_public_info.py -- '<full new text>' "
         "| set_public_info.py --clear")


class PublicInfoError(RuntimeError):
    """The request could not be made, or the backend refused it."""


class _NoBackendRedirects(urllib.request.HTTPRedirectHandler):
    """Never forward the gateway credential beyond the configured endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _endpoint() -> tuple:
    """(URL, token) for this Twin's public-info endpoint, from the environment."""
    api_url = os.environ.get("YOUAI_API_URL", "").strip().rstrip("/")
    twin_id = os.environ.get("YOUAI_TWIN_ID", "").strip()
    token = os.environ.get("OPENCLAW_GATEWAY_TOKEN", "").strip()
    missing = [name for name, value in (("YOUAI_API_URL", api_url), ("YOUAI_TWIN_ID", twin_id),
                                        ("OPENCLAW_GATEWAY_TOKEN", token)) if not value]
    if missing:
        raise PublicInfoError(f"{', '.join(missing)} not set; public info is a YouAI feature "
                              "and needs the YouAI backend")
    if urllib.parse.urlsplit(api_url).scheme not in ("http", "https"):
        raise PublicInfoError("YOUAI_API_URL must be an http(s) URL")
    if not re.fullmatch(r"[\x21-\x7e]+", token):
        # Checked here so no library error can ever quote a malformed header value.
        raise PublicInfoError("OPENCLAW_GATEWAY_TOKEN is malformed")
    return f"{api_url}/api/twins/{urllib.parse.quote(twin_id, safe='')}/public-info", token


def _open(req: urllib.request.Request, token: str) -> dict:
    """Send one request to the backend and return its JSON object."""
    try:
        with urllib.request.build_opener(_NoBackendRedirects()).open(req, timeout=TIMEOUT_SECONDS) as resp:
            body = resp.read()
    except urllib.error.HTTPError as e:
        retry_after = (e.headers.get("Retry-After") or "").strip() if e.headers else ""
        e.close()
        if 300 <= e.code < 400:
            raise PublicInfoError(f"YouAI backend redirect refused (HTTP {e.code}); "
                                  "set YOUAI_API_URL to the final endpoint") from None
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
        raise PublicInfoError(f"YouAI backend returned HTTP {e.code}") from None
    except Exception as e:
        raise PublicInfoError(f"could not reach the YouAI backend: {e}".replace(token, "***")) from None
    try:
        data = json.loads(body)
    except ValueError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("public_info"), str):
        raise PublicInfoError("unexpected response from the YouAI backend")
    return data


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
