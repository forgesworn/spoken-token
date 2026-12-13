import json
from pathlib import Path
import unittest

import trial


class ListeningTrial(unittest.TestCase):
    def test_balanced_and_blinded(self):
        arms = [trial.schedule(i, seed=73) for i in range(3)]
        for rows in arms:
            self.assertEqual(len(rows), 12)
            self.assertEqual(sorted(row['expected'] for row in rows), sorted(trial.PHRASES))
            self.assertEqual([4, 4, 4], [sum(r['mode'] == m for r in rows) for m in trial.MODES])
            self.assertEqual(trial.blank(rows), [{'id': i, 'heard': ''} for i in range(1, 13)])
        for phrase in trial.PHRASES:
            self.assertEqual({r['mode'] for a in arms for r in a if r['expected'] == phrase}, set(trial.MODES))
        self.assertNotEqual(arms[0], trial.schedule(0, seed=74))

    def test_score(self):
        key = trial.schedule(1, seed=42)
        answers = trial.blank(key)
        for row, answer in zip(key, answers):
            answer['heard'] = '  ' + row['expected'].upper().replace(' ', '   ')
        answers[0]['heard'] = ''
        answers[1]['heard'] = ' '.join(reversed(key[1]['expected'].split()))
        answers[2]['heard'] += ' extra'
        scores = trial.score(key, answers[::-1])
        self.assertEqual(sum(s['exact'] for s in scores.values()), 9)
        self.assertEqual(sum(s['total'] for s in scores.values()), 12)
        self.assertNotIn('extra', json.dumps(scores))

    def test_reject_incomplete_or_duplicate(self):
        rows = trial.schedule(0)
        answers = trial.blank(rows)
        for bad in [answers[:-1], answers[1:] + [answers[1]], answers + [answers[3]]]:
            with self.assertRaises(ValueError):
                trial.score(rows, bad)
        with self.assertRaises(ValueError):
            trial.schedule(-1)

    def test_synthetic_report(self):
        data = json.loads(Path(__file__).with_name('synthetic.json').read_text())
        self.assertEqual(data['phrases'], trial.PHRASES)
        self.assertEqual(len(data['voices']), 6)
        totals = [0, 0, 0]
        for voice in data['voices']:
            trials = [r for r in data['trials'] if r['voice'] == voice]
            self.assertEqual(len(trials), 36)
            self.assertEqual({(r['expected'], r['mode']) for r in trials},
                             {(p, m) for p in trial.PHRASES for m in trial.MODES})
            for r in trials:
                totals[trial.MODES.index(r['mode'])] += r['expected'] == r['heard']
        self.assertEqual(totals, [39, 31, 10])
