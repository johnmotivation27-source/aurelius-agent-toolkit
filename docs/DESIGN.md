# Design: Aurelius Agent Toolkit 0.1.0

Goal: give maintainers a small, reproducible, offline review gate for skill revisions without requiring access to model APIs, private conversations, or execution of untrusted instructions.

Approach: a Python 3.10+ standard-library CLI, rather than a persistent agent proxy or a large model-based evaluation service. The latter require consent, credentials and additional infrastructure; they are outside v0.1. The source project is original, not a bundle of third-party agent frameworks.

Components: `lint` checks a conservative documented frontmatter subset and highlights risk patterns; `snapshot` records bounded SHA-256 file manifests; `diff` compares verified manifests; `compare` compares paired, user-supplied scores against one frozen suite with a critical-case regression gate. Reports are JSON, omit secret values and raw task outputs, and never invoke models or execute skill code. Git handles content history; manifests identify versions. The toolkit is not a full YAML parser, vulnerability scanner, proof of safety, or autonomous self-training system. Never use a benchmark result to overclaim real-world capability.

Acceptance: test valid and malformed frontmatter, path traversal/symlink, secret redaction, manifest integrity, paired case coverage and bounds, critical regressions and CLI exit codes. Include synthetic examples, docs, CI, proposed MIT license and release checklist. Publish only after owner review.
