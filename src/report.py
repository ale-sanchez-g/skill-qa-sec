"""
Report generator for skill quality and security results.

Produces human-readable console output and a structured JSON report.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from quality_check import QualityResult
from security_scan import SecurityResult


def _severity_icon(severity: str) -> str:
    icons = {
        "critical": "🔴",
        "high": "🔴",
        "error": "🔴",
        "medium": "🟡",
        "warning": "🟡",
        "low": "🔵",
        "info": "ℹ️ ",
    }
    return icons.get(severity.lower(), "  ")


def print_quality_report(result: QualityResult) -> None:
    """Print a formatted quality report to stdout."""
    print(f"\n{'='*60}")
    print(f"  QUALITY REPORT: {result.skill_path}")
    print(f"{'='*60}")
    print(f"  Score : {result.score:.1f} / {result.max_score:.1f}  (Grade: {result.grade})")
    print(f"  Status: {'✅ PASSED' if result.passed else '❌ FAILED'}")

    if result.frontmatter:
        print(f"\n  Frontmatter fields detected: {', '.join(result.frontmatter.keys())}")

    if result.sections:
        print(f"  Sections detected: {', '.join(result.sections)}")

    if result.issues:
        print(f"\n  Issues ({len(result.issues)}):")
        for issue in result.issues:
            icon = _severity_icon(issue.severity)
            print(f"    {icon} [{issue.severity.upper()}] {issue.code}")
            print(f"       {issue.message}")
    else:
        print("\n  ✅ No issues found.")

    print()


def print_security_report(result: SecurityResult) -> None:
    """Print a formatted security report to stdout."""
    print(f"\n{'='*60}")
    print(f"  SECURITY REPORT: {result.skill_path}")
    print(f"{'='*60}")
    print(f"  Score     : {result.score:.1f} / 100.0")
    print(f"  Risk Level: {result.risk_level}")
    print(f"  Status    : {'✅ PASSED' if result.passed else '❌ FAILED'}")

    if result.findings:
        print(f"\n  Findings ({len(result.findings)}):")
        for finding in result.findings:
            icon = _severity_icon(finding.severity)
            loc = f" (line {finding.line})" if finding.line else ""
            print(f"    {icon} [{finding.severity.upper()}] {finding.code}{loc}")
            print(f"       {finding.message}")
            if finding.snippet:
                print(f"       snippet: {finding.snippet}")
    else:
        print("\n  ✅ No security findings.")

    print()


def generate_json_report(
    quality_results: list[QualityResult],
    security_results: list[SecurityResult],
    output_path: str = "skill-qa-sec-report.json",
) -> dict:
    """
    Generate a JSON report file summarising all results.

    Args:
        quality_results: List of QualityResult objects.
        security_results: List of SecurityResult objects.
        output_path: File path for the JSON output.

    Returns:
        The report dictionary.
    """
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_skills": len(quality_results),
            "quality_passed": sum(1 for r in quality_results if r.passed),
            "security_passed": sum(1 for r in security_results if r.passed),
            "avg_quality_score": (
                round(sum(r.score for r in quality_results) / len(quality_results), 1)
                if quality_results
                else 0.0
            ),
            "avg_security_score": (
                round(sum(r.score for r in security_results) / len(security_results), 1)
                if security_results
                else 0.0
            ),
        },
        "quality": [
            {
                "skill_path": r.skill_path,
                "score": r.score,
                "max_score": r.max_score,
                "grade": r.grade,
                "passed": r.passed,
                "sections_found": r.sections,
                "frontmatter_fields": list(r.frontmatter.keys()),
                "issues": [
                    {
                        "severity": i.severity,
                        "code": i.code,
                        "message": i.message,
                    }
                    for i in r.issues
                ],
            }
            for r in quality_results
        ],
        "security": [
            {
                "skill_path": r.skill_path,
                "score": r.score,
                "risk_level": r.risk_level,
                "passed": r.passed,
                "findings": [
                    {
                        "severity": f.severity,
                        "code": f.code,
                        "message": f.message,
                        "line": f.line,
                        "snippet": f.snippet,
                    }
                    for f in r.findings
                ],
            }
            for r in security_results
        ],
    }

    Path(output_path).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def print_summary(quality_results: list[QualityResult], security_results: list[SecurityResult]) -> None:
    """Print an overall summary to stdout."""
    print(f"\n{'='*60}")
    print("  OVERALL SUMMARY")
    print(f"{'='*60}")

    total = len(quality_results)
    q_passed = sum(1 for r in quality_results if r.passed)
    s_passed = sum(1 for r in security_results if r.passed)

    avg_q = (
        round(sum(r.score for r in quality_results) / total, 1) if total else 0.0
    )
    avg_s = (
        round(sum(r.score for r in security_results) / total, 1) if total else 0.0
    )

    print(f"  Skills evaluated : {total}")
    print(f"  Quality  passed  : {q_passed}/{total}  (avg score: {avg_q}/100)")
    print(f"  Security passed  : {s_passed}/{total}  (avg score: {avg_s}/100)")

    overall_ok = q_passed == total and s_passed == total
    print(f"\n  Overall result   : {'✅ ALL CHECKS PASSED' if overall_ok else '❌ SOME CHECKS FAILED'}")
    print()
