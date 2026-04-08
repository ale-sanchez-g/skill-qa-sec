"""
Main entry point for the skill-qa-sec framework.

Usage:
    python src/main.py <path-to-skill-or-directory> [--report <output.json>] [--fail-on-error]
"""

import argparse
import sys
from pathlib import Path

# Allow running from repository root or from src/
sys.path.insert(0, str(Path(__file__).parent))

from quality_check import check_skill, check_skill_directory
from report import generate_json_report, print_quality_report, print_security_report, print_summary
from security_scan import scan_skill, scan_skill_directory


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate quality and security posture of Skills.md skills.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Check a single skill file
  python src/main.py example-skill/SKILL.md

  # Check all skills in a directory
  python src/main.py .

  # Save JSON report and fail the process on errors
  python src/main.py . --report report.json --fail-on-error
        """,
    )
    parser.add_argument(
        "target",
        help="Path to a SKILL.md file or a directory to search recursively.",
    )
    parser.add_argument(
        "--report",
        default="skill-qa-sec-report.json",
        metavar="FILE",
        help="Path for the JSON report output (default: skill-qa-sec-report.json).",
    )
    parser.add_argument(
        "--fail-on-error",
        action="store_true",
        help="Exit with a non-zero status code if any quality or security check fails.",
    )
    parser.add_argument(
        "--skip-quality",
        action="store_true",
        help="Skip quality checks and run security scans only.",
    )
    parser.add_argument(
        "--skip-security",
        action="store_true",
        help="Skip security scans and run quality checks only.",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    target = Path(args.target)

    quality_results = []
    security_results = []

    # Determine whether target is a single file or a directory
    if target.is_file():
        if not args.skip_quality:
            quality_results.append(check_skill(str(target)))
        if not args.skip_security:
            security_results.append(scan_skill(str(target)))
    elif target.is_dir():
        if not args.skip_quality:
            quality_results = check_skill_directory(str(target))
        if not args.skip_security:
            security_results = scan_skill_directory(str(target))

        if not quality_results and not security_results:
            print(f"⚠️  No SKILL.md files found under '{target}'.")
            return 0
    else:
        print(f"❌ Target not found: {target}", file=sys.stderr)
        return 2

    # Print individual reports
    for result in quality_results:
        print_quality_report(result)

    for result in security_results:
        print_security_report(result)

    # Print summary
    print_summary(quality_results, security_results)

    # Generate JSON report
    report = generate_json_report(quality_results, security_results, args.report)
    print(f"📄 JSON report saved to: {args.report}")
    print(f"   Summary: {report['summary']}")

    # Determine exit code
    if args.fail_on_error:
        quality_failed = any(not r.passed for r in quality_results)
        security_failed = any(not r.passed for r in security_results)
        if quality_failed or security_failed:
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
