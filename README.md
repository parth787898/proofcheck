# proofcheck

[![CI](https://github.com/parth787898/proofcheck/actions/workflows/ci.yml/badge.svg)](https://github.com/parth787898/proofcheck/actions/workflows/ci.yml)

Verify claims about files honestly.

`proofcheck` checks machine-readable claims about files — that a file exists, that its SHA-256 hash matches, that it has an expected size, or that it contains expected text — and reports each result plainly as `pass`, `fail`, or `error`. A missing file, an unreadable file, or a claim it does not understand is never reported as a pass.

## Install

```bash
pip install -e .
```

## Usage

Write claims as JSON, either a list or an object with a `claims` list:

```json
{
  "claims": [
    {"path": "README.md", "type": "exists"},
    {"path": "README.md", "type": "contains", "expected": "Verify claims about files honestly"},
    {"path": "LICENSE", "type": "exists"}
  ]
}
```

Then run:

```bash
proofcheck examples/claims.json
proofcheck --json examples/claims.json
proofcheck --hash README.md
```

Paths in claims are resolved relative to the current directory, or to `--base DIR` when given.

## Claim types

| Type | `expected` | Passes when |
| --- | --- | --- |
| `exists` | — | the path is an existing file |
| `sha256` | hex digest | the file's SHA-256 equals `expected` (case-insensitive) |
| `size` | byte count | the file's size in bytes equals `expected` |
| `contains` | text | the file's text contains `expected` |

## Exit codes

- `0` — every claim passed
- `1` — at least one claim failed or could not be checked
- `2` — the claims file itself could not be read or parsed

## Library use

```python
from proofcheck import verify_claims

results = verify_claims(
    [{"path": "README.md", "type": "exists"}],
    base_dir=".",
)
print(results[0]["status"])  # "pass", "fail", or "error"
```

## Development

```bash
pip install -e .
python -m pytest
```

## License

MIT. See [LICENSE](LICENSE).
