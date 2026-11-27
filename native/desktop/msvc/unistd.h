/*
 * MSVC has no <unistd.h>. The MicroPython core includes it for ssize_t and
 * the low-level file functions. mpconfigport.h defines ssize_t; <io.h> holds
 * the file functions. Only MSVC builds put this directory on the include path.
 */
#ifndef QFLI_PY_MSVC_UNISTD_H
#define QFLI_PY_MSVC_UNISTD_H

#include <io.h>
#include <stdio.h>

#endif
