#!/usr/bin/env bash
# Moves the agent's state between runs as one asset on the "agent-state" release, so no run commits to the repo.
# Usage: scripts/ci/state.sh pull|push DIR
set -euo pipefail
action=$1 dir=$2
tag=agent-state asset=agent-state.tar.gz

case $action in
  pull)
    mkdir -p "$dir"
    # only a missing release means "start fresh"; any other failure stops the run, so a network
    # blip can't lead to an empty state being pushed over the real decision log
    if out=$(gh release view "$tag" --json tagName 2>&1); then
      gh release download "$tag" --pattern "$asset" --dir "$RUNNER_TEMP" --clobber
      tar -xzf "$RUNNER_TEMP/$asset" -C "$dir"
      echo "restored state from the $tag release"
    elif grep -qi "not found" <<<"$out"; then
      echo "no saved state yet; starting fresh"
    else
      echo "could not read the $tag release: $out" >&2
      exit 1
    fi
    ;;
  push)
    tar -czf "$RUNNER_TEMP/$asset" -C "$dir" --exclude=./work .
    if ! gh release view "$tag" >/dev/null 2>&1; then
      gh release create "$tag" --title "Agent state" --notes "Saved state of the daily agent: fetched notices, proposals and the decision log. Replaced on every run." --latest=false
    fi
    gh release upload "$tag" "$RUNNER_TEMP/$asset" --clobber
    ;;
  *) echo "usage: $0 pull|push DIR" >&2; exit 64 ;;
esac
