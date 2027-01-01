"""Annual summaries of normalized fire-event records with explicit coverage."""
import numpy as np
import pandas as pd


def annual_summary(events: pd.DataFrame, years: list[int], covered_years: list[int]) -> pd.DataFrame:
    """Count records and sum reported areas; unknown coverage is never zero-filled."""
    if not years or len(set(years)) != len(years) or not set(covered_years) <= set(years):
        raise ValueError('Invalid analysis years or coverage')
    if not {'year', 'area_ha'} <= set(events):
        raise ValueError('Expected normalized year and area_ha columns')
    if events.year.isna().any() or not events.year.isin(covered_years).all():
        raise ValueError('Events outside declared coverage')
    area = pd.to_numeric(events.area_ha, errors='raise')
    if (area.dropna() < 0).any() or not np.isfinite(area.dropna()).all():
        raise ValueError('Invalid reported area')
    rows = []
    for year in sorted(years):
        values = area[events.year.eq(year)]
        covered = year in covered_years
        rows.append({'year': year, 'covered': covered, 'event_records': len(values) if covered else None, 'missing_area_records': int(values.isna().sum()) if covered else None, 'reported_area_ha': (0.0 if values.empty else values.sum(min_count=1)) if covered else None})
    return pd.DataFrame(rows).astype({'event_records': 'Int64', 'missing_area_records': 'Int64'})
