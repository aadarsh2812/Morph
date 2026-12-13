# Known limitations and open evidence

- The latest local full flow passed all 16 planned stages, but this does not establish foundry acceptance or completion of a release audit.
- Recovery and removal reports found no paths at MIN, TYP or MAX. Their closure is unverified.
- Icarus 12.0 ignores SDF `INTERCONNECT` entries. MIN/MAX post-layout simulation has partial wire-delay coverage; SPEF-based OpenSTA provides the static extracted timing results.
- The antenna check uses generic OpenROAD limits at global route because the CP8D LEF has no SCL antenna rules. Foundry antenna signoff remains pending.
- Reproducing implementation depends on authorized access to CP8D technology collateral, compatible tools and the configured container/tool environment. Restricted technology files and generated runs are kept out of Git.
- Best and worst SDC scenarios use different timing assumptions. Comparisons must record the selected scenario.
- The verification suite does not include a complete functional coverage database or comprehensive line/toggle coverage.
- The submitted release and the latest working run are separate. The protected submission snapshot must remain unchanged; a new release requires explicit run selection and release identifier.
