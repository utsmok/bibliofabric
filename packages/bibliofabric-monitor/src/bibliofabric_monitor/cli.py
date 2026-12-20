"""Command line interface: list, run, compare, report, guard."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from bibliofabric_monitor.compare import write_comparison
from bibliofabric_monitor.guard import SecretLeakError, scan_directory
from bibliofabric_monitor.registry import discover, excluded_apis
from bibliofabric_monitor.report import (
    DEFAULT_DATA_REF,
    DEFAULT_DATA_REPO,
    build_report,
)
from bibliofabric_monitor.runner import Runner
from bibliofabric_monitor.transport import (
    DEFAULT_MAX_REQUESTS_PER_API,
    load_credentials,
)

DEFAULT_CONCURRENCY = 6
MAX_PRINTED_HITS = 20


def _default_env() -> Path:
    """Find the repo root .env by walking up from the working directory."""
    for candidate in [Path.cwd(), *Path.cwd().parents]:
        env = candidate / ".env"
        if env.is_file():
            return env
    return Path.cwd() / ".env"


def cmd_list() -> int:
    """Print included and excluded APIs."""
    credentials = load_credentials(_default_env())
    specs = discover(credentials=credentials)
    excluded = excluded_apis(credentials)
    for name in sorted(specs):
        spec = specs[name]
        print(
            f"{name}: battery {len(spec.battery.cases)} cases, "
            f"targeted {len(spec.targeted)} probes"
        )
    for name in sorted(excluded):
        print(f"{name}: excluded ({excluded[name]})")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """Run the selected suite and print a short summary."""
    apis = (
        [name.strip() for name in args.apis.split(",") if name.strip()]
        if args.apis != "all"
        else ["all"]
    )
    try:
        runner = Runner(
            run_id=args.run_id,
            suite=args.suite,
            out_dir=Path(args.out),
            env_path=Path(args.env) if args.env else _default_env(),
            concurrency=args.concurrency,
            api_names=apis,
            max_requests_per_api=args.max_requests_per_api,
        )
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    try:
        summary = asyncio.run(runner.run())
    except SecretLeakError as error:
        print(f"error: {error}", file=sys.stderr)
        print("error: the run directory must not be published", file=sys.stderr)
        return 2
    print(f"run {args.run_id} written to {args.out}")
    print(json.dumps(summary.get("probes", {}), indent=2, sort_keys=True))
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    """Compare two run directories and write compare.json and compare.md."""
    out_dir = Path(args.out) if args.out else None
    payload, target = write_comparison(Path(args.run_a), Path(args.run_b), out_dir)
    confirmed = sum(1 for t in payload["targeted"] if t["verdict"] == "CONFIRMED_QUIRK")
    print(
        f"compare written to {target}/compare.json and {target}/compare.md; "
        f"{len(payload['battery_changes'])} battery change(s), "
        f"{confirmed} confirmed quirk(s)"
    )
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    """Generate the Markdown report into the docs output directory."""
    target = build_report(
        Path(args.runs_dir),
        Path(args.out),
        data_repo=args.data_repo,
        data_ref=args.data_ref,
    )
    print(f"report written to {target}")
    return 0


def cmd_guard(args: argparse.Namespace) -> int:
    """Scan a run directory for secret values; exit 1 on any hit."""
    env = load_credentials(Path(args.env) if args.env else _default_env())
    hits = scan_directory(Path(args.run_dir), env)
    if not hits:
        print(f"guard: {args.run_dir} is clean")
        return 0
    for hit in hits[:MAX_PRINTED_HITS]:
        print(f"guard: HIT: {hit.describe()}", file=sys.stderr)
    if len(hits) > MAX_PRINTED_HITS:
        print(
            f"guard: ... and {len(hits) - MAX_PRINTED_HITS} more hits", file=sys.stderr
        )
    print(
        f"guard: {len(hits)} secret hit(s) in {args.run_dir};"
        " delete the run directory; do not publish it",
        file=sys.stderr,
    )
    return 1


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="bibliofabric-monitor",
        description="External contract monitor for scholarly metadata APIs.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="list included and excluded APIs")

    run = sub.add_parser("run", help="run a suite against live APIs")
    run.add_argument("--suite", choices=["battery", "targeted", "all"], default="all")
    run.add_argument("--apis", default="all", help="all, or a comma-separated list")
    run.add_argument("--out", required=True, help="run output directory")
    run.add_argument("--run-id", required=True)
    run.add_argument("--concurrency", type=int, default=DEFAULT_CONCURRENCY)
    run.add_argument(
        "--max-requests-per-api",
        type=int,
        default=DEFAULT_MAX_REQUESTS_PER_API,
        help="per-API HTTP request budget cap",
    )
    run.add_argument("--env", default=None, help="path to .env (default: repo root)")

    compare = sub.add_parser("compare", help="compare two run directories")
    compare.add_argument("run_a")
    compare.add_argument("run_b")
    compare.add_argument(
        "--out", default=None, help="output directory (default: run_b)"
    )

    report = sub.add_parser("report", help="generate the Markdown docs report")
    report.add_argument("--runs-dir", required=True, help="run store (runs/<id>/ dirs)")
    report.add_argument("--out", required=True, help="output directory (docs/monitor)")
    report.add_argument(
        "--data-repo",
        default=DEFAULT_DATA_REPO,
        help="GitHub owner/repo that hosts the monitor-data branch",
    )
    report.add_argument(
        "--data-ref",
        default=DEFAULT_DATA_REF,
        help="branch name or commit the data links pin to; the docs deploy"
        " passes the fetched monitor-data commit",
    )

    guard = sub.add_parser("guard", help="scan a run directory for secret values")
    guard.add_argument("--run-dir", required=True)
    guard.add_argument("--env", default=None, help="path to .env (default: repo root)")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the bibliofabric-monitor script."""
    args = build_parser().parse_args(argv)
    if args.command == "list":
        return cmd_list()
    if args.command == "run":
        return cmd_run(args)
    if args.command == "report":
        return cmd_report(args)
    if args.command == "guard":
        return cmd_guard(args)
    return cmd_compare(args)


if __name__ == "__main__":
    sys.exit(main())
