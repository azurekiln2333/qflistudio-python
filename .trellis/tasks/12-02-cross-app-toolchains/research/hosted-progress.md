# Python toolchain hosted progress

This task remains in progress on draft PR 3. Component success does not establish
Next-UID execution, release eligibility or an OHOS receiver. All validation below
ran on GitHub-hosted runners; artifacts remain on GitHub.

## Runtime baseline

Commit `0f33b4458b50088ae2b2284d1827115bab854124` adds the borrowed byte-oriented
runtime entry. All nine PR workflows passed. App hosted checks run `46870149307`
reported 100 native smoke assertions and 83 new runtime assertions passed.
Windows Flutter reported 265 passed; Linux reported 254 passed and 11 skips.
Both analyzers reported no issues. These runs predate the PIE adapter files.

## PIE protocol feedback

Commit `e4be778f3ab5293db39c74611208a7bd090ce62e` adds the true PIE drivers and
Linux protocol corpus. Commit `6e968c723681b410782f211135cbf325503fad26` updates
the task to frozen Next amendment 1. At the latter commit, eight PR workflows
passed and App hosted checks run `46882239140` failed in Linux job
`143464052921`, step `Build and check Linux toolchain drivers`.

The real-runtime corpus ran 18 tests; one Unicode argv expectation failed.
MicroPython list repr escapes non-ASCII code points. The fixture incorrectly
expected an unescaped string inside `print(sys.argv)`. The other 17 cases passed,
including actual bytecode compile/source-free rerun, byte I/O, limits and owned
Linux process-group termination/reaping. Windows checks and workflow syntax
checks passed. Superseded canceled runs are not counted as test failures.

Commit `ec0c8749b69c8c859e874fae3a1ab889012f67c0` fixes the fixture by directly
printing the argument, retains structural list checks, and adds amendment-1
stdin presence and assets-root tests. Root and independent source review found
no blocker. PR App hosted checks run `46910028186` passed all three jobs. Linux
job `143562625677` ran 25 protocol tests with zero failures/errors, including the
Unicode fix and seven new amendment cases. Native runtime assertions remained
83/83. Both hosts passed 46 CI helper tests, 30 native debugger tests, 38 Python
real-VM/audit tests and four source-overlay tests. At this observation, eight of
nine PR workflows had completed successfully; App Apple packages was still
running. The completed runs are Native Android `46910027962`, Native OHOS
`46910028034`, Native Apple `46910028293`, App Android `46910028108`, App OHOS
`46910028480`, App Linux `46910028238`, App Windows `46910027971` and the checks
run above. App Apple is `46910028074`. These runs predate the packaging changes
below and do not validate their bytes.

## Android packaging component

The next component adds a pure AGP universal module and hosted staging after
the ordinary app APK finishes. It imports the two final app runtime members
unchanged, strips only the new PIE executables, inventories six final native
members and sixteen leased data members, and compares the packaged bytes.
Inspection covers ELF machine/PIE/dependencies/alignment, exact APK members,
canonical capabilities and typed, node-local Android manifest metadata.

Root and an independent source reviewer found no component blocker before
commit `2a8f30ec02c952d79d4881b9cf65bd049f760e55`. Hosted checks run
`46914391031` then passed all three jobs: both hosts ran 61 helper tests,
including the fifteen new packaging cases. Linux again passed 83 runtime
assertions and 25 protocol cases. Flutter reported Windows 265 passed and
Linux 254 passed with eleven skips.

App Android run `46914390970`, job `143578222110`, built both PIE executables
for both ABIs and completed `:toolchain:assembleRelease`. The final inspector
rejected `classes.dex` in the pure extension APK. This is a real package
failure after successful compilation, not a native compiler failure. Keep the
no-DEX guard while correcting the module's generated-code configuration.
The bounded follow-up disables generated BuildConfig/resource values and
enables standard release R8 shrinking. AGP's generated R jar is an independent
class input; javac reporting no source does not prove the absence of bytecode.
Commit `942e3a09c0a8f5c0610003f6aa1e42c023596049` contains that follow-up.
PR Android run `46922007050` executed R8 and passed the no-DEX guard. It then
failed the later `hasCode=false` manifest assertion. The failed log did not
include the actual aapt2 XML dump, so it does not establish that the packaged
boolean changed. Preserve the guard and capture/validate the actual printer
representation. Push Android run `46921786494` reached the same later failure.
All nine PR workflows completed at this head: eight succeeded, and only App
Android failed. The successful runs are checks `46922006317`, Native Android
`46922006274`, Native Apple `46922006493`, Native OHOS `46922006640`, App Linux
`46922006624`, App Windows `46922006918`, App OHOS `46922007040` and App Apple
`46922006388`.

The parser follow-up handles the exact Android namespace URI printed by
AAPT2 and accepts a short `android:` alias only under its scoped explicit
binding. It retains boolean types, node-local metadata and duplicate rejection,
and exposes a bounded raw manifest dump on failure. AOSP frameworks/base
`4e43ad12e1b211f15152e9c5b16b0fe88e6b93f3`, `tools/aapt2/Debug.cpp` XmlPrinter
and `ResourceValues.cpp` BinaryPrimitive::PrettyPrint establish the URI and
literal-boolean printer behavior. New fixtures cover those representations
and reject namespace lookalikes, wrong types, cross-node metadata and normalized
duplicates. Commit `e870a71265b90bb1b01679c3f681bbf4e40cb5e9` contains the fix.
Its push Android run `46928536688` and PR Android run `46931922182` passed.
The latter source also passed App hosted checks `46931922188`: Linux ran all
26 protocol cases, and both hosts ran 67 helper, 30 debugger, 38 real-VM/audit
and four overlay cases. The final Android inspector accepted unchanged app
runtime bytes, six native records, sixteen lease files, two real PIE ABIs,
16 KiB ELF/ZIP alignment and the pure manifest. Only ordinary app/evidence
artifacts were uploaded; toolchain output remained diagnostic staging.

All nine PR workflows completed at `e870a712`: eight passed, while Native
Apple `46931922213` failed in macOS job `143642641933`. The iOS sibling passed.
Successful PR runs were Android `46931922182`, checks `46931922188`, Linux
`46931922187`, Windows `46931922243`, OHOS `46931922238`, Apple packages
`46931922273`, Native Android `46931922486` and Native OHOS `46931922198`.

The macOS failure is `test_stop_queued_behind_another_vm_never_executes_entry`
at `native/tests/debugger.py:472`: the ordinary worker had ended when the test
asserted it remained alive. That fixture used a 150 ms VM sleep and a 30 ms
host sleep without a lock-entry handshake. Source review confirms debug
`running` is emitted before the runtime lock, and queued cancellation is
checked after acquiring that lock but before VM setup. The fixture follow-up
uses ordinary-VM ready/release markers, captures holder errors, requests stop
before release and joins both workers. It preserves the production runtime
and requires new exact-head macOS/Linux/Windows hosted evidence.

Commit `e119292` changes the three directory-only opens to search-only `O_PATH`
descriptors, preserving no-follow, final permissions and regular-file checks.
The added hosted nonroot regression independently proves `O_RDONLY` fails with
`EACCES` on two `0111` directories before checking run, compile, CLI and link
rejection. Independent source review passed. At `942e3a09`, PR hosted checks
`46922006317` executed that case successfully and passed all 26 protocol tests
in 4.322 seconds. Both hosts again passed 61 helper, 30 debugger, 38 real-VM/
audit and four source-overlay cases. This remains host component evidence.

The output stays on runner diagnostic staging. It has no contract provenance,
candidate/gate/promotion receipt or final toolchain artifact upload while the
external pins are missing. Host component tests do not prove Android execution.

## Queued-cancellation fixture acceptance

Commit `dc99c5eac554d0ee5dfce0756b2512088a7529cf` synchronizes the ordinary
VM holder and queued debug worker with ready/release markers. Nested failure
cleanup attempts release and joins both workers. No production runtime changed.
All nine pull-request workflows passed at that exact source:

| Workflow | Run ID | Result |
| --- | --- | --- |
| Native Android | 47017046008 | success |
| Native Apple | 47017045881 | success |
| Native OHOS | 47017045872 | success |
| App hosted checks | 47017045887 | success |
| App Android | 47017045869 | success |
| App OHOS | 47017045840 | success |
| App Apple | 47017045853 | success |
| App Linux | 47017045879 | success |
| App Windows | 47017046071 | success |

Hosted Linux ran 26 protocol, 67 packaging/helper, 30 debugger, 38 real-VM/audit
and four overlay cases. macOS Native Apple job `143949001279` ran 30 debugger
cases in 1.091 seconds, including the queued-stop case at
`2026-12-03T02:09:11.882Z`. Native macOS artifact `15677383560` has upload digest
`d2d09a40f5d2e17e73305039fb1804b9c8c2f79aed`.
These are component results. Packaging retains its existing unsigned/debug or
ad-hoc signing limits and does not establish Next-UID or release acceptance.
The separate push run `47017038847` ended cancelled at `2026-12-03T02:51:54Z`:
Linux job `143948977049` stopped during native prerequisites/runtime checks.
Its Windows and workflow-check jobs passed. The Linux log stopped during apt
update, before either native C harness ran. The check annotation records the
45-minute job deadline. The same step in PR run `47017045887` completed in 39
seconds with 100/100 smoke and 83/83 toolchain-runtime assertions. This cancelled
push run is not a tenth successful PR run.

## Amendment 2 handoff

Read exact Next commit `9e74ae678acf87573700161c38bc83e4aa09334f` and compare
its design with amendment 1. The design blob is
`e791debc8f9518009ba3b412461cce8ca1244cae`. The parser now retains valid number
lexemes without conversion, validates integer fields after accepted, rejects
unknown envelope keys before accepted and enforces positive int64 lease strings.
The existing entry byte/character checks remain intact. Primitive fixtures cover
exact numeric tokens; the protocol corpus grows from 26 to 30 methods. It checks
correlation, lease endpoints and real 240/241-byte and prohibited-name fixtures.
Root and independent source reviews passed. Commit
`ea805b4dbb3e2e0fad466486b53821e601405090` reached hosted PR run `47032563946`.
Linux job `144000746807` passed the native build and primitive vectors, then
failed one of 30 protocol tests: the valid 240-byte entry returned exit 1 at
`protocol_test.py:552`. The log did not print its error frames. The other 29
protocol tests passed; the Windows and workflow-check jobs passed. Source review
traces the absolute entry name to `qstr_from_str`, whose default one-byte length
field rejects strings of 256 bytes or more. The protocol's 240-byte relative
entry is longer after adding the canonical project root. The follow-up retains
the entry limit and full absolute path, and requires new hosted evidence.
Both the maintained and compiled embedding port now set
`MICROPY_QSTR_BYTES_IN_LEN=2`. The headers have identical bytes. Generated QDEF
entries store numeric lengths selected through `qstr_len_t`; persistent-code
serialization stores qstr lengths as variable-length integers. The port change
does not require changed qstr IDs, a .mpy header version or a C ABI change.
Next owns the private complete snapshot; amendment 2 changes no OHOS,
capability or release record schemas.

## Amendment 3 handoff

Read exact Next `2ceb001003b4185b01544242116bb7fb0d07e1e4`, design blob
`8117175f49c174d190b340e29d4851a4bc8dba34`, and its review receipt/delta.
The normative canonical capability vectors are copied byte-for-byte into
`tool/ci/fixtures/capability-canonical-vectors.json`: both source and copied Git
blob are `e08296014837f5095f462db3e62af126d8a6bb85`. Hosted conformance tests
check the four exact byte/length/hex/digest vectors and rejection inputs.
Python retains three nonquery actions and rejects queryModes on each. Focused
protocol cases prove compiled-ABI mismatch before accepted and escaped semantic
NUL after accepted. Amendment 2's parser/snapshot rules remain in force.
Implementation and new hosted evidence are tracked separately from the freeze.
The packaging helper now rejects decoded surrogate code points recursively in
both the strict loader and canonicalizer. Five hosted test methods cover the
four exact canonical vectors, seven normative rejects, invalid UTF-8, nested
surrogate keys/values and queryModes on each Python action. Source review passed;
runtime execution remains pending on the new head.
The protocol corpus now contains 32 methods. Its entry-boundary case executes
exact 240-byte ASCII and UTF-8 paths whose canonical absolute names exceed 255
bytes, checks full argv0/__file__ output, analyzes and compiles without source
effects, and reruns hashed/header-checked bytecode after removing source. The
bytecode entry also has a 240-byte name. Return-code assertions include emitted
frames and raw stderr. The 241-byte and prohibited-path fixtures stay intact.
Additional cases distinguish compiled-ABI mismatch and NUL correlation/lease
preaccept failures from correlated semantic NUL entry/argv errors. New exact-head
hosted validation remains required; no local runtime checks ran.

## Amendment 3 component acceptance

Commit `e22e3593ecb373906eb3f8f9e57819c0f808ba77` passed all nine
pull-request workflows on December 3, 2026:

| Workflow | Run ID | Result |
| --- | --- | --- |
| App hosted checks | 47045582557 | success |
| Native Android | 47045582479 | success |
| Native Apple | 47045582571 | success |
| Native OHOS | 47045582497 | success |
| App Android | 47045582518 | success |
| App OHOS | 47045582550 | success |
| App Apple | 47045582548 | success |
| App Linux | 47045582502 | success |
| App Windows | 47045582541 | success |

Hosted Linux job `144044409954` passed all 32 protocol methods in 4.459 seconds
at `2026-12-03T06:05:08Z`. The full 240-byte source/bytecode path case passed,
including argv0/__file__, compile without side effects and source-free rerun.
The compiled-ABI and semantic/correlation-NUL cases passed. Both hosts passed
72 packaging/helper, 30 debugger, 38 real-VM/audit and four source-overlay tests.
The four frozen canonical byte/digest vectors and all rejection vectors passed.
Native Apple passed the 30 macOS debugger cases in 1.204 seconds, including
the ready/release queued-stop fixture at `2026-12-03T06:30:28Z`.

Android inspection at `2026-12-03T06:06:54Z` reports unchanged app runtime bytes,
two ABI inventories, true PIE, 16 KiB ELF/ZIP alignment and pure manifest.
The uploaded ordinary app artifact digest is
`6a46a624e35df8996fc3a98399f9d5de0ab100e91f7ec37eb26e71dc5dda4f5f`;
the inspection-evidence artifact digest is
`68f35684b55c857f530b990616b5d12031f5fd5b75f38eb6ddac897136b5a145`.
These are upload artifact digests, not final toolchain APK hashes. The toolchain
APK stayed in runner diagnostic staging. No candidate/gate/promotion or final
toolchain upload was emitted. Existing unsigned/debug/ad-hoc signing limits
remain; component success does not supply Next-UID or release acceptance.

A release classifier was accepted after this progress entry was drafted. Its
accepted source and integration boundary appear in
`release-integration-boundary.md`. The immutable release main revision is
`3ae0f5b7648df0f3585cbdbb6fb2243b135383d2`; source blobs are
`e67af3ffe94ace80e3a53cfe587f4355929f9ec0` and
`9303eae8579e2c4beab91a93c64c49a9612d5e15`. Main hosted run
`47044240514`, attempt 1, passed all three jobs. PR run `47042094440`, attempt
1, passed all three jobs at head `cb00cf1d1fb2e5e3b5f0d34662ba454d369d6fad`.
Use only the accepted CLI: `inventory --apk APK --output inventory.json` and
`compare-inventory --before inventory.json --after SIGNED_APK --output
signed-inventory.json`. The CLI inventory uses `name`, `size`, `sha256` and
includes directories. It is not canonical `apk-entry-inventory/1`; do not
reinterpret its records or digest. A separately reviewed actual-ZIP safety,
member-type and regular-file adapter plus accepted canonical name-to-path
mapping remain required. Java 17, `apksigner` on PATH, canonical build-tools
35.0.0 `lib/apksigner.jar`, consistent `ANDROID_SDK_ROOT` / `ANDROID_HOME`,
and adjacent Java source are required for v1 metadata classification. The
inventory is payload evidence, not signer identity or device acceptance. The
private release repository ID is `1479726844`; Python secrets are `[]`, and no
approved transport exists. Do not assume `github.token` access or publish
private files. The official receipt at release
`98ebe86568be3e99476e64060d5a5e8abf1b1217`,
`.trellis/tasks/12-02-toolchain-signing/research/classifier-accepted-api.md`
(blob `956f916f1ded48b20a14929fe6d071b06ac1d9f7`), records these limits.
Root read its exact Git object. It identifies 171 passing tests in both runs,
separates mocked malformed/forged cases from real signed fixtures, and grants
neither public source redistribution nor a hosted private checkout.

PR 3 was draft at this historical observation. It subsequently merged as a
component delivery; see [PR 3 merge receipt](pr3-merge-receipt.md).
Core S3's delivery gap at this observation is historical. Its accepted green
source is now available; see [Core source delivery](core-source-delivery-receipt.md).
Python pin adoption and receiver integration remain pending. Next runtime
parser/snapshot source-review receipts are not yet delivered. Its green
implementation, UID gate, uploader and verifier pins remain pending.

## External integration gates

- Contract: Next amendment 5 `67b384e0be946af43796852ceb920f15ee0b5c42`, design blob
  `40c81bc0e2da3c9339ecaab8c0069627d92c637a`. Amendment 4 opaque IDs and
  amendment 5 packageName grammar are adopted in the current source.
- Core S3: accepted green source is available at
  `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`, documented by Core receipt
  `0fff0893c8faee2d2a6f72d5c703d5d9acdbe74a`; see
  [Core source delivery](core-source-delivery-receipt.md). Python's
  `core_implementation_sha` remains null. PR 4 verified the synchronized
  receiver bytes on both hosts. Python dependency adoption, receiver/runtime
  integration and device acceptance remain open.
- Next gate: reviewed green reusable workflow, uploader/verifier and test-source
  implementation receipts remain pending. Closed schema examples are synthetic.
- Next Android snapshot source is now merged in Next main. The implementation
  commits are `0808661e19d27b14a7362c81e49e2bf523283122` (sealed snapshot
  materialization) and `fcae93a80890203976efb7ab379b596a7b005750` (owned
  descriptor capture), merged by Next PR 3 as
  `fc60974438fef2786dfeb0095722c29a091c869c` and present on Next main
  `5fd42d5127c22d735603470436127cfd6da31e37`. Hosted source evidence is
  `47240291406` (Android snapshot native checks, success) and `47240291476`
  (Android toolchain host tests, success). These checks cover host/JNI/ABI and
  snapshot policy only. They do not provide Next-UID two-APK execution, a
  reusable gate, uploader, verifier, signer/device/API29/16 KiB acceptance, or
  a release receipt. Python has not adopted these sources as a runtime pin.
- Payload inventory: accepted release classifier source revision is identified by
  owner delivery at `3ae0f5b7648df0f3585cbdbb6fb2243b135383d2`, with all three main
  checks green at run `47044240514` attempt 1. Only the `inventory` and
  `compare-inventory` CLI is supported. Its `name`/`size`/`sha256` inventory
  includes directories and is not canonical `apk-entry-inventory/1`. Keep
  diagnostic-only until separately reviewed actual-ZIP safety, member-type and
  regular-file validation plus canonical name-to-path mapping are accepted.
  Approved public transport at
  `a41ff44c81426da2fd8f0ace5d152984e6bbad8c` supersedes the private transport
  gap under release receipt `e0c0a6df8ae179d497943aab9cf7881677101232`.
  The secret-name inventory is `[]`; no private credential is required.
  Do not assume `github.token` access or publish private source. The official
  receipt at `98ebe865` records the private-source limits. Arbitrary META-INF exclusion remains
  forbidden. Main-only producer provenance remains required; component PR
  evidence does not establish release eligibility. See `release-integration-boundary.md`.

- No final extension artifact is published. Candidate promotion must use exact
  same-run/attempt outputs and the unchanged original APK members.
- Linux component proof is not Next app UID, current signer-set equality,
  API 29 or actual x86_64 16 KiB execution proof. OHOS remains unavailable.

## Accepted component PR checkpoint — 2026-12-04

PR 3 merged as `e22bff3a8d3dd002a09f1f0a6d6d1d716869c626` after all nine
workflows and 16 jobs passed at `efba90f8e2992381ee392a13df635603a3e28841`.
See the [immutable merge and acquisition receipt](pr3-merge-receipt.md) for
exact PR runs and the successful main-only public classifier fetch. Later
documentation revisions require their own exact-main validation. The task
remains in progress for the external integration gates above.

### Historical amendment 5 implementation head

Feature head `217528046fb16dbf62580245e2dde4d78caed5cb` adopted the decoded
packageName grammar and keeps valid differing names in the accepted lease. The
source validator is `native/toolchain/toolchain_common.cpp:106-125,269-275`.
The protocol regression file preserves the original 32 methods and full 240-byte
entry fixture, adding five A46 cases at `native/toolchain/tests/protocol_test.py:682-780`.
Earlier profile evidence at `b60212a` is valid component evidence; it does not
substitute for current-head CI.

## PR 4 receiver source verification — December 4, 2026

PR 4 merged at `cfcdb41d56b37b8a89fcda42d01fd0a61dccc095`. Its branch head
`2e772e4a186fc9381456532c3ca2f7e21f210b81`, PR checkout
`b91c63d6919fbc7419295c2252ef0845300dc6bd` and main merge have the same Git
tree, `8b5f935272a4ef3ad162f27e2b44696b014421b4`. All fifteen premerge
runs passed on attempt 1 (six PR, six push, three native dispatches, 26 jobs).
The nine workflow definitions also passed on the main merge, each on attempt 1.

| Workflow | PR run | Branch push or native dispatch | Main push or native dispatch |
| --- | --- | --- | --- |
| App hosted checks | 47331426620 | 47331417955 | 47341759965 |
| App Android | 47331426604 | 47331417868 | 47341759665 |
| App Apple | 47331426596 | 47331418163 | 47341759490 |
| App Linux | 47331426655 | 47331417753 | 47341759489 |
| App OHOS | 47331426730 | 47331417739 | 47341760239 |
| App Windows | 47331426676 | 47331417751 | 47341760173 |
| Native Android | — | 47332022674 | 47344830653 |
| Native Apple | — | 47332039983 | 47344845493 |
| Native OHOS | — | 47332051555 | 47344863632 |

Main hosted jobs `145071133584` (Linux) and `145071133675` (Windows) each
verified all ten receiver files from Core `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`.
Both reported manifest SHA-256 `075d71ab737c731414a804c094583484210efeb0ddd045df2e9f045a68c497de`.
All 26 receiver tests ran without skips within the 130 CI helper tests on
each host. The [source manifest and verifier contract](../../../../interop/shared/core/SOURCE.md)
names the original source directory, Git tree and consumer path.

Main Android job `145071131269` profiled the unsigned AGP toolchain APK
immediately after inspection. It recorded 27 entries and 814556 bytes.
The full APK SHA-256 before and after profiling was
`881c877b81a76ff244ba8cbb2a62a8dad6ddf4475cad2fb835f4c9b5bd2aafef`.
`app-android-evidence` artifact `15846068952`, archive SHA-256
`6271aba9ebaa0aabdc2ca94025b27e3907cfced48988e8edcc40af4ec6c4fee4`,
contains `toolchain-apk-zip-profile.json` and the main-only fetch metadata
for both classifier files at `a41ff44c81426da2fd8f0ace5d152984e6bbad8c`.
The [diagnostic profile receipt](apk-zip-profile-receipt.md) describes its
central and local ZIP fields. The component APK remains diagnostic.

A separate app-check dispatch `47344894738` supplied Core `97cad7ed` through
`core_ref` at the same main merge. Linux passed on attempt 1. Windows job
`145081906647` timed out on the third row of the whitespace comparison test,
which uses the test helper's 200 ms operation budget. The same source and
inputs passed on attempt 2. Windows job `145092220838` logged the expected
app and Core commits and passed all 265 Flutter cases. The run concluded
success. Python's default hosted dependency still selects `476a30acee21dc486ee2849dd8064a7be665e4d5`.

PR 4 delivers source verification. OHOS still advertises no actions.
Dependency adoption, Ability/runtime wiring, actual Next-UID execution, the
reusable gate and uploader/verifier pins, canonical ZIP adoption and Stage C
release acceptance remain open.

## NAPI preparation main validation — December 5, 2026

Main `b3b3077153709ccee2bd40179f656b383b54fd4a` adds the
[NAPI adoption preparation](napi-adoption-preparation.md) only. All nine
workflow-dispatch runs below completed successfully on that exact head, each
on attempt 1. All 16 jobs succeeded.

| Workflow | Run |
| --- | --- |
| App Apple packages | 47375634409 |
| Native Apple build | 47375647702 |
| App hosted checks | 47375659543 |
| App Android package | 47375673726 |
| App OHOS package | 47375694822 |
| App Linux package | 47375705304 |
| App Windows package | 47375722933 |
| Native Android build | 47375739665 |
| Native OHOS build | 47375751507 |

The default Core dependency remains
`476a30acee21dc486ee2849dd8064a7be665e4d5`, as the user requested.
Receiver source acceptance at `97cad7ed134f6f9f3f1dae00a1a4a51586b4a524`
does not authorize dependency adoption. Core adoption, NAPI/Ability integration,
target SDK and device acceptance, actual Next-UID execution, the reusable gate,
uploader/verifier pins, canonical ZIP adoption and Stage C release acceptance
remain open. These successful component runs do not close those gates.
