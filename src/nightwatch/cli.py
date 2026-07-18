"""Nightwatch CLI — unified audit orchestrator entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from nightwatch.registry import discover, run_tool, aggregate
from nightwatch.report import text_report, json_report, sarif_report
from nightwatch import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nightwatch",
        description="Unified code quality and release-readiness audit orchestrator",
    )
    parser.add_argument("--version", action="version", version=f"nightwatch {__version__}")

    sub = parser.add_subparsers(dest="command")

    # run
    run_parser = sub.add_parser("run", help="Run audit tools against a target")
    run_parser.add_argument(
        "target",
        nargs="?",
        default=".",
        help="Target directory or file to audit (default: current directory)",
    )
    run_parser.add_argument(
        "--format",
        choices=["text", "json", "sarif"],
        default="text",
        help="Output format (default: text)",
    )
    run_parser.add_argument(
        "--tools",
        nargs="*",
        metavar="TOOL",
        help="Specific tools to run (default: all installed tools)",
    )
    run_parser.add_argument(
        "--timeout",
        type=int,
        default=120,
        help="Per-tool timeout in seconds (default: 120)",
    )
    run_parser.add_argument(
        "--skip-missing",
        action="store_true",
        help="Skip tools that aren't installed instead of reporting them as errors",
    )

    # list
    list_parser = sub.add_parser("list", help="List available audit tools")
    list_parser.add_argument(
        "--installed-only",
        action="store_true",
        help="Show only installed tools",
    )

    return parser


def cmd_list(args: argparse.Namespace) -> int:
    """List available tools."""
    tools = discover()
    installed = [t for t in tools if t.installed]
    not_installed = [t for t in tools if not t.installed]

    if args.installed_only:
        for t in installed:
            cats = ", ".join(t.categories)
            print(f"  {t.name:<30} [{cats}]")
            print(f"    {t.description}")
        print(f"\n{len(installed)} tools installed")
        return 0

    print("=== Installed ===")
    for t in installed:
        cats = ", ".join(t.categories)
        print(f"  {t.name:<30} [{cats}]")
        print(f"    {t.description}")
    print(f"\n{len(installed)} tools installed")

    if not_installed:
        print(f"\n=== Not Installed ({len(not_installed)}) ===")
        for t in not_installed:
            print(f"  {t.name}")
        print("\nInstall with: pip install <tool-name>")

    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """Run the audit."""
    target = Path(args.target).resolve()
    tools = discover(only=args.tools)

    if not tools:
        print("No audit tools found. Install some with: pip install <tool-name>", file=sys.stderr)
        print("Run 'nightwatch list' to see available tools.", file=sys.stderr)
        return 2

    print(f"Running {len(tools)} audit tools against {target}...", file=sys.stderr)

    results = []
    for tool in tools:
        print(f"  {tool.name}...", end=" ", flush=True, file=sys.stderr)
        r = run_tool(tool, target, timeout=args.timeout)
        results.append(r)
        print(r["status"], file=sys.stderr)

    agg = aggregate(results)

    if args.format == "json":
        print(json_report(results, agg, str(target)))
    elif args.format == "sarif":
        print(sarif_report(results, agg, str(target)))
    else:
        print(text_report(results, agg, str(target)))

    # Exit code: 0 = pass, 1 = warnings, 2 = errors
    if agg["overall"] == "error":
        return 2
    elif agg["overall"] == "warning":
        return 1
    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "list":
        return cmd_list(args)
    elif args.command == "run":
        return cmd_run(args)
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
