#!/usr/bin/env bash
# Record platform-specific package-step status, including failed builds.
# The GitHub job conclusion remains authoritative if evidence upload later fails.
set -euo pipefail

if [ "$#" -ne 2 ] || [ "${GITHUB_ACTIONS:-}" != true ]; then
  echo "::error::usage (hosted CI only): package_conclusion.sh <platform> <status>"
  exit 2
fi
platform="$1"
status="$2"
case "$platform" in
  android|ios|macos|linux|windows|ohos) ;;
  *) echo "::error::Unsupported app platform: $platform"; exit 2 ;;
esac
case "$status" in
  success|failure|cancelled) ;;
  *) echo "::error::Unexpected package status: $status"; exit 2 ;;
esac
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
reports="$root/build/reports/app-$platform"
mkdir -p "$reports"
{
  echo "platform=$platform"
  echo "package_steps_conclusion=$status"
  echo "app_commit=$GITHUB_SHA"
  echo "core_commit=${QFLI_CORE_COMMIT:-unavailable}"
  echo "run_id=$GITHUB_RUN_ID"
  echo "run_attempt=$GITHUB_RUN_ATTEMPT"
  echo "job=$GITHUB_JOB"
  echo "run=$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
  echo 'scope=package steps before evidence upload; final GitHub job conclusion is authoritative'
  echo 'device_validation=none'
} > "$reports/job-status.txt"
{
  echo "### $platform package steps: $status"
  echo "Commit: $GITHUB_SHA; run $GITHUB_RUN_ID, attempt $GITHUB_RUN_ATTEMPT."
  echo 'See the final job conclusion for evidence-upload failures or cancellation.'
  echo 'Package inspection is not app launch, device runtime or store acceptance.'
} >> "$GITHUB_STEP_SUMMARY"
