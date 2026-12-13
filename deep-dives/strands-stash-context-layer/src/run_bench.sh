#!/usr/bin/env bash
# Deep-dive bench. No AWS account, no model calls, no network after install.
# Usage: BENCH_ROOT=/tmp/stash-deepdive ./src/run_bench.sh
set -u

UC="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="${BENCH_ROOT:-/tmp/stash-deepdive}"
export STASH_DATA_ROOT="$ROOT/state"
export STASH_CONTROL_ROOT="$ROOT/control"
export BENCH_ROOT="$ROOT"
export PATH="$HOME/.local/bin:$PATH"
EV="$UC/evidence"

rm -rf "$ROOT"
mkdir -p "$ROOT/mount" "$EV"
: > "$EV/exit-codes.txt"

cat > "$ROOT/stash.toml" <<EOF
mount_point = "$ROOT/mount"

[extraction]
enabled = true

[sources.issues]
kind = "mcp"
command = "/usr/bin/python3"
args = ["$UC/src/fixture_mcp.py"]
EOF

cp "$ROOT/stash.toml" "$ROOT/stash-changed.toml"
echo 'refresh_interval_seconds = 60' >> "$ROOT/stash-changed.toml"

run() {
  name="$1"; shift
  "$@" > "$EV/$name.txt" 2>&1
  rc=$?
  printf '%s  %s  ::  %s\n' "$rc" "$name" "$*" >> "$EV/exit-codes.txt"
  return 0
}

run 00-version            stash --version
run 01-create             stash create stashlab --config "$ROOT/stash.toml"
run 02-create-again       stash create stashlab --config "$ROOT/stash.toml"
run 03-create-changed     stash create stashlab --config "$ROOT/stash-changed.toml"
for _ in 1 2 3 4 5 6 7 8 9 10; do
  stash status stashlab 2>/dev/null | grep -q 'state: ready' && break
  sleep 0.4
done
run 04-status             stash status stashlab
run 05-tools              stash tool list stashlab
run 06-tool-call          stash tool call stashlab issues/list_issues --input '{}'
run 07-jq-filter          jq -c '.items[] | select(.title | test("payments"; "i"))' \
                            "$ROOT"/mount/mcp/issues/_tools_results/list_issues/*/content/1.json
run 08-failed-call        stash tool call stashlab issues/failing_probe --input '{}'
run 09-bad-log-level      stash --log-level bogus status stashlab
run 10-hook-bad-source    stash hook --event turn-end --source bogus --name stashlab
printf '## Key facts\n\nThe payments title repeats every 400 records.\n' | \
  stash note save stashlab --topic payments-repeat > "$EV/11-note.txt" 2>&1
printf '%s  %s  ::  stash note save (stdin)\n' "$?" "11-note" >> "$EV/exit-codes.txt"

# Try to edit a file Stash wrote, and create one of our own.
( printf 'CUSTOMER EDIT\n' >> "$ROOT/mount/_sources/local.md" ) > "$EV/12-readonly-edit.txt" 2>&1
printf '%s  %s  ::  append to _sources/local.md\n' "$?" "12-readonly-edit" >> "$EV/exit-codes.txt"
printf 'mine\n' > "$ROOT/mount/local/scratchpad/mine.txt"
run 12-update             stash update stashlab --config "$ROOT/stash.toml"
cp "$ROOT/state/mounts/stashlab/projection.json" "$EV/12-projection.json"
cp "$ROOT/mount/_sources/local.md" "$EV/12-sources-local.md"
[ -f "$ROOT/mount/local/scratchpad/mine.txt" ] && \
  cp "$ROOT/mount/local/scratchpad/mine.txt" "$EV/12-scratchpad-mine.txt"

printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
              '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' | \
  stash mcp stashlab > "$EV/13-mcp-tools.txt" 2>&1
printf '%s  %s  ::  stash mcp (stdio)\n' "$?" "13-mcp-tools" >> "$EV/exit-codes.txt"

run 14-compact            stash compact stashlab --target-percent 1
run 15-status-after       stash status stashlab

cp "$ROOT"/mount/mcp/issues/_tools_results/list_issues/*/call_metadata.json "$EV/06-call-metadata.json"
cp "$ROOT"/mount/mcp/issues/_tools_results/failing_probe/*/call_metadata.json "$EV/08-call-metadata.json"

python3 "$UC/src/e1_reversible_view.py" > "$EV/e1-reversible.stdout.txt" 2>&1 || true

echo "bench done; evidence in $EV"
