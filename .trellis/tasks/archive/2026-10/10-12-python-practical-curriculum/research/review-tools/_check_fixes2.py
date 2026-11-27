import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
core = Path(r"D:\MyNewProjects\qfli_studio_core")
tut = json.loads((core / "assets/content/tutorials.json").read_text(encoding="utf-8"))
tp = {e["id"]: e for e in tut["entries"] if e.get("language") == "python"}

for n, label in [(116, "Cart discount_by_category"), (66, "make_dataclass2"), (84, "merge_sort_counted"),
                 (76, "validate_non_negative"), (77, "square_then_inc")]:
    ls = tp[f"python-tutorial-{n:03d}"]["lessons"][0]
    print("=" * 30, n)
    for i, ex in enumerate(ls.get("exercises", [])):
        print(f"  Q{i}: {ex['prompt']}")
        print(f"  H{i}: {ex.get('hint')}")
        print(f"  A{i}: {ex['answer'].replace(chr(10), ' | ')}")
    print()

# re wording in 113
ls = tp["python-tutorial-113"]["lessons"][0]
t = tp["python-tutorial-113"]
print("=== 113 title:", t["title"])
print("summary:", t["summary"])
print("explain:", ls["explain"][:300])
print("pitfalls:", ls.get("pitfalls"))
