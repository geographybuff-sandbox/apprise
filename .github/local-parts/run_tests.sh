#!/bin/bash
# The six test files of 8e6950f on master (expected: exactly the 11 new tests fail) and on the branch (all pass).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
base=$1 branch=$2
files=(join qq msg91 stackfield signalgrid sms_manager)
files=("${files[@]/#/tests/test_plugin_}"); files=("${files[@]/%/.py}")
git -C "$base" checkout -q "$(git -C "$branch" rev-parse HEAD)" -- "${files[@]}"
echo "changes in master tree (test files only):"; git -C "$base" status --short
for side in base branch; do
  dir=${!side}
  echo "=== $side: $(git -C "$dir" rev-parse HEAD)"
  (cd "$dir" && python -c 'import apprise; print("apprise from", apprise.__file__)')
  rc=0
  (cd "$dir" && python -m pytest "${files[@]}" -q -rA -p no:cacheprovider --tb=line > "$here/$side.log" 2>&1) || rc=$?
  grep -E '^FAILED' "$here/$side.log" | sed -E 's/^FAILED ([^ ]+).*/\1/' | sort > "$here/$side.failed" || true
  grep -E '^(FAILED|PASSED|ERROR)' "$here/$side.log" | cut -c1-160
  echo "RESULT $side pytest exit code $rc: $(tail -1 "$here/$side.log")"
  echo $rc > "$here/$side.rc"
done
echo "=== check"
diff "$here/expected_failures.txt" "$here/base.failed"
[ "$(cat "$here/base.rc")" = 1 ]
echo "OK master: exactly the $(wc -l < "$here/expected_failures.txt") expected tests fail"
[ "$(cat "$here/branch.rc")" = 0 ] && [ ! -s "$here/branch.failed" ]
grep -q '^36 passed' "$here/branch.log"
grep -q '^11 failed, 25 passed' "$here/base.log"
echo "OK branch: 36 passed, 0 failed"
