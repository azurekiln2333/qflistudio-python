import json, ctypes, os, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
core = Path(r"D:\MyNewProjects\qfli_studio_core")
ex = json.loads((core / "assets/content/examples.json").read_text(encoding="utf-8"))
tut = json.loads((core / "assets/content/tutorials.json").read_text(encoding="utf-8"))
code = None
for t in tut["entries"]:
    if t.get("id") == "python-tutorial-074":
        code = t["lessons"][0]["code"]
dll = os.path.abspath(r"D:\MyNewProjects\qfli_python\native\build\windows\qfli_py_ffi.dll")
lib = ctypes.CDLL(dll)
class R(ctypes.Structure):
    _fields_ = [("exit_code", ctypes.c_int), ("output", ctypes.c_char_p),
                ("error", ctypes.c_char_p), ("truncated", ctypes.c_int)]
lib.qfli_py_run_into.argtypes = [ctypes.POINTER(R), ctypes.c_char_p, ctypes.c_char_p,
                                 ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
lib.qfli_py_result_free.argtypes = [ctypes.POINTER(R)]
proj = tempfile.mkdtemp()
vals = []
for i in range(15):
    r = R()
    lib.qfli_py_run_into(ctypes.byref(r), code.encode(), b"", 8192, proj.encode(),
                         os.path.join(proj, "m.py").encode(), 0)
    o = r.output.decode("utf-8", "replace") if r.output else ""
    lib.qfli_py_result_free(ctypes.byref(r))
    vals.append(o.splitlines()[0] if o else "")
print("first-line outputs over 15 runs:")
for v in set(vals):
    print(f"  {v!r} x{vals.count(v)}")
