import sys, re
from pathlib import Path
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
sys.stdout.reconfigure(encoding="utf-8")
s = Path(r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\advanced\python_topics_advanced.dart").read_text(encoding="utf-8")
blocks = E.split_topics(s)
print("blocks:", len(blocks))
for idx, b in enumerate(blocks):
    ids = re.findall(r"\bid:\s*(\d+)", b)
    # count PythonTask occurrences
    nt = b.count("PythonTask(")
    print(idx, "first-id", ids[0] if ids else None, "n_ids", len(ids), "n_tasks", nt, "len", len(b))
