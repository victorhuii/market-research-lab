# Verification summary

- 15 skill tests passed in a separately installed pinned runtime: isolation, original-code parity, determinism, input limits, malformed JSON/CSV, execution accounting and frozen-signal sensitivity.
- Existing application: 17 Python integration tests and 3 Node frontend checks passed; web/app.js syntax check passed.
- Packaged ZIP: CRC and every manifest hash verified; unchanged rebuild produced identical SHA-256; all four scripts executed from individual temporary files and reproduced their included examples.
- Root SKILL.md passed the skill-creator frontmatter validator. All four scripts are below 20,000 bytes, use text-only delivery, and do not import package siblings.
- Seven pinned dependencies passed pip check; pip-audit found no known vulnerabilities at audit time. Exact observations and licenses are recorded separately.
- Only agensi/ was created. Existing tracked application files were not modified. No Agensi submission, account connection or trade occurred.

ZIP: marketlab-research-1.0.0.zip

Files: 20; bytes: 50137.

SHA-256: `fadca0edbb80df6aff4c8a638d55ee4ed40e6e80a062f509891c42a22d18820b`

Evidence: skill-tests.txt, application-tests.txt, zip-tests.txt, frontmatter-check.txt, dependency-audit.json, dependency-check.txt, environment.json, package-checks.json, verified-examples.json.

This is local compatibility testing against the documented delivery model, not an actual Agensi upload, official security score, marketplace acceptance or proof of trading profitability. The creator must confirm redistribution rights and the package-scoped MIT terms before publishing.
