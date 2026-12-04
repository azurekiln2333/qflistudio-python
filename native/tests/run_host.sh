#!/bin/sh
set -eu

native_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$native_dir"
mkdir -p build/host

# Both suites exercise the same bridge and tracked MicroPython sources.
set -- \
    micropython_embed/py/*.c micropython_embed/extmod/*.c \
    micropython_embed/shared/runtime/gchelper_generic.c micropython_embed/shared/timeutils/*.c \
    src/qfli_py_platform.c src/qfli_py_reader.c \
    src/qfli_py_hal.c src/qfli_py_stdio.c src/qfli_py_file.c src/qfli_py_bridge.c src/qfli_py_debug.c

for suite in smoke toolchain_runtime; do
    gcc -std=gnu99 -O2 -I micropython_embed -I micropython_embed/port -I src \
        "$@" "tests/$suite.c" -lm -lpthread -o "build/host/qfli_py_$suite"
    "build/host/qfli_py_$suite"
done
