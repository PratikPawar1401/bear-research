"""Collect pinned registry, Scorecard, deps.dev, and OSV data for the pilot."""

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SAMPLE = json.loads((ROOT / "data" / "sample.json").read_text())


def fetch(url, payload=None):
    headers = {"Accept": "application/json", "User-Agent": "bear-research/0.1"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=payload, headers=headers)
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                raw = response.read()
                return json.loads(raw), raw, datetime.now(timezone.utc).isoformat()
        except (HTTPError, URLError, TimeoutError) as error:
            if attempt == 2 or isinstance(error, HTTPError) and error.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(2 ** attempt)


def save(path, obj, raw, retrieved, url):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    path.with_suffix(".meta.json").write_text(json.dumps({"url": url, "retrieved_at_utc": retrieved}, indent=2) + "\n")
    return obj


def main():
    failures = []
    graphs = {}
    for item in SAMPLE:
        ident = item["id"]
        name = quote(item["package"], safe="")
        version = quote(item["version"], safe="")
        eco = item["ecosystem"]
        registry = (f"https://pypi.org/pypi/{name}/{version}/json" if eco == "PyPI"
                    else f"https://registry.npmjs.org/{name}/{version}")
        scorecard = f"https://api.scorecard.dev/projects/{item['repository']}"
        graph = f"https://api.deps.dev/v3/systems/{eco.lower()}/packages/{name}/versions/{version}:dependencies"
        for kind, url in (("registry", registry), ("scorecard", scorecard), ("depsdev", graph)):
            try:
                obj, raw, retrieved = fetch(url)
                save(RAW / kind / f"{ident}.json", obj, raw, retrieved, url)
                if kind == "depsdev":
                    graphs[ident] = obj
                print(kind, ident, "ok")
            except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
                failures.append({"source": kind, "project": ident, "error": str(error)})
                print(kind, ident, "FAILED", error, file=sys.stderr)

    # Query each unique resolved dependency version once, excluding graph roots.
    packages = {}
    for ident, graph in graphs.items():
        for node in graph.get("nodes", [])[1:]:
            key = node.get("versionKey") or {}
            if key.get("system") not in ("NPM", "PYPI") or not key.get("name") or not key.get("version"):
                continue
            identity = (key["system"], key["name"], key["version"])
            packages.setdefault(identity, []).append(ident)
    identities = sorted(packages)
    # Small batches preserve the request/result index and make retries cheap.
    for batch_index, start in enumerate(range(0, len(identities), 100)):
        batch = identities[start:start + 100]
        queries = [{"package": {"ecosystem": "PyPI" if eco == "PYPI" else "npm", "name": name}, "version": version}
                   for eco, name, version in batch]
        payload = json.dumps({"queries": queries}).encode()
        base = RAW / "osv" / f"batch-{batch_index:02d}"
        base.parent.mkdir(parents=True, exist_ok=True)
        base.with_suffix(".request.json").write_bytes(payload)
        url = "https://api.osv.dev/v1/querybatch"
        try:
            obj, raw, retrieved = fetch(url, payload)
            if len(obj.get("results", [])) != len(queries):
                raise ValueError("OSV result count does not match input count")
            save(base.with_suffix(".response.json"), obj, raw, retrieved, url)
            print("osv", batch_index, len(batch), "ok")
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, ValueError) as error:
            failures.append({"source": "osv", "batch": batch_index, "error": str(error)})
            print("osv", batch_index, "FAILED", error, file=sys.stderr)
    (RAW / "collection-failures.json").write_text(json.dumps(failures, indent=2) + "\n")
    print("Unique dependency versions queried:", len(identities), "failures:", len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
