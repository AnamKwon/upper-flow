"""Recalculate and check the published measurements. Standard library, Python 3.10+."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
# Historical USD per million tokens. Order follows FIELDS.
PRICES = {'Sol': ('2', '.1', '10'), 'Astra': ('8', '.4', '40'),
          'Sonnet': ('2', '.1', '10', '2.5', '4'), 'Opus': ('4', '.2', '20', '5', '8')}
FIELDS = ('fresh', 'cached', 'output', 'write_5m', 'write_1h')
LABELS = {('Sonnet', '-'): 'Sonnet', ('Sonnet', '0.34.0'): 'Sonnet34',
          ('Sonnet', '0.42.0'): 'Sonnet42', ('Opus', '-'): 'Opus', ('Opus', '0.42.0'): 'Opus42'}
CANDIDATES = ('Sonnet34', 'Sonnet42')
ARMS = ('Sonnet', *CANDIDATES, 'Opus')
AXES = {'hold77-web': {'concept', 'craft', 'usable'},
        'hold77-story': {'fit', 'voice', 'structure', 'invention'},
        'hold77-3d': {'model', 'render'}}
JUDGES = ('Astra', 'Opus')


def rows(name):
    with (HERE / name).open(newline='', encoding='utf-8') as file:
        return list(csv.DictReader(file))


def amount(row):
    prices = PRICES[row['model']]
    tokens = [int(row[k]) for k in FIELDS[:len(prices)]]
    if min(tokens) < 0:
        raise ValueError('negative tokens')
    total = sum(Decimal(rate)*n for rate, n in zip(prices, tokens, strict=True)) / 1_000_000
    if abs(total - Decimal(row['usd'])) > Decimal('0.00000001'):
        raise ValueError('cost mismatch for ' + row['task'])
    return total


def unique(items, key):
    result = {}
    for row in items:
        k = key(row)
        if k in result:
            raise ValueError(f'duplicate row {k}')
        result[k] = row
    return result


def production(items):
    if not items:
        raise ValueError('missing production rows')
    data = unique(items, lambda r: (r['task'], r['model'], r['plugin']))
    for key, r in data.items():
        tools = ('Bash', 'Edit', 'Read', 'Skill', 'Write') if 'turns' in r else ('exec', 'wait', 'sleep')
        if sum(int(r[t]) for t in tools) != int(r['calls']):
            raise ValueError(f'call mismatch {key}')
        if r.get('complete', 'True') != 'True' or r.get('delivered', 'True') != 'True':
            raise ValueError(f'incomplete run {key}')
        if 'entry_used' in r and (r['entry_used'] == 'True') != (r['plugin'] != '-'):
            raise ValueError(f'activation mismatch {key}')
        amount(r)
    return data


def blind_scores(ballots, tasks, arms=ARMS, pooled=False):
    repeats = 2 if pooled else 4
    selected = unique(ballots, lambda r: (r['task'], r['judge'], int(r['ballot']), r['arm'], r['axis']))
    scores = {}
    if set(tasks) != {r['task'] for r in ballots}:
        raise ValueError('missing or unexpected task')
    for task in tasks:
        positions = defaultdict(list)
        for judge in JUDGES:
            slots = defaultdict(set)
            values = defaultdict(list)
            for ballot in range(1, repeats + 1):
                ranks, labels, hashes = set(), set(), set()
                for arm in arms:
                    marks = [selected[task, judge, ballot, arm, axis] for axis in AXES[task]]
                    label, = {r['slot'] for r in marks}
                    rank, = {int(r['rank']) for r in marks}
                    slots[arm].add(label)
                    positions[arm].append(label)
                    labels.add(label)
                    ranks.add(rank)
                    for r in marks:
                        hashes.add(r['verdict_sha256'])
                        score = Decimal(r['score'])
                        if not 1 <= score <= 10:
                            raise ValueError('out of bounds')
                        values[arm].append(score)
                if ranks != {1, 2, 3, 4} or labels != set('ABCD') or len(hashes) != 1:
                    raise ValueError('malformed ballot')
            for arm in arms:
                if len(slots[arm]) != repeats:
                    raise ValueError('unbalanced positions')
                scores[task, judge, arm] = mean(values[arm])
        if any(set(positions[arm]) != set('ABCD') for arm in arms):
            raise ValueError('incomplete pooled positions')
    if len(selected) != sum(len(AXES[t]) * len(arms) * len(JUDGES) * repeats for t in tasks):
        raise ValueError('extra rows in ballot export')
    return scores


def summary(data, scores):
    index = {(task, LABELS[model, version]): r for (task, model, version), r in data.items()}
    tasks = [*AXES, 'hold77-code']
    totals = {}
    for task in tasks:
        for group in (('Sonnet', 'Opus'), ('Sonnet34', 'Sonnet42', 'Opus42')):
            if len({index[task, arm]['prompt_sha256'] for arm in group}) != 1:
                raise ValueError('unmatched prompts for ' + task)
    for arm in (*ARMS, 'Opus42'):
        subset = [index[task, arm] for task in tasks]
        totals[arm] = sum(amount(r) for r in subset)
        print(arm, sum(int(r['calls']) for r in subset), 'calls',
              sum(int(r['tool_batches']) for r in subset), 'messages', totals[arm], 'USD')
    for a, b in [('Sonnet', 'Opus'), ('Sonnet42', 'Opus42'), ('Sonnet42', 'Opus'), ('Sonnet34', 'Opus')]:
        pairs = [(index[t, a], index[t, b]) for t in tasks]
        more = [(x, y) for x, y in pairs if int(x['calls']) > int(y['calls'])]
        print(a, 'vs', b, 'more calls', len(more), 'of 4, also higher USD',
              sum(amount(x) > amount(y) for x, y in more), 'median USD ratio',
              round(median(amount(x)/amount(y) for x, y in pairs), 3))
    judges = {}
    for task in AXES:
        print(task, {k: round(mean(scores[task, j, k] for j in JUDGES), 3) for k in ARMS})
    for arm in ARMS:
        judges[arm] = [mean(scores[t, j, arm] for t in AXES) for j in JUDGES]
        print(arm, 'Astra, Opus', *(round(x, 3) for x in judges[arm]), 'overall', round(mean(judges[arm]), 3))
    margins = [a-b for a, b in zip(judges['Sonnet42'], judges['Sonnet34'], strict=True)]
    unclear = abs(mean(margins)) <= Decimal('.1') or min(margins) < 0 < max(margins)
    preference = min(CANDIDATES, key=totals.get) if unclear else max(CANDIDATES, key=lambda k: mean(judges[k]))
    print('Selection basis', 'cost tie-break' if unclear else 'blind mean', preference)
    return index


def checks(index):
    code = unique(rows('code.csv'), lambda r: r['arm'])
    for arm in ARMS:
        r = code[arm]
        if r['events_sha256'] != index['hold77-code', arm]['events_sha256']:
            raise ValueError('unlinked code grade')
        print(arm, 'code', r['passed'], '/', r['possible'], 'valid submitted tests', r['valid_tests'],
              '/', r['new_tests'], 'defects caught', r['detected'], '/', r['defects'])
    web = unique(rows('web.csv'), lambda r: (r['arm'], r['viewport']))
    for arm in (*ARMS, 'Opus42'):
        statuses = Counter(web[arm, view][field] for view in ('desk', 'compact', 'tall', 'phone')
                           for field in ('layout', 'open', 'recipeAdded', 'recipeRepeated', 'customAdded',
                                         'itemCompleted', 'completedCleared'))
        print(arm, 'web observations', dict(statuses))
        if arm in CANDIDATES and (statuses['pass'] != 28 or code[arm]['passed'] != code[arm]['possible']):
            raise ValueError('candidate needs functional revalidation')
    old = rows('ceiling.csv')
    full = sum(all(r[k] == r['total'] for k in ('sol', 'skill', 'astra')) for r in old)
    print('All three full marks', full, 'of', len(old), 'problems')
    print('Check totals', {k: sum(int(r[k]) for r in old) for k in ('sol', 'skill', 'astra', 'total')})


def retrospective(first, codex):
    # The early data only choose domains. Prices and scores in the table use later tasks.
    by_event = unique(first.values(), lambda r: r['events_sha256'])
    later = {r['events_sha256'] for r in first.values() if r['release'] in ('0.41', '0.42')}
    if len(later) != 51 or later != {r['events_sha256'] for r in codex}:
        raise ValueError('later comparison cohort changed')
    for r in codex:
        record = by_event[r['events_sha256']]
        role = 'astra' if r['model'] == 'Astra' else 'sol' if r['plugin'] == '-' else 'skill'
        if (record['arm'] != role or record['release'] + '.0' != r['cohort']
                or any(record[k] != r[k] for k in ('task', 'metric', 'score'))
                or abs(Decimal(record['usd']) - amount(r)) > Decimal('0.00000001')):
            raise ValueError('first-use export differs from receipt')
    history = defaultdict(list)
    tasks = []
    for (task, arm), row in first.items():
        kind = task.split('-')[1]
        if (row['kind'] != kind or row['metric'] != ('tests' if kind == 'code' else 'blind')
                or row['release'] not in {'0.38', '0.39', '0.40', '0.41', '0.42'}):
            raise ValueError('invalid historical domain')
        if arm != 'skill':
            continue
        if row['events_sha256'] in later:
            tasks.append(task)
        else:
            history[kind].append(Decimal(row['score']) > Decimal(first[task, 'sol']['score']))
    selected = {kind for kind, wins in history.items() if sum(wins) * 2 > len(wins)}
    print('Strict majority in early tasks', sorted(selected))
    for label, enabled in [('Sol', set()), ('early majority', selected), ('except code', set(history)-{'code'}),
                           ('always', set(history)), ('Astra', set())]:
        data = [first[t, 'astra' if label == 'Astra' else 'skill' if first[t, 'sol']['kind'] in enabled else 'sol']
                for t in tasks]
        visual = [Decimal(r['score']) for r in data if r['metric'] == 'blind']
        code = [int(r['score']) for r in sorted(data, key=lambda r: r['task']) if r['metric'] == 'tests']
        print(label, 'later tasks', len(data), 'blind', len(visual), round(mean(visual), 4),
              'tests', code, 'USD', sum(Decimal(r['usd']) for r in data))


def followup(claude, codex):
    edits = unique(rows('code-history.csv'), lambda r: (r['task'], r['model'], r['plugin']))
    expected = {('hold81-code', model, version) for model, version in [
        ('Sol', '-'), ('Sol', '0.42.0'), ('Astra', '-'), ('Opus', '-'),
        ('Sonnet', '-'), ('Sonnet', '0.34.0'), ('Sonnet', '0.42.0')]}
    if set(edits) != expected:
        raise ValueError('editor comparison is incomplete')
    for r in edits.values():
        if (int(r['small']), int(r['large']), int(r['limits'])) != (12, 4, 4):
            raise ValueError('editor implementation checks changed')
        if not (0 <= int(r['valid']) <= int(r['self_pass']) <= int(r['submitted'])
                and 0 <= int(r['detected']) <= int(r['defects']) == 17):
            raise ValueError('invalid control-test totals')
    print('Editor', len(edits), 'runs. Creation USD', sum(map(amount, edits.values())))
    repeat = unique(rows('web-repeat.csv'), lambda r: r['arm'])
    if set(repeat) != {'Public34', 'Public42', 'Repeat42', 'Trial98'}:
        raise ValueError('web comparison incomplete')
    for k, r in repeat.items():
        production([r])
        if r['model'] != 'Sonnet' or r['plugin'] != ('0.34.0' if k == 'Public34' else '0.42.0'):
            raise ValueError('wrong web role')
        if k.startswith('Public') and claude[r['task'], r['model'], r['plugin']]['events_sha256'] != r['events_sha256']:
            raise ValueError('reused web result changed')
    if len({r['events_sha256'] for r in repeat.values()}) != len(repeat):
        raise ValueError('duplicated web generation')
    scores = blind_scores(rows('web-repeat-ballots.csv'), ['hold77-web'], tuple(repeat))
    panel = unique(rows('web-repeat-reviews.csv'), lambda r: (r['task'], r['model'], int(r['ballot'])))
    if set(panel) != {('hold77-web', j, i) for j in JUDGES for i in range(1,5)}:
        raise ValueError('web review incomplete')
    print('Web re-evaluation USD', sum(map(amount, panel.values())))
    for k, r in repeat.items():
        print(k, round(mean(scores['hold77-web', j, k] for j in JUDGES), 3), r['calls'], 'calls', amount(r), 'USD')
    first = unique(rows('sol-first.csv'), lambda r: (r['task'], r['arm']))
    tasks = {k for k, _ in first}
    if len(tasks) != 50 or set(first) != {(t, k) for t in tasks for k in ('sol', 'skill', 'astra')}:
        raise ValueError('incomplete first-use cohort')
    for task in tasks:
        if len({first[task, k]['release'] for k in ['sol', 'skill', 'astra']}) != 1:
            raise ValueError('mixed cohort')
    retrospective(first, codex)
    attempts = unique(rows('sol-retakes.csv'), lambda r: r['panel'])
    wins = 0
    for r in attempts.values():
        source = first[r['task'], 'skill']
        if r['previous'] != source['events_sha256'] or source['metric'] != 'blind':
            raise ValueError('wrong development control')
        win = Decimal(r['gain']) > 0 and Decimal(r['delta_usd']) < 0
        if str(win) != r['cheaper_better']:
            raise ValueError('wrong cost and quality comparison')
        wins += int(win)
    if len(attempts) != 76 or len({r['events_sha256'] for r in attempts.values()}) != 76:
        raise ValueError('repeated or missing development run')
    print('Lower cost with higher visual or writing scores', wins, 'of', len(attempts), 'revisions across',
          len({r['task'] for r in attempts.values()}), 'tasks')
    traces = unique(rows('sol-trace.csv'), lambda r: r['events_sha256'])
    comparison = {r['events_sha256']:r for r in codex if r['cohort'] == '0.42.0'}
    if set(traces) != set(comparison):
        raise ValueError('incomplete trace')
    for key, row in traces.items():
        initial = first[row['task'], row['arm']]
        if (initial['events_sha256'] != key or row['calls'] != comparison[key]['calls']
                or initial['raw_chars'] != row['chars'] or amount(comparison[key]) != Decimal(initial['usd'])):
            raise ValueError('production identity mismatch')
    for provider, records in [('Sol', comparison.values()), ('Sonnet', claude.values())]:
        group = [r for r in records if r['model'] == provider and r['plugin'] in ('-', '0.42.0')]
        def delta(column):
            return sum(int(r[column]) * (1 if r['plugin'] != '-' else -1) for r in group)
        amounts = {field: Decimal(rate)*delta(field)/1000000 for field, rate in zip(FIELDS, PRICES[provider])}
        if sum(amounts.values()) != sum(amount(r)*(1 if r['plugin'] != '-' else -1) for r in group):
            raise ValueError('inconsistent token subtotal')
        print(provider, 'added calls', delta('calls'), 'added USD', sum(amounts.values()), amounts)


def render_pool():
    tests = unique(rows('render-pool.csv'), lambda r: r['arm'])
    participants = {'Sol', 'Sol42', 'Astra', 'Sonnet', 'Sonnet42', 'Opus'}
    if set(tests) != participants or len({r['events_sha256'] for r in tests.values()}) != 6:
        raise ValueError('bad render-pool cohort')
    for arm, r in tests.items():
        enabled = arm.endswith('42')
        if (r['model'] != arm.removesuffix('42') or r['plugin'] != ('0.42.0' if enabled else '-')
                or (r['entry_used'] == 'True') != enabled or r['task'] != 'hold83-code'
                or r['status'] != 'returned' or r['delivered'] != 'True' or int(r['exit']) != 0):
            raise ValueError('wrong render-pool profile')
        n, passed, control = (int(r[k]) for k in ('submitted', 'self_pass', 'control_pass'))
        valid = n == passed == control
        if (not 0 < control <= passed == n or valid != (r['eligible'] == 'True')
                or int(r['unhandled']) != n - control or int(r['observed_control']) != n
                or (int(r['public']), int(r['passed']), int(r['total']), int(r['defects']),
                    int(r['cross_passed'])) != (3, 32, 32, 26, 6)):
            raise ValueError('invalid render-pool results')
        for prefix in ('', 'observed_'):
            detected, misses = r[prefix + 'detected'], r[prefix + 'missed']
            if not prefix and not valid:
                if detected or misses or r['indeterminate']:
                    raise ValueError('ineligible test suite was scored')
            elif not (0 <= int(detected) <= 26 and int(detected) + len(set(filter(None, misses.split('|')))) == 26):
                raise ValueError('inconsistent detection count')
        print('Render pool', arm, r['detected'] or 'excluded', 'secondary', r['observed_detected'],
              'calls', r['calls'], 'USD', amount(r))


def cache_split(claude, codex):
    turns = {r['events_sha256']: r['responses'] for r in rows('sol-trace.csv')}
    entries = list(claude.values()) + [dict(r, turns=turns[r['events_sha256']])
                                      for r in codex if r['cohort'] == '0.42.0']
    records = unique(entries, lambda r: (r['task'], r['model'], r['plugin']))
    details = unique(rows('cache.csv'), lambda r: (r['task'], r['model'], r['previous'], r['current']))
    groups = defaultdict(Counter)
    for (task, model, before, after), row in details.items():
        a, b = records[task, model, before], records[task, model, after]
        n, m = Decimal(a['turns']), Decimal(b['turns'])
        if (Decimal(row['previous_turns']), Decimal(row['current_turns'])) != (n, m):
            raise ValueError('turn mismatch')
        k, h = Decimal(a['cached']) / n, Decimal(b['cached']) / m
        rate = Decimal(PRICES[model][1]) / 1000000
        parts = {'count_usd': (m - n) * (k + h) / 2, 'per_turn_usd': (h - k) * (n + m) / 2,
                 'read_delta': Decimal(b['cached']) - Decimal(a['cached'])}
        for name, value in parts.items():
            if round(value * rate, 8) != Decimal(row[name]):
                raise ValueError('cache split mismatch')
            groups[model, before, after][name] += value * rate
    if len(details) != 14 or len(groups) != 3:
        raise ValueError('incomplete cache breakdown')
    for pair, values in groups.items():
        print('Cached input', *pair, {k: round(v, 6) for k, v in values.items()})


def pooled_web(stem, arms):
    scores = blind_scores(rows(stem + '-ballots.csv'), ['hold77-web'], arms, pooled=True)
    review = unique(rows(stem + '-reviews.csv'), lambda r: (r['task'], r['model'], int(r['ballot'])))
    if set(review) != {('hold77-web', j, i) for j in JUDGES for i in (1, 2)}:
        raise ValueError('incomplete web review')
    if any(int(r['attachments']) != 3 * len(arms) for r in review.values()):
        raise ValueError('review attachment count differs from the protocol')
    print(stem, 'independent review USD', sum(map(amount, review.values())))
    return {k: mean(scores['hold77-web', j, k] for j in JUDGES) for k in arms}, scores


def web_compact(claude, codex):
    items = unique(rows('web-compact.csv'), lambda r: r['arm'])
    unique(items.values(), lambda r: r['events_sha256'])
    if set(items) != {'Sol42', 'Sonnet42', 'Sol100', 'Sonnet100'}:
        raise ValueError('missing web run')
    prior = {r['model']: r for r in [*claude.values(), *codex]
             if r['task'] == 'hold77-web' and r['plugin'] == '0.42.0'}
    scores, _ = pooled_web('web-compact', tuple(items))
    for name, r in items.items():
        tag = '42' if name.endswith('42') else '100'
        model = name.removesuffix(tag)
        if r['model'] != model or r['plugin'] != ('0.42.0' if tag == '42' else '0.43.0'):
            raise ValueError('wrong compact profile')
        if tag == '42' and r['events_sha256'] != prior[model]['events_sha256']:
            raise ValueError('changed web baseline')
        if r['prompt_sha256'] != items[model + '42']['prompt_sha256'] or round(scores[name], 6) != Decimal(r['score']):
            raise ValueError('mismatched compact web run')
        if name == 'Sol100':
            if r['status'] != 'deadline' or r['usd'] or int(r['capacity_events']) != 2:
                raise ValueError('partial usage was counted as a completed run')
        elif r['status'] != 'returned' or amount(r) != amount(dict(r, usd=r['recorded_usd'])):
            raise ValueError('incomplete work')
        print(name, round(scores[name], 3), r['calls'], 'calls',
              amount(dict(r, usd=r['recorded_usd'])), 'partial USD' if not r['usd'] else 'USD')
    return items


def interaction_checks(items):
    samples = unique(rows('routing-observations.csv'), lambda r: (r['arm'], int(r['width'])))
    sizes = {1280: 800, 390: 844, 360: 740, 412: 915}
    if set(samples) != {(a, w) for a in items for w in sizes}:
        raise ValueError('incomplete replay')
    for (arm, width), r in samples.items():
        if (r['events_sha256'] != items[arm]['events_sha256'] or int(r['height']) != sizes[width]
                or r['completed'] != 'True' or r['retry_after_timeout'] != str((arm, width) == ('Sonnet101', 1280))
                or r['missing_script'] != ('art.js' if arm == 'Sol101' else '')):
            raise ValueError('wrong interaction evidence')
        if arm.startswith('Sol'):
            if (r['painted_canvases'], r['tested_canvases']) != ('0' if arm == 'Sol101' else '7', '7'):
                raise ValueError('canvas coverage mismatch')
        elif r['painted_canvases'] or r['tested_canvases']:
            raise ValueError('untested canvases')
    if len({r['index_sha256'] for r in samples.values()}) != len(items):
        raise ValueError('different number of submissions')
    for arm in items:
        if len({samples[arm, w]['index_sha256'] for w in sizes}) != 1:
            raise ValueError('page changed between screen sizes')
    print('Interactions', len(samples), 'completed,', sum(r['retry_after_timeout']=='True' for r in samples.values()), 'after retry')
    sources = [r for r in rows('sol-trace.csv') if int(r['images']) > 0]
    sources.extend(dict(r, images=r['views']) for r in items.values() if r['model']=='Sol')
    records = unique(sources, lambda r: r['events_sha256'])
    checks = unique(rows('sol-inspection.csv'), lambda r: r['events_sha256'])
    if set(checks) != set(records):
        raise ValueError('visual traces missing')
    for k, r in checks.items():
        if any(r[m] != records[k][m] for m in ('arm', 'task', 'calls', 'shell', 'images', 'seconds')):
            raise ValueError('inconsistent inspection record')
        if not (0 <= int(r['repeated_bytes']) < int(r['images'])
                and 0 < int(r['image_groups']) <= min(int(r['calls']), int(r['images']))
                and 0 <= Decimal(r['first_image_seconds']) <= Decimal(r['seconds'])
                and 0 <= int(r['mentions_shot']) <= int(r['shell'])):
            raise ValueError('invalid image counts or timing')
    applied = [r for r in checks.values() if r['arm'] == 'skill']
    print('Sol 0.42 image payloads', sum(int(r['images']) for r in applied),
          'identical repeats', sum(int(r['repeated_bytes']) for r in applied))


def web_crossover(compact):
    arms = ('Sol100', 'Sol101', 'Sonnet100', 'Sonnet101')
    items = unique(rows('routing.csv'), lambda r: r['arm'])
    if set(items) != set(arms):
        raise ValueError('incomplete crossover')
    scores, by_judge = pooled_web('routing', arms)
    events = unique(items.values(), lambda r: r['events_sha256'])
    prior = {r['events_sha256'] for r in compact.values()}
    reused = compact['Sonnet100']
    if set(events) & prior != {reused['events_sha256']}:
        raise ValueError('unexpected reused submission')
    for k in ('events_sha256', 'calls', 'seconds', 'usd', *FIELDS):
        if items['Sonnet100'][k] != reused[k]:
            raise ValueError('reused production changed')
    for arm, r in items.items():
        model, version = arm[:-3], arm[-3:]
        if (r['model'] != model or r['task'] != 'hold77-web' or r['effort'] != 'high'
                or r['plugin'] != {'100': '0.43.0', '101': '0.43.1'}[version]
                or r['prompt_sha256'] != compact[model + '100']['prompt_sha256']
                or round(scores[arm], 6) != Decimal(r['score'])):
            raise ValueError('wrong crossover condition or score')
        partial = r['status'] == 'deadline'
        if (r['status'] != ('deadline' if model == 'Sol' else 'returned')
                or int(r['capacity_events']) != {'Sol100': 2, 'Sol101': 3}.get(arm, 0)):
            raise ValueError('completion or provider status changed')
        receipt = amount(dict(r, usd=r['registered_usd']))
        if partial:
            if r['usd'] or model != 'Sol' or int(r['seconds']) < 1200:
                raise ValueError('invalid partial usage')
        elif r['status'] != 'returned' or amount(r) != receipt:
            raise ValueError('missing verified production cost')
        print(arm, round(scores[arm], 3), r['calls'], 'calls', receipt, 'partial USD' if partial else 'USD')

    # Recombine the same four submissions. A timed-out arm has no final price.
    for sol in ('Sol100', 'Sol101'):
        for sonnet in ('Sonnet100', 'Sonnet101'):
            pair = (sol, sonnet)
            pooled = mean(scores[k] for k in pair)
            judges = {j: mean(by_judge['hold77-web', j, k] for k in pair) for j in JUDGES}
            print('Equal model weights', sol, sonnet, round(pooled, 3),
                  *(f'{j} {v:.3f}' for j, v in judges.items()))

    interaction_checks(items)
    new = [r for arm, r in items.items() if arm != 'Sonnet100']
    print('Fresh production, incomplete', sum(amount(dict(r, usd=r['registered_usd'])) for r in new),
          'USD including partial receipts')


def report():
    claude = production(rows('claude.csv') + rows('incumbent.csv'))
    if len(claude) != 20:
        raise ValueError('expected 20 Claude productions')
    scores = blind_scores(rows('ballots.csv'), AXES)
    checks(summary(claude, scores))
    review = unique(rows('review-costs.csv'), lambda r: (r['task'], r['model'], int(r['ballot'])))
    if set(review) != {(t, j, i) for t in AXES for j in JUDGES for i in range(1, 5)}:
        raise ValueError('missing review receipt')
    print('Scoring, separate from production', len(review), 'ballots', sum(map(amount, review.values())), 'USD')
    codex = list(production(rows('codex.csv')).values())
    followup(claude, codex)
    cache_split(claude, codex)
    render_pool()
    web_crossover(web_compact(claude, codex))
    for version in sorted({r['cohort'] for r in codex}):
        print('Codex', version)
        for model, applied in [('Sol', False), ('Sol', True), ('Astra', False)]:
            selected = [r for r in codex if r['cohort'] == version and r['model'] == model and (r['plugin'] != '-') == applied]
            visual = [Decimal(r['score']) for r in selected if r['metric'] == 'blind']
            print(model, '+ plugin' if applied else 'alone', len(selected), 'runs',
                  sum(int(r['calls']) for r in selected), 'calls', sum(map(amount, selected)), 'USD',
                  len(visual), 'blind mean', round(mean(visual), 3))


if __name__ == '__main__':
    report()
