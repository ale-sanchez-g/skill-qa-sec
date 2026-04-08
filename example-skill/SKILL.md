---
name: example-skill
description: >-
  Demonstrates how to structure a valid Skills.md skill for use with
  AI agents. Use this as a starting point for creating your own skills.
version: 1.0.0
author: skills-team@example.com
license: MIT
tags:
  - example
  - getting-started
compatibility: Requires Python 3.10+
---

# Example Skill

## Overview

This skill serves as a reference implementation showing the recommended
structure and metadata for a Skills.md-compliant skill file. It covers all
required and recommended sections so that quality validators report a full
score.

## When to Use

Invoke this skill when you need a boilerplate template to create a new skill
or when you want to understand what a well-formed SKILL.md looks like.
Trigger keywords: **example**, **template**, **getting started**, **boilerplate**.

## Instructions

1. Copy the `example-skill/` directory to your skills directory
   (e.g., `.github/skills/` for GitHub Copilot or `~/.codex/skills/` for Codex).
2. Rename the directory to match your new skill name (lowercase, hyphens only).
3. Update the YAML frontmatter fields:
   - `name`: must match the directory name.
   - `description`: describe what the skill does and include trigger keywords.
   - `version`: start at `1.0.0` and increment using semantic versioning.
   - `author`: your e-mail or GitHub handle.
4. Replace each section body with content specific to your skill.
5. Remove sections you don't need, but keep at minimum: **Overview**,
   **When to Use**, and **Instructions**.
6. Commit the new skill file and open a pull request to share it with your team.

## Output Format

The skill outputs:
- A structured markdown checklist of steps completed.
- A short prose summary of what was done and any caveats.

## Examples

**Input:** "Create a new skill for REST API testing."

**Expected Output:**
- A new directory `api-testing/SKILL.md` with appropriate frontmatter.
- Sections describing how to design, run, and report on REST API tests.
- A brief summary confirming the file was created.

## Constraints

- Do not include production credentials or secrets of any kind.
- Keep the skill focused on a single concern; create separate skills for unrelated tasks.
- Follow the naming convention: lowercase letters, digits, and hyphens only.
- Ensure the `version` field follows semantic versioning (`MAJOR.MINOR.PATCH`).
