import re
p = re.compile(r"(\d+)")
try:
    m = p.match("abc123")
    print("pattern.match None:", m is None)
except AttributeError as e:
    print("pattern.match AttributeError:", e)
try:
    m2 = re.compile(r"\d+").match("123abc")
    print("match:", m2.group(0) if m2 else None)
except Exception as e:
    print("err", type(e).__name__, e)
try:
    print("re.match:", re.match(r"\d", "9"))
except Exception as e:
    print("re.match err", type(e).__name__, e)
for name in ("match", "search", "findall", "split", "sub", "compile"):
    print(name, hasattr(re, name))
