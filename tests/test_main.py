"""
Unit tests for main CLI entry point.
"""

import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))  # noqa: E402

from main import _parse_args, main  # noqa: E402


# ---------------------------------------------------------------------------
# _parse_args
# ---------------------------------------------------------------------------

class TestParseArgs:
    def test_target_only(self):
        with patch("sys.argv", ["main.py", "."]):
            args = _parse_args()
        assert args.target == "."
        assert args.fail_on_error is False
        assert args.skip_quality is False
        assert args.skip_security is False

    def test_fail_on_error_flag(self):
        with patch("sys.argv", ["main.py", ".", "--fail-on-error"]):
            args = _parse_args()
        assert args.fail_on_error is True

    def test_skip_quality_flag(self):
        with patch("sys.argv", ["main.py", ".", "--skip-quality"]):
            args = _parse_args()
        assert args.skip_quality is True

    def test_skip_security_flag(self):
        with patch("sys.argv", ["main.py", ".", "--skip-security"]):
            args = _parse_args()
        assert args.skip_security is True

    def test_report_default(self):
        with patch("sys.argv", ["main.py", "."]):
            args = _parse_args()
        assert args.report == "skill-qa-sec-report.json"

    def test_report_custom(self):
        with patch("sys.argv", ["main.py", ".", "--report", "/tmp/out.json"]):
            args = _parse_args()
        assert args.report == "/tmp/out.json"


# ---------------------------------------------------------------------------
# main() – integration tests
# ---------------------------------------------------------------------------

class TestMain:
    def test_nonexistent_target_returns_2(self, tmp_path):
        with patch("sys.argv", ["main.py", str(tmp_path / "missing")]):
            rc = main()
        assert rc == 2

    def test_empty_directory_returns_0(self, tmp_path):
        with patch("sys.argv", ["main.py", str(tmp_path)]):
            rc = main()
        assert rc == 0

    def test_single_skill_file_returns_0(self, tmp_path):
        skill = tmp_path / "SKILL.md"
        skill.write_text(
            "---\n"
            "name: ci-test-skill\n"
            "description: A well described skill for CI testing purposes.\n"
            "version: 1.0.0\n"
            "author: Test Author\n"
            "license: MIT\n"
            "---\n"
            "# CI Test Skill\n\n"
            "## Overview\nThis skill is used for CI testing.\n\n"
            "## When to Use\nUse in CI pipelines.\n\n"
            "## Instructions\nRun the tests.\n"
        )
        report = str(tmp_path / "report.json")
        with patch("sys.argv", ["main.py", str(skill), "--report", report]):
            rc = main()
        assert rc == 0
        assert Path(report).exists()

    def test_fail_on_error_returns_1_on_bad_skill(self, tmp_path):
        skill = tmp_path / "SKILL.md"
        skill.write_text("No frontmatter, no sections at all.")
        report = str(tmp_path / "report.json")
        with patch("sys.argv", ["main.py", str(skill), "--report", report, "--fail-on-error"]):
            rc = main()
        assert rc == 1

    def test_skip_quality_skips_quality_checks(self, tmp_path):
        skill = tmp_path / "SKILL.md"
        skill.write_text("No frontmatter, no sections at all.")
        report = str(tmp_path / "report.json")
        with patch("sys.argv", [
            "main.py", str(skill), "--report", report, "--skip-quality", "--fail-on-error",
        ]):
            rc = main()
        # Security scan passes clean content → rc should be 0
        assert rc == 0

    def test_skip_security_skips_security_checks(self, tmp_path):
        skill = tmp_path / "SKILL.md"
        skill.write_text("No frontmatter, no sections at all.")
        report = str(tmp_path / "report.json")
        with patch("sys.argv", [
            "main.py", str(skill), "--report", report, "--skip-security", "--fail-on-error",
        ]):
            rc = main()
        # Quality fails on empty content → rc should be 1
        assert rc == 1

    def test_directory_scan_writes_report(self, tmp_path):
        skill_dir = tmp_path / "myskill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text(
            "---\n"
            "name: dir-test-skill\n"
            "description: A skill used to test directory scanning.\n"
            "version: 1.0.0\n"
            "author: Test Author\n"
            "license: MIT\n"
            "---\n"
            "# Dir Test Skill\n\n"
            "## Overview\nOverview content here.\n\n"
            "## When to Use\nUse in directory tests.\n\n"
            "## Instructions\nFollow these steps.\n"
        )
        report = str(tmp_path / "report.json")
        with patch("sys.argv", ["main.py", str(tmp_path), "--report", report]):
            rc = main()
        assert rc == 0
        data = json.loads(Path(report).read_text())
        assert data["summary"]["total_skills"] == 1
