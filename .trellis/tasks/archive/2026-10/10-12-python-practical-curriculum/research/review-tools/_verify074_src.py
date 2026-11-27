import sys, ctypes, os, tempfile
from pathlib import Path
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
sys.stdout.reconfigure(encoding="utf-8")
s = Path(r"D:\MyNewProjects\qfli_studio_core\tool\python_content\python_topics_advanced.dart").read_text(encoding="utf-8")
code = None
decl = None
for b in E.split_topics(s):
    t = E.parse_topic(b)
    if t and t["id"] == 74:
        code, decl = t["code"], t["output"]
print("declared:", repr(decl))
dll = os.path.abspath(r"D:\MyNewProjects\qfli_python\native\build\windows\qfli_py_ffi.dll")
lib = ctypes.CDLL(dll)
class R(ctypes.Structure):
    _fields_ = [("exit_code", ctypes.c_int), ("output", ctypes.c_char_p),
                ("error", ctypes.c_char_p), ("truncated", ctypes.c_int)]
lib.qfli_py_run_into.argtypes = [ctypes.POINTER(R), ctypes.c_char_p, ctypes.c_char_p,
                                 ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
lib.qfli_py_result_free.argtypes = [ctypes.POINTER(R)]

def run(src):
    proj = tempfile.mkdtemp()
    r = R()
    lib.qfli_py_run_into(ctypes.byref(r), src.encode(), b"", 8192, proj.encode(),
                         os.path.join(proj, "m.py").encode(), 0)
    o = r.output.decode("utf-8", "replace") if r.output else ""
    lib.qfli_py_result_free(ctypes.byref(r))
    return o

outs = [run(code) for _ in range(40)]
uniq = set(outs)
print("distinct outputs over 40 runs:", len(uniq))
for v in uniq:
    print("  x%d: %r" % (outs.count(v), v.rstrip("\n"))[:200])
print("matches declared:", all(o.rstrip("\n") == decl.rstrip("\n") for o in outs))
