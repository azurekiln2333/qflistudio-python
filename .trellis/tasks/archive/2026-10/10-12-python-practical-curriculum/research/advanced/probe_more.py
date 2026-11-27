def f():
    "hello doc"
    return 1

try:
    print("fdoc", f.__doc__)
except AttributeError:
    print("no __doc__ on user func")

import json
try:
    print(json.dumps({"b": 1, "a": 2}, sort_keys=True))
except TypeError as e:
    print("json sort_keys TypeError")
except Exception as e:
    print("json err", type(e).__name__)
print(json.dumps({"b": 1, "a": 2}))
print("strip:", "--a-b--".strip("-"))


def slugify(text):
    safe = []
    for ch in text.lower():
        if ch.isalnum():
            safe.append(ch)
        else:
            safe.append("-")
    joined = "".join(safe)
    while "--" in joined:
        joined = joined.replace("--", "-")
    return joined.strip("-")


print(slugify("Hello, World!"))
print(slugify("  A--B  "))
