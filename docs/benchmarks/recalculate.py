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


def blind_scores(ballots, tasks):
    selected = unique(ballots, lambda r: (r['task'], r['judge'], int(r['ballot']), r['arm'], r['axis']))
    scores = {}
    if set(tasks) != {r['task'] for r in ballots}:
        raise ValueError('missing or unexpected task')
    for task in tasks:
        for judge in JUDGES:
            slots = defaultdict(set)
            values = defaultdict(list)
            for ballot in range(1, 5):
                ranks, labels, hashes = set(), set(), set()
                for arm in ARMS:
                    marks = [selected[task, judge, ballot, arm, axis] for axis in AXES[task]]
                    label, = {r['slot'] for r in marks}
                    rank, = {int(r['rank']) for r in marks}
                    slots[arm].add(label)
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
            for arm in ARMS:
                if slots[arm] != set('ABCD'):
                    raise ValueError('unbalanced positions')
                scores[task, judge, arm] = mean(values[arm])
    if len(selected) != sum(len(AXES[t]) * 32 for t in tasks):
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
