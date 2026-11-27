import sys, re
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
s = Path(r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\advanced\python_topics_advanced.dart").read_text(encoding="utf-8")
# find the block starting at id 86 and see where parens go unbalanced
i = s.find("id: 86")
start = s.rfind("PythonTopic(", 0, i)
depth = 0
j = start + len("PythonTopic")  # at '('
k = start + len("PythonTopic(") - 1
d = 0
pos = k
while pos < len(s):
    c = s[pos]
    if c == "(":
        d += 1
    elif c == ")":
        d -= 1
        if d == 0:
            break
    pos += 1
print("86 block ends at char", pos, "len", pos - k)
print("=== tail of 86 block (last 300 chars) ===")
print(repr(s[pos-300:pos]))
