import ast
import json
from pathlib import Path
import re
import textwrap

APP = Path(__file__).resolve().parents[1]
TARGET = APP.parent / 'qfli_studio_core/tool/python_content/python_topics_advanced.dart'
inventory = json.loads((APP / 'build/python-content-advanced-baseline.json').read_text(encoding='utf-8'))
mains = {u['topic']: u for u in inventory['units'] if u['kind'] == 'authored-main'}
tasks = {}
for unit in inventory['units']:
    if unit['kind'] == 'exercise-answer':
        tasks.setdefault(unit['topic'], []).append(unit)
replacements = {}


def clean(s):
    return textwrap.dedent(s).strip() + '\n'


def definitions(n, *names):
    source = mains[n]['code']
    lines = source.splitlines()
    selected = []
    for node in ast.parse(source).body:
        include = isinstance(node, (ast.Import, ast.ImportFrom))
        include |= isinstance(node, (ast.FunctionDef, ast.ClassDef)) and (not names or node.name in names)
        if isinstance(node, ast.Assign):
            include |= any(isinstance(t, ast.Name) and t.id in names for t in node.targets)
        if include:
            start = min([node.lineno] + [d.lineno for d in getattr(node, 'decorator_list', [])])
            selected.append('\n'.join(lines[start - 1:node.end_lineno]))
    return '\n\n\n'.join(selected) + '\n'


def method(n, cls, source, *names):
    context = definitions(n, *(names or (cls,)))
    tree = ast.parse(context)
    class_node = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == cls)
    name = ast.parse(clean(source)).body[0].name
    old = next((node for node in class_node.body if isinstance(node, ast.FunctionDef) and node.name == name), None)
    lines = context.splitlines(keepends=True)
    new_lines = textwrap.indent(clean(source), '    ').splitlines(keepends=True)
    if old:
        lines[old.lineno - 1:old.end_lineno] = new_lines
    else:
        lines[class_node.end_lineno:class_node.end_lineno] = ['\n'] + new_lines
    return ''.join(lines)


RAISES = '''def expect_raises(kind, func, *args):
    try:
        func(*args)
    except kind:
        return
    raise AssertionError("expected " + kind.__name__)
'''


def put(n, index, validation, answer=None, *, prompt=None, hint=None, fixtures=None, output=None):
    if answer is None:
        answer = tasks[n][index - 1]['answer']
    validation = clean(validation)
    if 'expect_raises(' in validation:
        validation = RAISES + '\n' + validation
    replacements[n, index] = dict(answer=clean(answer), validation=validation,
        prompt=prompt, hint=hint, fixtures=fixtures, output=output)


put(61, 1, '''
assert Version(2, 0) >= Version(1, 9)
assert Version(1, 2) >= Version(1, 2)
assert not Version(1, 1) >= Version(1, 2)
expect_raises(TypeError, lambda: Version(1, 2) >= 3)
''', method(61, 'Version', '''
def __ge__(self, other):
    if not isinstance(other, Version):
        return NotImplemented
    return self._key() >= other._key()
'''))
answer = method(61, 'Version', '''
def __le__(self, other):
    if not isinstance(other, Version):
        return NotImplemented
    return self._key() <= other._key()
''')
answer += '''\ndef version_gt(self, other):
    if not isinstance(other, Version):
        return NotImplemented
    return self._key() > other._key()

Version.__gt__ = version_gt
'''
put(61, 2, '''
assert Version(1, 2) <= Version(1, 2)
assert Version(1, 2) <= Version(2, 0)
assert Version(2, 0) > Version(1, 9)
assert not Version(1, 2) > Version(1, 2)
expect_raises(TypeError, lambda: Version(1, 2) > 3)
''', answer)
put(61, 3, '''
assert [v.minor for v in ordered] == [0, 2, 10]
assert [v.minor for v in vs] == [0, 10, 2]
assert sorted([], key=lambda v: v.minor) == []
''', definitions(61, 'Version') + '\nvs = [Version(2, 0), Version(1, 10), Version(1, 2)]\nordered = sorted(vs, key=lambda v: v.minor)\n')

put(62, 1, '''
p = Playlist("test", [])
p.append("A")
p.append("B")
assert list(p) == ["A", "B"] and len(p) == 2
copy = p[:]
copy.append("C")
assert len(p) == 2 and len(copy) == 3
''', method(62, 'Playlist', '''
def append(self, song):
    self._songs.append(song)
'''))
put(62, 2, '''
p = Playlist("test", ["A", "B", "C"])
assert list(p.__reversed__()) == ["C", "B", "A"]
assert list(reversed(p)) == ["C", "B", "A"]
assert list(reversed(Playlist("empty", []))) == []
assert list(p) == ["A", "B", "C"]
''', method(62, 'Playlist', '''
def __reversed__(self):
    return reversed(self._songs)
'''))
put(63, 1, '''
assert abs(Vector(3, 4)) == 5.0
assert abs(Vector(0, 0)) == 0.0
assert abs(Vector(-3, -4)) == 5.0
''', 'import math\n\n' + method(63, 'Vector', '''
def __abs__(self):
    return math.sqrt(self.x * self.x + self.y * self.y)
'''))
put(63, 2, '''
assert Vector(1, 2).dot(Vector(3, 4)) == 11
assert Vector(1, 0).dot(Vector(0, 9)) == 0
assert Vector(-1, 2).dot(Vector(3, -4)) == -11
expect_raises(TypeError, Vector(1, 2).dot, 3)
''', method(63, 'Vector', '''
def dot(self, other):
    if not isinstance(other, Vector):
        raise TypeError("dot needs a Vector")
    return self.x * other.x + self.y * other.y
'''))
put(64, 1, '''
assert has_attributes(Flexible(1, 2))
assert has_attributes(Slotted(1, 2))
assert not has_attributes(3)
''', definitions(64) + '\ndef has_attributes(obj):\n    return hasattr(obj, "__dict__")\n',
    hint='定义完整类并用 hasattr；本应用的 MicroPython 不用 __slots__ 限制实例属性。')
put(64, 2, '''
s = Slotted(1, 2)
s.extra = 9
assert attribute_names(s) == ["extra", "x", "y"]
assert attribute_names(Flexible(0, 0)) == ["x", "y"]
''', definitions(64) + '\ndef attribute_names(instance):\n    return sorted(instance.__dict__)\n')

put(65, 1, '''
electric, petrol = ElectricEngine(100), Engine(80, "petrol")
h = HybridEngine(electric, petrol)
assert h.power == 180
assert h.electric is electric and h.petrol is petrol
assert HybridEngine(ElectricEngine(0), Engine(0, "petrol")).power == 0
''', definitions(65, 'Engine', 'ElectricEngine') + '\n' + tasks[65][0]['answer'])
put(65, 2, '''
car = Car("test", ElectricEngine(100))
assert car.fuel_cost(10) == 1.0
car.upgrade(Engine(80, "汽油"))
assert car.fuel_cost(10) == 7.0 and car.fuel_cost(0) == 0
expect_raises(ValueError, car.fuel_cost, -1)
''', method(65, 'Car', '''
def fuel_cost(self, km):
    if km < 0:
        raise ValueError("distance must be nonnegative")
    rate = 0.1 if self.engine.fuel == "电动" else 0.7
    return km * rate
''', 'Engine', 'ElectricEngine', 'Car'))

put(66, 1, '''
@make_dataclass2("x", ("y", 0))
class Point:
    pass
assert (Point(3).x, Point(3).y) == (3, 0)
assert Point(y=4, x=2).y == 4
assert Point(1, 9).y == 9
expect_raises(TypeError, Point)
expect_raises(TypeError, lambda: Point(1, x=2))
expect_raises(TypeError, lambda: Point(1, z=2))
''', '''
def make_dataclass2(*fields):
    names, defaults = [], {}
    for field in fields:
        name = field[0] if isinstance(field, tuple) else field
        if name in names:
            raise ValueError("duplicate field")
        names.append(name)
        if isinstance(field, tuple):
            if len(field) != 2:
                raise ValueError("field needs name and default")
            defaults[name] = field[1]

    def decorate(cls):
        def initialize(self, *args, **kwargs):
            if len(args) > len(names):
                raise TypeError("too many values")
            values = dict(defaults)
            for i, value in enumerate(args):
                if names[i] in kwargs:
                    raise TypeError("duplicate value")
                values[names[i]] = value
            for name in kwargs:
                if name not in names:
                    raise TypeError("unknown field")
                values[name] = kwargs[name]
            if any(name not in values for name in names):
                raise TypeError("missing field")
            for name in names:
                setattr(self, name, values[name])
        cls.__init__ = initialize
        cls.__fields = tuple(names)
        return cls
    return decorate
''', hint='用 *args/**kwargs 合并字段和值，检测重复、缺失与未知参数；答案完整包含装饰器。')
put(66, 2, '''
assert Point(1, 9) < Point(2, 0)
assert not Point(1, 2) < Point(1, 2)
assert [p.x for p in sorted([Point(3, 0), Point(1, 0)])] == [1, 3]
expect_raises(TypeError, lambda: Point(1, 2) < 3)
''', definitions(66, 'make_dataclass') + '''

def ordered(*names):
    def decorate(cls):
        cls = make_dataclass(*names)(cls)
        def less(self, other):
            if type(self) is not type(other):
                return NotImplemented
            return tuple(getattr(self, n) for n in names) < tuple(getattr(other, n) for n in names)
        cls.__lt__ = less
        return cls
    return decorate

@ordered("x", "y")
class Point:
    pass
''')

put(67, 1, '''
lib = Library()
assert lib.search("py") == []
lib.add(Book(2, "Python patterns", "A"))
lib.add(Book(1, "Python basics", "B"))
lib.add(Book(3, "Other", "C"))
assert lib.search("Python") == [1, 2]
assert lib.search("missing") == []
''', method(67, 'Library', '''
def search(self, keyword):
    return sorted(b.book_id for b in self.books.values() if keyword in b.title)
''', 'Book', 'Library'))
put(67, 2, '''
lib = Library()
assert lib.hottest_n(10) == []
for i in [2, 1, 3]:
    lib.add(Book(i, "book", "author"))
lib.borrow(2)
lib.borrow(1)
assert lib.hottest_n(2) == [(1, 1), (2, 1)]
assert lib.hottest_n(0) == []
expect_raises(ValueError, lib.hottest_n, -1)
''', method(67, 'Library', '''
def hottest_n(self, n):
    if n < 0:
        raise ValueError("n must be nonnegative")
    return sorted(self.borrow_counts.items(), key=lambda item: (-item[1], item[0]))[:n]
''', 'Book', 'Library'))
put(68, 1, '''
a = Account("a", 10)
assert a.withdraw(4) == 5
assert a.history == [("withdraw", 5, 5)]
expect_raises(InvalidAmount, a.withdraw, 0)
expect_raises(InvalidAmount, a.withdraw, -1)
expect_raises(InsufficientFunds, a.withdraw, 5)
assert a.balance() == 5 and len(a.history) == 1
assert a.withdraw(4) == 0
''', method(68, 'Account', '''
def withdraw(self, amount):
    if amount <= 0:
        raise InvalidAmount("amount must be positive")
    debit = amount + 1
    self._check(debit)
    self._balance -= debit
    self.history.append(("withdraw", debit, self._balance))
    return self._balance
''', 'InsufficientFunds', 'InvalidAmount', 'Account'))
put(68, 2, '''
a = Account("a", 20)
assert a.summary() == (0, 20)
a.deposit(5)
a.withdraw(10)
expect_raises(InsufficientFunds, a.withdraw, 100)
assert a.summary() == (2, 15)
''', method(68, 'Account', tasks[68][1]['answer'], 'InsufficientFunds', 'InvalidAmount', 'Account'))
put(69, 1, '''
assert list(EvenNumbers(6)) == [0, 2, 4, 6]
assert list(EvenNumbers(-1)) == []
it = EvenNumbers(0)
assert next(it) == 0
expect_raises(StopIteration, next, it)
expect_raises(StopIteration, next, it)
''')
put(69, 2, '''
assert consumed == [4, 3, 2, 1]
assert list(it) == []
expect_raises(StopIteration, next, it)
''', definitions(69) + '\nit = iter(Countdown(4))\nconsumed = [next(it)]\nfor n in it:\n    consumed.append(n)\n',
    hint='先 next 消费一项，再用 for 收集剩余项；再次遍历应为空。')
put(70, 1, '''
root = Node("r", [Node("a", [Node("c")]), Node("b")])
assert list(BFS(root)) == ["r", "a", "b", "c"]
assert list(BFS(None)) == []
assert list(BFS(Node("one"))) == ["one"]
''', definitions(70, 'Node') + '''

class BFS:
    def __init__(self, root):
        self.queue = [] if root is None else [root]
        self.index = 0
    def __iter__(self):
        return self
    def __next__(self):
        if self.index == len(self.queue):
            raise StopIteration
        node = self.queue[self.index]
        self.index += 1
        self.queue.extend(node.children)
        return node.name
''')
put(70, 2, '''
t = Tree(Node("r", [Node("a", [Node("c")]), Node("b")]))
assert t.leaves() == ["c", "b"]
assert Tree(Node("only")).leaves() == ["only"]
assert Tree(None).leaves() == []
''', method(70, 'Tree', '''
def leaves(self):
    stack = [] if self.root is None else [self.root]
    result = []
    while stack:
        node = stack.pop()
        if not node.children:
            result.append(node.name)
        stack.extend(reversed(node.children))
    return result
''', 'Node', 'DepthFirst', 'Tree'), hint='DepthFirst 返回名称而非节点；用节点栈遍历，检查 children 是否为空。')
put(71, 1, '''
avg = averager()
assert next(avg) == 0
assert avg.send(10) == 10
assert avg.send(20) == 15
assert avg.send(0) == 10
avg.close()
expect_raises(StopIteration, next, avg)
''')
put(71, 2, '''
g = vowels()
assert next(g) is None
assert g.send("a") == "a"
assert g.send("b") is None
assert g.send("E") == "E"
assert g.send("i") == "i"
expect_raises(StopIteration, g.send, None)
''', '''
def vowels():
    ch = yield None
    while ch is not None:
        result = ch if isinstance(ch, str) and len(ch) == 1 and ch.lower() in "aeiou" else None
        ch = yield result
''', prompt='写一个生成器：每次 send 一个字母，元音回送原字母，其他回送 None；send(None) 结束。',
    hint='每轮只执行一次 yield，并用它接收下一次 send，避免丢掉字母。')
put(72, 1, '''
assert list(to_int([1.9, -1, None, 0, 2.1])) == [1, 0, 2]
assert list(to_int([])) == []
''', '''
def to_int(values):
    for value in values:
        if value is not None and value >= 0:
            yield int(value)
''')
put(72, 2, '''
assert list(merge([1, 2], ["a", "b"])) == [1, "a", 2, "b"]
assert list(merge([1, 2], ["a"])) == [1, "a"]
assert list(merge([], [1])) == []
''', hint='zip 在较短输入结束时停止；每对依次 yield 两个值。')
put(73, 1, '''
assert outcomes == ["ok", "retry later", "ok"]
assert issubclass(RateLimited, AppError)
''', '''
class AppError(Exception):
    pass

class RateLimited(AppError):
    pass

def request(allowed):
    if not allowed:
        raise RateLimited("quota reached")
    return "ok"

outcomes = []
for allowed in [True, False, True]:
    try:
        outcomes.append(request(allowed))
    except RateLimited:
        outcomes.append("retry later")
''')
put(73, 2, '''
e = AppError("bad")
assert str(e) == "bad" and e.code == "E_APP"
e = AppError("missing", "E_MISSING")
assert str(e) == "missing" and e.code == "E_MISSING"
''')
put(74, 1, '''
journal = Journal()
with journal as items:
    items.extend(["a", "b"])
assert journal.count == 2
''', '''
class Journal:
    def __enter__(self):
        self.items = []
        self.count = None
        return self.items
    def __exit__(self, exc_type, exc, tb):
        self.count = len(self.items)
        print(self.count)
        return False
''', output='2\n')
put(74, 2, '''
data = {"balance": 10}
with Transaction(data):
    data["balance"] = 20
assert data == {"balance": 20}
try:
    with Transaction(data):
        data["balance"] = 0
        data["new"] = 1
        raise ValueError("rollback")
except ValueError:
    pass
else:
    raise AssertionError("exception swallowed")
assert data == {"balance": 20}
''', hint='进入时复制一层字典，异常退出时恢复键值并继续传播；不声称深层对象回滚。')
put(75, 1, '''
calls = []
cached = Memoized(lambda n: calls.append(n) or n * n)
assert cached(3) == cached(3) == 9
assert calls == [3]
cached.clear()
assert cached.cache == {}
assert cached(3) == 9 and calls == [3, 3]
''', method(75, 'Memoized', tasks[75][0]['answer']))
put(75, 2, '''
@timer
def add(a, b):
    return a + b
assert add(2, 3) == 5
assert isinstance(add.elapsed_ms, int) and add.elapsed_ms >= 0
''', '''
import time

class Timed:
    def __init__(self, func):
        self.func = func
        self.elapsed_ms = None
    def __call__(self, *args, **kwargs):
        start = time.ticks_ms()
        try:
            return self.func(*args, **kwargs)
        finally:
            self.elapsed_ms = time.ticks_diff(time.ticks_ms(), start)
            print("elapsed nonnegative:", self.elapsed_ms >= 0)

def timer(func):
    return Timed(func)
''', prompt='写 timer 装饰器，保留返回值，记录 ticks_ms 耗时并打印是否非负。',
    hint='在 finally 中记录时间；测试稳定的非负条件，不写死机器耗时。', output='elapsed nonnegative: True\n')
put(76, 1, '''
@validate_non_negative
def square(n):
    return n * n
assert square(0) == 0 and square(3) == 9
expect_raises(ValueError, square, -1)
''')
put(76, 2, '''
state = {"calls": 0}
@retry(3, ValueError)
def flaky():
    state["calls"] += 1
    if state["calls"] < 3:
        raise ValueError("again")
    return 42
assert flaky() == 42 and state["calls"] == 3
@retry(2, ValueError)
def broken():
    raise TypeError("wrong type")
expect_raises(TypeError, broken)
@retry(2, ValueError)
def exhausted():
    raise ValueError("still failing")
expect_raises(ValueError, exhausted)
expect_raises(ValueError, retry, 0)
''', '''
def retry(times, exc_type=ValueError):
    if times < 1:
        raise ValueError("times must be positive")
    def decorate(func):
        def wrapper(*args, **kwargs):
            for attempt in range(times):
                try:
                    return func(*args, **kwargs)
                except exc_type:
                    if attempt == times - 1:
                        raise
        return wrapper
    return decorate
''')
put(77, 1, '''
assert square_then_inc(4) == 17
assert square_then_inc(-2) == 5
assert square_then_inc(0) == 1
assert compose()(9) == 9
''', definitions(77, 'compose', 'inc') + '\ndef square(x):\n    return x * x\nsquare_then_inc = compose(inc, square)\n')
put(77, 2, '''
def greet(name, prefix="Hi "):
    return prefix + name
p = partial(greet, prefix="Hello ")
assert p("Ada") == "Hello Ada"
assert p("Ada", prefix="Dear ") == "Dear Ada"
assert partial(lambda a, b: a + b, 2)(3) == 5
''')
put(78, 1, '''
assert result == {"a": 3, "b": 2}
assert reduce(merge, [], {}) == {}
left = {"x": 1}
assert merge(left, {"y": 2}) == {"x": 1, "y": 2}
assert left == {"x": 1}
''', definitions(78, 'reduce') + '''

def merge(a, b):
    result = dict(a)
    result.update(b)
    return result

result = reduce(merge, [{"a": 1}, {"b": 2}, {"a": 3}], {})
''')
put(78, 2, '''
assert all_fold([1, 2, 3]) is True
assert all_fold([1, 0]) is False
assert all_fold([]) is True
assert any_fold([0, "yes"]) is True
assert any_fold([]) is False
''', definitions(78, 'reduce') + '''

def all_fold(values):
    return reduce(lambda a, b: bool(a and b), values, True)

def any_fold(values):
    return reduce(lambda a, b: bool(a or b), values, False)
''')
put(79, 1, '''
assert make_formatter("> ")("done") == "> done"
assert make_formatter("")("x") == "x"
assert make_formatter("A")("B") == "AB"
''', tasks[79][0]['answer'].split('print(')[0])
put(79, 2, '''
assert curried_add(2)(3) == 5
assert curried_add(-2)(2) == 0
assert curried_add(0)(9) == 9
''', tasks[79][1]['answer'].split('print(')[0])
put(80, 1, '''
assert count_by([("/a", 200, 0.1), ("/b", 404, 1.0), ("/c", 200, 0.2)]) == {200: 2, 404: 1}
assert count_by([]) == {}
''', definitions(80, 'reduce') + '\n' + tasks[80][0]['answer'])
put(80, 2, '''
rows = [("/a", 200, 0.5), ("/b", 200, 0.6), ("/c", 404, 0.1)]
assert list(make_threshold(0.5)(rows)) == [rows[1]]
assert list(make_threshold(2)(rows)) == []
assert list(make_threshold(0)([])) == []
''', definitions(80, 'filter_by') + '\n' + tasks[80][1]['answer'])

put(81, 1, '''
assert has_duplicate([1, 2, 1])
assert not has_duplicate([1, 2, 3])
assert not has_duplicate([])
assert not has_duplicate([0])
''')
put(81, 2, '''
assert has_duplicate_fast([1, 2, 1])
assert not has_duplicate_fast([1, 2, 3])
assert not has_duplicate_fast([])
assert has_duplicate_fast([None, None])
''', hint='用 set 跟踪已见值；O(n) 平均复杂度要求元素可哈希。')
put(82, 1, '''
assert bisect_left([1, 2, 2, 4], 2) == 1
assert bisect_left([1, 2, 4], 3) == 2
assert bisect_left([], 5) == 0
assert bisect_left([1, 2], 9) == 2
assert bisect_left([1, 2], 0) == 0
''')
put(82, 2, '''
assert lower_bound([1, 3, 3, 5], 3) == 1
assert lower_bound([1, 3, 5], 4) == 2
assert lower_bound([], 4) == 0
assert lower_bound([1], 9) == 1
''', '''
def lower_bound(data, target):
    low, high = 0, len(data)
    while low < high:
        middle = (low + high) // 2
        if data[middle] < target:
            low = middle + 1
        else:
            high = middle
    return low
''')
put(83, 1, '''
source = [3, 1, 2, 1]
assert bubble_sort_early(source) == [1, 1, 2, 3]
assert source == [3, 1, 2, 1]
assert bubble_sort_early([]) == []
assert bubble_sort_early([1, 2, 3]) == [1, 2, 3]
''')
put(83, 2, '''
data = list(range(1, 50)) + [0]
bubble, bc = bubble_count(data)
insertion, ic = insertion_count(data)
assert bubble == insertion == sorted(data)
assert bc == 1225 and ic == 97 and ic < bc
assert bubble_count([]) == ([], 0)
assert insertion_count([1]) == ([1], 0)
''', '''
def bubble_count(values):
    a, comparisons = list(values), 0
    for i in range(len(a) - 1):
        for j in range(len(a) - 1 - i):
            comparisons += 1
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
    return a, comparisons

def insertion_count(values):
    a, comparisons = list(values), 0
    for i in range(1, len(a)):
        key, j = a[i], i - 1
        while j >= 0:
            comparisons += 1
            if a[j] <= key:
                break
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key
    return a, comparisons
''', hint='分别统计真正执行的元素比较，交换/移动次数不能当作比较次数。')
put(84, 1, '''
assert merge_sort_counted([4, 1, 3, 2]) == ([1, 2, 3, 4], 5)
assert merge_sort_counted([]) == ([], 0)
assert merge_sort_counted([2, 2]) == ([2, 2], 1)
''', tasks[84][0]['answer'].split('\nprint(')[0])
put(84, 2, '''
assert count_inv([3, 1, 2]) == ([1, 2, 3], 2)
assert count_inv([2, 2, 1]) == ([1, 2, 2], 2)
assert count_inv([]) == ([], 0)
assert count_inv([1, 2, 3]) == ([1, 2, 3], 0)
''')
put(85, 1, '''
for values in [[], [1], [1] * 5 + [2] * 5, [2, 1, 2, 1]]:
    assert quicksort(values) == sorted(values)
assert quicksort([2, 1]) == [1, 2]
''', definitions(85, 'quicksort'))
put(85, 2, '''
random.seed(7)
for source in [[], [1], list(range(15)), [2, 1, 2, 1]]:
    result = list(source)
    quicksort_random(result, 0, len(result) - 1)
    assert result == sorted(source)
''', '''
import random

def quicksort_random(a, lo, hi):
    if lo >= hi:
        return
    chosen = random.randint(lo, hi)
    a[chosen], a[hi] = a[hi], a[chosen]
    pivot, store = a[hi], lo
    for i in range(lo, hi):
        if a[i] < pivot:
            a[store], a[i] = a[i], a[store]
            store += 1
    a[store], a[hi] = a[hi], a[store]
    quicksort_random(a, lo, store - 1)
    quicksort_random(a, store + 1, hi)
''', hint='随机选枢轴后仍要执行分区和递归；降低有序输入退化概率，不承诺最坏时间。')
put(86, 1, '''
assert top_k([5, 1, 9, 9, 3], 3) == [9, 9, 5]
assert top_k([1, 2], 5) == [2, 1]
assert top_k([1], 0) == []
assert top_k([], 2) == []
expect_raises(ValueError, top_k, [1], -1)
''', '''
import heapq

def top_k(nums, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    heap = []
    for value in nums:
        heapq.heappush(heap, value)
        if len(heap) > k:
            heapq.heappop(heap)
    return sorted(heap, reverse=True)
''', hint='保留大小至多 k 的最小堆，返回前排序；堆内部顺序不是最终排名。')
put(86, 2, '''
heap = [(30, "c"), (10, "a"), (20, "b")]
heapq.heapify(heap)
assert [next_deadline(heap), next_deadline(heap), next_deadline(heap)] == [10, 20, 30]
expect_raises(IndexError, next_deadline, heap)
''', 'import heapq\n\n' + tasks[86][1]['answer'])
put(87, 1, '''
items = LinkedList()
items.prepend(2)
items.prepend(1)
assert items.to_list() == [1, 2] and items.size == 2
items.append(3)
assert items.to_list() == [1, 2, 3]
''', method(87, 'LinkedList', tasks[87][0]['answer'], 'Node', 'LinkedList'))
put(87, 2, '''
items = LinkedList()
assert not items.has_cycle()
items.append(1)
assert not items.has_cycle()
items.head.next = items.head
assert items.has_cycle()
items.head.next = None
items.append(2)
assert not items.has_cycle()
''', method(87, 'LinkedList', tasks[87][1]['answer'], 'Node', 'LinkedList'))
put(88, 1, '''
assert eval_rpn(["2", "3", "+", "4", "*"]) == 20
assert eval_rpn(["10", "2", "/"]) == 5
assert eval_rpn(["-3", "2", "*"]) == -6
expect_raises(ValueError, eval_rpn, [])
expect_raises(ValueError, eval_rpn, ["1", "+"])
expect_raises(ValueError, eval_rpn, ["1", "2"])
expect_raises(ZeroDivisionError, eval_rpn, ["1", "0", "/"])
''', '''
def eval_rpn(tokens):
    stack = []
    for token in tokens:
        if token in ("+", "-", "*", "/"):
            if len(stack) < 2:
                raise ValueError("missing operand")
            right, left = stack.pop(), stack.pop()
            if token == "+": value = left + right
            elif token == "-": value = left - right
            elif token == "*": value = left * right
            else: value = left / right
            stack.append(value)
        else:
            stack.append(int(token))
    if len(stack) != 1:
        raise ValueError("invalid expression")
    return stack[0]
''')
put(88, 2, '''
q = Queue()
expect_raises(IndexError, q.pop)
q.push(1)
q.push(2)
assert q.pop() == 1
q.push(3)
assert q.pop() == 2 and q.pop() == 3
expect_raises(IndexError, q.pop)
''')
put(89, 1, '''
h = HashTable(1)
assert h.keys() == []
h.put("a", 1)
h.put("b", 2)
h.put("a", 3)
assert sorted(h.keys()) == ["a", "b"]
h.delete("a")
assert h.keys() == ["b"]
''', method(89, 'HashTable', tasks[89][0]['answer']))
put(89, 2, '''
h = HashTable(4)
for i in range(3):
    h.put(i, i * 10)
h.maybe_resize()
assert len(h.buckets) == 4
h.put(3, 30)
h.maybe_resize()
assert len(h.buckets) == 8 and h.size == 4
assert [h.get(i) for i in range(4)] == [0, 10, 20, 30]
h.put(0, 99)
assert h.size == 4 and h.get(0) == 99
''', method(89, 'HashTable', tasks[89][1]['answer']))
put(90, 1, '''
t = BST()
assert not t.search(1)
for n in [5, 3, 7, 3]:
    t.insert(n)
assert t.search(3) and t.search(7) and t.search(5)
assert not t.search(4)
''', method(90, 'BST', tasks[90][0]['answer'], 'TreeNode', 'BST'))
put(90, 2, '''
assert height(None) == 0
t = BST()
for n in [5, 3, 8, 1]:
    t.insert(n)
assert height(t.root) == 3
assert height(TreeNode(1)) == 1
''', definitions(90, 'TreeNode', 'BST') + '\n' + tasks[90][1]['answer'])

put(91, 1, '''
g = {"a": ["b"], "b": ["a", "c"], "c": ["b"], "x": []}
assert shortest_path(g, "a", "c") == ["a", "b", "c"]
assert shortest_path(g, "a", "a") == ["a"]
assert shortest_path(g, "a", "x") is None
assert shortest_path(g, "missing", "c") is None
''', '''
def shortest_path(graph, start, goal):
    if start not in graph or goal not in graph:
        return None
    queue, head = [start], 0
    parent = {start: None}
    while head < len(queue):
        node = queue[head]
        head += 1
        if node == goal:
            break
        for neighbor in sorted(graph.get(node, [])):
            if neighbor not in parent:
                parent[neighbor] = node
                queue.append(neighbor)
    if goal not in parent:
        return None
    path, node = [], goal
    while node is not None:
        path.append(node)
        node = parent[node]
    return path[::-1]
''')
put(91, 2, '''
assert components({}) == 0
assert components({"a": [], "b": []}) == 2
g = {"a": ["b"], "b": ["a"], "c": []}
assert components(g) == 2
''', definitions(91, 'dfs') + '\n' + tasks[91][1]['answer'])
put(92, 1, '''
assert [climb3(n) for n in range(6)] == [1, 1, 2, 4, 7, 13]
expect_raises(ValueError, climb3, -1)
''', '''
def climb3(n):
    if n < 0:
        raise ValueError("n must be nonnegative")
    ways = [1] + [0] * n
    for step in range(1, n + 1):
        ways[step] = sum(ways[step - size] for size in (1, 2, 3) if step >= size)
    return ways[n]
''', hint='零阶有一种空走法；负数拒绝，状态从 ways[0]=1 开始。')
put(92, 2, '''
assert min_cost([10, 15, 20]) == 15
assert min_cost([1, 100, 1, 1, 1, 100, 1, 1, 100, 1]) == 6
assert min_cost([]) == 0
assert min_cost([5]) == 0
''')
put(93, 1, '''
w, v = [2, 3, 4, 5], [3, 4, 5, 6]
assert chosen(w, v, 5) == [0, 1]
assert chosen(w, v, 0) == []
assert chosen([], [], 10) == []
indices = chosen([1, 1, 1], [1, 2, 3], 2)
assert sum([1, 1, 1][i] for i in indices) <= 2
assert sum([1, 2, 3][i] for i in indices) == 5
''')
put(93, 2, '''
assert unbounded([2, 3], [3, 4], 6) == 9
assert unbounded([2], [3], 0) == 0
assert unbounded([], [], 3) == 0
expect_raises(ValueError, unbounded, [0], [1], 3)
expect_raises(ValueError, unbounded, [1], [], 3)
''', '''
def unbounded(weights, values, capacity):
    if capacity < 0 or len(weights) != len(values) or any(w <= 0 for w in weights):
        raise ValueError("invalid knapsack input")
    best = [0] * (capacity + 1)
    for c in range(1, capacity + 1):
        for i in range(len(weights)):
            if c >= weights[i]:
                best[c] = max(best[c], best[c - weights[i]] + values[i])
    return best[capacity]
''')
put(94, 1, '''
for intervals in [[], [(1, 2)], [(1, 3), (2, 4), (3, 5), (0, 6), (5, 7)], [(0, 1), (1, 2), (2, 3)]]:
    assert len(max_intervals(intervals)) == brute_count(intervals)
''', definitions(94, 'max_intervals') + '''

def brute_count(intervals):
    best = 0
    for mask in range(1 << len(intervals)):
        subset = sorted([intervals[i] for i in range(len(intervals)) if mask & (1 << i)])
        if all(subset[i - 1][1] <= subset[i][0] for i in range(1, len(subset))):
            best = max(best, len(subset))
    return best
''')
put(94, 2, '''
used, remainder = greedy_coins(30, [1, 15, 25])
assert len(used) == 6 and remainder == 0
assert minimum_coins(30, [1, 15, 25]) == 2
assert minimum_coins(0, [1]) == 0
assert minimum_coins(3, [2]) is None
''', definitions(94, 'greedy_coins') + '''

def minimum_coins(amount, coins):
    best = [0] + [amount + 1] * amount
    for value in range(1, amount + 1):
        for coin in coins:
            if coin > 0 and value >= coin:
                best[value] = min(best[value], best[value - coin] + 1)
    return None if best[amount] > amount else best[amount]
''')
put(95, 1, '''
assert count == 92
assert len(solve_n_queens(1)) == 1
assert solve_n_queens(2) == []
''', definitions(95) + '\ncount = len(solve_n_queens(8))\n')
put(95, 2, '''
assert board([1, 3, 0, 2]) == [".Q..", "...Q", "Q...", "..Q."]
assert board([]) == []
expect_raises(ValueError, board, [4, 0, 1, 2])
''', '''
def board(solution):
    size = len(solution)
    if any(column < 0 or column >= size for column in solution):
        raise ValueError("column outside board")
    return ["." * column + "Q" + "." * (size - column - 1) for column in solution]

def show(solution):
    for row in board(solution):
        print(row)
''')
put(96, 1, '''
maze = [[0, 0, 1], [1, 0, 1], [0, 0, 0]]
assert len(bfs_all(maze, (0, 0))) == 6
assert bfs_all([[1]], (0, 0)) == []
assert bfs_all([], (0, 0)) == []
assert bfs_all([[0]], (0, 0)) == [(0, 0)]
''', '''
def bfs_all(grid, start):
    if not grid or not grid[0]:
        return []
    rows, cols = len(grid), len(grid[0])
    if any(len(row) != cols for row in grid):
        raise ValueError("ragged maze")
    r, c = start
    if not (0 <= r < rows and 0 <= c < cols) or grid[r][c] != 0:
        return []
    queue, seen, head = [start], {start}, 0
    while head < len(queue):
        r, c = queue[head]
        head += 1
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 0 and (nr, nc) not in seen:
                seen.add((nr, nc))
                queue.append((nr, nc))
    return queue
''')
maze_solver = '''
def solve_maze(grid, start, goal, allow_shortcut=False):
    if not grid or not grid[0]:
        return None
    rows, cols = len(grid), len(grid[0])
    if any(len(row) != cols for row in grid):
        raise ValueError("ragged maze")
    def walkable(cell):
        r, c = cell
        return 0 <= r < rows and 0 <= c < cols and (grid[r][c] == 0 or allow_shortcut and grid[r][c] == 2)
    if not walkable(start) or not walkable(goal):
        return None
    queue, parent, head = [start], {start: None}, 0
    while head < len(queue):
        r, c = queue[head]
        head += 1
        if (r, c) == goal:
            break
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            cell = (r + dr, c + dc)
            if walkable(cell) and cell not in parent:
                parent[cell] = (r, c)
                queue.append(cell)
    if goal not in parent:
        return None
    path, cell = [], goal
    while cell is not None:
        path.append(cell)
        cell = parent[cell]
    return path[::-1]
'''
put(96, 2, '''
grid = [[0, 2, 0], [0, 1, 0], [0, 0, 0]]
normal = solve_maze(grid, (0, 0), (0, 2))
shortcut = solve_maze(grid, (0, 0), (0, 2), True)
assert len(normal) == 7 and len(shortcut) == 3
assert solve_maze([[0]], (0, 0), (0, 0)) == [(0, 0)]
assert solve_maze([[1]], (0, 0), (0, 0)) is None
assert solve_maze([], (0, 0), (1, 1)) is None
''', maze_solver, hint='把可走条件封装为函数，开关开启时允许 2；保留起终点、边界和访问检查。')

put(97, 1, '''
assert divide(6, 3) == 2
assert divide(0, 5) == 0
expect_raises(AssertionError, divide, 1, 0)
''')
put(97, 2, '''
source = [3, 1, 1, -2]
assert my_sort(source) == [-2, 1, 1, 3]
assert source == [3, 1, 1, -2]
assert my_sort([]) == []
''')
framework = '''
class TestFailure(Exception):
    pass

def assert_equal(actual, expected, message=""):
    if actual != expected:
        raise TestFailure(message or "values differ")

def run_tests(namespace):
    passed = failed = 0
    for name in sorted(namespace):
        if name.startswith("test_") and callable(namespace[name]):
            try:
                namespace[name]()
                passed += 1
            except Exception:
                failed += 1
    return passed, failed
'''
put(98, 1, '''
assert run_tests({"test_ok": test_ok, "test_fail": test_fail}) == (1, 1)
assert run_tests({}) == (0, 0)
''', framework + '''

def test_ok():
    assert_equal(2 + 3, 5)

def test_fail():
    assert_equal(1, 2, "intentional failure")
''')
put(98, 2, '''
assert run_tests({"test_one": lambda: None}) == (1, 0)
def bad():
    raise ValueError("failed")
assert run_tests({"test_one": bad, "not_a_test": None}) == (0, 1)
assert run_tests({}) == (0, 0)
''', framework)
put(99, 1, '''
assert classify_score(59.9) == "C"
assert classify_score(60.0) == "B"
expect_raises(ValueError, classify_score, -0.1)
expect_raises(ValueError, classify_score, 100.1)
''', definitions(99, 'classify_score'))
put(99, 2, '''
def invalid():
    raise ValueError("bad input")
error = raises_and_return(ValueError, invalid)
assert isinstance(error, ValueError) and str(error) == "bad input"
expect_raises(AssertionError, raises_and_return, ValueError, lambda: 42)
expect_raises(ValueError, raises_and_return, TypeError, invalid)
''', '''
def raises_and_return(exc_type, func, *args):
    try:
        func(*args)
    except exc_type as error:
        return error
    raise AssertionError("expected exception was not raised")
''')
put(100, 1, '''
assert find_first_bad([False, False, True, True]) == 2
assert find_first_bad([True]) == 0
assert find_first_bad([False, False]) == -1
assert find_first_bad([]) == -1
''', '''
def find_first_bad(data):
    # Precondition: all False entries precede all True entries.
    low, high = 0, len(data)
    while low < high:
        middle = (low + high) // 2
        if data[middle]:
            high = middle
        else:
            low = middle + 1
    return low if low < len(data) else -1
''', prompt='对先正常(False)、后异常(True)的有序记录，用二分定位首个异常；不存在则返回 -1。',
    hint='明确单调前提，并把空输入及全部正常作为边界用例。')
put(100, 2, '''
assert fixed_average([80, 90, 100]) == 90
assert fixed_average([5]) == 5
assert fixed_average([-2, 2]) == 0
expect_raises(ValueError, fixed_average, [])
''', '''
def fixed_average(scores):
    if not scores:
        raise ValueError("scores must not be empty")
    total = 0
    for score in scores:
        total += score
    return total / len(scores)
''')
put(101, 1, '''
assert require_free("8080", {80}) == 8080
expect_raises(PortInUse, require_free, "80", {80})
expect_raises(ConfigError, require_free, "bad", set())
assert issubclass(PortInUse, ConfigError)
''', definitions(101, 'ConfigError', 'parse_port') + '''

class PortInUse(ConfigError):
    pass

def require_free(text, occupied):
    port = parse_port(text)
    if port in occupied:
        raise PortInUse("port already in use: %d" % port)
    return port
''', hint='完整定义领域异常并在显式传入的占用集合中检查；这是离线配置验证，不创建网络端口。')
put(101, 2, '''
assert load_config([("host", "local"), ("port", "8080")]) == {"host": "local", "port": 8080}
expect_raises(ConfigError, load_config, [("extra", "x")])
expect_raises(ConfigError, load_config, [("host", "")])
assert load_config([]) == {}
''', definitions(101, 'ConfigError', 'parse_port') + '''

def load_config(raw):
    config = {}
    for key, value in raw:
        if key == "port":
            config[key] = parse_port(value)
        elif key == "host":
            if not value:
                raise ConfigError("host must not be empty")
            config[key] = value
        else:
            raise ConfigError("unknown key: " + key)
    return config
''')
put(102, 1, '''
assert render_csv({"b": 2, "a": 1}) == "a,1\\nb,2"
assert render_csv({}) == ""
''')
put(102, 2, '''
test_aggregate()
assert aggregate([]) == {}
assert aggregate(parse_records(["a,2,3", "a,2,1", "b,1,0"])) == {"a": 8.0, "b": 0.0}
''', definitions(102, 'parse_records', 'aggregate') + '\n' + tasks[102][1]['answer'])
put(103, 1, '''
assert make_client()["max_items"] == 100
assert make_client({"max_items": 20})["max_items"] == 20
assert DEFAULT_CONFIG["max_items"] == 100
''', definitions(103, 'DEFAULT_CONFIG', 'merge', 'make_client') + '\nDEFAULT_CONFIG["max_items"] = 100\n')
put(103, 2, '''
assert config_value({"retries": 0}, "retries", 3) == 0
assert config_value({}, "retries", 3) == 3
assert config_value({"enabled": False}, "enabled", True) is False
''')
put(104, 1, '''
data, errors = validate_user({"name": "Li", "age": "30", "email": "a@b.c", "phone": "13800138000"})
assert errors == [] and data["phone"] == "13800138000"
assert validate_user({"name": "Li", "age": 0, "email": "a@b.c"})[1] == []
assert "phone: 格式非法" in validate_user({"phone": 123})[1]
assert "phone: 格式非法" in validate_user({"phone": "23800138000"})[1]
''', definitions(104, 'validate_user').replace('    return data, errors', '''    phone = raw.get("phone")
    if phone is not None and phone != "":
        if not isinstance(phone, str) or len(phone) != 11 or phone[0] != "1" or not all("0" <= ch <= "9" for ch in phone):
            errors.append("phone: 格式非法")
        else:
            data["phone"] = phone
    return data, errors'''))
put(104, 2, '''
assert require_fields({"count": 0, "enabled": False}, ["count", "enabled"]) == []
assert require_fields({"name": ""}, ["name", "age"]) == ["name: 必填", "age: 必填"]
assert require_fields({}, []) == []
''', '''
def require_fields(raw, names):
    return ["%s: 必填" % name for name in names if name not in raw or raw[name] is None or raw[name] == ""]
''', hint='必填指键缺失、None 或空字符串；0 和 False 可以是有效值。')
put(105, 1, '''
lines = []
log = Logger("FATAL", sink=lines.append)
log.error("hidden")
log.log("FATAL", "stop")
assert lines == ["[FATAL] stop"]
assert log.records == [("FATAL", "stop")]
''', definitions(105, 'LEVELS', 'Logger') + '\nLEVELS["FATAL"] = 50\n')
put(105, 2, '''
assert collected == ["[INFO] hi"]
assert log.records == [("INFO", "hi")]
log.debug("hidden")
assert collected == ["[INFO] hi"]
''', definitions(105, 'LEVELS', 'Logger') + '\ncollected = []\nlog = Logger("INFO", sink=collected.append)\nlog.info("hi")\n')
put(106, 1, '''
words, stops = ["the", "cat", "on", "mat"], ["the", "on", "in"]
slow_hits = fast_hits = slow_steps = fast_steps = 0
for _ in range(1000):
    a, sa = slow_count(words, stops)
    b, sb = fast_count(words, stops)
    slow_hits += a
    fast_hits += b
    slow_steps += sa
    fast_steps += sb
assert slow_hits == fast_hits == 2000
assert slow_steps == 9000 and fast_steps == 7000
assert slow_count([], stops) == (0, 0)
assert fast_count([], []) == (0, 0)
''', '''
def slow_count(words, stopwords):
    hits = steps = 0
    for word in words:
        for stop in stopwords:
            steps += 1
            if word == stop:
                hits += 1
                break
    return hits, steps

def fast_count(words, stopwords):
    stop = set(stopwords)
    hits = 0
    steps = len(stopwords)  # include building the index
    for word in words:
        steps += 1  # one set lookup, not a count of internal hash probes
        if word in stop:
            hits += 1
    return hits, steps
''', hint='明确计数口径：慢版逐项比较；快版包含建集合成本和成员查询次数，不伪造实际哈希探测。')
put(106, 2, '''
assert scale([1, 2, 3], 4) == [8, 16, 24]
assert scale([], 9) == []
assert scale([-1, 0, 1], 0) == [0, 0, 0]
''', '''
def scale(data, base):
    coefficient = base * 2
    return [value * coefficient for value in data]
''')
put(107, 1, '''
assert clean([None, -2, 0, 1, 2, 4]) == [4, 16]
assert clean([]) == []
''', definitions(107, 'clean'), prompt='为 clean 写清楚用途的文档串，并保留完整函数实现。',
    hint='说明忽略 None、非正数和奇数，返回正偶数平方列表。')
put(107, 2, '''
assert clean([None, -2, 0, 1, 2, 4]) == [4, 16]
assert clean([]) == []
assert is_positive_even(2) and not is_positive_even(None)
assert square(-3) == 9
''', tasks[107][1]['answer'] + '\n\ndef clean(numbers):\n    return [square(n) for n in numbers if is_positive_even(n)]\n')
put(108, 1, '''
assert slugify("Hello_World!") == "hello-world"
assert slugify("Hello_World!", True) == "hello_world"
assert slugify(" __A--B__ ", True) == "__a-b__"
assert slugify("") == ""
''', '''
def slugify(text, keep_underscore=False):
    safe = []
    for ch in text.lower():
        if ch.isalpha() or ch.isdigit() or keep_underscore and ch == "_":
            safe.append(ch)
        else:
            safe.append("-")
    joined = "".join(safe)
    while "--" in joined:
        joined = joined.replace("--", "-")
    return joined.strip("-")
''')
put(108, 2, '''
assert chunk([1, 2], 5) == [[1, 2]]
assert chunk([], 5) == []
assert chunk([1, 2], 1) == [[1], [2]]
expect_raises(ValueError, chunk, [1], 0)
''', definitions(108, 'chunk'))
put(109, 1, '''
ledger = Ledger()
assert ledger.filter_by_category("food") == []
ledger.add("2024-01-01", "food", -200)
ledger.add("2024-01-02", "salary", 1000)
assert [e["cents"] for e in ledger.filter_by_category("food")] == [-200]
assert ledger.filter_by_category("other") == []
''', method(109, 'Ledger', tasks[109][0]['answer']))
put(109, 2, '''
ledger = Ledger()
assert ledger.pretty_total() == "0.00"
ledger.add("2024-01-01", "food", -34)
assert ledger.pretty_total() == "-0.34"
ledger.add("2024-01-02", "food", -100)
assert ledger.pretty_total() == "-1.34"
ledger.add("2024-01-03", "salary", 1500)
assert ledger.pretty_total() == "13.66"
''', method(109, 'Ledger', '''
def pretty_total(self):
    cents = self.total()
    sign = "-" if cents < 0 else ""
    magnitude = abs(cents)
    return "%s%d.%02d" % (sign, magnitude // 100, magnitude % 100)
'''), hint='先分离负号再对绝对值做整除；负数直接 //100 会向下取整。')
put(110, 1, '''
assert stdev([2, 2, 2]) == 0
assert abs(stdev([1, 3]) - 1) < 0.000001
assert stdev([5]) == 0
expect_raises(ValueError, stdev, [])
''', '''
import math

def stdev(values):
    if not values:
        raise ValueError("values must not be empty")
    average = sum(values) / len(values)
    return math.sqrt(sum((value - average) ** 2 for value in values) / len(values))
''')
put(110, 2, '''
assert ratios([59, 60, 90, 100], [60, 90]) == [0.25, 0.25, 0.5]
assert ratios([], [60, 90]) == [0, 0, 0]
assert ratios([0], []) == [1.0]
''', definitions(110, 'distribution') + '''

def ratios(scores, edges):
    counts = distribution(scores, edges)
    return [round(count / len(scores), 3) for count in counts] if scores else [0] * len(counts)
''')
game_context = definitions(111, 'Game').replace('        verb = parts[0]', '        if not parts:\n            return "unknown"\n        verb = parts[0]')
put(111, 1, '''
g = Game()
assert g.handle("drop key") == "not carried"
assert g.handle("take key") == "took key"
assert g.handle("drop key") == "dropped key"
assert g.bag == [] and g.rooms["hall"]["items"] == ["key"]
assert g.handle("drop key") == "not carried"
assert g.handle("") == "unknown"
''', game_context.replace('        if verb == "look":', '''        if verb == "drop" and len(parts) == 2:
            item = parts[1]
            if item not in self.bag:
                return "not carried"
            self.bag.remove(item)
            room["items"].append(item)
            return "dropped " + item
        if verb == "look":'''))
put(111, 2, '''
g = Game()
assert g.handle("inventory") == "empty"
g.handle("take key")
assert g.handle("inventory") == "key"
g.handle("go north")
g.handle("take book")
assert g.handle("inventory") == "key,book"
assert g.handle("") == "unknown"
''', game_context.replace('        if verb == "look":', '        if verb == "inventory":\n            return ",".join(self.bag) or "empty"\n        if verb == "look":'))
put(112, 1, '''
assert matadd([[1, 2]], [[3, 4]]) == [[4, 6]]
assert matadd([], []) == []
expect_raises(ValueError, matadd, [[1]], [[1, 2]])
expect_raises(ValueError, matadd, [[1], [2, 3]], [[1], [2]])
''', '''
def matadd(a, b):
    if len(a) != len(b):
        raise ValueError("shape mismatch")
    if not a:
        return []
    columns = len(a[0])
    if any(len(row) != columns for row in a) or any(len(row) != columns for row in b):
        raise ValueError("shape mismatch")
    return [[a[i][j] + b[i][j] for j in range(columns)] for i in range(len(a))]
''')
put(112, 2, '''
assert det([[1, 2], [3, 4]]) == -2
assert det([[1, 2, 3], [0, 1, 4], [5, 6, 0]]) == 1
assert det([[7]]) == 7
assert det([]) == 1
expect_raises(ValueError, det, [[1, 2]])
''', '''
def det(matrix):
    n = len(matrix)
    if any(len(row) != n for row in matrix):
        raise ValueError("square matrix required")
    if n == 0:
        return 1
    if n == 1:
        return matrix[0][0]
    total = 0
    for column in range(n):
        minor = [row[:column] + row[column + 1:] for row in matrix[1:]]
        total += (-1) ** column * matrix[0][column] * det(minor)
    return total
''')
put(113, 1, '''
assert method_hits([{"method": "GET"}, None, {"method": "POST"}, {"method": "GET"}]) == {"GET": 2, "POST": 1}
assert method_hits([]) == {}
''')
put(113, 2, '''
assert normalize_date("2024-01-03") == "2024/01/03"
assert normalize_date("already/plain") == "already/plain"
assert normalize_date("") == ""
''', '''
import re

def normalize_date(value):
    return re.compile("-").sub("/", value)
''')
put(114, 1, '''
assert up_days([1, 2, 2, 1, 3]) == 2
assert up_days([]) == 0
assert up_days([5]) == 0
''')
put(114, 2, '''
random.seed(7)
first = [gaussian_change(0.01, 0.02) for _ in range(5)]
random.seed(7)
assert first == [gaussian_change(0.01, 0.02) for _ in range(5)]
assert gaussian_change(0.03, 0) == 0.03
expect_raises(ValueError, gaussian_change, 0, -1)
''', '''
import math
import random

def gaussian_change(drift, volatility):
    if volatility < 0:
        raise ValueError("volatility must be nonnegative")
    u1 = max(random.random(), 0.0000001)
    u2 = random.random()
    normal = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
    return drift + volatility * normal
''', prompt='内置 random 没有 gauss；用两个均匀随机数的 Box-Muller 变换生成高斯波动。',
    hint='保护 log(0)，接受显式 drift/volatility，固定种子仅用于可重复测试。')
put(115, 1, '''
api = Api()
api.route("DELETE", "/item", api.delete_item)
created = api.create_item({"name": "pen"})[1]
assert api.call("DELETE", "/item", {"id": created["id"]}) == (200, created)
assert api.call("DELETE", "/item", {"id": created["id"]})[0] == 404
assert api.call("DELETE", "/item", {})[0] == 404
assert api.store == {}
''', method(115, 'Api', tasks[115][0]['answer']))
put(115, 2, '''
api = Api()
api.create_item({"name": "pen"})
api.create_item({"name": "book"})
status, items = api.list_items({})
assert status == 200 and [item["name"] for item in items] == ["book", "pen"]
assert Api().list_items({}) == (200, [])
assert len(api.store) == 2
''', method(115, 'Api', '''
def list_items(self, body):
    return 200, sorted(self.store.values(), key=lambda item: (item["name"], item["id"]))
'''))
put(116, 1, '''
assert total_gen([{"price": 3, "qty": 2, "paid": True}, {"price": 9, "qty": 9, "paid": False}]) == 6
assert total_gen([]) == 0
''')
put(116, 2, '''
cart = Cart([Order(10, 2, True, "book"), Order(5, 4, True, "food"), Order(99, 1, False, "book")])
assert cart.discount_by_category({"book": 0.5}) == 30
assert Cart([]).discount_by_category({}) == 0
assert cart.discount_by_category({"book": 1, "food": 1}) == 0
''', tasks[116][1]['answer'].split('\ncart =')[0])

module_source = '''
def subtotal(items):
    total = 0
    for price, quantity in items:
        if price < 0 or quantity < 0:
            raise ValueError("negative item")
        total += price * quantity
    return total

def discounted(cents, percent):
    if cents < 0 or not 0 <= percent <= 100:
        raise ValueError("invalid discount")
    return cents * (100 - percent) // 100
'''
pricing_fixtures = {
    'pricing/__init__.py': 'from .totals import subtotal, discounted\n',
    'pricing/totals.py': clean(module_source),
}
put(117, 1, '''
assert quantity([(3, 2), (5, 1)]) == 3
assert quantity([]) == 0
expect_raises(ValueError, quantity, [(3, -1)])
''', 'from pricing.totals import quantity\n',
    prompt='在本地 pricing/totals.py 中添加 quantity(items)，统计全部件数并拒绝负数量。',
    hint='完整模块随答案声明为项目文件，入口只负责导入；不依赖联网安装。',
    fixtures={**pricing_fixtures, 'pricing/totals.py': clean(module_source) + '''

def quantity(items):
    total = 0
    for price, count in items:
        if count < 0:
            raise ValueError("negative quantity")
        total += count
    return total
'''})
put(117, 2, '''
assert invoice([(500, 2), (200, 1)], 25) == 900
assert invoice([], 50) == 0
assert invoice([(100, 1)], 100) == 0
expect_raises(ValueError, invoice, [(1, 1)], 101)
''', '''
from pricing import subtotal, discounted

def invoice(items, percent):
    return discounted(subtotal(items), percent)
''', prompt='使用项目包的公开接口组合 invoice(items, percent)，金额以整数分表示。',
    hint='分别测试空订单、全免以及非法折扣；模块通过项目文件声明提供。', fixtures=pricing_fixtures)

item_source = '''
class Item:
    def __init__(self, name, price_cents, quantity=1):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("name required")
        if type(price_cents) is not int or price_cents <= 0:
            raise ValueError("price must be positive integer cents")
        if type(quantity) is not int or quantity <= 0:
            raise ValueError("quantity must be a positive integer")
        self.name = name.strip()
        self.price_cents = price_cents
        self.quantity = quantity

    def amount(self):
        return self.price_cents * self.quantity

    def with_quantity(self, quantity):
        return Item(self.name, self.price_cents, quantity)

    def __eq__(self, other):
        return isinstance(other, Item) and (self.name, self.price_cents, self.quantity) == (other.name, other.price_cents, other.quantity)

    def __repr__(self):
        return "Item(%s,%d,%d)" % (self.name, self.price_cents, self.quantity)

class Order:
    def __init__(self, order_id, items=None):
        self.order_id = order_id
        self.items = [] if items is None else list(items)
    def total(self):
        return sum(item.amount() for item in self.items)
'''
put(118, 1, '''
assert Item("pen", 250, 3).amount() == 750
expect_raises(ValueError, Item, "pen", 0)
expect_raises(ValueError, Item, "pen", -1)
expect_raises(ValueError, Item, "pen", "250")
expect_raises(ValueError, Item, "pen", 250, 0)
expect_raises(ValueError, Item, "pen", 250, True)
expect_raises(ValueError, Item, " ", 250)
''', item_source,
    prompt='为显式 Item 数据模型校验名称、整数分价格和正整数数量，并验证拒绝非法值。',
    hint='在 __init__ 中检查；type(value) is int 排除布尔值，不依赖类型注解自动检查。')
put(118, 2, '''
old = Item("pen", 250, 1)
new = old.with_quantity(10)
assert old.quantity == 1 and new.quantity == 10
assert new is not old and new.amount() == 2500
assert new == Item("pen", 250, 10)
expect_raises(ValueError, old.with_quantity, 0)
first, second = Order(1), Order(2)
first.items.append(old)
assert second.items == []
''', item_source,
    prompt='用 with_quantity 返回修改数量的新 Item，保持原对象不变，并验证订单列表相互独立。',
    hint='通过构造函数重用校验；items 默认 None，每次构造都新建列表。')

report_source = '''
def load_readings(path):
    readings = []
    with open(path) as stream:
        for line in stream:
            line = line.strip()
            if not line:
                continue
            name, value = line.split(",")
            readings.append((name, int(value)))
    return readings

def save_summary(path, readings):
    totals = {}
    for name, value in readings:
        totals[name] = totals.get(name, 0) + value
    with open(path, "w") as stream:
        for name in sorted(totals):
            stream.write("%s,%d\\n" % (name, totals[name]))
    return totals
'''
readings_fixtures = {'data/readings.csv': 'room-a,18\nroom-b,20\nroom-a,22\n'}
put(119, 1, '''
assert load_readings("data/readings.csv") == [("room-a", 18), ("room-b", 20), ("room-a", 22)]
assert load_readings("data/empty.csv") == []
expect_raises(ValueError, load_readings, "data/bad.csv")
expect_raises(OSError, load_readings, "data/missing.csv")
''', report_source,
    prompt='实现项目文件读取函数：忽略空行，解析 name,value；错误数值和缺失文件应明确报错。',
    hint='使用 with 关闭文件；答案声明正常、空白及非法数据三个独立输入文件。',
    fixtures={**readings_fixtures, 'data/empty.csv': '\n  \n', 'data/bad.csv': 'room-a,not-a-number\n'})
put(119, 2, '''
assert save_summary("summary.txt", [("b", 1), ("a", 2), ("a", 3)]) == {"a": 5, "b": 1}
with open("summary.txt") as stream:
    assert stream.read() == "a,5\\nb,1\\n"
assert save_summary("summary.txt", []) == {}
with open("summary.txt") as stream:
    assert stream.read() == ""
''', report_source,
    prompt='写出按名称排序的汇总文件，随后再次读取验证内容；空数据应覆盖成空文件。',
    hint='只使用项目内相对路径，w 明确覆盖；展示真实文件结果而非模拟路径。')

scheduler_source = '''
def counter(name, count):
    for step in range(1, count + 1):
        yield "%s:%d" % (name, step)

def round_robin(tasks):
    pending = list(tasks)
    events = []
    while pending:
        next_round = []
        for task in pending:
            try:
                events.append(next(task))
                next_round.append(task)
            except StopIteration:
                pass
        pending = next_round
    return events
'''
budget_source = '''
def run_budget(tasks, max_steps):
    if max_steps < 0:
        raise ValueError("budget must be nonnegative")
    pending, events = list(tasks), []
    while pending:
        if len(events) == max_steps:
            for task in pending:
                task.close()
            return events, False
        task = pending.pop(0)
        try:
            events.append(next(task))
            pending.append(task)
        except StopIteration:
            pass
    return events, True
'''
put(120, 1, '''
events, complete = run_budget([counter("a", 4), counter("b", 4)], 3)
assert events == ["a:1", "b:1", "a:2"] and not complete
assert run_budget([], 0) == ([], True)
assert run_budget([counter("a", 1)], 3) == (["a:1"], True)
expect_raises(ValueError, run_budget, [], -1)
''', scheduler_source + '\n' + budget_source,
    prompt='给协作式生成器调度增加最大产出步数，预算耗尽时关闭剩余生成器并报告未完成。',
    hint='预算统计 yield 事件，不是假装真实时间超时；不会 yield 的阻塞代码仍会阻塞。')
put(120, 2, '''
assert round_robin([counter("long", 3), counter("short", 1)]) == ["long:1", "short:1", "long:2", "long:3"]
assert round_robin([]) == []
closed = []
def tracked():
    try:
        while True:
            yield "tick"
    finally:
        closed.append("closed")
events, complete = run_budget([tracked()], 2)
assert events == ["tick", "tick"] and not complete
assert closed == ["closed"]
''', scheduler_source + '\n' + budget_source,
    prompt='用实际事件顺序验证轮转公平性，并验证预算取消会执行已启动生成器的 finally 清理。',
    hint='短任务不能一直等到长任务结束；close 只对已开始执行的生成器触发 finally。')

new_topics = {
    117: dict(title='Python 117：离线项目包与模块协作',
        summary='组织本地项目包，声明输入文件并通过公开接口组合计算。',
        concepts=['本地模块', '包', '相对导入', '项目文件', '依赖边界'],
        objective='把计算逻辑放进本地包，并从完整项目文件中导入运行。',
        prerequisites=['编程范式总览'],
        explain='本应用的解释器直接加载项目内的 .py 模块，也提供经过验证的离线模块。项目入口目录、项目根目录、lib 和应用准备的内置模块目录按顺序查找；同名项目模块会覆盖后面的模块。这里把价格计算放入 pricing/totals.py，并用 __init__.py 公开接口。导入功能会同时写出这些已声明的项目文件，所以入口能独立运行。工具页可检查和导入兼容的本地纯源码包；这不等于 CPython pip、联网下载或原生扩展支持。把金额保留为整数分还能避免账单累计的浮点误差。',
        code='import pricing\n\nitems = [(300, 2), (500, 1)]\nprint("subtotal cents:", pricing.subtotal(items))\nprint("after 20 percent:", pricing.discounted(pricing.subtotal(items), 20))\nprint("empty order:", pricing.subtotal([]))\ntry:\n    pricing.discounted(100, 101)\nexcept ValueError:\n    print("invalid discount rejected")\n',
        output='subtotal cents: 1100\nafter 20 percent: 880\nempty order: 0\ninvalid discount rejected\n',
        inputFixtures=pricing_fixtures,
        pitfalls=['只复制入口却遗漏项目包文件，import 会失败。', '把本地纯源码包支持误解为任意 pip 包兼容。', '项目同名模块遮盖内置模块，应明确命名。', '金额混用元与分，导致折扣计算单位错误。']),
    118: dict(title='Python 118：显式数据模型与构造校验',
        summary='手写数据对象的初始化、比较与复制，并验证可变默认值隔离。',
        concepts=['数据模型', '构造校验', '整数金额', '值比较', '复制'],
        objective='不依赖 dataclasses 或 typing，构造具有明确约束的数据对象。',
        prerequisites=['离线项目包与模块协作'],
        explain='数据类的价值在于清晰的数据字段和一致的规则，并不要求装饰器自动生成代码。内置解释器没有 dataclasses，本课显式实现初始化、相等比较与字符串展示。校验放在构造入口，使非法价格和数量尽早失败；金额使用整数分。with_quantity 创建一个新对象并重新经过校验，原对象不会被隐式改写。Order 的 items 默认 None，然后创建新列表，避免多个订单共享默认列表。这里并未实现不可变对象或静态类型检查，调用者仍应通过公开方法维护约束。',
        code=clean(item_source) + '\norder = Order(1)\norder.items.append(Item("pen", 250, 3))\norder.items.append(Item("book", 1200))\nprint("items:", order.items)\nprint("total cents:", order.total())\nprint("value equal:", Item("pen", 250, 3) == Item("pen", 250, 3))\nprint("independent:", Order(2).items == [])\noriginal = Item("pen", 250)\nchanged = original.with_quantity(10)\nprint("quantities:", original.quantity, changed.quantity)\ntry:\n    Item("bad", 0)\nexcept ValueError:\n    print("invalid price rejected")\n',
        output='items: [Item(pen,250,3), Item(book,1200,1)]\ntotal cents: 1950\nvalue equal: True\nindependent: True\nquantities: 1 10\ninvalid price rejected\n',
        pitfalls=['把类型注解当作自动校验。', '使用 items=[] 导致实例共享列表。', '修改数量时绕开构造校验。', '以为复制列表等于深复制其中的数据对象。']),
    119: dict(title='Python 119：项目文件与可靠的 with 读写',
        summary='读取声明的项目数据文件，聚合结果并写出可验证的报告。',
        concepts=['open', 'with', '项目相对路径', '数据解析', '文件报告'],
        objective='只用内置文件接口完成输入、解析、汇总与输出闭环。',
        prerequisites=['显式数据模型与构造校验'],
        explain='本应用支持项目内的真实文件读写，普通 open 的相对路径以项目根目录为基准，不需要 os、pathlib 或临时目录模块。示例声明 data/readings.csv，导入时会建立相应项目文件；with 确保正常和异常路径都关闭文件。读取时显式解析每行两个字段，再把同名观测值累计并排序写入 summary.txt。w 会覆盖已有文件，因此写前应明确覆盖意图。示例使用 UTF-8 项目文本；当前 open 不提供 CPython 的 encoding、newline 参数，也不承诺整个运行器是对不可信程序的隔离环境。',
        code=clean(report_source) + '\nreadings = load_readings("data/readings.csv")\ntotals = save_summary("summary.txt", readings)\nprint("readings:", len(readings))\nprint("names:", sorted(totals))\nwith open("summary.txt") as stream:\n    print(stream.read(), end="")\n',
        output='readings: 3\nnames: [\'room-a\', \'room-b\']\nroom-a,40\nroom-b,20\n',
        inputFixtures=readings_fixtures,
        pitfalls=['忘记声明输入文件，运行时才发现路径不存在。', '在未知目录写新文件，父目录必须先存在。', '用 w 打开已有报告却误以为是追加。', '把相对路径误认为相对当前源码目录；这里以项目根目录解析。']),
    120: dict(title='Python 120：生成器与协作式任务调度',
        summary='用轮转队列调度有限生成器，理解让出、完成、预算和取消。',
        concepts=['生成器', 'yield', '轮转调度', '协作式任务', '取消清理'],
        objective='实现确定的单线程协作调度，并验证公平顺序和清理行为。',
        prerequisites=['项目文件与可靠的 with 读写'],
        explain='协作调度把大任务拆成小步：每个生成器执行到 yield 就把控制权交还调度器。调度器每轮只推进一个任务一步，完成的生成器通过 StopIteration 退出队列。这是可在当前内置解释器上运行的调度模型，不需要 threading 或 asyncio，也不代表 CPU 并行执行。任务若在一次 next 内长时间计算或阻塞，其他任务仍须等待；合理的让出点才是响应性的来源。练习再加入产出步数预算和 close 清理，明确预算与真实时间超时的区别。',
        code=clean(scheduler_source) + '\nevents = round_robin([counter("a", 2), counter("b", 3)])\nprint("events:", events)\nprint("count:", len(events))\nprint("empty:", round_robin([]))\nprint("short first:", round_robin([counter("long", 2), counter("short", 1)]))\n',
        output='events: [\'a:1\', \'b:1\', \'a:2\', \'b:2\', \'b:3\']\ncount: 5\nempty: []\nshort first: [\'long:1\', \'short:1\', \'long:2\']\n',
        pitfalls=['以为生成器调度会自动让阻塞调用异步化。', '一轮内消费整个生成器，长任务会饿死短任务。', '没有捕获 StopIteration，正常完成变成未处理异常。', '把 yield 步数预算说成真实毫秒超时。']),
}

def dart_literal(value):
    if "'''" in value:
        raise ValueError('triple quote collision')
    return "r'''" + value + "'''"


source = TARGET.read_text(encoding='utf-8')
source = source.replace('测试与工程实践、综合项目与 CPython 生态（topics 061-120）。', '测试与工程实践、综合项目与离线工程（topics 061-120）。')
source = re.sub(r'/// 每个 `runtime == embedded`.*?const List<PythonTopic>', '/// 所有主示例和独立练习答案均面向本应用的内置 MicroPython；\n/// 答案具有独立的行为断言或精确输出，并声明各自需要的项目文件。\nconst List<PythonTopic>', source, flags=re.S)
for n in range(61, 117):
    start = source.index('  PythonTopic(\n    id: %d,' % n)
    end = source.index('  PythonTopic(\n    id: %d,' % (n + 1), start)
    block = source[start:end]
    task_pattern = re.compile(r'      PythonTask\(\n.*?\n      \),', re.S)
    originals = list(task_pattern.finditer(block))
    if len(originals) != len(tasks[n]):
        raise ValueError(('task count', n, len(originals), len(tasks[n])))
    for index, match in reversed(list(enumerate(originals, 1))):
        data = replacements[n, index]
        original = match.group(0)
        prefix = original[:original.index('        answer:')]
        for field in ('prompt', 'hint'):
            if data[field] is not None:
                prefix = re.sub(r'        ' + field + r':.*?(?=\n        (?:prompt|hint|answer):|\Z)',
                    lambda _: '        ' + field + ': ' + dart_literal(data[field]) + ',', prefix, flags=re.S)
        rendered = prefix + '        answer: ' + dart_literal(data['answer']) + ',\n'
        rendered += '        validation: ' + dart_literal(data['validation']) + ',\n'
        if data['output'] is not None:
            rendered += '        output: ' + dart_literal(data['output']) + ',\n'
        rendered += '      ),'
        block = block[:match.start()] + rendered + block[match.end():]
    source = source[:start] + block + source[end:]

def fixture_literal(files):
    return '<String, String>{' + ','.join(dart_literal(name) + ': ' + dart_literal(content) for name, content in files.items()) + '}'


rendered = []
for n, topic in new_topics.items():
    lines = ['  PythonTopic(', '    id: %d,' % n, "    level: 'advanced',"]
    for key in ('title', 'summary', 'objective', 'explain', 'code', 'output'):
        lines.append('    ' + key + ': ' + dart_literal(topic[key]) + ',')
    for key in ('concepts', 'prerequisites', 'pitfalls'):
        lines.append('    ' + key + ': [' + ','.join(dart_literal(item) for item in topic[key]) + '],')
    if topic.get('inputFixtures'):
        lines.append('    inputFixtures: ' + fixture_literal(topic['inputFixtures']) + ',')
    lines.append('    tasks: [')
    for index in (1, 2):
        data = replacements[n, index]
        lines.append('      PythonTask(')
        for key in ('prompt', 'hint', 'answer', 'validation'):
            lines.append('        ' + key + ': ' + dart_literal(data[key]) + ',')
        if data['fixtures']:
            lines.append('        inputFixtures: ' + fixture_literal(data['fixtures']) + ',')
        if data['output'] is not None:
            lines.append('        output: ' + dart_literal(data['output']) + ',')
        lines.append('      ),')
    lines.extend(['    ],', '  ),'])
    rendered.append('\n'.join(lines))
source = source[:source.index('  PythonTopic(\n    id: 117,')] + '\n'.join(rendered) + '\n];\n'
TARGET.write_text(source, encoding='utf-8', newline='\n')
print('Repaired', len(replacements), 'advanced answers in topics61-120')
