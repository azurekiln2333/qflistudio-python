import re

tw = open("README.zh-TW.md", encoding="utf-8").read()

# Simplified word forms that must NOT appear in a Traditional document.
simplified_words = [
    "简体", "繁体", "网络", "设备", "驱动", "执行", "检查", "验证", "错误",
    "删除", "创建", "显示", "保存", "修改", "模块", "编译", "解释", "终端",
    "字节", "源码", "内嵌", "离线", "平台", "转接", "移植", "生命", "周期",
    "取消", "阶段", "调试", "断点", "调用", "堆栈", "变量", "快照", "结束",
    "标准", "输出", "主机", "模拟", "签章", "建置", "限制", "政策", "权限",
    "清单", "交易", "回复", "摘要", "授权", "条款", "范围", "应用", "装置",
    "项目", "档案", "文件", "函式库", "扩充", "实现", "开发", "环境", "运行",
    "设置", "构建", "日志", "验证状态", "工程", "关联", "无需", "并且",
]
found = [w for w in simplified_words if w in tw]
print("simplified word leakage:", found if found else "none")

# nav line must use Traditional label for the Simplified edition
print("nav line:", tw.splitlines()[2])
print("uses 簡體中文 label:", "簡體中文" in tw)
