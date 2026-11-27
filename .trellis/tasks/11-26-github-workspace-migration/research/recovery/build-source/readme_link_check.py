import re, os, sys

files = ["README.md", "README.zh-TW.md", "README.en.md"]
ok = True
for f in files:
    text = open(f, encoding="utf-8").read()
    links = re.findall(r"\[[^\]]*\]\(([^)]+)\)", text)
    missing = [l for l in links if not l.startswith("http") and not os.path.exists(l.split("#")[0])]
    inline = re.findall(r"`([^`]+)`", text)
    missing_inline = []
    for p in inline:
        parts = p.split()
        if not parts:
            continue
        head = parts[0]
        if head.endswith((".md", ".dart", ".py", ".json", ".cjs", ".ps1", ".so", ".h")):
            if not os.path.exists(head):
                missing_inline.append(head)
        elif head.endswith("/"):
            if not os.path.isdir(head):
                missing_inline.append(head)
    print(f"{f}: links={links}")
    print(f"{f}: missing_links={missing}")
    print(f"{f}: missing_inline={missing_inline}")
    if missing or missing_inline:
        ok = False

# cross-version fact anchors
anchors = ["1.24.1", "ecfdd5d", "46", "34/34", "65/65", "4096", "2 MiB", "16 MiB",
           "10 ", "17 ", "16 KiB", "2026-10-01", "2026-10-15", "27.0.12077973",
           "com.azurekiln.qfli.pyflow", "arm64-v8a"]
for f in files:
    text = open(f, encoding="utf-8").read()
    miss = [a for a in anchors if a not in text]
    print(f"{f}: missing_anchors={miss}")

# simplified-character leakage in zh-TW (common simplified-only chars)
simp = set("简体内网络设备驱动执行检查验证错误删除创建设置显示保存修改模块化编译解释器终端字节码源码内嵌离线平台转接移植层生命周期取消阶段调试断点调用堆栈变量快照结束码标准输出错误主机模拟器签章建置限制政策权限清单交易回复摘要授权条款范围应用装置项目档案文件函式库扩充函式库")
tw = open("README.zh-TW.md", encoding="utf-8").read()
leaks = sorted({c for c in tw if c in simp})
print("zh-TW simplified-char leakage:", "".join(leaks))

sys.exit(0 if ok else 1)
