"""Retrieve the exact public archive used in the apparel study."""

from pathlib import Path
import hashlib
import tempfile
from urllib.request import urlopen

SLUG = "nicapotato/womens-ecommerce-clothing-reviews"
URL = f"https://www.kaggle.com/datasets/{SLUG}"
DOWNLOAD = f"https://www.kaggle.com/api/v1/datasets/download/{SLUG}"
EXPECTED = "6c1046fecda157adb083485fae9e219d4f76de68d26904c01e4a39b8fa8b9ecf"


def get_archive():
    target = Path("reviews.zip")
    if target.exists():
        data = target.read_bytes()
    else:
        print("Downloading Kaggle clothing reviews...", flush=True)
        try:
            with urlopen(DOWNLOAD, timeout=90) as stream:
                data = stream.read(16 * 1024 * 1024)
        except OSError as exc:
            raise RuntimeError(
                f"Download {URL} and save as reviews.zip beside run.py"
            ) from exc
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise ValueError(
            f"Unexpected archive. Check reviews.zip or download the original ZIP manually from {URL}"
        )
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=".") as tmp:
            path = Path(tmp) / "download"
            path.write_bytes(data)
            path.replace(target)
    return data


if __name__ == "__main__":
    get_archive()
    print("Verified reviews.zip")
