"""Unified report generation — text, JSON, and SARIF output."""

from __future__ import annotations

import json
from typing import Optional


def text_report(results: list[dict], aggregate: dict, target: str) -> str:
    """Generate a human-readable text report."""
    lines = []
    lines.append("═══ Nightwatch Audit Report ═══")
    lines.append(f"Target: {target}")
    lines.append(f"Tools run: {aggregate['total']}")
    lines.append(f"  Passed:   {aggregate['passed']}")
    if aggregate["warnings"]:
        lines.append(f"  Warnings: {aggregate['warnings']}")
    if aggregate["errors"]:
        lines.append(f"  Errors:   {aggregate['errors']}")
    if aggregate["timeouts"]:
        lines.append(f"  Timeouts: {aggregate['timeouts']}")
    if aggregate["not_installed"]:
        lines.append(f"  Missing:  {aggregate['not_installed']}")
    lines.append(f"Verdict: {aggregate['overall'].upper()}")
    lines.append("")

    for r in results:
        symbol = {"pass": "✓", "warning": "⚠", "error": "✗", "timeout": "⏱", "not_installed": "∅"}.get(
            r["status"], "?"
        )
        lines.append(f"  {symbol} {r['tool']} — {r['status']}")

        if r.get("findings"):
            f = r["findings"]
            if "error" in f or "warning" in f or "info" in f:
                parts = []
                for k in ("error", "warning", "info"):
                    if k in f and f[k]:
                        parts.append(f"{k}={f[k]}")
                if parts:
                    lines.append(f"      findings: {', '.join(parts)}")
            elif isinstance(f, dict):
                # statistics-style: compressed_bytes, member_count, etc.
                parts = [f"{k}={v}" for k, v in f.items() if isinstance(v, (int, str))]
                if parts:
                    lines.append(f"      stats: {', '.join(parts[:5])}")

        if r.get("stderr"):
            lines.append(f"      stderr: {r['stderr'][:120]}")

    return "\n".join(lines)


def json_report(results: list[dict], aggregate: dict, target: str) -> str:
    """Generate a machine-readable JSON report."""
    data = {
        "nightwatch_version": "0.1.0",
        "target": target,
        "aggregate": aggregate,
        "results": [
            {
                "tool": r["tool"],
                "status": r["status"],
                "exit_code": r["exit_code"],
                "findings": r.get("findings", {}),
                "stderr": r.get("stderr", ""),
            }
            for r in results
        ],
    }
    return json.dumps(data, indent=2)


def sarif_report(results: list[dict], aggregate: dict, target: str) -> str:
    """Generate a SARIF 2.1.0 report for GitHub Code Scanning integration."""
    rules = []
    rule_results = []

    for i, r in enumerate(results):
        rule_id = f"NW-{r['tool'].upper().replace('-','_')[:20]}"
        rules.append({
            "id": rule_id,
            "name": r["tool"],
            "shortDescription": {"text": r.get("tool", "")},
            "defaultConfiguration": {"level": "warning"},
        })

        level = {"pass": "none", "warning": "warning", "error": "error"}.get(
            r["status"], "error"
        )

        rule_results.append({
            "ruleId": rule_id,
            "ruleIndex": i,
            "level": level,
            "message": {
                "text": f"{r['tool']}: {r['status']}"
            },
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {
                            "uri": target,
                        }
                    }
                }
            ],
        })

    sarif = {
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Nightwatch",
                        "version": "0.1.0",
                        "informationUri": "https://github.com/KJ5IRQ/nightwatch",
                        "rules": rules,
                    }
                },
                "results": rule_results,
            }
        ],
    }
    return json.dumps(sarif, indent=2)
