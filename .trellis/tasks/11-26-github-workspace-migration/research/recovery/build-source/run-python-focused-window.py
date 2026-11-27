import json
import os
from pathlib import Path
import shutil
import subprocess
import time

root = Path(__file__).resolve().parent.parent
os.chdir(root)
limit = time.monotonic() + 170
report = {'kind': 'python-focused-host-window', 'steps': [], 'deviceGatePassed': False}
current = None
exit_code = 1
env = os.environ.copy()
env['QFLI_PY_DEBUG_TEST_LIBRARY'] = str(root / 'build/qfli_py_ffi-debugger-stable.dll')
env['QFLI_PYTHON_TEST_LIBRARY'] = str(root / 'build/verification/python-module-foundation.dll')
commands = [
    ('format', ['dart', 'format', 'lib/python_debugger.dart', 'lib/python_debugger_ffi.dart', 'lib/python_native_library.dart', 'test/python_debugger_test.dart', 'test/python_debugger_native_test.dart', 'tool/python_content_ohos_audit.dart', 'test/python_content_audit_test.dart']),
    ('tests', ['flutter', 'test', '--no-pub', '--concurrency=1', '--reporter', 'expanded', '--timeout', '20s', 'test/python_debugger_test.dart', 'test/python_debugger_native_test.dart', 'test/python_content_audit_test.dart']),
    ('analyze', ['flutter', 'analyze', '--no-pub', 'lib/python_debugger.dart', 'lib/python_debugger_ffi.dart', 'lib/python_native_library.dart', 'test/python_debugger_test.dart', 'test/python_debugger_native_test.dart', 'tool/python_content_ohos_audit.dart', 'test/python_content_audit_test.dart']),
]
started = time.monotonic()
try:
    for name, arguments in commands:
        executable = shutil.which(arguments[0])
        if not executable:
            raise RuntimeError('Missing executable: ' + arguments[0])
        arguments[0] = executable
        log = root / 'build' / ('python-current-focused-' + name + '.log')
        row = {'name': name, 'arguments': arguments, 'log': str(log)}
        report['steps'].append(row)
        with log.open('w', encoding='utf-8') as output:
            current = subprocess.Popen(arguments, env=env, stdin=subprocess.DEVNULL,
                stdout=output, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0)
            row['pid'] = current.pid
            print(json.dumps({'running': name, 'pid': current.pid, 'log': str(log)}), flush=True)
            try:
                row['exitCode'] = current.wait(timeout=max(1, limit - time.monotonic()))
            except subprocess.TimeoutExpired:
                row['timedOut'] = True
                if os.name == 'nt':
                    subprocess.run(['taskkill', '/PID', str(current.pid), '/T', '/F'], capture_output=True, timeout=15)
                else:
                    current.kill()
                row['exitCode'] = current.wait(timeout=10)
        print(json.dumps({'finished': name, 'exitCode': row['exitCode']}), flush=True)
        if row['exitCode'] != 0:
            exit_code = row['exitCode']
            break
    else:
        exit_code = 0
except Exception as error:
    report['error'] = repr(error)
finally:
    report['exitCode'] = exit_code
    report['elapsedSeconds'] = round(time.monotonic() - started, 3)
    report['processTerminal'] = current is None or current.poll() is not None
    path = root / 'build/python-current-focused-window.json'
    path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    message = root / 'build/python-current-focused-release.txt'
    summary = json.dumps(report, separators=(',', ':'))
    if report['processTerminal']:
        text = 'Python245 focused host window TERMINAL and RELEASES NOW to Java266, then existing Dart/Note/main queue. No native/HAP/device action. Result: ' + summary
    else:
        text = 'Python245 host wrapper cleanup is NOT terminal; live own PID requires follow-up, no release claim: ' + summary
    message.write_text(text, encoding='utf-8')
    print(text, flush=True)
    try:
        subprocess.run([shutil.which('trellis'), 'channel', 'send', 'qfli-core-release-sync', '--scope', 'global', '--as', 'python-offline-1022', '--text-file', str(message)], timeout=15, check=True)
    except Exception as error:
        print('Channel release publication failed: ' + repr(error), flush=True)
raise SystemExit(exit_code)
