"""Download and verify UCI Online Retail II dataset (ID 502) into data/."""
import hashlib
import io
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
TARGET_FILE = DATA_DIR / "online_retail_II.xlsx"

PRIMARY_URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/00502/online_retail_II.xlsx"
FALLBACK_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_url(url: str, dest: Path) -> None:
    print(f"Downloading from: {url}")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) UAS-BigData-Pipeline/1.0"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = resp.read()
    if url.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            xlsx_names = [n for n in zf.namelist() if n.lower().endswith(".xlsx")]
            if not xlsx_names:
                raise RuntimeError(f"No .xlsx found inside zip: {zf.namelist()}")
            with zf.open(xlsx_names[0]) as src, dest.open("wb") as dst:
                dst.write(src.read())
    else:
        dest.write_bytes(data)


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if TARGET_FILE.exists() and TARGET_FILE.stat().st_size > 35 * 1024 * 1024:
        print(f"Dataset already exists: {TARGET_FILE} ({TARGET_FILE.stat().st_size / (1024*1024):.2f} MB)")
    else:
        try:
            download_url(PRIMARY_URL, TARGET_FILE)
        except Exception as exc:
            print(f"Primary URL failed ({exc}), trying fallback URL...")
            download_url(FALLBACK_URL, TARGET_FILE)

    size_mb = TARGET_FILE.stat().st_size / (1024 * 1024)
    if size_mb < 35:
        print(f"ERROR: Downloaded file too small ({size_mb:.2f} MB)", file=sys.stderr)
        return 1

    checksum = sha256_file(TARGET_FILE)
    print(f"Saved: {TARGET_FILE}")
    print(f"Size: {size_mb:.2f} MB")
    print(f"SHA-256: {checksum}")

    try:
        import openpyxl
        wb = openpyxl.load_workbook(TARGET_FILE, read_only=True)
        print(f"Workbook sheets: {wb.sheetnames}")
        wb.close()
    except Exception as exc:
        print(f"Warning: could not inspect sheets via openpyxl ({exc})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
