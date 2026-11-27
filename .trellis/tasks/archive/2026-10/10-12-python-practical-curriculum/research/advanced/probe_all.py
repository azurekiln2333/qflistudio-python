import json

print("== hash/eq ==")
class E:
    def __init__(self, v): self.v = v
    def __eq__(self, o): return isinstance(o, E) and self.v == o.v
    def __hash__(self): return hash(self.v)
print(hash(E(3)) == hash(E(3)), len({E(1), E(2), E(1)}))

print("== dict order ==")
d = {'b': 2, 'a': 1, 'c': 3}
print(list(d.keys()), list(d.items()))

print("== math ==")
import math
for name in ("sqrt", "floor", "ceil", "inf", "nan", "gcd", "hypot", "log", "log10", "sin", "pi", "isnan", "fabs", "trunc", "copysign", "exp", "factorial"):
    print(name, hasattr(math, name))

print("== collections ==")
import collections
print(hasattr(collections, "deque"), hasattr(collections, "namedtuple"), hasattr(collections, "Counter"), hasattr(collections, "OrderedDict"))
q = collections.deque([1, 2])
q.append(3); q.appendleft(0)
print(list(q), q.popleft())

print("== heapq ==")
import heapq
h = [3, 1, 2]
heapq.heapify(h)
print(heapq.heappop(h), h)
heapq.heappush(h, 0)
print(h)
print(hasattr(heapq, "nlargest"), hasattr(heapq, "nsmallest"))

print("== struct ==")
import struct
b = struct.pack("<i", 258)
print(list(b), struct.unpack("<i", b)[0])

print("== binascii ==")
import binascii
print(binascii.hexlify(b"\x01\xff"))
print(binascii.crc32(b"abc"))

print("== re ==")
import re
print(hasattr(re, "sub"), hasattr(re, "findall"), hasattr(re, "match"), hasattr(re, "search"), hasattr(re, "split"))
p = re.compile(r"\d+")
print(p.sub("#", "a1b22c333"))

print("== json ==")
print(json.dumps({"a": [1, 2]}, sort_keys=True))
print(json.loads('{"x": 1}')["x"])

print("== time ==")
import time
print(hasattr(time, "sleep_ms"), hasattr(time, "time"), hasattr(time, "localtime"), hasattr(time, "ticks_ms"), hasattr(time, "ticks_diff"))

print("== array ==")
import array
a = array.array("i", [1, 2, 3])
a.append(4)
print(list(a), len(a))

print("== random ==")
import random
random.seed(1)
print(random.randint(1, 6), round(random.random(), 3))
print(hasattr(random, "choice"), hasattr(random, "shuffle"), hasattr(random, "sample"))

print("== string/int ==")
print(hex(255), bin(5), oct(8), format(3.14159, ".2f"), "{:>5}".format(42))
print(",".join(str(i) for i in range(3)))
print("abc".upper(), "ABC".lower(), " a ".strip(), "a,b,,c".split(","))
