"""Acquire and structurally audit the versioned public evacuation extract."""
import hashlib
from pathlib import Path

from wildfire_geography.acquisition import download
from wildfire_geography.data_validation import profile_csv

BASE = 'https://zenodo.org/records/5703323/files/'
FILES = {'Canadian_Wildfire_Evacuation_Data.csv': '68c5f0daf17f161934d53b9e05f472a8', 'Metada_for_Canadian_wildfire_evacuation_data.docx': '709286cb70435925ed7c2471641a6752'}


def verify(path: Path, expected: str) -> None:
    """Check publisher MD5 for accidental corruption, not authentication."""
    with path.open('rb') as stream:
        actual = hashlib.file_digest(stream, 'md5').hexdigest()
    if actual != expected:
        raise ValueError(f'Publisher checksum mismatch: {path.name}')


def audit(directory: Path, *, offline: bool = False) -> dict:
    """Download missing assets, verify both, and profile the original CSV."""
    for name, checksum in FILES.items():
        path = directory / name
        if not path.exists():
            if offline:
                raise FileNotFoundError(path)
            download(BASE + name + '?download=1', path)
        verify(path, checksum)
    return profile_csv(directory / next(iter(FILES)))
