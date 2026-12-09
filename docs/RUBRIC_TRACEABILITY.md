# Rubric traceability

_Evidence register for Project 6 in the course catalogue, pages 1–2 and 20–22. Updated 8 December 2026._

---

## 📋 Status definitions

- `PASS`: required evidence exists and meets the stated criterion
- `WARN`: partial evidence exists or a material limitation remains
- `FAIL`: available evidence contradicts the criterion
- `INSUFFICIENT_EVIDENCE`: evidence is absent or too weak to judge
- `STOP`: an operational gate blocks the activity; this is not a grade or evidence state

The attached course catalogue defines the assignment and rubric. Its requirements do not establish that the team has performed the work, authorize a human experiment, or authorize public release of data or assets.

## 🎯 Weighted criteria

| Criterion | Points | Evidence required for the Excellent level | Current status | Evidence available / gap |
| --- | ---: | --- | --- | --- |
| 3D design and printing | 20 | Original parametric CAD or substantially re-engineered design; documented changes; reported material, layer height, infill, walls, supports, orientation, tolerances, and assembly fit; material choice justified | `WARN` | Twenty-three curated meshes and two alternate meshes are present with provenance/hashes. No parametric CAD source, verified print/fit/assembly record, or substantial original redesign is documented. |
| Biomechanical analysis | 15 | Measured degrees of freedom and range of motion for each joint; comparison with human references; tendon routing and lever arms; actuator torque/force estimate; design choices justified | `INSUFFICIENT_EVIDENCE` | No project-specific joint measurements, tendon-force measurements, or supported local torque estimate have been entered. |
| EMG control system | 25 | Documented sampling, filtering, rectification, RMS/MAV envelope window, baseline removal, MVC normalization, and adaptive threshold; one-channel proportional aperture; reliable two-channel open/close; anti-co-contraction, rest, timeout, and safe stop | `WARN` | Acquisition, threshold-control firmware, LDA models, and analysis are present as separate components. The controller does not load LDA or show proportional aperture/MVC normalization. The BOOT routine detaches servo signals but does not cut actuator power. Physical safety and behavior remain unverified. |
| Performance and quantitative validation | 20 | For at least two subjects: SNR, false activation rate during five minutes at rest, actuation success over 20 trials, raw/envelope/threshold plots, and discussion of electrode-placement sensitivity | `WARN` | P1 and P2 have six sessions with reproducible offline SNR and classifier metrics; the excluded session is recorded separately. The archive also has initial tests assigned to P3 and P1, but they are outside the model pipeline and do not add evaluated participants. False commands are simulated over 2.8 minutes, not measured over five minutes at rest. There are no 20-trial physical hand-actuation results or required raw/envelope/threshold time-series plots. |
| Documentation and reproducibility | 10 | Report, real-cost BOM in USD, wiring diagram, commented code, CAD/STL, and sufficient instructions for a third party to rebuild the device | `WARN` | `REPORTE.md` has five tables and six figures; model retraining/validation reproduces locally, and the first hosted run of gated Actions passed. The report still has author/consent placeholders; costs, approved wiring, KiCad ERC, device rebuild, and two exploratory figure scripts remain open. |
| Demo, teamwork, and individual contribution | 10 | Working live demonstration; every member can explain the system; balanced contributions documented in commits or a work log | `INSUFFICIENT_EVIDENCE` | Team responsibilities, work log, and demonstration evidence have not been recorded here. |

## 🔩 Requirements common to all projects

| Requirement | Required record | Current status |
| --- | --- | --- |
| Servo power discipline | Separate servo supply, common-ground topology where required, and measured stall current | `INSUFFICIENT_EVIDENCE` |
| Firmware behavior | Non-blocking main loop, defined home position, and working emergency stop | `INSUFFICIENT_EVIDENCE` |
| Quantitative result | At least one measured performance value with its measurement method | `WARN`; offline metrics reproduce, but physical hand performance is unmeasured |
| Human-connected electrical safety | Battery-only setup and verified galvanic isolation | `STOP` for human acquisition until independently checked |
| Reproducible release | Public source repository with BOM, wiring, commented code, and CAD/STL | `WARN`; the GitHub repo exists but remains private pending participant permissions; validated wiring, final BOM, and release licence are still missing |

## 🧠 Optional AI extension

The course lists four-gesture pattern recognition with LDA/KNN and on-device inference with Edge Impulse as optional extensions. The repository includes four-gesture LDA results evaluated offline, but this classifier is not deployed on the ESP32. Core project criteria take priority.

## 🎓 Academic integrity and provenance

The catalogue's Annex B adds requirements that are not part of the six weighted rows but affect whether the work is acceptable:

| Requirement | Evidence needed | Current status |
| --- | --- | --- |
| Original measurements | Raw measurement records created by this team, with methods and provenance; synthetic test fixtures labeled as synthetic and never used as participant results | `WARN`; raw files and methods are present, but team/course-edition provenance and consent still need written confirmation |
| Prior-edition reuse | Written scope/provenance check for code, CAD, data, and hardware before treating any older project artifact as this team's contribution | `STOP` for claiming old artifacts or measurements as original project work |
| Third-party material | Citation, source, substantial modifications where applicable, and licence for CAD models, libraries, and code | `INSUFFICIENT_EVIDENCE`; each proposed asset must be reviewed |
| AI assistance | Record where and how AI was used; every submitted line must be understood and modifiable by the students | `WARN`; an initial log is in [AI usage](AI_USAGE.md) and requires team review |

## ✅ Evidence acceptance rule

Every `PASS` must point to a named artifact and method. Firmware source can establish implemented logic; compilation can establish buildability; neither establishes live EMG quality, physical hand motion, human-subject performance, electrical isolation, or safety. Unknown values remain unknown until measured.

