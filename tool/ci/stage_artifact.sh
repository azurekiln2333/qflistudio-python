#!/usr/bin/env bash
# Stage one platform's packages with licenses, build facts and checksums.
#
# Usage: QFLI_SIGNING="<signing state>" bash tool/ci/stage_artifact.sh <platform> <file>...
#
# Output: build/ci-artifacts/app-<platform>/ in the app checkout.
# QFLI_BUILD_INFO_EXTRA must name the completed platform inspection facts.
# Its lines are appended to BUILD_INFO.txt with the calling job's toolchain.
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "::error::usage: stage_artifact.sh <platform> <file>..."
  exit 2
fi
if [ -z "${QFLI_SIGNING:-}" ]; then
  echo "::error::QFLI_SIGNING must describe the signing state of the package"
  exit 2
fi

platform="$1"
shift
case "$platform" in
  android|ios|macos|linux|windows|ohos) ;;
  *) echo "::error::Unsupported app platform: $platform"; exit 2 ;;
esac
if [ "${GITHUB_ACTIONS:-}" != true ] || [ "${RUNNER_ENVIRONMENT:-}" != github-hosted ]; then
  echo "::error::Package staging runs only on GitHub-hosted CI"
  exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
if [ "$(git -C "$root" rev-parse HEAD)" != "${GITHUB_SHA:-}" ]; then
  echo "::error::App checkout does not match GITHUB_SHA"
  exit 1
fi
if [[ ! "${QFLI_CORE_COMMIT:-}" =~ ^[0-9a-f]{40}$ ]] || \
  [ "$(git -C "$root/../qflistudio-core" rev-parse HEAD)" != "$QFLI_CORE_COMMIT" ]; then
  echo "::error::Shared core is not the recorded immutable checkout"
  exit 1
fi
if [ -z "${QFLI_FLUTTER_VERSION:-}" ] || [ ! -s "${QFLI_BUILD_INFO_EXTRA:-}" ]; then
  echo "::error::Flutter identity and completed package inspection metadata are required"
  exit 1
fi
if [ "$platform" = ohos ] && [ ! -s "${QFLI_NATIVE_HANDOFF:-}" ]; then
  echo "::error::OHOS packages require the verified exact-source native handoff"
  exit 1
fi
out="$root/build/ci-artifacts/app-$platform"
reports="$root/build/reports/app-$platform"

rm -rf "$out"
mkdir -p "$out" "$reports"

for package in "$@"; do
  if [ ! -s "$package" ]; then
    echo "::error::Package is missing or empty: $package"
    exit 1
  fi
  name="$(basename "$package")"
  case "$name" in
    QFLIPyFlow-*.*) ;;
    *) echo "::error::Unexpected package basename: $name"; exit 1 ;;
  esac
  if [ -e "$out/$name" ]; then
    echo "::error::Duplicate package basename: $name"
    exit 1
  fi
  cp "$package" "$out/"
done
cp "$root/LICENSE" "$out/LICENSE"
cp "$root/native/LICENSE-MicroPython" "$out/LICENSE-MicroPython"
if [ -n "${QFLI_NATIVE_HANDOFF:-}" ]; then
  cp "$QFLI_NATIVE_HANDOFF" "$out/SOURCE_HANDOFF.json"
  cp "$(dirname "$QFLI_NATIVE_HANDOFF")/native-build-evidence.json" "$out/native-build-evidence.json"
fi

{
  echo "target=app-$platform"
  echo "app_version=$(bash "$root/tool/ci/app_version.sh")"
  echo "repository=$GITHUB_REPOSITORY"
  echo "app_commit=$GITHUB_SHA"
  echo "app_tree=$(git -C "$root" rev-parse 'HEAD^{tree}')"
  echo "micro_python_gitlink=$(git -C "$root" ls-tree HEAD native/third_party/micropython)"
  echo "core_commit=$QFLI_CORE_COMMIT"
  echo "core_tree=$(git -C "$root/../qflistudio-core" rev-parse 'HEAD^{tree}')"
  echo "flutter=$QFLI_FLUTTER_VERSION"
  echo "resolved_pubspec_lock_sha256=$(python3 -B -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$root/pubspec.lock")"
  if git -C "$root" diff --quiet -- pubspec.lock; then
    echo 'resolved_pubspec_lock_changed=no'
  else
    echo 'resolved_pubspec_lock_changed=yes'
  fi
  echo "build_mode=release"
  echo "runner=${RUNNER_OS:-$(uname -s)} ${RUNNER_ARCH:-$(uname -m)} ${ImageOS:-}"
  echo "signing=$QFLI_SIGNING"
  echo "device_validation=none"
  echo "inspection=passed; see platform toolchain facts below and exact job logs"
  echo "run_id=$GITHUB_RUN_ID"
  echo "run_attempt=$GITHUB_RUN_ATTEMPT"
  echo "workflow=$GITHUB_WORKFLOW"
  if [ -n "${GITHUB_RUN_ID:-}" ]; then
    echo "run=$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
  fi
  if [ -n "${QFLI_BUILD_INFO_EXTRA:-}" ] && [ -f "$QFLI_BUILD_INFO_EXTRA" ]; then
    echo "--- toolchain ---"
    tr -d '\r' < "$QFLI_BUILD_INFO_EXTRA"
  fi
} > "$out/BUILD_INFO.txt"

cd "$out"
files=()
while IFS= read -r name; do
  files+=("$name")
done < <(ls -1 | LC_ALL=C sort)

if command -v sha256sum >/dev/null 2>&1; then
  sha256sum "${files[@]}" > SHA256SUMS
else
  shasum -a 256 "${files[@]}" > SHA256SUMS
fi

# Verify every member in the cloud. Keep small evidence separately downloadable
# so a coordinator never needs to retrieve packages to this development machine.
python3 -B "$root/tool/ci/verify_artifact.py" "$out" \
  | tee "$reports/checksums.json"
cp BUILD_INFO.txt SHA256SUMS "$reports/"
if [ -n "${QFLI_NATIVE_HANDOFF:-}" ]; then
  cp SOURCE_HANDOFF.json native-build-evidence.json "$reports/"
fi

echo "Staged app-$platform:"
ls -l
cat SHA256SUMS
