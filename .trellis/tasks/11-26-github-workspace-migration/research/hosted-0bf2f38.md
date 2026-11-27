# First published candidate: hosted evidence and repairs

App commit: `0bf2f3805966d2c4381612dd17250b17d7a94237`.
App tree: `67ca6cae1cf6688f4fb77ef3f7e62ffcffedd6c9`.
All runs below are GitHub-hosted push runs on main, attempt 1, on 2026-11-27.
The orchestra gate passed with no problems or warnings at 15:54:47 +08:00.
Four Herdr Pi observers read exact-run metadata and job logs; no package or SDK
was downloaded locally. These results do not validate later source commits.

## Inputs actually observed

- Core: `476a30acee21dc486ee2849dd8064a7be665e4d5`, tree
  `356cc7e32077f58f7a8a0448910f0de988ba90e5`.
- Flutter OHOS: `3.41.10-ohos-1.0.1`, framework
  `adaf911c35c9136a7d18fc424d714c9ec7724e60`.
- Both app-check host logs print actual Dart `3.11.5`, DevTools `2.54.1`.
  This supersedes the earlier missing-Dart-version evidence; no local cache
  was used as proof.
- MicroPython gitlink: `ecfdd5d6f9be971852003c2049600dc7b3e2a838`.

## Final run and job outcomes

| Workflow | Run | Jobs and outcome |
| --- | --- | --- |
| app-check | 45961737494 | Workflow lint 140380903583 passed; Linux 140380904068 failed; Windows 140380903921 failed |
| native-build | 45961737590 | Android arm64 140380904080, arm32 140380903995, x86_64 140380904120 passed |
| native-apple | 45961737564 | macOS 140380903195 and iOS 140380903432 passed |
| native-ohos | 45961737608 | Both ABIs in job 140380903687 passed |
| app-android | 45961737549 | APK job 140380903454 passed |
| app-linux | 45961737541 | Debian/archive job 140380903719 passed |
| app-windows | 45961737675 | Build job 140380903964 failed; no installer/zip |
| app-apple | 45961737479 | iOS 140380904015 failed; macOS 140380903620 passed |
| app-ohos | 45961737696 | Native producer 140380904704 and package consumer 140382155851 passed |

## Current blockers and minimal repairs

1. Both restores succeeded but changed only the displayed `re_editor` dependency
   classification from `direct overridden` to `direct dev`. The independent
   unchanged-lock gate correctly failed. Preserve vendor path/version and commit
   the resolver classification; keep the guard.
2. Both analyzers reported one missing-braces diagnostic in
   `tool/python_debugger_ohos_audit.dart`. Add braces around that conditional.
3. Windows host/app builds failed on `SEEK_SET`/`SEEK_CUR` in MicroPython stream
   code. Supply standard stdio constants through the private MSVC shim.
4. Linux Flutter suite ended `+240 ~12 -5`: two startup HomePage expectations,
   one named-workspace route wait, one tools HomePage wait, and one content
   package-fixture assertion. The first four depend on a phone route while the
   pinned core chooses layout using the real host OS. Explicitly select the
   existing phone form-factor API in those three test fixtures.
5. The content integration test expects `python-example-117` with
   `pricing/__init__.py` and `pricing/totals.py`. The pinned core examples blob
   `4021b3df3edc706aa79a252eb2a6fec4cf58c0ba` instead has CPython/pip/venv content
   and empty fixtures. Independent core review confirms the first 120-row
   emission already had this contract. Test the real shipped 008 stdin and 117
   CPython metadata, and preserve multi-file package-import/native coverage in
   a separate, explicitly test-owned fixture. Do not relabel that fixture as
   shipped content or send 117 to the embedded runtime.
6. CocoaPods 1.17 rejected the iOS helper's `pod_target_xcconfig` getter. Build
   the hash locally and assign once through its writer, retaining every value.

Linux native debugger (30 tests), Dart FFI (32 cases), Python regressions
(38 tests), CI negative tests (25), and vendor overlay (4) passed. Linux C smoke
was skipped after lock failure. Windows native-dependent suites were skipped
after compilation failure; synthetic process controls are not real process
coverage. No failed overall result is overridden by these partial successes.

## Artifact identities

Digests in this table are GitHub archive metadata, not individual member hashes.
Artifacts have 14-day retention; a later handoff must recheck availability.

| Artifact | ID | SHA256 |
| --- | --- | --- |
| checks-linux | 15181645020 | 2146139b58a027eb5d3ce271ed15c6009ac80d1c3f6210456a28af1d5fa7a0c9 |
| checks-windows | 15181023653 | de77fe065102987408686213c6fd9a289c0c12a6833bfd855b4e2c40f0fca4cb |
| native-android-arm64-v8a | 15180758708 | 9821b09cb6ba78e01d18819482118e6e097fe08126020eacd5c6a042d8a6dc7a |
| native-android-armeabi-v7a | 15181290725 | 44d5668907102f26c283c2b8558dee3e788f9ee0fd5277ab1b0901aa986e771a |
| native-android-x86_64 | 15180758718 | 4b11d190eb7d20ee83a4429f09b7a838103d131a8119cc8a0f4cb2f3e9ed0cc3 |
| native-macos-universal | 15181320692 | 006f63ac7748e14bdb2521d348fa2342544724997adac81c85542b1bfd65f52f |
| native-ios-xcframework | 15181163111 | f0ffc4f012195428d9b566505f46e504b831c8b24d1cbe98621288809b7dd2b7 |
| native-ohos-arm64-v8a (standalone) | 15181068606 | f4a432b175d2184827fef02fa62e4bfe605feccb04ef50eb1ff08cec48de7a51 |
| native-ohos-x86_64 (standalone) | 15180719457 | 6063857acf9becbe3b955c94d713689d9dbc628d64c71892010f8dd8166a651a |
| app-android | 15181231930 | a56033c03fde79f6d4c3e72328df6affca5f84f755eec60c3b514e5d11595b59 |
| app-android-evidence | 15181575830 | 7e5ac55c975cf749a808d6fdc51b0feb896a44ef02a379c6e0cbc0e914eb5caa |
| app-linux | 15181118758 | 262840086612df53d5db73233bbeb35f579c490ae598a8bef4f5f7249db7663c |
| app-linux-evidence | 15181286278 | c771b2e14c17cfe13c115dd4bcfc97019909acba28995cea0d0dbbecc67ae576 |
| app-windows-evidence | 15181540504 | 2af65e59228a728047d86c1fce389fffeb4440ff2e04de962008861eb6db5073 |
| app-ios-evidence | 15181251239 | 6c4095f63555d383cfb0c5f061610c50a22869935c12d4f90ea1fbddd693f5aa |
| app-macos | 15180699656 | c9f33132647420f8c6ef66f37026f1b0a8c2c8175229756357cb0bcbf69a558a |
| app-macos-evidence | 15181556067 | 9a51d6b99860f3f3ecc554b088ce3fd657e785297fb66a41ab79411215a513e6 |
| native-ohos-arm64-v8a (app producer) | 15181143364 | f65a273b021b2d8d29f2f61ad13f6d0574152672f7943a73e42f162901d050a3 |
| native-ohos-x86_64 (app producer) | 15180884272 | 9a9fc3851c38b548b38085046cf76223b70ecac5d1d33b3258e5c78e6fea30f2 |
| app-ohos | 15181845748 | 236a530a607aa878c227d46baa59c170baedd4f0e55edbaafd9988a19990590c |
| app-ohos-evidence | 15181940693 | 7c2f181cdcc4e0dce49d17b222ada8d4019a413c49092775c280b64fd13af3ee |

The Android APK member digest is
`1ed2841b783e706c5caed950aa23afb6a66a01a11f70c27c18d615039f1dc012`.
All three Android native ABIs passed 16 KiB ELF alignment; package checks also
validated the APK. Linux package validation included Debian installation.
OHOS producer/consumer matched the same run, attempt, source and gitlink;
the consumer verified native provenance before packaging the unsigned HAP.

The producer never reads the inherited tracked SO. The consumer requires the
exact artifact ID, verified handoff, copy and comparison; no fallback accepts
the old file. Hosted staged SO SHA256 was
`d6655405ccbd2c15e5266acf53390eb1d88a3ea893259408471ed76dc2bc4f38`.
The stripped HAP member SHA256 was
`2157306534855c68f772df5f1b9d3b7a8c7d9a62e92fff41bae9240246407761`;
loadable segments matched despite intentional stripping. After independent
backup and hash verification, the coordinator used `git rm --cached` to remove
the inherited SO from future clones, retaining the local original. This next
commit must pass fresh hosted regeneration without that tracked file.

Android uses a debug key; Linux/Windows packages are unsigned; macOS is ad-hoc
signed and not notarized; iOS/OHOS remain unsigned. There is no device, GUI,
keyring, store or distribution-signing acceptance. Migration remains open.

## Core-last decision

The 2026-11-27 17:00 brain ruling requires consumers to finish before core.
Keep the published core pin `476a30acee21dc486ee2849dd8064a7be665e4d5`; a final
core migration SHA is not a blocker. Record the pin in completion evidence and
list the later CORE_REF bump wave as pending follow-up. The core coordinator
confirmed this content-test correction does not require a core change.
