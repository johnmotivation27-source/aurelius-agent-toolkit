# Changelog

## Unreleased

- Avoid quadratic rescans of long lines during remote-shell risk detection without changing single-line warning semantics.

- Reject imported manifests containing impossible file/directory conflicts or paths excluded by snapshot.

- Reject credential-like directory names before descending into them, and reject matching path components in imported manifests.
- Fix `lint .` reporting a false skill-name mismatch when run inside a skill directory.
- Preserve score-report precision for changes near the comparison tolerance.
- Add regression tests for current-directory linting and small positive/negative score changes.

## 0.1.0 (initial alpha)

- Offline linting and conservative risk checks.
- Reproducible SHA-256 skill manifests and verified file-level diffs.
- Fixed-suite paired evaluation with critical regression and minimum sample gates.
- Original examples, documentation and tests. No external model access.
