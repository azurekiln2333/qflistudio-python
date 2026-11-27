def f():
    return 1

print("has name", hasattr(f, "__name__"), getattr(f, "__name__", "?"))
try:
    f.__name__ = "g"
    print("set ok", f.__name__)
except AttributeError as e:
    print("set failed", e)
try:
    f.cache = {}
    print("attr ok", f.cache)
except AttributeError as e:
    print("attr failed", e)
try:
    f.calls = 0
    f.calls += 1
    print("calls", f.calls)
except AttributeError as e:
    print("calls failed", e)

print("--- pipeline ---")


def parse(lines):
    for line in lines:
        parts = line.split()
        if len(parts) == 3:
            yield (parts[0], int(parts[1]), float(parts[2]))


def keep(pred):
    def stage(src):
        for item in src:
            if pred(item):
                yield item
    return stage


logs = ["GET /a 200 0.12", "GET /c 200 0.85"]
s = parse(logs)
print(list(s))
ok = keep(lambda r: 200 <= r[1] < 300)
print(list(ok(parse(logs))))
slow = keep(lambda r: r[2] > 0.5)
print(list(slow(ok(parse(logs)))))
