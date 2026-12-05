import copy
import json
import random
import unittest
from pathlib import Path
from engine import solve

DEFAULT = json.loads((Path(__file__).parents[1] / 'presets.json').read_text())[0]['scenario']


def scenario(capacity=1, dwell=5, count=3, horizon=20):
    return {'horizon_minutes':horizon,'rooms':[{'id':'A','capacity':capacity,'dwell_minutes':dwell}], 'arrivals':[{'id':'batch','minute':0,'count':count,'route':['A']}]}


class GalleryTests(unittest.TestCase):
    def test_single_room_hand_calculation(self):
        r = solve(scenario())
        self.assertEqual(r['completed'], 3)
        self.assertEqual(r['observed_wait_minutes'], 15)
        self.assertEqual([v['completed_at'] for v in r['visitors']], [5, 10, 15])
        self.assertEqual(r['rooms'][0]['occupied_minutes'], 15)
        self.assertEqual(r['rooms'][0]['queue_minutes'], 15)

    def test_capacity_batch_oracle(self):
        for capacity in range(1, 5):
            for count in range(1, 14):
                r = solve(scenario(capacity, 3, count, 100))
                self.assertEqual([v['completed_at'] for v in r['visitors']], [(i//capacity+1)*3 for i in range(count)])

    def test_conservation_at_every_event_and_capacity(self):
        rng = random.Random(62)
        for _ in range(30):
            d = copy.deepcopy(DEFAULT)
            for room in d['rooms']: room['capacity'] = rng.randint(1, 8)
            for b in d['arrivals']: b['count'] = rng.randint(1, 30)
            r = solve(d)
            caps = {x['id']: x['capacity'] for x in d['rooms']}
            for t in r['timeline']:
                self.assertEqual(t['not_arrived'] + t['completed'] + sum(s['inside']+s['waiting'] for s in t['rooms'].values()), r['total_visitors'])
                for rid, s in t['rooms'].items(): self.assertLessEqual(s['inside'], caps[rid])
            self.assertEqual(r['observed_wait_minutes'], sum(room['queue_minutes'] for room in r['rooms']))

    def test_transfer_precedes_external_arrival_at_same_time(self):
        d = {'horizon_minutes':20,'rooms':[{'id':'A','capacity':1,'dwell_minutes':5},{'id':'B','capacity':1,'dwell_minutes':5}], 'arrivals':[{'id':'transfer','minute':0,'count':1,'route':['A','B']},{'id':'external','minute':5,'count':1,'route':['B']}]}
        r = solve(d)
        self.assertEqual(r['visitors'][0]['visits'][1]['entered'], 5)
        self.assertEqual(r['visitors'][1]['visits'][0]['entered'], 10)

    def test_horizon_censors_wait_and_completion(self):
        r = solve(scenario(horizon=7))
        self.assertEqual((r['completed'], r['inside'], r['waiting']), (1, 1, 1))
        self.assertEqual(r['observed_wait_minutes'], 12)
        self.assertNotIn('completed_at', r['visitors'][1])

    def test_arrivals_after_horizon(self):
        d = scenario(); d['arrivals'][0]['minute'] = 50
        r = solve(d)
        self.assertEqual(r['not_arrived'], 3)
        self.assertEqual(r['rooms'][0]['utilization'], 0)

    def test_repeat_room_route_completes(self):
        d = scenario(count=1); d['arrivals'][0]['route'] = ['A','A']
        r = solve(d)
        self.assertEqual(r['completed'], 1)
        self.assertEqual(r['visitors'][0]['completed_at'], 10)

    def test_validation(self):
        for mutate in [lambda d: d['rooms'][0].update(dwell_minutes=0),lambda d: d['arrivals'][0].update(route=['missing']),lambda d: d['arrivals'][0].update(count=True),lambda d: d['arrivals'].append(copy.deepcopy(d['arrivals'][0]))]:
            d = copy.deepcopy(DEFAULT); mutate(d)
            with self.assertRaises(ValueError): solve(d)

    def test_determinism_and_input_preservation(self):
        before = copy.deepcopy(DEFAULT)
        self.assertEqual(solve(DEFAULT), solve(DEFAULT))
        self.assertEqual(DEFAULT, before)


if __name__ == '__main__': unittest.main()
