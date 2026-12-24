import json, glob, os, re, sys, statistics as st, collections
from datetime import datetime

LOGS = os.path.expanduser('~/.local/state/fx-agents/logs/fx-microharness/')
MOVES = str(__import__('pathlib').Path.home() / 'Development/fx-agents/fx-agents-arch/docs/queues/moves.jsonl')
P_READ, P_WRITE, P_IN, P_OUT = 0.20, 5.0, 4.0, 20.0  # $/MTok Opus 5.5
SON = 0.6
REVIEWERS = ('analysis-reviewer', 'design-reviewer', 'code-reviewer', 'arch-reviewer', 'test-reviewer')
ORDER = ['analyse', 'review-analysis', 'design', 'review-design', 'review-arch', 'code', 'review-code',
         'build-test', 'test', 'review-test', 'regression', 'build-release', 'publish', 'install', 'switch-over']
RANK = {s: i for i, s in enumerate(ORDER)}


def ts(s):
    return datetime.fromisoformat(s).timestamp()


def role_of(name):
    m = re.search(r'bli-(\d{6})-(.+)$', name)
    if not m:
        return None, None
    return m.group(1), m.group(2)


def is_rev(role):
    return any(role.startswith(r) for r in REVIEWERS)


def weight(role):
    # Opus roles: reviewers and crossing designers (designer counted medium)
    return 1.0 if is_rev(role) else SON


def cost(read, write, inp_uncached, out, w=1.0):
    return w * (read * P_READ + write * P_WRITE + inp_uncached * P_IN + out * P_OUT) / 1e6


# ---- usage lines
calls = collections.defaultdict(list)  # (item, agent) -> [(t, input, read, write, out, cause)]
last = {}
pat = re.compile(r'^(\S+) .*event: usage (\{.*\})$')
for f in sorted(glob.glob(LOGS + '2026-*.log')):
    for line in open(f, errors='replace'):
        if 'event: usage ' not in line:
            continue
        m = pat.match(line.rstrip())
        if not m:
            continue
        try:
            d = json.loads(m.group(2))
        except Exception:
            continue
        a = d['conversation']
        key = (a, d['input'], d['cache_read'], d['cache_created'])
        if last.get(a) == key:
            continue
        last[a] = key
        item, role = role_of(a)
        if not item:
            continue
        calls[(item, a)].append((ts(m.group(1)), d['input'] or 0, d['cache_read'] or 0, d['cache_created'] or 0, d['output'] or 0, d['cause']))

# ---- moves
moves = collections.defaultdict(list)
for l in open(MOVES):
    d = json.loads(l)
    moves[d['item'][-6:]].append((ts(d['time']), d['from'], d['to'], d.get('by'), d['item']))

done_items = []
for it, ms in moves.items():
    ms.sort()
    tos = [m[2] for m in ms]
    if ('switch-over-done' in tos or 'closed' in tos) and ms[0][0] > ts('2026-12-14T00:00:00+08:00') and any(k[0] == it for k in calls):
        # skip split children/parents quickly: need an analyse stage start
        if 'analyse-doing' in tos or 'design-doing' in tos or 'code-doing' in tos:
            done_items.append(it)

print('items', len(done_items), file=sys.stderr)

BASE = 61000  # first call of an item agent
ROLE_ADD = 12000  # extra write when one agent switches role (role files + memory)
COMPACT = 167000
AFTER_COMPACT = 65000
TTL = 3600


def chain(seq, base, w, switches=0):
    """seq: time-ordered calls of one agent, each (t, growth_write, out); returns cost, calls, tokens."""
    ctx = base
    c = cost(0, base, 0, 0, w)  # first call writes base
    t_prev = None
    reads = writes = base
    for (t, grow, out) in seq:
        if t_prev is not None and t - t_prev > TTL:
            c += cost(0, ctx, 0, 0, w); writes += ctx  # cache expired: rewrite
            rd = 0
        else:
            rd = ctx
        c += cost(rd, grow, 0, out, w)
        reads += rd; writes += grow
        ctx += grow
        if ctx > COMPACT:
            ctx = AFTER_COMPACT
            c += cost(0, ctx, 0, 0, w); writes += ctx
        t_prev = t
    c += cost(0, ROLE_ADD * switches, 0, 0, w)
    return c


rows = []
for it in done_items:
    ag = {a: v for (i, a), v in calls.items() if i == it}
    if not ag:
        continue
    actual = 0.0; c_opus = 0.0
    doer, chk = [], []
    nsw = 0
    ncalls = 0
    for a, v in ag.items():
        v.sort()
        role = role_of(a)[1]
        w = weight(role)
        for (t, inp, rd, wr, out, cause) in v:
            unc = max(0, inp - rd - wr)
            actual += cost(rd, wr, unc, out, w); c_opus += cost(rd, wr, unc, out, 1.0)
        ncalls += len(v)
        # growth per call (skip the first call of each agent: it is the base)
        for (t, inp, rd, wr, out, cause) in v[1:]:
            (chk if is_rev(role) else doer).append((t, wr if cause != 'idle-gap' and cause != 'after-compaction' else 0, out))
    allc = sorted(doer + chk)
    nsw = len(ag) - 1
    A_opus = chain(allc, BASE, 1.0)
    A_son = chain(allc, BASE, SON)
    D_opus = chain(allc, BASE, 1.0, nsw)
    D_son = chain(allc, BASE, SON, nsw)
    doer.sort(); chk.sort()
    B = chain(doer, BASE, SON) + (chain(chk, BASE, 1.0) if chk else 0)
    B_son = chain(doer, BASE, SON) + (chain(chk, BASE, SON) if chk else 0)
    B_allopus = chain(doer, BASE, 1.0) + (chain(chk, BASE, 1.0) if chk else 0)
    rows.append(dict(C_opus=c_opus, C_son=c_opus*SON, item=it, agents=len(ag), calls=ncalls, C=actual, A_son=A_son, A_opus=A_opus,
                     B=B, B_son=B_son, B_opus=B_allopus, D_son=D_son, D_opus=D_opus))

def med(k): return st.median(r[k] for r in rows)
def mean(k): return st.mean(r[k] for r in rows)

out = {'n': len(rows)}
for k in ['agents', 'calls', 'C_opus', 'C_son', 'C', 'A_son', 'A_opus', 'B', 'B_son', 'B_opus', 'D_son', 'D_opus']:
    out[k] = (round(med(k), 2), round(mean(k), 2))
print(json.dumps(out, indent=1))
tot = {k: round(sum(r[k] for r in rows), 1) for k in ['C', 'C_opus', 'C_son', 'A_son', 'A_opus', 'B', 'B_son', 'B_opus', 'D_son', 'D_opus']}
print('totals', tot)
# per item size buckets by calls
rows.sort(key=lambda r: r['calls'])
thirds = [rows[:len(rows)//3], rows[len(rows)//3:2*len(rows)//3], rows[2*len(rows)//3:]]
for nm, g in zip(['small', 'mid', 'large'], thirds):
    print(nm, 'n', len(g), 'calls med', st.median(r['calls'] for r in g),
          {k: round(st.median(r[k] for r in g), 2) for k in ['C_son', 'A_son', 'B_son', 'D_son', 'C_opus', 'A_opus', 'B_opus', 'D_opus']})

# ---- speed from moves
def stage(s): return s.rsplit('-', 1)[0]
hand = collections.defaultdict(list)   # transition kind -> minutes
work = collections.defaultdict(list)
elapsed = []
sendbacks = 0
nitems = 0
perit = []
for it in done_items:
    ms = moves[it]
    if not ms: continue
    nitems += 1
    elapsed.append((ms[-1][0] - ms[0][0]) / 60)
    h_total = w_total = 0.0
    sb = 0
    for (t0, f0, to0, *_), (t1, f1, to1, *_) in zip(ms, ms[1:]):
        if to0 not in [] and to0.endswith('-doing') and to1.endswith('-done') and stage(to0) == stage(to1):
            work[stage(to0)].append((t1 - t0) / 60); w_total += (t1 - t0) / 60
        elif to0.endswith('-done') and to1.endswith('-todo'):
            hand['done->next todo'].append((t1 - t0) / 60); h_total += (t1 - t0) / 60
        elif to0.endswith('-todo') and to1.endswith('-doing'):
            hand['todo->doing (' + stage(to0) + ')'].append((t1 - t0) / 60); h_total += (t1 - t0) / 60
        if stage(to1) in RANK and stage(to0) in RANK and RANK[stage(to1)] < RANK[stage(to0)]:
            sb += 1
    sendbacks += sb
    perit.append((h_total, w_total, sb))
print('items', nitems, 'elapsed min median/mean', round(st.median(elapsed)), round(st.mean(elapsed)))
print('handoff min per item median/mean', round(st.median(p[0] for p in perit)), round(st.mean(p[0] for p in perit)))
print('work (doing->done) min per item median/mean', round(st.median(p[1] for p in perit)), round(st.mean(p[1] for p in perit)))
print('sendbacks per item mean', round(sendbacks / nitems, 2), 'items with any', sum(1 for p in perit if p[2]))
for k, v in sorted(hand.items()):
    print('H', k, len(v), 'median', round(st.median(v), 1), 'mean', round(st.mean(v), 1), 'p90', round(sorted(v)[int(len(v) * .9)], 1))
for k, v in work.items():
    print('W', k, len(v), 'median', round(st.median(v), 1), 'mean', round(st.mean(v), 1))
