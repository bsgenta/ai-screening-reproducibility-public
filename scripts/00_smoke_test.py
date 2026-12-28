"""Check that the key works and Elicit can be reached.

By default this only reads your usage figures; it asks Elicit for no content.
Add --search to also run one three-result search.

    python scripts/00_smoke_test.py
    python scripts/00_smoke_test.py --search
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screenrepro.elicit import ElicitError, ElicitNetworkError, make_client  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--search", action="store_true", help="also run one three-result search")
    args = parser.parse_args(argv)

    client = make_client(ROOT)
    try:
        usage = client.usage().json()
    except ElicitNetworkError:
        print("Could not reach Elicit from this machine. Check the internet connection, or whether "
              "this environment is allowed to contact elicit.com.")
        return 2
    except ElicitError as err:
        hint = {401: "Elicit rejected the key. Check the key in .env.",
                403: "Your Elicit plan does not include API access.",
                429: "Elicit is rate-limiting this address. Wait five minutes."}.get(err.status, "")
        print(f"Elicit answered with HTTP {err.status}. {hint}")
        return 2

    print("Connected to Elicit.")
    print(f"  Usage this period: {usage.get('percentUsed')}% used "
          f"(period ends {usage.get('periodEnd')}); usage remaining: {usage.get('hasUsageRemaining')}")
    extra = usage.get("extraUsage")
    if extra:
        print(f"  Extra usage: ${extra.get('spentUsdCents', 0) / 100:.2f} spent of a "
              f"${extra.get('limitUsdCents', 0) / 100:.2f} limit")
    else:
        print("  Extra usage: not enabled (a long batch could pause when the monthly pool runs out)")

    if args.search:
        reply = client.search_papers({"query": "smart home technology for older adults", "maxResults": 3})
        papers = reply.json().get("papers", [])
        print(f"  Test search returned {len(papers)} papers:")
        for p in papers:
            print(f"    - {p.get('title')} ({p.get('year')})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
