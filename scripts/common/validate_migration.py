"""Read-only migration integrity check. Run locally with the private inventory."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import zipfile

root = Path(__file__).resolve().parents[2]
archive = root / "archive/legacy_runs"
rows = json.loads((archive/"inventory.json").read_text(encoding="utf-8"))
release = root/"releases/OS0001_MORPH_05122026_V0"


def verify(ok, message):
    if not ok:
        raise SystemExit(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


counts = Counter()
verify(len(rows) == len({r["destination"] for r in rows}) == 567, "Incomplete migration inventory")
with zipfile.ZipFile(archive/"rollback.zip") as originals:
    for row in rows:
        source, name = row["source"], row["destination"]
        target = root / name
        if name.startswith("runs/legacy_unversioned/") and not target.exists():
            target = archive / name.split("/",1)[1]
        verify(target.is_relative_to(root) and ".." not in target.parts and target.is_file(), "Missing or unsafe: " + name)
        if source.startswith("deliverables/"):
            counts["release"] += 1
        else:
            verify(sha(originals.read(source))==row["sha256"], "Rollback mismatch: "+source)
            counts["rollback"] += 1
        if sha(target.read_bytes())==row["sha256"]:
            counts["unchanged"] += 1
        else:
            editable = (name in ("README.md",".gitignore","docs/history/PADPLAN_3MM.md") or name.startswith(("config/","scripts/"))
                        or re.fullmatch(r"docs/[^/]+\.md",name))
            verify(editable, "Unexpected artifact change: "+name)
            counts["edited_source_or_docs"] += 1

for index,alg in [(release/"SHA256SUMS","sha256"),(release/"reports"/(release.name+".md5"),"md5")]:
    wanted, rel = index.read_text().split()
    data = (release/rel).read_bytes()
    verify(hashlib.new(alg,data).hexdigest()==wanted, "GDS checksum failure")
    verify((release/"upload"/Path(rel).name).read_bytes()==data, "Upload GDS mismatch")
    print(alg,wanted)
for cdl in (release/"cdl").glob("*.cdl"):
    for part in re.findall(r"(?im)^\.include\s+(\S+)",cdl.read_text(errors="replace")):
        verify((cdl.parent/part.strip("\"'")).is_file(),"Missing CDL dependency: "+part)
print(json.dumps(counts,sort_keys=True))
