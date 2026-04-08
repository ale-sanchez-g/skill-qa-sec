# skill-qa-sec

A framework for validating the **quality** and **security posture** of [Skills.md](https://agentskills.io/specification) AI skills, deployable via GitHub Actions.

## Overview

`skill-qa-sec` locally installs and inspects SKILL.md files, producing:

- **Quality score** (0–100, graded A–F) based on frontmatter completeness and documentation structure.
- **Security score** (0–100, with risk level NONE/LOW/MEDIUM/HIGH/CRITICAL) scanning for hardcoded secrets, dangerous shell patterns, and unsafe URLs.
- A combined **JSON report** (`skill-qa-sec-report.json`) uploaded as a workflow artifact.

---

## Repository Structure

```
skill-qa-sec/
├── .github/
│   └── workflows/
│       └── skill-qa-sec.yml   # GitHub Actions workflow
├── src/
│   ├── quality_check.py       # Quality metrics checker
│   ├── security_scan.py       # Security scanner
│   ├── report.py              # Report generator
│   └── main.py                # CLI entry point
├── tests/
│   ├── test_quality_check.py  # Unit tests – quality
│   └── test_security_scan.py  # Unit tests – security
├── example-skill/
│   └── SKILL.md               # Example skill (scores 100/100 on both checks)
├── requirements.txt
└── README.md
```

---

## Quality Checks

The quality checker validates each `SKILL.md` file against:

| Category | What is checked | Points |
|---|---|---|
| **Required frontmatter** | `name`, `description`, `version`, `author` | 8 pts each (32 total) |
| **Recommended frontmatter** | `license`, `tags`, `compatibility` | 2 pts each + 2 bonus (8 total) |
| **Required sections** | Overview, When to Use, Instructions | 15 pts each (45 total) |
| **Recommended sections** | Output Format, Examples, Constraints | 5 pts each (15 total) |

Additional validations:
- `name` must be lowercase, start with a letter, and use only letters, digits, and hyphens.
- `version` must follow [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`).
- `description` must be at least 30 characters.

---

## Security Scans

The security scanner detects:

| Severity | Pattern | Examples |
|---|---|---|
| **Critical** | Hardcoded secrets | AWS keys, GitHub tokens, private keys, passwords, connection strings |
| **High** | Dangerous shell commands | `curl … | bash`, `wget … | sh`, `rm -rf /` |
| **Medium** | Unsafe patterns | `chmod 777`, `eval(user_input)` |
| **Low** | Non-HTTPS URLs | `http://` references (localhost excluded) |
| **Medium** | Sensitive data | SSN patterns, credit card numbers |

---

## GitHub Actions Workflow

The workflow (`.github/workflows/skill-qa-sec.yml`) runs automatically on:

- **push** or **pull_request** — when `SKILL.md` files, source code, tests, or the workflow itself change.
- **workflow_dispatch** — manually triggered with optional `target` path and `fail_on_error` inputs.

### Workflow steps

1. Check out the repository.
2. Set up Python 3.11 with pip caching.
3. Install dependencies (`pip install -r requirements.txt`).
4. Run unit tests (`pytest tests/ -v`).
5. Run quality & security checks (`python src/main.py`).
6. Upload `skill-qa-sec-report.json` as a workflow artifact (retained 30 days).

---

## Local Usage

### Prerequisites

```bash
pip install -r requirements.txt
```

### Run checks

```bash
# Check a single skill file
python src/main.py example-skill/SKILL.md

# Check all skills found recursively under the current directory
python src/main.py .

# Save JSON report and exit non-zero on any error
python src/main.py . --report report.json --fail-on-error

# Quality checks only
python src/main.py . --skip-security

# Security scans only
python src/main.py . --skip-quality
```

### Run tests

```bash
pytest tests/ -v
```

---

## Example Output

```
============================================================
  QUALITY REPORT: example-skill/SKILL.md
============================================================
  Score : 100.0 / 100.0  (Grade: A)
  Status: ✅ PASSED

  Frontmatter fields detected: name, description, version, author, license, tags, compatibility
  Sections detected: example skill, overview, when to use, instructions, output format, examples, constraints

  ✅ No issues found.

============================================================
  SECURITY REPORT: example-skill/SKILL.md
============================================================
  Score     : 100.0 / 100.0
  Risk Level: NONE
  Status    : ✅ PASSED

  ✅ No security findings.

============================================================
  OVERALL SUMMARY
============================================================
  Skills evaluated : 1
  Quality  passed  : 1/1  (avg score: 100.0/100)
  Security passed  : 1/1  (avg score: 100.0/100)

  Overall result   : ✅ ALL CHECKS PASSED
```
