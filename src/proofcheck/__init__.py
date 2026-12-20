"""Verify claims about files honestly.

A claim that cannot be checked is reported as ``error`` and a claim that
is false is reported as ``fail``. Neither is ever reported as ``pass``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

__version__ = "0.1.0"
__all__ = ["__version__", "load_claims", "main", "sha256_of", "verify_claim", "verify_claims"]

CLAIM_TYPES = ("exists", "sha256", "size", "contains")


def sha256_of(path):
    """Return the SHA-256 hex digest of the file at *path*."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _result(claim, status, detail):
    return {
        "path": claim.get("path") if isinstance(claim, dict) else None,
        "type": claim.get("type") if isinstance(claim, dict) else None,
        "status": status,
        "detail": detail,
    }


def verify_claim(claim, base_dir="."):
    """Check one claim and return a result dict.

    The result has ``path``, ``type``, ``status`` (``pass``, ``fail``, or
    ``error``), and a human-readable ``detail``.
    """
    if not isinstance(claim, dict):
        return _result(claim, "error", "claim must be a JSON object")
    path_value = claim.get("path")
    claim_type = claim.get("type")
    if not isinstance(path_value, str) or not path_value:
        return _result(claim, "error", "claim needs a non-empty string 'path'")
    if claim_type not in CLAIM_TYPES:
        return _result(claim, "error", "unknown claim type: %r" % (claim_type,))
    path = Path(base_dir) / path_value
    if claim_type == "exists":
        if path.is_file():
            return _result(claim, "pass", "file exists")
        return _result(claim, "fail", "file does not exist")
    if not path.is_file():
        return _result(claim, "fail", "file does not exist")
    expected = claim.get("expected")
    try:
        if claim_type == "sha256":
            if not isinstance(expected, str):
                return _result(claim, "error", "sha256 claim needs a string 'expected'")
            actual = sha256_of(path)
            if actual == expected.strip().lower():
                return _result(claim, "pass", "sha256 matches")
            return _result(claim, "fail", "sha256 is %s" % actual)
        if claim_type == "size":
            if not isinstance(expected, int) or isinstance(expected, bool):
                return _result(claim, "error", "size claim needs an integer 'expected'")
            actual = path.stat().st_size
            if actual == expected:
                return _result(claim, "pass", "size is %d bytes" % actual)
            return _result(claim, "fail", "size is %d bytes, expected %d" % (actual, expected))
        if claim_type == "contains":
            if not isinstance(expected, str):
                return _result(claim, "error", "contains claim needs a string 'expected'")
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                return _result(claim, "error", "file is not valid UTF-8 text")
            if expected in text:
                return _result(claim, "pass", "text found")
            return _result(claim, "fail", "text not found")
    except OSError as exc:
        return _result(claim, "error", str(exc))
    return _result(claim, "error", "unhandled claim type: %r" % (claim_type,))


def verify_claims(claims, base_dir="."):
    """Check every claim in *claims* and return a list of result dicts."""
    return [verify_claim(claim, base_dir=base_dir) for claim in claims]


def load_claims(path):
    """Load claims from a JSON file: a list, or an object with a 'claims' list."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("claims")
    if not isinstance(data, list):
        raise ValueError("claims file must contain a list or an object with a 'claims' list")
    return data


def main(argv=None):
    """Command-line entry point. Returns an exit code."""
    parser = argparse.ArgumentParser(
        prog="proofcheck",
        description="Verify claims about files honestly.",
    )
    parser.add_argument("claims", nargs="?", help="JSON file with claims to verify")
    parser.add_argument("--base", default=".", help="directory claim paths are relative to")
    parser.add_argument("--json", action="store_true", dest="as_json", help="print results as JSON")
    parser.add_argument("--hash", dest="hash_file", metavar="FILE", help="print the SHA-256 of FILE and exit")
    parser.add_argument("--version", action="version", version="proofcheck " + __version__)
    args = parser.parse_args(argv)
    if args.hash_file:
        try:
            print(sha256_of(args.hash_file))
        except OSError as exc:
            print("error: %s" % exc, file=sys.stderr)
            return 2
        return 0
    if not args.claims:
        parser.error("a claims file is required (or use --hash FILE)")
    try:
        claims = load_claims(args.claims)
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    results = verify_claims(claims, base_dir=args.base)
    passed = sum(1 for result in results if result["status"] == "pass")
    if args.as_json:
        print(json.dumps({"results": results, "passed": passed, "total": len(results)}, indent=2))
    else:
        for result in results:
            print("%-5s %s (%s): %s" % (result["status"].upper(), result["path"], result["type"], result["detail"]))
        print("%d/%d claims passed" % (passed, len(results)))
    return 0 if passed == len(results) else 1
