# Local verification, 2027-01-01

- Python 3.12.16 on Linux: 34 unittest cases passed.
- CLI lint accepted the synthetic baseline, snapshot/diff found the changed SKILL.md, and the synthetic paired example produced 0.60 versus 0.95 across five cases (four wins, one tie). These are deliberately hand-authored demonstration scores, not a measured model result.
- Offline packaging and installation tested with preinstalled packaging tools (`--no-index --no-build-isolation --no-deps`); installed CLI verified from outside the source checkout.
- Negative tests cover invalid/missing/duplicate metadata, missing case hashes, invalid scores, incomplete coverage, suite mismatch, critical regressions, insufficient examples, link refusal, oversized files, manifest tampering and traversal, refusal to overwrite and duplicate JSON keys.
- GitHub CI matrix is configured but has not run. No Windows-native or real-agent model tests have been performed. No public repo or release was created by this build.
