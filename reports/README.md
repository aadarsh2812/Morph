# Quality of results

Open the nine numbered text reports in this directory for the latest successful full implementation. Each file identifies the run on its first line. Source paths inside the reports are relative to that run directory.

- [01_verification.txt](01_verification.txt)
- [02_synthesis.txt](02_synthesis.txt)
- [03_floorplan_pdn.txt](03_floorplan_pdn.txt)
- [04_placement_cts.txt](04_placement_cts.txt)
- [05_routing_extraction.txt](05_routing_extraction.txt)
- [06_timing.txt](06_timing.txt)
- [07_power.txt](07_power.txt)
- [08_physical_verification.txt](08_physical_verification.txt)
- [09_tapeout_readiness.txt](09_tapeout_readiness.txt)

A failed or partial attempt stays available for diagnosis until a successful full run replaces it. Older runs retain their metrics and summary under history/. The protected baseline lives under archive/legacy_runs/legacy_unversioned/ at the project root.

New runs write plain text directly. Open runs/<run_id>/reports/00_QOR.txt for the summary or ALL_REPORTS.txt for the complete set. Individual stage files are numbered 01 through 09. Native timing, routing and antenna reports use .txt under reports/raw/. Existing .rpt evidence remains readable for older runs.

Use make qor to regenerate summaries from saved evidence. Use make verify-reports to check the results and write VERIFY.txt. Both accept RUN=<run_id> and default to the latest run. Verification does not rerun EDA tools.

Each run provides a Markdown dashboard, nine engineering reports, machine-readable metrics, and raw evidence under its own reports directory. Consolidated logs point to the preserved raw logs.

- Run make qor with RUN set to the run ID to regenerate the dashboard and update history.
- Run make compare with BASE and TARGET set to the two run IDs to select a comparison.
- Set TAG on make run to record the engineering change in the manifest and history.
- [Historical baseline](baseline.md)
- [QoR history CSV](qor_history.csv)
- [Selected comparison](comparison.md)
- [Engineering changes](change_history.md)

The metrics JSON records units, provenance, checks, and corner when applicable. An empty numeric field in the history CSV indicates unavailable or incomplete evidence. Signed worst slack and WNS are separate columns. Foundry antenna remains pending when the run has only a generic OpenROAD check. Power stays unavailable until a validated analysis exists.
