"""Deterministic room queues with per-visitor itineraries."""
import heapq
from collections import deque


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be an integer in [{low}, {high}]')
    return value


def solve(data):
    if not isinstance(data, dict):
        raise ValueError('Expected a scenario object')
    horizon = integer(data.get('horizon_minutes', 120), 'horizon_minutes', 1, 10000)
    rooms, batches = data.get('rooms'), data.get('arrivals')
    if not isinstance(rooms, list) or not 1 <= len(rooms) <= 12 or not isinstance(batches, list) or not 1 <= len(batches) <= 100:
        raise ValueError('Use 1..12 rooms and 1..100 arrival batches')
    by_id = {}
    for r in rooms:
        if not isinstance(r, dict) or not isinstance(r.get('id'), str) or not r['id'] or len(r['id']) > 64 or r['id'] in by_id:
            raise ValueError('Room ids must be unique nonempty strings')
        integer(r.get('capacity'), 'capacity', 1, 2000)
        integer(r.get('dwell_minutes'), 'dwell_minutes', 1, 1000)
        by_id[r['id']] = r
    visitors, events, sequence = {}, [], 0
    seen = set()
    for b in batches:
        if not isinstance(b, dict) or not isinstance(b.get('id'), str) or not b['id'] or len(b['id']) > 64 or b['id'] in seen:
            raise ValueError('Batch ids must be unique nonempty strings')
        seen.add(b['id'])
        arrival = integer(b.get('minute'), 'minute', 0, 10000)
        count = integer(b.get('count'), 'count', 1, 2000)
        route = b.get('route')
        if not isinstance(route, list) or not 1 <= len(route) <= 12 or any(not isinstance(x, str) or x not in by_id for x in route):
            raise ValueError('Every route must have 1..12 known room ids')
        if len(visitors) + count > 2000:
            raise ValueError('At most 2000 visitors per scenario')
        for n in range(count):
            vid = f'{b["id"]}:{n + 1}'
            visitors[vid] = {'id': vid, 'arrival': arrival, 'route': list(route), 'step': 0, 'state': 'not_arrived', 'wait_minutes': 0, 'visits': []}
            heapq.heappush(events, (arrival, 1, sequence, 'arrive', vid))
            sequence += 1
    queues = {r: deque() for r in by_id}
    inside = {r: set() for r in by_id}
    stats = {r: {'entries': 0, 'peak_occupancy': 0, 'peak_queue': 0, 'occupied_minutes': 0, 'queue_minutes': 0, 'admitted_wait_minutes': 0} for r in by_id}
    snapshots, completed, last_time = [], 0, 0

    def integrate(t):
        nonlocal last_time
        for r in by_id:
            stats[r]['occupied_minutes'] += len(inside[r]) * (t - last_time)
            stats[r]['queue_minutes'] += len(queues[r]) * (t - last_time)
        last_time = t

    def enqueue(vid, t):
        v = visitors[vid]
        r = v['route'][v['step']]
        v['state'], v['queued_at'] = 'waiting', t
        queues[r].append(vid)
        stats[r]['peak_queue'] = max(stats[r]['peak_queue'], len(queues[r]))

    def snapshot(t):
        snapshots.append({'minute': t, 'completed': completed,
                          'not_arrived': sum(v['state'] == 'not_arrived' for v in visitors.values()),
                          'rooms': {r: {'inside': len(inside[r]), 'waiting': len(queues[r])} for r in by_id}})

    while events and events[0][0] <= horizon:
        now = events[0][0]
        integrate(now)
        # All departures at this timestamp precede all external arrivals.
        # Their transfers join room queues immediately; admissions happen after the batch.
        while events and events[0][0] == now:
            _, _, _, kind, vid = heapq.heappop(events)
            v = visitors[vid]
            if kind == 'depart':
                r = v['route'][v['step']]
                inside[r].remove(vid)
                v['step'] += 1
                if v['step'] == len(v['route']):
                    v['state'], v['completed_at'] = 'completed', now
                    completed += 1
                else:
                    enqueue(vid, now)
            else:
                enqueue(vid, now)
        for r in sorted(by_id):
            while queues[r] and len(inside[r]) < by_id[r]['capacity']:
                vid = queues[r].popleft()
                v = visitors[vid]
                wait = now - v['queued_at']
                v['wait_minutes'] += wait
                v['state'] = 'inside'
                end = now + by_id[r]['dwell_minutes']
                v['visits'].append({'room': r, 'queued_at': v['queued_at'], 'entered': now, 'scheduled_exit': end, 'wait': wait})
                inside[r].add(vid)
                stats[r]['entries'] += 1
                stats[r]['admitted_wait_minutes'] += wait
                heapq.heappush(events, (end, 0, sequence, 'depart', vid))
                sequence += 1
            stats[r]['peak_occupancy'] = max(stats[r]['peak_occupancy'], len(inside[r]))
        snapshot(now)
    integrate(horizon)
    if not snapshots or snapshots[-1]['minute'] != horizon:
        snapshot(horizon)
    for v in visitors.values():
        if v['state'] == 'waiting':
            v['wait_minutes'] += horizon - v['queued_at']
        v.pop('queued_at', None)
    totals = {state: sum(v['state'] == state for v in visitors.values()) for state in ('not_arrived', 'waiting', 'inside', 'completed')}
    return {'status': 'simulated', 'horizon_minutes': horizon, 'total_visitors': len(visitors), **totals,
            'observed_wait_minutes': sum(v['wait_minutes'] for v in visitors.values()),
            'rooms': [{**r, **stats[r['id']], 'utilization': stats[r['id']]['occupied_minutes'] / (horizon * r['capacity'])} for r in rooms],
            'timeline': snapshots, 'visitors': list(visitors.values()),
            'explanation': 'FIFO per room. Departures and transfers precede external arrivals at equal times. Admissions follow all events at that time. Room transfers wait outside the destination; they never block the room they left.'}
