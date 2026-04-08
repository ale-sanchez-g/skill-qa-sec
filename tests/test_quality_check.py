"""
Unit tests for quality_check module.
"""

import sys
import textwrap
from pathlib import Path

import pytest

# Allow imports from src/
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))  # noqa: E402

from quality_check import (  # noqa: E402
    _check_frontmatter,
    _check_sections,
    _extract_sections,
    _has_intro_content,
    _parse_skill_md,
    _resolve_field,
    check_skill,
    check_skill_directory,
)


VALID_FRONTMATTER = {
    "name": "my-skill",
    "description": "A well-described skill that exceeds the minimum length requirement.",
    "version": "1.0.0",
    "author": "test@example.com",
    "license": "MIT",
    "tags": ["test"],
    "compatibility": "Python 3.10+",
}

VALID_BODY = textwrap.dedent("""\
    # My Skill

    ## Overview
    This is the overview section with enough content to pass the length check
    and provide meaningful context about what the skill does.

    ## When to Use
    Use this skill when you need to test the quality checker framework.

    ## Instructions
    1. Step one: do this thing.
    2. Step two: do that thing.
    3. Step three: verify the results and report.

    ## Output Format
    Returns a markdown checklist.

    ## Examples
    Input: test
    Output: result

    ## Constraints
    - Keep it simple.
""")


# ---------------------------------------------------------------------------
# _parse_skill_md
# ---------------------------------------------------------------------------

class TestParseSkillMd:
    def test_valid_frontmatter(self):
        content = "---\nname: my-skill\n---\n\n## Overview\nContent here."
        fm, body = _parse_skill_md(content)
        assert fm["name"] == "my-skill"
        assert "Overview" in body

    def test_no_frontmatter(self):
        content = "# Just a skill\n\n## Overview\nContent."
        fm, body = _parse_skill_md(content)
        assert fm == {}
        assert "Overview" in body

    def test_invalid_yaml_frontmatter(self):
        content = "---\n: bad: yaml: [\n---\n\nBody."
        fm, body = _parse_skill_md(content)
        assert fm == {}

    def test_empty_frontmatter_block(self):
        content = "---\n---\n\nBody."
        fm, body = _parse_skill_md(content)
        assert fm == {}


# ---------------------------------------------------------------------------
# _extract_sections
# ---------------------------------------------------------------------------

class TestExtractSections:
    def test_extracts_headings(self):
        body = "# Skill\n\n## Overview\n\n## Instructions\n\n### Sub-step\n"
        sections = _extract_sections(body)
        assert "overview" in sections
        assert "instructions" in sections
        assert "sub-step" in sections

    def test_empty_body(self):
        assert _extract_sections("") == []

    def test_no_headings(self):
        assert _extract_sections("Just some text with no headings.") == []


# ---------------------------------------------------------------------------
# _has_intro_content
# ---------------------------------------------------------------------------

class TestHasIntroContent:
    def test_intro_before_h2_detected(self):
        body = "# My Skill\n\nThis is a meaningful introduction.\n\n## Installation\nSteps here."
        assert _has_intro_content(body) is True

    def test_no_intro_text(self):
        body = "## Installation\nSteps here.\n## Usage\nDo things."
        assert _has_intro_content(body) is False

    def test_only_h1_no_intro_text(self):
        body = "# My Skill\n\n## Installation\nSteps here."
        assert _has_intro_content(body) is False

    def test_empty_body(self):
        assert _has_intro_content("") is False


# ---------------------------------------------------------------------------
# _check_frontmatter
# ---------------------------------------------------------------------------

class TestCheckFrontmatter:
    def test_all_required_present(self):
        issues = []
        points = _check_frontmatter(VALID_FRONTMATTER, issues)
        errors = [i for i in issues if i.severity == "error"]
        assert errors == []
        assert points > 0

    def test_missing_required_field(self):
        fm = {k: v for k, v in VALID_FRONTMATTER.items() if k != "author"}
        issues = []
        _check_frontmatter(fm, issues)
        codes = [i.code for i in issues]
        assert "QA-FM-AUTHOR-MISSING" in codes

    def test_invalid_name_format(self):
        fm = {**VALID_FRONTMATTER, "name": "My Invalid Name!"}
        issues = []
        _check_frontmatter(fm, issues)
        codes = [i.code for i in issues]
        assert "QA-FM-NAME-FORMAT" in codes

    def test_invalid_semver(self):
        fm = {**VALID_FRONTMATTER, "version": "v1.0"}
        issues = []
        _check_frontmatter(fm, issues)
        codes = [i.code for i in issues]
        assert "QA-FM-VERSION-FORMAT" in codes

    def test_short_description(self):
        fm = {**VALID_FRONTMATTER, "description": "Too short"}
        issues = []
        _check_frontmatter(fm, issues)
        codes = [i.code for i in issues]
        assert "QA-FM-DESC-SHORT" in codes

    def test_metadata_nested_version_and_author_accepted(self):
        """version/author nested under metadata should not trigger errors."""
        fm = {
            "name": "my-skill",
            "description": "A well-described skill that exceeds the minimum length requirement.",
            "license": "MIT",
            "metadata": {"author": "Microsoft", "version": "1.0.0"},
        }
        issues = []
        _check_frontmatter(fm, issues)
        error_codes = [i.code for i in issues if i.severity == "error"]
        assert "QA-FM-AUTHOR-MISSING" not in error_codes
        assert "QA-FM-VERSION-MISSING" not in error_codes

    def test_missing_recommended_fields(self):
        fm = VALID_FRONTMATTER.copy()
        # Remove all recommended fields
        for key in ["license", "tags", "compatibility"]:
            fm.pop(key, None)
        issues = []
        _check_frontmatter(fm, issues)
        info_codes = [i.code for i in issues if i.severity == "info"]
        assert "QA-FM-LICENSE-MISSING" in info_codes


# ---------------------------------------------------------------------------
# _resolve_field
# ---------------------------------------------------------------------------

class TestResolveField:
    def test_top_level_field_returned(self):
        fm = {"version": "1.2.3", "metadata": {"version": "9.9.9"}}
        assert _resolve_field(fm, "version") == "1.2.3"

    def test_falls_back_to_metadata(self):
        fm = {"metadata": {"author": "Microsoft", "version": "1.0.0"}}
        assert _resolve_field(fm, "author") == "Microsoft"
        assert _resolve_field(fm, "version") == "1.0.0"

    def test_returns_empty_string_when_absent(self):
        assert _resolve_field({}, "author") == ""

    def test_no_metadata_key(self):
        fm = {"name": "test-skill"}
        assert _resolve_field(fm, "author") == ""


# ---------------------------------------------------------------------------
# _check_sections – section alias tests
# ---------------------------------------------------------------------------

class TestCheckSections:
    def test_all_required_present(self):
        sections = ["overview", "when to use", "instructions", "output format", "examples", "constraints"]
        issues = []
        points = _check_sections(VALID_BODY, sections, issues)
        errors = [i for i in issues if i.severity == "error"]
        assert errors == []
        assert points >= 45  # at minimum required sections score

    def test_missing_required_section(self):
        sections = ["overview", "instructions"]  # missing "when to use"
        issues = []
        _check_sections(VALID_BODY, sections, issues)
        codes = [i.code for i in issues]
        assert "QA-SEC-WHEN-TO-USE-MISSING" in codes

    def test_section_alias_overview_introduction(self):
        # "introduction" is an alias for "overview"
        sections = ["introduction", "when to use", "instructions"]
        issues = []
        _check_sections(VALID_BODY, sections, issues)
        codes = [i.code for i in issues]
        assert "QA-SEC-OVERVIEW-MISSING" not in codes

    def test_section_alias_prerequisites_satisfies_when_to_use(self):
        # "prerequisites" is an alias for "when to use"
        sections = ["overview", "prerequisites", "core workflow"]
        issues = []
        _check_sections(VALID_BODY, sections, issues)
        codes = [i.code for i in issues]
        assert "QA-SEC-WHEN-TO-USE-MISSING" not in codes
        assert "QA-SEC-INSTRUCTIONS-MISSING" not in codes

    def test_section_alias_core_workflow_satisfies_instructions(self):
        # "core workflow" is an alias for "instructions"
        sections = ["overview", "when to use", "core workflow"]
        issues = []
        _check_sections(VALID_BODY, sections, issues)
        codes = [i.code for i in issues]
        assert "QA-SEC-INSTRUCTIONS-MISSING" not in codes

    def test_section_alias_best_practices_satisfies_constraints(self):
        # "best practices" is an alias for "constraints"
        sections = ["overview", "when to use", "instructions", "output", "complete example", "best practices"]
        issues = []
        _check_sections(VALID_BODY, sections, issues)
        codes = [i.code for i in issues]
        assert "QA-SEC-CONSTRAINTS-MISSING" not in codes

    def test_short_body_warning(self):
        sections = ["overview", "when to use", "instructions"]
        issues = []
        _check_sections("Short.", sections, issues)
        codes = [i.code for i in issues]
        assert "QA-BODY-TOO-SHORT" in codes


# ---------------------------------------------------------------------------
# check_skill (integration)
# ---------------------------------------------------------------------------

class TestCheckSkill:
    def test_valid_skill_file(self, tmp_path):
        skill_file = tmp_path / "SKILL.md"
        content = (
            "---\n"
            + "\n".join(f"{k}: {v}" for k, v in {
                "name": "my-skill",
                "description": "A long enough description that exceeds the minimum length.",
                "version": "1.0.0",
                "author": "test@example.com",
                "license": "MIT",
                "tags": "[test]",
                "compatibility": "Python 3.10+",
            }.items())
            + "\n---\n"
            + VALID_BODY
        )
        skill_file.write_text(content)
        result = check_skill(str(skill_file))
        assert result.passed
        assert result.score > 70

    def test_metadata_nested_version_and_author(self, tmp_path):
        """Skills using metadata.version / metadata.author (microsoft/skills format) should pass."""
        skill_file = tmp_path / "SKILL.md"
        content = (
            "---\n"
            "name: my-skill\n"
            "description: A long enough description that exceeds the minimum length.\n"
            "license: MIT\n"
            "metadata:\n"
            "  author: Microsoft\n"
            "  version: \"1.0.0\"\n"
            "---\n"
            + VALID_BODY
        )
        skill_file.write_text(content)
        result = check_skill(str(skill_file))
        errors = [i for i in result.issues if i.severity == "error"]
        fm_errors = [i for i in errors if "AUTHOR" in i.code or "VERSION" in i.code]
        assert fm_errors == []

    def test_missing_file(self):
        result = check_skill("/nonexistent/SKILL.md")
        assert not result.passed
        assert any(i.code == "QA-FILE-NOT-FOUND" for i in result.issues)

    def test_grade_mapping(self, tmp_path):
        skill_file = tmp_path / "SKILL.md"
        # Minimal content to get a low score
        skill_file.write_text("No frontmatter, no sections.")
        result = check_skill(str(skill_file))
        assert result.grade in ("A", "B", "C", "D", "F")

    def test_example_skill_passes(self):
        example = Path(__file__).parent.parent / "example-skill" / "SKILL.md"
        if not example.exists():
            pytest.skip("example-skill/SKILL.md not present")
        result = check_skill(str(example))
        assert result.passed
        assert result.score >= 80

    def test_microsoft_agents_v2_py_skill_passes(self):
        """The agents-v2-py skill from microsoft/skills should pass quality checks."""
        microsoft_skill = Path(__file__).parent.parent / "skills" / "agents-v2-py" / "SKILL.md"
        if not microsoft_skill.exists():
            pytest.skip("skills/agents-v2-py/SKILL.md not present")
        result = check_skill(str(microsoft_skill))
        error_msgs = [i.message for i in result.issues if i.severity == "error"]
        assert result.passed, f"Expected to pass, issues: {error_msgs}"
        assert result.score >= 60


# ---------------------------------------------------------------------------
# check_skill_directory
# ---------------------------------------------------------------------------

class TestCheckSkillDirectory:
    def test_finds_skill_files(self, tmp_path):
        sub = tmp_path / "skill-a"
        sub.mkdir()
        (sub / "SKILL.md").write_text("---\nname: skill-a\n---\n## Overview\nTest.")
        results = check_skill_directory(str(tmp_path))
        assert len(results) == 1

    def test_empty_directory(self, tmp_path):
        results = check_skill_directory(str(tmp_path))
        assert results == []
