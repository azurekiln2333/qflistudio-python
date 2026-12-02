# Journal - lichengyu (Part 1)

> AI development session journal
> Started: 2026-09-30

---



## Session 1: Native Python file I/O and tools
<!-- trellis-session: v=2 fp=969b9c0cc57ce5af -->

**Date**: 2026-09-30
**Task**: Native Python file I/O and tools
**Branch**: `main`

### Summary

Added project file streams and compile-only tools using the upstream C MicroPython runtime; kept the task open for final device validation.

### Main Changes

- Project-root open/io.open, descriptor cleanup, compile-only MethodChannel and actual project/file tools UI.
- Fixed script REPL-expression echo and stale async file scans; updated tracked build documentation and local specs.

### Git Commits

| Hash | Message |
|------|---------|
| `8b1ab83` | feat(runtime): add project file I/O and Python tools |

### Testing

- [OK] Native host C VM 51/51; Flutter 25/25; analyze clean; ARM64 dependency scan and signed HAP build passed; ArkTS copies identical.

### Status

[OK] **Completed**

### Next Steps

- Reconnect the HarmonyOS device, install entry-default-signed.hap, launch EntryAbility and confirm the latest 17/17 QfliPyNative self-check. Latest prior device evidence remains 14/14.


## Session 2: Android APK build and emulator smoke
<!-- trellis-session: v=2 fp=5c56372b51429297 -->

**Date**: 2026-10-01
**Task**: Android APK build and emulator smoke
**Branch**: `main`

### Summary

Built and installed the debug APK on emulator-5556; verified home, Python tools, project creation and editor. Android Python execution remains unavailable.

### Main Changes

- Pinned complete Android NDK 27.0.12077973 and reduced JVM memory and worker budgets after an allocation crash.

### Git Commits

| Hash | Message |
|------|---------|
| `c318337` | fix(android): stabilize APK builds for emulator testing |

### Testing

- [OK] flutter build apk --debug passed; adb install and app launch passed; screenshots verified; application-specific error logcat empty.
- [OK] Created AndroidSmoke and clicked Run: unavailable Python MethodChannel produced exit code 127, so no Android Python execution was claimed.

### Status

[OK] **Completed**

### Next Steps

- Implement an Android JNI adapter for the existing C MicroPython engine when Android execution is in scope; final HarmonyOS 17/17 device check also remains pending.


## Session 3: Android shared C Python runtime
<!-- trellis-session: v=2 fp=aaa342fe2d872bd6 -->

**Date**: 2026-10-01
**Task**: Android shared C Python runtime
**Branch**: `main`

### Summary

Connected Android NDK/JNI to shared MicroPython; fixed finite standard streams and exit overflow; verified APK execution on emulator. HarmonyOS runtime debugging stopped at user's request.

### Main Changes

- Shared C stdio EOF/stderr and exit cleanup, Kotlin channel with standard UTF-8 JNI, all three ABI builds.

### Git Commits

| Hash | Message |
|------|---------|
| `be7d0c4` | fix(runtime): handle finite standard streams and exit overflow |
| `59daed7` | feat(android): execute Python with the shared native engine |

### Testing

- [OK] Host C VM 65/65; Android native JNI 36/36; Flutter 25/25; analyze clean; debug/release/profile APK builds; release editor execution and syntax checks; 16 KiB alignment checks.

### Status

[OK] **Completed**

### Next Steps

- Original HarmonyOS latest-HAP 17/17 gate remains pending; no further HarmonyOS execution in this session.


## Session 4: Android tutorial and example import verification
<!-- trellis-session: v=2 fp=5d43c53f764f5d82 -->

**Date**: 2026-10-01
**Task**: Android tutorial and example import verification
**Branch**: `main`

### Summary

Verified existing shared MD3 catalogs and detail actions: 55 shared content/import tests and 25 Python app tests pass; application-source analysis clean. Built and installed a fresh debug APK. Real Android custom-name imports to editor, new project and existing project open the correct file; native Python printed weighted=22 and 424242 with exit 0. Used isolated emulator-5560 after detecting another session on emulator-5556. Shared core source work belongs to the other session; unrelated HarmonyOS agreement changes were preserved.

### Git Commits

| Hash | Message |
|------|---------|
| `b400d70` | docs: record Android content import verification |

### Status

[OK] **Completed**


## Session 5: Native startup progress and first-frame handoff
<!-- trellis-session: v=2 fp=7f84392f53280bb5 -->

**Date**: 2026-10-01
**Task**: Native startup progress and first-frame handoff
**Branch**: `main`

### Summary

Implemented Android and HarmonyOS native progress, deferred Flutter until ready home, fixed system splash blank frames; Android 207 frames zero blanks and Python execution verified; signed HAP built without device launch.

### Main Changes

- Native progress and rendered first-frame handoff on Android/OHOS

### Git Commits

| Hash | Message |
|------|---------|
| `d022c8a` | feat(startup): keep native progress visible until Flutter home |

### Testing

- [OK] Flutter 33/33, analyze clean; signed APK/HAP build; 3 Android cold starts 207 frames zero blank, JNI36/36 and editor stdout424242 exit0

### Status

[OK] **Completed**

### Next Steps

- HarmonyOS visual verification requires lifting the standing device restriction; existing native runtime task remains separate.


## Session 6: Python release audit and device gate handoff
<!-- trellis-session: v=2 fp=b4dc4dbfde40bd0f -->

**Date**: 2026-10-15
**Task**: Python release audit and device gate handoff
**Branch**: `release/python-storefront-20261015`

### Summary

Completed Python terminal/native/offline/curriculum audit and final Android/OHOS builds; retained explicit device and production-signing gates.

### Main Changes

- Registered the real Python terminal delegate for both surfaces; added OHOS async controlled execution, bytecode, strict validation and lifetime cleanup.
- Verified 120 paired tutorials/examples, preserved non-Python/user data, completed concrete Trellis specs and archived bootstrap/curriculum/terminal tasks.
- Coordinated shared About identity fix in core 8b33443; preserved every other core owner and initial unrelated OHOS/configuration change.

### Git Commits

| Hash | Message |
|------|---------|
| `77f46d5` | feat(python): complete OHOS async execution and runtime controls |
| `7286cd9` | fix(terminal): connect offline Python commands in both terminal surfaces |
| `189d589` | fix(native): release failed OHOS work and reject incomplete controls |
| `0b5d833` | fix(ohos): replace scaffold metadata and document ABI packaging checks |
| `d615a1c` | docs(release): record final platform evidence and remaining device gates |

### Testing

- [OK] Final full Python tests 91/91 and analyzer clean after core8b33443; actual Windows FFI34, Linux C65, OHOS handler20, Android device JNI46; core About4.
- [OK] Final Android release build75.8s, no INTERNET, nine ELF and ZIP16KiB checks pass; final OHOS HAP104.6s, three current arm64 libraries, install successful.

### Status

**Implementation/build audit recorded; device acceptance remains pending.**

### Next Steps

- Unlock OHOS device192.168.68.207:46551 and validate fresh base17, cancellation, bytecode and argument6 self-checks; latest launch is10106102.
- Coordinate free Android foreground for standalone/editor run/compile/stop and final release installation/JNI usability; peer WebForge held last window, no competing launch performed.
- Configure and verify production store signing separately; existing Android and OHOS debug signing was preserved. Release/native tasks remain in progress.


## Session 7: Native cloud builds and GPL-3.0 alignment
<!-- trellis-session: v=2 fp=eca45e81cbe39e6f -->

**Date**: 2026-11-17
**Task**: Native cloud builds and GPL-3.0 alignment
**Branch**: `ci/native-build-20261117`

### Summary

Published Android, OHOS, iOS and macOS native workflows; verified all seven downloaded artifacts; aligned GPL-3.0 with the main project; documented local disk use.

### Main Changes

- Added GitHub-hosted native workflows and downloadable libraries with licenses, checksums and build evidence.
- Kept Windows/Linux outside publication scope and used existing SDK/compiler toolchains.

### Git Commits

| Hash | Message |
|------|---------|
| `e03c7ce` | ci(native): build and publish native libraries on GitHub-hosted runners |
| `fafca72` | chore(ci): normalize workflow and task line endings |
| `c535f60` | docs(license): align GPL-3.0 licensing with qflistudio |
| `271fff0` | ci(native): target Android OHOS iOS and macOS cloud builds |
| `03ffbb7` | ci(apple): use the Intel hosted runner for native builds |
| `972627b` | docs(native): record verified cloud artifacts [skip ci] |
| `3991c40` | docs(native): record successful Apple build verification |

### Testing

- [OK] Android run 43940472797, OHOS run 43940473063 and Apple run 43942603480 all succeeded; seven artifact ZIPs independently verified.
- [OK] macOS x86_64 passed all 30 debugger tests; ARM64 and iOS slices passed architecture/platform inspection.

### Status

[OK] **Completed**

### Next Steps

- Full Flutter integration, signing and installed-device acceptance remain separate tasks.

## Session 8: Migration source preparation; publication paused

**Date**: 2026-11-27
**Task**: [GitHub workspace migration](../../tasks/11-26-github-workspace-migration/prd.md)
**Branch**: `ci/app-packages-20261117`

### Summary

Prepared portable source/Trellis policy, canonical core/vendor dependencies,
six-platform app CI and native handoff contracts. Four Pi and a supplementary
Trellis checker reviewed bounded scopes. The user paused the push scheduler;
no candidate was staged, committed, published, dispatched or pulled to target.

### Changes and verification

- Cloud-only rules are versioned for future clones. SDK/core pins, fresh-native
  overrides, strict OHOS provenance and six evidence namespaces are documented.
- Fixed Linux libsecret prerequisites/runtime dependency, Android check triggers
  and the independent committed-lock gate. Aligned Flutter OHOS SDK to published
  core-check baseline 3.41.10-ohos-1.0.1 / adaf911c35c9136a7d18fc424d714c9ec7724e60.
- Preserved ten authored recovery files and 26 additional archive source tools.
  A verified external backup retains 53 generated/private historical holds;
  originals remain. No private contents entered this journal or Git.
- Permitted static parsing/readback/diff checks passed in reviewed scopes.
  No local product build, test, analyzer, formatter, dependency install, package
  download, emulator, device or WSL operation was performed.
- No current Python hosted run exists. Exact Dart version, restored lock,
  analyzer/tests, native and six-platform package acceptance remain open.

### Status and next steps

Task remains in progress and publication is blocked by the user's gate pause.
Destination Codex acknowledged its unchanged clean baseline. This is not final
handoff. See [execution evidence](../../tasks/11-26-github-workspace-migration/research/execution-evidence.md)
and [cleanup procedure](../../tasks/11-26-github-workspace-migration/research/source-cleanup.md).
Resume with fresh refs and explicit source review, commit and gate publication,
then exact-SHA hosted validation and destination comparison. Do not archive the
migration or delete source/output/WSL data while these gates remain open.

Publication authority correction, 2026-11-27: the brain confirmed that only the
scheduler loop stopped; the push gate remains available per request. The user
directed commit on main and exact-SHA gate submission. The earlier blocked status
was archived. Resume publication and hosted validation; retain all cleanup holds.

## Session 9: Published migration and hosted repair cycle

**Date**: 2026-11-27
**Task**: [GitHub workspace migration](../../tasks/11-26-github-workspace-migration/prd.md)
**Branch**: `main`
**Published commit**: `0bf2f3805966d2c4381612dd17250b17d7a94237`

The exact-SHA gate passed and all nine workflows ran. Native Android/Apple/OHOS
and app Android/Linux/macOS/OHOS passed. Actual host logs confirm Dart 3.11.5
under the pinned Flutter OHOS revision. App-check, Windows and iOS failed;
the source repair cycle remains active. See the
[run/job/artifact ledger](../../tasks/11-26-github-workspace-migration/research/hosted-0bf2f38.md).

Repairs address resolver lock metadata, one analyzer conditional, MSVC stdio
constants, CocoaPods configuration assignment and explicit phone test layout.
Core history confirms example 117 never provided the assumed package fixture;
test shipped content honestly and retain package VM coverage with a separately
named fixture. Core stays pinned to 476a30a under the consumer-first ruling.

The inherited OHOS SO is backed up and untracked after hosted replacement
success; no local file was deleted. The next hosted run must regenerate it from
a clean checkout. Source/target parity, final CI and target acknowledgement
remain open. No local product builds/tests or dependency tools ran.

Follow-up: published repair `57c50fa` passed all native workflows and five app
platforms. Linux checks passed; Windows package restoration hit long Git paths
twice. The ci-decoupled ruling allowed verified source/target synchronization
and target acknowledgment at that SHA while CI repair continued. The new
Windows setup and real package-compiler library override preserve the gates.
See [repair evidence and migration snapshot](../../tasks/11-26-github-workspace-migration/research/hosted-57c50fa.json)
and the execution evidence. Final CI acceptance remains separate.

## Session 10. Python product rollout and user guides

On 2026-12-02 PR #1 integrated the Android release manifest and OHOS HAP and
APP delivery in `a10f740`. Three user guides and developer notes followed in
`d485789`. Linux CI then caught a native worker starting before the caller
could cancel it. PR #2 deferred worker dispatch and preserved both lifecycle
assertions. All nine workflows and 16 jobs passed at merge `adf01321`.

The [rollout task](../../tasks/archive/2026-12/12-02-product-rollout/integration.md)
records the two PRs, package hashes, run and job IDs, branch cleanup and the
cross-app research. The repository retains the user icon and both migration
stashes. Cross-app implementation waits for the next coordinator's freeze.
