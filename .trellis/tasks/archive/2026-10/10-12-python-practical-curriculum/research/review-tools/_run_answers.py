"""Best-effort execution of task answers on the real embedded runtime.

For each task answer, try to run it standalone; if it references names from the
lesson (e.g. `vs`, `pl`), prepend the lesson code. Report only answers that
FAIL to run or that reference undefined names — those are candidates for a
wrong/broken answer. This is a heuristic, not a hard gate; results are reviewed
by the human.
"""
import ctypes, os, re, sys, tempfile
from pathlib import Path
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
sys.stdout.reconfigure(encoding="utf-8")

dll = os.path.abspath(r"D:\MyNewProjects\qfli_python\native\build\windows\qfli_py_ffi.dll")
lib = ctypes.CDLL(dll)
class R(ctypes.Structure):
    _fields_ = [("exit_code", ctypes.c_int), ("output", ctypes.c_char_p),
                ("error", ctypes.c_char_p), ("truncated", ctypes.c_int)]
lib.qfli_py_run_into.argtypes = [ctypes.POINTER(R), ctypes.c_char_p, ctypes.c_char_p,
                                 ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
lib.qfli_py_result_free.argtypes = [ctypes.POINTER(R)]
proj = tempfile.mkdtemp()

def run(src):
    r = R()
    lib.qfli_py_run_into(ctypes.byref(r), src.encode(), b"", 8192, proj.encode(),
                         os.path.join(proj, "m.py").encode(), 0)
    o = r.output.decode("utf-8", "replace") if r.output else ""
    e = r.error.decode("utf-8", "replace") if r.error else ""
    lib.qfli_py_result_free(ctypes.byref(r))
    return r.exit_code, o, e

topics = {}
for f in sorted(Path(r"D:\MyNewProjects\qfli_studio_core\tool\python_content").glob("*.dart")):
    if f.name == "python_topic.dart":
        continue
    for b in E.split_topics(f.read_text(encoding="utf-8")):
        t = E.parse_topic(b)
        if t:
            topics.setdefault(t["id"], t)

print(f"tops={len(topics)}")
bad = []
ran = 0
for tid in sorted(topics):
    t = topics[tid]
    for i, task in enumerate(t["tasks"]):
        ans = task["answer"].strip()
        # attempt 1: standalone
        rc, o, e = run(ans)
        if rc == 0:
            ran += 1
            continue
        # attempt 2: prepend lesson code (defines classes/objects)
        combined = t["code"] + "\n" + ans
        rc2, o2, e2 = run(combined)
        if rc2 == 0:
            ran += 1
            continue
        last = e.strip().splitlines()[-1][:120] if e.strip() else (e2.strip().splitlines()[-1][:120] if e2.strip() else "")
        bad.append((tid, i, task["prompt"][:44], ans.replace("\n", " ")[:60], last))

print(f"ran-ok={ran}")
print("=== answers that fail standalone AND with lesson prefix ===")
for x in bad:
    print(x)
