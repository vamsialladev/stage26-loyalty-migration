# Changelog

## 1.0.1, 2026-12-26

- The 46 Java libraries are scanned for known flaws: none found. New: `python -m meridian.stages.s26_scan`, the list in the CycloneDX format, and the saved result.
- The 14 decisions have their final numbers, D-126 to D-139.
- One loyalty case comes from the synthetic export of stage 28 and no longer from a stand-in. The case, its points and every result are the same.

## 1.0.0, 2026-12-26

- First public version of Stage 26: two loyalty services, the release gate, the local app, the saved run, tests, exports and documents, and the Results Explorer.
- The work was done in a private repository. The main steps, with reasons, are in [the decisions](docs/DECISIONS.md). A review by a second AI session corrected
  several sentences that claimed more than the tests show. No figure changed.

To go back to an earlier version of the new service, see [Operations](docs/stages/26/OPERATIONS.md#when-it-breaks).
