# Advanced module (061-120) authoring notes — real MicroPython boundary

Probed against the shipped DLL `qfli_py_ffi.dll` (MicroPython `1.24.1 (ecfdd5d)`)
via `tool/python_content/run_embedded.py`. These are the traps that silently
produce wrong stdout for otherwise-valid code, so the authored `output` must
match MicroPython, not the CPython intuition.

## Output-shape traps

1. **Dict is NOT insertion-ordered.** `{'b':2,'a':1,'c':3}` iterates
   `['a','c','b']`. Never print `d`, `d.keys()`, `d.items()` and expect source
   order; print `sorted(d)` / `sorted(d.items())` or index known keys.
2. **`repr` of a non-ASCII string escapes it.** `repr('通勤')` prints
   `'\\u901a\\u52e4'`. So `f"{...!r}"` / a list repr containing Chinese bytes
   differs from CPython. Keep Chinese out of `repr` output (use plain `print`
   of the value, or format fields individually).
3. **`set` needs a hashable element.** A class that defines `__eq__` but not
   `__hash__` raises `TypeError: unsupported type for __hash__` when put in a
   `set`/`dict` key. Either define `__hash__` or avoid `set` of those objects.
4. **`__slots__` does not remove `__dict__`** and does not block new attributes
   in MicroPython: `hasattr(inst, '__dict__')` is `True`. Teach it as a CPython
   memory feature; the runnable sample must show the MicroPython reality.
5. **`dir()` differs** (fewer dunders, no `__dict__`/`__module__` in the same
   positions). Avoid asserting exact `dir()` output; use `hasattr`/sorted shapes.

## Module/API traps

6. `collections`: `deque` and `namedtuple` exist; `Counter` and `OrderedDict`
   do **not**. `deque(iterable, maxlen)` — **maxlen is required**; the one-arg
   constructor raises `TypeError: function missing 1 required positional
   arguments`.
7. `math`: `sqrt floor ceil log log10 sin cos pi inf nan isnan fabs trunc
   copysign exp factorial` OK; **`gcd` and `hypot` missing** (hand-roll them).
8. `re`: `sub`/`compile`/`match`/`search` are available (see corrected note
   below); `findall`/`split` are **not**. Use `re.compile(p).sub(...)`, `.match`, or
   manual scanning.
9. `sys.getsizeof` does **not** exist.
10. `time`: `sleep_ms`/`ticks_ms`/`ticks_diff`/`localtime` OK; no `time.time`.
11. `heapq`: `heapify`/`heappush`/`heappop` OK; no `nlargest`/`nsmallest`.
12. `binascii`/`struct`/`array`/`json`/`io`/`gc` available.

## `re` module (verified, corrected)

- Available: `re.compile`, `re.sub`, `re.match`, `re.search`, pattern methods
  `.sub`, `.match`, `.search` (verified: `re.match` returns a match object).
- Missing: `re.findall`, `re.split`, and pattern `.findall`/`.split`.
- Early notes claiming "only sub/compile" were wrong and are superseded here.

## String methods

- `str.isalnum()` and `str.zfill()` do **not** exist. Use
  `ch.isalpha() or ch.isdigit()` instead of `isalnum`.
- `__doc__` is **not** available on functions (user or builtin): `f.__doc__`
  raises AttributeError. Do not print or rely on it.

## json

- `json.dumps` does **not** accept `sort_keys=`; it raises TypeError. Its output
  is already key-sorted (MicroPython's dict hash order), but do not pass the kwarg.

## Authoring rules applied

- Every embedded sample: exit 0, stdout matches byte-for-byte modulo trailing
  newline normalization (`replace('\r\n','\n').trimRight()`).
- Sort before printing whenever order is not guaranteed by an algorithm.
- No `match`, no `{**a}`, no `typing`/`functools`/`dataclasses`/`itertools`/
  `contextlib`/`enum`/`os`/`datetime`; hand-roll the concept instead.
- 117-120 use `PythonRuntime.cpython`, are labeled 需要外部 CPython 环境, and
  are verified in CPython 3.13.
