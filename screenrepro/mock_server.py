"""A stand-in for the Elicit API, for rehearsals and tests. It never contacts Elicit.

Everything it returns is invented: fake papers with made-up inclusion
probabilities. The JSON shapes follow the API reference as read on 2026-11-11.

With replay=True it also does what the pilot saw Elicit do: it stores its
answer to a request and returns the stored answer when the same search, or a
review with the same question and criteria, arrives again.
The CSV export layout is a guess, because the reference does not describe it;
the real layout will be learned from the first real export.

Run it by hand with:  python -m screenrepro.mock_server --port 8765
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import random
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .elicit import MOCK_KEY, canonical_json
from .versions import text_key


class MockState:
    def __init__(self, seed=0, n_papers=400, api_key=MOCK_KEY, polls_before_done=2, replay=False):
        self.rng = random.Random(seed)
        self.replay = replay              # store answers and replay them, as Elicit was seen to do
        self.stored = {}
        self.replays_served = 0
        self.api_key = api_key
        self.polls_before_done = polls_before_done
        self.period = "A"                 # set to "B" to switch the drift below on
        self.screening_factor_b = 1.0     # multiplies screening probabilities in period B
        self.lock = threading.Lock()
        self.sessions = {}
        self.percent_used = 3.0
        self.fail_next = []               # [(method, path fragment, status)], used once each
        self.export_requests_with_auth = 0
        self.requests = []                # (method, path) in arrival order
        pool = random.Random(1234)        # the paper pool does not depend on the seed
        self.papers = []
        for i in range(n_papers):
            if i < 30:      # near-certain
                p_search, p_include = 0.98, 0.95
            elif i < 60:    # borderline
                p_search, p_include = pool.uniform(0.3, 0.9), pool.uniform(0.2, 0.8)
            else:           # rare strays
                p_search, p_include = 0.03, 0.02
            self.papers.append({
                "elicitId": f"mock-{i:04d}", "title": f"Mock paper {i:04d}",
                "authors": ["A. Nobody"], "year": 2005 + i % 17,
                "abstract": "Invented abstract for rehearsal.",
                "doi": None if i % 7 == 3 else f"10.9999/mock.{i:04d}", "pmid": None,
                "venue": "Journal of Rehearsals", "citedByCount": 0, "urls": [],
                "studyTypeTags": [], "journalQuartile": None, "fullTextUrl": None,
                "_p_search": p_search, "_p_include": p_include, "_i": i,
            })

    # -- behaviour --------------------------------------------------------
    def search(self, mode, max_results):
        if mode == "keyword":            # deterministic, like a Boolean database query
            hits = self.papers[:150]
        else:
            hits = [p for p in self.papers if self.rng.random() < p["_p_search"]]
            hits.sort(key=lambda p: -(p["_p_search"] + self.rng.gauss(0, 0.05)))
        return hits[:max_results]

    def screen(self, candidates):
        factor = self.screening_factor_b if self.period == "B" else 1.0
        return [(p, self.rng.random() < p["_p_include"] * factor) for p in candidates]


def _public(paper):
    return {k: v for k, v in paper.items() if not k.startswith("_")}


def _csv(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def make_handler(state):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _reply(self, status, payload, content_type="application/json"):
            raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Mock-Elicit", "1")
            self.end_headers()
            self.wfile.write(raw)

        def _body(self):
            length = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(length) or b"{}")

        def _injected(self, method):
            with state.lock:
                state.requests.append((method, self.path))
                for i, (m, fragment, status) in enumerate(state.fail_next):
                    if m == method and fragment in self.path:
                        state.fail_next.pop(i)
                        return status
            return None

        def _authorised(self):
            return self.headers.get("Authorization") == f"Bearer {state.api_key}"

        def _origin(self):
            return f"http://{self.headers.get('Host')}"

        def do_GET(self):
            status = self._injected("GET")
            if status:
                return self._reply(status, {"error": {"code": "injected", "message": "injected failure"}})
            if self.path.startswith("/exports/"):
                if self.headers.get("Authorization"):
                    with state.lock:
                        state.export_requests_with_auth += 1
                    return self._reply(400, {"error": "exports must be fetched without the API key"})
                _, _, session_id, name = self.path.split("/")
                session = state.sessions.get(session_id)
                if not session or name not in session["exports"]:
                    return self._reply(404, {"error": "no such export"})
                return self._reply(200, session["exports"][name], "text/csv")
            if not self._authorised():
                return self._reply(401, {"error": {"code": "unauthorized", "message": "bad key"}})
            if self.path == "/api/v2/usage":
                return self._reply(200, {
                    "hasUsageRemaining": True, "percentUsed": round(state.percent_used, 3),
                    "periodStart": "2026-11-01T00:00:00Z", "periodEnd": "2026-12-01T00:00:00Z",
                    "extraUsage": {"limitUsdCents": 10000, "spentUsdCents": 0}})
            if self.path.startswith("/api/v2/sessions/systematic-reviews/"):
                session_id = self.path.rsplit("/", 1)[1]
                session = state.sessions.get(session_id)
                if not session:
                    return self._reply(404, {"error": {"code": "not_found", "message": "no session"}})
                with state.lock:
                    session["polls"] += 1
                    polls = session["polls"]
                base = {"type": "systematic-review", "sessionId": session_id,
                        "url": f"{self._origin()}/review/{session_id}", "isPublic": False}
                if polls <= state.polls_before_done:
                    return self._reply(200, {**base, "status": "processing",
                                             "executionStage": "screening_abstract"})
                if polls == state.polls_before_done + 1:   # finished, exports not built yet
                    return self._reply(200, {**base, "status": "completed", "executionStage": "done",
                                             "exportsStatus": "generating", "data": {}})
                data = {stage: {"csv": f"{self._origin()}/exports/{session_id}/{stage}.csv",
                                "xlsx": f"{self._origin()}/exports/{session_id}/{stage}.xlsx"}
                        for stage in ("search", "screen") if f"{stage}.csv" in session["exports"]}
                return self._reply(200, {**base, "status": "completed", "executionStage": "done",
                                         "exportsStatus": "ready", "dataFreshness": "fresh", "data": data})
            return self._reply(404, {"error": {"code": "not_found", "message": self.path}})

        def do_POST(self):
            body = self._body()
            status = self._injected("POST")
            if status:
                return self._reply(status, {"error": {"code": "injected", "message": "injected failure"}})
            if not self._authorised():
                return self._reply(401, {"error": {"code": "unauthorized", "message": "bad key"}})
            if self.path == "/api/v2/search/papers":
                with state.lock:
                    key = ("search", canonical_json(body))
                    if state.replay and key in state.stored:
                        hits = state.stored[key]
                        state.replays_served += 1
                    else:
                        hits = state.search(body.get("searchMode", "semantic"), int(body.get("maxResults", 10)))
                        state.stored[key] = hits
                        state.percent_used += 0.01
                return self._reply(200, {"papers": [_public(p) for p in hits], "warnings": []})
            if self.path == "/api/v2/sessions/systematic-reviews":
                with state.lock:
                    session_id = f"mock-session-{len(state.sessions) + 1:04d}"
                    searches = body.get("searches") or [{"query": body.get("researchQuestion")}]
                    key = ("review", text_key(body), canonical_json(searches))
                    if state.replay and key in state.stored:
                        exports = state.stored[key]
                        state.replays_served += 1
                    else:
                        first = searches[0]
                        candidates = state.search(first.get("searchMode", "semantic"),
                                                  int(first.get("maxResults", 200)))
                        exports = {"search.csv": _csv(
                            ["Title", "Authors", "Year", "DOI"],
                            [[p["title"], "A. Nobody", p["year"], p["doi"] or ""] for p in candidates])}
                        if "abstractScreening" in body:
                            decided = state.screen(candidates)
                            exports["screen.csv"] = _csv(
                                ["Title", "Authors", "Year", "DOI", "Screening decision", "Screening score"],
                                [[p["title"], "A. Nobody", p["year"], p["doi"] or "",
                                  "Include" if keep else "Exclude", round(p["_p_include"], 2)]
                                 for p, keep in decided])
                        state.stored[key] = exports
                        state.percent_used += 0.4
                    state.sessions[session_id] = {"polls": 0, "exports": exports}
                depth = (body.get("abstractScreening") or {}).get("depth", "thorough")
                return self._reply(202, {
                    "type": "systematic-review", "sessionId": session_id, "status": "processing",
                    "url": f"{self._origin()}/review/{session_id}", "isPublic": False,
                    "settings": {"abstractScreeningDepth": depth, "fulltextScreeningDepth": None,
                                 "useFigures": False},
                    "links": {"self": f"{self._origin()}/api/v2/sessions/systematic-reviews/{session_id}",
                              "resume": f"{self._origin()}/api/v2/sessions/systematic-reviews/{session_id}/resume"}})
            return self._reply(404, {"error": {"code": "not_found", "message": self.path}})

    return Handler


def start_mock(state=None, port=0):
    """Start the stand-in on 127.0.0.1. Returns (server, base_url, state)."""
    state = state or MockState()
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(state))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/api/v2", state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--period", choices=["A", "B"], default="A")
    parser.add_argument("--screening-factor-b", type=float, default=0.7)
    parser.add_argument("--replay", action="store_true", help="store answers and replay them, as Elicit does")
    args = parser.parse_args()
    st = MockState(replay=args.replay)
    st.period, st.screening_factor_b = args.period, args.screening_factor_b
    srv, url, _ = start_mock(st, args.port)
    print(f"Stand-in running. In another terminal:  export ELICIT_BASE_URL={url}")
    print("Press Ctrl+C to stop.")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()
