# Open items before final submission

The repository now contains the requested data, models, code, report, diagrams, figures, and KiCad sources. These are the remaining decisions and evidence needed to move from a reproducible repository package to a submission-ready project.

## Project scope and course edition

- [x] Repository-only scope confirmed; no physical redesign requested.
- [ ] Confirm in writing that the recordings, firmware, models, and reused STL/schematic files belong to this course edition and may be used for this project.
- [ ] Confirm milestone dates and final submission date with the course schedule.
- [x] Create the private repository `Yehudha-kennedy/project6-emg-robotic-hand` on branch `main`; keep it private pending data permissions.
- [ ] Confirm with the instructor whether 20 required trials means 20 physical hand actuations per participant or another denominator.

## Human data and release

- [ ] Verify written consent and provenance for all recordings and represented people (P1, P2, and P3); confirm any required institutional approval.
- [ ] Confirm whether consent covers GitHub-hosted processing in Actions as well as local analysis. The first run processed the six training sessions and excluded session on a private GitHub runner; the workflow does not run on pull requests.
- [x] Document the team-provided mapping for the November sessions: early one-sensor recordings to P3 and the 17:41 two-sensor test to P1. These are initial tests and do not enter model results.
- [ ] Confirm the historical participant assignments and release permissions with the team before any public release.
- [ ] Confirm participant codes are non-identifying and review raw signals/metadata for indirect identifiers before any public release.
- [ ] Keep the repository private until data permissions, asset rights, and course requirements are approved.
- [ ] Decide data/model access conditions and document them in the report; do not assign a data licence by default.

## Methods and validation

- [x] Six included recordings, 336 attempts, 18 blocks, and the block index were locally checked; block files regenerate byte-for-byte.
- [x] The 19-row index and all 19 source-file MD5 values were checked against the preserved source folder. The GitHub copy contains 14 non-empty CSVs; five empty CSVs were omitted from this copy only. The six training recordings and the 21:17 exclusion match their archive copies exactly.
- [x] LDA coefficients and frozen P2 validation reproduce from the included data in the current local environment.
- [ ] Predefine the next validation's exclusion rule and success criteria before acquisition; the 21:17 session in this dataset was excluded post hoc.
- [ ] Complete the required five-minute rest false-activation measurement and 20-trial physical actuation evaluation; current threshold results are offline simulations over 2.8 min of rest.
- [ ] Add raw EMG, envelope, threshold, and controller-state plots with units and matching source/code versions.
- [ ] Validate the two exploratory figures (classifier comparison and learning curve) from their original analysis code, or remove them from the final report.
- [ ] Record electrode locations/placement changes, subject characteristics allowed by consent, and actual protocol deviations.
- [ ] Agree on the SNR equation, window definitions, and electrode-sensitivity discussion with the instructor/team.

## Hardware, mechanics, and costing

- [ ] Record exact ESP32 board/core version, AD8232 modules/electrodes, servo models, servo power supply, printer, filament, and slicer settings.
- [ ] Resolve the reported KiCad ERC errors/warnings, check the schematic against physical wiring, and produce a readable verified wiring diagram.
- [ ] Confirm BOM sources and real USD costs.
- [ ] Choose final STL variants and document source/licence; locate parametric CAD or document a substantial original redesign, print settings, tolerances, fit, and assembly.
- [ ] Independently review mechanical/electrical safety; code and offline simulations do not validate a human-connected device.

## Team, report, and software release

- [ ] Fill author, team-member, contribution, funding, conflicts, consent, ethics, and AI-disclosure fields using team-confirmed facts.
- [ ] Review every submitted line and be prepared to explain/modify the firmware, models, metrics, and report.
- [ ] Review the ten bibliography entries and their in-text support; `docs/REFERENCE_AUDIT.md` verifies bibliographic metadata only.
- [ ] Choose a code/documentation licence only after source-code provenance is confirmed; decide data and CAD terms separately.
- [x] First hosted GitHub Actions run passed on commit `4126bbd` and produced artifact `emg-results`; the workflow reruns on pushes to the private repository, while the 19-recording archive remains outside model inputs.
