"""
Unit tests for report module.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))  # noqa: E402

from quality_check import QualityIssue, QualityResult  # noqa: E402
from report import (  # noqa: E402
    _severity_icon,
    generate_json_report,
    print_quality_report,
    print_security_report,
    print_summary,
)
from security_scan import SecurityFinding, SecurityResult  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_quality_result(passed: bool = True, score: float = 90.0) -> QualityResult:
    r = QualityResult(
        skill_path="test-skill/SKILL.md",
        score=score,
        frontmatter={"name": "test-skill", "version": "1.0.0"},
        sections=["overview", "when to use"],
    )
    if not passed:
        r.issues.append(
            QualityIssue(severity="error", code="QA-FM-AUTHOR-MISSING", message="Author missing.")
        )
    return r


def _make_security_result(passed: bool = True, score: float = 100.0) -> SecurityResult:
    r = SecurityResult(skill_path="test-skill/SKILL.md", score=score)
    if not passed:
        r.findings.append(
            SecurityFinding(
                severity="high",
                code="SEC-HARDCODED-AWS-KEY",
                message="AWS key found.",
                line=5,
                snippet="AKIAIOSFODNN7EXAMPLE",
            )
        )
    return r


# ---------------------------------------------------------------------------
# _severity_icon
# ---------------------------------------------------------------------------

class TestSeverityIcon:
    def test_critical_returns_red(self):
        assert _severity_icon("critical") == "🔴"

    def test_error_returns_red(self):
        assert _severity_icon("error") == "🔴"

    def test_warning_returns_yellow(self):
        assert _severity_icon("warning") == "🟡"

    def test_medium_returns_yellow(self):
        assert _severity_icon("medium") == "🟡"

    def test_info_returns_info(self):
        assert "ℹ" in _severity_icon("info")

    def test_unknown_returns_spaces(self):
        assert _severity_icon("unknown") == "  "


# ---------------------------------------------------------------------------
# print_quality_report
# ---------------------------------------------------------------------------

class TestPrintQualityReport:
    def test_passed_skill_no_errors(self, capsys):
        result = _make_quality_result(passed=True, score=95.0)
        print_quality_report(result)
        out = capsys.readouterr().out
        assert "PASSED" in out
        assert "95.0" in out
        assert "No issues found" in out

    def test_failed_skill_shows_issues(self, capsys):
        result = _make_quality_result(passed=False, score=20.0)
        print_quality_report(result)
        out = capsys.readouterr().out
        assert "FAILED" in out
        assert "QA-FM-AUTHOR-MISSING" in out

    def test_shows_frontmatter_fields(self, capsys):
        result = _make_quality_result()
        print_quality_report(result)
        out = capsys.readouterr().out
        assert "name" in out

    def test_shows_sections(self, capsys):
        result = _make_quality_result()
        print_quality_report(result)
        out = capsys.readouterr().out
        assert "overview" in out


# ---------------------------------------------------------------------------
# print_security_report
# ---------------------------------------------------------------------------

class TestPrintSecurityReport:
    def test_clean_skill_no_findings(self, capsys):
        result = _make_security_result(passed=True)
        print_security_report(result)
        out = capsys.readouterr().out
        assert "PASSED" in out
        assert "No security findings" in out

    def test_failed_shows_findings(self, capsys):
        result = _make_security_result(passed=False, score=50.0)
        print_security_report(result)
        out = capsys.readouterr().out
        assert "FAILED" in out
        assert "SEC-HARDCODED-AWS-KEY" in out
        assert "line 5" in out

    def test_snippet_shown(self, capsys):
        result = _make_security_result(passed=False)
        print_security_report(result)
        out = capsys.readouterr().out
        assert "AKIAIOSFODNN7EXAMPLE" in out


# ---------------------------------------------------------------------------
# print_summary
# ---------------------------------------------------------------------------

class TestPrintSummary:
    def test_all_pass(self, capsys):
        q = [_make_quality_result(passed=True)]
        s = [_make_security_result(passed=True)]
        print_summary(q, s)
        out = capsys.readouterr().out
        assert "ALL CHECKS PASSED" in out

    def test_some_fail(self, capsys):
        q = [_make_quality_result(passed=False, score=20.0)]
        s = [_make_security_result(passed=True)]
        print_summary(q, s)
        out = capsys.readouterr().out
        assert "SOME CHECKS FAILED" in out

    def test_empty_results(self, capsys):
        print_summary([], [])
        out = capsys.readouterr().out
        assert "0" in out


# ---------------------------------------------------------------------------
# generate_json_report
# ---------------------------------------------------------------------------

class TestGenerateJsonReport:
    def test_creates_json_file(self, tmp_path):
        out = str(tmp_path / "report.json")
        q = [_make_quality_result()]
        s = [_make_security_result()]
        generate_json_report(q, s, out)
        assert Path(out).exists()
        data = json.loads(Path(out).read_text())
        assert "summary" in data
        assert data["summary"]["total_skills"] == 1
        assert data["summary"]["quality_passed"] == 1
        assert data["summary"]["security_passed"] == 1

    def test_empty_results(self, tmp_path):
        out = str(tmp_path / "report.json")
        report = generate_json_report([], [], out)
        assert report["summary"]["total_skills"] == 0
        assert report["summary"]["avg_quality_score"] == 0.0
        assert report["summary"]["avg_security_score"] == 0.0

    def test_quality_entries_present(self, tmp_path):
        out = str(tmp_path / "report.json")
        q = [_make_quality_result(passed=False, score=30.0)]
        report = generate_json_report(q, [], out)
        assert len(report["quality"]) == 1
        assert report["quality"][0]["passed"] is False
        assert len(report["quality"][0]["issues"]) == 1

    def test_security_entries_present(self, tmp_path):
        out = str(tmp_path / "report.json")
        s = [_make_security_result(passed=False, score=50.0)]
        report = generate_json_report([], s, out)
        assert len(report["security"]) == 1
        assert len(report["security"][0]["findings"]) == 1

    def test_generated_at_present(self, tmp_path):
        out = str(tmp_path / "report.json")
        report = generate_json_report([], [], out)
        assert "generated_at" in report
        assert "T" in report["generated_at"]  # ISO 8601 format
