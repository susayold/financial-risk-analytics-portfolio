"""Verify the archived Block F release against Git objects without writing files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

from scripts.block_f_release_guard import ORIGINAL, PIN


ROOT = Path(__file__).resolve().parents[1]
INDEX = "block-f/BLOCK_F_PUBLIC_ARTIFACT_INDEX.csv"
MANIFEST = "block-f/BLOCK_F_RELEASE_MANIFEST.json"


def git(root, *args):
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True,
    ).stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory(index):
    reader = csv.DictReader(io.StringIO(index.decode("utf-8-sig")))
    if reader.fieldnames != ["path", "artifact_type", "public_safe", "size_bytes", "sha256"]:
        raise ValueError("Unexpected archived artifact index columns")
    result = {}
    for row in reader:
        name, size, expected = row["path"], row["size_bytes"], row["sha256"]
        path = PurePosixPath(name or ".")
        if (
            not name or name in result or path.is_absolute() or ".." in path.parts
            or path.as_posix() != name or "\\" in name or ":" in name
            or row["public_safe"] != "true" or not (size or "").isdigit()
            or not re.fullmatch(r"[0-9a-f]{64}", expected or "")
        ):
            raise ValueError(f"Invalid archived index entry: {name!r}")
        result[name] = (int(size), expected)
    if not result:
        raise ValueError("Archived artifact index is empty")
    return result


def resolve(root, ref):
    return git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def read_blob(root, commit, path):
    return git(root, "show", f"{commit}:{path}")


def verify_entries(root, commit, entries):
    missing, different = [], []
    for path, expected in entries.items():
        try:
            data = read_blob(root, commit, path)
        except subprocess.CalledProcessError:
            missing.append(path)
        else:
            if (len(data), sha(data)) != expected:
                different.append(path)
    return {
        "commit": commit, "matched": len(entries) - len(missing) - len(different),
        "missing": missing, "different": different, "matches_archive": not (missing or different),
    }


def audit(root, compare_ref=None):
    pinned = resolve(root, f"refs/tags/{ORIGINAL}")
    if pinned != PIN:
        raise ValueError("Original release tag does not resolve to the pinned commit")
    manifest = json.loads(read_blob(root, pinned, MANIFEST))
    index = read_blob(root, pinned, INDEX)
    if manifest.get("release") != ORIGINAL or manifest.get("state") != "DELIVERED":
        raise ValueError("Archived manifest has the wrong release identity or state")
    if manifest.get("artifact_index_sha256") != sha(index):
        raise ValueError("Archived manifest's artifact index digest does not match")
    entries = inventory(index)
    if manifest.get("public_artifact_count") != len(entries):
        raise ValueError("Archived manifest's artifact count does not match")
    historical = verify_entries(root, pinned, entries)
    result = {
        "release": ORIGINAL, "archived_index_sha256": sha(index),
        "indexed_artifacts": len(entries), "historical_release": historical,
    }
    if compare_ref is not None:
        comparison = verify_entries(root, resolve(root, compare_ref), entries)
        comparison["relationship"] = (
            "SAME_AS_ARCHIVE" if comparison["matches_archive"] else "DIFFERS_FROM_ARCHIVE"
        )
        result["comparison"] = comparison
    # A newer tree may legitimately differ; this never invalidates the original release.
    return dict(result, status="PASS" if historical["matches_archive"] else "FAIL")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-ref", help="Additionally compare this Git tree (e.g. HEAD) with the archived bytes")
    args = parser.parse_args()
    try:
        result = audit(ROOT, args.compare_ref)
    except (subprocess.CalledProcessError, OSError, ValueError) as exc:
        parser.exit(2, f"Archive verification blocked: {exc}. For a missing local tag, run: git fetch origin tag {ORIGINAL}\n")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
