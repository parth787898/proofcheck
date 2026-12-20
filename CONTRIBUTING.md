# Contributing

Thanks for helping improve proofcheck.

## Development setup

```bash
pip install -e .
python -m pytest
```

## Guidelines

- Keep the core rule intact: a claim that cannot be checked must never be
  reported as a pass.
- Add or update tests for any change to claim handling or exit codes.
- Keep the package dependency-free at runtime.
- Update the README and CHANGELOG when behavior changes.
