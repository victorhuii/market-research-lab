# Agensi submission kit

Source and the submission kit are maintained in this repository. No Agensi submission or financial-account connection has been made.

- Upload candidate: `dist/marketlab-research-1.0.0.zip` and matching SHA-256 file.
- Copy-ready listing: `MARKETPLACE.md` and `marketplace.json`.
- Runtime skill: `marketlab-research/SKILL.md`; four self-contained scripts.
- Verified full reports, synthetic CSV fixture and exchange output: `marketlab-research/examples/`.
- Review requirements, security, dependencies and package-scoped MIT terms in `COMPLIANCE.md` before upload.
- Test evidence: `skill-tests.txt`, `application-tests.txt`, `dependency-audit.json`, `dependency-check.txt`, `package-checks.json` and `verified-examples.json`.

## Rebuild

Use Python 3.12+ with the package's pinned requirements. Development-only frontmatter validation also uses PyYAML; it is not a runtime dependency.

```sh
python3 agensi/build.py
python3 -m unittest discover -s agensi/tests -v
python3 agensi/generate_examples.py
python3 agensi/prepare_listing.py
python3 agensi/package.py
python3 agensi/check_zip.py
```

The build embeds selected first-party source directly into each needed script; runtime code never imports `marketlab` or another supplied script. Rows are carried between steps as JSON artifacts, since Agensi scripts cannot read sibling package files. Changes stay within agensi/. The surrounding application's code, dependencies, UI and deployment are unchanged.

The ZIP's file timestamps/order/permissions are fixed. Two unchanged local builds must have the same SHA-256. The builder ships an exact allowlist, not the entire submission workspace; tests, build tools, audit logs, authoring fragments and marketplace administration copy stay outside the upload.

## Before actual submission

Review the MIT terms and ownership notes in COMPLIANCE.md, choose the final price, and check name availability in Agensi. The prepared recommendation is **$9 one-time**, not a subscription. Upload only after explicit approval; marketplace security scanning and human review remain pending. This package does not require a Cloudflare deployment or a creator-run server.
