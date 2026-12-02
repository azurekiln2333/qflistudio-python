# Cross-app Python toolchain reconnaissance

**Research only.** Implementation waits until rollout completes and coordinator `w6D:p1` explicitly announces contract freeze. No freeze notice has been received for this review. This note proposes no protocol fields and freezes no decisions.

**Evidence baseline:** `f606246585f01d517307ea00516c482eba785e1a` (`docs(research): map Python cross-app toolchain gaps`). All file:line references below are repository-relative and refer to that immutable revision. The later cancellation fix is recorded in the rollout review.

## Android native runtime and CLI

- `native/android/CMakeLists.txt:21-30` builds the tracked MicroPython embedding and shared runtime/port sources into the shared library `qfli_py`, together with the JNI wrapper. The C API exposes cancellation-token lifecycle at `native/src/qfli_py_bridge.h:49-55`, run/execute operations at `:71-88`, result cleanup at `:90-91`, and the runtime version at `:93-103`. Execution acquires the global runtime lock, initializes the VM, and returns captured results (`native/src/qfli_py_bridge.c:440-524`).
- `android/settings.gradle.kts:26` explicitly includes the Flutter `:app` module. `android/app/build.gradle.kts:1-5,32-42,46-50` applies Flutter, builds the shared `qfli_py` target, and selects `armeabi-v7a`, `arm64-v8a`, and `x86_64`. The inspected `native/android`, `native/src`, and `android` paths contain no Android CLI executable target or native `main`. The separate `native/tests/smoke.c:71` entry point is a host test, not an Android CLI target.
- **Reusable:** the embedded MicroPython sources, port configuration, C bridge execution semantics, project-file support, and Android NDK build setup. The existing shared library is not itself a CLI executable. A standalone CLI would need a native entry point and an executable build/staging path. A source-based executable target could reuse the runtime sources/configuration without the JNI adapter. This observation does not select a linking or packaging design.
- **CLI/transport gaps:** the inspected Android build has no launcher that reads a selected source script and invokes `qfli_py_execute`, no exposed FD-backed execution mode, and no executable/ABI staging path. Live ProcessBuilder stdin/stdout/stderr would require transport work beyond the current finite-input/captured-output interface. Whether that work belongs in the HAL, stream layer, another adapter, or a combination remains a design question.
- The JNI entry points are tied to `QfliPyNative` (`native/src/qfli_py_jni.cpp:63-72`). Kotlin loads the library at `android/app/src/main/kotlin/com/azurekiln/qfli/pyflow/QfliPyNative.kt:29-35` and handles native-channel calls at `:125-157`. Actual Flutter channel creation and handler registration occur in `android/app/src/main/kotlin/com/example/qflistudio/c/MainActivity.kt:43-48`.

## Runtime capabilities and semantic gaps

### Run and compile

- `native/src/qfli_py_bridge.c:316-325` parses and compiles Python source, optionally saves `.mpy`, and executes unless compile-only is set. It can also load `.mpy` through the separate `bytecode_file` path (`:308-312`). The observed compile path produces MicroPython bytecode, not a native executable.
- The native API receives source text plus entry-file metadata (`native/src/qfli_py_bridge.h:60-88`). In source mode, it does not read the entry script from disk. The app reads source in `compile()` at `lib/python_runner.dart:87-88` and in `run()` at `:299-305`. The `.mpy` execution branch passes an empty source string rather than reading the artifact as text (`:304-305`).

### Arguments

- **`sys.argv` is entry-only, not absent.** MicroPython initializes it as an empty list (`native/micropython_embed/py/runtime.c:146-148`). The bridge appends the supplied `entry_file` when it is nonempty (`native/src/qfli_py_bridge.c:198-213`). In that case, the resulting list is `[entry_file]`. With no entry-file metadata, it remains empty.
- **Additional script arguments are not forwarded.** The native execute signature has no argument-vector parameter (`native/src/qfli_py_bridge.h:81-88`). The app terminal rejects extra script operands at `lib/python_terminal.dart:111-123`. Its comment/message about lacking a `sys.argv` contract must not be read as evidence that the runtime lacks the attribute or the entry-only value. This research does not choose future argument semantics.

### Input/output

- Current input is one complete NUL-terminated string (`native/src/qfli_py_hal.h:27-28`, `native/src/qfli_py_hal.c:43-65`). The HAL measures its length with `strlen`, so this interface is not a length-delimited arbitrary-byte stdin transport.
- `input()` and `sys.stdin` consume the same finite input cursor through separate hooks: `input()` uses the port's readline hook (`native/micropython_embed/port/mphalport.h:40-46`, `native/src/qfli_py_hal.c:174-191`), while `sys.stdin` uses `mp_hal_stdin_rx_chr` (`native/src/qfli_py_stdio.c:52-69`, `native/src/qfli_py_hal.c:194-199`). These paths do not wait for later input from a parent process.
- Output is captured in fixed 256 KiB stdout and 64 KiB stderr buffers (`native/src/qfli_py_hal.c:29-36`). Each reserves one byte for the trailing NUL and marks excess output as truncated (`:92-129`). `sys.stdout` and `sys.stderr` route writes into those buffers (`native/src/qfli_py_stdio.c:71-81`). The bridge constructs its result from captured output after execution (`native/src/qfli_py_bridge.c:516-524`), rather than exposing live ProcessBuilder streams.
- A future live-stream mode must account for both input hooks and the output paths. Capture retention, buffering, backpressure, output limits, and exit-status mapping are unresolved contract questions, not existing FD capabilities.

### Files and imports

- **Custom `open()`:** `qfli_py_file_begin` canonicalizes the supplied project directory as the file root (`native/src/qfli_py_file.c:27-33`). The path resolver checks existing canonical paths, or the canonical parent for a new file, against that root (`:73-120`). The custom `open()` invokes this resolver before opening the file (`:267-286`). These are the custom file API's containment checks, not proof of a complete filesystem sandbox.
- **Initial import paths:** the bridge rebuilds `sys.path`, adding the entry-file parent when a separator is present, then the project root, its `lib` subdirectory, and its `.qfli/python/bundled/v1` subdirectory when project metadata is supplied (`native/src/qfli_py_bridge.c:193-242`). Normalization uses `realpath` when available and retains the supplied path when an optional directory does not exist (`:169-190`).
- **Entry-source boundary:** source text is supplied by the caller. The native source branch parses that text without resolving `entry_file` through the custom file containment function (`native/src/qfli_py_bridge.c:298-318`). The entry-file parent is added to the import path without a project-root containment check (`:198-210`). By contrast, the explicit `.mpy` input path calls `qfli_py_file_resolve` before loading (`:308-312`). A future launcher must define its entry-file validation policy. The current source interface alone does not enforce one.
- **Bundled-module preparation and version coupling:** the app prepares bundled assets before execution (`lib/python_runner.dart:329-337`). Asset loading and destination construction occur at `lib/python_packages.dart:106,121-139`, with writes committed at `:151-162`. Dart uses `.qfli/python/bundled/${bundle.version}/...`, while the native initial import path contains the literal `v1` (`native/src/qfli_py_bridge.c:222`). The current manifest also declares `v1` (`assets/python_stdlib/manifest.json:1-3`), so these paths currently agree. Changing only the bundle version/preparation location would not update the native import path. It would not automatically make a new bundle directory searchable. This is a version-coupling constraint, not evidence of a current version mismatch or universal import failure.
- **Import containment gap:** Android compiles against the tracked embed port (`native/android/CMakeLists.txt:31-34`), which enables MicroPython's POSIX file reader on non-Windows platforms (`native/micropython_embed/port/mpconfigport.h:84-94`). Source-module imports use `mp_lexer_new_from_file` (`native/micropython_embed/py/builtinimport.c:258`), which calls `mp_reader_new_file` (`native/micropython_embed/py/lexer.c:893-899`). That reader calls OS `open()` directly (`native/micropython_embed/py/reader.c:137-145`). Do not extend the custom `open()` containment claim to imported modules. Entry-source selection, entry-derived import paths, and module loading are distinct boundaries for the future contract.

### Cancellation and shell scope

- The runtime already provides cancellation tokens (`native/src/qfli_py_bridge.h:49-55`). On the Android/OHOS POSIX branch, requests and reads use atomic operations (`native/src/qfli_py_platform.c:396-404`). VM hooks call `qfli_py_check_cancel` (`native/micropython_embed/port/mpconfigport.h:65-68`), which raises `KeyboardInterrupt` when the active token is set (`native/src/qfli_py_bridge.c:78-82`). The bridge also checks the token after acquiring the runtime lock and can return exit code 130 before VM initialization (`:459-464`). These observations do not establish an end-to-end app cancellation acceptance result.
- The observed adapters use tokens inside the host process: JNI passes a native token pointer (`native/src/qfli_py_jni.cpp:92-95,110-128`), NAPI exposes create/request/free operations (`native/src/qfli_py_napi.cpp:395-441`), and Dart FFI binds the execute and cancellation exports (`lib/python_ffi.dart:249-261`). These are not an implemented parent-process cancellation transport.
- A standalone boundary still needs a decision between process termination alone and a graceful cancellation request before forced termination. VM-hook cancellation does not by itself define interruption of a future blocking FD stdin read. Existing sleep handling polls cancellation separately (`native/src/qfli_py_hal.c:231-253`). Later source cancellation repair and hosted CI remain outside this research review.
- The port disables the Python `os` module and REPL helper (`native/micropython_embed/port/mpconfigport.h:94,130`). The inspected runtime/entry paths do not establish a shell-command or child-process interface. This is a statement about the observed capabilities, not a security-sandbox guarantee.

## OHOS integration points

- `ohos/entry/src/main/ets/entryability/EntryAbility.ets:15,41-48` registers the existing in-app Python native MethodChannel.
- `ohos/entry/src/main/ets/plugins/QfliPyNative.ets:94,196-205,517-558,568-607` defines the `qfli_py/native` channel and bridges run, syntax-check, compile, and run-control calls to the NAPI runtime.
- `native/src/qfli_py_napi.cpp:188-201` invokes the same native bridge from its async-work executor. Async work is created and queued at `:376-391`. Cancellation-token create/request/free operations are at `:395-441`.
- `EntryAbility.ets:86-92` contains outbound URL-view `Want` construction, not an inbound Python request handler. With `OFFLINE_ONLY = true` (`:20-21`), the handler rejects `openUrl` before that branch (`:58-63`). The inspected entry paths contain no cross-app Python request/response handler. The manifest's declared ability skills are home-launch skills (`ohos/entry/src/main/module.json5:23-33`).
- The app's native ABI configuration selects `arm64-v8a` and excludes x86_64/armeabi-v7a libraries (`ohos/entry/build-profile.json5:5-11`).

## Contract questions to settle after the freeze notice

1. Which command spelling, invocation forms, additional script arguments, and advertised actions are supported? The baseline is entry-only `sys.argv` with no additional argument forwarding. Is `.mpy` generation or execution in scope?
2. Is stdin a finite piped payload or an interactive stream? What byte/text semantics, output limits, backpressure, buffering, capture behavior, and exit-status mapping apply?
3. What defines the script's working directory and project root? Which entry-source validation, entry-directory/import-path restrictions, and filesystem boundaries are required? Which module assets and bundle versions are available, and how must their staging paths agree with the native import roots?
4. Is ProcessBuilder cancellation immediate, or should the CLI first request graceful VM cancellation before a forced kill? What happens during a blocking stdin read?
5. Which ABI artifacts and packaging/signing evidence are required for the toolchain APK?
6. For OHOS, what request/result behavior is needed beyond the existing in-app native channel, and how should missing-app handling work?

This review used read-only source and citation inspection. No software implementation, Git mutation, CI dispatch, local build/test/analyzer, dependency installation, or download was performed. Runtime acceptance and artifact/signing evidence require separate GitHub-hosted validation and the coordinator's records.
