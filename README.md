# QFLIPyFlow
English | [简体中文](docs/README.zh-CN.md) | [繁體中文](docs/README.zh-TW.md)

QFLIPyFlow is an offline Python editor for learners.
It uses MicroPython, a compact engine that runs Python code.

## Features

- Work with local Python projects and files.
- Edit code with diagnostics for unsaved changes.
- Run and stop programs, with output, errors, and exit codes.
- Check syntax without running your code.
- Compile code to `.mpy`, the bytecode format that MicroPython runs.
- Browse the built-in and bundled module catalog.
- Install and remove project packages from local source files.
- Run project scripts in the built-in terminal.

## Platforms

- Mobile: Android, HarmonyOS (OHOS), and iOS.
- Desktop: Windows, Linux, and macOS.

## Getting started

1. Create a local Python project with the Python template.
2. Save your code in `main.py`.
3. Select your project and entry file in Python Tools.
4. Check the file's syntax.
5. Run the program to see its output and exit code.

## Privacy

The app works offline, and the HarmonyOS version does not request internet permission.
HarmonyOS requests clipboard-read permission while the app is in use.

## Not supported

- CPython, pip, CPython C extensions, or the complete CPython standard library.
- Interactive input or an interactive console. Standard input comes from `input.txt` in the project root.
- Live output during execution. Output appears after the program finishes.
- Terminal options such as `-m` and `-c`, or extra script arguments.
- Stopping arbitrary blocking native input/output. Stop works in interpreter loops and supported sleeps.

## Related projects

- [QFLIStudio](https://github.com/azurekiln2333/qflistudio-next)
- [QFLIScript for Lua](https://github.com/azurekiln2333/qflistudio-lua)
- [QFLIStudio Core](https://github.com/azurekiln2333/qflistudio-core)

## License

[GNU General Public License v3.0](LICENSE).
Third-party components retain their own licenses: [MicroPython](native/LICENSE-MicroPython) and [bundled modules](assets/python_stdlib/PROVENANCE.md).

Developer documentation: [docs/development.md](docs/development.md)
