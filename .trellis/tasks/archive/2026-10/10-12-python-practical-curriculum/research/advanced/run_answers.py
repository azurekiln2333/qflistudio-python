#!/usr/bin/env python3
"""Run the corrected task answers as standalone programs on the embedded DLL."""
import ctypes
import json
import os
import subprocess
import sys
import tempfile


def run_batch(dll, items):
    batch = [{"id": k, "code": v, "stdin": ""} for k, v in items.items()]
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                     encoding="utf-8") as fh:
        json.dump(batch, fh, ensure_ascii=False)
        path = fh.name
    r = subprocess.run(
        ["python",
         r"D:\MyNewProjects\qfli_studio_core\tool\python_content\run_embedded.py",
         dll, path],
        capture_output=True, text=True, encoding="utf-8")
    os.unlink(path)
    return json.loads(r.stdout)


DLL = r"D:\MyNewProjects\qfli_python\native\build\windows\qfli_py_ffi.dll"

CASES = {}

CASES["066_default"] = '''def make_dataclass2(*fields):
    names = []
    defaults = {}
    for f in fields:
        if isinstance(f, tuple):
            names.append(f[0])
            defaults[f[0]] = f[1]
        else:
            names.append(f)

    def decorate(cls):
        params = []
        for n in names:
            params.append(n if n not in defaults else "%s=%r" % (n, defaults[n]))
        body = "\\n    ".join("self.%s = %s" % (n, n) for n in names)
        ns = {}
        exec("def __init__(self, " + ", ".join(params) + "):\\n    " + body, ns)
        cls.__init__ = ns["__init__"]
        cls.__fields = tuple(names)
        return cls
    return decorate


@make_dataclass2("x", ("y", 0))
class P:
    pass


a = P(1)
b = P(1, 5)
print(a.x, a.y)
print(b.x, b.y)
print(P.__fields)
'''

CASES["084_count"] = '''def merge_counted(left, right):
    result = []
    i = j = 0
    count = 0
    while i < len(left) and j < len(right):
        count += 1
        if left[i] <= right[j]:
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result, count


def merge_sort_counted(data):
    if len(data) <= 1:
        return list(data), 0
    mid = len(data) // 2
    left, cl = merge_sort_counted(data[:mid])
    right, cr = merge_sort_counted(data[mid:])
    merged, cm = merge_counted(left, right)
    return merged, cl + cr + cm


print(merge_sort_counted([4, 1, 3, 2]))
'''

CASES["076_validate"] = '''def validate_non_negative(func):
    def wrapper(x):
        if x < 0:
            raise ValueError("negative")
        return func(x)
    return wrapper


@validate_non_negative
def sqrt_like(x):
    return x * 2


print(sqrt_like(5))
try:
    sqrt_like(-1)
except ValueError as e:
    print("raised:", e)
'''

CASES["077_square_then_inc"] = '''def compose(*funcs):
    def composed(x):
        for func in reversed(funcs):
            x = func(x)
        return x
    return composed


def inc(x):
    return x + 1


def square(x):
    return x * x


square_then_inc = compose(inc, square)
print(square_then_inc(4))
'''

CASES["116_discount"] = '''class Order:
    def __init__(self, price, qty, paid, category="misc"):
        self.price = price
        self.qty = qty
        self.paid = paid
        self.category = category

    def amount(self):
        return self.price * self.qty if self.paid else 0.0


class Cart:
    def __init__(self, orders):
        self.orders = orders

    def total(self):
        return sum(o.amount() for o in self.orders)

    def discount_by_category(self, rate_by_category):
        total = 0.0
        for o in self.orders:
            rate = rate_by_category.get(o.category, 0.0)
            total += o.amount() * (1 - rate)
        return total


cart = Cart([Order(10.0, 2, True, "book"),
             Order(5.5, 4, True, "food")])
print(cart.discount_by_category({"book": 0.5}))
'''

if __name__ == "__main__":
    results = run_batch(DLL, CASES)
    bad = 0
    for r in results:
        status = "OK" if r["exitCode"] == 0 else "FAIL"
        if r["exitCode"] != 0:
            bad += 1
        print("[%s] %s" % (status, r["id"]))
        print(r["output"], end="")
        if r["error"]:
            print("  ERROR:", r["error"].strip()[:200])
    print("bad:", bad)
