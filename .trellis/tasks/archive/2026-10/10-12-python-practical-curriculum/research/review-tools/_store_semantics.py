import json, sys, subprocess, tempfile, os
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
# Emulate ExampleCodeStore semantics for the refresh-only decision, in plain
# Python, to state the expected behavior precisely. This is documentation-grade,
# not a substitute for a real Dart test.
core = Path(r"D:\MyNewProjects\qfli_studio_core")
ex = json.loads((core / "assets/content/examples.json").read_text(encoding="utf-8"))
new_defaults = {e["id"]: e for e in ex["entries"] if e.get("language") == "python"}
print("new python defaults:", len(new_defaults))

# Simulated persisted _custom: an obsolete built-in python id + a user python id
# + an other-language user id.
persisted = {
    "python-example-999": {"id": "python-example-999", "type": "python", "title": "old built-in", "code": "x", "output": ""},
    "python-user-mine": {"id": "python-user-mine", "type": "python", "title": "my snippet", "code": "print(1)", "output": "1"},
    "dart-user-mine": {"id": "dart-user-mine", "type": "dart", "title": "dart snippet", "code": "void main(){}", "output": ""},
}

# ExampleCodeStore semantics (refresh-only, no migration change):
#   items = defaults overlaid by custom, then custom-only extras.
def items(defaults, custom):
    out = [custom.get(i, d) for i, d in defaults.items()]
    out += [v for k, v in custom.items() if k not in defaults]
    return out

result = items(new_defaults, persisted)
ids = {e["id"] for e in result}
print("python-user-mine kept:", "python-user-mine" in ids)
print("dart-user-mine kept:", "dart-user-mine" in ids)
print("obsolete built-in python-example-999 kept as user record:", "python-example-999" in ids)
print("new 120 defaults present:", all(f"python-example-{n:03d}" in ids for n in range(1, 121)))
print("no old padding shown for surviving ids:",
      result[0]["id"] == "python-example-001" and result[0].get("title") != "old built-in")
