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
    last = e.strip().splitlines()[-1][:80] if e.strip() else ""
    print(f"{label:28} rc={r.exit_code} out={o.strip()!r} err={last}")
    lib.qfli_py_result_free(ctypes.byref(r))

# Author's claimed boundary list:
run("isalnum()", 'print("a1".isalnum())')
run("zfill()", 'print("5".zfill(3))')
run("func __doc__", 'def f():\n    """d"""\nprint(hasattr(f, "__doc__"))')
run("json sort_keys", 'import json\nprint(json.dumps({"b":1,"a":2}, sort_keys=True))')
run("func attr set", 'def f(): pass\nf.tag = 1\nprint(f.tag)')
run("class __annotations__", 'class C:\n    x: int = 1\nprint(hasattr(C, "__annotations__"))')
run("deque maxlen", 'import collections\nprint(list(collections.deque([1,2])))')
run("deque with maxlen", 'import collections\nprint(list(collections.deque([1,2], 5)))')
run("math.gcd", 'import math\nprint(math.gcd(12,18))')
run("math.hypot", 'import math\nprint(math.hypot(3,4))')
run("re.sub/compile", 'import re\nprint(re.sub("a","b","aa"))')
run("re.match", 'import re\nprint(re.match("a","ab"))')
run("dict insert order", 'd={}\nd["a"]=1\nd["b"]=2\nd["c"]=3\nprint(list(d))')
run("isalpha/isdigit", 'print("a".isalpha(), "1".isdigit())')
