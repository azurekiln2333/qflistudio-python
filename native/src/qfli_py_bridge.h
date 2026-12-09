/*
 * QFLIPyFlow的执行后端接口（内嵌 MicroPython）。
 *
 * 这是 Dart 解释器之外的**唯一**执行路径：把 MicroPython 整个编进 .so，进程内
 * 解释执行。之所以不像 C 版那样再留一个纯 Dart 的备选，是因为 Python 的语义
 * 面比 C 大太多——手写子集解释器在「能跑」和「结果对」之间有巨大鸿沟，而错误
 * 的中间地带（看起来跑通了、结果和真 Python 不一样）对教学是最坏的情况。
 *
 * 契约：给源码、标准输入与项目路径，同步跑完并拿回输出和退出码。
 * 所有输出缓冲由本模块 malloc，调用方用 qfli_py_result_free() 释放。
 */
#ifndef QFLI_PY_BRIDGE_H
#define QFLI_PY_BRIDGE_H

#include <stddef.h>

#if defined(_WIN32)
#define QFLI_PY_API __declspec(dllexport)
#elif defined(__GNUC__)
#define QFLI_PY_API __attribute__((visibility("default")))
#else
#define QFLI_PY_API
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    /*
     * 退出码。规则和 CPython 一致：
     *   0   正常跑完，或 sys.exit() / sys.exit(0) / sys.exit(None)
     *   n   sys.exit(n) 里的 n
     *   1   有未捕获异常，或 sys.exit("非整数原因")
     */
    int exit_code;
    /* 程序写到 stdout 的全部内容，NUL 结尾。永不为 NULL（可能是空串）。 */
    char *output;
    /*
     * 未捕获异常的 traceback，NUL 结尾。没有错误时为 NULL。
     *
     * 注意语法错误（SyntaxError）也走这里——它在 MicroPython 里同样是异常，
     * 在编译阶段抛出，被同一层 nlr 接住。所以 Dart 侧不需要为「编译失败」
     * 单独开一条路径。
     */
    char *error;
    /* 输出超过内部上限而被截断时为 1（stdout 或 stderr 任一条）。 */
    int truncated;
} QfliPyRunResult;

typedef struct qfli_py_cancel QfliPyCancel;
/* The caller owns a token until its queued/executing worker has completed. */
QFLI_PY_API QfliPyCancel *qfli_py_cancel_create(void);
QFLI_PY_API void qfli_py_cancel_request(QfliPyCancel *token);
QFLI_PY_API void qfli_py_cancel_free(QfliPyCancel *token);
int qfli_py_cancel_requested(QfliPyCancel *token);
void qfli_py_check_cancel(void);

/*
 * 同步运行一次。
 *
 * source     : Python 源码。UTF-8，NUL 结尾。整个脚本作为一个模块执行。
 * stdin_text : 程序的全部标准输入（input() / sys.stdin 的数据源）。
 *              传 NULL 表示空输入，此时 input() 抛 EOFError。
 * heap_kb    : MicroPython GC 堆的大小（KB）。传 0 用默认值（8MB）。
 *              申请不到时会自动逐级减半，直到 1MB。
 * project_dir: 项目根目录，用于导入同项目的 .py 文件。
 * entry_file : 入口文件的完整路径，用于 traceback、sys.argv 和入口目录。
 * compile_only: 非零时只编译源码，不执行字节码。
 *
 * 返回值的 output 一定非 NULL；error 可能为 NULL。
 */
QFLI_PY_API QfliPyRunResult qfli_py_run(const char *source, const char *stdin_text, int heap_kb,
                            const char *project_dir, const char *entry_file,
                            int compile_only);

/* FFI callers supply the result storage to avoid platform struct-return conventions. */
QFLI_PY_API void qfli_py_run_into(QfliPyRunResult *result,
    const char *source, const char *stdin_text, int heap_kb,
    const char *project_dir, const char *entry_file, int compile_only);

/* Optional .mpy output for compilation, or .mpy input for execution. */
QFLI_PY_API QfliPyRunResult qfli_py_execute(const char *source,
    const char *stdin_text, int heap_kb, const char *project_dir,
    const char *entry_file, int compile_only, QfliPyCancel *token,
    const char *artifact_output, const char *bytecode_file);
QFLI_PY_API void qfli_py_execute_into(QfliPyRunResult *result,
    const char *source, const char *stdin_text, int heap_kb,
    const char *project_dir, const char *entry_file, int compile_only,
    QfliPyCancel *token, const char *artifact_output, const char *bytecode_file);

enum {
    QFLI_PY_OUTPUT_STDOUT = 1,
    QFLI_PY_OUTPUT_STDERR = 2,
};

/* Synchronous borrowed bytes, before any legacy NUL-terminated capture.
 * The callback must not re-enter the VM, throw, or longjmp. It may request
 * cancellation through qfli_py_cancel_request(). */
typedef void (*QfliPyOutputCallback)(int sink, const unsigned char *bytes,
    size_t length, void *opaque);

/* Additive execution ABI. All pointers, the token and both FDs are borrowed
 * until qfli_py_execute_options() returns. Initialize both FDs to -1.
 * source/stdin sizes are bytes; neither buffer needs a trailing NUL.
 * Source may contain raw NUL: the call is rejected before the VM starts with the
 * diagnostic "Source contains NUL.", so a zero byte is never a terminator or a
 * blank separator. Source may be NULL only with zero source_size and a bytecode
 * path or borrowed FD. Select exactly one source: a non-NULL source (including
 * empty source), a nonempty bytecode_file, or bytecode_fd >= 0. Ambiguous inputs
 * are rejected. argv contains program arguments only, appended after entry_file
 * as argv[0]. Each argv entry is a borrowed NUL-terminated UTF-8 string that the
 * caller validates and copies into sys.argv before the VM starts.
 * A nonempty leased_module_root replaces the project-local bundled root,
 * following entry/project/lib without changing the project file-access root.
 * A compile-only artifact uses the caller's current FD offset and hard byte
 * limit (zero permits no bytes); the runtime never seeks, truncates or closes
 * the FD. The caller validates/creates the regular output file and discards
 * any partial output on failure.
 * With a callback, VM output is callback-only: successful setup returns empty
 * output/NULL error even for a Python exception. Pre-VM errors and pre-start
 * cancellation still return their diagnostic in QfliPyRunResult.error.
 * The caller owns stream decoding, output budgets, framing and exit mapping. */
typedef struct {
    const char *source;
    size_t source_size;
    const unsigned char *stdin_data;
    size_t stdin_size;
    int heap_kb;
    const char *project_dir;
    const char *entry_file;
    int compile_only;
    QfliPyCancel *cancel_token;
    const char *bytecode_file;
    size_t argv_count;
    const char *const *argv;
    const char *leased_module_root;
    int artifact_fd;
    size_t artifact_byte_limit;
    QfliPyOutputCallback output_callback;
    void *output_opaque;
    /* -1 uses bytecode_file/source. Otherwise read the already-open regular
     * .mpy at its current offset without reopening, seeking, or closing it. */
    int bytecode_fd;
} QfliPyExecutionOptions;

QFLI_PY_API QfliPyRunResult qfli_py_execute_options(
    const QfliPyExecutionOptions *options);

/* 释放 qfli_py_run 返回的两个缓冲区。可以安全地对 NULL 调用。 */
QFLI_PY_API void qfli_py_result_free(QfliPyRunResult *result);

/*
 * 内嵌的 MicroPython 版本，形如 "1.24.1 (ecfdd5d)"。
 *
 * 返回的是**静态字符串**，调用方不要 free，也不要写。
 *
 * 存在的意义是自证：这个后端到底是上游 MicroPython 编出来的，还是自己拼的
 * 一个「看起来像 Python」的东西，用这个函数就能直接看出来。版本号和 git
 * hash 都是编译期从 py/mpconfig.h 和 genhdr/mpversion.h 里取的真值，
 * 不是我们手写的常量。
 */
QFLI_PY_API const char *qfli_py_version(void);

#ifdef __cplusplus
}
#endif

/* Optional additive native debugger ABI, independent of legacy execution. */
#include "qfli_py_debug.h"

#endif /* QFLI_PY_BRIDGE_H */
