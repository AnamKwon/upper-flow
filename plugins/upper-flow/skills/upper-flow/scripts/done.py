"""Finish gate: decides from the clock and the files whether the work may be reported as finished.
python3 done.py start [minutes]                          once, before anything else (omit minutes if there is no time limit)
python3 done.py clock                                    only the time; use this while working
python3 done.py stop                                     give the job up or hand a question to the user
python3 done.py check FILE... [--src FILE...] [--same FILE...]   before writing the report; exit code 1 = not finished
--src: sources the deliverables are rendered from. Check rendered files against their sources. List a render after --same only if the newer edit cannot affect it. Live page assets are read when opened."""
import hashlib, json, os, sys, tempfile, time

# one fixed place, because an agent's shell and its hooks can have different temp folders
home = f'/tmp/upper-flow-{os.getuid()}' if hasattr(os, 'getuid') else os.path.join(tempfile.gettempdir(), 'upper-flow'); os.makedirs(home, mode=0o700, exist_ok=True)
spot = lambda d: os.path.join(home, hashlib.sha1(os.path.realpath(d).encode()).hexdigest()[:16] + '.json')
state = spot(os.getcwd())
def clay(d): return os.path.exists(os.path.join(d, 'scene.json')) and not any(f.endswith('.blend') for f in os.listdir(d))
def enlarge(d):   # a clay job has its own close-ups on one sheet; four pieces of zoom.py are four pictures to pay for in every later call
    return "add close-ups to the look sheet with `clay look scene.json -o out/ --zoom 'face,hands,ID'` (not zoom.py, no final render) and open `out/look.png` once" if clay(d) else 'enlarge every delivered file with zoom.py and open every piece'
def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fp:
        for chunk in iter(lambda: fp.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def changed_since_check(d, verified):
    changed = []
    for name, previous in verified.items():
        try:
            if digest(os.path.join(d, name)) == previous: continue
        except OSError:
            pass
        changed.append(name)
    return changed

def listed(mark, directory='.'):
    notes = os.path.join(directory, 'defects.md')
    if not os.path.isfile(notes): return []
    with open(notes, encoding='utf-8') as stream:
        return [l.strip() for l in stream if l.strip().startswith(f'- [{mark}]')]

a = sys.argv[1:]
def clear_preview(p):
    try: os.remove(p + '.preview')
    except FileNotFoundError: pass

def preview(event):
    # Opt in with start. Consume the offer atomically, independent of Stop's checks.
    if not isinstance(event, dict) or event.get('hook_event_name') != 'PostToolUse': return
    cwd = event.get('cwd')
    if not isinstance(cwd, str) or not os.path.isabs(cwd): return
    p = spot(cwd)
    if not os.path.isfile(p) or os.path.exists(p + '.preview'): return
    kind, data = event.get('tool_name'), event.get('tool_input')
    if not isinstance(data, dict) or event.get('error') or event.get('is_error'): return
    result = event.get('tool_response')
    if isinstance(result, dict) and (result.get('exit_code') or result.get('is_error') or result.get('success') is False): return
    if isinstance(result, str) and result.startswith(('Exit code: ', 'Process exited with code ')):
        if result.splitlines()[0].split()[-1] != '0': return
    field = {'Bash':'command', 'apply_patch':'command', 'Write':'content', 'Edit':'new_string'}.get(kind)
    body = data.get(field) if field else None
    if not isinstance(body, str) or len(body) < 6000: return
    if kind == 'Bash':
        import re
        write = r'(?m)(?:^|[;&|])\s*(?:cat\s*(?:>>?|<<[^\n]*>)|tee\s|apply_patch\b)|\.(?:write_text|write_bytes)\s*\(|\bopen\([^\n]*,[ \t]*["\x27][wax]'
        if not re.search(write, body): return
    with open(p) as f: job = json.load(f)
    age = time.time() - job['t0']
    if not job.get('offer') or job.get('done') or job.get('passes') or not 0 <= age < 0.65 * (job.get('limit') or 7200): return
    with open(p + '.preview', 'x'):
        cue = ('Before expanding this draft, open a cheap preview of the focal action now. '
               'For an interaction show the changed state. For motion show the instant of contact. '
               'What looks wrong at actual size? Change the largest visible cause first and reopen the same view. '
               'If the preview already works, keep building.')
        print(json.dumps({'hookSpecificOutput': {'hookEventName':'PostToolUse', 'additionalContext':cue}}))

if a[:1] == ['preview']:
    try: preview(json.load(sys.stdin))
    except (OSError, ValueError, KeyError, TypeError): pass
    sys.exit()
if a[:1] == ['hook']:
    # Stop hook of the plugin: the agent wants to end its turn. Hold it only for a job started here that is unfinished, has time left, and has not been held often already.
    try: d = json.load(sys.stdin).get('cwd') or os.getcwd()
    except ValueError: d = os.getcwd()
    p = spot(d)
    if not os.path.exists(p): sys.exit()
    s = json.load(open(p)); used = time.time() - s['t0']; lim = s['limit']; held = s.get('held', 0)
    changed = changed_since_check(d, s.get('verified', {})) if s.get('done') else []
    if s.get('done') and listed(' ', d): changed.append('defects.md')
    expired = used >= (lim - 15 if changed else lim * .8) if lim else used > 7200
    if (s.get('done') and not changed) or expired or held >= (6 if lim else 2): clear_preview(p); os.remove(p); sys.exit()
    s['held'] = held + 1; json.dump(s, open(p, 'w'))
    left = f' {(lim - used) / 60:.0f} minutes are left.' if lim else ''
    todo_ = 'Do the next round of the skill upper-inspect: ' + enlarge(d) + ', write what is wrong into defects.md (keep that file), repair it largest first, then run done.py check with the finished files.' if clay(d) else 'Run done.py check with the finished files and do what it says; if it says FINISHED, end.'
    if changed:
        todo_ = 'Files changed or disappeared after the last check: ' + ', '.join(changed[:5]) + '. Verify the affected output again and run done.py check with the final files and sources.'
    print(json.dumps({'decision': 'block', 'reason': f'The upper-flow job in this folder is not finished.{left} {todo_} If something is still running in the background, wait for it. If the user has to answer a question first or asked you to stop, run `done.py stop` and end.'})); sys.exit()
if a[:1] == ['stop']:
    clear_preview(state)
    if os.path.exists(state): os.remove(state)
    sys.exit(print('finish check switched off'))
if not a or a[0] not in ('start', 'check', 'clock'): sys.exit(__doc__)
if a[0] == 'start':
    clear_preview(state)
    json.dump(dict(t0=time.time(), limit=float(a[1]) * 60 if len(a) > 1 else None, passes=[], offer=True), open(state, 'w')); print('clock started', (a[1] + ' min' if len(a) > 1 else '(no limit)') + '. Continue the selected workflow. Inspect existing work before editing.'); sys.exit()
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
if a[0] == 'clock': sys.exit(print(clock + render()))
g = {'files': [], '--src': [], '--same': []}; k = 'files'
for x in a[1:]:
    if x in g: k = x
    else: g[k].append(x)
previous = s.pop('verified', {})
if s.pop('done', False):
    json.dump(s, open(state, 'w'))
if not g['files']: sys.exit('name every file that is delivered')
if all(f.endswith('.blend') or os.path.basename(f).startswith('build') for f in g['files']): sys.exit(f'NOT FINISHED ({clock}): a check needs the finished files (picture, video, page), not only sources.')
missing = [f for f in g['files'] + g['--src'] if not os.path.isfile(f) or not os.path.getsize(f)]
if missing: sys.exit(f'NOT FINISHED ({clock}): missing or empty: ' + ', '.join(missing))
new = max((os.path.getmtime(f) for f in g['--src']), default=0)
rendered = ('.blend', '.png', '.jpg', '.jpeg', '.webp', '.gif', '.mp4', '.webm', '.mov', '.pdf', '.exr')
stale = [f for f in g['files'] if f.lower().endswith(rendered)
         and f not in g['--src'] and f not in g['--same'] and os.path.getmtime(f) < new - 2]
if stale:
    sys.exit(f'NOT FINISHED ({clock}): older than its source: ' + ', '.join(stale) + '. Render the affected files again.')
def rig():   # what the rig test said about the file that is delivered
    import glob
    declared = g['files'] + g['--src']
    blend = next((f for f in declared if f.lower().endswith('.blend')), None)
    if not blend: return ''
    tests = []
    for path in glob.glob('*/result.json'):
        try:
            with open(path, encoding='utf-8') as stream:
                report = json.load(stream)
        except (ValueError, OSError):
            continue
        if isinstance(report, dict) and report.get('rigkit') and report.get('blend') == os.path.basename(blend):
            tests.append((os.path.getmtime(path), report))
    if not tests:
        for name in declared:
            if not name.endswith('.py'): continue
            with open(name, errors='ignore') as stream:
                source = stream.read()
            if 'rigkit' in source or 'upper_arm' in source: break
        else: return ''
    run = '`rigkit.py model.blend rigtest` (skill upper-character)'
    if not tests: return f'this character has no rig test. Run {run}.'
    t = max(tests, key=lambda x: x[0])[1]
    if os.path.getmtime(blend) > t['mtime'] + 1: return f'the model was changed after its last rig test. Run {run} again.'
    keep = [l.lower() for l in listed('k')]
    todo = [x for x in t['faults'] if 'leave it' not in x and not any(x.split('   <-')[0].split(':')[0].lower() in l for l in keep)]
    return '' if not todo else f'the rig test of this file still names {len(todo)} faults. First: ' + ' / '.join(x[:170] for x in todo[:3]) + '. Correct them, save, test again. Not seen in the clip is no reason, the rig is used in other poses. A line that is a false alarm: copy its beginning into defects.md as "- [k] TORN in sit: because ...".'
r = rig()
if r: sys.exit(f'NOT FINISHED ({clock}): {r}')
now = {f: digest(f) for f in dict.fromkeys(g['files'] + g['--src'])}
for f in g['files']:
    if os.path.basename(f) != 'video.mp4': continue
    record = os.path.join(os.path.dirname(f), 'frames', '_state.json')
    if not os.path.isfile(record): continue
    try:
        with open(record) as stream:
            movie = json.load(stream)
    except (ValueError, OSError):
        sys.exit(f'NOT FINISHED ({clock}): cannot read {record}. Check the render.')
    if not isinstance(movie,dict) or movie.get('finished') is not True or movie.get('repeated_frames'):
        sys.exit(f'NOT FINISHED ({clock}): incomplete or invalid render record {record}.')
    if 'video_requested' not in movie: continue  # older completed renders predate frame counts
    models = [h for path,h in now.items() if path.lower().endswith('.blend')]
    if models and 'blend' in movie and movie['blend'] not in models and f not in g['--same']:
        sys.exit(f'NOT FINISHED ({clock}): {f} was rendered from a different model. Render the affected frames again.')
    count = movie.get('total_frames')
    if not (movie.get('video_requested') is True
            and all(type(movie.get(k)) is int for k in ('total_frames','real_frames','repeated_frames'))
            and count > 0 and movie.get('real_frames') == count
            and movie.get('repeated_frames') == 0 and movie.get('video_sha256') == now[f]):
        sys.exit(f'NOT FINISHED ({clock}): {f} is partial or differs from the last complete render. Verify all frames with final.py.')
page = any(f.endswith(('.html', '.css', '.js')) for f in g['files'])
P = s['passes']
todo = listed(' ')
if P and set(P[-1]) != set(now): P.clear()
if not P or P[-1] != now: P.append(now)
json.dump(s, open(state, 'w'))
# Cleaned notes are reusable only for the identical verified output and dependencies.
inspected = listed('x') or (not os.path.exists('defects.md') and previous == now)
if todo or not inspected:
    if todo:
        reason = f"{len(todo)} open findings in defects.md. First: {todo[0][:160]}. Fix the cause, repeat the affected checks and update the findings."
    elif page:
        reason = 'Use upper-inspect to verify the page at desktop and phone widths and exercise the main journey. Record what passed or was fixed as - [x] in defects.md.'
    else:
        reason = 'Use upper-inspect to check the actual result and the highest-risk detail. Record what passed or was fixed as - [x] in defects.md.'
    sys.exit(f'NOT FINISHED ({clock}): {reason} Then run this check again.')
s['verified'] = now
s['done'] = True; json.dump(s, open(state, 'w'))
print(f'FINISHED ({clock}, {len(P)} checked versions). Write the report.')
