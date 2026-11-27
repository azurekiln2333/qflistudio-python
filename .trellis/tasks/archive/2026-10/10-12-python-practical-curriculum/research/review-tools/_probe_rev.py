import ctypes, os, sys, tempfile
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

def run(label, src):
    r = R()
    lib.qfli_py_run_into(ctypes.byref(r), src.encode(), b"", 8192, proj.encode(),
                         os.path.join(proj, "m.py").encode(), 0)
    o = r.output.decode("utf-8", "replace") if r.output else ""
    e = r.error.decode("utf-8", "replace") if r.error else ""
    last = e.strip().splitlines()[-1][:90] if e.strip() else ""
    print(label, "rc", r.exit_code, "out", repr(o), "err", last)
    lib.qfli_py_result_free(ctypes.byref(r))

run("join-reversed", 'print("".join(reversed("hello")))')
run("list-slice", 'print("".join(list("hello")[::-1]))')
run("loop", 's="hello"\nprint("".join(s[i] for i in range(len(s)-1,-1,-1)))')
run("reversed-str-list", "print(list(reversed('hello')))")
