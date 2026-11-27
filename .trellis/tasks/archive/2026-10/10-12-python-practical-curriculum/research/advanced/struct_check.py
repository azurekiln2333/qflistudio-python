import re
import collections

src = open('python_topics_advanced.dart', encoding='utf-8').read()
ids = [int(m) for m in re.findall(r'\bid:\s*(\d+)', src)]
titles = re.findall(r"title:\s*'([^']*)'", src)
codes = re.findall(r"code:\s*\n\s*r?'''(.*?)'''", src, re.S)
print('count ids', len(ids), 'min/max', min(ids), max(ids))
print('contiguous 61..120:', ids == list(range(61, 121)))
print('unique titles:', len(set(titles)) == len(titles), len(titles))
print('unique codes:', len(set(codes)) == len(codes), len(codes))
print('all multiline:', all(c.count('\n') >= 1 for c in codes))
print('dup titles:', [t for t, c in collections.Counter(titles).items() if c > 1])
print('first/last:', titles[0], '|', titles[-1])
print('level advanced:', src.count("level: 'advanced'"))
print('cpython:', src.count('PythonRuntime.cpython'))
print('embedded default:', src.count("runtime: PythonRuntime.embedded"))
