#!/usr/bin/env bash
# Release gate and local nightly runner for bibliofabric, driven by the in-repo
# contract monitor at packages/bibliofabric-monitor.
#
# What it does:
#   1. Optionally checks out origin/main in a clean temporary detached worktree
#      (when GATE_WORKTREE=1) so the run is never affected by local edits or
#      feature branches.
#   2. Runs the monitor once (`run --suite all --apis all`) against live APIs.
#   3. Compares the new run against the previous stored baseline (from
#      origin/monitor-data when GATE_PUBLISH=1, else local GATE_OUT_DIR).
#   4. Runs the fail-closed secret guard (`bibliofabric-monitor guard`) before
#      anything leaves the host. On any hit, deletes the run directory and
#      exits non-zero without pushing or filing issues.
#   5. When GATE_PUBLISH=1, pushes the sanitized run to origin/monitor-data
#      and triggers `.github/workflows/docs.yml` via `gh workflow run`.
#   6. Evaluates the bibliofabric regression rule; on regression, exits 1 and
#      (when GATE_ALERT_ISSUE=1) opens or updates one pinned GitHub issue with
#      a sanitized summary only (zero secrets, zero response bodies).
#
# Exit codes: 0 pass or skip; 1 regression or guard failure; 2 setup error.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${GATE_OUT_DIR:-$HOME/.local/share/bibliofabric-monitor/runs}"
ENV_FILE="${GATE_ENV_FILE:-$REPO_DIR/.env}"
GH_REPO="${GATE_GH_REPO:-utsmok/bibliofabric}"
ISSUE_TITLE="Nightly monitor regression alert"

WORKTREE_DIR=""
DATA_WT=""
cleanup() {
	if [[ -n "$WORKTREE_DIR" && -d "$WORKTREE_DIR" ]]; then
		git -C "$REPO_DIR" worktree remove --force "$WORKTREE_DIR" >/dev/null 2>&1 || rm -rf "$WORKTREE_DIR"
	fi
	if [[ -n "$DATA_WT" && -d "$DATA_WT" ]]; then
		git -C "$REPO_DIR" worktree remove --force "$DATA_WT" >/dev/null 2>&1 || rm -rf "$DATA_WT"
	fi
}
trap cleanup EXIT

skip() {
	echo "monitor-gate: skip: $*"
	exit 0
}

die() {
	echo "monitor-gate: error: $*" >&2
	exit 2
}

command -v uv >/dev/null 2>&1 || die "uv is not on PATH ($PATH)"
command -v jq >/dev/null 2>&1 || die "jq is required"

CHECKOUT="$REPO_DIR"
if [[ "${GATE_WORKTREE:-0}" == "1" ]]; then
	git -C "$REPO_DIR" fetch origin main --quiet || die "failed to fetch origin/main"
	WORKTREE_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bibliofabric-monitor-src.XXXXXX")"
	git -C "$REPO_DIR" worktree add --detach "$WORKTREE_DIR" origin/main --quiet \
		|| die "failed to create detached worktree of origin/main"
	CHECKOUT="$WORKTREE_DIR"
elif [[ "${GATE_REQUIRE_MAIN:-0}" == "1" ]]; then
	branch="$(git -C "$CHECKOUT" rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)"
	[[ "$branch" == "main" ]] || skip "HEAD is '$branch'; the nightly gate runs against main"
fi

PKG="$CHECKOUT/packages/bibliofabric"
MONITOR_DIR="${MONITOR_DIR:-$CHECKOUT/packages/bibliofabric-monitor}"
[[ -d "$MONITOR_DIR" ]] || skip "monitor not found at $MONITOR_DIR"
[[ -d "$PKG" ]] || die "bibliofabric package not found at $PKG"

mkdir -p "$OUT_DIR"
if [[ "${GATE_PUBLISH:-0}" == "1" ]]; then
	run_id="nightly-$(date -u +%Y%m%dT%H%M%SZ)"
else
	run_id="gate-$(date -u +%Y%m%dT%H%M%SZ)"
fi
run_dir="$OUT_DIR/$run_id"
git_sha="$(git -C "$CHECKOUT" rev-parse --short HEAD 2>/dev/null || echo unknown)"

env_args=()
[[ -f "$ENV_FILE" ]] && env_args+=(--env "$ENV_FILE")

if [[ -n "${MONITOR_DIR:-}" && "$MONITOR_DIR" != "$CHECKOUT/packages/bibliofabric-monitor" ]]; then
	run_monitor() {
		uv run --project "$MONITOR_DIR" --frozen --with-editable "$PKG" \
			bibliofabric-monitor "$@"
	}
else
	run_monitor() {
		uv run --directory "$CHECKOUT" --frozen \
			--package bibliofabric-monitor bibliofabric-monitor "$@"
	}
fi

# Resolve baseline: prefer origin/monitor-data when publishing, else local runs.
baseline=""
if [[ "${GATE_PUBLISH:-0}" == "1" ]]; then
	if git -C "$REPO_DIR" ls-remote --exit-code origin monitor-data >/dev/null 2>&1; then
		git -C "$REPO_DIR" fetch --depth 1 origin monitor-data --quiet
		DATA_WT="$(mktemp -d "${TMPDIR:-/tmp}/bibliofabric-monitor-data.XXXXXX")"
		git -C "$REPO_DIR" worktree add --detach "$DATA_WT" FETCH_HEAD --quiet
		if [[ -d "$DATA_WT/runs" ]]; then
			baseline="$(find "$DATA_WT/runs" -mindepth 1 -maxdepth 1 -type d -name 'nightly-*' -print | sort | tail -n 1 || true)"
		fi
	fi
fi
if [[ -z "$baseline" ]]; then
	baseline="$(find "$OUT_DIR" -mindepth 1 -maxdepth 1 -type d \( -name 'gate-*' -o -name 'nightly-*' \) -print | sort | tail -n 1 || true)"
fi

echo "monitor-gate: running suite all against $CHECKOUT ($git_sha) as $run_id"
run_monitor run --suite all --apis all --run-id "$run_id" --out "$run_dir" \
	"${env_args[@]}"

compare_dir="$run_dir/compare"
if [[ -n "$baseline" ]]; then
	run_monitor compare "$baseline" "$run_dir" --out "$compare_dir"
	echo
	cat "$compare_dir/compare.md"
else
	echo "monitor-gate: first run; baseline recorded at $run_dir"
fi

# Fail-closed secret guard BEFORE anything leaves media.
echo "monitor-gate: running secret guard (fail closed)"
if ! run_monitor guard --run-dir "$run_dir" "${env_args[@]}"; then
	echo "monitor-gate: secret guard FAILED; deleting $run_dir without publishing" >&2
	rm -rf "$run_dir"
	exit 1
fi

# Evaluate regression rules (same jq checks as monitor.yml).
regressions=""
battery_client=""
if [[ -f "$compare_dir/compare.json" ]]; then
	regressions="$(jq -r '
		.targeted[]
		| select(.client_worse == true)
		| "REGRESSION targeted \(.api) \(.probe_id): \(.verdict) (\(.reason)); client \(.a.client_outcome) -> \(.b.client_outcome)"
	' "$compare_dir/compare.json")"
	battery_client="$(jq -r '
		.client_changed[]
		| select(.worse == true)
		| "REGRESSION battery \(.api) \(.probe): client \(.a.client_outcome) -> \(.b.client_outcome)"
	' "$compare_dir/compare.json")"
fi
untyped="$(jq -r '
	select(.client_outcome == "client_error_untyped")
	| "REGRESSION \(.kind) \(.api) \(.probe): untyped client error"
' "$run_dir/results.jsonl")"

# Publish to origin/monitor-data and trigger docs.yml when enabled.
if [[ "${GATE_PUBLISH:-0}" == "1" ]]; then
	echo "monitor-gate: publishing $run_id to origin/monitor-data"
	if [[ -z "$DATA_WT" ]]; then
		DATA_WT="$(mktemp -d "${TMPDIR:-/tmp}/bibliofabric-monitor-data.XXXXXX")"
		git -C "$REPO_DIR" worktree add --detach "$DATA_WT" HEAD --quiet
		git -C "$DATA_WT" checkout --orphan monitor-data --quiet
		git -C "$DATA_WT" rm -rf --ignore-unmatch . >/dev/null
	else
		# The worktree is detached at the fetched commit; FETCH_HEAD belongs to
		# the main checkout and does not resolve here.
		git -C "$DATA_WT" checkout -B monitor-data --quiet
	fi
	git -C "$DATA_WT" config user.name "monitor-bot"
	git -C "$DATA_WT" config user.email "monitor-bot@users.noreply.github.com"
	mkdir -p "$DATA_WT/runs/raw"
	cp -a "$run_dir" "$DATA_WT/runs/$run_id"
	mv "$DATA_WT/runs/$run_id/raw/"*.gz "$DATA_WT/runs/raw/" 2>/dev/null || true
	rm -rf "$DATA_WT/runs/$run_id/raw"
	new_entry="$(jq -c '{
		run_id: .run_id,
		started_utc: .started_utc,
		bibliofabric_version: .bibliofabric_version,
		bibliofabric_git_sha: .bibliofabric_git_sha
	}' "$DATA_WT/runs/$run_id/run.json")"
	if [[ -f "$DATA_WT/index.json" ]]; then
		jq --argjson new "$new_entry" \
			'.runs = (((.runs // []) + [$new]) | sort_by(.started_utc))' \
			"$DATA_WT/index.json" > "$DATA_WT/index.json.tmp"
	else
		jq -n --argjson new "$new_entry" '{runs: [$new]}' > "$DATA_WT/index.json.tmp"
	fi
	mv "$DATA_WT/index.json.tmp" "$DATA_WT/index.json"
	git -C "$DATA_WT" add runs index.json
	# Data-only branch: the repository's pre-commit hooks have no config there.
	git -C "$DATA_WT" commit --no-verify -m "monitor run $run_id" --quiet
	git -C "$DATA_WT" push origin monitor-data --quiet

	if command -v gh >/dev/null 2>&1; then
		echo "monitor-gate: triggering docs.yml on main"
		gh workflow run docs.yml --repo "$GH_REPO" --ref main
	else
		echo "monitor-gate: warning: gh CLI not found; skipping docs.yml dispatch" >&2
	fi
fi

fail=0
if [[ -n "$regressions" ]]; then
	echo "monitor-gate: client outcome got worse (bibliofabric regression):"
	echo "$regressions"
	fail=1
fi
if [[ -n "$battery_client" ]]; then
	echo "monitor-gate: battery client outcome got worse (bibliofabric regression):"
	echo "$battery_client"
	fail=1
fi
if [[ -n "$untyped" ]]; then
	echo "monitor-gate: untyped client errors (library bugs):"
	echo "$untyped"
	fail=1
fi

if [[ "$fail" == "1" ]]; then
	if [[ "${GATE_ALERT_ISSUE:-0}" == "1" ]] && command -v gh >/dev/null 2>&1; then
		summary_file="$(mktemp "${TMPDIR:-/tmp}/monitor-alert.XXXXXX")"
		{
			printf 'Automated nightly monitor regression detected on media.\n\n'
			printf -- '- Run ID: `%s`\n' "$run_id"
			printf -- '- Commit: `%s`\n' "$git_sha"
			printf -- '- Timestamp (UTC): `%s`\n\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
			printf '### Regressions\n\n```text\n'
			[[ -n "$regressions" ]] && printf '%s\n' "$regressions"
			[[ -n "$battery_client" ]] && printf '%s\n' "$battery_client"
			[[ -n "$untyped" ]] && printf '%s\n' "$untyped"
			printf '```\n\n'
			printf 'Sanitized summary only (no response bodies or credentials).\n'
		} > "$summary_file"

		# Fail-closed check: never post the summary if any secret value matches.
		if uv run --directory "$CHECKOUT" --frozen --package bibliofabric-monitor python -c '
import os, sys
from pathlib import Path
from bibliofabric_monitor.guard import scan_text
from bibliofabric_monitor.transport import load_credentials
text = Path(sys.argv[1]).read_text(encoding="utf-8")
env = dict(os.environ)
env_path = Path(sys.argv[2])
if env_path.is_file():
    for k, v in load_credentials(env_path).items():
        env.setdefault(k, v)
hits = scan_text(text, env)
if hits:
    print("monitor-gate: alert summary tripped secret guard", file=sys.stderr)
    sys.exit(1)
' "$summary_file" "$ENV_FILE"; then
			existing_num="$(gh issue list --repo "$GH_REPO" --state open \
				--search "in:title \"$ISSUE_TITLE\"" \
				--json number,title \
				--jq ".[] | select(.title == \"$ISSUE_TITLE\") | .number" \
				| head -n 1 || true)"
			if [[ -n "$existing_num" ]]; then
				gh issue edit "$existing_num" --repo "$GH_REPO" --body-file "$summary_file" >/dev/null
				echo "monitor-gate: updated pinned issue #$existing_num in $GH_REPO"
			else
				issue_url="$(gh issue create --repo "$GH_REPO" --title "$ISSUE_TITLE" --body-file "$summary_file")"
				gh issue pin "$issue_url" >/dev/null || echo "monitor-gate: warning: could not pin $issue_url" >&2
				echo "monitor-gate: opened pinned issue $issue_url"
			fi
		fi
		rm -f "$summary_file"
	fi
	echo
	echo "monitor-gate: FAILED; full comparison at $compare_dir"
	exit 1
fi

if [[ -f "$compare_dir/compare.json" ]]; then
	battery_changes="$(jq '[.battery_changes[] | select(.kind != "recovered_from_inconclusive")] | length' "$compare_dir/compare.json")"
	echo
	echo "monitor-gate: no bibliofabric-attributable regression; $battery_changes upstream battery change(s); comparison at $compare_dir"
else
	echo "monitor-gate: baseline run completed cleanly ($run_id)"
fi
