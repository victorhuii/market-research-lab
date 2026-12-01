# Agensi package scope

Build one offline research skill from the existing first-party MarketLab code, entirely under `agensi/`. No application changes, hosting, marketplace upload, account access or trades. GitHub source publishing was authorized separately after package creation.

Acceptance:
- Root SKILL.md with valid metadata; all runtime scripts are readable, self-contained Python, runnable unchanged as a single temporary file with unrelated cwd and no package files.
- Bounded JSON stdin / stdout interface, strict normalized CSV, seeded synthetic inputs, deterministic exchange simulation, original chronological research/model comparison and execution replay.
- Separate Markdown reports and fee/latency sensitivity from frozen held-out signals; no repeated model selection on the test set.
- Dependency/license/provenance/permission review, adversarial-input and original-code parity checks, existing application checks, actual verified examples.
- Reproducible allowlisted ZIP, integrity manifest, marketplace copy and pricing rationale; nothing published.

Distribution: one skill, not a skill pack. Four standalone runtime scripts. Scientific packages are required only for research/model fitting; other workflows use Python's standard library. No dependencies are bundled. Buyer-provided data remains in the buyer's session; file saving belongs to the agent's normal authorized file tools.
