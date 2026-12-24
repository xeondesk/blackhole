#!/usr/bin/env bash

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." >/dev/null 2>&1 && pwd)"
STATS_OUT="$SCRIPT_DIR/stats.out"

cd "$REPO_ROOT" || exit 1
echo \n "" > "$STATS_OUT"

for TAG_DATE in $(git tag --sort=creatordate  --format='%(refname:short),%(creatordate:short)'); do
  # echo "$TAG_DATE"
  split=(${TAG_DATE//,/ })
  # echo ${split[0]}
  git checkout tags/${split[0]} readmeData.json
  entries=$(jq '.base.entries' readmeData.json)
  echo ${split[1]},${entries} >> "$STATS_OUT"
done
