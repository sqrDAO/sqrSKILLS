#!/usr/bin/env python3
"""
Read the agent's stored public info from the YouAI backend.

Public info is the text the agent's public version (web chat, Messenger) tells
anyone. This script only reads it: one GET request, no arguments, no writes.

Environment (all required):
    YOUAI_API_URL            YouAI backend base URL
    YOUAI_TWIN_ID            the agent's Twin ID
    OPENCLAW_GATEWAY_TOKEN   the Twin's secret token, sent as the bearer credential

Usage:
    python3 get_public_info.py

Output:
    One JSON object on stdout, exit 0:
    {"public_info": "...", "length": 71, "max_length": 4000,
     "updated_by": "owner", "updated_at": "2026-12-05T10:00:00+00:00"}

    On failure: {"error": "..."} on stdout, a diagnostic on stderr, exit 1.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

MAX_LENGTH = 4000  # YouAI's cap; used only when the backend's answer omits it
TIMEOUT_SECONDS = 15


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
    try:
        parts = urllib.parse.urlsplit(api_url)
        plain = (parts.scheme in ("http", "https") and bool(parts.hostname) and parts.port != 0
                 and "@" not in parts.netloc and "?" not in api_url and "#" not in api_url
                 and re.fullmatch(r"[\x21-\x7e]+", api_url) is not None)
    except ValueError:
        plain = False
    if not plain:
        raise PublicInfoError("YOUAI_API_URL must be a plain http(s) base URL: a host and an optional "
                              "path, with no credentials, query or fragment")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", twin_id):
        raise PublicInfoError("YOUAI_TWIN_ID is malformed")
    if not re.fullmatch(r"[\x21-\x7e]+", token):
        # Checked here so no library error can ever quote a malformed header value.
        raise PublicInfoError("OPENCLAW_GATEWAY_TOKEN is malformed")
    return f"{api_url}/api/twins/{twin_id}/public-info", token


def _open(req: urllib.request.Request, token: str) -> dict:
    """Send one request to the backend and return its JSON object.

    No proxy from the environment and no redirects: the request, and the token in it,
    go to YOUAI_API_URL and nowhere else."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoBackendRedirects())
    try:
        with opener.open(req, timeout=TIMEOUT_SECONDS) as resp:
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


def get_public_info() -> dict:
    url, token = _endpoint()
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"}, method="GET")
    data = _open(req, token)
    text = data["public_info"]
    return {
        "public_info": text,
        "length": len(text),
        "max_length": data.get("max_length", MAX_LENGTH),
        "updated_by": data.get("updated_by"),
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
    if argv:
        return _finish({"error": "get_public_info.py takes no arguments"})
    try:
        return _finish(get_public_info())
    except PublicInfoError as e:
        return _finish({"error": str(e)})


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
