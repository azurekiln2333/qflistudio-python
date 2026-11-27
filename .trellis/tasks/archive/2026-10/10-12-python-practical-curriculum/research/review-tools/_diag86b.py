import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
s = Path(r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\advanced\python_topics_advanced.dart").read_text(encoding="utf-8")
i = s.find("id: 86")
start = s.rfind("PythonTopic(", 0, i)
k = start + len("PythonTopic(") - 1
d = 0
# walk and report where a "PythonTopic(" appears while depth > 0 (should be depth 1 sibling boundary)
pos = k
last_topic_pos = None
while pos < len(s):
    if s.startswith("PythonTopic(", pos):
        print(f"nested PythonTopic at char {pos}, depth={d}, ctx={s[pos-60:pos][-60:]!r}")
    c = s[pos]
    if c == "(":
        d += 1
    elif c == ")":
        d -= 1
        if d == 0:
            print("block closes at", pos)
            break
    pos += 1
