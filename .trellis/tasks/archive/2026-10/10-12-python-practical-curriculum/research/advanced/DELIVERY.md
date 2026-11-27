# 061-120 delivery evidence (pi-python-advanced)

## Deliverable

`D:/MyNewProjects/qfli_studio_core/tool/python_content/python_topics_advanced.dart`
- exports `const List<PythonTopic> pythonTopicsAdvanced = <PythonTopic>[...]`
- `import 'python_topic.dart';` only
- ids 61..120 contiguous, 60 topics, one file.

## Verification (real runtime, 2026-10)

Command:

```
python .trellis/tasks/10-12-python-practical-curriculum/research/advanced/extract_and_run.py \
  <python_topics_advanced.dart> \
  D:/MyNewProjects/qfli_python/native/build/windows/qfli_py_ffi.dll --cpython
```

Result: **60 topics, 0 failures**.
- 56 embedded samples: exitCode==0 and stdout byte-identical (modulo trailing
  newline normalization) on the shipped MicroPython DLL `1.24.1 (ecfdd5d)`.
- 4 CPython samples (117-120): exit 0 and stdout identical under CPython 3.13.3.
- `dart analyze tool/python_content/python_topics_advanced.dart` -> No issues.

Structural checks (`struct_check.py`): ids contiguous 61..120; 60 unique titles;
60 unique multi-line code bodies; 40 `advanced` + 20 `intermediate`;
`runtime: PythonRuntime.cpython` on exactly 117-120.

## Boundary traps found by running real code (documented in boundary-notes.md)

- MicroPython dict is not insertion-ordered -> always sort before printing.
- `repr` of non-ASCII strings escapes them; keep Chinese out of repr.
- `__eq__` without `__hash__` -> set() raises TypeError.
- `__slots__` is not enforced (instances keep `__dict__`).
- reflected comparison (`a > b`) does NOT fall back to `__lt__` embedded.
- `collections.deque(iterable, maxlen)` requires maxlen; no Counter/OrderedDict.
- `math` lacks gcd/hypot; `re` only sub/compile; no `sys.getsizeof`.
- `str.isalnum()` and `str.zfill()` missing; functions have no `__doc__`.
- `json.dumps` rejects `sort_keys=`; function objects reject attribute assignment.
- class `__annotations__` unpopulated -> hand-written dataclass takes field names.

## Review round 2 (pi-python-review) — fixed

- 116 task2 was off-prompt (uniform discount, not per-category). Replaced with a
  real `Cart.discount_by_category(rate_by_category)` over an `Order.category`
  field; answer runs embedded (prints 32.0).
- 066 task1 answer was prose -> now runnable `make_dataclass2(*fields)` supporting
  `(name, default)`.
- 084 task1 answer was prose -> now runnable `merge_sort_counted` returning
  `(sorted, comparisons)`.
- 076 task1 renamed `validate_positive` -> `validate_non_negative` to match prompt.
- 077 task1 now defines `square_then_inc = compose(inc, square)`.
- 113 corrected: `re` is partially available (sub/compile/match/search work;
  findall/split missing). Explain/summary/objective/pitfall updated.
- All corrected answers re-run on the embedded DLL via `run_answers.py`: 5/5 OK.
- Full re-verify after edits: 60 topics, 0 failures; dart analyze clean.

## Ownership note


An empty stub overwrote this file mid-task (acknowledged by foundation). Content
was rebuilt from this session and staged privately under
`research/advanced/python_topics_advanced.dart`, verified, then copied to the
shared path. Snapshots: `snapshot_061-080.dart`, `snapshot_061-096.dart`,
`snapshot_061-108.dart`, `snapshot_061-116.dart`, `snapshot_061-120_final.dart`.
