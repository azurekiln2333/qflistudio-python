import ctypes, os, tempfile, sys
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
    print(f"--- {name} rc={r.exit_code}")
    print("OUT:", repr(o))
    if e:
        print("ERR:", e.strip().splitlines()[-1][:160])
    lib.qfli_py_result_free(ctypes.byref(r))

run("exec_def", "ns={}\nexec('def f():\\n    return 7', ns)\nprint(ns['f']())")
run("ticks", "import time\nprint(hasattr(time,'ticks_ms'), hasattr(time,'ticks_diff'))\nprint(time.ticks_ms() >= 0)")
run("074_out", 'print("%s 耗时(ms)=%s" % ("loop", 0))\nprint("total", 499500)')
run("070_stub", "class T:\n    def __iter__(self):\n        return iter([1,2])\nt=T()\ndef leaves(self):\n    for n in self:\n        pass\nprint(list(t))")
run("066_hash", 'def md(*ns):\n    def d(cls):\n        cls.__fields=ns\n        return cls\n    return d\n@md("x","y")\nclass P: pass\nprint(P.__fields, hasattr(P,"__dict__"))')
run("str_mul_unicode", 'print("%s-%s" % ("苹果","香蕉"))\nprint("x".join(["苹果","香蕉"]))')
