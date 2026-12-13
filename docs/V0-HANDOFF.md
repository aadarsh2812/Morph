# OS0001 V0 handoff evidence

The [release manifest](../deliverables/MANIFEST.txt) identifies the 5 December 2026 archive. The layout is [OS0001_MORPH_05122026_V0.gds](../deliverables/gds/OS0001_MORPH_05122026_V0.gds), top cell OS0001, 3000 × 3000 µm. The die and input-pad figures were rendered from this GDS after checking its SHA-256 against the archived checksum.

## Release identity

The reviewed repository snapshot is [2f96da0](https://github.com/aadarsh2812/Morph/tree/2f96da0164e84fe3da87043aeb1f0fb14423708f). The manifest identifies the archive by timestamp and filename. The original build commit is unrecorded in that manifest. The [supplemental checksum list](V0-SHA256SUMS) identifies the exact repository copies of the GDS, all four archived CDL files, RTL, SDC and selected reports and logs used for this review. Run from the repository root:

```sh
sha256sum -c doc/V0-SHA256SUMS
```

## Physical verification

| Check | Evidence | Scope and disposition |
|---|---|---|
| DRC | [Archived run](../deliverables/logs/12_drc.log) | 0 violations with the local CP8D deck. The historical audit leaves portal deck-version confirmation open. |
| LVS | [Archived run](../deliverables/logs/13_lvs.log), [pad CDL](../deliverables/cdl/io_pad_cp8d.cdl), [compensation script](../scripts/11_chip_assembly/patch_pad_cdl.py) | Full-chip netlists match with the isolated-well diode compensation in the working IPSH00 reference. Retain the foundry response alongside this evidence when available. |
| Antenna | [Global-route report](../deliverables/reports/morph_top_antenna.rpt) | Generic limits yielded zero reported violations. Foundry antenna disposition remains open in the archive. |
| Grid and markings | [V0 audit log](../deliverables/logs/18_tapeout_audit.log) | This log names OS0001_MORPH_TOP_04122026_V0.gds, MD5 196407f75e1699931a01592d38a1704e. The final named GDS has MD5 5f87136da32256dfd25608a3606adb5e. The log’s grid counts apply to the earlier file. Archive a matching audit for the final GDS and record foundry disposition for inherited geometry. |
| Post-layout simulation | [Minimum SDF](../deliverables/logs/10_postlayout_sdf_min.log), [maximum SDF](../deliverables/logs/10_postlayout_sdf_max.log) | Archived simulation evidence covers the testbench vectors and these timing annotations. |

## Reset release

All six archived recovery/removal reports say “No paths found.” Zero reported paths provide no worst slack or demonstrated endpoint coverage. The setup/hold numbers below are independent of that gap.

| Corner | Worst setup slack (ns) | Worst hold slack (ns) | Recovery / removal paths reported |
|---|---:|---:|---|
| Minimum | [47.16](../deliverables/reports/sta_wns_setup_min.rpt) | [0.57](../deliverables/reports/sta_wns_hold_min.rpt) | [0 recovery](../deliverables/reports/sta_recovery_min.rpt) / [0 removal](../deliverables/reports/sta_removal_min.rpt) |
| Typical | [45.61](../deliverables/reports/sta_wns_setup_typ.rpt) | [0.58](../deliverables/reports/sta_wns_hold_typ.rpt) | [0 recovery](../deliverables/reports/sta_recovery_typ.rpt) / [0 removal](../deliverables/reports/sta_removal_typ.rpt) |
| Maximum | [35.05](../deliverables/reports/sta_wns_setup_max.rpt) | [0.27](../deliverables/reports/sta_wns_hold_max.rpt) | [0 recovery](../deliverables/reports/sta_recovery_max.rpt) / [0 removal](../deliverables/reports/sta_removal_max.rpt) |

To close reset release, identify the asynchronous clear endpoints driven by RESET_N and spi_reset_n, check the recovery/removal arcs in the Liberty views used by STA, and trace which edges and constraints reach each endpoint. Archive the timed endpoint counts, worst slack, and any reviewed exclusions at each corner.


## Later local full-flow run

On 2026-12-12, run `20261212_155514_2e25de5` completed all 16 planned local stages. Its generated GDS passed local KLayout DRC with zero database violations and full-chip LVS with matching netlists. OpenSTA used the routed netlist and extracted SPEF and reported setup slack of +35.05 ns at MAX and hold slack of +0.27 ns at MAX. This later working run is separate from the archived V0 GDS reviewed above and does not change its identity or checksums.

Open items for the later run remain: recovery/removal closure is unverified because no paths were reported; antenna was checked only with generic OpenROAD limits on global-route data; and no release audit was run for this implementation. The SDF simulations passed functionally, but Icarus ignored SDF `INTERCONNECT` delays. See the [latest timing summary](../reports/06_timing.txt), [physical verification summary](../reports/08_physical_verification.txt), and [tapeout readiness summary](../reports/09_tapeout_readiness.txt). The summaries are snapshots; raw tool logs and native DRC/LVS databases remain in the local run directory and are not included in this repository update.
