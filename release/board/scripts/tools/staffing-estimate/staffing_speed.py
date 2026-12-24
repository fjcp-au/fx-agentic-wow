import json, collections, statistics as st
from datetime import datetime

MOVES = str(__import__('pathlib').Path.home() / 'Development/fx-agents/fx-agents-arch/docs/queues/moves.jsonl')
ORDER = ['analyse', 'review-analysis', 'design', 'review-design', 'review-arch', 'code', 'review-code',
         'build-test', 'test', 'review-test', 'regression', 'build-release', 'publish', 'install', 'switch-over']
RANK = {s: i for i, s in enumerate(ORDER)}
ts = lambda s: datetime.fromisoformat(s).timestamp()
stage = lambda s: s.rsplit('-', 1)[0]
moves = collections.defaultdict(list)
for l in open(MOVES):
    d = json.loads(l)
    moves[d['item'][-6:]].append((ts(d['time']), d['to']))
CAP = 12 * 60
wait = collections.defaultdict(list); doing = collections.defaultdict(list); per = []
for it, ms in moves.items():
    ms.sort()
    tos = [m[1] for m in ms]
    if not (ms[0][0] > ts('2026-12-14T00:00:00+08:00') and ('switch-over-done' in tos or 'closed' in tos) and 'code-doing' in tos):
        continue
    wt = dt = 0.0; sb = 0
    for (t0, to0), (t1, to1) in zip(ms, ms[1:]):
        m = (t1 - t0) / 60
        if to0.endswith('-todo') and to1.endswith('-doing') and m < CAP:
            wait[stage(to0)].append(m); wt += m
        elif to0.endswith('-doing') and m < CAP * 4:
            doing[stage(to0)].append(m); dt += m
        a, b = stage(to0), stage(to1)
        if a in RANK and b in RANK and RANK[b] < RANK[a] and to1.endswith('-todo'):
            sb += 1
    per.append((wt, dt, sb, (ms[-1][0] - ms[0][0]) / 60))
print('items', len(per))
f = lambda i: (round(st.median(p[i] for p in per)), round(st.mean(p[i] for p in per)))
print('wall min med/mean', f(3), 'wait', f(0), 'doing', f(1))
print('sendbacks mean', round(st.mean(p[2] for p in per), 2), 'items with any', sum(1 for p in per if p[2]))
for k in ORDER:
    w = wait.get(k, [0]); d = doing.get(k, [0])
    print(f'{k:16s} wait n={len(w):4d} med={st.median(w):6.1f} mean={st.mean(w):7.1f} | doing n={len(d):4d} med={st.median(d):6.1f} mean={st.mean(d):7.1f}')
