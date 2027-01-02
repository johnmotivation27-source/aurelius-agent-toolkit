# Aurelius Agent Toolkit

**Review your agent skills before you promote them.** A compact, offline Python toolkit for reproducible skill maintenance. No model API, service account, background agent, telemetry or runtime dependency is required.

Early alpha (0.1.0). Feedback and contributions welcome after the public release. The maintained scope is intentionally smaller than an autonomous agent training framework.

## Why it exists

Agent instructions change quickly. A maintainer needs to know which files changed, whether the proposed revision contains risky patterns, and whether comparable evidence supports the update. Aurelius provides transparent, deterministic gates for that work. It does not execute skill code or make model calls.

| Command | Purpose |
|---|---|
| `lint` | Check required metadata and reviewable textual risk signals |
| `snapshot` | Produce a bounded, deterministic SHA-256 manifest |
| `diff` | Identify added, removed and changed files in two verified manifests |
| `suite-id` | Fingerprint a frozen evaluation suite |
| `compare` | Compare complete paired score records, including a critical-case regression gate |

## Quick start

Python 3.10+. From a checkout, use the commands directly (no install required):

```sh
python -m aurelius --version
python -m aurelius lint examples/skills/baseline/checklist
python -m examples.generate_demo
python -m aurelius diff examples/demo-output/baseline-manifest.json examples/demo-output/candidate-manifest.json
python -m aurelius compare examples/demo-output/suite.json examples/demo-output/baseline-scores.json examples/demo-output/candidate-scores.json
python -m unittest discover -s tests -v
```

The demo uses synthetic hand-written scores, explicitly **not** observed agent performance. It reports five paired cases and a deterministic improvement verdict. Keep the default demo output outside your skill directories; existing files are not overwritten. Use a fresh checkout for a repeat demo, or move the demo output elsewhere first.

Optional: `python -m pip install .` installs a local `aurelius` command. The package has no runtime dependencies; normal Python packaging may obtain build tools if they are missing. For an offline build with setuptools and wheel already installed: `python -m pip install --no-build-isolation --no-index --no-deps .` in your own virtual environment.

## Real workflow

1. Create a version in Git. Run `python -m aurelius lint path/to/skill --strict` and review findings.
2. Run `python -m aurelius snapshot path/to/skill --out baseline.json`. Keep the manifest outside the skill directory. It records filenames, byte counts and content digests; Git preserves actual file contents. Imported manifests with file/directory conflicts or paths excluded by snapshot are rejected.
3. Revise the skill, create `candidate.json`, and run `python -m aurelius diff baseline.json candidate.json`.
4. Freeze evaluation cases and scoring rubrics. Hash case material and use the case digest in `suite.json`. Generate scores separately using a reviewer or a test harness chosen by you. Use the same rubric and conditions for both revisions; keep a held-out evaluation set.
5. Record the suite digest, revision manifest ID and numeric scores. Run `compare`. Inspect failures and obtain human approval before promoting a revision.

### Score schema

A suite is `{"schema_version":1,"cases":[{"id":"case-1","critical":true,"weight":1,"case_sha256":"<64 lower-case hexadecimal digest of frozen case/rubric>"}]}`. Run `suite-id suite.json` to get its identifier. A score record is `{"schema_version":1,"suite_id":"<suite digest>","skill_sha256":"<revision manifest ID>","scores":{"case-1":0.75}}`.

All score records must cover the exact same case IDs, with finite numbers in [0,1] and positive case weights. A decline on a critical case always yields `regressed`, regardless of the aggregate change. Fewer than five cases gives `insufficient` unless a critical case regressed. Otherwise the verdict describes the weighted mean change with a small numerical tolerance. This is a decision aid, not a statistical significance test. The tool checks the consistency of declared hashes; it cannot prove that a reviewer actually used those inputs or that scores are truthful.

### Exit codes

- 0: valid input and successful operation (for compare, improved or unchanged).
- 1: lint errors (or any warning under `--strict`), comparison regressed or insufficient.
- 2: invalid/unsupported input or failed file operation.

JSON reports omit matched credential text and source excerpts. They can still include sensitive filenames; inspect before publishing.

## Boundaries

- The metadata check implements a conservative subset of the [Agent Skills specification](https://agentskills.io/specification), not a full YAML parser. Complex YAML constructs may be rejected; use the reference validator for full format compatibility.
- The risk scanner looks for a finite set of patterns in common UTF-8 text files (credential-like literals, private-key markers, download-to-shell commands, dynamic execution, forced deletion and permission-bypass keywords). It can produce false positives and miss unsafe content. Binary and unsupported files are reported as unscanned. No result certifies that a skill is safe.
- Input directory limits: 200 files, 1,000 entries, 1 MiB per file, 4 MiB total. Links, special files, credential-like file or directory names and unsupported paths are refused. `.git`, `__pycache__`, and bytecode files are ignored. Only inspect a stable, explicitly selected skill directory; this is not a sandbox for hostile concurrent filesystem changes.
- No detection of AI-generated writing, no autonomous prompt rewriting, no model evaluation service, no chat archive ingestion, no cloud sharing. The scores are supplied by the maintainer, not generated by Aurelius.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and [docs/DESIGN.md](docs/DESIGN.md). The code is original and the examples are fictional. MIT license; see [LICENSE](LICENSE).
