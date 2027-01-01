"""Independently reconcile the main published numbers and expose assumption sensitivity."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from itertools import product
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AREAS = (Decimal(0), Decimal(1), Decimal(5), Decimal(10))
TOL = Decimal("0.0000001")
SCORE_TOL = Decimal("0.000000005")
REGIONS = ("ab", "bc", "nt")
COSTS = {"baseline": 0, "throughput": 1, "continuity": 2, "combined": 3}
WEIGHTINGS = {"equal": (1, 1, 1), "ab_double": (2, 1, 1),
              "bc_double": (1, 2, 1), "nt_double": (1, 1, 2)}


def csv_rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def read_panel(path, radius):
    table = {}
    for r in csv_rows(path):
        year, key = int(r["year"]), (r["dguid"], r["pruid"])
        area, cap = (Decimal(r[k]) for k in ("unique_burned_km2", "buffer_km2"))
        n = int(r["intersecting_records"])
        if ((year, key) in table or int(r["radius_m"]) != radius or n < 0 or
                not area.is_finite() or not cap.is_finite() or not 0 <= area <= cap + TOL or cap <= 0):
            raise ValueError(f"Invalid or duplicate exposure record: {path.name}, {year}, {key}")
        table[year, key] = area, n, r["name"]
    return table


def describe(panel, threshold):
    per_year = Counter({year: 0 for year, _ in panel})
    by_site = Counter()
    for (year, site), (area, _, _) in panel.items():
        if area > 0 and area >= threshold:
            by_site[site] += 1
            per_year[year] += 1
    maximum = max(per_year.values())
    return {"minimum_area_km2": str(threshold), "ever_positive_parts": len(by_site),
            "parts_in_five_or_more_years": sum(n >= 5 for n in by_site.values()),
            "qualifying_part_years": sum(per_year.values()), "peak_parts": maximum,
            "peak_years": sorted(y for y, n in per_year.items() if n == maximum)}


def geography(root, radius_path=None):
    all_dir = root / "results/full_history"
    constrained = root / "results/prescribed_sensitivity"
    base = read_panel(all_dir / "population_centre_exposure.csv", 10000)
    subset = read_panel(constrained / "population_centre_exposure.csv", 10000)
    keys = {(r["dguid"], r["pruid"]) for r in csv_rows(root / "results/dec15_25/population_centre_anchors.csv")}
    if len(keys) != 1030 or set(base) != {(y, k) for y in range(1972, 2026) for k in keys} or set(subset) != set(base):
        raise ValueError("Panel keys do not match the fixed centre-part inventory")
    if any(a1 > base[key][0] + TOL or n1 > base[key][1] or title != base[key][2]
           for key, (a1, n1, title) in subset.items()):
        raise ValueError("Prescribed exclusion produces more overlap or changes geography")
    all_run = json.loads((all_dir / "exposure_run.json").read_text(encoding="utf-8"))
    sub_run = json.loads((constrained / "exposure_run.json").read_text(encoding="utf-8"))
    if all_run["sha256"] != sub_run["sha256"] or sub_run["prescribed_policy"] != "exclude_true_only_leave_unclassified":
        raise ValueError("Source or classification policy does not match the original release")
    totals = {r["year"]: r["records"] for r in all_run["completed_years"]}
    labels = {r["year"]: r["excluded_prescribed_records"] for r in sub_run["completed_years"]}
    if any(r["source_records"] != totals[r["year"]] or r["records"] + labels[r["year"]] != totals[r["year"]]
           for r in sub_run["completed_years"]):
        raise ValueError("Source record counts do not reconcile")
    s0 = describe(base, Decimal(0))
    headline = json.loads((all_dir / "exposure_summary.json").read_text(encoding="utf-8"))
    expected = ("parts_with_mapped_burn_in_any_year", "parts_with_mapped_burn_in_five_or_more_years",
                "positive_anchor_years", "peak_positive_parts", "peak_years")
    assessed = ("ever_positive_parts", "parts_in_five_or_more_years", "qualifying_part_years", "peak_parts", "peak_years")
    if any(headline[k] != s0[j] for k, j in zip(expected, assessed)):
        raise ValueError("Independent headline recomputation disagrees with the published summary")
    result = {"centre_parts": len(keys), "centre_part_years": len(base), "prescribed_flagged_records": sum(labels.values()),
              "prescribed_flagged_records_by_year": {str(y): n for y, n in labels.items()}, "total_source_records": sum(totals.values()),
              "all_records_thresholds": [describe(base, x) for x in AREAS],
              "exclude_flagged_thresholds": [describe(subset, x) for x in AREAS]}
    if radius_path:
        panels = {r: read_panel(radius_path / f"claim-radius-{r}" / "population_centre_exposure.csv", r)
                  for r in (5000, 10000, 20000)}
        expected_keys = {(y, k) for y in (1972, 2024, 2025) for k in keys}
        if any(set(p) != expected_keys for p in panels.values()):
            raise ValueError("Radius sensitivity does not use a comparable set of anchors")
        if any(panels[5000][k][0] > panels[10000][k][0] + TOL or panels[10000][k][0] > panels[20000][k][0] + TOL
               or abs(panels[10000][k][0] - base[k][0]) > TOL for k in expected_keys):
            raise ValueError("Radius monotonicity or 10-km baseline cross-check failed")
        result["radius_sensitivity"] = [
            {"radius_m": r, "year": y, "positive_parts": sum(a > 0 for (yr, _), (a, _, _) in p.items() if yr == y)}
            for r, p in panels.items() for y in (1972, 2024, 2025)]
        result["radius_source_runs"] = {r: json.loads((radius_path / f"claim-radius-{r}" / "exposure_run.json").read_text())
                                        for r in panels}
    return result


def evaluate(values, horizon, weights):
    settings = {(st, w) for (h, _, st, w, _) in values if h == horizon}
    if len(settings) != 9:
        raise ValueError("The policy table requires nine settings")
    feasible = [v for v in product(COSTS, repeat=3) if sum(COSTS[p] for p in v) <= 3]
    outcomes, floors = {}, {}
    for choice in feasible:
        by_setting = [[values[horizon, r, *s, p] for r, p in zip(REGIONS, choice)] for s in sorted(settings)]
        floors[choice] = min(min(row) for row in by_setting)
        outcomes[choice] = [sum(v * w for v, w in zip(row, weights)) / sum(weights) for row in by_setting]
    ideal = [max(x) for x in zip(*outcomes.values())]
    return {c: (min(o), max(a - b for a, b in zip(ideal, o)), floors[c]) for c, o in outcomes.items()}


def policies(root):
    d = root / "results/dec26_31"
    raw = list(csv_rows(d / "closure_dependence.csv"))
    values = {(int(r["horizon_h"]), r["region"], r["stress"], Decimal(r["shared_weight"]), r["policy"]):
              Decimal(r["mean_arrival_share"]) for r in raw}
    if len(values) != 216 or len(raw) != 216 or not all(v.is_finite() and 0 <= v <= 1 for v in values.values()):
        raise ValueError("Unexpected scenario coverage or arrival shares")
    published = json.loads((d / "portfolio_robustness.json").read_text(encoding="utf-8"))["horizons"]
    report = []
    for h in (4, 8):
        for profile, weights in WEIGHTINGS.items():
            comparison = evaluate(values, h, weights)
            if len(comparison) != 20:
                raise ValueError("Unexpected feasible portfolio count")
            if profile == "equal":
                for study in published[str(h)]["all_feasible_portfolios"]:
                    k = tuple(study["choices"][r] for r in REGIONS)
                    score = (study["worst_setting_mean"], study["max_regret"], study["lowest_case_share"])
                    if any(abs(a - Decimal(str(b))) > SCORE_TOL for a, b in zip(comparison[k], score)):
                        raise ValueError(f"Independent scenario scoring disagrees for {h} h / {k}")
            maximin = max(comparison, key=lambda k: (comparison[k][0], comparison[k][2], -sum(COSTS[p] for p in k)))
            regret = min(comparison, key=lambda k: (comparison[k][1], -comparison[k][0], sum(COSTS[p] for p in k), k))
            record = {"arrival_horizon_hours": h, "weight_profile": profile, "weights_ratio_ab_bc_nt": list(weights)}
            for name, k in (("maximin", maximin), ("minimax_regret", regret)):
                score = comparison[k]
                record[name] = {"choices": dict(zip(REGIONS, k)), "worst_setting_mean": float(score[0]), "max_regret": float(score[1])}
                if profile == "equal" and record[name]["choices"] != published[str(h)][name]["choices"]:
                    raise ValueError(f"Independently optimized portfolio choice disagrees for {h} h / {name}")
            report.append(record)
    return {"equal_weight_portfolios_reconciled": 40, "scenario_cells": len(values), "objective_sensitivity": report}


def transport(root):
    d = root / "results/capacity_evidence"
    counts = list(csv_rows(d / "nwt_counter_hour_reconciliation.csv"))
    keys = {(r["station"], r["date"], r["hour_as_published"]) for r in counts}
    if len(keys) != 144 or len(counts) != 144:
        raise ValueError("Unexpected station-hour coverage")
    station_days = defaultdict(int)
    matches = 0
    for row in counts:
        left, right, total, compare, residual = (int(row[k]) for k in ("left_vehicles", "right_vehicles",
                                                                       "permanent_counter_total", "hourly_workbook_vehicles",
                                                                       "permanent_minus_hourly"))
        if left + right != total or total - compare != residual:
            raise ValueError("Counter reconciliation arithmetic disagrees")
        station_days[(row["station"], row["date"])] += residual
        matches += residual == 0
    peak = max((r for r in counts if r["station"] == "2-32"), key=lambda r: int(r["permanent_counter_total"]))
    alert = list(csv_rows(root / "results/verification/jasper_alert_evidence.csv"))
    return {"station_hours_compared": len(counts), "station_hours_equal": matches,
            "station_days_equal": sum(v == 0 for v in station_days.values()),
            "hwy2_peak_left": int(peak["left_vehicles"]), "hwy2_peak_total": int(peak["permanent_counter_total"]),
            "hwy2_peak_hour_as_published": int(peak["hour_as_published"]),
            "jasper_alert_rows": len(alert), "capacity_estimated": False}


def build(root, radius_path=None):
    result = {"spatial": geography(root, radius_path), "scenario": policies(root), "transport": transport(root)}
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--radius-run-parent", type=Path)
    p.add_argument("--out", type=Path, help="Optional output path. Defaults to printing JSON.")
    a = p.parse_args()
    report = build(ROOT, a.radius_run_parent)
    serialized = json.dumps(report, indent=2) + "\n"
    if a.out:
        a.out.write_text(serialized, encoding="utf-8")
    else:
        print(serialized, end="")
