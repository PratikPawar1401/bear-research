"""Scan the pinned lock targets with Syft and record scan provenance."""

import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = json.loads((ROOT / "data" / "sample.json").read_text())


def main():
    version = subprocess.run(["syft", "version"], check=True, capture_output=True, text=True).stdout
    out = ROOT / "data" / "raw" / "syft"
    out.mkdir(parents=True, exist_ok=True)
    syft_env = os.environ.copy()
    # Keep unused Go/Maven cache defaults from embedding a machine's home path.
    syft_env["SYFT_GOLANG_LOCAL_MOD_CACHE_DIR"] = ".cache/go-mod"
    syft_env["SYFT_JAVA_MAVEN_LOCAL_REPOSITORY_DIR"] = ".cache/m2"
    for item in SAMPLE:
        ident = item["id"]
        target = ROOT / "data" / "targets" / ident
        lock = target / ("uv.lock" if item["ecosystem"] == "PyPI" else "package-lock.json")
        if not lock.is_file():
            raise FileNotFoundError(lock)
        output = out / f"{ident}.json"
        relative_target = target.relative_to(ROOT)
        subprocess.run(["syft", f"dir:{relative_target}", "-o", f"syft-json={output}", "--quiet"], check=True, cwd=ROOT, env=syft_env)
        data = json.loads(output.read_text())
        meta = {"scanned_at_utc": datetime.now(timezone.utc).isoformat(), "syft_version_output": version.strip(),
                "target": str(target.relative_to(ROOT)), "lockfile": str(lock.relative_to(ROOT)),
                "lockfile_sha256": hashlib.sha256(lock.read_bytes()).hexdigest(),
                "artifact_count": len(data.get("artifacts", [])),
                "relationship_count": len(data.get("artifactRelationships", []))}
        (out / f"{ident}.meta.json").write_text(json.dumps(meta, indent=2) + "\n")
        print(ident, meta["artifact_count"], "artifacts")


if __name__ == "__main__":
    main()
