import sys, re
from pathlib import Path
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import importlib, extract_and_run as E
importlib.reload(E)
sys.stdout.reconfigure(encoding="utf-8")
for path in [
    r"D:\MyNewProjects\qfli_studio_core\tool\python_content\topics_basics.dart",
    r"D:\MyNewProjects\qfli_studio_core\tool\python_content\topics_containers_functions.dart",
    r"D:\MyNewProjects\qfli_studio_core\tool\python_content\topics_modules_oop.dart",
    r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\advanced\python_topics_advanced.dart",
]:
    s = Path(path).read_text(encoding="utf-8")
    blocks = E.split_topics(s)
    ids = [E.parse_topic(b)["id"] for b in blocks if E.parse_topic(b)]
    tasks = sum(len(E.parse_topic(b)["tasks"]) for b in blocks if E.parse_topic(b))
    print(Path(path).name, "blocks", len(blocks), "ids", ids[0] if ids else None, "..", ids[-1] if ids else None, "n_tasks", tasks, "dups", len(ids) != len(set(ids)))
