"""Download and extract the REFIT raw + cleaned archives and the cleaned readme.

Idempotent: files that already exist in data/raw/ are not downloaded again,
and an archive is not re-extracted if its output folder already has files.

If the server refuses a download (the archives have returned HTTP 403 to
scripted requests), download the file in a web browser from the URL printed
below, save it into data/raw/ under the same file name, and re-run this script;
it will then just extract it.

Usage:
    .venv/bin/python src/download_data.py
"""

import shutil
import subprocess
import sys
from pathlib import Path

import py7zr
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"

# URLs from the assignment brief.
FILES = {
    "REFIT_RAW_081116.7z": "https://pureportal.strath.ac.uk/files/62090177/REFIT_RAW_081116.7z",
    "CLEAN_REFIT_081116.7z": "https://pureportal.strath.ac.uk/files/62090184/CLEAN_REFIT_081116.7z",
    "CLEAN_READ_ME_081116.txt": "https://pure.strath.ac.uk/ws/portalfiles/portal/62090183/CLEAN_READ_ME_081116.txt",
}

# Archive -> folder it is extracted into.
EXTRACT_TO = {
    "REFIT_RAW_081116.7z": RAW_DIR / "refit_raw",
    "CLEAN_REFIT_081116.7z": RAW_DIR / "refit_clean",
}

CHUNK = 1 << 20  # 1 MiB


def download(name: str, url: str) -> bool:
    """Download url to RAW_DIR/name unless it is already there. Returns success."""
    dest = RAW_DIR / name
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[skip] {name} already present ({dest.stat().st_size / 1e6:.1f} MB)")
        return True

    print(f"[get ] {name} <- {url}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0))
            done = 0
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(CHUNK):
                    f.write(chunk)
                    done += len(chunk)
                    if total:
                        print(f"\r       {done / 1e6:8.1f} / {total / 1e6:.1f} MB", end="")
            print()
        tmp.rename(dest)
        return True
    except requests.RequestException as e:
        tmp.unlink(missing_ok=True)
        print(f"[fail] {name}: {e}")
        print(f"       Download it manually in a browser from:\n         {url}")
        print(f"       and save it as: {dest.relative_to(ROOT)}  - then re-run this script.")
        return False


def extract(archive: Path, out_dir: Path) -> None:
    """Extract a .7z archive with py7zr, falling back to the 7z CLI if available."""
    if out_dir.exists() and any(out_dir.rglob("*.csv")):
        print(f"[skip] {archive.name} already extracted to {out_dir.relative_to(ROOT)}")
        return
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[7z  ] extracting {archive.name} -> {out_dir.relative_to(ROOT)}")
    try:
        with py7zr.SevenZipFile(archive, mode="r") as z:
            z.extractall(path=out_dir)
    except Exception as e:  # unsupported compression filter, etc.
        cli = shutil.which("7z") or shutil.which("7za")
        if cli is None:
            raise RuntimeError(f"py7zr failed ({e}) and no 7z CLI found; install p7zip-full") from e
        print(f"       py7zr failed ({e}); using {cli}")
        subprocess.run([cli, "x", "-y", f"-o{out_dir}", str(archive)], check=True)


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    ok = {name: download(name, url) for name, url in FILES.items()}

    for name, out_dir in EXTRACT_TO.items():
        if ok[name]:
            extract(RAW_DIR / name, out_dir)

    for out_dir in EXTRACT_TO.values():
        if out_dir.exists():
            files = sorted(p for p in out_dir.rglob("*") if p.is_file())
            print(f"\n{out_dir.relative_to(ROOT)}: {len(files)} files")
            for p in files:
                print(f"  {p.relative_to(out_dir)}  ({p.stat().st_size / 1e6:.1f} MB)")

    missing = [n for n, good in ok.items() if not good]
    if missing:
        print(f"\nMissing: {', '.join(missing)} - see manual download instructions above.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
