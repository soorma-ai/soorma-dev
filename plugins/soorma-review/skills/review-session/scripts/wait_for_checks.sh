#!/usr/bin/env bash
# SPDX-License-Identifier: FSL-1.1-ALv2
#
# Wait for a pull request's checks to finish, then print each one.
#
#   bash wait_for_checks.sh OWNER/REPO PR [EXPECTED_HEAD_SHA] [TIMEOUT_SECONDS]
#
# With EXPECTED_HEAD_SHA (full or abbreviated: it is matched as a prefix), it
# first waits until the PR's head is that commit, so results from an older head
# are never read as current. Runs under bash on purpose: zsh doesn't
# word-split, and macOS bash 3 lacks associative arrays. Uses gh's built-in
# --jq; no jq needed.
#
# Each poll reads one snapshot of the checks, and the counts, the listing and
# the exit status all come from the same snapshot. Every check finished is
# trusted only when the next poll, one interval later, still shows every check
# finished and no new one: right after `gh pr create`, the head's push run can
# be finished while the PR's own run hasn't registered yet. A check that is
# still running is never counted as failed.
#
# The poll interval is WAIT_FOR_CHECKS_INTERVAL seconds (default 15).
#
# Exit status: 0 when every check passed or was skipped, 1 when any failed or
# gh failed, 2 on timeout or a bad argument.

set -u

repo=${1:?usage: wait_for_checks.sh OWNER/REPO PR [EXPECTED_HEAD_SHA] [TIMEOUT_SECONDS]}
pr=${2:?usage: wait_for_checks.sh OWNER/REPO PR [EXPECTED_HEAD_SHA] [TIMEOUT_SECONDS]}
expected=${3:-}
timeout=${4:-1800}
interval=${WAIT_FOR_CHECKS_INTERVAL:-15}
case "${interval}${timeout}" in
  *[!0-9]*) echo "TIMEOUT_SECONDS and WAIT_FOR_CHECKS_INTERVAL must be whole seconds" >&2; exit 2 ;;
esac
waited=0

# Line 1: the head. Then one line per check: its kind (pending, passed or
# failed), name, conclusion, workflow and link, tab-separated.
snapshot_jq='.headRefOid, (.statusCheckRollup[] | [
  (if (.status // "COMPLETED") != "COMPLETED" or (.state // "") == "PENDING" or (.state // "") == "EXPECTED" then "pending"
   elif ((.conclusion // .state // "") as $c | $c == "SUCCESS" or $c == "SKIPPED" or $c == "NEUTRAL") then "passed"
   else "failed" end),
  (.name // .context // ""), (.conclusion // .state // ""), (.workflowName // ""), (.detailsUrl // .targetUrl // "")
] | @tsv)'

count() {
  printf '%s\n' "${rows}" | awk -F'\t' -v k="$1" 'NF > 0 && (k == "" || $1 == k) { n++ } END { print n + 0 }'
}

finished_total=""
while :; do
  out=$(gh pr view "${pr}" --repo "${repo}" --json headRefOid,statusCheckRollup --jq "${snapshot_jq}") || exit 1
  head=$(printf '%s\n' "${out}" | sed -n 1p)
  rows=$(printf '%s\n' "${out}" | sed 1d)
  total=$(count "")
  pending=$(count pending)
  if [ -n "${expected}" ] && [ "${head#"${expected}"}" = "${head}" ]; then
    finished_total=""
    state="head ${head:0:12}, waiting for ${expected}"
  elif [ "${total}" -gt 0 ] && [ "${pending}" -eq 0 ]; then
    if [ "${finished_total}" = "${total}" ]; then
      break
    fi
    finished_total=${total}
    state="head ${head:0:12}: ${total} checks finished; checking once more for checks still to register"
  else
    finished_total=""
    state="head ${head:0:12}: ${pending} of ${total} checks pending"
  fi
  if [ "${waited}" -ge "${timeout}" ]; then
    echo "timed out after ${waited}s (${state})" >&2
    exit 2
  fi
  sleep "${interval}"
  waited=$((waited + interval))
done

echo "head ${head:0:12}: ${total} checks finished after ${waited}s"
printf '%s\n' "${rows}" | awk -F'\t' -v OFS='\t' 'NF > 0 { print $2, $3, $4, $5 }'
[ "$(count failed)" -eq 0 ]
