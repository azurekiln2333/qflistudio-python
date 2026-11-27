import ctypes, os, tempfile
dll = os.path.abspath("native/build/windows/qfli_py_ffi.dll")
lib = ctypes.CDLL(dll)
class Res(ctypes.Structure):
    _fields_=[("exit_code",ctypes.c_int),("output",ctypes.c_char_p),("error",ctypes.c_char_p),("truncated",ctypes.c_int)]
lib.qfli_py_run_into.argtypes=[ctypes.POINTER(Res),ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int]
lib.qfli_py_result_free.argtypes=[ctypes.POINTER(Res)]
proj=tempfile.mkdtemp()
def run(src, stdin="", compile_only=0):
    r=Res(); lib.qfli_py_run_into(ctypes.byref(r), src.encode(), stdin.encode(),8192,proj.encode(),os.path.join(proj,"main.py").encode(),compile_only)
    o=r.output.decode(errors="replace") if r.output else ""; e=r.error.decode(errors="replace") if r.error else ""
    c=r.exit_code; lib.qfli_py_result_free(ctypes.byref(r)); return c,o,e
# which builtins modules exist from dir()
probe = "import sys\nmods=[]\nfor m in ['math','cmath','json','re','random','time','heapq','collections','struct','binascii','io','sys','gc','micropython','utime','ustruct','ubinascii','uheapq','ucollections','array','errno','select','hashlib','os']:\n  try:\n    __import__(m); mods.append(m)\n  except Exception as ex:\n    pass\nprint(sorted(mods))"
print("AVAILABLE:", run(probe)[1].strip())
for name,src in {
 "re_sub":"import re\nprint(re.sub(r'a','X','abc'))",
 "re_match":"import re\nprint(re.match(r'\\d+','12ab').group())",
 "re_compile":"import re\np=re.compile(r'\\w+');print(p.findall('a b c'))",
 "re_search":"import re\nprint(re.search(r'\\d','a1').group())",
 "collection_order":"import collections\nprint(list(collections.OrderedDict([('a',1)])))",
 "struct":"import struct\nprint(struct.pack('<i',1))",
 "binascii":"import binascii\nprint(binascii.hexlify(b'AB'))",
 "gc":"import gc\nprint(gc.collect()>=0)",
 "micropython":"import micropython\nprint(hasattr(micropython,'const'))",
 "json_loads":"import json\nprint(json.loads('{\"a\":1}'))",
 "math_funcs":"import math\nprint(int(math.pow(2,10)), math.floor(2.7), math.gcd(12,18))",
 "random_seed":"import random\nrandom.seed(1);print(int(random.random()*100))",
 "time_sleep":"import time\ntime.sleep_ms(1);print('ok')",
 "frozenset":"print(sorted(frozenset([3,1,2])))",
 "nested_func_default":"def f(a,b=[]):\n b.append(a);return b\nprint(f(1),f(2))",
 "try_finally":"try:\n  raise ValueError('x')\nfinally:\n  print('cleanup')",
 "lambda_sort":"print(sorted([3,1,2], key=lambda x:-x))",
 "str_join":"print('-'.join(['a','b']))",
 "enum_like":"from micropython import const\nX=const(5)\nprint(X)",
 "error_repr":"try:\n  [][0]\nexcept Exception as e:\n  print(repr(e))",
 "sys_exit_none":"import sys\nsys.exit()",
 "sys_maxsize":"import sys\nprint(sys.maxsize>0)",
 "print_sep":"print(1,2,sep='-',end='!')\nprint()",
 "divmod":"print(divmod(7,2))",
 "unpack_dict":"d={'a':1,'b':2}\nprint([*d])",
 "class_slots":"class C:\n  __slots__=('x',)\n  def __init__(self):self.x=1\nprint(C().x)",
 "static_class_method":"class C:\n  @staticmethod\n  def s():return 1\n  @classmethod\n  def c(cls):return 2\nprint(C.s(),C.c())",
 "abstract":"import abc",
 "iterator_protocol":"class R:\n  def __init__(self):self.n=0\n  def __iter__(self):return self\n  def __next__(self):\n    self.n+=1\n    if self.n>3:raise StopIteration\n    return self.n\nprint(list(R()))",
 "context_manager_class":"class CM:\n  def __enter__(self):return 1\n  def __exit__(self,*a):return False\nwith CM() as v:print(v)",
}.items():
    c,o,e=run(src)
    print(f"[{name}] code={c} out={o.strip()!r} err={(e.splitlines()[-1] if e else '')!r}")
print("COMPILE_ONLY:", run("print(1)", compile_only=1))
