import ctypes, os, sys, tempfile
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
from pathlib import Path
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
    print(f"rc={r.exit_code} out={o!r} err={e.strip().splitlines()[-1][:100] if e.strip() else ''}")

print("list[::2]:"); run("s=[0,1,2,3,4,5]\nprint(s[::2])")
print("list[::-1]:"); run("s=[0,1,2,3,4,5]\nprint(s[::-1])")
print("str[::-1]:"); run("print('hello'[::-1])")
print("str[::2]:"); run("print('hello'[::2])")
print("list[1::2]:"); run("s=[0,1,2,3,4,5]\nprint(s[1::2])")
print("list[5:1:-1]:"); run("s=[0,1,2,3,4,5]\nprint(s[5:1:-1])")
# now topic 027 actual code
for f in sorted(Path(r"D:\MyNewProjects\qfli_studio_core\tool\python_content").glob("*.dart")):
    if f.name == "python_topic.dart":
        continue
    for b in E.split_topics(f.read_text(encoding="utf-8")):
        t = E.parse_topic(b)
        if t and t["id"] == 27:
            print("=== 027 code ==="); print(t["code"]); print("=== 027 out ===", repr(t["output"]))
            run(t["code"])
