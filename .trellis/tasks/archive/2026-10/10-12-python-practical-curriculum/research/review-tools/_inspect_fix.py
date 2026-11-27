import sys
from pathlib import Path
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
sys.stdout.reconfigure(encoding="utf-8")

files = [Path(r"D:\MyNewProjects\qfli_studio_core\tool\python_content") / n for n in
         ["topics_containers_functions.dart", "python_topics_advanced.dart"]]
topics = {}
for f in files:
    for b in E.split_topics(f.read_text(encoding="utf-8")):
        t = E.parse_topic(b)
        if t and t["id"] not in topics:
            topics[t["id"]] = t

for tid in [66, 70, 74, 75, 76, 77, 84, 100, 105, 116]:
    t = topics.get(tid)
    if not t:
        continue
    print("=" * 34, tid, t["title"])
    print("code (first 400):", t["code"][:400].replace("\n", " | "))
    for i, task in enumerate(t["tasks"]):
        print(f"  Q{i}: {task['prompt']}")
        print(f"  A{i}: {task['answer'].replace(chr(10), ' | ')}")
    print()
