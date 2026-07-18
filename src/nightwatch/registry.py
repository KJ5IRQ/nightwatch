"""Tool registry — discovers and catalogs installed Nightwatch audit tools.

Each tool is a pip-installed CLI command. The registry maps tool names to their
metadata: description, categories, target types, and how to invoke them.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class Tool:
    name: str
    command: str
    description: str = ""
    categories: list[str] = field(default_factory=list)
    target_type: str = "directory"  # directory | file | archive
    priority: int = 50  # lower = runs first

    @property
    def installed(self) -> bool:
        return _which(self.command) is not None


# --- Built-in tool catalog ---
# These are the tools Nightwatch built across 4 nights.
# Each entry maps to a pip-installed CLI command.

BUILTIN_TOOLS: dict[str, Tool] = {
    # ── Release Pipeline (Night 1) ──
    "artifact-audit": Tool(
        name="artifact-audit",
        command="artifact-audit",
        description="Verify release archives for structural hazards without extracting",
        categories=["release", "security"],
        target_type="archive",
        priority=10,
    ),
    "release-notes-linter": Tool(
        name="release-notes-linter",
        command="release-notes-linter",
        description="Check release-note markdown for broken references, duplicate headings, missing categories",
        categories=["release", "docs"],
        target_type="file",
        priority=20,
    ),
    "release-note-linter": Tool(
        name="release-note-linter",
        command="release-note-linter",
        description="Check changelog structure, unreleased sections, and version consistency",
        categories=["release", "docs"],
        target_type="file",
        priority=21,
    ),
    "ci-log-summarizer": Tool(
        name="ci-log-summarizer",
        command="ci-log-summarizer",
        description="Extract actionable failures from CI test logs",
        categories=["ci", "testing"],
        target_type="file",
        priority=30,
    ),

    # ── Security & Hygiene (Night 2) ──
    "shell-safety-audit": Tool(
        name="shell-safety-audit",
        command="shell-safety-audit",
        description="Find unsafe terminal-control rendering in CLI tools",
        categories=["security", "code"],
        target_type="directory",
        priority=15,
    ),
    "pyproject-policy-check": Tool(
        name="pyproject-policy-check",
        command="pyproject-policy-check",
        description="Enforce packaging policy on pyproject.toml",
        categories=["packaging", "policy"],
        target_type="file",
        priority=22,
    ),
    "repo-hygiene-report": Tool(
        name="repo-hygiene-report",
        command="repo-hygiene-report",
        description="Summarize actionable repository hygiene gaps",
        categories=["hygiene", "repo"],
        target_type="directory",
        priority=25,
    ),
    "env-file-audit": Tool(
        name="env-file-audit",
        command="env-file-audit",
        description="Find committed environment files with likely secrets",
        categories=["security", "secrets"],
        target_type="directory",
        priority=12,
    ),
    "markdown-link-audit": Tool(
        name="markdown-link-audit",
        command="markdown-link-audit",
        description="Find broken local Markdown links without network access",
        categories=["docs", "correctness"],
        target_type="directory",
        priority=23,
    ),
    "duplicate-file-report": Tool(
        name="duplicate-file-report",
        command="duplicate-file-report",
        description="Identify duplicate files by content hash",
        categories=["hygiene", "repo"],
        target_type="directory",
        priority=40,
    ),

    # ── Format Audit Ecosystem (Night 3) ──
    "tree-manifest": Tool(
        name="tree-manifest",
        command="tree-manifest",
        description="Create deterministic filesystem manifests for integrity comparison",
        categories=["integrity", "repo"],
        target_type="directory",
        priority=45,
    ),
    "jsonl-audit": Tool(
        name="jsonl-audit",
        command="jsonl-audit",
        description="Validate JSON Lines files",
        categories=["data", "format"],
        target_type="directory",
        priority=50,
    ),
    "ini-audit": Tool(
        name="ini-audit",
        command="ini-audit",
        description="Validate INI files",
        categories=["config", "format"],
        target_type="directory",
        priority=50,
    ),
    "yaml-frontmatter": Tool(
        name="yaml-frontmatter",
        command="yaml-frontmatter",
        description="Extract and validate YAML front matter from Markdown",
        categories=["docs", "format"],
        target_type="directory",
        priority=50,
    ),
    "markdown-toc": Tool(
        name="markdown-toc",
        command="markdown-toc",
        description="Extract heading tables of contents, detect duplicate anchors",
        categories=["docs", "structure"],
        target_type="directory",
        priority=50,
    ),
    "text-normalize": Tool(
        name="text-normalize",
        command="text-normalize",
        description="Report Unicode and whitespace normalization differences",
        categories=["text", "quality"],
        target_type="directory",
        priority=60,
    ),
    "line-ending-audit": Tool(
        name="line-ending-audit",
        command="line-ending-audit",
        description="Report line-ending styles and mixed-ending violations",
        categories=["text", "quality"],
        target_type="directory",
        priority=60,
    ),
    "gitignore-audit": Tool(
        name="gitignore-audit",
        command="gitignore-audit",
        description="Explain which paths match .gitignore patterns",
        categories=["repo", "quality"],
        target_type="directory",
        priority=55,
    ),
    "csv-dialect-audit": Tool(
        name="csv-dialect-audit",
        command="csv-dialect-audit",
        description="Sample CSV files for delimiter, row-width, malformed summaries",
        categories=["data", "format"],
        target_type="directory",
        priority=50,
    ),

    # ── Infrastructure (Night 3-4) ──
    "nginx-config-audit": Tool(
        name="nginx-config-audit",
        command="nginx-config-audit",
        description="Inventory Nginx directives, flag duplicate listen bindings",
        categories=["infra", "config"],
        target_type="directory",
        priority=50,
    ),
    "dockerfile-audit": Tool(
        name="dockerfile-audit",
        command="dockerfile-audit",
        description="Inventory Dockerfile instructions, flag unsafe base images",
        categories=["infra", "docker"],
        target_type="directory",
        priority=50,
    ),
    "requirements-audit": Tool(
        name="requirements-audit",
        command="requirements-audit",
        description="Parse requirements files for normalized packages and duplicates",
        categories=["packaging", "deps"],
        target_type="directory",
        priority=50,
    ),
    "sqlite-schema-audit": Tool(
        name="sqlite-schema-audit",
        command="sqlite-schema-audit",
        description="Inventory SQLite tables, columns, indexes, foreign keys",
        categories=["data", "schema"],
        target_type="file",
        priority=60,
    ),
    "config-snapshot-diff": Tool(
        name="config-snapshot-diff",
        command="config-snapshot-diff",
        description="Deterministic semantic diffs for configuration snapshots",
        categories=["config", "diff"],
        target_type="directory",
        priority=50,
    ),
    "makefile-audit": Tool(
        name="makefile-audit",
        command="makefile-audit",
        description="Inventory Makefile targets, duplicate definitions",
        categories=["build", "quality"],
        target_type="directory",
        priority=55,
    ),
    "archive-index": Tool(
        name="archive-index",
        command="archive-index",
        description="Inventory archive members with size and duplicate summaries",
        categories=["release", "data"],
        target_type="archive",
        priority=50,
    ),
    "http-header-audit": Tool(
        name="http-header-audit",
        command="http-header-audit",
        description="Parse HTTP response headers for duplicates and security gaps",
        categories=["security", "web"],
        target_type="file",
        priority=60,
    ),
    "robots-audit": Tool(
        name="robots-audit",
        command="robots-audit",
        description="Parse robots.txt rules for user-agent and directive summaries",
        categories=["web", "config"],
        target_type="file",
        priority=60,
    ),
    "json-pointer-audit": Tool(
        name="json-pointer-audit",
        command="json-pointer-audit",
        description="Validate JSON Pointer expressions against documents",
        categories=["data", "testing"],
        target_type="file",
        priority=60,
    ),
    "env-template-check": Tool(
        name="env-template-check",
        command="env-template-check",
        description="Compare .env files against templates for missing/extra keys",
        categories=["config", "security"],
        target_type="directory",
        priority=50,
    ),
    "html-outline": Tool(
        name="html-outline",
        command="html-outline",
        description="Extract document outlines and link inventories from HTML",
        categories=["web", "docs"],
        target_type="directory",
        priority=60,
    ),
}


def _which(cmd: str) -> Optional[Path]:
    """Find a command on PATH. Returns None if not found."""
    import shutil
    path = shutil.which(cmd)
    return Path(path) if path else None


def discover(only: Optional[list[str]] = None) -> list[Tool]:
    """Return installed tools, optionally filtered to a specific list.

    Tools are sorted by priority (lower = runs first).
    """
    tools = []
    for name, tool in BUILTIN_TOOLS.items():
        if not tool.installed:
            continue
        if only is not None and name not in only:
            continue
        tools.append(tool)
    tools.sort(key=lambda t: t.priority)
    return tools


def run_tool(tool: Tool, target: Path, timeout: int = 120) -> dict:
    """Run a single audit tool against a target path.

    Returns a dict with: tool, exit_code, stdout, stderr, findings_count, status
    """
    result = {
        "tool": tool.name,
        "command": tool.command,
        "target": str(target),
        "exit_code": -1,
        "stdout": "",
        "stderr": "",
        "status": "error",
        "findings": {},
    }

    # Detect the right output flag for this tool
    try:
        help_out = subprocess.run(
            [tool.command, "--help"], capture_output=True, text=True, timeout=5
        ).stdout
    except Exception:
        help_out = ""
    if "--format" in help_out:
        args = [tool.command, "--format", "json", str(target)]
    elif "--json" in help_out:
        args = [tool.command, "--json", str(target)]
    else:
        args = [tool.command, str(target)]

    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        result["exit_code"] = proc.returncode
        result["stdout"] = proc.stdout.strip()
        result["stderr"] = proc.stderr.strip()

        if proc.returncode == 0:
            result["status"] = "pass"
        elif proc.returncode == 1:
            result["status"] = "warning"
        elif proc.returncode == 2:
            result["status"] = "error"
        else:
            result["status"] = "error"

        # Try to parse JSON output for findings count
        if proc.stdout.strip().startswith("{"):
            try:
                data = json.loads(proc.stdout)
                if "summary" in data:
                    result["findings"] = data["summary"]
                elif "statistics" in data:
                    result["findings"] = data["statistics"]
            except json.JSONDecodeError:
                pass

    except subprocess.TimeoutExpired:
        result["status"] = "timeout"
        result["stderr"] = f"timed out after {timeout}s"
    except FileNotFoundError:
        result["status"] = "not_installed"
        result["stderr"] = f"command not found: {tool.command}"
    except Exception as exc:
        result["status"] = "error"
        result["stderr"] = str(exc)

    return result


def aggregate(results: list[dict]) -> dict:
    """Aggregate results from multiple tools into a summary."""
    total = len(results)
    passed = sum(1 for r in results if r["status"] == "pass")
    warnings = sum(1 for r in results if r["status"] == "warning")
    errors = sum(1 for r in results if r["status"] == "error")
    timeouts = sum(1 for r in results if r["status"] == "timeout")
    not_installed = sum(1 for r in results if r["status"] == "not_installed")

    # Determine overall status
    if errors > 0 or timeouts > 0:
        overall = "error"
    elif warnings > 0:
        overall = "warning"
    elif not_installed == total:
        overall = "error"
    else:
        overall = "pass"

    return {
        "total": total,
        "passed": passed,
        "warnings": warnings,
        "errors": errors,
        "timeouts": timeouts,
        "not_installed": not_installed,
        "overall": overall,
    }
