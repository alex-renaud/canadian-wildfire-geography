"""Source-specific ingestion and reproducible empirical audit of supplied assets."""
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import pandas as pd


def evacuation(path):
    raw = pd.read_csv(path, encoding='cp1252', dtype='string')
    frame = raw.dropna(how='all').copy()
    return frame, {'blank_rows_removed': len(raw)-len(frame), 'duplicate_ids': int(frame.EvacID.duplicated().sum()), 'missing': frame.isna().sum().to_dict()}


def census(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.reader(stream))
    start = next(i for i,r in enumerate(rows) if r and r[0]=='Geographic name')
    header = rows[start][:3]+rows[start-1][3:]
    records = []
    for row in rows[start+1:]:
        if not row or not any(row):
            break
        if len(row)!=len(header):
            raise ValueError('Unexpected census row width')
        records.append(row)
    return pd.DataFrame(records, columns=header)


def run(raw, out):
    out.mkdir(parents=True, exist_ok=True)
    report = {'assets': {}, 'limitations': ['NBAC only three annual geometries; no census boundaries or road network.', 'No publisher checksum for most files; SHA256 identifies supplied bytes, not authenticity.', 'Census display lacks geographic IDs; no name-only spatial join.', 'Counts describe reported records, not complete incidence.']}
    for path in sorted(raw.iterdir()):
        if not path.is_file() or path.name.startswith('.'):
            continue
        with path.open('rb') as stream:
            entry = {'bytes': path.stat().st_size, 'sha256': hashlib.file_digest(stream,'sha256').hexdigest()}
        if path.suffix=='.zip':
            with ZipFile(path) as archive:
                if archive.testzip() is not None:
                    raise ValueError(f'Corrupt archive: {path.name}')
            entry['crc_passed']=True
        report['assets'][path.name]=entry
    ev, audit = evacuation(raw/'Canadian_Wildfire_Evacuation_Data.csv')
    with (raw/'Canadian_Wildfire_Evacuation_Data.csv').open('rb') as stream:
        audit['publisher_md5_match']=hashlib.file_digest(stream,'md5').hexdigest()=='68c5f0daf17f161934d53b9e05f472a8'
    issue=pd.to_datetime(ev.IssueDate,errors='coerce'); end=pd.to_datetime(ev.EndDate,errors='coerce')
    audit.update(rows=len(ev), year_min=int(ev.Year.astype(float).min()), year_max=int(ev.Year.astype(float).max()), reversed_dates=int((end<issue).sum()), unparsed_issue=int((ev.IssueDate.notna() & issue.isna()).sum()), unparsed_end=int((ev.EndDate.notna() & end.isna()).sum()))
    report['evacuation']=audit
    ev.to_csv(out/'evacuation_clean.csv',index=False)
    ev.groupby('Year').size().rename('records').to_csv(out/'evacuation_annual.csv')
    c=census(raw/'9810000201-eng.csv'); c.to_csv(out/'census_display_clean.csv',index=False)
    report['census']={'rows':len(c),'columns':list(c.columns),'duplicate_name_type_province':int(c.iloc[:,:3].duplicated().sum())}
    with ZipFile(raw/'NFDB_point_txt.zip') as archive:
        name=next(n for n in archive.namelist() if n.endswith('.txt'))
        with archive.open(name) as stream:
            fire=pd.read_csv(stream,encoding='utf-8-sig',low_memory=False)
    points=gpd.read_file('zip://'+str((raw/'NFDB_point_shp.zip').resolve()),columns=['NFDBFIREID','YEAR','SIZE_HA'])
    annual=fire.groupby('YEAR').agg(records=('NFDBFIREID','size'),reported_ha=('SIZE_HA',lambda s:s.sum(min_count=1)))
    official=pd.read_excel(raw/'NFDB_point_stats.xlsx',sheet_name=0,header=5).iloc[:,:3]; official.columns=['year','official_count','official_ha']; official['year']=pd.to_numeric(official.year,errors='coerce'); official=official.dropna(subset=['year']).set_index('year'); official=official[~official.index.duplicated()]
    comparison=annual.join(official); comparison.to_csv(out/'nfdb_annual.csv')
    report['nfdb']={'text_rows':len(fire),'shape_rows':len(points),'id_multiset_equal':bool(fire.NFDBFIREID.value_counts(dropna=False).sort_index().equals(points.NFDBFIREID.value_counts(dropna=False).sort_index())), 'duplicate_ids':int(fire.NFDBFIREID.duplicated().sum()),'missing_size':int(fire.SIZE_HA.isna().sum()),'negative_size':int((fire.SIZE_HA<0).sum()),'invalid_geometry':int((~points.geometry.is_valid).sum()),'official_count_matches':int((comparison.records==comparison.official_count).sum()),'official_years_compared':int(comparison.official_count.notna().sum())}
    report['nbac']={}
    for year in (2016,2019,2023):
        geo=gpd.read_file('zip://'+str((raw/f'NBAC_{year}_20260513.zip').resolve()))
        report['nbac'][str(year)]={'rows':len(geo),'invalid_geometry':int((~geo.geometry.is_valid).sum()),'empty_geometry':int(geo.geometry.is_empty.sum()),'duplicate_gid':int(geo.GID.duplicated().sum()),'wrong_year':int((geo.YEAR!=year).sum()),'adjusted_ha':float(geo.ADJ_HA.sum()),'missing_adjusted_ha':int(geo.ADJ_HA.isna().sum()),'crs':str(geo.crs)}
    official_nbac=pd.read_excel(raw/'NBAC_summarystats_1972_to_2025_20260513.xlsx',sheet_name=0,header=2).set_index('YEAR')
    for year, entry in report['nbac'].items():
        entry['official_adjusted_ha']=float(official_nbac.loc[int(year),'CANADA'])
        entry['difference_ha']=entry['adjusted_ha']-entry['official_adjusted_ha']
    pd.DataFrame(report['nbac']).T.to_csv(out/'nbac_sample_audit.csv')
    report['workbooks']={p.name:pd.ExcelFile(p).sheet_names for p in raw.glob('*.xlsx')}
    (out/'empirical_audit.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
    return report
