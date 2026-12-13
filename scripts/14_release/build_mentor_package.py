"""Create a private review ZIP from a named release without changing it."""
from pathlib import Path
import argparse
import hashlib
import zipfile

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument("release", help="An existing directory name in releases/")
name = parser.parse_args().release
source = (root/"releases"/name).resolve()
if source.parent != root/"releases" or not source.is_dir() or source.name != name:
    parser.error("Select an existing release")
for line in (source/"SHA256SUMS").read_text().splitlines():
    wanted, path = line.split(maxsplit=1)
    item = (source/path).resolve()
    if not item.is_relative_to(source) or hashlib.sha256(item.read_bytes()).hexdigest()!=wanted:
        parser.error("Release checksum failure")
dest = root/"archive/mentor_packages"
dest.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(dest/(name+".zip"), "x", zipfile.ZIP_DEFLATED) as archive:
    for file in sorted(source.rglob("*")):
        if file.is_file() and file.resolve().is_relative_to(source):
            archive.write(file, file.relative_to(source.parent))
print("Private review archive created. Check technology redistribution rights before sharing.")
