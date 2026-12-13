#!/usr/bin/env python3
"""Summarize MORPH run evidence and compare compatible QoR measurements."""
import argparse
import csv
from contextlib import contextmanager
from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
NUM = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
CORNERS = ("min", "typ", "max")
LEGACY = "legacy_unversioned"
GROUPS = {
    "01_verification": (("00_rtl_sim", "02_gate_sim"), "Icarus Verilog / Verilator"),
    "02_synthesis": (("01_synthesis",), "Yosys / ABC"),
    "03_floorplan_pdn": (("03_floorplan", "04_pdn"), "OpenROAD"),
    "04_placement_cts": (("05_placement", "06_cts"), "OpenROAD"),
    "05_routing_extraction": (("07_routing", "07_antenna", "08_rcx"), "OpenROAD"),
    "06_timing": (("09_sta",), "OpenSTA"),
    "07_postlayout": (("10_postlayout",), "Icarus Verilog"),
    "08_chip_assembly": (("11_gds", "17_padframe", "16_pictures", "15_chip_png", "15_core_png",
                         "15_id_png", "15_logo_png", "15_marks_placement_png", "15_silicon_png",
                         "15_zoom_png"), "OpenROAD / KLayout / Python"),
    "09_physical_verification": (("12_drc", "13_lvs"), "KLayout"),
    "10_release": (("15_submit", "18_tapeout_audit"), "Python / KLayout"),
}
REPORTS = {
    "01_verification": ("verification", "sim", "coverage", "sdf"),
    "02_synthesis": ("synthesis",),
    "03_floorplan_pdn": ("floorplan", "pdn"),
    "04_placement_cts": ("placement", "cts"),
    "05_routing_extraction": ("routing", "antenna", "extraction"),
    "06_timing": ("timing",),
    "07_power": ("power",),
    "08_physical_verification": ("physical_verification", "routing", "antenna", "lvs", "drc"),
    "09_tapeout_readiness": ("release", "drc", "lvs", "antenna"),
}
HISTORY = {
    "cell_count": "synthesis.cell_count",
    "sequential_cell_count": "synthesis.sequential_cell_count",
    "cell_area": "synthesis.cell_area",
    "core_area": "floorplan.core_area",
    "die_area": "floorplan.die_area",
    "utilization": "placement.utilization",
    "buffer_count": "synthesis.buffer_count",
    "clock_skew": "cts.clock_skew",
    "setup_worst_slack": "timing.setup_worst_slack.max",
    "hold_worst_slack": "timing.hold_worst_slack.min",
    "setup_wns": "timing.setup_wns.max",
    "hold_wns": "timing.hold_wns.min",
    "setup_tns": "timing.setup_tns.max",
    "hold_tns": "timing.hold_tns.min",
    "total_power": "power.total",
    "wirelength": "routing.wirelength",
    "via_count": "routing.via_count",
    "drc_violations": "drc.signoff_violations",
    "lvs_mismatches": "lvs.mismatches",
    "antenna_violations": "antenna.generic_net_violations",
    "runtime": "release.runtime",
}
LOWER = {"clock_skew", "total_power", "drc_violations", "lvs_mismatches", "antenna_violations", "runtime"}
HIGHER = {key for key in HISTORY if key.startswith(("setup_", "hold_"))}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as f:
        f.write(content)
    try:
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def match(pattern, data):
    matches = list(re.finditer(pattern, data, re.M | re.I))
    return matches[-1] if matches else None


def digest(path, name):
    checksum = hashlib.new(name)
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def select(run_id):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", run_id):
        raise ValueError(f"Invalid run ID {run_id!r}")
    runs = ROOT / "runs"
    path = runs / run_id
    if path.is_symlink() or not path.is_dir() or path.resolve().parent != runs.resolve():
        raise ValueError(f"Run directory missing or invalid for {run_id!r}")
    return path


def raw_reports(path):
    return sorted(p for p in (path / "reports/raw").rglob("*") if p.is_file())


def status(value):
    value = str(value or "UNAVAILABLE").upper()
    return {"PASSED": "PASS", "FAILED": "FAIL", "SUCCESS": "PASS", "RUNNING": "INCOMPLETE"}.get(value, value)


class Evidence:
    def __init__(self, path, manifest):
        self.path = path
        self.manifest = manifest
        self.values = {}
        self.reports = raw_reports(path)

    def put(self, key, value=None, source=None, unit=None, state=None, corner=None):
        source_name = None
        if source:
            source_name = source.relative_to(self.path).as_posix() if source.is_relative_to(self.path) else (
                "../../" + source.relative_to(ROOT).as_posix())
        self.values[key] = {
            "value": value,
            "status": state or ("UNAVAILABLE" if value is None else "AVAILABLE"),
            "source": source_name,
            "units": unit,
            "stage": key.split(".", 1)[0],
            "corner": corner,
            "run_id": self.path.name,
        }

    def num(self, key, source, pattern, unit, cast=float, state=None, corner=None):
        result = match(pattern, read(source))
        if result:
            self.put(key, cast(result[1]), source, unit, state, corner)
        else:
            self.put(key, source=source if source.is_file() else None, unit=unit, state=state, corner=corner)

    def log(self, name):
        return self.path / "logs/raw" / (name + ".log")

    def report(self, name):
        # Older archived tool runs retain their original report filenames.
        names = [name]
        if name.endswith(".txt"):
            names.append(name[:-4] + ".rpt")
        return next((p for candidate in names for p in self.reports if p.name == candidate),
                    self.path / "reports/raw" / name)

    def artifact(self, directory, name):
        return next(iter(sorted((self.path / directory).rglob(name))), self.path / directory / name)


def electrical(e):
    yosys = e.log("01_synthesis")
    data = read(yosys)
    if version := match(r"^Yosys [^\r\n]+", data):
        e.put("synthesis.yosys_version", version[0], yosys)
    top = e.manifest.get("design", {}).get("top", "morph_top")
    stats = data.split(f"=== {top} ===")[-1]
    cells = match(rf"^\s*(?:Number of cells:\s*(\d+)|(\d+)\s+(?:{NUM}\s+)?cells)\s*$", stats)
    if cells:
        total = int(cells[1] or cells[2])
        e.put("synthesis.cell_count", total, yosys, "cells")
        distribution = {}
        for row in stats[cells.end():].splitlines():
            old = re.fullmatch(r"\s+([A-Z][A-Z0-9_]+)\s+(\d+)\s*", row)
            new = re.fullmatch(rf"\s+(\d+)\s+(?:{NUM}\s+)?([A-Z][A-Z0-9_]+)\s*", row)
            if old:
                distribution[old[1]] = int(old[2])
            if new:
                distribution[new[2]] = int(new[1])
        if distribution and sum(distribution.values()) == total:
            e.put("synthesis.cell_distribution", distribution, yosys)
            # The CP8D DFCL family is the mapped flip-flop family.
            sequential = sum(count for name, count in distribution.items() if name.startswith("DFCL"))
            if all(name.startswith(("DFCL", "ADNR", "AND", "AOI", "BUFF", "INVR", "MX", "NND", "NOR", "OAI", "OR", "XN", "XO", "TIE"))
                   for name in distribution):
                e.put("synthesis.sequential_cell_count", sequential, yosys, "cells")
                e.put("synthesis.flip_flop_count", sequential, yosys, "cells")
                e.put("synthesis.combinational_cell_count", total - sequential, yosys, "cells (includes ties)")
            for prefix, label in (("BUFF", "buffer_count"), ("INVR", "inverter_count")):
                count = sum(n for name, n in distribution.items() if name.startswith(prefix))
                e.put("synthesis." + label, count, yosys, "cells")
    e.num("synthesis.cell_area", yosys, rf"^\s*Chip area for (?:top )?module .*?:\s*({NUM})", "Liberty area units")
    if data:
        e.put("synthesis.warning_count", len(re.findall(r"^\s*Warning:", data, re.M)), yosys, "log messages")
    inferred = len(re.findall(r"^Creating register for signal", data, re.M))
    if inferred:
        e.put("synthesis.inferred_structures", {"register_creation_records": inferred}, yosys)
    for name in ("inferred_structures", "cell_count", "sequential_cell_count", "flip_flop_count",
                 "combinational_cell_count", "buffer_count", "inverter_count"):
        if "synthesis." + name not in e.values:
            e.put("synthesis." + name)

    for name in ("00_rtl_sim", "02_gate_sim", "10_postlayout_sim", "10_postlayout_sdf_min", "10_postlayout_sdf_max"):
        log = e.log(name)
        data = read(log)
        failed = re.findall(r"^\s*(?:FAIL:|FATAL:)\s*(.*)$", data, re.M)
        passed = match(r"^PASS: MORPH .*$", data)
        state = "FAIL" if failed else "PASS" if passed else "INCOMPLETE" if data else "NOT_RUN"
        corner = name.rsplit("_", 1)[-1] if "sdf" in name else None
        e.put(f"sim.{name}", len(failed) if data else None, log if data else None, "failed test messages", state, corner)
        e.num(f"sim.{name}.vectors", log, r"^PASS: MORPH .*?\((\d+) arithmetic vectors", "vectors", int, corner=corner)
        if corner:
            if "SDF WARNING: INTERCONNECT not supported" in data:
                e.put(f"sdf.{corner}.annotation", "INTERCONNECT unsupported by simulator", log,
                      state="INCOMPLETE", corner=corner)
            else:
                e.put(f"sdf.{corner}.annotation", source=log if data else None,
                      state="UNAVAILABLE", corner=corner)
            e.num(f"sdf.{corner}.observed_clock_to_out", log, r"^PASS: SDF timing observed: max MISO clock-to-out = (\d+) ps", "ps", int, corner=corner)
    for field in ("functional", "fsm_states", "fsm_transitions", "line", "toggle"):
        e.put(f"coverage.{field}")


def timing(e):
    for corner in CORNERS:
        log = e.log(f"09_sta_{corner}")
        if read(log):
            netlist = match(r"^STAGE_INFO netlist:\s*(.*?)\s*$", read(log))
            if netlist:
                scenario = "Post-layout routed" if "routed" in netlist[1] else "Synthesis pre-layout" if "native" in netlist[1] else "UNAVAILABLE"
                e.put(f"timing.scenario.{corner}", scenario, log, corner=corner)
            annotated = match(r"^STAGE_INFO spef:", read(log))
            e.put(f"timing.spef_read.{corner}", source=log, state="PASS" if annotated else "UNAVAILABLE", corner=corner)
            for key, pattern in (
                ("annotation_coverage", rf"^\s*Parasitic annotation coverage:\s*({NUM})%"),
                ("unconstrained_endpoints", r"^\s*There (?:is|are) (\d+) unconstrained endpoint"),
            ):
                e.num(f"timing.{key}.{corner}", log, pattern, "%" if key.endswith("coverage") else "endpoints", corner=corner)
        for check in ("setup", "hold", "recovery", "removal"):
            path = e.report(f"sta_{check}_{corner}.txt")
            data = read(path)
            # Each path group has its own entry; keep the lowest slack and its endpoints together.
            paths = re.split(r"(?m)(?=^Startpoint:)",data)
            data = min(paths,key=lambda block:float(m[1]) if (m:=match(rf"^\s*({NUM})\s+slack\s+\(",block)) else float("inf"))
            slack = match(rf"^\s*({NUM})\s+slack\s+\((MET|VIOLATED)\)", data)
            outcome = "NO_PATHS" if "No paths found" in data else "FAIL" if data.startswith("ERROR:") else None
            if slack and not outcome:
                start = match(r"^Startpoint:\s*(.*)$", data)
                end = match(r"^Endpoint:\s*(.*)$", data)
                values = {"slack_ns": float(slack[1]), "startpoint": start[1] if start else None,
                          "endpoint": end[1] if end else None}
                e.put(f"timing.{check}_path.{corner}", values, path, "ns", "PASS" if slack[2] == "MET" else "FAIL", corner)
            else:
                e.put(f"timing.{check}_path.{corner}", source=path if data else None, state=outcome, corner=corner)
            if check not in ("setup", "hold"):
                continue
            worst = e.report(f"sta_wns_{check}_{corner}.txt")
            tns = e.report(f"sta_tns_{check}_{corner}.txt")
            key = f"timing.{check}"
            result = match(rf"^worst slack (?:max|min)\s+({NUM})\s*$", read(worst))
            if slack and result and not outcome:
                signed = float(result[1])
                e.put(f"{key}_worst_slack.{corner}", signed, worst, "ns", corner=corner)
                e.put(f"{key}_wns.{corner}", min(0.0, signed), worst, "ns", corner=corner)
                e.num(f"{key}_tns.{corner}", tns, rf"^tns (?:max|min)\s+({NUM})\s*$", "ns", corner=corner)
            else:
                for label in ("worst_slack", "wns", "tns"):
                    e.put(f"{key}_{label}.{corner}", source=path if data else None, unit="ns",
                          state=outcome, corner=corner)
    design = e.manifest.get("design", {})
    period = design.get("clock_period_ns")
    if isinstance(period, (int, float, str)) and re.fullmatch(NUM, str(period)) and float(period) > 0:
        e.put("timing.clock_period", float(period), e.path / "manifest.json", "ns")
        e.put("timing.target_frequency", 1000 / float(period), e.path / "manifest.json", "MHz")
    else:
        # A full-cycle same-edge setup path provides a documented clock period.
        clock = design.get("clock_port")
        path = e.report("sta_setup_max.txt")
        path_text = read(path).split("\n\nStartpoint:", 1)[0]
        edges = re.findall(rf"^\s*({NUM})\s+{NUM}\s+clock {re.escape(clock or '')} \(rise edge\)", path_text, re.M)
        if clock and len(edges) == 2 and float(edges[1]) > float(edges[0]):
            measured_period = float(edges[1]) - float(edges[0])
            e.put("timing.clock_period", measured_period, path, "ns", corner="max")
            e.put("timing.target_frequency", 1000 / measured_period, path, "MHz", corner="max")
        else:
            e.put("timing.clock_period")
            e.put("timing.target_frequency")
    e.put("timing.clock_port", design.get("clock_port"), e.path / "manifest.json" if design else None)
    sta_log = e.log("09_sta")
    scenario = match(r"^current SDC scenario:\s*([^\r\n]+)", read(sta_log))
    e.put("timing.sdc", Path(scenario[1]).name if scenario else None, sta_log if scenario else None)
    e.put("timing.exceptions")
    e.put("timing.violating_endpoints")
    e.put("timing.corner_configuration", e.manifest.get("comparison", {}).get("corners"),
          e.path / "manifest.json" if e.manifest.get("comparison") else None)
    for key in ("internal", "switching", "leakage", "total", "activity_source", "voltage",
                "operating_corner", "assumptions", "annotation_coverage"):
        e.put("power." + key)


def physical(e):
    floorplan = e.log("03_floorplan")
    coordinates = match(rf"^STAGE_INFO die:\s*({NUM})\s+({NUM})\s+({NUM})\s+({NUM})\s+core:\s*"
                        rf"({NUM})\s+({NUM})\s+({NUM})\s+({NUM})\s+site:", read(floorplan))
    if coordinates:
        for label, offset in (("die", 1), ("core", 5)):
            x0, y0, x1, y1 = (float(coordinates[i]) for i in range(offset, offset + 4))
            e.put(f"floorplan.{label}_dimensions", [x1 - x0, y1 - y0], floorplan, "um")
            e.put(f"floorplan.{label}_area", (x1 - x0) * (y1 - y0), floorplan, "um^2")
            if label == "core" and y1 > y0:
                e.put("floorplan.core_aspect_ratio", (x1 - x0) / (y1 - y0), floorplan)
    else:
        definition = e.artifact("pnr/03_floorplan", "*_floorplan.def")
        data = read(definition)
        scale = match(r"^UNITS DISTANCE MICRONS (\d+)\s*;", data)
        region = match(r"^DIEAREA\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s*;", data)
        if scale and region and int(scale[1]) > 0:
            width = (int(region[3]) - int(region[1])) / int(scale[1])
            height = (int(region[4]) - int(region[2])) / int(scale[1])
            e.put("floorplan.die_dimensions", [width, height], definition, "um")
            e.put("floorplan.die_area", width * height, definition, "um^2")
        row_count = len(re.findall(r"^ROW ", data, re.M))
        if row_count:
            e.put("floorplan.placement_rows", row_count, definition, "rows")
        for key in ("core_dimensions", "core_area", "core_aspect_ratio"):
            e.put(f"floorplan.{key}")
    if "floorplan.placement_rows" not in e.values:
        e.num("floorplan.placement_rows", floorplan, r"^STAGE_INFO rows(?: after odd-row deletion)?: (\d+)", "rows", int)
    number_metrics = (
        ("floorplan.target_utilization", "03_floorplan", rf"Target utilization\s*[:=]?\s*({NUM})\s*%", "%", float),
        ("placement.target_density", "05_placement", rf"Target\s*density\s*[:=]?\s*({NUM})", "ratio", float),
        ("placement.utilization", "05_placement", rf"(?:Design area\s+.*?\s+|Util\(%\):\s*)({NUM})(?:\s*%\s+utilization|$)", "%", float),
        ("placement.cell_displacement", "05_placement", rf"Total displacement\s*[:=]?\s*({NUM})\s+um?\b", "um", float),
        ("cts.clock_sinks", "06_cts", r"Total number of sinks\s*[:=]\s*(\d+)", "pins", int),
        ("cts.clock_buffers", "06_cts", r"Created (\d+) clock buffers", "cells", int),
        ("cts.clock_skew", "06_cts", rf"Clock skew\s*[:=]\s*({NUM})\s+ns", "ns", float),
        ("cts.insertion_delay", "06_cts", rf"Insertion delay\s*[:=]\s*({NUM})\s+ns", "ns", float),
        ("routing.routed_nets", "07_routing", r"(?:Total number of )?Routed nets\s*[:=]\s*(\d+)", "nets", int),
        ("routing.wirelength", "07_routing", rf"Total wire length\s*[:=]\s*({NUM})\s+um", "um", float),
        ("routing.via_count", "07_routing", r"Total number of vias\s*[:=]\s*(\d+)", "vias", int),
        ("routing.drt_violations", "07_routing", r"Number of violations\s*=\s*(\d+)", "violations", int),
    )
    for name, log, pattern, unit, cast in number_metrics:
        e.num(name, e.log(log), pattern, unit, cast)
    # DRT prints counts during intermediate iterations. Require tool completion.
    if "STAGE_OK routing" not in read(e.log("07_routing")):
        e.put("routing.drt_violations", state="UNAVAILABLE")
    drt = e.report("morph_top_drt_drc.txt")
    if drt.is_file():
        e.put("routing.drt_report", drt.name, drt)
    antenna = e.report("morph_top_antenna.txt")
    for item in ("net", "pin"):
        e.num(f"antenna.generic_{item}_violations", antenna,
              rf"^{item} violations \(generic limits\):\s*(\d+)\s*$", "violations", int)
    e.put("antenna.foundry", source=antenna if antenna.is_file() else None, state="PENDING")
    spef = e.artifact("pnr/08_extraction", "*.spef")
    if spef.is_file() and spef.stat().st_size:
        with spef.open(encoding="utf-8", errors="replace") as stream:
            if stream.readline().lstrip().startswith("*SPEF"):
                e.put("extraction.spef", spef.name, spef, state="AVAILABLE")
    if "extraction.spef" not in e.values:
        e.put("extraction.spef")
    for key in ("pdn.configuration", "pdn.power_ground_connectivity", "pdn.ir_drop",
                "placement.legalization", "placement.congestion", "cts.clock_latency",
                "cts.transition_violations", "cts.capacitance_violations",
                "routing.layer_utilization", "routing.overflow", "extraction.annotation_coverage"):
        e.put(key)


def signoff(e):
    drc = e.report("morph_top_drc.lyrdb")
    drc_log = e.log("12_drc")
    lvs = e.report("morph_top_lvs.lvsdb")
    lvs_status = e.report("morph_top_lvs_status.txt")
    lvs_log = e.log("13_lvs")
    is_legacy = e.path.name == LEGACY
    for key, path in (("drc.database", drc), ("lvs.database", lvs)):
        e.put(key, path.name if path.is_file() else None, path if path.is_file() else None)
    drc_count = None
    if drc.is_file():
        try:
            native = ET.parse(drc).getroot()
            items = native.find("items")
            if native.tag == "report-database" and items is not None:
                drc_count = len(items.findall("item"))
                e.put("drc.signoff_violations", drc_count, drc, "database items",
                      "FAIL" if drc_count else "PASS")
        except ET.ParseError:
            e.put("drc.signoff_violations", source=drc, state="INCOMPLETE")
    if drc_count is None and is_legacy:
        recorded = match(r"^\s*DRC violations:\s*(\d+)\s*$", read(drc_log))
        if recorded:
            e.put("drc.signoff_violations", int(recorded[1]), drc_log, "historically reported violations",
                  "INCOMPLETE")
    if "drc.signoff_violations" not in e.values:
        e.put("drc.signoff_violations")
    verdict = read(lvs_status).strip()
    lvs_text = read(lvs_log)
    compared = "Congratulations! Netlists match" in lvs_text
    failed = "Netlists don't match" in lvs_text or (
        lvs.is_file() and "could not be compared because" in read(lvs))
    if failed or (verdict.startswith("FAIL") and verdict != "FAIL:no-result"):
        lvs_state = "FAIL"
    elif verdict == "PASS" and compared and lvs.is_file() and lvs.stat().st_size:
        lvs_state = "PASS"
    else:
        lvs_state = "INCOMPLETE" if verdict or lvs_text or lvs.is_file() else "UNAVAILABLE"
    e.put("lvs.top_level_comparison", f"Historical tool verdict {verdict}" if is_legacy and verdict else None,
          lvs_log if lvs_text else lvs_status if verdict else None, state=lvs_state)
    e.put("lvs.mismatches", 0 if lvs_state == "PASS" else None,
          lvs if lvs.is_file() else None, "violations", lvs_state if lvs_state != "FAIL" else "UNAVAILABLE")
    pad = e.log("17_padframe_verify")
    pattern = r"^PASS: pad frame structure matches"
    e.put("physical_verification.padframe", source=pad if pad.is_file() else None,
          state="PASS" if match(pattern, read(pad)) else "UNAVAILABLE")
    unused = e.artifact("signoff/11_chip_assembly", "unused_pad_ties.txt")
    e.put("physical_verification.unused_pad_configuration", unused.name if unused.is_file() else None,
          unused if unused.is_file() else None)

    audit = e.log("18_tapeout_audit")
    audit_text = read(audit)
    for key, pattern in (("top_cell", r"^top cell\s*:\s*(\S+)"),
                         ("layout_grid", r"^grid (.*)$"),
                         ("die_bbox", r"^bbox um\s*:\s*(.*)$")):
        outcome = match(pattern, audit_text)
        e.put("release." + key, outcome[1].strip() if outcome else None, audit if outcome else None)
    design = e.manifest.get("design", {})
    silicon = design.get("silicon") or design.get("silicon_no") or design.get("silicon_number")
    e.put("release.silicon_number", silicon, e.path / "manifest.json" if silicon else None)
    gds_line = match(r"^GDS\s*:\s*(.*?)\s*$", audit_text)
    basename = Path(gds_line[1]).name if gds_line else None
    audited_gds = e.artifact("signoff/11_chip_assembly/gds", basename) if basename else None
    chip_gds = e.artifact("signoff/11_chip_assembly/gds", "morph_top_chip.gds")
    e.put("release.assembled_gds", chip_gds.name if chip_gds.is_file() else None,
          chip_gds if chip_gds.is_file() else None)
    release_cdl = None
    audit_record = e.manifest.get("stages", {}).get("18_tapeout_audit", {})
    if status(audit_record.get("status")) == "PASS" and basename and re.fullmatch(
            r"OS[0-9]{4}_[A-Za-z0-9]+_[0-9]{8}_V[0-9]+\.gds", basename):
        release = ROOT / "releases" / Path(basename).stem
        if ("Run: " + e.path.name in read(release / "MANIFEST.txt").splitlines()
                and not release.is_symlink()):
            audited_gds = release / "gds" / basename
            release_cdl = release / "cdl/morph_top_chip.cdl"
    if audited_gds and audited_gds.is_file() and not audited_gds.name.endswith("_core.gds"):
        e.put("release.final_gds", audited_gds.name, audited_gds)
        for kind in ("md5", "sha256"):
            e.put("release.gds_" + kind, digest(audited_gds, kind), audited_gds)
    else:
        e.put("release.final_gds")
        e.put("release.gds_sha256")
        md5_line = match(r"^MD5\s*:\s*([0-9a-f]{32})\s+\S+", audit_text)
        e.put("release.gds_md5", md5_line[1] if is_legacy and md5_line else None,
              audit if is_legacy and md5_line else None,
              state="INCOMPLETE" if is_legacy and md5_line else "UNAVAILABLE")
    cdl = release_cdl or e.artifact("signoff/11_chip_assembly/cdl", "*_chip.cdl")
    e.put("release.final_cdl", cdl.name if cdl.is_file() else None, cdl if cdl.is_file() else None)
    for algorithm in ("md5", "sha256"):
        e.put(f"release.cdl_{algorithm}", digest(cdl, algorithm) if cdl.is_file() else None,
              cdl if cdl.is_file() else None)
    if audited_gds and audited_gds.is_file() and silicon:
        compliant = bool(re.fullmatch(rf"{re.escape(silicon)}_MORPH_\d{{8}}_V\d+\.gds",
                                     audited_gds.name))
        e.put("release.naming", source=audited_gds, state="PASS" if compliant else "FAIL")
    else:
        e.put("release.naming")
    e.put("release.foundry_checks", state="PENDING")
    e.put("release.readiness", state="FAIL" if lvs_state == "FAIL" or (drc_count or 0) > 0 else "PENDING")
    start, end = e.manifest.get("started_utc"), e.manifest.get("ended_utc")
    seconds = None
    if start and end:
        seconds = (datetime.fromisoformat(end.replace("Z", "+00:00"))
                   - datetime.fromisoformat(start.replace("Z", "+00:00"))).total_seconds()
    e.put("release.runtime", seconds, e.path / "manifest.json" if seconds is not None else None, "s")


def constraint_summary(path, manifest):
    """Read the MORPH SDC subset as data only. Never execute project Tcl."""
    inputs = manifest.get("inputs", {})
    expected = inputs.get("selected_sdc") or inputs.get("constraints/morph_top.sdc")
    if not expected:
        return {}
    # The run may be opened on a different host. Match by content, not absolute path.
    for source in (ROOT/"constraints").glob("*.sdc"):
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() == expected:
            break
    else:
        return {"note": "SDC source differs or is external. Check the original run input."}
    text = data.decode("utf8", errors="replace")
    period = float(manifest["design"]["clock_period_ns"])
    def setting(pattern):
        m = re.search("^"+pattern+r"\s*$", text, re.M)
        return m[1] if m else None
    clock = setting(r"set clk_name\s+(\w+)")
    uncertainty = setting(rf"set_clock_uncertainty\s+({NUM})\s+\[get_clocks \*\]")
    transition = setting(rf"set_clock_transition\s+({NUM})\s+\[get_clocks \*\]")
    factors = dict(re.findall(rf"^set (\w+) \[expr \{{({NUM}) \* \$clk_period\}}\]", text, re.M))
    delays = {}
    for direction, ref, bound, var, ports in re.findall(
            r"^set_(input|output)_delay -clock \$(\w+) -(min|max) \$(\w+) \[get_ports \{?([\w ]+)\}?\]\s*$",
            text, re.M):
        for port in ports.split():
            if var in factors:
                delays.setdefault((port, direction, ref), {})[bound] = period * float(factors[var])
    if (not all((clock, uncertainty, transition)) or len(delays) != 4
            or any(len(pair) != 2 for pair in delays.values())):
        return {"note": "Custom SDC syntax. Review the original constraint file."}
    stages = {}
    for stage in ("03_floorplan","04_pdn","05_placement","06_cts","07_routing","07_antenna","08_rcx","09_sta"):
        names = ["09_sta_"+c for c in CORNERS] if stage == "09_sta" else [stage]
        logs = [read(path/"logs/raw"/(name+".log")) for name in names]
        if all("STAGE_INFO read_sdc:" in log or "STAGE_INFO sdc " in log for log in logs):
            inverted = [re.search(r"SDC_INFO: (\w+) <- inverted (\w+) on net (\S+)", log) for log in logs]
            stages[stage] = (inverted[0][1] if all(x and x[2] == clock and x[1] == inverted[0][1]
                                                  for x in inverted) else None)
    exceptions = re.findall(r"^set_false_path\s+(.+)$", text, re.M)
    return dict(file=source.name, sha256=expected, clock=clock, period=period,
                uncertainty=float(uncertainty), transition=float(transition), stages=stages,
                exceptions=exceptions, delays=[dict(port=p,direction=d,ref=ref,**pair)
                                               for (p,d,ref),pair in delays.items()])


def constraint_lines(info, steps, detailed=False):
    if not info:
        return []
    if "note" in info:
        return [info["note"]] if detailed else []
    if not all(s in info["stages"] for s in steps):
        return []
    clock = info["clock"]
    refs = {info["stages"][s] for s in steps}
    inv = next(iter(refs)) if len(refs) == 1 else None
    lines = [f"SDC  {info['file']}   |   {clock}  {info['period']:g} ns"
             + (f"   |   {inv}  inverted" if inv else "   |   inverted clock unconfirmed"),
             f"Clock uncertainty  {info['uncertainty']:g} ns    Clock transition  {info['transition']:g} ns"]
    if detailed:
        lines.extend(["", "Port        Direction   Reference       Min (ns)    Max (ns)"])
        for row in info["delays"]:
            ref = {"clk_name":clock, "sclk_n_clock":inv}.get(row["ref"]) or "unconfirmed"
            lines.append(f"{row['port']:<12}{row['direction']:<12}{ref:<12}{row['min']:>12g}{row['max']:>12g}")
        lines.extend(["", "Min and max are separate hold and setup constraints, in that order.",
                      "False paths in SDC  " + (", ".join(info["exceptions"]) or "None")])
    return lines


def consolidate_logs(path, manifest, constraints=None):
    raw = path / "logs/raw"
    records = manifest.get("stages", {})
    for group, (prefixes, tool) in GROUPS.items():
        output = []
        if group[:2] in ("03","04","05","06"):
            output = constraint_lines(constraints, prefixes, detailed=group=="06_timing")
            if output:
                output.append("")
        for stage in prefixes:
            files = sorted(p for p in raw.glob(stage + "*") if p.suffix in (".log", ".console"))
            record = records.get("10_postlayout_sim" if stage == "10_postlayout" else stage, {})
            if not files and not record:
                continue
            context = record.get("command") or "UNAVAILABLE"
            details = {
                "run": path.name, "stage": stage, "tool": tool,
                "start": record.get("started_utc"), "end": record.get("ended_utc"),
                "exit_code": record.get("exit_code"), "seconds": record.get("seconds"),
                "status": status(record.get("status")), "command": context,
            }
            output.extend(["=== " + stage + " ===", json.dumps(details)])
            payloads = {}
            data_by_file = {file: read(file).rstrip() for file in files}
            for file, data in data_by_file.items():
                if file.name == "09_sta.log":
                    for detail, payload in data_by_file.items():
                        if detail != file and detail.stem in ("09_sta_min", "09_sta_typ", "09_sta_max") and payload:
                            data = data.replace(payload, f"[Corner output below: raw/{detail.name}]")
                if data in payloads:
                    output.append(f"--- raw/{file.name}: duplicates raw/{payloads[data]} ---")
                else:
                    payloads[data] = file.name
                    output.extend([f"--- raw/{file.name} ---", data])
            output.append("")
        write(path / f"logs/{group}.log", "\n".join(output) + "\n" if output else "NOT_RUN\n")
    flow = path / "logs/00_flow.log"
    if not flow.exists():
        write(flow, f"Run {path.name}\nHistorical run metadata unavailable. See manifest.json.\n")


def metrics(path):
    manifest = load(path / "manifest.json")
    if manifest.get("run_id") != path.name:
        raise ValueError(f"Manifest identity mismatch for {path.name}")
    e = Evidence(path, manifest)
    electrical(e)
    timing(e)
    physical(e)
    signoff(e)
    e.num("placement.max_displacement",e.log("05_placement"),rf"max displacement\s+({NUM})\s+um?\b","um")
    e.num("extraction.nets",e.log("08_rcx"),r"Extract (\d+) nets","nets",int)
    for k,stage,pattern in [
        ("pdn.grid","04_pdn",r"Inserting grid:\s*(\S+)"),
        ("assembly.top_cell","11_gds",r"^top cell\s*:\s*(\S+)"),
        ("timing.sdc","09_sta_max",r"STAGE_INFO sdc\s*:\s*(.+)$")]:
        f = e.log(stage)
        m = match(pattern,read(f))
        if m:
            e.put(k,Path(m[1].strip()).name,f)
    power = path/"pnr/04_pdn/morph_top_pdn.def"
    nets = re.findall(r"^\s*-\s+(\S+).*?\+ USE (?:POWER|GROUND)\b",read(power),re.M)
    if nets:
        e.put("pdn.supply_nets",", ".join(sorted(set(nets))),power)
    assembly = e.log("11_gds")
    if "PASS: pad frame structure matches" in read(assembly):
        e.put("physical_verification.padframe","PASS",assembly)
    for key,label in (("used_pads","used signal pads"),("unused_pads","unused signal pads"),("power_pads","power pads")):
        e.num("physical_verification."+key,assembly,rf"^{label}\s*:\s*(\d+)","pads",int)
    fields = ("run_id", "started_utc", "ended_utc", "git_sha", "dirty", "tag", "tools",
              "design", "comparison", "stages", "status", "plan")
    result = {key: manifest.get(key) for key in fields}
    result["status"] = status(result["status"])
    result["schema_version"] = 1
    result["constraints"] = constraint_summary(path, manifest)
    result["metrics"] = e.values
    result["raw_reports"] = [p.relative_to(path).as_posix() for p in e.reports]
    return result, manifest


def inline(value):
    if value is None or value == "":
        return "UNAVAILABLE"
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    return str(value).replace("|", "\\|").replace("\n", " ")


def format_metric(item):
    value = item["value"]
    if value is None:
        return item["status"]
    units = item.get("units") or ""
    measure = inline(value) + (" " + units if units else "")
    return measure if item["status"] == "AVAILABLE" else f"{measure} ({item['status']})"


def display(values, key):
    return format_metric(values.get(key, {"value": None, "status": "UNAVAILABLE"}))


def stage_text(result):
    """Render the measured subset. Keep missing-data states in metrics.json."""
    values = result["metrics"]
    stages = result.get("stages") or {}
    def get(k):
        return values.get(k, {}).get("value")
    def state(k):
        return values.get(k, {}).get("status", "NOT_RUN")
    pages = {}
    def page(num, title, *steps):
        nonlocal lines
        key = list(REPORTS)[num-1]
        lines = [f"MORPH  /  {num:02d}  {title}    |    {result['run_id']}", ""]
        pages[key] = lines
        for step in steps:
            row = stages.get(step)
            if row:
                lines.append(f"{step:<28} {row['status']:<12} {row.get('seconds','-')} s")
        lines.append("")
        if num in (3, 4, 5):
            summary = constraint_lines(result.get("constraints"), steps)
            if summary:
                lines.extend(summary + [""])
    def field(label, k, unit=None):
        item = values.get(k,{})
        x = get(k)
        if x is None:
            if state(k) == "FAIL":
                lines.append(f"{label:<34} FAIL")
            return
        suffix = item.get("units") if unit is None else unit
        if suffix == "ratio":
            x,suffix = round(x*100,4),"%"
        if isinstance(x,float) and x.is_integer():
            x = int(x)
        shown = f"{x:,}" if isinstance(x,(int,float)) else str(x)
        lines.append(f"{label:<34} {shown} {suffix or ''}".rstrip())
    def group(title):
        lines.extend(["",title, "-"*len(title)])
    lines = []
    page(1,"Functional verification","00_rtl_sim","02_gate_sim","10_postlayout_sim")
    lines.append(f"{'Test':<27}{'Result':<14}{'Vectors':>8}{'Max MISO delay':>20}")
    for label,stem in [("RTL","00_rtl_sim"),("Gate level","02_gate_sim"),("Post-layout","10_postlayout_sim"),
                       ("Post-layout / min","10_postlayout_sdf_min"),("Post-layout / max","10_postlayout_sdf_max")]:
        key = "sim."+stem
        if get(key) is None and state(key) not in ("FAIL","PASS"):
            continue
        delay = get("sdf."+stem.split("_")[-1]+".observed_clock_to_out")
        lines.append(f"{label:<27}{state(key):<14}{str(get(key+'.vectors') or '-'):>8}{(str(delay)+' ps' if delay is not None else '-'):>20}")
    if any(state(f"sdf.{c}.annotation")=="INCOMPLETE" for c in ("min","max")):
        lines.extend(["","SDF coverage is partial. Icarus did not model INTERCONNECT delays."])
    for key in ("functional","fsm_states","fsm_transitions","line","toggle"):
        field(key.replace("_"," ").capitalize()+" coverage","coverage."+key)
    page(2,"Synthesis","01_synthesis")
    for key,label in [("yosys_version","Tool"),("cell_count","Total mapped cells"),("sequential_cell_count","Sequential"),
                      ("combinational_cell_count","Combinational"),("cell_area","Mapped area"),("warning_count","Warnings")]:
        field(label,"synthesis."+key)
    cells = get("synthesis.cell_distribution")
    if cells:
        group("Mapped cell counts")
        items = [f"{k:<12}{v:>5}" for k,v in sorted(cells.items())]
        for i in range(0,len(items),3):
            lines.append("      ".join(items[i:i+3]))
    page(3,"Floorplan and PDN","03_floorplan","04_pdn")
    for kind in ("die","core"):
        dims = get("floorplan."+kind+"_dimensions")
        if dims:
            lines.append(f"{kind.capitalize()+' dimensions':<34} {dims[0]:g} x {dims[1]:g} um")
        field(kind.capitalize()+" area","floorplan."+kind+"_area")
    field("Placement rows","floorplan.placement_rows")
    field("Inserted grid","pdn.grid")
    page(4,"Placement and clock tree","05_placement","06_cts")
    field("Target density","placement.target_density")
    field("Placed utilization","placement.utilization")
    field("Total cell displacement","placement.cell_displacement")
    field("Maximum displacement","placement.max_displacement")
    field("Clock sinks","cts.clock_sinks")
    field("Clock buffers inserted","cts.clock_buffers")
    field("Clock skew","cts.clock_skew")
    field("Insertion delay","cts.insertion_delay")
    page(5,"Routing and parasitic extraction","07_routing","08_rcx")
    field("Global route nets","routing.routed_nets")
    field("Total wire length","routing.wirelength")
    field("Vias","routing.via_count")
    field("Detailed routing violations","routing.drt_violations")
    field("Extracted nets","extraction.nets")
    field("Parasitics file","extraction.spef")
    page(6,"Static timing analysis","09_sta")
    field("Target frequency","timing.target_frequency")
    summary = constraint_lines(result.get("constraints"), ["09_sta"], detailed=True)
    if len(summary) < 2:
        field("Clock period","timing.clock_period")
        field("Constraints","timing.sdc")
    lines.extend(summary)
    group("Signed slack and total negative slack (ns)")
    lines.append("Corner       Setup slack      Setup TNS     Hold slack       Hold TNS")
    paths = []
    for c in CORNERS:
        nums = [get(f"timing.{t}_{m}.{c}") for t in ("setup","hold") for m in ("worst_slack","tns")]
        if any(x is not None for x in nums):
            lines.append(f"{c:<9}"+"".join(f"{x:15.2f}" if x is not None else f"{'-':>15}" for x in nums))
        for t in ("setup","hold"):
            v = get(f"timing.{t}_path.{c}")
            if v and v.get("startpoint") and v.get("endpoint"):
                paths.append(f"{c:<5} {t:<6} {v['slack_ns']:>7.2f} ns   {v['startpoint'].split(' (')[0]} -> {v['endpoint'].split(' (')[0]}")
    if paths:
        group("Lowest slack path for each corner and check")
        lines.extend(paths)
    page(7,"Power delivery","04_pdn")
    field("Grid","pdn.grid")
    field("Power and ground nets","pdn.supply_nets")
    for k in ("internal","switching","leakage","total"):
        field(k.capitalize()+" power","power."+k)
    if get("power.total") is None:
        lines.extend(["","Power consumption and voltage drop were not analyzed in this run."])
    page(8,"Physical verification","12_drc","13_lvs")
    field("KLayout DRC violations","drc.signoff_violations")
    if state("lvs.top_level_comparison") in ("PASS","FAIL","INCOMPLETE"):
        lines.append(f"{'Full-chip LVS':<34} {state('lvs.top_level_comparison')}")
    field("LVS mismatches","lvs.mismatches")
    field("Padframe structure","physical_verification.padframe")
    field("Used signal pads","physical_verification.used_pads")
    field("Unused signal pads","physical_verification.unused_pads")
    field("Power pads","physical_verification.power_pads")
    page(9,"Tapeout readiness","11_gds","15_submit","18_tapeout_audit")
    lines += [f"Flow result                       {result['status']}",
              f"Release readiness                 {state('release.readiness')}"]
    field("Runtime","release.runtime")
    field("Chip top cell","assembly.top_cell")
    field("Assembled layout","release.assembled_gds")
    field("Chip netlist","release.final_cdl")
    field("Release layout","release.final_gds")
    group("Scope of verification")
    for t in ("recovery","removal"):
        missing = [c for c in CORNERS if state(f"timing.{t}_path.{c}")=="NO_PATHS"]
        if missing:
            lines.append(f"{t.capitalize()} had no reported paths at {', '.join(missing)}. Closure is unverified.")
        for c in CORNERS:
            if state(f"timing.{t}_path.{c}")=="FAIL":
                lines.append(f"FAIL  {t} at {c}")
    for key in ("antenna.generic_net_violations","antenna.generic_pin_violations"):
        if get(key):
            field(key.replace("_"," "),key)
    if state("antenna.foundry")=="PENDING":
        lines.append("Foundry antenna signoff is pending. The generic routing check cannot certify it.")
    if not stages.get("18_tapeout_audit"):
        lines.append("Release audit was not run for this implementation.")
    if result["status"]!="PASS":
        lines.append("This run is incomplete or failed. Do not treat it as a verified release.")
    for k,items in pages.items():
        yield k,"\n".join(items).rstrip()+"\n"


def render_run(path, result):
    output = path / "reports"
    write(output / "metrics.json", json.dumps(result, indent=2, sort_keys=True) + "\n")
    values = result["metrics"]
    titles = {
        "01_verification": "Verification", "02_synthesis": "Synthesis", "03_floorplan_pdn": "Floorplan and PDN",
        "04_placement_cts": "Placement and CTS", "05_routing_extraction": "Routing and extraction",
        "06_timing": "Timing", "07_power": "Power", "08_physical_verification": "Physical verification",
        "09_tapeout_readiness": "Tapeout readiness",
    }
    sections = []
    for filename, content in stage_text(result):
        sections.append(content)
        write(output / f"{filename}.txt", content)

    design = result.get("design") or {}
    lines = [f"# QoR for {path.name}", "",
             f"Design **{inline(design.get('top'))}** · Technology **{inline(design.get('technology'))}** · Silicon **{inline(design.get('silicon'))}**",
             "", f"Started {inline(result['started_utc'])} · Ended {inline(result['ended_utc'])}",
             "", f"Git SHA {inline(result['git_sha'])} · Working tree dirty {inline(result['dirty'])}",
             "", f"Engineering change {inline(result['tag'])}", "",
             f"Flow status **{result['status']}** · Runtime **{display(values, 'release.runtime')}** · "
             f"Release readiness **{display(values, 'release.readiness')}**", ""]
    if path.name == LEGACY:
        lines.extend(["This collection combines unversioned historical evidence. Execution timestamps, Git provenance, "
                      "and stage success are unavailable for the collection as a whole.", ""])
    lines.extend(["## Tool versions", ""])
    tools = dict(result.get("tools") or {})
    if "yosys" not in tools and "synthesis.yosys_version" in values:
        tools["Yosys (archived synthesis log)"] = values["synthesis.yosys_version"]["value"]
    lines.extend([f"- {key} · {inline(value)}" for key, value in tools.items()] or ["UNAVAILABLE"])
    lines.extend(["", "## Stage status", "", "| Stage | Status | Exit code | Runtime (s) |",
                  "|---|---|---:|---:|"])
    stages = result.get("stages") or {}
    ordered = {}
    ordered.update(dict.fromkeys(stages))
    for stage in ordered:
        row = stages.get(stage, {})
        missing = "UNAVAILABLE" if path.name == LEGACY else "NOT_RUN"
        lines.append(f"| {stage} | {status(row.get('status') or missing)} | "
                     f"{inline(row.get('exit_code'))} | {inline(row.get('seconds'))} |")
    lines.extend(["", "## Implementation and verification", "", "| Metric | Value |", "|---|---|"])
    fields = list(HISTORY.values()) + [
        "timing.clock_period", "timing.target_frequency", "coverage.functional",
        "sim.00_rtl_sim", "sim.02_gate_sim", "sdf.min.observed_clock_to_out",
        "sdf.max.observed_clock_to_out", "sdf.min.annotation", "sdf.max.annotation", "lvs.top_level_comparison",
        "antenna.foundry",
    ]
    fields = [key for key in fields if display(values,key) not in ("UNAVAILABLE","NOT_RUN") and not key.startswith("antenna.")]
    for key in fields:
        lines.append(f"| {key.replace('_', ' ')} | {display(values, key)} |")
    lines.extend(["", "## Supporting reports", ""])
    lines.extend(f"- [{titles[name]}]({name}.txt)" for name in REPORTS)
    lines.append("- [Machine-readable metrics](metrics.json)")
    summary = [f"MORPH   Quality of results   {path.name}", "",
               f"Flow  {result['status']}    Release  {display(values, 'release.readiness')}",
               f"Started  {inline(result['started_utc'])}    Ended  {inline(result['ended_utc'])}",
               "", "Timing in ns", "Corner     Setup slack     Setup TNS    Hold slack      Hold TNS"]
    for corner in CORNERS:
        row = [values.get(f"timing.{kind}_{metric}.{corner}", {}).get("value")
               for kind in ("setup","hold") for metric in ("worst_slack","tns")]
        summary.append(f"{corner:<8}" + "".join(f"{v:14.2f}" if v is not None else f"{'N/A':>14}" for v in row))
    summary += ["", "Stage results"] + [f"{k:<36} {v.get('status', 'UNAVAILABLE')}" for k,v in stages.items()]
    summary += ["", "Implementation and verification"]
    for key in fields:
        summary.append(f"{key.replace('_',' '):<40} {display(values,key)}")
    summary.append("See 09_tapeout_readiness.txt for unresolved checks.")
    summary_text = "\n".join(summary) + "\n"
    write(output / "00_QOR.txt", summary_text)
    write(output / "ALL_REPORTS.txt", "\n".join([summary_text, *sections]))
    write(output / "00_QOR.md", "\n".join(lines) + "\n")


def summary_link(name):
    if (ROOT/"runs"/name/"reports/00_QOR.md").is_file():
        return f"../runs/{name}/reports/00_QOR.md"
    if name == LEGACY:
        return f"../archive/legacy_runs/{name}/reports/00_QOR.md"
    return f"history/{name}/00_QOR.md"


def snapshot(path):
    """Keep only the historical metrics and a standalone summary."""
    source = path / "reports"
    summary = load(source / "metrics.json")
    if summary["run_id"] != path.name:
        raise ValueError("History identity mismatch")
    dest = ROOT/"reports/history"/path.name
    if dest.resolve() != dest or source.resolve() != source:
        raise ValueError("Unsafe history path")
    dashboard = (source/"00_QOR.md").read_text(encoding="utf-8")
    write(dest/"00_QOR.md", dashboard.split("## Supporting reports")[0].rstrip() +
          "\n\n[Retained metrics](metrics.json)\n")
    write(dest/"metrics.json", (source/"metrics.json").read_text(encoding="utf-8"))
    if load(dest/"metrics.json") != summary:
        raise ValueError("Unable to verify history snapshot")


def publish(path, manifest, prune=False):
    """Publish only a complete implementation, under the history lock."""
    runs = ROOT/"runs"
    if path.resolve() != path or path.parent != runs or runs.resolve() != runs:
        raise ValueError("Unsafe run path")
    stages = manifest.get("stages", {})
    required = ("00_rtl_sim 01_synthesis 02_gate_sim 03_floorplan 04_pdn 05_placement "
                "06_cts 07_routing 07_antenna 08_rcx 09_sta 10_postlayout_sim 11_gds "
                "12_drc 13_lvs 16_pictures").split()
    if (manifest.get("managed") != 1 or manifest.get("status") != "PASS"
            or manifest.get("run_id") != path.name
            or not all(stages.get(s,{}).get("status") == "PASS" for s in required)):
        return False
    latest = runs/"latest"
    previous = latest.read_text().strip() if latest.is_file() else ""
    if previous and previous != path.name:
        active = load(select(previous)/"manifest.json")
        if active.get("status") == "PASS" and (active.get("ended_utc") or "") > manifest["ended_utc"]:
            return False
    destination = ROOT/"reports"
    if destination.resolve() != destination:
        raise ValueError("Unsafe reports directory")
    bundle = {}
    for key in REPORTS:
        file = path/"reports"/(key+".txt")
        content = file.read_text(encoding="utf-8")
        if path.name not in content.splitlines()[0]:
            raise ValueError("Wrong run in " + file.name)
        bundle[file.name] = content
    for name, content in bundle.items():
        write(destination/name,content)
    if any((destination/k).read_text(encoding="utf-8") != v for k,v in bundle.items()):
        raise ValueError("Published report mismatch")
    write(latest,path.name+"\n")
    if prune:
        for older in runs.iterdir():
            if (older == path or not re.fullmatch(r"\d{8}_\d{6}_(?:[0-9a-f]{7,40}|unknown)(?:_[a-f0-9]+)?",older.name)
                    or older.resolve()!=older or not (older/"manifest.json").is_file()
                    or (older/".lock").exists()):
                continue
            old = load(older/"manifest.json")
            if (old.get("managed") != 1 or old.get("run_id") != older.name
                    or old.get("status") not in ("PASS","FAIL") or not old.get("ended_utc")
                    or old["ended_utc"] > manifest["ended_utc"]):
                continue
            snapshot(older)
            if older.resolve()==older and not (older/".lock").exists() and latest.read_text().strip()==path.name:
                shutil.rmtree(older)
    return True


def history(index, output):
    fields = ["run_id", "timestamp", "git_sha", "engineering_change", *HISTORY, "overall_status"]
    stream = io.StringIO()
    csv_writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    csv_writer.writeheader()
    changes = ["# Engineering changes", "", "| Run | Timestamp (UTC) | Git SHA | Engineering change | Overall status |",
               "|---|---|---|---|---|"]
    for entry in index:
        name = entry["run_id"]
        row = {"run_id": name, "timestamp": entry.get("started_utc"), "git_sha": entry.get("git_sha"),
               "engineering_change": entry.get("tag"), "overall_status": entry.get("status")}
        for field, metric in HISTORY.items():
            item = entry["metrics"].get(metric)
            row[field] = item["value"] if item and item["status"] in ("AVAILABLE", "PASS", "FAIL") else None
        csv_writer.writerow(row)
        link = summary_link(name)
        changes.append(f"| [{name}]({link}) | {inline(row['timestamp'] or 'Undated import')} | "
                       f"{inline(row['git_sha'] or 'Unversioned')} | {inline(row['engineering_change'])} | {row['overall_status']} |")
    write(output / "qor_history.csv", stream.getvalue())
    write(output / "change_history.md", "\n".join(changes) + "\n")
    baseline = next((entry for entry in index if entry["run_id"] == LEGACY), None)
    if baseline:
        lines = ["# Historical baseline", "",
                 f"[Legacy QoR dashboard]({summary_link(LEGACY)}) · "
                 f"[Machine-readable evidence]({summary_link(LEGACY).replace('00_QOR.md','metrics.json')})", "",
                 "The imported collection has mixed execution provenance and incomplete signoff evidence.", "",
                 "| Metric | Historical value |", "|---|---|"]
        for label, key in HISTORY.items():
            if display(baseline["metrics"],key) == "UNAVAILABLE" or key.startswith("antenna."):
                continue
            lines.append(f"| {label.replace('_', ' ')} | {display(baseline['metrics'], key)} |")
        write(output / "baseline.md", "\n".join(lines) + "\n")


def comparison(base, target, output):
    if base is None:
        write(output, "# QoR comparison\n\nSelect a baseline and target with make compare.\n")
        return
    base_name, target_name = base["run_id"], target["run_id"]
    lines = ["# QoR comparison", "",
             f"[Baseline {base_name}]({summary_link(base_name)}) · "
             f"[Current {target_name}]({summary_link(target_name)})", "",
             "| Compatibility criterion | Result |", "|---|---|"]
    checks = ("constraints", "clock_period_ns", "pdk", "corners", "library_units", "power_assumptions", "plan")
    contexts = [{**(x.get("comparison") or {}), **(x.get("design") or {}), "plan": x.get("plan")} for x in (base, target)]
    verdicts = {}
    for key in checks:
        left, right = (c.get(key) for c in contexts)
        unknown = (None, "", "unavailable", "unknown", "UNAVAILABLE")
        if key == "clock_period_ns" and left not in unknown and right not in unknown:
            left,right = float(left),float(right)
        verdict = "UNAVAILABLE" if left in unknown or right in unknown else "Match" if left == right else "Changed"
        verdicts[key] = verdict
        if verdict != "UNAVAILABLE":
            lines.append(f"| {key.replace('_', ' ')} | {verdict} |")
    if "UNAVAILABLE" in verdicts.values():
        lines.extend(["", "Missing baseline conditions prevent a controlled comparison. Only recorded values are shown."])
    lines.extend(["", "| Metric | Baseline | Current | Absolute delta | Delta % | Result |",
                  "|---|---:|---:|---:|---:|---|"])
    for label, key in HISTORY.items():
        previous, current = (run["metrics"].get(key, {"value": None, "status": "UNAVAILABLE"})
                             for run in (base, target))
        before, after = previous["value"], current["value"]
        if before is None or after is None or key.startswith("antenna."):
            continue
        applicable = {"pdk"}
        if label.startswith(("setup_", "hold_")) or label in ("clock_skew", "wirelength", "via_count", "total_power"):
            applicable.update(("constraints", "clock_period_ns", "corners", "library_units"))
        if label == "runtime":
            if base_name != target_name and base.get("plan") != target.get("plan"):
                applicable.add("plan")
        if label == "cell_area":
            applicable.add("library_units")
        if label == "total_power":
            applicable.add("power_assumptions")
        delta = percentage = "—"
        outcome = "Non-comparable"
        if (isinstance(before, (int, float)) and isinstance(after, (int, float))
                and previous["status"] in ("AVAILABLE", "PASS", "FAIL")
                and current["status"] in ("AVAILABLE", "PASS", "FAIL")
                and previous.get("units") == current.get("units")
                and (base_name == target_name or all(verdicts[item] == "Match" for item in applicable))):
            change = after - before
            delta = f"{change:+.8g}" if change else "0"
            if before != 0:
                percentage = f"{100 * change / abs(before):+.4g}%"
            if not change:
                outcome = "Unchanged"
            elif label in HIGHER or label in LOWER:
                improved = change > 0 if label in HIGHER else change < 0
                outcome = "Improvement" if improved else "Regression"
            else:
                outcome = "Changed"
        lines.append(f"| {label.replace('_', ' ')} | {format_metric(previous)} | {format_metric(current)} | "
                     f"{delta} | {percentage} | {outcome} |")
    lines.extend(["", "Deltas are current minus baseline. Percentage deltas use the absolute baseline and are omitted at zero.",
                  "Area, utilization, instance counts, wirelength, and via counts are shown without a directional verdict."])
    write(output, "\n".join(lines) + "\n")


@contextmanager
def history_lock():
    """Serialize history regeneration across concurrent report jobs."""
    lock = ROOT / "runs/.qor_history.lockdir"
    deadline = time.monotonic() + 30
    while True:
        try:
            lock.mkdir()
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise ValueError(f"QoR history lock held at {lock.relative_to(ROOT)}")
            time.sleep(0.1)
    try:
        yield
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id")
    parser.add_argument("--base", help="Baseline run ID for comparison")
    parser.add_argument("--promote", action="store_true", help="Retain this successful full run")
    args = parser.parse_args()
    try:
        target_path = select(args.run_id)
        if args.base and not re.fullmatch(r"[a-zA-Z0-9_-]+",args.base):
            raise ValueError("Invalid baseline")
        base_path = select(args.base) if args.base and (ROOT/"runs"/args.base).exists() else None
        target, manifest = metrics(target_path)
        consolidate_logs(target_path, manifest, target["constraints"])
        render_run(target_path, target)
        base = None
        if base_path == target_path:
            base = target
        elif base_path:
            base, _ = metrics(base_path)
            render_run(base_path, base)
        elif args.base:
            base = load((ROOT/"reports"/summary_link(args.base)).with_name("metrics.json"))
            if base["run_id"] != args.base:
                raise ValueError("Baseline identity mismatch")
        with history_lock():
            current = ROOT/"runs/latest"
            if args.promote or (current.is_file() and current.read_text().strip()==target_path.name):
                publish(target_path,manifest,prune=args.promote)
            index = [load(p) for p in (ROOT / "runs").glob("*/reports/metrics.json")
                     if not p.parents[1].is_symlink()]
            legacy = ROOT/"archive/legacy_runs"/LEGACY/"reports/metrics.json"
            if legacy.exists() and not any(x["run_id"]==LEGACY for x in index):
                index.append(load(legacy))
            active = {row["run_id"] for row in index}
            for item in (ROOT / "reports/history").glob("*/metrics.json"):
                if item.parent.name not in active:
                    index.append(load(item))
            index.sort(key=lambda row: (row["started_utc"] or "", row["run_id"]))
            history(index, ROOT / "reports")
            compare_path = ROOT / "reports/comparison.md"
            if not base and args.promote:
                base = next((x for x in reversed(index) if x["status"]=="PASS" and x["run_id"]!=target_path.name),None)
                if not base:
                    base = next((x for x in index if x["run_id"]==LEGACY),None)
            if base or not compare_path.exists() or args.promote:
                comparison(base, target, compare_path)
        print(f"QoR {target_path.name}: {target_path.relative_to(ROOT).as_posix()}/reports/00_QOR.md")
    except (OSError, ValueError) as error:
        parser.exit(1, f"QoR error: {error}\n")


if __name__ == "__main__":
    main()
