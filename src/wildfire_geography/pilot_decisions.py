"""Deterministic route cases, stochastic planning scenarios, and exact portfolio search."""
import heapq
import itertools
import math
import random
import statistics
from collections import defaultdict
from dataclasses import dataclass

KNOWN = frozenset(('same direction', 'opposite direction', 'both directions'))
POLICIES = {'baseline': 0, 'throughput': 1, 'continuity': 2, 'combined': 3}
STRESSES = {
    'moderate': (0.12, 480, 760, 52, 78),
    'severe': (0.33, 270, 520, 35, 60),
    'sensitivity': (0.43, 220, 460, 30, 57),
}
VEHICLES = {'ab': 800, 'bc': 650, 'nt': 700}
HORIZON_HOURS = 4


@dataclass(frozen=True)
class Edge:
    fid: int
    u: tuple
    v: tuple
    midpoint: tuple
    km: float
    direction: str

    @classmethod
    def record(cls, row):
        fid, u, v, midpoint, km, direction = row
        if not math.isfinite(km) or km <= 0:
            raise ValueError('Edge length must be finite and positive')
        return cls(fid, tuple(u), tuple(v), tuple(midpoint), km, direction)


def arcs(edge, allow_unknown):
    """Use NRN traffic direction relative to source digitizing order."""
    if edge.direction == 'same direction':
        return ((edge.u, edge.v),)
    if edge.direction == 'opposite direction':
        return ((edge.v, edge.u),)
    if edge.direction == 'both directions' or allow_unknown:
        return ((edge.u, edge.v), (edge.v, edge.u))
    return ()


def graph(edges, allow_unknown):
    result = defaultdict(list)
    for i, edge in enumerate(edges):
        for a, b in arcs(edge, allow_unknown):
            result[a].append((b, edge.km, i))
    return result


def shortest(adjacency, start, finish, removed=frozenset()):
    """Return shortest distance and source edge indices, or None if unreachable."""
    distances, prev, queue = {start:0.0}, {}, [(0.0, start)]
    while queue:
        d, u = heapq.heappop(queue)
        if d != distances[u]:
            continue
        if u == finish:
            path = []
            while u != start:
                u, edge = prev[u]
                path.append(edge)
            return d, tuple(reversed(path))
        for v, length, edge in adjacency.get(u, ()):
            if edge not in removed and d+length < distances.get(v, math.inf):
                distances[v] = d+length
                prev[v] = u, edge
                heapq.heappush(queue, (d+length, v))
    return None


def clearance(distance_km, speed_km_h, flow_per_h, vehicles, release_h, horizon_h):
    """Fluid single-route screen, not an observed traffic or queue simulation."""
    if not all(math.isfinite(x) for x in (distance_km, speed_km_h, flow_per_h, vehicles, release_h, horizon_h)):
        raise ValueError('Inputs must be finite')
    if min(speed_km_h, flow_per_h, vehicles, release_h, horizon_h) <= 0 or distance_km < 0:
        raise ValueError('Inputs must be positive, except distance may be zero')
    travel = distance_km/speed_km_h
    discharge = min(flow_per_h, vehicles/release_h)
    served = min(vehicles, max(0, horizon_h-travel)*discharge)
    return served/vehicles, travel+vehicles/discharge


def simulate(routes, region, stress, policy, seed, trials, horizon_h=HORIZON_HOURS):
    """Common random draws across policies isolate modeled policy differences."""
    if trials < 1:
        raise ValueError('Expected at least one trial')
    probability, low, high, speed_low, speed_high = STRESSES[stress]
    rng = random.Random(seed)
    served, completed = [], []
    unreachable = 0
    for _ in range(trials):
        draws = [rng.random() for _ in range(3)]
        flow, speed = rng.uniform(low, high), rng.uniform(speed_low, speed_high)
        demand, release = VEHICLES[region]*rng.uniform(0.85, 1.15), rng.uniform(1.0, 2.0)
        cutoffs = (probability, probability*(0.5 if policy in ('continuity','combined') else 1), probability)
        mask = sum(1<<i for i, (draw, cutoff) in enumerate(zip(draws, cutoffs)) if draw < cutoff)
        distance = routes[mask]
        if distance is None:
            unreachable += 1
            served.append(0.0)
            continue
        if policy in ('throughput','combined'):
            flow *= 1.25
        fraction, duration = clearance(distance, speed, flow, demand, release, horizon_h)
        served.append(fraction)
        completed.append(duration)
    return {'mean_fraction_served':statistics.fmean(served), 'no_route_share':unreachable/trials,
            'conditional_median_completion_h':statistics.median(completed) if completed else None,
            'trials':trials, 'seed':seed}


def portfolio_search(values, budget, stresses=('moderate', 'severe')):
    """Enumerate one policy per case. Rank by worst stress, then worst case, then cost."""
    regions = sorted({key[0] for key in values})
    scores = []
    for choices in itertools.product(POLICIES, repeat=len(regions)):
        cost = sum(POLICIES[p] for p in choices)
        if cost > budget:
            continue
        means = {s: statistics.fmean(values[r, s, p] for r,p in zip(regions,choices)) for s in stresses}
        floor = min(values[r,s,p] for s in stresses for r,p in zip(regions,choices))
        scores.append({'choices':dict(zip(regions,choices)), 'cost':cost, 'stress_means':means,
                       'robust_score':min(means.values()), 'case_floor':floor})
    return sorted(scores, key=lambda row: (-row['robust_score'], -row['case_floor'], row['cost'],
                                            tuple(row['choices'].values())))
