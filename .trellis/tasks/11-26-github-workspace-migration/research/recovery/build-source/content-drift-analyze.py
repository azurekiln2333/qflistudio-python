import json
from collections import Counter
from pathlib import Path

core = Path(r'D:\MyNewProjects\qfli_studio_core')
root = Path(r'D:\MyNewProjects\qfli_python')

cur_t = json.loads((core / 'assets/content/tutorials.json').read_bytes().decode('utf-8'))
cur_e = json.loads((core / 'assets/content/examples.json').read_bytes().decode('utf-8'))
inv = json.loads((root / 'build/python-content-original-shipped.json').read_bytes().decode('utf-8'))

print('tutorials.json updatedAt =', cur_t.get('updatedAt'), 'entries =', len(cur_t['entries']))
print('examples.json  updatedAt =', cur_e.get('updatedAt'), 'entries =', len(cur_e['entries']))
langs_t = Counter(e.get('language') for e in cur_t['entries'])
langs_e = Counter(e.get('language') for e in cur_e['entries'])
print('tutorial languages =', dict(sorted(langs_t.items(), key=lambda x: str(x[0]))))
print('example  languages =', dict(sorted(langs_e.items(), key=lambda x: str(x[0]))))


def canon(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=False)


by_topic = {}
for u in inv['units']:
    by_topic.setdefault(u['topic'], {})[u['kind']] = u

tut = {e['id']: e for e in cur_t['entries'] if e.get('language') == 'python'}
exa = {e['id']: e for e in cur_e['entries'] if e.get('language') == 'python'}

mismatch = []
for topic in range(1, 121):
    tid = f'python-tutorial-{topic:03d}'
    eid = f'python-example-{topic:03d}'
    entry = tut.get(tid)
    if entry is None:
        mismatch.append((tid, 'missing tutorial'))
        continue
    lessons = entry.get('lessons') or []
    if not lessons:
        mismatch.append((tid, 'no lesson'))
        continue
    lesson = lessons[0]
    inv_lesson = by_topic[topic]['aggregate-lesson']
    inv_example = by_topic[topic]['aggregate-example']
    if canon(lesson.get('code')) != canon(inv_lesson.get('code')):
        mismatch.append((tid, 'lesson.code'))
    if canon(lesson.get('output')) != canon(inv_lesson.get('expectedOutput')):
        mismatch.append((tid, 'lesson.output'))
    if canon(lesson.get('inputFixtures') or {}) != canon(inv_lesson.get('inputFixtures') or {}):
        mismatch.append((tid, 'lesson.fixtures'))
    ex = exa.get(eid)
    if ex is None:
        mismatch.append((eid, 'missing example'))
    else:
        if canon(ex.get('code')) != canon(inv_example.get('code')):
            mismatch.append((eid, 'example.code'))
        if canon(ex.get('expectedOutput')) != canon(inv_example.get('expectedOutput')):
            mismatch.append((eid, 'example.output'))
        if canon(ex.get('inputFixtures') or {}) != canon(inv_example.get('inputFixtures') or {}):
            mismatch.append((eid, 'example.fixtures'))
    exercises = lesson.get('exercises') or []
    inv_answers = [u for u in inv['units'] if u['topic'] == topic and u['kind'] == 'aggregate-answer']
    if len(exercises) != len(inv_answers):
        mismatch.append((tid, f'exercise count {len(exercises)} vs {len(inv_answers)}'))
    else:
        for index, (raw, inv_row) in enumerate(zip(exercises, inv_answers)):
            if canon(raw.get('answer')) != canon(inv_row.get('answer')):
                mismatch.append((f'{tid}:answer-{index + 1}', 'answer'))
            if canon(raw.get('validation')) != canon(inv_row.get('validation')):
                mismatch.append((f'{tid}:answer-{index + 1}', 'validation'))
            if canon(raw.get('expectedOutput')) != canon(inv_row.get('expectedOutput')):
                mismatch.append((f'{tid}:answer-{index + 1}', 'output'))

print('python payload mismatches =', len(mismatch))
for row in mismatch[:15]:
    print('  ', row)

# non-python stability against the recorded foreign count
foreign = json.loads((root / 'build/python-content-foreign-before.json').read_bytes().decode('utf-8'))
print('foreign snapshot keys =', list(foreign))
for key in foreign:
    snap = foreign[key]
    if isinstance(snap, dict) and 'entries' in snap:
        print(f'  {key}: entries={len(snap["entries"])}')
    elif isinstance(snap, list):
        print(f'  {key}: list={len(snap)}')
    else:
        print(f'  {key}: {type(snap).__name__}')
print('current non-python tutorials =', len(cur_t['entries']) - langs_t.get('python', 0))
print('current non-python examples  =', len(cur_e['entries']) - langs_e.get('python', 0))