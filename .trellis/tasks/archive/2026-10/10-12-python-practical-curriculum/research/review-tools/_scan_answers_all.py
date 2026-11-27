import re, sys, subprocess, tempfile
from pathlib import Path
sys.path.insert(0, r"D:\MyNewProjects\qfli_python\.trellis\tasks\10-12-python-practical-curriculum\research\review-tools")
import extract_and_run as E
sys.stdout.reconfigure(encoding="utf-8")

files = sorted(Path(r"D:\MyNewProjects\qfli_studio_core\tool\python_content").glob("*.dart"))
topics = {}
for f in files:
    if f.name in ("python_topic.dart",):
        continue
    for b in E.split_topics(f.read_text(encoding="utf-8")):
        t = E.parse_topic(b)
        if t:
            topics.setdefault(t["id"], []).append((f.name, b, t))

print("topic ids:", sorted(topics))
print("duplicates:", {k: [x[0] for x in v] for k, v in topics.items() if len(v) > 1})

CPY = r"D:\ProgramFiles\Python\Python313\python.exe"
flags = []
for tid in sorted(topics):
    name, b, t = topics[tid][0]
    tasks = t["tasks"]
    if not tasks:
        flags.append((tid, "no-tasks", ""))
    for i, task in enumerate(tasks):
        ans = task["answer"]
        flat = ans.replace("\n", " ").strip()
        if not flat:
            flags.append((tid, f"task{i}-empty", task["prompt"][:40]))
        elif flat.endswith("pass") or re.search(r":\s*pass$", flat):
            flags.append((tid, f"task{i}-stub-pass", task["prompt"][:40]))
        # answer must contain code-ish content
        elif not re.search(r"[=()\[\]:]|print|def |import ", ans):
            flags.append((tid, f"task{i}-prose", flat[:60]))
        # try to exec the answer standalone (best-effort) to catch syntax errors
        try:
            src = ans
            if "class " not in src and "def " not in src and "import" not in src:
                src = "pass\n" + src
            compile(src, "<ans>", "exec")
        except SyntaxError as ex:
            flags.append((tid, f"task{i}-syntax", f"{flat[:50]} | {ex.msg}"))

print("\n=== answer flags ===")
for x in flags:
    print(x)
print(f"\ntotal tasks checked for {len(topics)} topics; flags={len(flags)}")
