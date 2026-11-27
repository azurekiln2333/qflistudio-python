import ctypes, os, tempfile, sys, subprocess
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

def run(name, src):
    r = R()
    lib.qfli_py_run_into(ctypes.byref(r), src.encode(), b"", 8192,
                         proj.encode(), os.path.join(proj, "m.py").encode(), 0)
    o = r.output.decode("utf-8", "replace") if r.output else ""
    e = r.error.decode("utf-8", "replace") if r.error else ""
    print(f"--- {name} rc={r.exit_code} OUT={o!r}" + (f" ERR={e.strip().splitlines()[-1][:90]}" if e else ""))
    lib.qfli_py_result_free(ctypes.byref(r))

run("chained", "print(200 <= 200 < 300, 200 <= 201 < 300, 200 <= 404 < 300)")
run("closure_name", "def d(f):\n    def w():\n        return 1\n    return w\n\ndef g(): pass\nw=d(g)\ntry:\n    print(w.__name__)\nexcept Exception as e:\n    print('ERR', type(e).__name__)\nprint(getattr(w,'__name__','MISSING'))")
run("has_name_attr", "def g(): pass\nprint(hasattr(g,'__name__'), g.__name__)")
run("args_repr_tuple", "def w(*a): print('%s%s' % ('flaky', a))\nw(7)")
