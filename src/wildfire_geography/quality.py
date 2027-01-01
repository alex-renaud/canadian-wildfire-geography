"""Non-destructive source quality checks; preserve reported records and attributes."""
import json
from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import pandas as pd
from shapely import make_valid
from shapely.ops import unary_union

from .empirical import census, evacuation


def parse_dates(values):
    cleaned = values.astype('string').str.strip().replace('', pd.NA)
    parsed = pd.to_datetime(cleaned, format='%m/%d/%Y', errors='coerce')
    short = pd.to_datetime(cleaned.where(cleaned.str.fullmatch(r'\d{1,2}/\d{1,2}/\d{2}', na=False)), format='%m/%d/%y', errors='coerce')
    parsed = parsed.fillna(short)
    return parsed, cleaned.notna() & parsed.isna()


def polygonal(geom):
    if geom.geom_type in ('Polygon', 'MultiPolygon'):
        return geom
    return unary_union([polygonal(part) for part in getattr(geom, 'geoms', [])])


def run(raw: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    ev, _ = evacuation(raw/'Canadian_Wildfire_Evacuation_Data.csv')
    start, bad_start = parse_dates(ev.IssueDate)
    end, bad_end = parse_dates(ev.EndDate)
    reversed_dates = end.lt(start)
    mismatch = start.notna() & start.dt.year.ne(pd.to_numeric(ev.Year))
    ev = ev.assign(issue_parsed=start, end_parsed=end, issue_unparsed=bad_start, end_unparsed=bad_end, reversed_dates=reversed_dates, issue_year_mismatch=mismatch, duration_days=(end-start).dt.days.mask(reversed_dates | mismatch))
    ev.to_csv(out/'evacuation_quality.csv', index=False)
    c = census(raw/'9810000201-eng.csv')
    c[c.duplicated(subset=list(c.columns[:3]), keep=False)].to_csv(out/'census_ambiguous_keys.csv', index=False)
    with ZipFile(raw/'NFDB_point_txt.zip') as archive:
        with archive.open(next(n for n in archive.namelist() if n.endswith('.txt'))) as stream:
            fire = pd.read_csv(stream, encoding='utf-8-sig', low_memory=False)
    duplicates = fire[fire.NFDBFIREID.duplicated(keep=False)]
    duplicates.to_csv(out/'nfdb_repeated_ids.csv', index=False)
    report = {'evacuation': {'rows':len(ev), 'unparsed_issue':int(bad_start.sum()), 'unparsed_end':int(bad_end.sum()), 'reversed':int(reversed_dates.sum()), 'year_mismatch':int(mismatch.sum()), 'usable_duration':int(ev.duration_days.notna().sum())}, 'nfdb': {'repeated_id_rows':len(duplicates), 'repeated_id_groups':int(duplicates.NFDBFIREID.nunique()), 'exact_duplicate_rows_beyond_first':int(fire.duplicated().sum())}, 'census': {'ambiguous_rows':int(c.duplicated(subset=list(c.columns[:3]), keep=False).sum())}, 'nbac': {}}
    for year in (2016, 2019, 2023):
        geo = gpd.read_file('zip://'+str((raw/f'NBAC_{year}_20260513.zip').resolve()))
        invalid = ~geo.geometry.is_valid
        repairs = []
        for idx in geo.index[invalid]:
            original = geo.geometry.loc[idx]
            fixed = polygonal(make_valid(original))
            if fixed.is_empty or not fixed.is_valid:
                raise ValueError(f'Unusable repair: {year}/{idx}')
            repairs.append({'row':int(idx), 'gid':str(geo.loc[idx,'GID']), 'original_type':original.geom_type, 'repaired_type':fixed.geom_type, 'original_planar_m2':original.area, 'repaired_planar_m2':fixed.area})
            geo.loc[idx, geo.geometry.name] = fixed
        pd.DataFrame(repairs, columns=['row','gid','original_type','repaired_type','original_planar_m2','repaired_planar_m2']).to_csv(out/f'nbac_{year}_repairs.csv', index=False)
        geo.loc[geo.GID.duplicated(keep=False)].drop(columns=geo.geometry.name).to_csv(out/f'nbac_{year}_repeated_ids.csv', index=False)
        report['nbac'][str(year)] = {'rows':len(geo), 'repaired':len(repairs), 'invalid_after':int((~geo.geometry.is_valid).sum()), 'adjusted_ha_unchanged':float(geo.ADJ_HA.sum()), 'repeated_gid_rows':int(geo.GID.duplicated(keep=False).sum())}
    (out/'quality_report.json').write_text(json.dumps(report, indent=2)+'\n')
    return report
