#!/usr/bin/env bash
# Install the pinned Flutter OHOS SDK used by every app package workflow.
#
# Usage: bash tool/ci/setup_flutter.sh <target-directory>
#
# One SDK builds all six platforms, so CI matches local development. The tag is
# pinned and its commit is verified, because a tag can be moved upstream.
set -euo pipefail

FLUTTER_REPOSITORY="https://gitcode.com/openharmony-tpc/flutter_flutter.git"
FLUTTER_TAG="3.41.10-ohos-1.0.1"
FLUTTER_COMMIT="adaf911c35c9136a7d18fc424d714c9ec7724e60"

if [ "$#" -ne 1 ]; then
  echo "::error::usage: setup_flutter.sh <target-directory>"
  exit 2
fi

target="$1"
if command -v cygpath >/dev/null 2>&1; then
  target="$(cygpath -u "$target")"
fi

installed_commit() {
  git -C "$target" rev-parse HEAD 2>/dev/null || true
}

if [ -x "$target/bin/flutter" ] && [ "$(installed_commit)" = "$FLUTTER_COMMIT" ]; then
  echo "Flutter SDK already present at $FLUTTER_COMMIT"
else
  cloned=0
  for attempt in 1 2 3; do
    rm -rf "$target"
    if git clone --depth 1 --branch "$FLUTTER_TAG" "$FLUTTER_REPOSITORY" "$target"; then
      cloned=1
      break
    fi
    echo "::warning::Flutter SDK clone attempt $attempt failed"
    sleep $((attempt * 15))
  done
  if [ "$cloned" -ne 1 ]; then
    echo "::error::Could not clone $FLUTTER_REPOSITORY at $FLUTTER_TAG"
    exit 1
  fi
fi

actual="$(installed_commit)"
if [ "$actual" != "$FLUTTER_COMMIT" ]; then
  echo "::error::Flutter SDK commit is '$actual', expected $FLUTTER_COMMIT"
  exit 1
fi

# The flutter tool derives its version from the tag. A shallow clone must keep it.
if ! git -C "$target" describe --tags --exact-match >/dev/null 2>&1; then
  git -C "$target" fetch --depth 1 origin "refs/tags/$FLUTTER_TAG:refs/tags/$FLUTTER_TAG"
fi

echo "Flutter SDK $FLUTTER_TAG ($FLUTTER_COMMIT) ready in $target"
