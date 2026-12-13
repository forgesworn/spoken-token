"""Prepare a local blinded session or print aggregate scores. No audio or network."""
import argparse
import json
from pathlib import Path
import random

PHRASES = ['angle price', 'ankle prize', 'glass share', 'grass chair', 'walk lawn', 'work law',
           'inject micron', 'steak beef', 'airport jungle', 'summer orange', 'river music', 'pencil window']
MODES = ['clean', 'telephone', 'noisy-telephone']


def schedule(arm, seed=None):
    if arm not in range(3):
        raise ValueError('Select arm 0, 1 or 2')
    rows = [dict(expected=p, mode=MODES[(i + arm) % 3]) for i, p in enumerate(PHRASES)]
    random.Random(seed).shuffle(rows)
    return [dict(id=i, **row) for i, row in enumerate(rows, 1)]


def blank(rows):
    return [dict(id=r['id'], heard='') for r in rows]


def score(key, answers):
    ids = set(range(1, len(PHRASES) + 1))
    for sheet in [key, answers]:
        if (len(sheet) != len(ids) or any(type(r['id']) is not int for r in sheet)
                or {r['id'] for r in sheet} != ids):
            raise ValueError('One row per item is required. Leave unheard answers blank.')
    valid = [sorted((r['expected'], r['mode']) for r in schedule(i)) for i in range(3)]
    if sorted((r['expected'], r['mode']) for r in key) not in valid:
        raise ValueError('Invalid reader key')
    heard = {r['id']: ' '.join(r['heard'].lower().split()) for r in answers}
    totals = {mode: dict(total=0, exact=0) for mode in MODES}
    for row in key:
        counts = totals[row['mode']]
        counts['total'] += 1
        counts['exact'] += heard[row['id']] == row['expected']
    return totals


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest='action')
    for action in ('prepare', 'score'):
        command = commands.add_parser(action)
        command.add_argument('directory', type=Path)
        if action == 'prepare':
            command.add_argument('arm', type=int, choices=range(3))
    args = parser.parse_args()
    folder = args.directory
    if args.action == 'prepare':
        rows = schedule(args.arm)
        folder.mkdir(mode=0o700)
        for name, sheet in [('reader', rows), ('listener', blank(rows))]:
            with (folder / (name + '.json')).open('x', encoding='utf-8') as f:
                json.dump(sheet, f, indent=2)
                f.write('\n')
    else:
        sheets = [json.loads((folder / (name + '.json')).read_text(encoding='utf-8'))
                  for name in ('reader', 'listener')]
        print(json.dumps(score(*sheets), indent=2))
