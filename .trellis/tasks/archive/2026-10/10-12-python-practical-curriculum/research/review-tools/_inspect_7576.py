import sys
from pathlib import Path
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
sys.stdout.reconfigure(encoding="utf-8")
s = Path(r"D:\MyNewProjects\qfli_studio_core\tool\python_content\python_topics_advanced.dart").read_text(encoding="utf-8")
for tid in [75, 76, 80, 116]:
    for b in E.split_topics(s):
        t = E.parse_topic(b)
        if t and t["id"] == tid:
            print("=" * 30, tid, t["title"])
            print(t["code"])
            print("--- declared output:", repr(t["output"]))
            print()
