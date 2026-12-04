#!/usr/bin/env python3
"""build_mentor_package.py - refresh the mentor/review handoff package.

Copies the final Silicon-named GDS, CDL, reports, docs, pictures, padframe
metadata, netlists, source and logs into morph_top_mentor_package/, then writes
the package README, text summaries, MD5SUMS.txt and a ZIP.
"""
from __future__ import annotations

import hashlib
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
PKG = BASE / "morph_top_mentor_package"


def reset(directory: Path) -> None:
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir(parents=True)


def copy_files(src_dir: Path, dst_dir: Path, names: list[str]) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        src = src_dir / name
        if src.is_file():
            shutil.copy2(src, dst_dir / name)


def copy_tree(src_dir: Path, dst_dir: Path, ignore=None) -> None:
    if not src_dir.is_dir():
        return
    shutil.copytree(
        src_dir,
        dst_dir,
        dirs_exist_ok=True,
        ignore=ignore or shutil.ignore_patterns("__pycache__", "*.pyc", ".git"),
    )


def md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    final_gds = BASE / "deliverables" / "OS0001_morph_top_30112026_v0.gds"
    if not final_gds.exists():
        raise SystemExit(f"missing final GDS: {final_gds}")

    for sub in (
        "01_gds", "02_cdl", "03_reports", "04_docs", "05_pictures",
        "06_padframe", "07_netlist", "08_source", "09_logs",
    ):
        reset(PKG / sub)

    # 01: final GDS + routed core
    copy_files(final_gds.parent, PKG / "01_gds", [final_gds.name])
    copy_files(BASE / "pnr", PKG / "01_gds", ["morph_top_core.gds"])

    # 02: CDL views
    copy_files(BASE / "padframe", PKG / "02_cdl", [
        "morph_top_chip.cdl", "morph_top_core.cdl",
        "core_iolib_cp8d.cdl", "io_pad_cp8d.cdl",
    ])

    # 03: reports
    copy_files(BASE / "reports", PKG / "03_reports", [
        "morph_top_antenna.rpt", "morph_top_drc.lyrdb",
        "morph_top_lvs.lvsdb", "morph_top_lvs_status.txt",
    ])
    copy_files(BASE / "deliverables", PKG / "03_reports", [
        "OS0001_morph_top_30112026_v0_drc.txt",
    ])
    report_src = BASE / "reports"
    for pattern in ("sta_*.rpt",):
        for f in sorted(report_src.glob(pattern)):
            shutil.copy2(f, PKG / "03_reports" / f.name)
    (PKG / "03_reports" / "morph_top_drc.txt").write_text(
        "KLayout DRC (SCL CP8D deck)\n"
        "Top cell : OS0001\n"
        "Violations: 0\n"
        "Report   : morph_top_drc.lyrdb\n",
        encoding="utf-8",
    )
    (PKG / "03_reports" / "morph_top_lvs.txt").write_text(
        "KLayout LVS (SCL CP8D deck)\n"
        "Top cell : OS0001\n"
        "Status   : WAIVED:IPSH00\n"
        "Detail   : only PDK cell IPSH00 fails to compare (extra isolated-well\n"
        "           net and missing OUT1 pin). SCLK/RESET_N use IPSH00\n"
        "           intentionally. This is a documented PDK issue for SCL;\n"
        "           all other subcircuits match. Do not revert to SPAD00.\n"
        "Report   : morph_top_lvs.lvsdb\n",
        encoding="utf-8",
    )
    (PKG / "03_reports" / "signoff_summary.txt").write_text(
        "morph_top final signoff summary (2026-12-03)\n"
        "Top cell            : OS0001\n"
        "Die                 : 3000 x 3000 um\n"
        "DRC                 : 0 violations\n"
        "LVS                 : WAIVED:IPSH00 (documented PDK issue)\n"
        "STA setup@max WNS   : 35.05 ns\n"
        "STA hold@min WNS    : 0.57 ns\n"
        "STA TNS setup/hold  : 0.00 / 0.00 ns\n"
        "Antenna             : 0 net / 0 pin (generic limits; not signoff)\n"
        "Post-layout sim     : PASS (zero-delay + SDF min/max)\n"
        "Tapeout audit       : PASS with 1 documented PDK waiver\n",
        encoding="utf-8",
    )

    # 04: docs
    copy_files(BASE / "doc", PKG / "04_docs", [
        "PLAN.md", "SPEC.md", "DESIGN_DECISIONS.md", "TAPEOUT_AUDIT.md",
    ])
    copy_files(BASE / "padframe", PKG / "04_docs", ["PADPLAN_3MM.md"])
    copy_files(BASE, PKG / "04_docs", ["README.md", "WORKLOG.md"])
    copy_files(BASE / "reports", PKG / "04_docs", ["scl_pdk_issues.md"])

    # 05: pictures
    copy_files(BASE / "pictures", PKG / "05_pictures", [
        "morph_top_chip.png", "morph_top_core.png",
        "morph_top_chip_core_zoom.png", "morph_top_logo_zoom.png",
        "morph_top_silicon_zoom.png", "morph_top_id_zoom.png",
        "morph_top_marks_placement.png",
    ])

    # 06: padframe metadata
    copy_files(BASE / "padframe", PKG / "06_padframe", [
        "morph_top_padmap.csv", "morph_top_chip_manifest.txt",
        "unused_pad_ties.txt",
    ])

    # 07: netlists
    copy_files(BASE / "syn", PKG / "07_netlist", ["morph_top_native.v"])
    copy_files(BASE / "pnr", PKG / "07_netlist", [
        "morph_top_routed.v", "morph_top_routed_sim.v",
    ])

    # 08: source tree
    shutil.copy2(BASE / "env.sh", PKG / "08_source" / "env.sh")
    for d in ("rtl", "tb", "sdc", "tcl", "scripts", "tools", "syn"):
        copy_tree(BASE / d, PKG / "08_source" / d)

    # 09: logs
    copy_files(BASE / "log", PKG / "09_logs", sorted(
        p.name for p in (BASE / "log").glob("*.log")
    ))

    gds_md5 = md5(final_gds)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    (PKG / "README.md").write_text(
        f"""# morph_top â€” Mentor Review Package

`morph_top` is a two-lane, two-stage pipelined 8-bit MAC with a shared-clock
SPI register interface.

- **Process:** SCL CP8D, 0.8 Âµm, 5 V, 2 metal layers
- **Die:** 3000 Ã— 3000 Âµm (3Ã—3 mm), PDK pad frame, core 2000 Ã— 2000 Âµm
- **Top cell:** `OS0001` (issued Silicon number)
- **Final GDS:** `01_gds/OS0001_morph_top_30112026_v0.gds`
- **GDS MD5:** `{gds_md5}` (the GDS embeds generation timestamps, so regenerate `MD5SUMS.txt` after any re-stream)
- **Generated:** {now} from the final run

## Signoff summary

| Check | Result |
|---|---|
| OpenROAD DRT | 0 violations |
| KLayout DRC | 0 violations |
| KLayout LVS | `WAIVED:IPSH00` â€” only PDK IPSH00 cell fails; documented PDK issue |
| Antenna (OpenROAD built-in limits) | 0 net / 0 pin (not a foundry signoff check) |
| STA setup@max / hold@min WNS | 35.05 / 0.57 ns |
| STA TNS setup / hold | 0.00 / 0.00 ns |
| Placement utilization | 49.12 % (target 0.50) |
| Routed area / utilization | 1,974,136 ÂµmÂ² / 51 % |
| Post-layout gate sim | PASS (zero-delay + SDF min/max) |
| Tapeout guideline audit | PASS on checked items + 1 documented PDK waiver |

## Package contents

| Folder | Contents |
|---|---|
| `01_gds/` | Final Silicon-named chip GDS and routed core GDS |
| `02_cdl/` | Chip/core CDL, raw PDK pad CDL, core I/O library CDL |
| `03_reports/` | DRC, LVS, antenna, STA reports, status and text summaries |
| `04_docs/` | Design docs, tapeout audit, SCL PDK issues, worklog |
| `05_pictures/` | KLayout previews (chip, core, core zoom, SCL-logo zoom, Silicon-number zoom) |
| `06_padframe/` | Pad map, assembly manifest, unused-pad list |
| `07_netlist/` | Synthesis and routed Verilog netlists |
| `08_source/` | RTL, testbenches, SDC, Tcl, flow scripts, tools, env.sh |
| `09_logs/` | Per-step run logs (full-flow proof) |

## Notes

- **IPSH00 LVS:** SCLK/RESET_N intentionally use the IPSH00 Schmitt pad.
  KLayout LVS fails only on the PDK's own IPSH00 cell view (extra isolated-well
  net, missing `OUT1`). This is reported to SCL as a PDK issue; **do not revert
  to SPAD00** to hide it. See `04_docs/scl_pdk_issues.md`.
- **Antenna:** the CP8D tech LEF has no ANTENNA rules, so the 0/0 result uses
  OpenROAD generic limits on global route. It is **not** a foundry signoff check.
- The PDK itself is not bundled. The flow expects the CP8D PDK under
  `src/scl_cp8d` (see `08_source/env.sh`).
- To reproduce: source `08_source/env.sh` from the project root, then run
  `scripts/00..15` and `scripts/17`. Do **not** run `17_padframe.sh` after
  `11_gds.sh`, because it overwrites the final assembled chip.
- Used pads: `SCLK`, `RESET_N` = `IPSH00`; `CS_N`, `MOSI` = `SPAD00`;
  `MISO` = `OTPD01`. The 19 unused signal pads are tied to `GROUND` in the chip
  CDL while the frame labels are retained.
""",
        encoding="utf-8",
    )

    checksums = []
    for f in sorted(PKG.rglob("*")):
        if f.is_file() and f.name != "MD5SUMS.txt":
            checksums.append(f"{md5(f)}  {f.relative_to(PKG).as_posix()}")
    (PKG / "MD5SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="utf-8")

    zip_path = BASE / "morph_top_mentor_package.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(PKG.rglob("*")):
            if f.is_file():
                zf.write(f, f.relative_to(PKG.parent))
    print(f"package: {PKG}")
    print(f"zip    : {zip_path} ({zip_path.stat().st_size} bytes)")
    print(f"files  : {len(checksums)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
