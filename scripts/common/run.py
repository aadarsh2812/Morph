"""Run a MORPH stage range with verified checkpoints. Requires Python 3.9+."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"
STAGES = dict(zip(
    "rtl syn gls floorplan pdn placement cts routing antenna rcx sta postlayout gds drc lvs pictures".split(),
    """00_rtl_sim 01_synthesis 02_gate_sim 03_floorplan 04_pdn 05_placement
    06_cts 07_routing 07_antenna 08_rcx 09_sta 10_postlayout_sim 11_gds
    12_drc 13_lvs 16_pictures""".split()))
EXTRA = {"frame": "17_padframe", "release": "15_submit", "audit": "18_tapeout_audit"}
LABELS = {**STAGES, **EXTRA}
KEYS = list(STAGES)
QOR = ROOT / "scripts/13_reporting/qor.py"
TOOLS = {"bash":"--version","iverilog":"-V","vvp":"-V","yosys":"-V",
         "sta":"-version","klayout":"-v","docker":"--version","make":"--version"}
PROTECTED = "OS0001_MORPH_05122026_V0"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def write(path, data):
    tmp = path.with_name("." + path.name + "." + uuid.uuid4().hex)
    tmp.write_text(data, encoding="utf-8")
    tmp.replace(path)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for part in iter(lambda: stream.read(1048576), b""):
            h.update(part)
    return h.hexdigest()


def fingerprint(paths):
    return {p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else str(p): digest(p)
            for p in paths if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".console"}


def command(args):
    try:
        return subprocess.check_output(args, cwd=ROOT, stderr=subprocess.STDOUT,
                                       timeout=15, text=True, errors="replace").strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def script(stem):
    found = list((ROOT / "scripts").glob("*/" + stem + ".sh"))
    require(len(found) == 1, "Missing or ambiguous wrapper: " + stem)
    return found[0]


def selected(name):
    if not name or name == "latest":
        ref = RUNS / "latest"
        require(ref.is_file() and not ref.is_symlink(), "Select RUN=<run_id>")
        name = ref.read_text().strip()
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name), "Invalid run ID")
    path = RUNS / name
    require(path.is_dir() and path.resolve().parent == RUNS and not path.is_symlink(),
            "Unknown or unsafe run: " + name)
    return path


def load(path):
    m = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    require(m["run_id"] == path.name, "Run identity mismatch")
    return m


def report(path, base="", promote=False):
    args = [sys.executable, "-B", str(QOR), path.name]
    if base:
        args += ["--base", base]
    if promote:
        args.append("--promote")
    subprocess.run(args, cwd=ROOT, check=True)


def products(path):
    return fingerprint(p for d in ("sim","syn","pnr","signoff","reports/raw","reports/pictures","logs/raw")
                       for p in (path / d).rglob("*"))


def verify(path, m):
    require(m.get("managed") == 1, "Historical snapshots cannot supply checkpoints")
    require(m.get("artifacts") == products(path), "Checkpoint files changed or missing")


def copy_checkpoint(src, dest, m, names):
    verify(src, m)
    expected = {}
    for name in names:
        expected.update(m["stages"][LABELS[name]].get("outputs", {}))
    require(expected, "No checkpoint products recorded")
    for key, checksum in expected.items():
        require(m["artifacts"].get(key)==checksum, "Checkpoint changed after requested stage")
        rel = (ROOT / key).relative_to(src)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / rel, target)
        require(digest(target)==checksum, "Checkpoint copy verification failed")


def context():
    inputs = fingerprint(p for d in ("config","scripts","constraints","tb","rtl","technology")
                         for p in (ROOT / d).rglob("*"))
    pdk = Path(os.environ.get("CP8D_PDK_ROOT") or ROOT/"technology/pdk/scl_cp8d").resolve()
    if not pdk.is_relative_to(ROOT / "technology"):
        inputs.update({"external_pdk/"+p.relative_to(pdk).as_posix():digest(p)
                       for p in pdk.rglob("*") if p.is_file()})
    if os.getenv("SDC_FILE"):
        inputs["selected_sdc"] = digest(Path(os.environ["SDC_FILE"]))
    def group(parts):
        items = sorted((k,v) for k,v in inputs.items() if k.startswith(parts))
        return hashlib.sha256(json.dumps(items).encode()).hexdigest()
    settings = {k:os.getenv(k) for k in ("CLOCK_PORT","CLOCK_PERIOD","SDC_FILE","TOP_CELL",
                "SILICON_NO","DESIGN_NAME","OPENROAD_IMG","CP8D_PDK_ROOT","PADFRAME_DB")}
    info = dict(constraints=group(("constraints/","selected_sdc")),pdk=group(("technology/","external_pdk/")),
                corners="min,typ,max",library_units="Liberty",power_assumptions="unavailable")
    tools = {k:(command([k,v]).splitlines() or ["unavailable"])[0] for k,v in TOOLS.items()}
    image = next((line.split("=",1)[1].strip('"') for line in (ROOT/"config/technology.sh").read_text().splitlines()
                  if line.startswith("export OPENROAD_IMG=")), "unavailable")
    tools["OpenROAD image"] = image
    return dict(inputs=inputs, settings=settings, comparison=info, tools=tools)


def run_one(path, m, key, release):
    stem = LABELS[key]
    wrapper = script(stem)
    (path/"work").mkdir(exist_ok=True)
    raw = path/"logs/raw"
    raw.mkdir(parents=True,exist_ok=True)
    console = raw/(stem+".console")
    flow = path/"logs/00_flow.log"
    args = ["bash",str(wrapper)]
    env = dict(os.environ, PROJECT_ROOT=str(ROOT), RUN_ID=path.name, RUN_DIR=str(path),
               PYTHONDONTWRITEBYTECODE="1", RELEASE_ID=release)
    before = products(path)
    start = time.monotonic()
    state = dict(status="RUNNING", started_utc=now(), command="bash "+wrapper.relative_to(ROOT).as_posix())
    prior_outputs = m["stages"].get(stem, {}).get("outputs", {})
    m["stages"][stem] = state
    def event():
        with flow.open("a",encoding="utf8") as f:
            print(path.name,stem,json.dumps({k:v for k,v in state.items() if k!="outputs"}),file=f)
        write(path/"manifest.json",json.dumps(m,indent=2))
    event()
    with console.open("a",encoding="utf8") as f:
        print(now(),path.name,state["command"],file=f,flush=True)
        try:
            rc = subprocess.run(args,cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT).returncode
        except OSError as e:
            print(e,file=f)
            rc = 127
        except KeyboardInterrupt:
            rc = 130
    after = products(path)
    # A retry may produce the same bytes as a failed attempt.
    state["outputs"] = {k:v for k,v in after.items() if before.get(k)!=v or k in prior_outputs}
    state.update(status="FAIL" if rc else "PASS", ended_utc=now(), exit_code=rc,
                 seconds=round(time.monotonic()-start,3))
    event()
    print(f"[{state['status']}] {key}",flush=True)
    if rc:
        with console.open("rb") as f:
            f.seek(max(0,console.stat().st_size-4096))
            print(f.read().decode(errors="replace")[-1200:],file=sys.stderr)
        print(f"Run {path.name}, exit {rc}, see {console}",file=sys.stderr)
    return rc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["check","status","clean","run","resume","compare","qor",*LABELS])
    action = p.parse_args().action
    os.chdir(ROOT)
    RUNS.mkdir(exist_ok=True)
    require(RUNS.resolve()==RUNS, "Unsafe runs root")
    run,base,target,release = (os.getenv(k,"") for k in ("RUN","BASE","TARGET","RELEASE_ID"))
    if action=="check":
        for stem in LABELS.values():
            script(stem)
        missing = [t for t in TOOLS if not shutil.which(t)]
        print("Missing tools:",", ".join(missing) or "none")
        require(not missing,"Install missing tools before full flow")
        with tempfile.TemporaryDirectory(prefix="preflight_",dir=RUNS) as tmp:
            subprocess.run(["bash","-eu","-c",'source config/env.sh; for x in "$LIB_MIN" "$LIB_TYP" "$LIB_MAX" "$CORE_VERILOG" "$SDC_FILE" "$DRC_DECK" "$LVS_DECK" "$FRAME_GDS" "$PAD_CDL" "$DEF2GDS"; do morph_require_file "$x"; done'],
                       env=dict(os.environ,RUN_ID=Path(tmp).name,RUN_DIR=tmp),check=True)
        for wrapper in [*(ROOT/"scripts").glob("*/*.sh"), *(ROOT/"config").glob("*.sh")]:
            subprocess.run(["bash","-n",str(wrapper)],check=True)
        subprocess.run(["docker","info"],stdout=subprocess.DEVNULL,check=True)
        return
    if action=="status":
        m=load(selected(run))
        print(m["run_id"],m["status"])
        for k,v in m["stages"].items():
            print(k,v["status"])
        return
    if action=="clean":
        require(run and run!="latest","Explicit RUN required")
        path=selected(run)
        m=load(path)
        require(m.get("managed")==1 and m["status"]!="RUNNING" and
                re.fullmatch(r"\d{8}_\d{6}_[a-z0-9]+(?:_[a-f0-9]+)?",run) and
                not (path/".lock").exists(),"Protected or active run")
        # rmtree unlinks nested symlinks without traversing them (stream-out aliases).
        require(not path.is_symlink() and path.resolve().parent==RUNS, "Unsafe clean target")
        # Keep the small QoR record even after removing the full run.
        summary = path/"reports/metrics.json"
        if summary.is_file():
            history = ROOT/"reports/history"/run
            history.mkdir(parents=True, exist_ok=True)
            for item in (path/"reports").iterdir():
                if item.is_file() and item.suffix in (".json", ".md", ".txt", ".rpt"):
                    shutil.copyfile(item,history/item.name)
        shutil.rmtree(path)
        latest=RUNS/"latest"
        if latest.is_file() and latest.read_text().strip()==run:
            latest.unlink()
        return
    if action in ("qor","compare"):
        if action=="compare":
            require(base and target,"Specify BASE and TARGET")
        return report(selected(target or run),base)

    require(not any(os.getenv(k) for k in ("STA_NETLIST","MORPH_OUT_GDS","MORPH_CORE_GDS","MORPH_GDS")), "Unset external artifact overrides before managed execution")
    if action in ("audit","release"):
        require(run and re.fullmatch(r"OS[0-9]{4}_[A-Za-z0-9]+_[0-9]{8}_V[0-9]+",release)
                and release.lower()!=PROTECTED.lower(),"Select RUN and new RELEASE_ID")
        folder=ROOT/"releases"/release
        require(folder.resolve().parent==ROOT/"releases","Unsafe release directory")
        if action=="release":
            require(not folder.exists(),"Release already exists")
        else:
            require(folder.is_dir(),"Missing release")
    ctx=context()
    if action in ("resume","release","audit"):
        require(run,"Explicit RUN required")
        path=selected(run)
        m=load(path)
        verify(path,m)
        require(all(m.get(k)==v for k,v in ctx.items()),"Incompatible inputs or tool versions")
        if action=="resume":
            todo=[k for k in m["plan"] if m["stages"].get(LABELS[k],{}).get("status")!="PASS"]
            require(todo,"No stages to resume")
        else:
            require(all(m["stages"].get(s,{}).get("status")=="PASS" for s in STAGES.values()),
                    "Complete a verified implementation first")
            todo=[action]
    else:
        require(not run,"Use BASE to start from a checkpoint, or resume RUN=...")
        first=os.getenv("FROM") or "rtl"
        last=os.getenv("TO") or "pictures" if action=="run" else action
        if action=="frame":
            plan=["frame"]
        else:
            require(first in KEYS and last in KEYS and KEYS.index(first)<=KEYS.index(last),"Invalid stage range")
            plan=KEYS[:KEYS.index(last)+1]
        start=plan.index(first) if action!="frame" else 0
        if start:
            require(base,"FROM requires an explicit BASE")
            src=selected(base)
            old=load(src)
            verify(src,old)
            require(all(old.get(k)==v for k,v in ctx.items()),"Incompatible checkpoint")
            require(all(old["stages"].get(LABELS[k],{}).get("status")=="PASS" for k in plan[:start]),
                    "Checkpoint lacks successful prerequisites")
        sha=command(["git","rev-parse","HEAD"]) or "unknown"
        name=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S_")+sha[:7]
        path=RUNS/name
        if path.exists():
            path=RUNS/(name+"_"+uuid.uuid4().hex[:8])
        path.mkdir()
        m=dict(ctx,run_id=path.name,managed=1,git_sha=sha,dirty=bool(command(["git","status","--porcelain"])) if sha!="unknown" else None,
               started_utc=now(),tag=os.getenv("TAG",""),plan=plan,stages={},
               design=dict(top="morph_top",silicon=os.getenv("SILICON_NO","OS0001"),technology="SCL CP8D",
                           clock_port=os.getenv("CLOCK_PORT","SCLK"),clock_period_ns=os.getenv("CLOCK_PERIOD","100")))
        if start:
            copy_checkpoint(src,path,old,plan[:start])
            m["base"]=src.name
            for k in plan[:start]:
                old_stage = old["stages"][LABELS[k]]
                inherited = {a.replace("runs/"+src.name+"/","runs/"+path.name+"/",1):v for a,v in old_stage["outputs"].items()}
                m["stages"][LABELS[k]]=dict(old_stage,inherited_from=src.name,outputs=inherited)
        todo=plan[start:]
    lock=path/".lock"
    lock.touch(exist_ok=False)
    try:
        print("Run",path.name,flush=True)
        m["status"]="RUNNING"
        m.pop("ended_utc",None)
        if release:
            m["release_id"]=release
        rc=0
        for key in todo:
            rc=run_one(path,m,key,release)
            if rc:
                break
        m.update(ended_utc=now(),artifacts=products(path),status="FAIL" if rc else "PASS")
        write(path/"manifest.json",json.dumps(m,indent=2))
        complete = not rc and m["plan"] == KEYS and action not in ("release","audit")
        report(path, promote=complete)
        if not complete:
            latest = RUNS/"latest"
            if not latest.exists() or load(selected("latest")).get("plan") != KEYS or load(selected("latest"))["status"] != "PASS":
                write(latest,path.name+"\n")
        if rc:
            raise SystemExit(rc)
    finally:
        lock.unlink()


if __name__=="__main__":
    main()
