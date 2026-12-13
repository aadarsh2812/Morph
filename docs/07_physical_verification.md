# Physical verification record

## Latest local run

Run `20261212_155514_2e25de5` completed local physical verification.

| Check | Result | Scope |
|---|---|---|
| Detailed routing | PASS | Final router violation count was zero |
| KLayout DRC | PASS | 0 database violations |
| Full-chip KLayout LVS | PASS | Log states “Netlists match” |
| Padframe structure | PASS | 5 used signal pads, 19 unused signal pads tied to ground, 4 power pads |
| Antenna | Generic check reports 0 net and pin violations | Global-route estimate only, not foundry signoff |

The native DRC and LVS databases and tool logs are preserved in the ignored run directory. The consolidated summary is `reports/08_physical_verification.txt`. The run is local evidence and does not establish acceptance by SCL or a foundry portal.

## Warnings and scope

Detailed routing logged `DRT-0225` “pin not visited, fall back to feedthrough mode” warnings. The router recovered and completed with zero final routing violations. KLayout DRC and LVS passed. The warning count describes fallback events, not remaining violations.

The antenna check uses OpenROAD generic limits on global-route data because the local CP8D LEF has no SCL antenna rules. Foundry antenna closure remains pending until SCL supplies or confirms the applicable rule deck and the check is run against final routing.

Recovery and removal analyses reported no paths at all three corners. Their closure remains unverified.

## Checks must remain distinct

- OpenROAD routing DRC is not KLayout signoff DRC.
- A local KLayout result does not confirm that the foundry used the latest deck.
- Generic antenna checks are not foundry antenna signoff.
- LVS status must be interpreted with comparison scope, warnings and waiver state.
- Core-only verification does not establish assembled-chip or padframe connectivity.
