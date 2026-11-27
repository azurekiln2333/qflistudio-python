import json, sys, re
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
core = Path(r"D:\MyNewProjects\qfli_studio_core")
tut = json.loads((core / "assets/content/tutorials.json").read_text(encoding="utf-8"))
ex = json.loads((core / "assets/content/examples.json").read_text(encoding="utf-8"))
tp = {e["id"]: e for e in tut["entries"] if e.get("language") == "python"}
xp = {e["id"]: e for e in ex["entries"] if e.get("language") == "python"}
CJK = re.compile(r"[\u4e00-\u9fff]")

for tid in ["python-tutorial-052", "python-tutorial-057"]:
    t = tp[tid]
    ls = t["lessons"][0]
    print("=" * 30, tid, t["title"])
    print("explain:", ls["explain"][:200])
    print("code:", repr(ls["code"][:300]))
    print("output:", repr(ls["output"][:120]))
    print()
for eid in ["python-example-052", "python-example-057"]:
    e = xp[eid]
    print("=" * 30, eid)
    print("code:", repr(e["code"][:300]))
    print("expectedOutput:", repr(e["expectedOutput"][:120]))
    print()
for tid in ["python-tutorial-011", "python-tutorial-018", "python-tutorial-049"]:
    ls = tp[tid]["lessons"][0]
    n = len(CJK.findall(ls["explain"]))
    print(f"{tid}: CJK={n} explain={ls['explain']!r}")
