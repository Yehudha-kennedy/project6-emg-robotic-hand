# Open items before final submission

The repository now contains the requested data, models, code, report, diagrams, figures, and KiCad sources. These are the remaining decisions and evidence needed to move from a reproducible repository package to a submission-ready project.

## Project scope and course edition

- [x] Repository-only scope confirmed; no physical redesign requested.
- [ ] Confirm in writing that the recordings, firmware, models, and reused STL/schematic files belong to this course edition and may be used for this project.
- [ ] Confirm milestone dates and final submission date with the course schedule.
- [x] Create `Yehudha-kennedy/project6-emg-robotic-hand` on branch `main`; make it public after the owner confirmed data-release permissions on 2026-12-10. GitHub visibility verified as public on 2026-12-10.
- [ ] Confirm with the instructor whether 20 required trials means 20 physical hand actuations per participant or another denominator.

## Human data and release

- [x] Repository owner confirms written consent for all represented people and course/institutional authorization to publish signals, metadata, and derived model parameters on GitHub (2026-12-10; see `docs/DATA_RELEASE.md`).
- [ ] Independently verify the historical participant-to-recording mapping and provenance for all records; the release authorization does not verify the mappings.
- [ ] Confirm whether consent covers GitHub-hosted processing in Actions as well as local analysis. A prior run processed the six training sessions and excluded session on a private GitHub runner; the current public workflow skips data processing.
- [x] Document the team-provided mapping for the November sessions: early one-sensor recordings to P3 and the 17:41 two-sensor test to P1. These are initial tests and do not enter model results.
- [ ] Independently verify the historical participant assignments; public-release permissions are confirmed by the owner.
- [ ] Document the review of participant codes and indirect identifiers; release authorization is owner-confirmed but this file is not a de-identification assessment.
- [x] Publish the repository after confirming consent/course authorization and documenting the separate code, data, and asset licence boundaries; GitHub visibility verified as public on 2026-12-10.
- [x] Keep EMG data and model parameters publicly viewable without assigning them an MIT or other reuse licence; see `docs/DATA_RELEASE.md`.

## Methods and validation

- [x] Use the 24 balanced samples as the primary CSVs (Muestras 1–24), 12 per participant; retain the six complete originals in the source archive and the 18 historical blocks.
- [x] Confirm the six source hashes and all 672 indexed phase segments against the full recordings; Muestras 1–24 derive from those six sources and are not additional people.
- [x] Update feature extraction and validation to group the four samples associated with each source R; retrain primary LDA models and external P2 v2 locally.
- [x] The 19-row index and all 19 source-file MD5 values were checked against the preserved source folder. The GitHub copy contains 14 non-empty CSVs; five empty CSVs were omitted from this copy only. The six training recordings and the 21:17 exclusion match their archive copies exactly.
- [x] Primary P1/P2 LDA models, source-grouped metrics, external P2 v2 validation on full R06, and main classification figures were regenerated locally.
- [ ] Predefine the next validation's exclusion rule and success criteria before acquisition; the 21:17 session in this dataset was excluded post hoc.
- [ ] Complete the required five-minute rest false-activation measurement and 20-trial physical actuation evaluation. The team reports live finger movement during earlier EMG capture under the historical LED firmware, but the CSVs have no synchronized servo-state log; the new controller results remain offline simulations over 2.8 min of rest.
- [x] Implement the criterion-3 controller (`control/arduino/mano_emg_control`) and verify it offline: 21/21 synthetic requirement tests, 7/7 simulated-ESP32 sketch tests, and replay of the six sessions through the same code (`control/pruebas/evaluar_control.py`, [CONTROL.md](CONTROL.md)).
- [x] Add the controller simulation evaluation to `.github/workflows/modelo.yml`; the public workflow skips data processing, and a separate hosted-processing permission remains unconfirmed.
- [ ] Compile `mano_emg_control.ino` in the Arduino IDE, record the ESP32 core and ESP32Servo versions, upload it, and confirm the 1 kHz loop runs without `muestreo atrasado` stops.
- [ ] Run the controller on the hand with the rubric protocol (five-minute rest, 20 trials, two participants) and replay those recordings through `control/pruebas/reproducir.cpp`.
- [ ] Add raw EMG, envelope, threshold, and controller-state plots with units and matching source/code versions. An offline-replay version exists (`docs/figuras/control_senal_envolvente_umbral.png`); plots from the live device are still needed.
- [ ] Validate the two exploratory figures (classifier comparison and learning curve) from their original analysis code, or remove them from the final report.
- [ ] Record electrode locations/placement changes, subject characteristics allowed by consent, and actual protocol deviations.
- [ ] Agree on the SNR equation, window definitions, and electrode-sensitivity discussion with the instructor/team.

## Hardware, mechanics, and costing

- [ ] Record exact ESP32 board/core version, AD8232 modules/electrodes, servo models, servo supply model/current rating, printer, filament, and slicer settings. The team reports 5 V at the servo supply; supply type, isolation and current capacity remain unverified.
- [ ] Resolve the reported KiCad ERC errors/warnings, check the schematic against physical wiring, and produce a readable verified wiring diagram.
- [x] Record the team's reported $0 cash outlay because the Biomechanics Laboratory supplied the parts; add current Ecuadorian market replacement-price references in `hardware/BOM.csv` and `REPORTE.md`.
- [x] Add the 23-file SHA-256 cross-check against the cited EthanGL1 revision and document its geometry-preparation record; see `REPORTE.md` §3.9 and `docs/THIRD_PARTY_NOTICES.md`.
- [x] Incorporate the team's reported finger/tendon lengths, the supplied STL cross-section image, and conditional stroke/tension estimates into `REPORTE.md` §3.9; label projected axis distances as geometry, not measured moment arms.
- [ ] Measure the prototype's mechanical DoF and angular range joint by joint; measure the effective spool radius, tendon path/lever arms, tendon tension and grasp force. The 5 mm radius and 35.30 N ideal differential are assumptions/estimates, not physical measurements.
- [x] Record the team's confirmation that the prototype has been printed and reserve photo slots in `REPORTE.md` §3.11.
- [ ] Add photos of the printed parts and assembly plus actual slicer settings (material, layer height, walls, infill, supports, orientation) and evidence of fit/tolerances; choose final STL variants and document source/licence, and locate parametric CAD or a substantial original redesign.
- [ ] Independently review mechanical/electrical safety; code and offline simulations do not validate a human-connected device.

## Team, report, and software release

- [ ] Fill author, team-member, contribution, funding, conflicts, formal ethics status if applicable, and AI-disclosure fields using team-confirmed facts; public-data consent and release authorization are recorded in `docs/DATA_RELEASE.md`.
- [ ] Review every submitted line and be prepared to explain/modify the firmware, models, metrics, and report.
- [ ] Review the eleven report references and their in-text support; `docs/REFERENCE_AUDIT.md` verifies bibliographic metadata only. The AI-use log cites one additional procedural resource separately.
- [x] Record the owner's MIT grant for owner-held source code and two alternate STL meshes; preserve separate data/model and third-party asset terms in `LICENSE` and `docs/THIRD_PARTY_NOTICES.md`.
- [x] First hosted GitHub Actions run passed on commit `4126bbd` and produced artifact `emg-results`; that run predates Muestras 1–24. The updated workflow now trains from Muestras 1–24 and uses full sources for quality/control replay.
- [x] Configure and verify the public workflow's no-data-processing path; hosted training still requires separate authorization for GitHub Actions processing.
