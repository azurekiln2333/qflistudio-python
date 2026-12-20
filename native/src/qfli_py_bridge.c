/*
 * QFLIStudio+ Python 版的执行后端（内嵌 MicroPython）。
 *
 * 契约和 C 版对齐：给一段源码 + 一段标准输入，同步跑完，拿回输出、错误和退出码。
 * 所有输出缓冲由本模块 malloc，调用方用 qfli_py_result_free() 释放。
 *
 * 为什么不直接用上游 ports/embed 的 mp_embed_init/mp_embed_exec_str：
 *
 *   1. mp_embed_exec_str 把未捕获异常一律交给 mp_obj_print_exception，包括
 *      SystemExit。于是 `sys.exit(3)` 会打出一段 "SystemExit: 3" 的 traceback
 *      并以 0 退出，而我们要的是「退出码 3、不算错误、不打 traceback」。
 *   2. 它把初始化和执行封装在一起，无法分别处理退出码、输出捕获和运行隔离。
 *
 * 这里复用上游编译器和 VM，只实现宿主调用与生命周期管理。
 */
#include "qfli_py_bridge.h"

#include "qfli_py_hal.h"
#include "qfli_py_file.h"
#include "qfli_py_platform.h"

#include "py/builtin.h"
#include "py/compile.h"
#include "py/gc.h"
#include "py/lexer.h"
#include "py/mperrno.h"
#include "py/mphal.h"
#include "py/obj.h"
#include "py/parse.h"
#include "py/persistentcode.h"
#include "py/reader.h"
#include "py/runtime.h"
#include "py/stackctrl.h"
#include "shared/runtime/gchelper.h"

/*
 * 版本号。py/mpconfig.h 只给 MICROPY_VERSION_STRING，MICROPY_GIT_HASH 在生成头
 * genhdr/mpversion.h 里——上游 py/modsys.c 也是这么单独 include 的，这里照做。
 */
#include "genhdr/mpversion.h"

#include <errno.h>
#include <stdlib.h>
#include <string.h>

/*
 * GC 堆的默认大小。
 *
 * MicroPython 官方 embed 示例只给 8KB——那是给单片机的。手机上跑教学程序，
 * 随手一个 `[i*i for i in range(100000)]` 就要几 MB，8KB 会立刻 MemoryError。
 * 8MB 对现代手机毫无压力，同时又能让「无限往列表里塞」这种错误程序在
 * 可接受的延迟内撞上 MemoryError，而不是把设备内存吃光。
 */
#define QFLI_PY_DEFAULT_HEAP_KB (8 * 1024)

/* 申请不到默认大小时逐级退让，最低到这个值；再小就跑不动了。 */
#define QFLI_PY_MIN_HEAP_KB (1 * 1024)

/*
 * Python 层能用的栈预算（不是线程栈大小）。
 *
 * MicroPython 用它做两件事：一是把深递归变成 RecursionError 而不是段错误，
 * 二是保护编译器自身的 C 递归（深层嵌套表达式会在 py/parse.c 里递归下去）。
 *
 * 这个值要**明显小于**宿主线程的栈，否则保护还没触发就先撞破线程栈了。
 * NAPI 回调一般跑在平台线程上（OHOS 上默认 1MB 量级），192KB 留了足够余量，
 * 同时对教学程序的递归深度（几十层）绰绰有余。
 */
#define QFLI_PY_STACK_LIMIT_BYTES (192 * 1024)

/* ------------------------------------------------------------------ *
 * VM 生命周期
 * ------------------------------------------------------------------ */

static void *g_heap = NULL;
static size_t g_heap_size = 0;
static QfliPyCancel *g_active_cancel;

void qfli_py_check_cancel(void)
{
    if (qfli_py_cancel_requested(g_active_cancel))
        mp_raise_type(&mp_type_KeyboardInterrupt);
}

/*
 * 只分配一次堆。每次运行都重新 gc_init/mp_init：mp_init 会重新建立
 * __main__ 字典和已加载模块表，保证前一次的变量和 import 不会泄漏。
 *
 * 返回 0 成功，-1 表示连最小的堆都申请不到。
 */
static int ensure_heap(int heap_kb)
{
    size_t want;

    if (g_heap != NULL)
        return 0;

    want = (size_t)(heap_kb > 0 ? heap_kb : QFLI_PY_DEFAULT_HEAP_KB) * 1024;

    for (;;)
    {
        g_heap = malloc(want);
        if (g_heap != NULL)
            break;
        if (want <= (size_t)QFLI_PY_MIN_HEAP_KB * 1024)
            return -1;
        want /= 2;
    }

    g_heap_size = want;

    return 0;
}

/* ------------------------------------------------------------------ *
 * GC 与致命错误：这两个是 port 必须提供的钩子
 * ------------------------------------------------------------------ */

/*
 * py/gc.c 在需要回收时调这个。
 * 上游 embed 的同名实现，原样照抄——寄存器捕获走
 * shared/runtime/gchelper_generic.c 里的 aarch64 分支（x19-x29）。
 */
void gc_collect(void)
{
    gc_collect_start();
    gc_helper_collect_regs_and_stack();
    gc_collect_end();
}

/*
 * 异常逃出了**所有** nlr 保护时才会走到这里。
 *
 * 这个函数里不能返回（调用方已经假设它不返回），也没有哪个 setjmp 可以跳。
 * 上游 embed 是死循环，我们保持一致，但先往 stderr 写一句，好让「App 卡住」
 * 这件事至少有个可诊断的痕迹。
 *
 * 正常路径下到不了这里：本文件的 execute() 有一层 nlr，print_safely() 还有
 * 一层，两层叠起来覆盖了所有会抛异常的调用。
 */
void nlr_jump_fail(void *val)
{
    static const char message[] = "(fatal: exception escaped all handlers)\n";
    (void)val;
    mp_hal_stdout_tx_strn_cooked(message, sizeof(message) - 1);
    for (;;)
    {
    }
}

/* ------------------------------------------------------------------ *
 * 文件系统钩子
 * ------------------------------------------------------------------ */

/*
 * 交给上游 importer 判断包和模块；只负责把系统 stat 转成 MicroPython 状态。
 */
mp_import_stat_t mp_import_stat(const char *path)
{
    qfli_py_path_type_t type = qfli_py_path_type(path);
    if (type == QFLI_PY_PATH_DIRECTORY) return MP_IMPORT_STAT_DIR;
    if (type == QFLI_PY_PATH_FILE) return MP_IMPORT_STAT_FILE;
    return MP_IMPORT_STAT_NO_EXIST;
}

/* ------------------------------------------------------------------ *
 * 执行
 * ------------------------------------------------------------------ */

static void normalize_import_directory(const char *path,
    char normalized[QFLI_PY_PATH_MAX])
{
    size_t length = strlen(path);
    if (length >= QFLI_PY_PATH_MAX)
        mp_raise_OSError(ENAMETOOLONG);

    if (qfli_py_realpath(path, normalized, QFLI_PY_PATH_MAX) == NULL)
    {
        if (errno == ENAMETOOLONG || errno == ENOMEM)
            mp_raise_OSError(errno);
        /* Optional package directories need not exist on a fresh project. */
        memcpy(normalized, path, length + 1);
    }
}

static void append_import_directory(const char *path)
{
    char normalized[QFLI_PY_PATH_MAX];
    normalize_import_directory(path, normalized);
    mp_obj_list_append(mp_sys_path,
        mp_obj_new_str(normalized, strlen(normalized)));
}

static void configure_import_paths(const char *project_dir, const char *entry_file,
    const QfliPyExecutionOptions *options)
{
    char directory[QFLI_PY_PATH_MAX];

    mp_sys_path = mp_obj_new_list(0, NULL);
    if (entry_file != NULL && entry_file[0] != '\0')
    {
        size_t entry_length = strlen(entry_file);
        if (entry_length >= sizeof(directory))
            mp_raise_OSError(ENAMETOOLONG);
        const char *slash = qfli_py_path_last_separator(entry_file);
        if (slash != NULL)
        {
            /* Retain the separator so / and C:/ remain valid parent roots. */
            size_t length = (size_t)(slash - entry_file) + 1;
            memcpy(directory, entry_file, length);
            directory[length] = '\0';
            append_import_directory(directory);
        }
        mp_obj_list_append(mp_sys_argv,
            mp_obj_new_str(entry_file, entry_length));
        mp_obj_dict_store(MP_OBJ_FROM_PTR(mp_globals_get()),
            MP_OBJ_NEW_QSTR(MP_QSTR___file__),
            mp_obj_new_str(entry_file, entry_length));
    }

    if (options != NULL)
    {
        for (size_t i = 0; i < options->argv_count; ++i)
            mp_obj_list_append(mp_sys_argv,
                mp_obj_new_str(options->argv[i], strlen(options->argv[i])));
    }

    bool leased_modules = options != NULL && options->leased_module_root != NULL
        && options->leased_module_root[0] != '\0';
    if (project_dir != NULL && project_dir[0] != '\0')
    {
        char path[QFLI_PY_PATH_MAX];
        const char *suffixes[] = {"lib", ".qfli/python/bundled/v1"};
        normalize_import_directory(project_dir, directory);
        size_t root_length = strlen(directory);
        size_t separator_length =
            qfli_py_path_last_separator(directory) == directory + root_length - 1 ? 0 : 1;
        mp_obj_list_append(mp_sys_path,
            mp_obj_new_str(directory, root_length));
        /* User sources and project packages take precedence over bundled code. */
        size_t suffix_count = leased_modules ? 1 : sizeof(suffixes) / sizeof(suffixes[0]);
        for (size_t i = 0; i < suffix_count; ++i)
        {
            size_t suffix_length = strlen(suffixes[i]);
            size_t length = root_length + separator_length + suffix_length;
            if (length >= sizeof(path))
                mp_raise_OSError(ENAMETOOLONG);
            memcpy(path, directory, root_length);
            if (separator_length != 0) path[root_length] = '/';
            memcpy(path + root_length + separator_length, suffixes[i], suffix_length + 1);
            append_import_directory(path);
        }
    }
    if (leased_modules)
        append_import_directory(options->leased_module_root);
}

/*
 * 把东西打到**当前 sink**（调用方负责切到 stderr），并保证「打印过程中又抛
 * 异常」不会逃逸出去。
 *
 * 这层保护不是多余的：如果异常对象的 __str__ 自己抛异常，而我们在异常处理
 * 里裸调打印，二次异常就会一路撞到 nlr_jump_fail——那是个死循环，App 直接
 * 卡死。用户看到的会是「点运行之后没反应」，非常难查。
 */
static void print_safely(mp_obj_t obj, int as_exception)
{
    nlr_buf_t nlr;

    if (nlr_push(&nlr) == 0)
    {
        if (as_exception)
        {
            mp_obj_print_exception(&mp_plat_print, obj);
        }
        else
        {
            /* sys.exit("原因") 这种：按 CPython 的行为当普通文本打出来。 */
            mp_obj_print_helper(&mp_plat_print, obj, PRINT_STR);
            mp_hal_stdout_tx_strn_cooked("\n", 1);
        }
        nlr_pop();
        return;
    }

    {
        static const char fallback[] = "(exception printing failed)\n";
        mp_hal_stdout_tx_strn_cooked(fallback, sizeof(fallback) - 1);
    }
}

/*
 * 编译并执行一段源码。返回 0 表示「跑完了，无论正常还是抛异常」，
 * *exit_code 带回退出码。返回非 0 表示环境级失败（目前只有 OOM）。
 */
static int execute(const char *source, const char *project_dir,
                   const char *entry_file, int compile_only, int *exit_code,
                   const char *artifact_output, const char *bytecode_file,
                   QfliPyDebugSession *debug_session,
                   const QfliPyExecutionOptions *options)
{
    nlr_buf_t nlr;

    if (nlr_push(&nlr) == 0)
    {
        mp_lexer_t *lex;
        qstr source_name;
        mp_parse_tree_t parse_tree;
        mp_obj_t module_fun;

        qfli_py_check_cancel();

        configure_import_paths(project_dir, entry_file, options);

        /*
         * qstr 可在运行时驻留字符串；用实际入口路径让 traceback 指向文件。
         */
        source_name = (entry_file == NULL || entry_file[0] == '\0')
            ? MP_QSTR__lt_stdin_gt_ : qstr_from_str(entry_file);
        mp_compiled_module_t module;
        module.context = m_new_obj(mp_module_context_t);
        module.context->module.globals = mp_globals_get();
        if (options != NULL && options->bytecode_fd >= 0)
        {
            int regular = qfli_py_fd_is_regular(options->bytecode_fd);
            if (regular < 0) mp_raise_OSError(errno);
            if (!regular) mp_raise_OSError(MP_EINVAL);
            mp_reader_t reader;
            mp_reader_new_file_from_fd(&reader, options->bytecode_fd, false);
            mp_raw_code_load(&reader, &module);
        }
        else if (bytecode_file != NULL && bytecode_file[0] != '\0')
        {
            char resolved[QFLI_PY_PATH_MAX];
            qfli_py_file_resolve(bytecode_file, 0, resolved);
            mp_raw_code_load_file(qstr_from_str(resolved), &module);
        }
        else
        {
            size_t source_size = options == NULL ? strlen(source) : options->source_size;
            lex = mp_lexer_new_from_str_len(source_name, source, source_size, 0);
            parse_tree = mp_parse(lex, MP_PARSE_FILE_INPUT);
            mp_compile_to_raw_code(&parse_tree, source_name, false, &module);
        }
        qfli_py_check_cancel();
        if (compile_only)
        {
            if (options != NULL && options->artifact_fd >= 0)
                qfli_py_file_save_bytecode_fd(&module, options->artifact_fd,
                    options->artifact_byte_limit);
            else if (artifact_output != NULL && artifact_output[0] != '\0')
                qfli_py_file_save_bytecode(&module, artifact_output);
        }
        module_fun = mp_make_function_from_proto_fun(module.rc, module.context, NULL);
        if (!compile_only)
            mp_call_function_0(module_fun);

        nlr_pop();
        *exit_code = 0;
        return 0;
    }

    {
        mp_obj_t exc = (mp_obj_t)nlr.ret_val;
        int cancelled = qfli_py_cancel_requested(g_active_cancel);
        /* User exception formatting can call Python. It is diagnostic cleanup,
         * not another debuggable execution after the program has unwound. */
        qfli_py_debug_vm_end(debug_session);
        /* Exception printing must not trigger another cancellation exception. */
        g_active_cancel = NULL;
        if (cancelled)
        {
            qfli_py_hal_set_sink(QFLI_PY_SINK_STDERR);
            mp_hal_stdout_tx_strn_cooked("KeyboardInterrupt\n", 18);
            qfli_py_hal_set_sink(QFLI_PY_SINK_STDOUT);
            *exit_code = 130;
            return 0;
        }

        /*
         * sys.exit() 走的是 SystemExit 异常，这在 CPython 和 MicroPython 里
         * 都一样（py/objexcept.c 里 MP_DEFINE_EXCEPTION(SystemExit, ...)）。
         * 它代表「程序主动结束」，不是错误——不打 traceback。
         */
        if (mp_obj_is_exception_instance(exc) &&
            mp_obj_get_type(exc) == &mp_type_SystemExit)
        {
            mp_obj_t value = mp_obj_exception_get_value(exc);

            if (value == mp_const_none)
            {
                *exit_code = 0;
            }
            else if (mp_obj_is_int(value))
            {
                /* The original exception guard has unwound; conversion may overflow. */
                nlr_buf_t conversion_nlr;
                if (nlr_push(&conversion_nlr) == 0)
                {
                    *exit_code = mp_obj_get_int(value);
                    nlr_pop();
                }
                else
                {
                    qfli_py_hal_set_sink(QFLI_PY_SINK_STDERR);
                    print_safely((mp_obj_t)conversion_nlr.ret_val, 1);
                    qfli_py_hal_set_sink(QFLI_PY_SINK_STDOUT);
                    *exit_code = 1;
                }
            }
            else
            {
                /* sys.exit("原因")：CPython 会把它打到 stderr 并以 1 退出。 */
                qfli_py_hal_set_sink(QFLI_PY_SINK_STDERR);
                print_safely(value, 0);
                qfli_py_hal_set_sink(QFLI_PY_SINK_STDOUT);
                *exit_code = 1;
            }
            return 0;
        }

        /* 普通未捕获异常：traceback 归到 stderr，退出码 1。 */
        qfli_py_hal_set_sink(QFLI_PY_SINK_STDERR);
        print_safely(exc, 1);
        qfli_py_hal_set_sink(QFLI_PY_SINK_STDOUT);
        *exit_code = 1;
        return 0;
    }
}

/* ------------------------------------------------------------------ *
 * 对外接口
 * ------------------------------------------------------------------ */

static char *duplicate_string(const char *text)
{
    size_t length;
    char *copy;

    if (text == NULL)
        return NULL;

    length = strlen(text);
    copy = (char *)malloc(length + 1);
    if (copy == NULL)
        return NULL;
    memcpy(copy, text, length + 1);
    return copy;
}

static QfliPyRunResult make_result(int exit_code, const char *output, const char *error)
{
    QfliPyRunResult result;

    result.exit_code = exit_code;
    result.truncated = 0;
    result.output = duplicate_string(output == NULL ? "" : output);
    /* error 为 NULL 表示「没有错误」，Dart 侧据此不显示错误区域。 */
    result.error = (error == NULL || error[0] == '\0') ? NULL : duplicate_string(error);
    return result;
}

QfliPyRunResult qfli_py_run(const char *source, const char *stdin_text, int heap_kb,
                            const char *project_dir, const char *entry_file,
                            int compile_only)
{
    return qfli_py_execute(source, stdin_text, heap_kb, project_dir, entry_file,
        compile_only, NULL, NULL, NULL);
}

static QfliPyRunResult execute_with_debug(const char *source, const char *stdin_text, int heap_kb,
    const char *project_dir, const char *entry_file, int compile_only,
    QfliPyCancel *token, const char *artifact_output, const char *bytecode_file,
    QfliPyDebugSession *debug_session, const QfliPyExecutionOptions *options)
{
    QfliPyRunResult result;
    int exit_code = 0;

    if (source == NULL && options == NULL)
    {
        result = make_result(1, "", "没有可运行的源码。");
        return result;
    }

    /*
     * 串行化。MicroPython 的 embed 用法是单线程的：它有全局 VM 状态，
     * 两个线程同时跑会互相踩。NAPI 侧可能从不同线程进来（平台线程 /
     * worker），所以这里必须锁。
     */
    qfli_py_runtime_lock();
    if (qfli_py_cancel_requested(token))
    {
        qfli_py_runtime_unlock();
        return make_result(130, "", "KeyboardInterrupt\n");
    }

    /*
     * 设 GC 扫栈的「顶」。
     *
     * 栈向下长：比这一帧更深的（地址更低的）才是解释器自己的帧。GC 会从
     * 它自己的 &regs 一路扫到 stack_top，所以 stack_top 必须是当前这一帧的
     * 地址，才能既覆盖解释器的帧、又覆盖本函数自己的局部变量。
     *
     * 每次运行都重设，是为了不依赖「第一次是从哪一层调进来的」。如果只在
     * 初始化时设一次、而那次恰好发生在更深的帧里，之后从更浅的帧运行时
     * stack_top 就比 &regs 还低，gc_helper_collect_regs_and_stack 里那句
     * 减法会下溢成一个天文数字，直接崩。
     *
     * 取地址这个动作本身就能保证变量落在栈上——编译器没法把一个「地址被
     * 别人拿走」的局部变量塞进寄存器。
     */
    {
        int stack_anchor = 0;
        mp_stack_set_top((void *)&stack_anchor);
    }

    if (ensure_heap(heap_kb) != 0)
    {
        qfli_py_runtime_unlock();
        result = make_result(1, "", "内存不足：申请 MicroPython 的 GC 堆失败。");
        return result;
    }

    gc_init(g_heap, (uint8_t *)g_heap + g_heap_size);
    mp_init();

    /* 必须在 mp_init() 之后设：它写的是 VM 状态里的字段。 */
    mp_stack_set_limit(QFLI_PY_STACK_LIMIT_BYTES);

    if (options == NULL)
        qfli_py_hal_reset(stdin_text);
    else
        qfli_py_hal_reset_bytes(options->stdin_data, options->stdin_size,
            options->output_callback, options->output_opaque);
    qfli_py_file_begin(project_dir);
    g_active_cancel = token;
    qfli_py_debug_vm_begin(debug_session);

    if (execute(source, project_dir, entry_file, compile_only, &exit_code,
        artifact_output, bytecode_file, debug_session, options) != 0)
    {
        result = make_result(1, qfli_py_hal_stdout(), qfli_py_hal_stderr());
        g_active_cancel = NULL;
        qfli_py_debug_vm_end(debug_session);
        qfli_py_file_end();
        mp_deinit();
        qfli_py_hal_finish();
        qfli_py_runtime_unlock();
        return result;
    }

    result = make_result(exit_code, qfli_py_hal_stdout(), qfli_py_hal_stderr());
    result.truncated = qfli_py_hal_truncated();
    g_active_cancel = NULL;
    qfli_py_debug_vm_end(debug_session);

    qfli_py_file_end();
    mp_deinit();
    qfli_py_hal_finish();
    qfli_py_runtime_unlock();
    return result;
}

QfliPyRunResult qfli_py_execute(const char *source, const char *stdin_text, int heap_kb,
    const char *project_dir, const char *entry_file, int compile_only,
    QfliPyCancel *token, const char *artifact_output, const char *bytecode_file)
{
    return execute_with_debug(source, stdin_text, heap_kb, project_dir, entry_file,
        compile_only, token, artifact_output, bytecode_file, NULL, NULL);
}

QfliPyRunResult qfli_py_execute_debug_internal(const char *source,
    const char *stdin_text, int heap_kb, const char *project_dir,
    const char *entry_file, QfliPyCancel *token, QfliPyDebugSession *session)
{
    return execute_with_debug(source, stdin_text, heap_kb, project_dir, entry_file,
        0, token, NULL, NULL, session, NULL);
}

static int source_contains_nul(const unsigned char *bytes, size_t length)
{
    return bytes != NULL && length != 0 && memchr(bytes, 0, length) != NULL;
}

QfliPyRunResult qfli_py_execute_options(const QfliPyExecutionOptions *options)
{
    if (options == NULL)
        return make_result(1, "", "Missing execution options.");
    bool has_bytecode_path = options->bytecode_file != NULL
        && options->bytecode_file[0] != '\0';
    bool has_bytecode = options->bytecode_fd >= 0 || has_bytecode_path;
    if ((options->source == NULL && (options->source_size != 0 || !has_bytecode))
        || (options->source != NULL && has_bytecode)
        || (options->bytecode_fd >= 0 && has_bytecode_path)
        || (options->stdin_data == NULL && options->stdin_size != 0)
        || (options->argv_count != 0 && options->argv == NULL)
        || options->artifact_fd < -1 || options->bytecode_fd < -1
        || (options->artifact_fd >= 0 && !options->compile_only)
        || options->heap_kb < 0)
        return make_result(1, "", "Invalid execution options.");
    /*
     * Reject source NUL before the VM. The lexer cannot classify byte 0x00 both
     * faithfully and safely: 0 terminates its operator table, so a direct byte
     * matches no operator while mapping it to 0xFF would rewrite NULs inside
     * string literals. source_size stays the only end marker, so NUL is never a
     * terminator and never a blank separator. CPython also rejects NUL source.
     * Stdin remains fully binary, and argv entries stay NUL-terminated C strings
     * whose UTF-8 and length budgets the caller validates.
     */
    if (source_contains_nul((const unsigned char *)options->source, options->source_size))
        return make_result(1, "", "Source contains NUL.");
    for (size_t i = 0; i < options->argv_count; ++i)
    {
        if (options->argv[i] == NULL)
            return make_result(1, "", "Invalid program argument.");
    }
    return execute_with_debug(options->source, NULL, options->heap_kb,
        options->project_dir, options->entry_file, options->compile_only,
        options->cancel_token, NULL, options->bytecode_file, NULL, options);
}

void qfli_py_result_free(QfliPyRunResult *result)
{
    if (result == NULL)
        return;
    free(result->output);
    free(result->error);
    result->output = NULL;
    result->error = NULL;
}

const char *qfli_py_version(void)
{
    /*
     * 字符串字面量拼接，编译期完成——没有分配，也不用管生命周期。
     *
     * 两个宏都是 MicroPython 自己的：
     *   MICROPY_VERSION_STRING  py/mpconfig.h   → "1.24.1"
     *   MICROPY_GIT_HASH        genhdr/mpversion.h → 上游 commit 短 hash
     */
    return MICROPY_VERSION_STRING " (" MICROPY_GIT_HASH ")";
}
