"""Evaluate fixed historical exposure rankings on later mapped fire seasons."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
YEARS = np.arange(1972, 2026)
TEST_STARTS = (1986, 1996, 2006, 2016)
REVIEW_SHARES = (0.05, 0.10, 0.20, 0.30)


def read_panel(path):
    by_key = {}
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = row["dguid"], row["pruid"]
            year, area = int(row["year"]), float(row["unique_burned_km2"])
            values = by_key.setdefault(key, {})
            if year in values or not math.isfinite(area) or not 0 <= area <= float(row["buffer_km2"]) + 1e-8:
                raise ValueError(f"Invalid or duplicate exposure row {key}, {year}")
            values[year] = area
    keys = sorted(by_key)
    if len(keys) != 1030 or any(set(r) != set(YEARS) for r in by_key.values()):
        raise ValueError("Expected the full fixed-centre exposure panel")
    return keys, np.array([[by_key[key][year] for year in YEARS] for key in keys])


def review_weights(scores, budget):
    """Expected reviewed fraction per part under uniform tie-breaking at the boundary."""
    if budget < 1 or budget > len(scores) or not np.isfinite(scores).all():
        raise ValueError("Invalid review budget or scores")
    cutoff = np.sort(scores)[-budget]
    above, tied = scores > cutoff, scores == cutoff
    return above.astype(float) + tied * ((budget - above.sum()) / tied.sum())


def rank_scores(history, jurisdictions):
    rates = history.mean(axis=1)
    regional = {p: rates[jurisdictions == p].mean() for p in set(jurisdictions)}
    return {
        "uniform": np.zeros(len(history)),
        "jurisdiction_history": np.array([regional[p] for p in jurisdictions]),
        "all_years_frequency": rates,
        "recent_decade_frequency": history[:, -10:].mean(axis=1),
    }


def exploration_weights(history, historical_scores, budget):
    """Reserve about one-quarter of reviews for places with zero training positives."""
    known = history.any(axis=1)
    reserve = min(math.floor(budget / 4), int((~known).sum()))
    ranked = min(budget - reserve, int(known.sum()))
    weights = np.zeros(len(known))
    if ranked:
        weights[known] = review_weights(historical_scores[known], ranked)
    if (~known).any():
        weights[~known] = (budget - ranked) / (~known).sum()
    return weights


def evaluate(areas, jurisdictions, outcomes, start):
    training = outcomes[:, YEARS < start]
    scoring_years = (YEARS >= start) & (YEARS < start + 10)
    later = outcomes[:, scoring_years]
    annual_count = later.sum(axis=0)
    scores = rank_scores(training, jurisdictions)
    scores["all_years_mean_area"] = areas[:, YEARS < start].mean(axis=1)
    scores["history_with_exploration"] = scores["all_years_frequency"]
    rows = []
    for method, values in scores.items():
        for review_share in REVIEW_SHARES:
            budget = math.ceil(review_share * len(areas))
            selected = review_weights(values, budget)
            if method == "history_with_exploration":
                selected = exploration_weights(training, values, budget)
            if not np.isclose(selected.sum(), budget):
                raise ValueError("Review weights do not use the declared budget")
            annual_capture = selected @ later
            total = annual_count.sum()
            capture = annual_capture.sum() / total
            leave_out = (annual_capture.sum() - annual_capture) / (total - annual_count)
            exposed_locations = later.any(axis=1)
            previously_unseen = (~training.any(axis=1)) & exposed_locations
            rows.append({
                "test_start": start, "test_end": start + 9, "method": method,
                "review_fraction": review_share, "review_budget": budget,
                "positive_part_years": int(total), "captured_fraction": round(float(capture), 8),
                "lift_over_uniform": round(float(capture * len(areas) / budget), 8),
                "omit_one_season_capture_range": np.round([leave_out.min(), leave_out.max()], 8).tolist(),
                "affected_parts": int(exposed_locations.sum()),
                "affected_parts_captured_fraction": round(float(selected @ exposed_locations / exposed_locations.sum()), 8),
                "affected_parts_with_no_training_overlap": int(previously_unseen.sum()),
                "expected_unseen_parts_reviewed": round(float(selected @ previously_unseen), 6),
                "annual_positive": annual_count.tolist(), "annual_expected_captured": np.round(annual_capture, 8).tolist(),
            })
            if start == 2016 and review_share == 0.20:
                rows[-1]["jurisdiction_results"] = [{
                    "pruid": p, "parts": int(mask.sum()), "expected_parts_reviewed": round(float(selected[mask].sum()), 6),
                    "positive_part_years": int(later[mask].sum()),
                    "expected_positive_part_years_captured": round(float(selected[mask] @ later[mask].sum(axis=1)), 6),
                } for p in sorted(set(jurisdictions)) if (mask := jurisdictions == p).any()]
    return rows


def run(output):
    sources = {
        "all_mapped_records": ROOT / "results/full_history/population_centre_exposure.csv",
        "excluding_prescribed_flag": ROOT / "results/prescribed_sensitivity/population_centre_exposure.csv",
    }
    expected_keys, all_results = None, []
    for variant, path in sources.items():
        keys, areas = read_panel(path)
        if expected_keys is not None and keys != expected_keys:
            raise ValueError("Exposure panels have differing geographic keys")
        expected_keys = keys
        jurisdictions = np.array([p for _, p in keys])
        for label, outcomes in (("any_overlap", areas > 0), ("at_least_one_km2", areas >= 1)):
            for start in TEST_STARTS:
                all_results.extend(dict(panel=variant, target=label, **row)
                                   for row in evaluate(areas, jurisdictions, outcomes, start))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"rows": all_results}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
