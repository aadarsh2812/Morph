# OS0001 tapeout audit record

## Latest implementation status

The later full flow run `20261212_155514_2e25de5` passed all planned local stages, including GDS generation, DRC and LVS. It does not replace or modify the protected `OS0001_MORPH_05122026_V0` submitted snapshot. Release readiness for the later run remains pending: recovery/removal closure is unverified, foundry antenna signoff is pending, and a release audit was not run. Local flow success is not foundry acceptance.

Historical local audit dated 2026-12-05 for the recovered submission `OS0001_MORPH_05122026_V0`. The checks below summarize the prior audit record; they have not been repeated during repository migration. Foundry portal confirmation and the signed submission form remain external to the repository.

## Recorded results

| Check | Historical record | Scope or limitation |
|---|---|---|
| GDS format and extent | Local KLayout read; 0.001 µm database unit; top cell `OS0001`; 3000 × 3000 µm bounding box | Recovered release GDS |
| Layout grid | The archived grid audit identifies an earlier GDS | [The final V0 file still needs an identity-matched grid audit](V0-HANDOFF.md#physical-verification) |
| Padframe | Standard CP8D 3 mm frame; 28 slots (24 signal, 4 power) | Five used signals; 19 unused signal positions grounded in assembled chip data |
| Library naming and edits | No PDK master edits or library-cell renaming reported | Prior audit compared against local backup copies; not repeated here |
| DRC | Local result recorded as zero violations | Latest foundry deck and portal status were unverified |
| LVS | Local result recorded as matching netlists, with no waiver | Read the preserved release comparison/log to confirm scope |
| Release naming | GDS and DRC report names match the recorded OS0001 release identifier | Does not establish portal submission status |
| MD5 | See the archived [V0 release identity and checksum](V0-HANDOFF.md) | Historical rebuilds have separate checksums |
| Silicon number and SCL marks | Audit records the `OS0001` block and SCL logo translated without scaling into the bottom-left clear area | Placement at approximately (60, 150) µm; final payload remains protected |
| Signed submission form | Recorded as not started | Must be confirmed outside this repository |

## Release evidence

The protected evidence is under `releases/OS0001_MORPH_05122026_V0/`. The GDS, CDL, logs, reports and checksums are preserved there. The older mentor package references a separate November release and must not be conflated with this December submission record.

The historical audit describes generated working-copy changes: Liberty expression cleanup for Yosys, an ABC-specific cell subset, a DRC-only routed DEF patch, core CDL power-pin connections, and pad CDL compensation for the IPSH00 LVS model. Those changes were applied to generated copies, not the PDK masters. Refer to the preserved evidence for exact file contents.

## Re-running checks

To audit a newly selected working run, use the Makefile audit target with explicit `RUN=<run_id>` and the matching `RELEASE_ID=<id>`. Review `make help` for the supported interface. Do not point a new generation step at the protected submitted release. A local audit is not foundry acceptance, and a pending foundry-dependent check must remain reported as pending.
