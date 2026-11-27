import json, sys, ctypes, os, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
core = Path(r"D:\MyNewProjects\qfli_studio_core")
tut = json.loads((core / "assets/content/tutorials.json").read_text(encoding="utf-8"))
tp = {e["id"]: e for e in tut["entries"] if e.get("language") == "python"}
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
    return r.exit_code, o.strip(), (e.strip().splitlines()[-1][:80] if e.strip() else "")

cases = {
    116: (1, None),  # Cart
    66: (0, None),    # make_dataclass2 (defines only; add a use)
    84: (0, None),    # merge_sort_counted prints
    76: (0, None),    # validate_non_negative (defines only)
    77: (0, None),    # square_then_inc prints
}
for n, (i, _) in cases.items():
    ans = tp[f"python-tutorial-{n:03d}"]["lessons"][0]["exercises"][i]["answer"]
    # prepend lesson code so referenced names exist
    lesson = tp[f"python-tutorial-{n:03d}"]["lessons"][0]["code"]
    rc1, o1, e1 = run(ans)
    rc2, o2, e2 = run(lesson + "\n" + ans)
    print(f"[{n}] standalone rc={rc1} out={o1!r} err={e1!r}")
    print(f"      +lesson   rc={rc2} out={o2!r} err={e2!r}")
