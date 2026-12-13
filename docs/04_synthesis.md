# Synthesis record

This page describes the historical synthesis result and current stage organization. The result below comes from the preserved project notes; synthesis was not rerun during migration validation.

## Historical mapped result

The documented Yosys 0.33 result for `morph_top` is 1,325 cells, including 110 `DFCL11` asynchronous-clear flip-flops, with 3,140.35 Liberty area units. The notes report no inferred memories, no `DFFL11`, and no `VDDCON`/`VSSCON` tie cells. These values should be re-extracted from a selected run before serving as a regression baseline.

The 13-bit and 32-bit `morph_rca` instances are combinational ripple-carry adders. The Yosys script does not require a memory pass because the RTL has no Verilog arrays.

## Technology library handling

The CP8D Liberty uses padded quoted sequential-pin expressions that require cleanup for the documented Yosys flow. The synthesis stage contains `scripts/02_synthesis/make_patched_lib.sh` and `scripts/02_synthesis/make_abc_lib.py`. The first produces a working patched library; the second creates an ABC-specific view that excludes the documented multi-output cells. The patched full view and ABC subset serve different purposes and must not be interchanged.

Historical gate simulation notes report a wrong negative-result bit when ABC mapped a multi-output cell. Excluding the affected cells from ABC mapping corrected that reported failure. Current evidence for the preserved artifacts is summarized in [verification](03_verification.md); it is not a fresh synthesis result.

## Running and outputs

The synthesis stage is exposed as `make syn`; use `make help` and `make status` for the current flow interface and run state. Generated netlists, intermediate libraries and logs belong to the selected run under `runs/<run_id>/`. Do not rely on the submitted release netlist as an implicit input to gate simulation. The gate-simulation stage must consume a synthesis netlist that belongs to the selected run.

The implementation target is not changed by this documentation: RTL functionality, arithmetic widths, optimization settings and mapping strategy remain as submitted.
