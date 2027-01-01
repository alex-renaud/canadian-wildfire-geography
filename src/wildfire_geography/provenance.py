"""Verify local source assets against an explicit, reproducible inventory."""
import hashlib
from pathlib import Path


def inventory(root: Path, names: list[str]) -> list[dict]:
    """Inventory explicit relative paths; reject missing, empty or escaping files."""
    root = root.resolve()
    if len(set(names)) != len(names):
        raise ValueError('Duplicate asset names')
    records = []
    for name in sorted(names):
        relative = Path(name)
        path = (root / relative).resolve()
        if relative.is_absolute() or '..' in relative.parts or not path.is_relative_to(root):
            raise ValueError(f'Unsafe asset path: {name}')
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f'Missing or empty asset: {name}')
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        records.append({'path': relative.as_posix(), 'bytes': path.stat().st_size, 'sha256': digest})
    return records
