import ctypes, os, sys, tempfile
dll = os.path.abspath("native/build/windows/qfli_py_ffi.dll")
lib = ctypes.CDLL(dll)
class Res(ctypes.Structure):
    _fields_=[("exit_code",ctypes.c_int),("output",ctypes.c_char_p),("error",ctypes.c_char_p),("truncated",ctypes.c_int)]
lib.qfli_py_version.restype=ctypes.c_char_p
lib.qfli_py_run_into.argtypes=[ctypes.POINTER(Res),ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int]
lib.qfli_py_result_free.argtypes=[ctypes.POINTER(Res)]
print("VERSION:", lib.qfli_py_version().decode())
proj=tempfile.mkdtemp()
def run(src, stdin=""):
    r=Res()
    lib.qfli_py_run_into(ctypes.byref(r), src.encode(), stdin.encode(), 8192, proj.encode(), os.path.join(proj,"main.py").encode(), 0)
    out=r.output.decode(errors="replace") if r.output else ""
    err=r.error.decode(errors="replace") if r.error else ""
    code=r.exit_code
    lib.qfli_py_result_free(ctypes.byref(r))
    return code,out,err
tests = {
 "print": "print(42)",
 "fstring": 'name="x"\nprint(f"hi {name} {1+2}")',
 "walrus": "print((y := 5))",
 "match_stmt": "x=3\nmatch x:\n  case 3: print('three')",
 "dataclass": "from dataclasses import dataclass\n@dataclass\nclass P:\n  x:int\nprint(P(1))",
 "json": "import json\nprint(json.dumps({'a':[1,2]}))",
 "re": "import re\nprint(re.findall(r'\\d+','a1b22'))",
 "math": "import math\nprint(math.pi, math.sqrt(16))",
 "random": "import random\nprint(type(random.random()))",
 "heapq": "import heapq\nh=[3,1];heapq.heapify(h);print(heapq.heappop(h))",
 "bisect": "import bisect\nprint(bisect.bisect_left([1,3,5],3))",
 "collections_deque": "import collections\nd=collections.deque([1,2]);d.appendleft(0);print(list(d))",
 "datetime": "import datetime\nprint(datetime.datetime)",
 "time": "import time\nprint(type(time.time()))",
 "os": "import os\nprint(os.getcwd())",
 "sys_argv": "import sys\nprint(sys.argv)",
 "sys_exit0": "import sys\nprint('a');sys.exit(0)",
 "sys_exit3": "import sys\nsys.exit(3)",
 "sys_exit_str": "import sys\nsys.exit('boom')",
 "uncaught": "1/0",
 "generator": "def g():\n  yield 1\n  yield 2\nprint(list(g()))",
 "decorator": "def d(f):\n  def w(*a):\n    print('before');return f(*a)\n  return w\n@d\ndef f(): print('f')\nf()",
 "contextmanager": "from contextlib import contextmanager",
 "functools_cache": "from functools import lru_cache\n@lru_cache\ndef f(x): return x\nprint(f(1))",
 "itertools": "import itertools\nprint(list(itertools.islice(itertools.count(),3)))",
 "enum": "import enum\nclass C(enum.Enum):\n  A=1\nprint(C.A)",
 "typing": "from typing import List",
 "fstring_fmt": "print(f'{3.14159:.2f}')",
 "star_expr": "a,*b=[1,2,3]\nprint(a,b)",
 "dict_merge": "print({**{'a':1},'b':2})",
 "walrus_comp": "print([y for x in range(3) if (y:=x*2)])",
 "class_prop": "class C:\n  @property\n  def x(self):return 5\nprint(C().x)",
 "super": "class A:\n  def f(self):return 'A'\nclass B(A):\n  def f(self): return super().f()+'B'\nprint(B().f())",
 "exception_chain": "try:\n  1/0\nexcept ZeroDivisionError as e:\n  print(type(e).__name__)",
 "open_write": "with open('notes.txt','w') as f:\n  f.write('hi')\nprint(open('notes.txt').read())",
 "input": "print(input())",
 "input_split": "a,b=input().split()\nprint(int(a)+int(b))",
 "str_methods": "print('a,b,c'.split(','), ' x '.strip(), 'A'.lower())",
 "list_sort_key": "print(sorted(['bb','a','ccc'], key=len))",
 "lambda_map": "print(list(map(lambda x:x*2,[1,2,3])))",
 "format_spec": "print('{:>5}'.format(3), f'{3:03d}')",
 "bytes": "print(bytes([65,66]), b'xy'.decode())",
 "zlib": "import zlib",
 "socket": "import socket",
 "subprocess": "import subprocess",
 "threading": "import threading",
}
for k,src in tests.items():
    try:
        c,o,e=run(src, "7 5")
        print(f"[{k}] code={c} out={o!r} err={(e.splitlines()[-1] if e else '')!r}")
    except Exception as ex:
        print(f"[{k}] EXCEPTION {ex}")
