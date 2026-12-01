# Packaging, security and provenance review

This is a prepared local submission, not a published listing or an Agensi approval. No marketplace API or financial account was used. GitHub source publishing is separate from submitting the skill to Agensi.

## Official requirements reviewed

- Packaging: https://www.agensi.io/docs/packaging
- Website submission: https://www.agensi.io/docs/submit-on-the-website
- Review checks: https://www.agensi.io/docs/review-and-approval
- Security: https://www.agensi.io/docs/security
- Pricing: https://www.agensi.io/docs/pricing-your-skill
- Eligible formats: https://www.agensi.io/docs/what-you-can-sell

Reviewed for this local build. Platform rules can change; recheck before submitting.

## Package mapping

One root SKILL.md identifies one skill. The YAML has name and description; optional Codex-compatible metadata retains version and author. The separate listing JSON supplies the readable marketplace title, summary, categories, tags, use cases, pricing and full real demo. Do not use the hyphenated runtime skill name as the website's human-readable title.

Only the explicit text-file allowlist enters the ZIP, including human-readable Python, CSV examples, documentation and a hash manifest. No executable binary, cache, virtual environment, .git folder, node_modules, account state, user upload, model pickle or hosted-service dependency is included. The package is comfortably below the website's 50 MB/1,000-file limits and below the smaller agent-upload limits. Runtime scripts are about 20 KiB or less; exact byte counts are in MANIFEST.json.

Every runtime was tested unchanged as a single randomly named file in an empty temporary directory with isolated Python imports. Scripts read stdin and write stdout/stderr; none opens user files, imports sibling files, reads environment variables, starts a process, accesses sockets or fetches a resource. The agent is responsible for approved input/output artifact paths. Scientific Python libraries are ordinary installed dependencies, not bundled package siblings. The actual Agensi delivery/review environment has not been invoked; Python execution availability remains a buyer-session requirement.

## Dependencies

Python 3.12+ is required by the pinned SciPy release. The lock includes NumPy, SciPy, scikit-learn, joblib, threadpoolctl, cloudpickle and narwhals. Only run_research.py imports the scientific stack; audit, exchange and report scripts use the standard library. Dependencies are not downloaded or installed by runtime code.

`dependency-audit.json` contains the actual pip-audit advisory result for the seven exact pins. `dependency-check.txt` records pip check in the separately installed runtime; `environment.json` records actual tested versions and licenses. No known advisory findings at audit time does not establish absence of vulnerabilities. Re-audit and retest when pins change.

## Licensing and rights

The original repository had no root LICENSE file. This was not silently treated as third-party open-source permission. The package is prepared from the user's existing first-party project at the source commit/hashes recorded in references/provenance.json. The build selects original functions/classes/constants rather than introducing a copied external implementation. Bounded wrappers, reporting and packaging are additions.

An MIT license is included **only for this new distribution**, preserving copyright attribution to Victor Hui. It does not relicense the surrounding application. Before marketplace submission, the creator should review ownership/redistribution rights to the embedded first-party code. Publishing this distribution includes its package-scoped MIT grant. MIT allows recipients to redistribute the package, so pricing is for a convenient tested workflow rather than source exclusivity.

No scientific dependency source or binary is shipped; those projects keep their own licenses. The lock records versions, and environment.json records license metadata. Redistributing dependency wheels would require a separate notice review and is not part of this package. All included example data is generated locally by the first-party synthetic generator; no exchange or restricted historical dataset is redistributed. User CSV licensing/authenticity is not independently verified.

## Security and data boundaries

- Strict JSON stdin limits (8 MiB), duplicate-key/non-finite/unknown-key rejection; 5,000 normalized snapshots; at most 500 exchange commands; at most a 4×4 sensitivity grid.
- Original numeric/book/session validation remains active. Extra safe-identifier restrictions reject spreadsheet expressions and arbitrary note/markup fields. Reports escape text, use bounded scenarios, and never execute cells.
- Runtime AST inspection rejects network/process/dynamic-code imports and file-opening calls. The local high-confidence secret scan covers the actual packaged text; its scope and hashes are in package-checks.json. This is not a professional penetration test or Agensi's scanner.
- No credentials, financial account integration, actual trades, telemetry or external data upload. Artifact hashes identify content; they are not authenticity signatures.
- Research uses floating-point cash accounting with explicit execution approximations. The matching engine uses integer ticks/quantities. Neither is a production trading/risk-control system.

## Submission boundary

The listing's buyer-facing fields contain no external-site links. The full demo is computed output rather than a clipped marketing claim. Required pricing/account fields must be confirmed in the actual submission form; paid listings need the creator's payout method, which was not connected. Marketplace title/package uniqueness, the official security score and final human approval cannot be established locally. No acceptance guarantee is made.
