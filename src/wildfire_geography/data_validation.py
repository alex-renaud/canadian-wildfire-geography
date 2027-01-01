"""Non-destructive structural profiling; no source-specific assumptions."""
import csv
from pathlib import Path

import pandas as pd


def profile_csv(path: Path) -> dict:
    """Read a UTF-8 CSV and report structural properties without modifying it."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, None)
        if not header or any(not name.strip() for name in header):
            raise ValueError("CSV requires nonempty column names")
        if len(set(header)) != len(header):
            raise ValueError("Duplicate column names")
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"Invalid field count near line {reader.line_num}")
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype="string", keep_default_na=False)
    missing = frame.apply(lambda col: col.str.strip().eq("").sum())
    return {
        "rows": len(frame),
        "columns": list(frame.columns),
        "blank_counts": {str(k): int(v) for k, v in missing.items()},
        "duplicate_rows": int(frame.duplicated().sum()),
        "note": "Blank counts exclude source-specific missing-value codes; all fields read as text.",
    }
