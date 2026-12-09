# Open items before final submission

The repository now contains the requested data, models, code, report, diagrams, figures, and KiCad sources. These are the remaining decisions and evidence needed to move from a reproducible local project package to a submission-ready project.

## Project scope and course edition

- [x] Repository-only scope confirmed; no physical redesign requested.
- [ ] Confirm in writing that the recordings, firmware, models, and reused STL/schematic files belong to this course edition and may be used for this project.
- [ ] Confirm milestone dates and final submission date with the course schedule.
- [ ] Confirm the final repository owner/name and create a remote only after the release review.
- [ ] Confirm with the instructor whether 20 required trials means 20 physical hand actuations per participant or another denominator.

## Human data and release

- [ ] Verify written consent for analysis, storage, and publication separately for both participants; confirm any required institutional approval.
- [ ] Confirm whether consent covers GitHub-hosted processing in Actions as well as local analysis. The workflow is limited to private repositories and does not run on pull requests.
- [ ] Confirm participant codes are non-identifying and review raw signals/metadata for indirect identifiers before any public release.
- [ ] Keep the repository private until data permissions, asset rights, and course requirements are approved.
- [ ] Decide data/model access conditions and document them in the report; do not assign a data licence by default.

## Methods and validation

- [x] Six included recordings, 336 attempts, 18 blocks, and the block index were locally checked; block files regenerate byte-for-byte.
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
- [ ] Run the GitHub Actions workflow after creating the approved private remote; hosted execution is not yet verified.
