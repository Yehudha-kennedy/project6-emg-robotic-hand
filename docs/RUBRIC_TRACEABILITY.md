# Rubric traceability

_Evidence register for Project 6 in the course catalogue, pages 1–2 and 20–22. Updated 9 December 2026._

---

## 📋 Status definitions

- `PASS`: required evidence exists and meets the stated criterion
- `WARN`: partial evidence exists or a material limitation remains
- `FAIL`: available evidence contradicts the criterion
- `INSUFFICIENT_EVIDENCE`: evidence is absent or too weak to judge
- `STOP`: an operational gate blocks the activity; this is not a grade or evidence state

The attached course catalogue defines the assignment and rubric. Its requirements do not establish that the team has performed the work, authorize a human experiment, or authorize public release of data or assets. The repository owner separately confirmed written consent and course/institutional authorization for public data release on 2026-12-10; see `DATA_RELEASE.md`.

## 🎯 Weighted criteria

| Criterion | Points | Evidence required for the Excellent level | Current status | Evidence available / gap |
| --- | ---: | --- | --- | --- |
| 3D design and printing | 20 | Original parametric CAD or substantially re-engineered design; documented changes; reported material, layer height, infill, walls, supports, orientation, tolerances, and assembly fit; material choice justified | `WARN` | The team reports that the prototype has been printed; the report now reserves photo slots. Twenty-three primary STL meshes match the checked EthanGL1 revision by SHA-256 and their geometry-preparation record is documented. Actual print settings, photos, fit/assembly, and evidence that the design is original or substantially re-engineered remain open. |
| Biomechanical analysis | 15 | Measured degrees of freedom and range of motion for each joint; comparison with human references; tendon routing and lever arms; actuator torque/force estimate; design choices justified | `WARN` | `REPORTE.md` includes the human finger-ROM comparator, EthanGL1 geometry context, team-reported finger/tendon lengths, and a supplied STL cross-section figure with approximate channel width and projected axis-height separations. Linear tendon travel and differential tension are explicitly conditional estimates. Physical joint DoF/ROM, effective moment arms, tendon/grasp force, and verified servo torque remain unmeasured. |
| EMG control system | 25 | Documented sampling, filtering, rectification, RMS/MAV envelope window, baseline removal, MVC normalization, and adaptive threshold; one-channel proportional aperture; reliable two-channel open/close; anti-co-contraction, rest, timeout, and safe stop | `WARN` | `control/arduino/mano_emg_control` implements the full chain in source: 1 kHz sampling, 65–150 Hz band-pass with 60/120 Hz notches, RMS (or MAV) 100-ms sliding window, median rest baseline, MVC normalization, adaptive threshold, one-channel proportional aperture, two-channel open/close, anti-co-contraction, rest, 15-s timeout, and a software safe stop ([control design and verification](CONTROL.md)). It passes 21/21 synthetic requirement tests and 7/7 simulated-ESP32 sketch tests; offline replay of the six sessions gives 30/36 closes, 30/36 opens, and 0.35 commands/min at rest. The team also reports live motion under the historical LED firmware, but the new controller has not been compiled or run on the hand and does not load LDA. Its software stop detaches servo signals without cutting actuator power; BOOT is optional, not a start requirement. |
| Performance and quantitative validation | 20 | For at least two subjects: SNR, false activation rate during five minutes at rest, actuation success over 20 trials, raw/envelope/threshold plots, and discussion of electrode-placement sensitivity | `WARN` | Primary LDA models use Muestras 1–24 from six P1/P2 source recordings; the four samples associated with each source are grouped in each held-out fold. Full-source quality metrics and offline controller replay remain reproducible from the archive. The 24 samples are not 24 people or additional physical trials. The team reports historical LED-controlled movement, but no synchronized servo-state log exists; live success cannot be scored. False commands are simulated over 2.8 min, not measured over five minutes, and the required 20-trial physical evaluation remains absent. |
| Documentation and reproducibility | 10 | Report, real-cost BOM in USD, wiring diagram, commented code, CAD/STL, and sufficient instructions for a third party to rebuild the device | `WARN` | `REPORTE.md` has eight tables, eight figures, and eleven scholarly references. `hardware/BOM.csv` records the team's reported USD 0 outlay and dated Ecuadorian replacement-price references; exact component identities and printer/service costs remain unconfirmed. The public workflow skips data processing. Authorship, formal ethics determination if applicable, approved wiring, KiCad ERC, device rebuild, and two exploratory figure scripts remain open. |
| Demo, teamwork, and individual contribution | 10 | Working live demonstration; every member can explain the system; balanced contributions documented in commits or a work log | `INSUFFICIENT_EVIDENCE` | Team responsibilities, work log, and demonstration evidence have not been recorded here. |

## 🔩 Requirements common to all projects

| Requirement | Required record | Current status |
| --- | --- | --- |
| Servo power discipline | Separate servo supply, common-ground topology where required, and measured stall current | `WARN`; the team reports a 5 V source for the servos, but its model/current rating, topology and measured stall current are missing |
| Firmware behavior | Non-blocking main loop, defined home position, and working emergency stop | `WARN`; the new sketch has a simulated software stop, begins calibration without a start button, is not compiled/uploaded, and does not cut servo power; historical LED firmware reportedly moved the hand but has no documented hardware E-stop |
| Quantitative result | At least one measured performance value with its measurement method | `WARN`; offline metrics reproduce and the team reports live finger movement, but no synchronized servo-state data or rubric trial counts exist |
| Human-connected electrical safety | Battery-only setup and verified galvanic isolation | `STOP` for human acquisition until independently checked |
| Reproducible release | Public source repository with BOM, wiring, commented code, and CAD/STL | `WARN`; public release permissions are owner-confirmed, while validated wiring, final BOM, and remaining release documentation are still pending |

## 🧠 Optional AI extension

The course lists four-gesture pattern recognition with LDA/KNN and on-device inference with Edge Impulse as optional extensions. The repository includes four-gesture LDA results evaluated offline, but this classifier is not deployed on the ESP32. Core project criteria take priority.

## 🎓 Academic integrity and provenance

The catalogue's Annex B adds requirements that are not part of the six weighted rows but affect whether the work is acceptable:

| Requirement | Evidence needed | Current status |
| --- | --- | --- |
| Original measurements | Raw measurement records created by this team, with methods and provenance; synthetic test fixtures labeled as synthetic and never used as participant results | `WARN`; owner-confirmed consent and course/institutional release permission are documented, but team/course-edition provenance and historical source mapping still need confirmation |
| Prior-edition reuse | Written scope/provenance check for code, CAD, data, and hardware before treating any older project artifact as this team's contribution | `STOP` for claiming old artifacts or measurements as original project work |
| Third-party material | Citation, source, substantial modifications where applicable, and licence for CAD models, libraries, and code | `INSUFFICIENT_EVIDENCE`; each proposed asset must be reviewed |
| AI assistance | Record where and how AI was used; every submitted line must be understood and modifiable by the students | `WARN`; an initial log is in [AI usage](AI_USAGE.md) and requires team review |

## ✅ Evidence acceptance rule

Every `PASS` must point to a named artifact and method. Firmware source can establish implemented logic; compilation can establish buildability; neither establishes live EMG quality, physical hand motion, human-subject performance, electrical isolation, or safety. Unknown values remain unknown until measured.

