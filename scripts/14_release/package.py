"""Build a new local release from one verified implementation, never in place."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
PROTECTED = "OS0001_MORPH_05122026_V0"


def check(ok, msg):
    if not ok:
        raise SystemExit(msg)


def copy(src, dst):
    check(src.is_file() and src.stat().st_size, f"Missing or empty: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def files(folder):
    return sorted(f for f in folder.rglob("*") if f.is_file())


def main():
    name = os.environ["RELEASE_ID"]
    check(re.fullmatch(r"OS[0-9]{4}_[A-Za-z0-9]+_[0-9]{8}_V[0-9]+",name)
          and name.lower()!=PROTECTED.lower(), "Select a new SILICON_DESIGN_DDMMYYYY_Vn ID")
    check(name.startswith(os.environ["SILICON_NO"]+"_"), "Silicon ID mismatch")
    run = Path(os.environ["RUN_DIR"]).resolve()
    check(run.parent==ROOT/"runs" and run.name==os.environ["RUN_ID"], "Invalid run")
    meta=json.loads((run/"manifest.json").read_text())
    check(meta.get("managed")==1 and meta["run_id"]==run.name, "Run not managed")
    for stage in ("09_sta","10_postlayout_sim","11_gds","12_drc","13_lvs"):
        check(meta["stages"].get(stage,{}).get("status")=="PASS", "Missing stage: "+stage)
    parent=ROOT/"releases"
    parent.mkdir(exist_ok=True)
    dest=parent/name
    check(parent.resolve()==parent and not dest.exists(), "Unsafe or occupied destination")
    raw=run/"reports/raw/signoff"
    drc=raw/"morph_top_drc.lyrdb"
    db=ET.parse(drc).getroot()
    check(db.tag=="report-database" and db.find("items") is not None and db.find(".//item") is None,
          "Invalid or non-clean DRC database")
    check((raw/"morph_top_lvs_status.txt").read_text().strip()=="PASS", "LVS failed")
    log=(run/"logs/raw/13_lvs.log").read_text(errors="replace")
    check("Congratulations! Netlists match" in log and "Netlists don't match" not in log,
          "Missing unambiguous full-chip LVS evidence")
    chip=Path(os.environ["CHIP_GDS"])
    cdl=Path(os.environ["CHIP_CDL"])
    check(all(f.resolve().is_relative_to(run) for f in (chip,cdl)), "External chip input")
    with tempfile.TemporaryDirectory(dir=parent,prefix=".package-") as tmp:
        out=Path(tmp)/name
        gds=out/"gds"/(name+".gds")
        copy(chip,gds)
        for f in ("morph_top_chip.cdl","morph_top_core.cdl","io_pad_cp8d.cdl","core_iolib_cp8d.cdl"):
            copy(cdl.parent/f,out/"cdl"/f)
        for f in ("morph_top_native.v","morph_top_routed.v","morph_top_routed_sim.v",
                  "morph_top.spef","morph_top_min.sdf","morph_top_typ.sdf","morph_top_max.sdf"):
            matches=[x for d in ("syn","pnr","signoff/09_sta") for x in (run/d).rglob(f)]
            check(len(matches)==1,"Missing or ambiguous "+f)
            copy(matches[0],out/"netlist"/f)
        for d in ("scripts","config","constraints","rtl","tb"):
            shutil.copytree(ROOT/d,out/d,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
        copy(ROOT/"Makefile",out/"Makefile")
        for d in ("reports","logs"):
            shutil.copytree(run/d,out/d)
        for p in (run/"signoff/11_chip_assembly/padframe").glob("*"):
            if p.suffix in (".txt",".csv"):
                copy(p,out/"reports"/p.name)
        copy(raw/"morph_top_lvs.lvsdb",out/"reports/morph_top_lvs.lvsdb")
        copy(raw/"morph_top_lvs_status.txt",out/"reports/morph_top_lvs_status.txt")
        copy(drc,out/"reports"/(name+"_drc.txt"))
        md5=out/"reports"/(name+".md5")
        md5.write_text(hashlib.md5(gds.read_bytes()).hexdigest()+"  gds/"+gds.name+"\n")
        for f in (gds,md5,out/"reports"/(name+"_drc.txt")):
            copy(f,out/"upload"/f.name)
        (out/"MANIFEST.txt").write_text(f"Run: {run.name}\nRevision: {meta['git_sha']}\nLocal package. See reports for limitations.\n")
        (out/"SHA256SUMS").write_text("".join(hashlib.sha256(f.read_bytes()).hexdigest()+"  "+
                                     f.relative_to(out).as_posix()+"\n" for f in files(out)))
        dest.mkdir()
        for f in out.iterdir():
            f.rename(dest/f.name)
    print("Local package",dest)


if __name__=="__main__":
    main()
