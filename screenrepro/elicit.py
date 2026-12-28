"""A thin client for the Elicit API (v2).

Written against the public reference at https://docs.elicit.com/ as read on
2026-11-11. Only the endpoints the study needs are covered.

Safeguards (Elicit API Terms, section 3.3 asks for these):
  * requests are spaced at least `min_interval_s` apart, far below the
    documented limit of 100 requests per minute
  * a POST is never repeated automatically, because repeating one could start
    a second review and spend usage twice
  * a rate-limit reply (HTTP 429) is never retried
  * the key is sent only to the host it belongs to, and is never printed or
    written to disk by this module
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import requests

BASE_URL = "https://elicit.com/api/v2"
DONE_STATUSES = {"completed", "failed", "pausedForInsufficientQuota"}
MOCK_KEY = "mock-key"


class ElicitError(RuntimeError):
    """Elicit answered with an HTTP error."""

    def __init__(self, status, body, url):
        self.status, self.body, self.url = status, body, url
        super().__init__(f"Elicit returned HTTP {status} for {url}: {body[:300]}")


class ElicitNetworkError(RuntimeError):
    """No answer arrived. For a POST, the request may still have been received."""

    def __init__(self, method, url, cause):
        self.method, self.url, self.cause = method, url, cause
        super().__init__(f"no answer to {method} {url} ({type(cause).__name__})")


@dataclass
class Reply:
    status: int
    headers: dict
    raw: bytes

    def json(self):
        return json.loads(self.raw.decode("utf-8"))


def canonical_json(obj):
    """One fixed byte representation of a request, so its hash is stable."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def load_api_key(repo_root="."):
    """Read the key from the environment or from a local .env file."""
    key = os.environ.get("ELICIT_API_KEY", "").strip()
    env_file = Path(repo_root) / ".env"
    if not key and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("ELICIT_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        raise SystemExit(
            "No API key found. Copy .env.example to .env and put your key after "
            "ELICIT_API_KEY= (the .env file is ignored by git and stays on this computer)."
        )
    return key


class ElicitClient:
    def __init__(self, api_key, base_url=BASE_URL, session=None, min_interval_s=1.5,
                 timeout_s=300, sleep=time.sleep, clock=time.monotonic):
        self._key = api_key
        self.base_url = base_url.rstrip("/")
        parts = urlsplit(self.base_url)
        self._host = parts.netloc
        self._origin = f"{parts.scheme}://{parts.netloc}"
        self.session = session or requests.Session()
        self.min_interval_s = min_interval_s
        self.timeout_s = timeout_s
        self._sleep, self._clock = sleep, clock
        self._last_request = None
        self.n_requests = 0

    # -- plumbing ---------------------------------------------------------
    def _pace(self):
        if self._last_request is not None:
            wait = self.min_interval_s - (self._clock() - self._last_request)
            if wait > 0:
                self._sleep(wait)
        self._last_request = self._clock()

    def _url(self, path_or_url):
        """Accept a full URL, a path from the site root ("/api/v2/..."), or a
        path relative to the API base ("usage")."""
        if path_or_url.startswith(("http://", "https://")):
            return path_or_url
        if path_or_url.startswith("/"):
            return self._origin + path_or_url
        return f"{self.base_url}/{path_or_url}"

    def _send(self, method, url, headers, data, retries):
        """One request, with retries for reads only."""
        attempt = 0
        while True:
            self._pace()
            self.n_requests += 1
            try:
                resp = self.session.request(method, url, headers=headers, data=data,
                                            timeout=self.timeout_s)
            except requests.RequestException as err:
                if attempt < retries:
                    attempt += 1
                    self._sleep(5 * attempt)
                    continue
                raise ElicitNetworkError(method, url, err) from err
            if resp.status_code >= 500 and attempt < retries:
                attempt += 1
                self._sleep(5 * attempt)
                continue
            return resp

    def _call(self, method, path_or_url, body=None, get_retries=2):
        url = self._url(path_or_url)
        if urlsplit(url).netloc != self._host:
            raise ValueError(f"refusing to send the API key to {urlsplit(url).netloc!r}; "
                             f"it belongs to {self._host!r}")
        headers = {"Authorization": f"Bearer {self._key}", "Accept": "application/json"}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = canonical_json(body)
        resp = self._send(method, url, headers, data, get_retries if method == "GET" else 0)
        if resp.status_code >= 400:
            raise ElicitError(resp.status_code, resp.text, url)
        return Reply(resp.status_code, dict(resp.headers), resp.content)

    # -- endpoints --------------------------------------------------------
    def usage(self):
        return self._call("GET", "usage")

    def search_papers(self, body):
        return self._call("POST", "search/papers", body)

    def start_review(self, body):
        return self._call("POST", "sessions/systematic-reviews", body)

    def get_review(self, self_url):
        """Poll a review. `self_url` is links.self from the create reply."""
        return self._call("GET", self_url)

    def download(self, presigned_url):
        """Fetch an export. Presigned URLs carry their own credentials, so the
        API key is deliberately not sent."""
        resp = self._send("GET", presigned_url, {}, None, 2)
        if resp.status_code >= 400:
            raise ElicitError(resp.status_code, resp.text, "export download")
        return resp.content


def make_client(repo_root=".", min_interval_s=1.5, log=print):
    """Client for the real API, or for a local stand-in when ELICIT_BASE_URL is set.

    When the base URL is not Elicit's, the real key is never loaded.
    """
    base_url = os.environ.get("ELICIT_BASE_URL", "").strip() or BASE_URL
    if base_url.rstrip("/") != BASE_URL:
        log(f"REHEARSAL MODE: talking to {base_url}, not to Elicit. No real key is used.")
        session = requests.Session()
        session.trust_env = False
        return ElicitClient(MOCK_KEY, base_url=base_url, session=session, min_interval_s=min_interval_s)
    return ElicitClient(load_api_key(repo_root), min_interval_s=min_interval_s)
