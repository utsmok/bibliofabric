"""Command line interface: list, run, compare."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from bibliofabric_monitor.compare import write_comparison
from bibliofabric_monitor.registry import discover, excluded_apis
from bibliofabric_monitor.runner import Runner

DEFAULT_CONCURRENCY = 6


def _default_env() -> Path:
    """Find the repo root .env by walking up from the working directory."""
    for candidate in [Path.cwd(), *Path.cwd().parents]:
        env = candidate / ".env"
        if env.is_file():
            return env
    return Path.cwd() / ".env"


def cmd_list() -> int:
    """Print included and excluded APIs."""
    specs = discover()
    excluded = excluded_apis()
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
    apis = args.apis.split(",") if args.apis != "all" else ["all"]
    try:
        runner = Runner(
            run_id=args.run_id,
            suite=args.suite,
            out_dir=Path(args.out),
            env_path=Path(args.env) if args.env else _default_env(),
            concurrency=args.concurrency,
            api_names=apis,
        )
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    summary = asyncio.run(runner.run())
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
    run.add_argument("--env", default=None, help="path to .env (default: repo root)")

    compare = sub.add_parser("compare", help="compare two run directories")
    compare.add_argument("run_a")
    compare.add_argument("run_b")
    compare.add_argument(
        "--out", default=None, help="output directory (default: run_b)"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the bibliofabric-monitor script."""
    args = build_parser().parse_args(argv)
    if args.command == "list":
        return cmd_list()
    if args.command == "run":
        return cmd_run(args)
    return cmd_compare(args)


if __name__ == "__main__":
    sys.exit(main())
