"""Save a published OpenSSF Scorecard result without altering the raw response."""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


REPOSITORY = re.compile(r"^github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)$")
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "raw" / "scorecard"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", help="Repository identifier, e.g. github.com/psf/requests")
    args = parser.parse_args()
    match = REPOSITORY.fullmatch(args.repository)
    if not match:
        parser.error("repository must have the form github.com/owner/repo")

    owner, repo = match.groups()
    source_url = f"https://api.scorecard.dev/projects/github.com/{owner}/{repo}"
    request = Request(source_url, headers={"Accept": "application/json", "User-Agent": "bear-research/0.1"})
    try:
        with urlopen(request, timeout=20) as response:
            raw = response.read()
            retrieved_at = datetime.now(timezone.utc).isoformat()
    except (HTTPError, URLError, TimeoutError) as error:
        print(f"Scorecard request failed: {error}", file=sys.stderr)
        return 1

    try:
        result = json.loads(raw)
        if not isinstance(result, dict) or result.get("repo", {}).get("name") != args.repository:
            raise ValueError("response repository does not match the requested repository")
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, AttributeError) as error:
        print(f"Scorecard response validation failed: {error}", file=sys.stderr)
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = f"{owner.lower()}-{repo.lower()}"
    raw_path = OUTPUT_DIR / f"{stem}.json"
    metadata_path = OUTPUT_DIR / f"{stem}.meta.json"
    raw_path.write_bytes(raw)
    metadata_path.write_text(
        json.dumps({"source_url": source_url, "retrieved_at_utc": retrieved_at}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Saved {raw_path.relative_to(OUTPUT_DIR.parents[2])}")
    print(f"Scorecard date: {result.get('date', 'missing')}; score: {result.get('score', 'missing')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
