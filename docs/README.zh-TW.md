# QFLIPyFlow
[English](../README.md) | [简体中文](README.zh-CN.md) | 繁體中文

QFLIPyFlow 是面向學習者的離線 Python 編輯器。
它使用 MicroPython，一種執行 Python 程式碼的精簡引擎。

## 功能

- 管理本機 Python 專案與檔案。
- 編輯程式碼時查看未儲存內容的診斷。
- 執行和停止程式，查看輸出、錯誤與結束碼。
- 檢查語法，無需執行程式碼。
- 將程式碼編譯為 MicroPython 可執行的 `.mpy` 位元組碼。
- 瀏覽內建模組與隨附模組目錄。
- 從本機原始碼安裝和移除專案套件。
- 在內建終端機執行專案指令碼。

## 支援平台

- 行動裝置：Android、鴻蒙（OHOS）和 iOS。
- 桌面：Windows、Linux 和 macOS。

## 快速上手

1. 使用 Python 範本建立本機專案。
2. 將程式碼儲存為 `main.py`。
3. 在 Python 工具中選擇專案和進入點檔案。
4. 檢查檔案的語法。
5. 執行程式，查看輸出和結束碼。

## 隱私與權限

應用程式離線運作，鴻蒙版不申請連網權限。
鴻蒙版申請在使用期間讀取剪貼簿的權限。

## 使用限制

- 不支援 CPython、pip 或 CPython C 擴充。
  不提供完整的 CPython 標準函式庫。
- 不支援互動式輸入或互動式主控台。
  標準輸入來自專案根目錄的 `input.txt`。
- 不即時顯示輸出，程式結束後才顯示輸出。
- 終端機不支援 `-m`、`-c` 等選項或額外的指令碼參數。
- 停止操作無法中斷任意阻塞式原生輸入輸出。
  停止操作在解譯器迴圈和受支援的休眠中生效。

## 相關專案

- [QFLIStudio](https://github.com/azurekiln2333/qflistudio-next)
- [Lua 應用程式 QFLIScript](https://github.com/azurekiln2333/qflistudio-lua)
- [QFLIStudio Core](https://github.com/azurekiln2333/qflistudio-core)

## 授權條款

[GNU 通用公共授權條款第 3 版](../LICENSE)。
第三方元件保留各自的授權條款。
參見 [MicroPython](../native/LICENSE-MicroPython) 與[隨附模組](../assets/python_stdlib/PROVENANCE.md)。

開發者文件：[docs/development.md](development.md)
