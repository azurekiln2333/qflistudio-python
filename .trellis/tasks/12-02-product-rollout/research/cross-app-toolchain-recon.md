# Cross-app Python toolchain reconnaissance

**Research only.** Implementation waits until rollout completes and coordinator `w6D:p1` explicitly announces contract freeze. This note proposes no protocol fields and freezes no decisions.

## Android native runtime and CLI

- `native/android/CMakeLists.txt:21-30` compiles the tracked MicroPython embedding and shared runtime/port sources into `qfli_py`, together with the JNI wrapper. `native/src/qfli_py_bridge.h:71-103` exposes the existing run/execute, cancellation, result cleanup and runtime-version APIs. `native/src/qfli_py_bridge.c:440-527` initializes the VM, runs it under a global runtime lock, and returns captured results.
- `android/settings.gradle.kts:26` includes only the Flutter `:app` module. `android/app/build.gradle.kts:1-5,33-42` applies Flutter, builds the shared `qfli_py` JNI target, and selects three app ABIs. There is no Android CLI executable target or native `main` in the inspected `native/android`, `native/src` or `android` paths.
- **Reusable:** the exact embedded MicroPython sources, port configuration, bridge execution semantics, project-file support, and Android NDK toolchain. The existing JNI wrapper is not reusable as a CLI entry point. A standalone executable needs a small native launcher and an executable target built from the same runtime source/configuration, with the JNI adapter omitted. This reuses the runtime sources rather than the exact existing shared-library artifact.
- **New CLI/transport components:** launcher code to read the selected script and invoke `qfli_py_execute`; an optional FD-backed stdin/stdout/stderr mode in the HAL and `sys` stream layer; and a packaging/ABI staging path for the executable and any declared data assets. The existing JNI wrapper is specifically tied to `QfliPyNative` (`native/src/qfli_py_jni.cpp:63-69`) and Kotlin registers its Flutter channel (`android/app/src/main/kotlin/com/azurekiln/qfli/pyflow/QfliPyNative.kt:31,125-136`).

## Runtime capabilities and semantic gaps

- **Run and compile:** `native/src/qfli_py_bridge.c:316-325` parses and compiles Python source, optionally saves `.mpy`, and executes unless compile-only is set. It can also load `.mpy` (`:312`). This is MicroPython bytecode compilation, not native-code compilation. The current API receives source text (`native/src/qfli_py_bridge.h:60-81`); it does not itself load the entry script from disk. The app reads source before invoking it (`lib/python_runner.dart:87,299-304`).
- **Arguments:** the bridge sets `sys.argv` to the entry-file path only (`native/src/qfli_py_bridge.c:212`). The app terminal explicitly rejects extra script operands (`lib/python_terminal.dart:28,114`). Argument forwarding is not implemented in this native interface.
- **Input/output:** current input is one complete string (`native/src/qfli_py_hal.h:28`, `native/src/qfli_py_hal.c:43-64,174-205`). `input()` and `sys.stdin` both read this finite source through separate hooks (`native/port/mphalport.h:40-46`, `native/src/qfli_py_stdio.c:52-69`). Output is captured in fixed 256 KiB stdout and 64 KiB stderr buffers (`native/src/qfli_py_hal.c:29-36,92-129`); `qfli_py_execute` returns it after execution (`native/src/qfli_py_bridge.c:516-527`). `sys.stdout`/`sys.stderr` route writes to those buffers (`native/src/qfli_py_stdio.c:71-81`). Live ProcessBuilder streams therefore need a distinct FD-backed mode in both input paths and output paths, with a decision on whether capture remains enabled.
- **Files and imports:** `qfli_py_file_begin` sets the project root; `native/src/qfli_py_file.c:73-118,267-286` confines the custom `open()` implementation to canonical paths within that root. Import paths are entry directory, project root, `lib`, and `.qfli/python/bundled/v1` (`native/src/qfli_py_bridge.c:193-239`). The app prepares bundled modules into the project (`lib/python_packages.dart:106,121-139`; invoked from `lib/python_runner.dart:331`). However, Android enables MicroPython's POSIX file reader (`native/port/mpconfigport.h:88-94`), whose import loader calls OS `open()` directly (`native/micropython_embed/py/reader.c:137-145`). Do not assume the custom `open()` containment also sandboxes imported modules.
- **Cancellation and shell scope:** the runtime already has atomic cancellation tokens (`native/src/qfli_py_bridge.h:51-55`, `native/src/qfli_py_platform.c:396-404`) and checks them through VM hooks (`native/port/mpconfigport.h:66-68`). They are currently passed by in-process JNI/NAPI callers, not by a parent process. The standalone boundary needs a decision between host process termination alone and graceful native cancellation before forced termination. The port disables REPL and the Python `os` module (`native/micropython_embed/port/mpconfigport.h:94,130`); current code does not establish shell command or child-process capabilities.

## OHOS integration points

- `ohos/entry/src/main/ets/entryability/EntryAbility.ets:15,41-48` registers the app's existing Python native MethodChannel.
- `ohos/entry/src/main/ets/plugins/QfliPyNative.ets:94,196,517-558,573-607` bridges `qfli_py/native` calls to the NAPI runtime and currently accepts run, syntax-check and compile operations.
- `native/src/qfli_py_napi.cpp:188-193` executes the same native bridge asynchronously; `:399-438` exposes cancellation-token lifecycle.
- The ability's observed `Want` call opens URLs (`EntryAbility.ets:86-92`). The inspected entry paths contain no cross-app Python request/response handler. The current app targets arm64 only (`ohos/entry/build-profile.json5:6-10`).

## Contract questions to settle after the freeze notice

1. Which command spelling, invocation forms, arguments, and advertised actions are supported? Is `.mpy` generation or execution in scope?
2. Is stdin a finite piped payload or an interactive stream? What output limits, backpressure, buffering and exit-status behavior apply?
3. What define the script's working directory and project root? Which module assets and import roots are available? Does filesystem access remain project-confined?
4. Is ProcessBuilder cancellation immediate, or should the CLI first request graceful VM cancellation before a forced kill? What happens during a blocking stdin read?
5. Which ABI artifacts and packaging/signing evidence are required for the toolchain APK?
6. For OHOS, what request/result behavior is needed beyond the existing in-app native channel, and how should missing-app handling work?

No implementation, CI dispatch, or runtime validation was performed for this research.
