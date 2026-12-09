# Validation protocol plan

_Protocol scaffold for Project 6. This document is not an ethics approval, safety certification, or record of completed experiments._

---

## 📋 Purpose and preregistration

This plan maps the course evaluation requirements to measurements that can be reproduced. Before collecting results, the team must fill every `TO BE DEFINED` item, freeze firmware and hardware versions, and preserve the dated protocol. Report deviations rather than silently changing thresholds, trial rules, windows, or analysis after seeing results.

The course catalogue requires two subjects, SNR, false activation during five minutes at rest, success over 20 trials, and plots of raw signal, envelope, and threshold. To remove ambiguity, this plan proposes 20 trials per subject; confirm the denominator with the instructor before testing.

## ⛔ Safety and authorization gates

Human-connected acquisition status: `STOP` until all gates below are documented as passed by a qualified reviewer and the required course/institution permissions are confirmed.

- [ ] Electrode-connected equipment is battery-powered during acquisition
- [ ] Galvanic isolation is verified for the complete connected system
- [ ] Servos use a separate supply; supply capacity and current limits are checked
- [ ] Servo stall current is measured and recorded
- [ ] A working emergency stop and defined safe state are verified on the assembled device
- [ ] Participant consent, privacy handling, and any required ethics determination are documented
- [ ] The participant-facing procedure, stopping rule, and adverse-event record are approved

Do not begin acquisition while any gate is unknown or failed. Stop the session if a participant reports discomfort or skin irritation. Do not connect electrodes based only on source code or an unverified schematic.

## 🧰 Configuration record

Complete one row per session before collecting data.

| Field | Value to record |
| --- | --- |
| Session code | Non-identifying code; no participant name |
| ESP32 board and ADC | `TO BE DEFINED` |
| EMG front-end model and channel mapping | `TO BE DEFINED` |
| Electrode placement and inter-electrode distance | Record site, side, distance, and placement method |
| Skin preparation | Record what was actually done |
| Sampling rate | Configured value and independently measured value |
| Signal processing | Filter, rectification, envelope type/window, baseline, and normalization method |
| Thresholding | Calibration inputs, adaptive rule, hysteresis/debounce, and rest timeout |
| Firmware/software versions | Commit or file hash and tool versions |
| Hand/servo configuration | Servo model, supply, pulley/tendon configuration, and firmware pose map |
| Environment | Date, room condition if relevant, operator, and deviations |

## 🧪 Bench verification before human evaluation

Perform these checks without a participant connected. Retain logs and identify the exact device and source version.

1. Verify the ADC and acquisition pipeline with a documented non-human input or test signal; measure paired-channel sample rate, timing variation, clipping, and dropped samples.
2. Verify the control state machine, home behavior, rest/timeout, co-contraction rejection, and emergency stop using safe bench inputs.
3. Verify servo supply behavior and current limits under a qualified bench procedure. Record actual servo stall current and any observed voltage sag.
4. Measure robot joint range of motion, repeatability, tendon travel, and output force using a documented instrument and method.
5. Resolve all safety `STOP` gates before proceeding to any human-connected acquisition.

## 👥 Per-subject session sequence

Run only after safety and authorization gates pass. Use the same frozen firmware and analysis settings for both subjects unless a planned subject-specific calibration step requires a recorded change.

1. Assign a non-identifying subject code and record the session configuration.
2. Apply the approved skin preparation and electrode placement; record site and spacing.
3. Record rest and maximum voluntary contraction (MVC) calibration according to the approved procedure.
4. Calibrate the controller with the declared training gestures. Store which data were used to set MVC, baseline, thresholds, or classifier parameters.
5. Record five continuous minutes at rest while logging the controller's final output state.
6. Run the predefined actuation trials. Preserve every attempt, including failures and retries; do not discard an unsuccessful trial from the denominator.
7. Recheck signal quality and record discomfort, interruptions, electrode movement, or protocol deviations.

## 📐 Outcomes and definitions

Freeze operational definitions and windows before the first evaluation session. Include the exact equation and code version in the final report.

| Outcome | Required recording | Definition to freeze before testing |
| --- | --- | --- |
| SNR | Raw signal for both channels, labeled rest and active intervals | `TO BE DEFINED`: state the signal/noise segments, preprocessing, window length, equation, and aggregation. Report per subject and channel. |
| False activation at rest | Five-minute timestamped controller-state log | Count each transition from REST to an active hand command during the rest interval; report count per five minutes and events/minute. Define how repeated transitions are grouped if debounce/refractory logic is used. |
| Actuation success | Target command, measured response, outcome, and trial duration for every attempt | `TO BE DEFINED`: specify the measured pose/aperture, allowed completion time, and what counts as success before collecting data. Report successes/attempts and percentage per subject. |
| Proportional control | EMG envelope and measured hand aperture over time | Report the commanded and measured aperture relationship, calibration range, lag/measurement method, and any saturation or hysteresis. |
| Joint range of motion | Joint angle at open and closed limits, repeats, instrument, and uncertainty | Report per joint and compare with a cited human reference using consistent angle conventions. |
| Actuator force/torque | Servo model, supply condition, pulley radius, measured tendon/output force, and method | Show assumptions and uncertainty; keep measured values separate from datasheet ratings and estimates. |
| Placement sensitivity | Placement record and corresponding signal/control outcomes | Describe observed changes across documented placements; distinguish planned comparison from incidental placement changes. |

## 📊 Required displays and data handling

- Produce plots of raw EMG, processed envelope, adaptive threshold, and controller state for both channels. Label units, sample rate, time window, subject code, and firmware version.
- Keep one row per sample or event with timestamp, channel, raw value, processed value, threshold, label/state, and quality flags. See `../data/README.md` before adding any file.
- Keep participant identifiers and identifiable recordings out of this repository. Publish data only when permissions allow; aggregate plots are not a substitute for required source measurements.
- Link every reported number to a source file, analysis script, and method revision.

## 📝 Protocol decisions still open

- [ ] Confirm whether 20 trials means 20 per subject with the instructor
- [ ] Select and justify the SNR equation and windowing method
- [ ] Define target poses, aperture measurement, trial success, and completion time
- [ ] Select and document human reference values for joint range of motion
- [ ] Confirm authorized human-evaluation and data-release conditions

