"""Download source bytes with provenance; never overwrite existing data."""
import hashlib
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen


def download(url: str, destination: Path) -> dict:
    """Stream HTTPS content to a local file and write a provenance sidecar."""
    if urlparse(url).scheme != "https":
        raise ValueError("An HTTPS source URL is required")
    sidecar = destination.with_name(destination.name + ".provenance.json")
    if destination.exists() or sidecar.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    count = 0
    with tempfile.TemporaryDirectory(dir=destination.parent) as folder:
        temp = Path(folder) / "payload"
        with urlopen(url, timeout=60) as response, temp.open("wb") as output:
            if urlparse(response.geturl()).scheme != "https":
                raise ValueError("Non-HTTPS redirect")
            if response.headers.get_content_type() == "text/html":
                raise ValueError("Received HTML instead of a data file")
            final_url = response.geturl()
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
                digest.update(chunk)
                count += len(chunk)
        if not count:
            raise ValueError("Empty download")
        metadata = {"url": url, "final_url": final_url, "bytes": count,
                    "sha256": digest.hexdigest(),
                    "retrieved_utc": datetime.now(timezone.utc).isoformat()}
        temp.rename(destination)
        sidecar.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata
