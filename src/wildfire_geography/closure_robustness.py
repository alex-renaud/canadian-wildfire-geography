"""Sensitivity analysis with fixed zone marginals and explicit common closure shocks."""
from itertools import product
from math import fsum, isclose, isfinite, prod

import numpy as np
from numpy.polynomial.legendre import leggauss

from .pilot_decisions import POLICIES, STRESSES, VEHICLES


def mask_weights(probabilities, shared_weight):
    """Mix independent Bernoulli draws with one common uniform draw for all three zones."""
    p = tuple(probabilities)
    if len(p) != 3 or not all(0 <= x <= 1 for x in (*p, shared_weight)):
        raise ValueError("Require three zone probabilities and a shared weight, each in [0, 1]")
    independent = [prod(q if mask & 1 << i else 1 - q for i, q in enumerate(p)) for mask in range(8)]
    shared = [0.0] * 8
    cuts = sorted({0.0, *p, 1.0})
    for lo, hi in zip(cuts, cuts[1:]):
        mask = sum(1 << i for i, q in enumerate(p) if q >= hi)
        shared[mask] += hi - lo
    return [(1 - shared_weight) * a + shared_weight * b for a, b in zip(independent, shared)]


def conditional_arrivals(distances, region, stress, horizon, boost, order):
    """Integrate the delivered arrival model conditional on each reachable mask."""
    if order < 2 or horizon <= 0:
        raise ValueError("Require quadrature order >=2 and a positive horizon")
    if len(distances) != 8 or any(d is not None and (not isfinite(d) or d < 0) for d in distances):
        raise ValueError("Require eight finite nonnegative distances or null for no path")
    _, flow_lo, flow_hi, speed_lo, speed_hi = STRESSES[stress]
    nodes, weights = leggauss(order)
    nodes, weights = (nodes + 1) / 2, weights / 2
    flow_lo, flow_hi = [f * (1.25 if boost else 1) for f in (flow_lo, flow_hi)]
    demand = VEHICLES[region] * (0.85 + 0.3 * nodes[None, :, None])
    release = 1 + nodes[None, None, :]
    joint_weight = np.einsum("i,j,k->ijk", weights, weights, weights)
    by_distance = {None: 0.0}
    for distance in set(distances) - {None}:
        active_lo = max(speed_lo, distance / horizon)
        if active_lo >= speed_hi:
            by_distance[distance] = 0.0
            continue
        speed = active_lo + nodes[:, None, None] * (speed_hi - active_lo)
        remaining = horizon - distance / speed
        slope, ceiling = remaining / demand, np.minimum(remaining / release, 1)
        split = np.clip(ceiling / slope, flow_lo, flow_hi)
        conditional = (slope * (split**2 - flow_lo**2) / 2 + ceiling * (flow_hi - split)) / (flow_hi - flow_lo)
        by_distance[distance] = float(np.sum(conditional * joint_weight)) * (speed_hi - active_lo) / (speed_hi - speed_lo)
    return [by_distance[d] for d in distances]


def portfolio_table(rows, original, budget=3):
    """Evaluate all feasible portfolios across stresses and dependence settings."""
    values = {(r["region"], r["stress"], r["shared_weight"], r["policy"]): r["mean_arrival_share"]
              for r in rows}
    regions = sorted({r["region"] for r in rows})
    settings = sorted({(r["stress"], r["shared_weight"]) for r in rows})
    portfolios = []
    for policies in product(POLICIES, repeat=len(regions)):
        cost = sum(POLICIES[p] for p in policies)
        if cost > budget:
            continue
        choices = dict(zip(regions, policies))
        outcomes = [fsum(values[region, *setting, policy] for region, policy in choices.items()) / len(regions)
                    for setting in settings]
        floor = min(values[region, *setting, policy] for region, policy in choices.items() for setting in settings)
        portfolios.append((choices, cost, outcomes, floor))
    oracles = [max(p[2][i] for p in portfolios) for i in range(len(settings))]
    scored = []
    for choices, cost, outcomes, floor in portfolios:
        regrets = [max(0.0, oracle - actual) for oracle, actual in zip(oracles, outcomes)]
        scored.append({"choices": choices, "cost": cost, "worst_setting_mean": min(outcomes),
                       "lowest_case_share": floor, "max_regret": max(regrets),
                       "is_previous_portfolio": choices == original,
                       "settings": [{"stress": s, "shared_weight": w, "mean_arrival_share": y,
                                     "regret": r} for (s, w), y, r in zip(settings, outcomes, regrets)]})
    return sorted(scored, key=lambda p: (round(p["max_regret"], 12), -round(p["worst_setting_mean"], 12),
                                         p["cost"], tuple(p["choices"].values())))


def summarize(cases, order):
    rows = []
    for region, case in sorted(cases.items()):
        distances = [case["route_km_by_mask"][str(m)] for m in range(8)]
        for horizon, stress in product((4, 8), STRESSES):
            probability = STRESSES[stress][0]
            conditional = {b: conditional_arrivals(distances, region, stress, horizon, b, order) for b in (False, True)}
            for blend, (policy, cost) in product((0.0, 0.5, 1.0), POLICIES.items()):
                p = probability, probability / 2 if cost >= 2 else probability, probability
                weights = mask_weights(p, blend)
                if not isclose(fsum(weights), 1.0, abs_tol=1e-12):
                    raise ValueError("Closure mask weights do not sum to one")
                rows.append({"region": region, "horizon_h": horizon, "stress": stress, "shared_weight": blend,
                             "policy": policy, "mean_arrival_share": fsum(w * y for w, y in zip(weights, conditional[bool(cost & 1)])),
                             "no_route_share": fsum(w for w, d in zip(weights, distances) if d is None)})
    return rows
