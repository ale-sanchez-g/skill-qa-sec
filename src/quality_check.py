"""
Quality checker for Skills.md framework.

Validates SKILL.md files against quality metrics including:
- Required YAML frontmatter fields
- Documentation section completeness
- Naming convention compliance
- Description quality
"""

import re
import yaml
from dataclasses import dataclass, field
from pathlib import Path


REQUIRED_FRONTMATTER_FIELDS = ["name", "description", "version", "author"]
RECOMMENDED_FRONTMATTER_FIELDS = ["license", "tags", "compatibility"]

REQUIRED_SECTIONS = [
    "overview",
    "when to use",
    "instructions",
]
RECOMMENDED_SECTIONS = [
    "output format",
    "examples",
    "constraints",
]

# Minimum character lengths for quality checks
MIN_DESCRIPTION_LENGTH = 30
MIN_OVERVIEW_LENGTH = 50
MIN_INSTRUCTIONS_LENGTH = 100

NAME_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")
SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass
class QualityIssue:
    severity: str  # "error", "warning", "info"
    code: str
    message: str


@dataclass
class QualityResult:
    skill_path: str
    score: float = 0.0
    max_score: float = 100.0
    issues: list = field(default_factory=list)
    frontmatter: dict = field(default_factory=dict)
    sections: list = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    @property
    def grade(self) -> str:
        if self.score >= 90:
            return "A"
        if self.score >= 80:
            return "B"
        if self.score >= 70:
            return "C"
        if self.score >= 60:
            return "D"
        return "F"


def _parse_skill_md(content: str) -> tuple[dict, str]:
    """Parse YAML frontmatter and body from a SKILL.md file."""
    frontmatter = {}
    body = content

    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                frontmatter = yaml.safe_load(parts[1]) or {}
            except yaml.YAMLError:
                frontmatter = {}
            body = parts[2]

    return frontmatter, body


def _extract_sections(body: str) -> list[str]:
    """Return a lowercased list of section headings found in the Markdown body."""
    headings = re.findall(r"^#{1,3}\s+(.+)$", body, re.MULTILINE)
    return [h.strip().lower() for h in headings]


def _check_frontmatter(frontmatter: dict, issues: list) -> float:
    """
    Validate frontmatter fields.
    Returns points earned (out of 40).
    """
    points = 0.0
    points_per_required = 8  # 4 fields × 8 pts = 32 pts
    points_per_recommended = 2  # 3 fields × 2 pts + 2 bonus = 8 pts

    for f in REQUIRED_FRONTMATTER_FIELDS:
        if f not in frontmatter or not frontmatter[f]:
            issues.append(
                QualityIssue(
                    severity="error",
                    code=f"QA-FM-{f.upper()}-MISSING",
                    message=f"Required frontmatter field '{f}' is missing or empty.",
                )
            )
        else:
            points += points_per_required

    # Validate name format
    name = frontmatter.get("name", "")
    if name and not NAME_PATTERN.match(str(name)):
        issues.append(
            QualityIssue(
                severity="error",
                code="QA-FM-NAME-FORMAT",
                message=(
                    f"Skill name '{name}' must be lowercase, start with a letter, "
                    "and contain only letters, digits, and hyphens."
                ),
            )
        )

    # Validate version follows semver
    version = frontmatter.get("version", "")
    if version and not SEMVER_PATTERN.match(str(version)):
        issues.append(
            QualityIssue(
                severity="warning",
                code="QA-FM-VERSION-FORMAT",
                message=f"Version '{version}' should follow semantic versioning (MAJOR.MINOR.PATCH).",
            )
        )

    # Check description length
    description = str(frontmatter.get("description", ""))
    if description and len(description) < MIN_DESCRIPTION_LENGTH:
        issues.append(
            QualityIssue(
                severity="warning",
                code="QA-FM-DESC-SHORT",
                message=(
                    f"Frontmatter description is too short ({len(description)} chars). "
                    f"Minimum recommended: {MIN_DESCRIPTION_LENGTH} chars."
                ),
            )
        )

    # Recommended fields
    for f in RECOMMENDED_FRONTMATTER_FIELDS:
        if f not in frontmatter or not frontmatter[f]:
            issues.append(
                QualityIssue(
                    severity="info",
                    code=f"QA-FM-{f.upper()}-MISSING",
                    message=f"Recommended frontmatter field '{f}' is missing.",
                )
            )
        else:
            points += points_per_recommended

    # Bonus for having all recommended fields
    if all(f in frontmatter and frontmatter[f] for f in RECOMMENDED_FRONTMATTER_FIELDS):
        points += 2

    return min(points, 40.0)


def _check_sections(body: str, sections: list[str], issues: list) -> float:
    """
    Validate documentation sections.
    Returns points earned (out of 60).
    """
    points = 0.0
    points_per_required = 15  # 3 sections × 15 pts = 45 pts
    points_per_recommended = 5  # 3 sections × 5 pts = 15 pts

    for sec in REQUIRED_SECTIONS:
        if not any(sec in s for s in sections):
            issues.append(
                QualityIssue(
                    severity="error",
                    code=f"QA-SEC-{sec.upper().replace(' ', '-')}-MISSING",
                    message=f"Required section '{sec.title()}' is missing from the skill body.",
                )
            )
        else:
            points += points_per_required

    for sec in RECOMMENDED_SECTIONS:
        if not any(sec in s for s in sections):
            issues.append(
                QualityIssue(
                    severity="info",
                    code=f"QA-SEC-{sec.upper().replace(' ', '-')}-MISSING",
                    message=f"Recommended section '{sec.title()}' is missing from the skill body.",
                )
            )
        else:
            points += points_per_recommended

    # Check body length as a proxy for documentation depth
    body_stripped = body.strip()
    if len(body_stripped) < MIN_INSTRUCTIONS_LENGTH:
        issues.append(
            QualityIssue(
                severity="warning",
                code="QA-BODY-TOO-SHORT",
                message=(
                    f"Skill body content is very short ({len(body_stripped)} chars). "
                    "Consider adding more detailed instructions."
                ),
            )
        )

    return min(points, 60.0)


def check_skill(skill_path: str) -> QualityResult:
    """
    Run quality checks on a single SKILL.md file.

    Args:
        skill_path: Path to the SKILL.md file.

    Returns:
        QualityResult with score, grade, and list of issues.
    """
    result = QualityResult(skill_path=skill_path)
    path = Path(skill_path)

    if not path.exists():
        result.issues.append(
            QualityIssue(
                severity="error",
                code="QA-FILE-NOT-FOUND",
                message=f"SKILL.md file not found: {skill_path}",
            )
        )
        return result

    content = path.read_text(encoding="utf-8")

    frontmatter, body = _parse_skill_md(content)
    sections = _extract_sections(body)

    result.frontmatter = frontmatter
    result.sections = sections

    fm_points = _check_frontmatter(frontmatter, result.issues)
    sec_points = _check_sections(body, sections, result.issues)

    result.score = round(fm_points + sec_points, 1)
    return result


def check_skill_directory(directory: str) -> list[QualityResult]:
    """
    Recursively find and check all SKILL.md files under a directory.

    Args:
        directory: Root directory to search.

    Returns:
        List of QualityResult for each SKILL.md found.
    """
    root = Path(directory)
    skill_files = list(root.rglob("SKILL.md"))

    if not skill_files:
        return []

    return [check_skill(str(p)) for p in skill_files]
