import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro.elicit import ElicitClient  # noqa: E402
from screenrepro.mock_server import MockState, start_mock  # noqa: E402

SECRET = "elk_live_TESTSECRET123"

FAST = {"min_request_interval_s": 0, "pause_between_runs_s": 0, "poll_interval_s": 0, "max_wait_min": 1,
        "export_settle_s": 0, "export_attempts": 5}


def no_sleep(_seconds):
    return None


def local_session():
    session = requests.Session()
    session.trust_env = False
    return session


@pytest.fixture
def mock():
    state = MockState(seed=1, api_key=SECRET)
    server, base_url, _ = start_mock(state)
    yield state, base_url
    server.shutdown()


@pytest.fixture
def client(mock):
    state, base_url = mock
    return ElicitClient(SECRET, base_url=base_url, session=local_session(), min_interval_s=0, sleep=no_sleep)


@pytest.fixture
def cfg():
    criteria = [{"name": "Invented", "instructions": "Invented."}]
    return {
        "phase": "test", "_sha256": "0" * 64, "timing": dict(FAST),
        "limits": {"max_runs_per_invocation": 5},
        "arms": {
            "search_semantic": {"kind": "search", "body": {"query": "q", "searchMode": "semantic",
                                                           "maxResults": 300}},
            "search_keyword": {"kind": "search", "body": {"query": "q", "corpus": "pubmed",
                                                          "searchMode": "keyword", "maxResults": 300}},
            "review": {"kind": "review", "body": {
                "researchQuestion": "q",
                "searches": [{"query": "q", "corpus": "pubmed", "searchMode": "keyword", "maxResults": 300}],
                "abstractScreening": {"depth": "thorough", "criteria": criteria}}},
        },
    }
