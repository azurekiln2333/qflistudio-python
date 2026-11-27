import sys, subprocess
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
s = Path(r"D:\MyNewProjects\qfli_studio_core\tool\python_content\python_topics_advanced.dart").read_text(encoding="utf-8")
code = None
for b in E.split_topics(s):
    t = E.parse_topic(b)
    if t and t["id"] == 80:
        code = t["code"]
probe = code.replace(
    "rows = list(pipeline)",
    'rows = list(pipeline)\n'
    'print("debug ok:", list(ok(parse_lines(logs))))\n'
    'print("debug slow:", list(slow(ok(parse_lines(logs)))))\n'
    'print("debug path:", list(path_cost(slow(ok(parse_lines(logs))))))')
Path("_t80.py").write_text(probe, encoding="utf-8")
p = subprocess.run([r"D:\ProgramFiles\Python\Python313\python.exe", "_t80.py"],
                   capture_output=True, text=True, encoding="utf-8")
print("CPY:"); print(p.stdout); print(p.stderr[-300:])

# also run original on embedded
import ctypes, os, tempfile
dll = os.path.abspath(r"D:\MyNewProjects\qfli_python\native\build\windows\qfli_py_ffi.dll")
lib = ctypes.CDLL(dll)
class R(ctypes.Structure):
    _fields_ = [("exit_code", ctypes.c_int), ("output", ctypes.c_char_p),
                ("error", ctypes.c_char_p), ("truncated", ctypes.c_int)]
lib.qfli_py_run_into.argtypes = [ctypes.POINTER(R), ctypes.c_char_p, ctypes.c_char_p,
                                 ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
lib.qfli_py_result_free.argtypes = [ctypes.POINTER(R)]
proj = tempfile.mkdtemp()
r = R()
lib.qfli_py_run_into(ctypes.byref(r), probe.encode(), b"", 8192, proj.encode(),
                     os.path.join(proj, "m.py").encode(), 0)
print("EMB:", repr(r.output.decode("utf-8", "replace")))
lib.qfli_py_result_free(ctypes.byref(r))
