"""Fetch the pinned BDG2 data object, verifying published LFS identity."""
from __future__ import annotations

import hashlib
from pathlib import Path
from urllib.request import Request, urlopen

REV = "9b97ccbe90096aff42ed4fd6493bf7ae692d7118"
SHA256 = "b6ffc9b4dfcefe5c753594730a08ae822b0d50fec6815abb8f185591e6c630a3"
SIZE = 174_977_911
URL = f"https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/{REV}/data/meters/cleaned/electricity_cleaned.csv"


def verify(path: Path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if path.stat().st_size != SIZE or digest != SHA256:
        raise ValueError("Electricity data failed the pinned size or SHA-256 check")


def fetch(path: Path):
    if path.is_file():
        verify(path)
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    download = path.with_suffix(".download")
    try:
        with urlopen(Request(URL, headers={"User-Agent": "FlexProof benchmark"}), timeout=50) as response:
            with download.open("wb") as target:
                downloaded = 0
                while chunk := response.read(1024 * 1024):
                    downloaded += len(chunk)
                    if downloaded > SIZE:
                        raise ValueError("Download exceeds the pinned data size")
                    target.write(chunk)
        verify(download)
        download.replace(path)
    finally:
        download.unlink(missing_ok=True)
    return path


if __name__ == "__main__":
    fetch(Path("out/electricity.csv"))
