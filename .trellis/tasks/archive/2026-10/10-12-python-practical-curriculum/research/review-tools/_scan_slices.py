import re, sys
from pathlib import Path
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
sys.stdout.reconfigure(encoding="utf-8")

# find all step/negative-step slices in code AND answers
pat = re.compile(r"\[[^\]\n]*:[^\]\n]*:[^\]\n]*\]")
for f in sorted(Path(r"D:\MyNewProjects\qfli_studio_core\tool\python_content").glob("*.dart")):
    if f.name == "python_topic.dart":
        continue
    for b in E.split_topics(f.read_text(encoding="utf-8")):
        t = E.parse_topic(b)
        if not t:
            continue
        for label, text in [("code", t["code"])] + [(f"task{i}", x["answer"]) for i, x in enumerate(t["tasks"])]:
            for m in pat.finditer(text):
                frag = m.group(0)
                # only step slices (two colons) or negative index slices
                if frag.count(":") >= 2 or "::-1" in frag:
                    print(f"[{t['id']}] {label}: {frag!r}")
