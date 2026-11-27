import json, ctypes, os, sys, tempfile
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

def run(src, proj):
    r = R()
    lib.qfli_py_run_into(ctypes.byref(r), src.encode(), b"", 8192, proj.encode(),
                         os.path.join(proj, "m.py").encode(), 0)
    o = r.output.decode("utf-8", "replace") if r.output else ""
    lib.qfli_py_result_free(ctypes.byref(r))
    return o

code = tp["python-tutorial-052"]["lessons"][0]["code"]
print("=== fresh project dir each run ===")
outs = [run(code, tempfile.mkdtemp()) for _ in range(5)]
for v in set(outs):
    print(f"  x{outs.count(v)}: {v!r}")

print("=== same project dir each run (state accumulates) ===")
proj = tempfile.mkdtemp()
outs = [run(code, proj) for _ in range(5)]
for v in set(outs):
    print(f"  x{outs.count(v)}: {len(v.splitlines())} lines")
