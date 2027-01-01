#!/usr/bin/env bash
# Two jobs on the design sheets (content/reset/sheets) that were typed out by hand in most sessions.
#   tools/sheets.sh show <id> [ref]              the record with that id and the lines said in it; ref is origin/main if left out
#   tools/sheets.sh try <ref> <batch.py> [...]   runs text batches on a private copy of ref, in order, and compiles the sheets
# A batch reads SHEETS, the sheets' folder with a slash at its end. The python is $PY, or python3: it needs the app's packages for `try`.
# SPOILERS: `show` prints the story.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python3}
case ${1:-} in
show)
  id=${2:?an id}; ref=${3:-origin/main}
  git grep -hE "\"(id|in)\": \"(card:)?$id\"" "$ref" -- content/reset/sheets | "$PY" -c '
import json, sys
for row in map(json.loads, sys.stdin):
    if "text" in row:
        print("  ", row["id"], "|", row.get("who"), "|", row.get("when"), "|", row["text"])
    else:
        print(json.dumps(row, ensure_ascii=False))'
  ;;
try)
  ref=${2:?a ref}; shift 2
  copy=$(mktemp -d); trap 'rm -rf "$copy"' EXIT
  git archive "$ref" app content/reset tools | tar x -C "$copy"
  for batch in "$@"; do SHEETS="$copy/content/reset/sheets/" "$PY" "$batch"; done
  cd "$copy/app"; "$PY" -m tools.compile_sheets ../content/reset/sheets "$copy/out" 2>&1 | tail -n 20
  ;;
*) sed -n '2,7p' tools/sheets.sh; exit 2 ;;
esac
