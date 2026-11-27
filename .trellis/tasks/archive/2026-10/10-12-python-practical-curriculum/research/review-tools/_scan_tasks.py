import re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
s = Path(r"D:\MyNewProjects\qfli_studio_core\tool\python_content\python_topics_advanced.dart").read_text(encoding="utf-8")

# Split topics by id.
parts = re.split(r"\n  PythonTopic\(", s)
issues = []
for p in parts:
    m = re.search(r"id:\s*(\d+)", p)
    if not m:
        continue
    tid = int(m.group(1))
    # collect PythonTask blocks
    for tm in re.finditer(r"PythonTask\((.*?)\n      \),", p, re.S):
        block = tm.group(1)
        pm = re.search(r"prompt:\s*((?:'(?:[^'\\]|\\.)*'\s*)+)", block)
        am = re.search(r"answer:\s*((?:'(?:[^'\\]|\\.)*'\s*)+)", block)
        prompt = "".join(re.findall(r"'((?:[^'\\]|\\.)*)'", pm.group(1))) if pm else ""
        answer = "".join(re.findall(r"'((?:[^'\\]|\\.)*)'", am.group(1))) if am else ""
        # stub detection: answer has pass with no return/effect, or is prose, or empty
        flat = answer.replace("\n", " ").strip()
        if not answer.strip():
            issues.append((tid, "empty-answer", prompt[:40]))
        elif re.search(r":\s*pass\s*$", answer.strip()) or answer.strip().endswith("pass"):
            issues.append((tid, "stub-pass-answer", prompt[:40] + " | " + flat[:60]))
        elif "。" in answer and "def " not in answer and "print" not in answer and "=" not in answer:
            issues.append((tid, "prose-answer", flat[:70]))
        # answer referencing undefined helper (crude)
        print(f"[{tid}] Q: {prompt[:46]}")
        print(f"      A: {flat[:90]}")

print("\n=== flagged ===")
for t in issues:
    print(t)
