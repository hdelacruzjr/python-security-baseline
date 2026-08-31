# python-security-baseline

A drop-in security scanning baseline for Python web applications deployed to AWS.
One reusable GitHub Actions workflow runs six complementary scanners — SAST, dependency
auditing, secret detection, container scanning, and IaC analysis — and fails the build
on findings you choose to gate on.

Built for Flask/FastAPI services running on EC2 or ECS with Terraform or CloudFormation,
but the workflow is framework-agnostic.

## Why this exists

Most Python projects either run no security scanning or bolt on a single tool that covers
one class of problem. The six scanners here were chosen because their coverage barely
overlaps:

| Scanner | Catches | Fails build by default |
|---|---|---|
| [Semgrep](https://semgrep.dev) | Code patterns — injection, unsafe deserialization, auth mistakes | High severity only |
| [Bandit](https://bandit.readthedocs.io) | Python-specific issues — `eval`, weak crypto, `subprocess` misuse | High + medium confidence |
| [pip-audit](https://pypi.org/project/pip-audit/) | Known CVEs in installed dependencies | Yes |
| [gitleaks](https://gitleaks.io) | Committed credentials, keys, tokens — full history | Yes |
| [Trivy](https://trivy.dev) | OS and library CVEs in built container images | Critical + high |
| [Checkov](https://www.checkov.io) | Terraform / CloudFormation misconfiguration | Configurable |

A finding in any one of these is a real class of incident. Running one and calling it
"security scanning" is the common failure mode this repo is meant to fix.

## Quickstart

Reference the reusable workflow from any repository:

```yaml
# .github/workflows/security.yml
name: Security

on:
  push:
    branches: [main]
  pull_request:
  schedule:
    - cron: "0 6 * * 1"   # weekly, catches newly-published CVEs

jobs:
  scan:
    uses: hdelacruzjr/python-security-baseline/.github/workflows/security-scan.yml@v1
    with:
      python-version: "3.12"
      requirements-file: requirements.txt
      scan-container: true
      dockerfile: Dockerfile
      scan-iac: true
      iac-directory: infra/
      fail-on-severity: HIGH
    secrets:
      semgrep-token: ${{ secrets.SEMGREP_APP_TOKEN }}   # optional
```

Then copy `templates/dependabot.yml` to `.github/dependabot.yml` and
`templates/SECURITY.md` to the repository root.

## Inputs

| Input | Type | Default | Notes |
|---|---|---|---|
| `python-version` | string | `3.12` | Passed to `actions/setup-python` |
| `requirements-file` | string | `requirements.txt` | Set to `pyproject.toml` for Poetry/PDM projects |
| `scan-container` | boolean | `false` | Builds the image locally, then runs Trivy against it |
| `dockerfile` | string | `Dockerfile` | Only read when `scan-container` is true |
| `scan-iac` | boolean | `false` | Runs Checkov |
| `iac-directory` | string | `.` | Terraform / CloudFormation root |
| `fail-on-severity` | string | `HIGH` | `CRITICAL`, `HIGH`, `MEDIUM`, or `NONE` for report-only |
| `upload-sarif` | boolean | `true` | Publishes findings to the GitHub Security tab |

## What the workflow produces

Every run uploads SARIF to GitHub code scanning, so findings appear inline on pull
requests rather than buried in log output. Artifacts are retained for 30 days:

```
security-reports/
├── semgrep.sarif
├── bandit.sarif
├── pip-audit.json
├── gitleaks.sarif
├── trivy.sarif          # when scan-container: true
└── checkov.sarif        # when scan-iac: true
```

## Adopting this on an existing codebase

A first run on a mature repository will produce a large number of findings, and a team
that gates the build on day one simply disables the workflow by week two. The adoption
path that works:

1. **Run report-only.** Set `fail-on-severity: NONE`. Merge nothing, change nothing.
2. **Triage secrets first.** gitleaks findings are the only category that is almost never
   a false positive and almost always urgent. Rotate anything real — a secret in git
   history stays there after you delete the file. See [docs/secret-remediation.md](docs/secret-remediation.md).
3. **Fix all dependency CVEs.** pip-audit findings are cheap to resolve — usually a version bump.
4. **Baseline the SAST noise.** Semgrep and Bandit findings need human judgment. Suppress
   the accepted ones explicitly with `# nosec` / `# nosemgrep` and a comment saying *why*.
5. **Turn on gating.** Set `fail-on-severity: HIGH` once the tree is clean.

Realistic timeline for a codebase of a few tens of thousands of lines: two to three weeks.

## Repository layout

```
python-security-baseline/
├── .github/
│   ├── workflows/
│   │   ├── security-scan.yml      # the reusable workflow (the product)
│   │   └── self-test.yml          # runs the workflow against examples/flask-app
│   └── dependabot.yml
├── templates/
│   ├── dependabot.yml             # copy into consuming repos
│   ├── SECURITY.md                # vulnerability disclosure policy
│   ├── .gitleaks.toml             # allowlist patterns for false positives
│   └── .semgrepignore
├── examples/
│   └── flask-app/                 # deliberately vulnerable app; proves scanners fire
├── docs/
│   ├── adoption.md
│   ├── secret-remediation.md
│   ├── suppressions.md            # how to suppress a finding without hiding it
│   └── aws-notes.md               # Secrets Manager, IAM, and IaC specifics
└── LICENSE
```

## Related

- [schema-drift](https://github.com/hdelacruzjr/schema-drift) — detect drift between SQLAlchemy models and a live Postgres schema

## License

MIT
