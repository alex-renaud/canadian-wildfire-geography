"""Validated joins for normalized census and community tables."""
import pandas as pd


def join_communities(communities: pd.DataFrame, census: pd.DataFrame, key: str = 'DGUID') -> tuple[pd.DataFrame, dict]:
    """Preserve all community rows; report unmatched keys without imputing population."""
    for label, frame in [('communities', communities), ('census', census)]:
        if key not in frame:
            raise ValueError(f'{label}: missing {key}')
        values = frame[key]
        if values.isna().any() or not values.map(lambda value: isinstance(value, str) and bool(value.strip()) and value == value.strip()).all():
            raise ValueError(f'{label}: invalid identifiers')
        if values.duplicated().any():
            raise ValueError(f'{label}: duplicate identifiers')
    if (set(communities) & set(census)) - {key} or '_merge' in communities or '_merge' in census:
        raise ValueError('Overlapping or reserved columns; normalize before joining')
    merged = communities.merge(census, on=key, how='left', validate='one_to_one', indicator=True)
    matched = int(merged['_merge'].eq('both').sum())
    report = {'community_rows': len(communities), 'matched': matched, 'unmatched': len(communities) - matched, 'match_rate': matched / len(communities) if len(communities) else None, 'unused_census_keys': len(set(census[key]) - set(communities[key]))}
    return merged, report
