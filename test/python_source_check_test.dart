import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path/path.dart' as p;
import 'package:qfli_python/python_runner.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('qfli_py/native');
  const channelRunner = PythonProgramRunner(
    transport: PythonNativeTransport.methodChannel,
  );
  late Directory project;

  setUp(() {
    project = Directory.systemTemp.createTempSync('python_source_check_');
  });

  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null);
    project.deleteSync(recursive: true);
  });

  test(
    'checks the exact unsaved buffer without creating the entry file',
    () async {
      final entry = p.join(project.path, 'new.py');
      const source = '# 😀\r\nprint("unsaved")\r\n';
      final methods = <String>[];
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(channel, (call) async {
            methods.add(call.method);
            if (call.method == 'available') {
              return {'available': true, 'version': 'actual-test-backend'};
            }
            expect(call.method, 'checkSyntax');
            expect(call.arguments, {
              'source': source,
              'stdin': '',
              'heapKb': PythonProgramRunner.defaultHeapKb,
              'projectPath': project.path,
              'entryFile': entry,
            });
            return {'exitCode': 0, 'output': '', 'error': null};
          });

      final result = await channelRunner.checkSource(
        projectPath: project.path,
        entryFile: entry,
        source: source,
      );

      expect(result.success, isTrue);
      expect(result.version, 'actual-test-backend');
      expect(methods, ['available', 'checkSyntax']);
      expect(project.listSync(), isEmpty);
    },
  );

  test('accepts a project-root alias and preserves native caller paths', () async {
    final alias = Link(
      p.join(project.parent.path, '${p.basename(project.path)}_root_alias'),
    );
    try {
      alias.createSync(project.path);
    } on FileSystemException {
      markTestSkipped('Host does not permit creating filesystem symlinks.');
      return;
    } on UnsupportedError {
      markTestSkipped('Host does not permit creating filesystem symlinks.');
      return;
    }
    addTearDown(() {
      if (alias.existsSync()) {
        alias.deleteSync();
      }
    });

    final entry = p.join(project.path, '未保存😀.py');
    const source = '# 😀\r\nprint("alias")\r\n';
    final calls = <String>[];
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      calls.add(call.method);
      if (call.method == 'available') {
        return {'available': true, 'version': 'alias-backend'};
      }
      expect(call.method, 'checkSyntax');
      final arguments = call.arguments as Map;
      expect(arguments['projectPath'], alias.path);
      expect(arguments['entryFile'], entry);
      expect(arguments['source'], source);
      return {'exitCode': 0, 'output': '', 'error': null};
    });

    final result = await channelRunner.checkSource(
      projectPath: alias.path,
      entryFile: entry,
      source: source,
    );

    expect(result.success, isTrue);
    expect(result.version, 'alias-backend');
    expect(calls, ['available', 'checkSyntax']);
    expect(File(entry).existsSync(), isFalse);
  });

  test('accepts an entry alias with missing unsaved descendants', () async {
    final target = Directory(p.join(project.path, 'real_src'))..createSync();
    final alias = Link(p.join(project.path, 'src_alias'));
    try {
      alias.createSync(target.path);
    } on FileSystemException {
      markTestSkipped('Host does not permit creating filesystem symlinks.');
      return;
    } on UnsupportedError {
      markTestSkipped('Host does not permit creating filesystem symlinks.');
      return;
    }
    addTearDown(() {
      if (alias.existsSync()) {
        alias.deleteSync();
      }
    });

    final entry = p.join(alias.path, 'nested', 'new.py');
    const source = '# 😀\r\nprint("nested alias")\r\n';
    final calls = <String>[];
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      calls.add(call.method);
      if (call.method == 'available') {
        return {'available': true, 'version': 'entry-alias-backend'};
      }
      expect(call.method, 'checkSyntax');
      final arguments = call.arguments as Map;
      expect(arguments['projectPath'], project.path);
      expect(arguments['entryFile'], entry);
      expect(arguments['source'], source);
      return {'exitCode': 0, 'output': '', 'error': null};
    });

    final result = await channelRunner.checkSource(
      projectPath: project.path,
      entryFile: entry,
      source: source,
    );

    expect(result.success, isTrue);
    expect(result.version, 'entry-alias-backend');
    expect(calls, ['available', 'checkSyntax']);
    expect(File(entry).existsSync(), isFalse);
    expect(File(p.join(target.path, 'nested', 'new.py')).existsSync(), isFalse);
  });

  test(
    'accepts nested unsaved entries without creating parent directories',
    () async {
      final entry = p.join(project.path, 'nested', 'deeper', 'new.py');
      const source = '# 😀\r\nprint("nested")\r\n';
      final calls = <String>[];
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(channel, (call) async {
        calls.add(call.method);
        if (call.method == 'available') {
          return {'available': true, 'version': 'nested-backend'};
        }
        expect(call.method, 'checkSyntax');
        final arguments = call.arguments as Map;
        expect(arguments['projectPath'], project.path);
        expect(arguments['entryFile'], entry);
        expect(arguments['source'], source);
        return {'exitCode': 0, 'output': '', 'error': null};
      });

      final result = await channelRunner.checkSource(
        projectPath: project.path,
        entryFile: entry,
        source: source,
      );

      expect(result.success, isTrue);
      expect(result.version, 'nested-backend');
      expect(calls, ['available', 'checkSyntax']);
      expect(File(entry).existsSync(), isFalse);
      expect(Directory(p.join(project.path, 'nested')).existsSync(), isFalse);
    },
  );

  test('rejects a sibling path that only shares the project prefix', () async {
    final sibling = Directory('${project.path}_sibling')..createSync();
    addTearDown(() {
      if (sibling.existsSync()) {
        sibling.deleteSync(recursive: true);
      }
    });
    var called = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      called = true;
      return {'available': true};
    });

    final result = await channelRunner.checkSource(
      projectPath: project.path,
      entryFile: p.join(sibling.path, 'main.py'),
      source: 'print(1)',
    );

    expect(result.success, isFalse);
    expect(result.error, isNotEmpty);
    expect(called, isFalse);
  });

  test('rejects an outward symlink before invoking the VM', () async {
    final outside = Directory(
      p.join(project.parent.path, '${p.basename(project.path)}_outside'),
    )..createSync();
    addTearDown(() {
      if (outside.existsSync()) {
        outside.deleteSync(recursive: true);
      }
    });
    final outward = Link(p.join(project.path, 'outward'));
    try {
      outward.createSync(outside.path);
    } on FileSystemException {
      markTestSkipped('Host does not permit creating filesystem symlinks.');
      return;
    } on UnsupportedError {
      markTestSkipped('Host does not permit creating filesystem symlinks.');
      return;
    }
    addTearDown(() {
      if (outward.existsSync()) {
        outward.deleteSync();
      }
    });

    var called = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      called = true;
      return {'available': true};
    });
    final result = await channelRunner.checkSource(
      projectPath: project.path,
      entryFile: p.join(outward.path, 'main.py'),
      source: 'print(1)',
    );

    expect(result.success, isFalse);
    expect(result.error, isNotEmpty);
    expect(called, isFalse);
  });

  test('fails closed when an entry path contains a dangling symlink', () async {
    final dangling = Link(p.join(project.path, 'dangling'));
    final missingTarget = p.join(
      project.parent.path,
      '${p.basename(project.path)}_missing_target',
    );
    try {
      dangling.createSync(missingTarget);
    } on FileSystemException {
      markTestSkipped('Host does not permit creating filesystem symlinks.');
      return;
    } on UnsupportedError {
      markTestSkipped('Host does not permit creating filesystem symlinks.');
      return;
    }
    addTearDown(() {
      if (dangling.existsSync()) {
        dangling.deleteSync();
      }
    });

    var called = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      called = true;
      return {'available': true};
    });
    final result = await channelRunner.checkSource(
      projectPath: project.path,
      entryFile: p.join(dangling.path, 'main.py'),
      source: 'print(1)',
    );

    expect(result.success, isFalse);
    expect(result.error, isNotEmpty);
    expect(called, isFalse);
  });

  test('fails closed for a missing root or a file used as a parent', () async {
    final fileParent = File(p.join(project.path, 'not_a_directory'))
      ..writeAsStringSync('sentinel');
    final missingRoot = p.join(project.path, 'missing_root');
    var called = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      called = true;
      return {'available': true};
    });

    for (final paths in [
      (root: missingRoot, entry: p.join(missingRoot, 'main.py')),
      (root: project.path, entry: p.join(fileParent.path, 'main.py')),
    ]) {
      final result = await channelRunner.checkSource(
        projectPath: paths.root,
        entryFile: paths.entry,
        source: 'print(1)',
      );
      expect(result.success, isFalse);
      expect(result.error, isNotEmpty);
    }
    expect(called, isFalse);
    expect(fileParent.readAsStringSync(), 'sentinel');
  });

  test('saved syntax checking delegates the actual disk contents', () async {
    final entry = File(p.join(project.path, 'main.py'))
      ..writeAsStringSync('print("saved")\n');
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
          if (call.method == 'available') return {'available': true};
          expect((call.arguments as Map)['source'], entry.readAsStringSync());
          return {'exitCode': 0, 'error': ''};
        });
    expect(
      (await channelRunner.checkSyntax(
        projectPath: project.path,
        entryFile: entry.path,
      )).success,
      isTrue,
    );
  });

  test('refuses foreign paths and bytecode before invoking the VM', () async {
    var called = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
          called = true;
          return {'available': true};
        });
    for (final path in [
      p.join(p.dirname(project.path), 'foreign.py'),
      p.join(project.path, 'main.mpy'),
    ]) {
      final result = await channelRunner.checkSource(
        projectPath: project.path,
        entryFile: path,
        source: 'print(1)',
      );
      expect(result.success, isFalse);
      expect(result.error, isNotEmpty);
    }
    expect(called, isFalse);
  });

  test('an invalid backend response cannot report clean syntax', () async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
          return call.method == 'available'
              ? {'available': true}
              : {'error': ''};
        });
    final result = await channelRunner.checkSource(
      projectPath: project.path,
      entryFile: p.join(project.path, 'main.py'),
      source: 'print(1)',
    );
    expect(result.success, isFalse);
    expect(result.error, isNotEmpty);
  });

  final library = p.absolute('native/build/windows/qfli_py_ffi.dll');
  final nativeAvailable = Platform.isWindows && File(library).existsSync();
  test(
    'real compiler checks unsaved source without running any side effect',
    () async {
      final entry = File(p.join(project.path, 'main.py'))
        ..writeAsStringSync('saved sentinel\n');
      final runner = PythonProgramRunner(
        transport: PythonNativeTransport.ffi,
        libraryPath: library,
      );
      final result = await runner.checkSource(
        projectPath: project.path,
        entryFile: entry.path,
        source:
            'open("side_effect.txt", "w").write("bad")\n'
            'print(input())\nimport module_that_does_not_exist\n',
      );
      expect(result.success, isTrue);
      expect(entry.readAsStringSync(), 'saved sentinel\n');
      expect(
        File(p.join(project.path, 'side_effect.txt')).existsSync(),
        isFalse,
      );
      expect(Directory(p.join(project.path, '.qfli')).existsSync(), isFalse);
    },
    skip: !nativeAvailable,
  );

  test(
    'real compiler diagnoses unsaved failure and recovers for valid text',
    () async {
      final runner = PythonProgramRunner(
        transport: PythonNativeTransport.ffi,
        libraryPath: library,
      );
      final entry = p.join(project.path, 'unsaved.py');
      final invalid = await runner.checkSource(
        projectPath: project.path,
        entryFile: entry,
        source: '# 😀\r\nif True\r\n    print(1)\r\n',
      );
      expect(invalid.success, isFalse);
      expect(invalid.error, contains('SyntaxError'));
      expect(invalid.error, contains('line 2'));
      expect(
        (await runner.checkSource(
          projectPath: project.path,
          entryFile: entry,
          source: 'print(42)\n',
        )).success,
        isTrue,
      );
      expect(File(entry).existsSync(), isFalse);
    },
    skip: !nativeAvailable,
  );
}
