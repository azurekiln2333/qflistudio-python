import ctypes, os, tempfile, subprocess, sys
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
src = 'print(["苹果", "香蕉"])\nprint({"k": "值"})'
r = R()
lib.qfli_py_run_into(ctypes.byref(r), src.encode(), b"", 8192,
                     proj.encode(), os.path.join(proj, "m.py").encode(), 0)
print("EMB output repr:", repr(r.output.decode("utf-8", "replace")))
lib.qfli_py_result_free(ctypes.byref(r))
with open("_p.py", "w", encoding="utf-8") as f:
    f.write(src)
p = subprocess.run([r"D:\ProgramFiles\Python\Python313\python.exe", "_p.py"],
                   capture_output=True, text=True, encoding="utf-8")
print("CPY output repr:", repr(p.stdout))
