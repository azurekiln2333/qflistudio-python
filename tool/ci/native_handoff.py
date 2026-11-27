#!/usr/bin/env python3
"""Bind an OHOS artifact to this workflow run and immutable source checkout.

Hosted runners only. The producer first completes the full native provenance
verifier. The consumer checks that attested output and its transport checksums;
it does not pretend the producer's absolute SDK/build paths exist on this host.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from verify_artifact import verify_checksums


REPO_ROOT = Path(__file__).resolve().parents[2]
ARTIFACT_MEMBERS = {
    "libqfli_py.so", "native-build-evidence.json", "sdk-package.json",
    "dependencies.txt", "BUILD_INFO.txt", "LICENSE", "LICENSE-MicroPython",
}
# Regeneration intentionally changes micropython_embed on the producer. All
# authored build inputs and the pinned vendor checkout must remain unchanged.
SOURCE_PATHS = (
    "native/CMakeLists.txt", "native/build.ps1", "native/src", "native/port",
    "native/tools", "native/third_party/micropython", "native/LICENSE-MicroPython",
    "tool/python_native_provenance.py", "tool/ci/native_handoff.py",
    "tool/ci/verify_artifact.py", ".github/workflows/native-ohos.yml",
    ".gitmodules", "LICENSE",
)


def digest(path):
    result = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while data := stream.read(1024 * 1024):
            result.update(data)
            size += len(data)
    return {"sha256": result.hexdigest(), "bytes": size}


def git(*args):
    return subprocess.check_output(
        ["git", *args], cwd=REPO_ROOT, text=True, timeout=30,
    ).strip()


def context(abi):
    if (os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
        raise ValueError("Native handoff requires a GitHub-hosted runner")
    sha = os.environ["GITHUB_SHA"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha) or git("rev-parse", "HEAD") != sha:
        raise ValueError("Checkout HEAD does not match GITHUB_SHA")
    repository = os.environ["GITHUB_REPOSITORY"]
    run_id = os.environ["GITHUB_RUN_ID"]
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    tree = git("rev-parse", "HEAD^{tree}")
    gitlink = git("ls-tree", "HEAD", "native/third_party/micropython")
    if (not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository)
            or not re.fullmatch(r"[1-9][0-9]*", run_id)
            or not re.fullmatch(r"[1-9][0-9]*", attempt)
            or not re.fullmatch(r"[0-9a-f]{40}", tree)
            or not re.fullmatch(r"160000 commit [0-9a-f]{40}\tnative/third_party/micropython", gitlink)):
        raise ValueError("Incomplete native handoff source/run identity")
    if git("status", "--porcelain=v1", "--untracked-files=all", "--", *SOURCE_PATHS):
        raise ValueError("Authored native inputs differ from the workflow checkout")
    return {
        "schemaVersion": 1,
        "repository": repository,
        "commit": sha,
        "tree": tree,
        "runId": run_id,
        "runAttempt": attempt,
        "abi": abi,
        "microPythonGitlink": gitlink,
    }


def verify_members(root, command):
    # The native artifact has a deliberately flat, closed member set. Reject
    # aliases/symlinks before the shared checksum verifier follows any paths.
    paths = list(root.iterdir())
    if any(path.is_symlink() or not path.is_file() for path in paths):
        raise ValueError("Native artifact must contain regular root files only")
    expected = ARTIFACT_MEMBERS | {"SHA256SUMS", "SOURCE_HANDOFF.json"}
    actual = {path.name for path in paths}
    if command == "capture":
        expected.discard("SOURCE_HANDOFF.json")
        actual.discard("SOURCE_HANDOFF.json")
    if actual != expected:
        raise ValueError("Native artifact member set is incomplete or unexpected")
    verify_checksums(root)


def verify_producer(evidence, library):
    # Recheck the full source/tool/SDK closure before issuing portable metadata.
    # Only the producer has these absolute build and SDK paths. The consumer
    # instead verifies this run's handoff and the exact evidence/library hashes.
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "tool/python_native_provenance.py"),
         "verify", "--manifest", str(evidence), "--library", str(library)],
        cwd=REPO_ROOT, check=True, timeout=300,
    )


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("capture", "verify"):
        raise ValueError("usage: native_handoff.py capture|verify <artifact-dir> <abi>")
    command, directory, abi = sys.argv[1:]
    if abi not in ("arm64-v8a", "x86_64"):
        raise ValueError("Unsupported OHOS ABI")
    expected = context(abi)
    root = Path(directory).resolve()
    verify_members(root, command)
    library = root / "libqfli_py.so"
    evidence = root / "native-build-evidence.json"
    completed = json.loads(evidence.read_text(encoding="utf-8"))
    if (not isinstance(completed, dict)
            or completed.get("schemaVersion") != 2
            or completed.get("kind") != "completed-python-native-build"
            or completed.get("buildType") != "Release"
            or completed.get("abi") != abi
            or any(type(completed.get(key)) is not int or completed[key] != 0
                   for key in ("buildExitCode", "dependencyCheckExitCode"))
            or completed.get("output") != digest(library)):
        raise ValueError("Native artifact is not the completed build output")
    with library.open("rb") as stream:
        header = stream.read(64)
    machine = 183 if abi == "arm64-v8a" else 62
    if (len(header) != 64 or header[:7] != b"\x7fELF\x02\x01\x01"
            or int.from_bytes(header[16:18], "little") != 3
            or int.from_bytes(header[18:20], "little") != machine):
        raise ValueError("Native artifact ABI mismatch")
    expected.update(library=digest(library), provenance=digest(evidence))
    handoff = root / "SOURCE_HANDOFF.json"
    if command == "capture":
        verify_producer(evidence, library)
        handoff.write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8")
        paths = sorted(root / name for name in ARTIFACT_MEMBERS | {"SOURCE_HANDOFF.json"})
        (root / "SHA256SUMS").write_text("".join(
            f"{digest(path)['sha256']}  {path.name}\n" for path in paths
        ), encoding="utf-8")
        verify_members(root, "verify")
    else:
        recorded = json.loads(handoff.read_text(encoding="utf-8"))
        if (not isinstance(recorded, dict)
                or type(recorded.get("schemaVersion")) is not int
                or recorded != expected):
            raise ValueError("Native handoff repository/source/run/ABI does not match consumer")
    print(json.dumps({"native_handoff": command, **expected}, sort_keys=True))


if __name__ == "__main__":
    main()
