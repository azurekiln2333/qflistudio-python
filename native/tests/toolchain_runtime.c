#define _XOPEN_SOURCE 700
#include "qfli_py_bridge.h"

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

/* Hosted Linux real-VM regression. Link the same embedding/runtime objects as
 * smoke.c, replacing its main with this file. No JSON/CLI doubles are used. */
#define CAPTURE_BYTES (384 * 1024)
#define PATH_BYTES 4096
/* Longer than the lexer lookahead. The options entry must execute the whole
 * sized buffer, so this body ends well past the first 64 KiB. */
#define LONG_SOURCE_BYTES (96 * 1024)

static int total;
static int passed;
static char fixture[PATH_BYTES];
static char project[PATH_BYTES];
static char entry[PATH_BYTES];
static char modules[PATH_BYTES];
static char output_dir[PATH_BYTES];

typedef struct {
    unsigned char out[CAPTURE_BYTES];
    unsigned char err[CAPTURE_BYTES];
    size_t out_size;
    size_t err_size;
    size_t calls;
    int invalid;
    QfliPyCancel *cancel_after_output;
} Capture;

static Capture capture;
static unsigned char long_source[LONG_SOURCE_BYTES + 64];

static void check(int condition, const char *name)
{
    ++total;
    if (condition)
        ++passed;
    else
        fprintf(stderr, "FAIL %s\n", name);
}

static void require(int condition, const char *operation)
{
    if (!condition)
    {
        perror(operation);
        exit(1);
    }
}

static void path_join(char *result, const char *root, const char *relative)
{
    int length = snprintf(result, PATH_BYTES, "%s/%s", root, relative);
    require(length >= 0 && length < PATH_BYTES, "fixture path length");
}

static void make_directory(const char *root, const char *relative)
{
    char path[PATH_BYTES];
    path_join(path, root, relative);
    require(mkdir(path, 0700) == 0, path);
}

static void write_file(const char *root, const char *relative,
    const void *data, size_t size)
{
    char path[PATH_BYTES];
    path_join(path, root, relative);
    int fd = open(path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
    require(fd >= 0, path);
    const unsigned char *bytes = data;
    while (size != 0)
    {
        ssize_t count = write(fd, bytes, size);
        if (count < 0 && errno == EINTR) continue;
        require(count > 0, "write fixture");
        bytes += count;
        size -= (size_t)count;
    }
    require(close(fd) == 0, "close fixture");
}

static void remove_file(const char *root, const char *relative)
{
    char path[PATH_BYTES];
    path_join(path, root, relative);
    require(unlink(path) == 0, path);
}

static int exists(const char *root, const char *relative)
{
    char path[PATH_BYTES];
    path_join(path, root, relative);
    return access(path, F_OK) == 0;
}

static int fd_count(void)
{
    DIR *directory = opendir("/proc/self/fd");
    require(directory != NULL, "opendir /proc/self/fd");
    int count = 0;
    while (readdir(directory) != NULL) ++count;
    require(closedir(directory) == 0, "closedir");
    return count;
}

static void collect(int sink, const unsigned char *bytes, size_t length,
    void *opaque)
{
    Capture *target = opaque;
    unsigned char *buffer;
    size_t *used;
    ++target->calls;
    if (sink == QFLI_PY_OUTPUT_STDOUT)
    {
        buffer = target->out;
        used = &target->out_size;
    }
    else if (sink == QFLI_PY_OUTPUT_STDERR)
    {
        buffer = target->err;
        used = &target->err_size;
    }
    else
    {
        target->invalid = 1;
        return;
    }
    if (length > CAPTURE_BYTES - *used)
    {
        target->invalid = 1;
        return;
    }
    memcpy(buffer + *used, bytes, length);
    *used += length;
    if (sink == QFLI_PY_OUTPUT_STDOUT && target->cancel_after_output != NULL)
        qfli_py_cancel_request(target->cancel_after_output);
}

static QfliPyExecutionOptions options_for(const char *source)
{
    QfliPyExecutionOptions options = {0};
    options.source = source;
    options.source_size = source == NULL ? 0 : strlen(source);
    options.project_dir = project;
    options.entry_file = entry;
    options.artifact_fd = -1;
    options.bytecode_fd = -1;
    options.output_callback = collect;
    options.output_opaque = &capture;
    return options;
}

static QfliPyRunResult run(QfliPyExecutionOptions *options)
{
    memset(&capture, 0, sizeof(capture));
    return qfli_py_execute_options(options);
}

static int bytes_equal(const unsigned char *actual, size_t size,
    const void *expected, size_t expected_size)
{
    return size == expected_size && memcmp(actual, expected, size) == 0;
}

static int contains(const unsigned char *bytes, size_t length, const char *text)
{
    size_t text_size = strlen(text);
    if (text_size > length) return 0;
    for (size_t i = 0; i <= length - text_size; ++i)
        if (memcmp(bytes + i, text, text_size) == 0) return 1;
    return 0;
}

static void check_callback_result(QfliPyRunResult *result, int exit_code,
    const char *name)
{
    int valid = result->exit_code == exit_code && result->output != NULL
        && result->output[0] == '\0' && result->error == NULL
        && !result->truncated && !capture.invalid;
    check(valid, name);
    if (!valid)
        fprintf(stderr, "  exit=%d output=%s error=%s callback-invalid=%d\n",
            result->exit_code, result->output == NULL ? "<null>" : result->output,
            result->error == NULL ? "<null>" : result->error, capture.invalid);
    qfli_py_result_free(result);
}

static void test_bytes(void)
{
    QfliPyExecutionOptions options = options_for(
        "import sys\n"
        "sys.stdout.buffer.write(sys.stdin.buffer.read())\n"
        "sys.stderr.buffer.write(bytes([69, 0, 255, 10]))\n");
    const unsigned char input[] = {65, 0, 255, 0xc3, 0xa9, 13, 10, 90};
    const unsigned char expected_error[] = {69, 0, 255, 10};
    options.stdin_data = input;
    options.stdin_size = sizeof(input);
    QfliPyRunResult result = run(&options);
    check_callback_result(&result, 0, "raw NUL stdin/output execution");
    check(bytes_equal(capture.out, capture.out_size, input, sizeof(input)),
        "stdout preserves NUL, invalid UTF-8, CRLF and following bytes");
    check(bytes_equal(capture.err, capture.err_size,
        expected_error, sizeof(expected_error)), "stderr preserves raw bytes");

    options = options_for(
        "import sys\n"
        "sys.stdout.buffer.write(sys.stdin.buffer.read(2))\n"
        "print(input())\n"
        "sys.stdout.buffer.write(sys.stdin.buffer.read())\n");
    const unsigned char mixed_input[] = {65, 0, 66, 10, 67, 0, 68};
    const unsigned char mixed_output[] = {65, 0, 66, 10, 67, 0, 68};
    options.stdin_data = mixed_input;
    options.stdin_size = sizeof(mixed_input);
    result = run(&options);
    check_callback_result(&result, 0, "input and binary stdin share explicit cursor");
    check(bytes_equal(capture.out, capture.out_size,
        mixed_output, sizeof(mixed_output)), "shared cursor continues after NUL");

    options = options_for("input()\n");
    result = run(&options);
    check_callback_result(&result, 1, "empty raw stdin is immediate EOF");
    check(contains(capture.err, capture.err_size, "EOFError"), "EOF diagnostic callback");

    options = options_for("import sys\nprint(repr(sys.stdin.buffer.read()))\n");
    result = run(&options);
    check_callback_result(&result, 0, "empty binary stdin run");
    check(bytes_equal(capture.out, capture.out_size, "b''\n", 4), "binary stdin EOF bytes");

    /* The bad suffix must not be parsed, even though the buffer is longer.
     * The selected source itself has no terminating NUL at source_size. */
    const char source[] = "print('sized')\ninvalid syntax (:";
    options = options_for(source);
    options.source_size = sizeof("print('sized')\n") - 1;
    result = run(&options);
    check_callback_result(&result, 0, "source uses explicit byte size");
    check(bytes_equal(capture.out, capture.out_size, "sized\n", 6), "unselected source suffix ignored");

    options = options_for("");
    result = run(&options);
    check_callback_result(&result, 0, "nonnull empty source is a valid program");
    check(capture.calls == 0, "empty source emits no output");

    options = options_for("import sys\nsys.stdout.buffer.write(b'x' * 300000)\n");
    result = run(&options);
    check_callback_result(&result, 0, "callback bypasses legacy output capacity");
    int all_x = capture.out_size == 300000;
    for (size_t i = 0; i < capture.out_size && all_x; ++i)
        all_x = capture.out[i] == 'x';
    check(all_x, "callback sees bytes beyond 256 KiB without legacy truncation");
}

static void test_sized_source_and_nul(void)
{
    /* Build one program whose body is far longer than the lexer lookahead and
     * whose last statement leaves a marker. Only the requested length may end
     * the source, so a truncated read would lose the marker and the tail. */
    const char head[] = "total = 0\n";
    const char body[] = "total += 1\n";
    const char tail[] = "print('tail', total)\nopen('tail.marker', 'w').write('ran')\n";
    size_t used = sizeof(head) - 1;
    memcpy(long_source, head, used);
    while (used + sizeof(body) - 1 + sizeof(tail) - 1 < LONG_SOURCE_BYTES)
    {
        memcpy(long_source + used, body, sizeof(body) - 1);
        used += sizeof(body) - 1;
    }
    size_t statements = (used - (sizeof(head) - 1)) / (sizeof(body) - 1);
    memcpy(long_source + used, tail, sizeof(tail) - 1);
    used += sizeof(tail) - 1;
    /* options_for() sizes by strlen first; keep a sentinel so that read stays
     * inside the fixture array. The explicit size below is what the call uses. */
    long_source[used] = '\0';

    QfliPyExecutionOptions options = options_for((const char *)long_source);
    options.source_size = used;
    QfliPyRunResult result = run(&options);
    check_callback_result(&result, 0, "sized source executes past the lexer lookahead");
    char expected[64];
    int length = snprintf(expected, sizeof(expected), "tail %u\n", (unsigned)statements);
    require(length > 0 && (size_t)length < sizeof(expected), "tail expectation");
    check(bytes_equal(capture.out, capture.out_size, expected, (size_t)length),
        "final statement of a long sized source runs");
    check(exists(project, "tail.marker"), "long sized source reaches its side effect");
    remove_file(project, "tail.marker");

    /* Documented rejection surfaces. Each must stop before the VM: no callback,
     * no legacy capture and no entry side effect. */
    static const char nul_source[] = "print('must not run')\n";
    options = options_for(nul_source);
    const char source_with_nul[] = {'p', 'r', 'i', 'n', 't', '(', 0, '1', ')'};
    options.source = source_with_nul;
    options.source_size = sizeof(source_with_nul);
    result = run(&options);
    check(result.exit_code == 1 && result.error != NULL
        && strcmp(result.error, "Source contains NUL.") == 0
        && result.output != NULL && result.output[0] == '\0' && capture.calls == 0,
        "embedded NUL source is rejected with a fixed diagnostic");
    qfli_py_result_free(&result);

    options = options_for(nul_source);
    options.compile_only = 1;
    options.source = source_with_nul;
    options.source_size = sizeof(source_with_nul);
    result = run(&options);
    check(result.exit_code == 1 && result.error != NULL
        && strcmp(result.error, "Source contains NUL.") == 0 && capture.calls == 0,
        "NUL source is rejected before compilation too");
    qfli_py_result_free(&result);

    /* NUL after a complete first statement must not truncate to a runnable
     * prefix: no output and no marker file are produced. */
    static const char nul_late[] = "open('nul.marker', 'w')\n\0print('after')\n";
    options = options_for(nul_late);
    options.source_size = sizeof(nul_late) - 1;
    result = run(&options);
    check(result.exit_code == 1 && result.error != NULL
        && strcmp(result.error, "Source contains NUL.") == 0
        && capture.calls == 0 && !exists(project, "nul.marker"),
        "NUL after a complete first statement never runs the prefix");
    qfli_py_result_free(&result);

    /* Size zero is not "contains NUL": an empty sized source stays a valid,
     * silently successful program even when its pointer is not NUL terminated. */
    const char empty_nonnull[1] = {'x'};
    options = options_for("");
    options.source = empty_nonnull;
    options.source_size = 0;
    result = run(&options);
    check_callback_result(&result, 0, "zero-length source with non-NUL pointer is valid");
    check(capture.calls == 0, "zero-length source emits nothing");

    /* NUL inside a string literal is also rejected instead of being rewritten. */
    static const char literal_nul[] = "print('a\0b')\n";
    options = options_for(literal_nul);
    options.source_size = sizeof(literal_nul) - 1;
    result = run(&options);
    check(result.exit_code == 1 && result.error != NULL
        && strcmp(result.error, "Source contains NUL.") == 0 && capture.calls == 0,
        "NUL inside a string literal is never silently rewritten");
    qfli_py_result_free(&result);
}

static void test_arguments_and_modules(void)
{
    const char *arguments[] = {"first value", "", "\xe5\x8f\x82\xe6\x95\xb0\xf0\x9f\x9a\x80"};
    QfliPyExecutionOptions options = options_for(
        "import sys\n"
        "print(len(sys.argv))\n"
        "for arg in sys.argv:\n print(arg)\n");
    options.argv_count = sizeof(arguments) / sizeof(arguments[0]);
    options.argv = arguments;
    QfliPyRunResult result = run(&options);
    check_callback_result(&result, 0, "program argv execution");
    char expected[PATH_BYTES + 128];
    int length = snprintf(expected, sizeof(expected), "4\n%s\nfirst value\n\n%s\n",
        entry, arguments[2]);
    require(length > 0 && (size_t)length < sizeof(expected), "argv expectation");
    check(bytes_equal(capture.out, capture.out_size, expected, (size_t)length),
        "entry argv0 and UTF-8/empty program arguments");

    const char module_source[] = "answer = 42\n";
    const char project_source[] = "answer = 'project'\n";
    const char library_source[] = "answer = 'library'\n";
    const char leased_source[] = "answer = 'leased'\n";
    write_file(modules, "leased_only.py", module_source, sizeof(module_source) - 1);
    write_file(modules, "priority.py", leased_source, sizeof(leased_source) - 1);
    write_file(project, "priority.py", project_source, sizeof(project_source) - 1);
    write_file(project, "lib/priority.py", library_source, sizeof(library_source) - 1);
    options = options_for("import leased_only, priority\nprint(leased_only.answer, priority.answer)\n");
    options.leased_module_root = modules;
    result = run(&options);
    check_callback_result(&result, 0, "leased module import outside project");
    check(bytes_equal(capture.out, capture.out_size, "42 project\n", 11),
        "project sources precede leased module root");
    remove_file(project, "priority.py");
    result = run(&options);
    check_callback_result(&result, 0, "leased import repeated with fresh modules");
    check(bytes_equal(capture.out, capture.out_size, "42 library\n", 11),
        "project lib precedes leased module root");
    remove_file(project, "lib/priority.py");
    result = run(&options);
    check_callback_result(&result, 0, "leased module fallback");
    check(bytes_equal(capture.out, capture.out_size, "42 leased\n", 10),
        "leased module root supplies fallback");

    options = options_for("import leased_only\n");
    result = run(&options);
    check_callback_result(&result, 1, "leased import does not leak into next invocation");
    check(contains(capture.err, capture.err_size, "ImportError"), "leased root reset diagnostic");
}

static void test_artifacts_and_pinned_input(void)
{
    char artifact[PATH_BYTES], moved[PATH_BYTES];
    path_join(artifact, output_dir, "compiled.mpy");
    path_join(moved, output_dir, "opened-object.mpy");
    int fd = open(artifact, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
    require(fd >= 0, "open external artifact");
    QfliPyExecutionOptions options = options_for(
        "open('executed.txt', 'w').write('executed')\n"
        "print('from-pinned-bytecode')\n");
    options.compile_only = 1;
    options.artifact_fd = fd;
    options.artifact_byte_limit = 1024 * 1024;
    QfliPyRunResult result = run(&options);
    check_callback_result(&result, 0, "compile writes borrowed FD outside project");
    check(!exists(project, "executed.txt") && capture.out_size == 0,
        "compile never executes source side effects");
    struct stat info;
    require(fstat(fd, &info) == 0, "fstat compiled artifact");
    check(info.st_size > 4 && fcntl(fd, F_GETFD) >= 0, "artifact FD stays owned by caller");
    unsigned char header[4];
    require(pread(fd, header, sizeof(header), 0) == (ssize_t)sizeof(header), "read mpy header");
    check(header[0] == 'M' && header[2] == 0, "artifact is actual MicroPython bytecode");

    /* Move the opened object and replace its former path. The loaded program
     * must still be the original FD, not a realpath/proc-fd/path reopen. */
    require(rename(artifact, moved) == 0, "rename pinned artifact");
    const unsigned char invalid[] = {'B', 'A', 'D', '!'};
    write_file(output_dir, "compiled.mpy", invalid, sizeof(invalid));
    require(lseek(fd, 0, SEEK_SET) == 0, "rewind caller-owned bytecode FD");
    options = options_for("print('ambiguous')\n");
    options.bytecode_fd = fd;
    result = run(&options);
    check(result.exit_code == 1 && result.error != NULL && capture.calls == 0
        && lseek(fd, 0, SEEK_CUR) == 0,
        "source plus borrowed bytecode FD rejected before VM/read");
    qfli_py_result_free(&result);
    options = options_for(NULL);
    options.bytecode_fd = fd;
    options.bytecode_file = artifact;
    result = run(&options);
    check(result.exit_code == 1 && result.error != NULL && capture.calls == 0
        && lseek(fd, 0, SEEK_CUR) == 0,
        "bytecode path plus borrowed FD rejected before VM/read");
    qfli_py_result_free(&result);
    options = options_for("print('ambiguous')\n");
    options.bytecode_file = artifact;
    result = run(&options);
    check(result.exit_code == 1 && result.error != NULL && capture.calls == 0,
        "source plus bytecode path rejected before VM");
    qfli_py_result_free(&result);
    options = options_for(NULL);
    options.bytecode_fd = fd;
    result = run(&options);
    check_callback_result(&result, 0, "renamed/replaced path still executes pinned bytecode FD");
    check(bytes_equal(capture.out, capture.out_size,
        "from-pinned-bytecode\n", sizeof("from-pinned-bytecode\n") - 1),
        "borrowed input loads original opened object");
    check(exists(project, "executed.txt"), "bytecode executes only in run action");
    check(fcntl(fd, F_GETFD) >= 0 && lseek(fd, 0, SEEK_CUR) > 0,
        "successful bytecode read advances but does not close caller FD");
    require(close(fd) == 0, "caller closes successful bytecode FD");
    remove_file(project, "executed.txt");

    fd = open(artifact, O_RDONLY | O_NOFOLLOW);
    require(fd >= 0, "open malformed bytecode");
    options = options_for(NULL);
    options.bytecode_fd = fd;
    result = run(&options);
    check_callback_result(&result, 1, "malformed borrowed bytecode is rejected");
    check(contains(capture.err, capture.err_size, "incompatible .mpy"),
        "malformed bytecode diagnostic uses callback");
    check(fcntl(fd, F_GETFD) >= 0, "malformed bytecode does not close caller FD");
    require(close(fd) == 0, "caller closes malformed bytecode FD");

    char bounded[PATH_BYTES];
    path_join(bounded, output_dir, "bounded.mpy");
    fd = open(bounded, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
    require(fd >= 0, "open bounded artifact");
    const unsigned char prefix[] = {7, 0, 9};
    require(write(fd, prefix, sizeof(prefix)) == (ssize_t)sizeof(prefix), "artifact prefix");
    options = options_for("print('not executed')\n");
    options.compile_only = 1;
    options.artifact_fd = fd;
    options.artifact_byte_limit = 4;
    result = run(&options);
    check_callback_result(&result, 1, "artifact byte limit rejects overflow");
    require(fstat(fd, &info) == 0, "fstat bounded artifact");
    check(info.st_size >= (off_t)sizeof(prefix) && info.st_size <= (off_t)(sizeof(prefix) + 4),
        "artifact byte budget counts newly written bytes only");
    unsigned char actual_prefix[sizeof(prefix)];
    require(pread(fd, actual_prefix, sizeof(actual_prefix), 0) == (ssize_t)sizeof(actual_prefix),
        "pread artifact prefix");
    check(memcmp(prefix, actual_prefix, sizeof(prefix)) == 0 && fcntl(fd, F_GETFD) >= 0,
        "artifact writer does not seek, truncate or close on size error");
    require(close(fd) == 0, "close bounded artifact");

    path_join(bounded, output_dir, "zero.mpy");
    fd = open(bounded, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
    require(fd >= 0, "open zero-limit artifact");
    options.artifact_fd = fd;
    options.artifact_byte_limit = 0;
    result = run(&options);
    check_callback_result(&result, 1, "zero artifact limit permits no bytes");
    require(fstat(fd, &info) == 0, "fstat zero-limit artifact");
    check(info.st_size == 0 && fcntl(fd, F_GETFD) >= 0, "zero-limit FD remains empty/open");
    require(close(fd) == 0, "close zero-limit artifact");

    path_join(bounded, output_dir, "syntax-error.mpy");
    fd = open(bounded, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW, 0600);
    require(fd >= 0, "open syntax-error artifact");
    options = options_for("def broken(:\n");
    options.compile_only = 1;
    options.artifact_fd = fd;
    options.artifact_byte_limit = 1024;
    result = run(&options);
    check_callback_result(&result, 1, "syntax failure does not produce bytecode");
    require(fstat(fd, &info) == 0, "fstat syntax-error artifact");
    check(info.st_size == 0 && fcntl(fd, F_GETFD) >= 0,
        "syntax failure leaves borrowed artifact empty/open");
    require(close(fd) == 0, "close syntax-error artifact");

    options = options_for("open('../output/escaped.txt', 'w')\n");
    result = run(&options);
    check_callback_result(&result, 1, "artifact output does not broaden project open root");
    check(contains(capture.err, capture.err_size, "EACCES")
        && !exists(output_dir, "escaped.txt"), "project file boundary remains unchanged");
}

static void test_cancellation_and_legacy(void)
{
    QfliPyCancel *token = qfli_py_cancel_create();
    require(token != NULL, "create cancellation token");
    qfli_py_cancel_request(token);
    QfliPyExecutionOptions options = options_for("open('cancelled.txt', 'w')\n");
    options.cancel_token = token;
    QfliPyRunResult result = run(&options);
    check(result.exit_code == 130 && result.error != NULL
        && strstr(result.error, "KeyboardInterrupt") != NULL && capture.calls == 0,
        "pre-start cancellation retains result diagnostic before callback setup");
    check(!exists(project, "cancelled.txt"), "pre-cancelled execution has no side effects");
    qfli_py_result_free(&result);
    qfli_py_cancel_free(token);

    token = qfli_py_cancel_create();
    require(token != NULL, "create running cancellation token");
    options = options_for("import sys\nsys.stdout.write('started')\nwhile True:\n pass\n");
    options.cancel_token = token;
    memset(&capture, 0, sizeof(capture));
    capture.cancel_after_output = token;
    result = qfli_py_execute_options(&options);
    check_callback_result(&result, 130, "callback-triggered cooperative VM cancellation");
    check(bytes_equal(capture.out, capture.out_size, "started", 7)
        && contains(capture.err, capture.err_size, "KeyboardInterrupt"),
        "cancellation preserves preceding stdout and independent stderr");
    qfli_py_cancel_free(token);
    capture.cancel_after_output = NULL;

    options = options_for("raise ValueError('callback-error')\n");
    result = run(&options);
    check_callback_result(&result, 1, "runtime exception callback cleanup");
    check(contains(capture.err, capture.err_size, "ValueError: callback-error"),
        "runtime exception diagnostic");

    options = options_for("print('legacy capture')\n");
    options.output_callback = NULL;
    options.output_opaque = NULL;
    result = run(&options);
    check(result.exit_code == 0 && result.output != NULL
        && strcmp(result.output, "legacy capture\n") == 0 && result.error == NULL
        && capture.calls == 0, "options without callback retains legacy capture");
    qfli_py_result_free(&result);

    size_t callback_calls = capture.calls;
    int descriptors_before = fd_count();
    for (int i = 0; i < 12; ++i)
    {
        result = qfli_py_run("import sys\nprint(len(sys.argv))\nprint(input())\n"
            "sys.stderr.write('legacy-stderr')\n", "legacy-input\n", 0, project, entry, 0);
        check(result.exit_code == 0 && result.output != NULL
            && strcmp(result.output, "1\nlegacy-input\n") == 0 && result.error != NULL
            && strcmp(result.error, "legacy-stderr") == 0 && !result.truncated,
            "repeated legacy execution after options/cancellation");
        qfli_py_result_free(&result);
        result = qfli_py_execute("handle = open('legacy-open.txt', 'w')\n"
            "raise ValueError('legacy')\n", "", 0, project, entry, 0, NULL, NULL, NULL);
        check(result.exit_code == 1 && result.error != NULL
            && strstr(result.error, "ValueError: legacy") != NULL,
            "legacy exception cleanup after options");
        qfli_py_result_free(&result);
    }
    check(fd_count() == descriptors_before, "legacy descriptors do not leak after options");
    check(capture.calls == callback_calls, "legacy runs do not reuse a borrowed callback");
    remove_file(project, "legacy-open.txt");

    /* Repeated legacy calls mixed with options calls must keep the ABI and the
     * result layout intact: legacy still NUL-terminates text, options still
     * refills its borrowed callback, and neither leaks the other's state. */
    descriptors_before = fd_count();
    for (int i = 0; i < 8; ++i)
    {
        result = qfli_py_execute("print('legacy-abi')\n", "", 0, project, entry, 0,
            NULL, NULL, NULL);
        check(result.exit_code == 0 && result.output != NULL
            && strcmp(result.output, "legacy-abi\n") == 0 && result.error == NULL
            && !result.truncated, "legacy execute keeps text result shape");
        qfli_py_result_free(&result);

        options = options_for("print('options-abi')\n");
        result = run(&options);
        check_callback_result(&result, 0, "options entry after legacy call");
        check(bytes_equal(capture.out, capture.out_size, "options-abi\n", 12),
            "options callback receives only its own invocation bytes");
    }
    check(fd_count() == descriptors_before, "mixed legacy/options calls do not leak descriptors");

    /* A pre-VM rejection must leave no borrowed state behind: the next legacy
     * call still captures text and the next options call still gets bytes. */
    static const char rejected[] = {'x', 0, 'y'};
    options = options_for(rejected);
    options.source_size = sizeof(rejected);
    result = run(&options);
    check(result.exit_code == 1 && result.error != NULL && capture.calls == 0,
        "rejected options call reaches no callback");
    qfli_py_result_free(&result);
    result = qfli_py_run("print('after-reject')\n", NULL, 0, project, entry, 0);
    check(result.exit_code == 0 && result.output != NULL
        && strcmp(result.output, "after-reject\n") == 0 && result.error == NULL,
        "legacy call recovers after a pre-VM options rejection");
    qfli_py_result_free(&result);
    options = options_for("print('after-reject')\n");
    result = run(&options);
    check_callback_result(&result, 0, "options call recovers after a pre-VM rejection");
    check(bytes_equal(capture.out, capture.out_size, "after-reject\n", 13),
        "recovered options callback receives the full output");

    options = options_for("print('must not run')\n");
    options.stdin_size = 1;
    result = run(&options);
    check(result.exit_code == 1 && result.error != NULL && capture.calls == 0,
        "invalid raw input shape retains pre-VM error result");
    qfli_py_result_free(&result);
    capture.calls = 0;

    /* Compile writes nothing, executes nothing and captures nothing. */
    options = options_for("total = sum(range(4))\nopen('compile.marker', 'w')\n");
    options.compile_only = 1;
    options.output_callback = NULL;
    options.output_opaque = NULL;
    result = run(&options);
    check(result.exit_code == 0 && result.output != NULL
        && result.output[0] == '\0' && result.error == NULL && capture.calls == 0,
        "compile-only options entry captures no output");
    check(!exists(project, "compile.marker"), "compile-only never executes the source");
    qfli_py_result_free(&result);

    /* Options without a callback still enforces the legacy stdout bound. */
    options = options_for("print('y' * 300000)\n");
    options.output_callback = NULL;
    options.output_opaque = NULL;
    result = run(&options);
    check(result.exit_code == 0 && result.truncated == 1 && result.output != NULL
        && strlen(result.output) == 256 * 1024 - 1,
        "options without callback keeps the legacy 256 KiB stdout bound");
    qfli_py_result_free(&result);
}

int main(void)
{
    char template[] = "/tmp/qfli-toolchain-runtime-XXXXXX";
    char *created = mkdtemp(template);
    require(created != NULL, "mkdtemp");
    require(realpath(created, fixture) != NULL, "canonical fixture root");
    make_directory(fixture, "project");
    make_directory(fixture, "modules");
    make_directory(fixture, "output");
    path_join(project, fixture, "project");
    path_join(modules, fixture, "modules");
    path_join(output_dir, fixture, "output");
    path_join(entry, project, "main.py");
    make_directory(project, "lib");

    test_bytes();
    test_sized_source_and_nul();
    test_arguments_and_modules();
    int artifact_descriptors_before = fd_count();
    test_artifacts_and_pinned_input();
    check(fd_count() == artifact_descriptors_before,
        "artifact and bytecode cases do not leak descriptors");
    test_cancellation_and_legacy();

    remove_file(modules, "leased_only.py");
    remove_file(modules, "priority.py");
    const char *artifacts[] = {"compiled.mpy", "opened-object.mpy", "bounded.mpy",
        "zero.mpy", "syntax-error.mpy"};
    for (size_t i = 0; i < sizeof(artifacts) / sizeof(artifacts[0]); ++i)
        remove_file(output_dir, artifacts[i]);
    char library[PATH_BYTES];
    path_join(library, project, "lib");
    require(rmdir(library) == 0, "remove fixture lib");
    require(rmdir(project) == 0, "remove fixture project");
    require(rmdir(modules) == 0, "remove fixture modules");
    require(rmdir(output_dir) == 0, "remove fixture output");
    require(rmdir(fixture) == 0, "remove fixture root");
    printf("Native toolchain runtime: %d/%d passed\n", passed, total);
    return passed == total ? 0 : 1;
}
