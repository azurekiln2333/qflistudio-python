import re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
sys.stdout.reconfigure(encoding="utf-8")

s = Path(r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\advanced\python_topics_advanced.dart").read_text(encoding="utf-8")
topics = {}
for b in E.split_topics(s):
    t = E.parse_topic(b)
    if t:
        topics.setdefault(t["id"], []).append(t)

print("count:", len(topics), "dups:", [k for k, v in topics.items() if len(v) > 1])

# print title + prompts + answers for a given id
for tid in [86, 98, 100, 101, 115, 116]:
    if tid not in topics:
        continue
    t = topics[tid][0]
    print("=" * 30, tid, t["title"])
    for i, task in enumerate(t["tasks"]):
        print(f"  Q{i}: {task['prompt']}")
        print(f"  A{i}: {task['answer'].replace(chr(10), ' | ')}")
