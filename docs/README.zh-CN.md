# QFLIPyFlow
[English](../README.md) | 简体中文 | [繁體中文](README.zh-TW.md)

QFLIPyFlow 是面向学习者的离线 Python 编辑器。
它使用 MicroPython，一种运行 Python 代码的精简引擎。

## 功能

- 管理本地 Python 项目与文件。
- 编辑代码时查看未保存内容的诊断。
- 运行和停止程序，查看输出、错误与退出码。
- 检查语法，无需运行代码。
- 把代码编译为 MicroPython 可运行的 `.mpy` 字节码。
- 浏览内置模块与随包模块目录。
- 从本地源码安装和删除项目包。
- 在内置终端运行项目脚本。

## 支持平台

- 移动端：Android、鸿蒙（OHOS）和 iOS。
- 桌面端：Windows、Linux 和 macOS。

## 快速上手

1. 用 Python 模板创建本地项目。
2. 将代码保存为 `main.py`。
3. 在 Python 工具中选择项目和入口文件。
4. 检查文件的语法。
5. 运行程序，查看输出和退出码。

## 隐私与权限

应用离线运行，鸿蒙版不申请联网权限。
鸿蒙版申请在使用期间读取剪贴板的权限。

## 使用限制

- 不支持 CPython、pip 或 CPython C 扩展。
  不提供完整的 CPython 标准库。
- 不支持交互式输入或交互式控制台。
  标准输入来自项目根目录的 `input.txt`。
- 不实时显示输出，程序结束后才显示输出。
- 终端不支持 `-m`、`-c` 等选项或额外的脚本参数。
- 停止操作不能中断任意阻塞式原生输入输出。
  停止操作在解释器循环和受支持的休眠中生效。

## 相关项目

- [QFLIStudio](https://github.com/azurekiln2333/qflistudio-next)
- [Lua 应用 QFLIScript](https://github.com/azurekiln2333/qflistudio-lua)
- [QFLIStudio Core](https://github.com/azurekiln2333/qflistudio-core)

## 许可证

[GNU 通用公共许可证第 3 版](../LICENSE)。
第三方组件保留各自的许可证。
参见 [MicroPython](../native/LICENSE-MicroPython) 与[随包模块](../assets/python_stdlib/PROVENANCE.md)。

开发者文档：[docs/development.md](development.md)
