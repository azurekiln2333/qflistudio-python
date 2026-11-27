python_runner.dart 用它做路径处理（p.extension / p.basename / p.join）。
不显式声明的话 flutter analyze 会报 depend_on_referenced_packages——
只是靠传递依赖拿到了包，哪天上游不带了就编不过。
test 需要 re_editor 的编辑器类型。
path override 仍指向 vendored 0.10.0，lock 不选网络版本。
