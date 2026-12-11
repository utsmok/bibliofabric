#!/usr/bin/env bash
# Release gate for bibliofabric, driven by the contract monitor in
# /home/dockeruser/oa-paper/monitor.
#
# What it does:
#   1. Runs the monitor once (`run --suite all --apis all`) against the live
#      APIs, with bibliofabric loaded from this checkout through
#      `uv run --project <monitor> --frozen --with-editable <checkout>`.
#      The monitor sends each probe with bare httpx and repeats it through
#      bibliofabric, then classifies both outcomes. The oa-paper lockfile is
#      never updated (`--frozen`) and no oa-paper file is edited.
#   2. Compares the new run with the previous stored run (the baseline).
#      Runs live in $GATE_OUT_DIR (default
#      ~/.local/share/bibliofabric-monitor/runs) as gate-<UTC timestamp>
#      directories. The first invocation records the baseline and exits 0.
#   3. Prints the comparison report and fails when the comparison shows a
#      regression attributable to bibliofabric.
#
# Regression rule (what makes the gate exit non-zero), taken from the
# monitor's own compare semantics:
#   * Any targeted verdict with client_worse true: a client outcome that was
#     CLIENT_RETURNED_CORRECT or CLIENT_GUARDED dropped to
#     CLIENT_RETURNED_SILENT, CLIENT_RAISED, or CLIENT_ERROR_UNTYPED, or
#     CLIENT_RAISED dropped to CLIENT_ERROR_UNTYPED. This covers client
#     errors where bare HTTP succeeded (WORKAROUND_HARM) and typed errors
#     that turned into crashes.
#   * Any result row in the new run with client_outcome
#     client_error_untyped: the monitor classifies a non-bibliofabric
#     exception as a library bug, whether the bare request succeeded or not.
# Not regressions: battery_changes (upstream behavior changes where the
# client mirrors the API), NEW_CONTRACT_BREAK without a worse client
# outcome (a new upstream defect the client still handles), and
# INCONCLUSIVE or SKIPPED verdicts. They are printed, not fatal.
#
# If the monitor is not installed (CI, another machine), the script prints a
# skip message and exits 0, so CI gates do not break.
#
# Environment:
#   MONITOR_DIR        monitor project directory
#                      (default /home/dockeruser/oa-paper/monitor)
#   GATE_OUT_DIR       directory for stored runs
#                      (default ~/.local/share/bibliofabric-monitor/runs)
#   GATE_ENV_FILE      .env with API credentials passed to the monitor as
#                      --env (default /home/dockeruser/oa-paper/.env)
#   GATE_REQUIRE_MAIN  set to 1 to skip unless HEAD is main; the nightly
#                      timer sets this so it never gates a feature branch
#
# Exit codes: 0 pass or skip; 1 regression; 2 setup error.

set -euo pipefail

CHECKOUT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PKG="$CHECKOUT/packages/bibliofabric"
MONITOR_DIR="${MONITOR_DIR:-/home/dockeruser/oa-paper/monitor}"
OUT_DIR="${GATE_OUT_DIR:-$HOME/.local/share/bibliofabric-monitor/runs}"
ENV_FILE="${GATE_ENV_FILE:-/home/dockeruser/oa-paper/.env}"

skip() {
	echo "monitor-gate: skip: $*"
	exit 0
}

die() {
	echo "monitor-gate: error: $*" >&2
	exit 2
}

command -v uv >/dev/null 2>&1 || skip "uv is not installed"
command -v jq >/dev/null 2>&1 || die "jq is required"
[[ -f "$MONITOR_DIR/pyproject.toml" ]] || skip "monitor not found at $MONITOR_DIR"
[[ -d "$PKG" ]] || die "bibliofabric package not found at $PKG"

if [[ "${GATE_REQUIRE_MAIN:-0}" == "1" ]]; then
	branch="$(git -C "$CHECKOUT" rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)"
	[[ "$branch" == "main" ]] || skip "HEAD is '$branch'; the nightly gate runs against main"
fi

mkdir -p "$OUT_DIR"
run_id="gate-$(date -u +%Y%m%dT%H%M%SZ)"
run_dir="$OUT_DIR/$run_id"
baseline="$(find "$OUT_DIR" -mindepth 1 -maxdepth 1 -type d -name 'gate-*' -print | sort | tail -n 1)"

env_args=()
[[ -f "$ENV_FILE" ]] && env_args+=(--env "$ENV_FILE")

run_monitor() {
	uv run --project "$MONITOR_DIR" --frozen --with-editable "$PKG" \
		bibliofabric-monitor "$@"
}

echo "monitor-gate: running suite all against $CHECKOUT as $run_id"
run_monitor run --suite all --apis all --run-id "$run_id" --out "$run_dir" \
	"${env_args[@]}"

if [[ -z "$baseline" ]]; then
	echo "monitor-gate: first run; baseline recorded at $run_dir"
	exit 0
fi

compare_dir="$run_dir/compare"
run_monitor compare "$baseline" "$run_dir" --out "$compare_dir"

echo
cat "$compare_dir/compare.md"

regressions="$(jq -r '
	.targeted[]
	| select(.client_worse == true)
	| "REGRESSION targeted \(.api) \(.probe_id): \(.verdict) (\(.reason)); client \(.a.client_outcome) -> \(.b.client_outcome)"
' "$compare_dir/compare.json")"

untyped="$(jq -r '
	select(.client_outcome == "client_error_untyped")
	| "REGRESSION \(.kind) \(.api) \(.probe): untyped client error"
' "$run_dir/results.jsonl")"

fail=0
if [[ -n "$regressions" ]]; then
	echo "monitor-gate: client outcome got worse (bibliofabric regression):"
	echo "$regressions"
	fail=1
fi
if [[ -n "$untyped" ]]; then
	echo "monitor-gate: untyped client errors (library bugs):"
	echo "$untyped"
	fail=1
fi
if [[ "$fail" == "1" ]]; then
	echo
	echo "monitor-gate: FAILED; full comparison at $compare_dir"
	exit 1
fi

battery_changes="$(jq '.battery_changes | length' "$compare_dir/compare.json")"
echo
echo "monitor-gate: no bibliofabric-attributable regression; $battery_changes upstream battery change(s); comparison at $compare_dir"
