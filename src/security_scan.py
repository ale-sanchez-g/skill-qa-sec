"""
Security scanner for Skills.md framework.

Scans SKILL.md files for security issues including:
- Hardcoded secrets and credentials
- Potentially dangerous command patterns
- Unsafe URL references
- Sensitive data exposure
"""

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SecurityFinding:
    severity: str  # "critical", "high", "medium", "low", "info"
    code: str
    message: str
    line: int = 0
    snippet: str = ""


@dataclass
class SecurityResult:
    skill_path: str
    score: float = 100.0
    findings: list = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(f.severity in ("critical", "high") for f in self.findings)

    @property
    def risk_level(self) -> str:
        if any(f.severity == "critical" for f in self.findings):
            return "CRITICAL"
        if any(f.severity == "high" for f in self.findings):
            return "HIGH"
        if any(f.severity == "medium" for f in self.findings):
            return "MEDIUM"
        if any(f.severity == "low" for f in self.findings):
            return "LOW"
        return "NONE"


# ---------------------------------------------------------------------------
# Regex patterns for secret detection
# ---------------------------------------------------------------------------

_SECRET_PATTERNS: list[tuple[str, str, str]] = [
    # (code, description, regex)
    (
        "SEC-SECRET-AWS-KEY",
        "Possible AWS Access Key ID",
        r"(?<![A-Z0-9])(AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}(?![A-Z0-9])",
    ),
    (
        "SEC-SECRET-AWS-SECRET",
        "Possible AWS Secret Access Key",
        r"(?i)aws[_\-\s]?secret[_\-\s]?(?:access[_\-\s]?)?key[\s]*[=:]\s*['\"]?[A-Za-z0-9/+=]{40}['\"]?",
    ),
    (
        "SEC-SECRET-GITHUB-TOKEN",
        "Possible GitHub Personal Access Token",
        r"gh[pousr]_[A-Za-z0-9_]{36,255}",
    ),
    (
        "SEC-SECRET-GENERIC-API-KEY",
        "Possible generic API key assignment",
        r"(?i)(?:api[_\-]?key|apikey|api[_\-]?secret|access[_\-]?token|auth[_\-]?token)"
        r"[\s]*[=:]\s*['\"]?[A-Za-z0-9_\-]{16,}['\"]?",
    ),
    (
        "SEC-SECRET-PRIVATE-KEY",
        "Private key material found",
        r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----",
    ),
    (
        "SEC-SECRET-PASSWORD",
        "Possible hardcoded password",
        r"(?i)(?:password|passwd|pwd)[\s]*[=:]\s*['\"][^'\"]{6,}['\"]",
    ),
    (
        "SEC-SECRET-CONNECTION-STRING",
        "Possible database connection string with credentials",
        r"(?i)(?:mongodb|postgresql|mysql|mssql|redis)://[^:]+:[^@]+@",
    ),
]

# ---------------------------------------------------------------------------
# Patterns for dangerous command/instruction content
# ---------------------------------------------------------------------------

_DANGEROUS_PATTERNS: list[tuple[str, str, str, str]] = [
    # (severity, code, description, regex)
    (
        "high",
        "SEC-CMD-RM-RF",
        "Destructive remove command detected",
        r"\brm\s+-[rRf]{1,3}\s+[/\*]",
    ),
    (
        "high",
        "SEC-CMD-CURL-PIPE-BASH",
        "Curl-pipe-to-shell pattern detected (supply chain risk)",
        r"curl\s+.*\|\s*(?:ba)?sh",
    ),
    (
        "high",
        "SEC-CMD-WGET-PIPE-BASH",
        "Wget-pipe-to-shell pattern detected (supply chain risk)",
        r"wget\s+.*\|\s*(?:ba)?sh",
    ),
    (
        "medium",
        "SEC-CMD-SUDO-CHMOD-777",
        "World-writable chmod detected",
        r"\bchmod\s+(?:a\+rwx|0?777)\b",
    ),
    (
        "medium",
        "SEC-CMD-EVAL",
        "Use of eval with dynamic input may be unsafe",
        r"\beval\s*\(\s*(?:request|input|user|param|query|data)\b",
    ),
    (
        "low",
        "SEC-URL-HTTP",
        "Non-HTTPS URL reference found",
        r"\bhttp://(?!localhost|127\.0\.0\.1)",
    ),
]

# ---------------------------------------------------------------------------
# Patterns for sensitive data references
# ---------------------------------------------------------------------------

_SENSITIVE_DATA_PATTERNS: list[tuple[str, str, str]] = [
    (
        "SEC-DATA-SSN",
        "Possible Social Security Number pattern",
        r"\b\d{3}-\d{2}-\d{4}\b",
    ),
    (
        "SEC-DATA-CREDIT-CARD",
        "Possible credit card number",
        r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b",
    ),
]


def _scan_lines(
    lines: list[str],
    patterns: list[tuple],
    findings: list,
    default_severity: str = "high",
) -> float:
    """
    Scan content lines against a list of (severity|code, code|desc, desc|regex, [regex]) tuples.
    Supports both 3-tuple and 4-tuple pattern formats.
    Returns deduction points.
    """
    deduction = 0.0
    severity_deductions = {
        "critical": 40,
        "high": 25,
        "medium": 10,
        "low": 5,
        "info": 0,
    }

    for i, line in enumerate(lines, start=1):
        for pattern_def in patterns:
            if len(pattern_def) == 4:
                severity, code, description, regex = pattern_def
            else:
                code, description, regex = pattern_def
                severity = default_severity

            if re.search(regex, line):
                snippet = line.strip()[:120]
                # Avoid duplicate findings for same code + line
                if not any(f.code == code and f.line == i for f in findings):
                    findings.append(
                        SecurityFinding(
                            severity=severity,
                            code=code,
                            message=description,
                            line=i,
                            snippet=snippet,
                        )
                    )
                    deduction += severity_deductions.get(severity, 0)

    return deduction


def scan_skill(skill_path: str) -> SecurityResult:
    """
    Run security scan on a single SKILL.md file.

    Args:
        skill_path: Path to the SKILL.md file.

    Returns:
        SecurityResult with score, risk level, and list of findings.
    """
    result = SecurityResult(skill_path=skill_path)
    path = Path(skill_path)

    if not path.exists():
        result.findings.append(
            SecurityFinding(
                severity="info",
                code="SEC-FILE-NOT-FOUND",
                message=f"SKILL.md file not found: {skill_path}",
            )
        )
        result.score = 0.0
        return result

    content = path.read_text(encoding="utf-8")
    lines = content.splitlines()

    total_deduction = 0.0

    total_deduction += _scan_lines(lines, _SECRET_PATTERNS, result.findings, default_severity="critical")
    total_deduction += _scan_lines(lines, _DANGEROUS_PATTERNS, result.findings)
    total_deduction += _scan_lines(
        lines, _SENSITIVE_DATA_PATTERNS, result.findings, default_severity="medium"
    )

    result.score = max(0.0, round(100.0 - total_deduction, 1))
    return result


def scan_skill_directory(directory: str) -> list[SecurityResult]:
    """
    Recursively find and scan all SKILL.md files under a directory.

    Args:
        directory: Root directory to search.

    Returns:
        List of SecurityResult for each SKILL.md found.
    """
    root = Path(directory)
    skill_files = list(root.rglob("SKILL.md"))

    if not skill_files:
        return []

    return [scan_skill(str(p)) for p in skill_files]
