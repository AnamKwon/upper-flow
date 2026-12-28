"""Finish gate: decides from the clock and the files whether the work may be reported as finished.
python3 done.py start [minutes]                          once, before anything else (omit minutes if there is no time limit)
python3 done.py clock                                    only the time; use this while working
python3 done.py stop                                     give the job up or hand a question to the user
python3 done.py check FILE... [--src FILE...] [--same FILE...]   before writing the report; exit code 1 = not finished
--src: sources the deliverables are rendered from. A deliverable older than its source is stale; list it after --same if the late edit cannot change it."""
import hashlib, json, os, sys, tempfile, time

# one fixed place, because an agent's shell and its hooks can have different temp folders
home = f'/tmp/upper-flow-{os.getuid()}' if hasattr(os, 'getuid') else os.path.join(tempfile.gettempdir(), 'upper-flow'); os.makedirs(home, mode=0o700, exist_ok=True)
spot = lambda d: os.path.join(home, hashlib.sha1(os.path.realpath(d).encode()).hexdigest()[:16] + '.json')
state = spot(os.getcwd())
a = sys.argv[1:]
if a[:1] == ['hook']:
    # Stop hook of the plugin: the agent wants to end its turn. Hold it only for a job started here that is unfinished, has time left, and has not been held often already.
    try: d = json.load(sys.stdin).get('cwd') or os.getcwd()
    except ValueError: d = os.getcwd()
    p = spot(d)
    if not os.path.exists(p): sys.exit()
    s = json.load(open(p)); used = time.time() - s['t0']; lim = s['limit']; held = s.get('held', 0)
    if s.get('done') or used > (lim * .8 if lim else 7200) or held >= (6 if lim else 2): os.remove(p); sys.exit()
    s['held'] = held + 1; json.dump(s, open(p, 'w'))
    left = f' {(lim - used) / 60:.0f} minutes are left.' if lim else ''
    print(json.dumps({'decision': 'block', 'reason': f'The upper-flow job in this folder is not finished.{left} Run done.py check with the finished files and do what it says; if it says FINISHED, end. If something is still running in the background, wait for it. If the user has to answer a question first or asked you to stop, run `done.py stop` and end.'})); sys.exit()
if a[:1] == ['stop']:
    if os.path.exists(state): os.remove(state)
    sys.exit(print('finish check switched off'))
if not a or a[0] not in ('start', 'check', 'clock'): sys.exit(__doc__)
if a[0] == 'start':
    json.dump(dict(t0=time.time(), limit=float(a[1]) * 60 if len(a) > 1 else None, passes=[]), open(state, 'w')); print('clock started', (a[1] + ' min' if len(a) > 1 else '(no limit)') + '. Next: the skill upper-plan. Write plan.md (one fact that decides things; parts or contents; storyboard or booking rules) before any code.'); sys.exit()
s = json.load(open(state)) if os.path.exists(state) else dict(t0=time.time(), limit=None, passes=[])
used = time.time() - s['t0']; left = s['limit'] - used if s['limit'] else None
clock = f'{used / 60:.0f} min used' + (f', {left / 60:.0f} left' if s['limit'] else '')
def render():   # a render that was stopped from outside is noticed here and not minutes later
    p = 'frames/_state.json'
    if not os.path.exists(p): return ''
    r = json.load(open(p))
    if r.get('finished'): return ''
    try: os.kill(r['pid'], 0); return f"; a render is running, {max(0, r['ends'] - time.time()) / 60:.0f} min planned"
    except (OSError, KeyError): return '; THE RENDER HAS STOPPED before its end: run the same final.py command again, finished frames are kept'
def listed(mark): return [l.strip() for l in open('defects.md', encoding='utf-8') if l.strip().startswith(f'- [{mark}]')] if os.path.exists('defects.md') else []
if a[0] == 'clock': sys.exit(print(clock + render()))
g = {'files': [], '--src': [], '--same': []}; k = 'files'
for x in a[1:]:
    if x in g: k = x
    else: g[k].append(x)
if not g['files']: sys.exit('name every file that is delivered')
if all(f.endswith('.blend') or os.path.basename(f).startswith('build') for f in g['files']): sys.exit(f'NOT FINISHED ({clock}): a check needs the finished files (picture, video, page), not only sources.')
missing = [f for f in g['files'] if not os.path.exists(f) or not os.path.getsize(f)]
if missing: sys.exit(f'NOT FINISHED ({clock}): missing or empty: ' + ', '.join(missing))
new = max((os.path.getmtime(f) for f in g['--src']), default=0)
stale = [f for f in g['files'] if any(x.endswith('.blend') for x in g['files']) and f not in g['--src'] and f not in g['--same'] and os.path.getmtime(f) < new - 2]
if stale and (left is None or left > 90): sys.exit(f'NOT FINISHED ({clock}): older than its source: ' + ', '.join(stale) + '. Render again so that all files show the same version.')
def rig():   # what the rig test said about the file that is delivered
    import glob
    blend = next((f for f in g['files'] + g['--src'] if f.endswith('.blend')), 'model.blend' if os.path.exists('model.blend') else None)
    tests = [(os.path.getmtime(f), json.load(open(f))) for f in glob.glob('*/result.json') if '"rigkit"' in open(f).read()]
    src = ''.join(open(f, errors='ignore').read() for f in glob.glob('*.py'))
    if not blend or not (tests or 'rigkit' in src or 'upper_arm' in src): return ''
    run = '`rigkit.py model.blend rigtest` (skill upper-character)'
    if not tests: return f'this character has no rig test. Run {run}.'
    t = max(tests, key=lambda x: x[0])[1]
    if os.path.getmtime(blend) > t['mtime'] + 1: return f'the model was changed after its last rig test. Run {run} again.'
    keep = [l.lower() for l in listed('k')]
    todo = [x for x in t['faults'] if 'leave it' not in x and not any(x.split('   <-')[0].split(':')[0].lower() in l for l in keep)]
    return '' if not todo else f'the rig test of this file still names {len(todo)} faults. First: ' + ' / '.join(x[:170] for x in todo[:3]) + '. Correct them, save, test again. Not seen in the clip is no reason, the rig is used in other poses. A line that is a false alarm: copy its beginning into defects.md as "- [k] TORN in sit: because ...".'
r = rig()
if r and (left is None or left > .12 * s['limit']): sys.exit(f'NOT FINISHED ({clock}): {r}')
now = {f: hashlib.sha1(open(f, 'rb').read()).hexdigest() for f in g['files']}
page = any(f.endswith(('.html', '.css', '.js')) for f in g['files'])   # a page: rounds are limited by the budget of looks in web.md, not by the clock
if listed('x'): s['worked'] = True   # defects.md may be tidied away before the last check
P = s['passes']; short = left is not None and left < .2 * s['limit']
todo = listed(' ')
if P and P[-1] == now and not short and (todo or not listed('x')): sys.exit(f'NOT FINISHED ({clock}): nothing has changed since the last check. ' + (f'{len(todo)} lines in defects.md are open, first: {todo[0][:160]}' if todo else 'There is no defects.md: do the skill upper-inspect.'))
if P and set(P[-1]) != set(now): P.clear()   # another set of files: count its passes from the start
quick = bool(not page and P and s['limit'] and used - s.get('last', 0) < .08 * s['limit'])   # a pass of a minute or two is a touch-up, not a pass
if quick: P[-1] = now
else: P.append(now); s['last'] = used
json.dump(s, open(state, 'w'))
again = not short and len(P) < 3 and (bool(todo) or not s.get('worked')) if page else not short and (len(P) == 1 or bool(todo) or not listed('x') or (left is not None and left > .5 * s['limit'] and len(P) < 4))
if again and page: sys.exit(f"NOT FINISHED ({clock}): " + (f'{len(todo)} lines of defects.md are open, first: {todo[0][:160]}. Repair them all in one edit, look once at a board of what changed, mark them - [x], run this check again.' if todo else 'the page has not been inspected yet. One capture script, board.py, all boards in one message, all lines into defects.md, one edit for all repairs, one second look (references/web.md). Then run this check again.'))
if again: sys.exit(f"NOT FINISHED ({clock}): the files are complete, now do round {len(P) + 1} of the skill upper-inspect.\n" + ('That was a touch-up of a minute or two; it does not count as a pass.\n' if quick else '') + """1. Keep a copy of the current files. Enlarge them with zoom.py and open every piece as a stranger would.
2. One line per piece in defects.md: - [ ] where | reads as | wrong because | cause | rebuild or adjust.
3. Work off the list, largest first; touch nothing that is not on it. Compare before and after, keep only what is plainly better, mark it - [x].
4. Run this check again.""" + (f'\nOpen now: {len(todo)}, first: {todo[0][:160]}' if todo else ''))
s['done'] = True; json.dump(s, open(state, 'w'))
print(f'FINISHED ({clock}, {len(P)} passes). Write the report.')
