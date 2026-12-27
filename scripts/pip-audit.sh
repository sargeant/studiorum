#!/usr/bin/env bash
# Scans the environment's dependencies with pip-audit, arguments passed through.
# Leaves out the advisories in pip-audit-ignore.txt, and fails if one is past
# its review date. Asks PyPI's vulnerability service, then OSV when PyPI can't
# be reached, so a PyPI outage (503s) doesn't read as vulnerabilities found.
set -uo pipefail

ignore_file=${PIP_AUDIT_IGNORE_FILE:-$(dirname "$0")/pip-audit-ignore.txt}
today=$(date +%F)
ignores=()
overdue=0

if [ ! -r "$ignore_file" ]; then
    echo "ERROR: pip-audit: can't read $ignore_file"
    exit 1
fi
while read -r id review reason || [ -n "$id" ]; do
    case $id in '' | '#'*) continue ;; esac
    if [[ ! $review =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ || -z $reason ]]; then
        echo "ERROR: pip-audit: $id needs a review date (YYYY-MM-DD) and a reason in $ignore_file"
        exit 1
    fi
    if [[ $review < $today ]]; then
        echo "ERROR: pip-audit: the ignore for $id was due for review on $review: $reason"
        overdue=1
    fi
    ignores+=(--ignore-vuln "$id")
done <"$ignore_file"

out=$(mktemp)
trap 'rm -f "$out"' EXIT

for service in pypi osv; do
    uv run pip-audit -s "$service" ${ignores[@]+"${ignores[@]}"} "$@" >"$out" 2>&1
    status=$?
    if ! grep -qE 'ServiceError|ConnectionError|HTTPError|Timeout' "$out"; then
        cat "$out"
        [ "$status" -eq 0 ] && exit "$overdue"
        echo "ERROR: pip-audit: security vulnerabilities found"
        exit 1
    fi
    echo "pip-audit: couldn't reach the $service vulnerability service:"
    grep -m1 -E 'Error' "$out"
done
echo "ERROR: pip-audit: no vulnerability service answered, so nothing was checked"
exit 1
