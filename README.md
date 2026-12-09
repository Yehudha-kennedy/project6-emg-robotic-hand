# Project 6: EMG-Controlled Robotic Hand

_Working repository for the Biomechanics of Gait course project. Initial status: planning and requirements traceability._

---

## 📋 Purpose and current status

The project will design, build, and evaluate a 3D-printed hand controlled by surface EMG from at least two forearm muscle sites. The repository is being rebuilt around the course rubric so that each claim can be traced to a source file, measurement, or demonstration record.

This is a clean local repository initialized on 8 December 2026. No hardware configuration, measured result, completed build, or human test is claimed here. The existing repository and `Mano_EMG_Original_LEDS.zip` remain reference inputs until the team confirms what should be reused.

The course catalogue is the requirements source. See [rubric traceability](docs/RUBRIC_TRACEABILITY.md) for the current evidence state, [milestone plan](docs/MILESTONE_PLAN.md) for delivery gates, and [open items](docs/OPEN_ITEMS.md) for decisions awaiting the team.

## 🧪 Project target

The required control system includes proportional grip aperture from one EMG channel and two-channel open/close discrimination, with documented signal processing, anti-co-contraction logic, a rest/timeout state, and a safe stop. The required evaluation includes at least two subjects, signal-to-noise ratio, false activations during five minutes at rest, actuation success over 20 trials, and plots of raw signal, envelope, and threshold.

Pattern recognition or on-device AI is an optional extension. It does not replace the required control behavior or physical validation.

## 🗂️ Repository layout

| Path | Contents |
| --- | --- |
| `docs/` | Course requirements, evidence matrix, protocol, and final report sources |
| `hardware/` | Bill of materials and wiring diagrams |
| `mechanical/` | Editable CAD, released STL files, and measured print settings |
| `firmware/` | ESP32 acquisition and hand-control firmware |
| `software/` | Acquisition utilities and analysis code |
| `data/` | Data dictionary and approved derived data; raw human recordings stay excluded |
| `results/` | Reproducible metric tables, plots, and demonstration records |

The team contribution log template is [`docs/team_contributions_template.csv`](docs/team_contributions_template.csv). Use it with actual names and evidence links after the team confirms responsibilities.

## ⚠️ Safety gate

Human-connected acquisition is **STOP** until the electrode-connected system is verified battery-powered and galvanically isolated, the servo supply is separate from the ESP32 logic rail, and the complete setup passes a documented electrical review. Do not use a mains-connected or charging laptop during acquisition. Stop immediately if a participant reports discomfort or skin irritation. These are project gates, not evidence that the current hardware has passed them.

## 🧭 Evidence status

Use `PASS`, `WARN`, `FAIL`, or `INSUFFICIENT_EVIDENCE` for evidence. Use `STOP` only for an operational gate that prevents an activity. Do not mark a criterion `PASS` from source code, a successful compile, or an unverified demonstration alone.

## 🎓 Academic integrity

The course requires original measurement data, citation and licensing for open-source assets, and disclosure of AI assistance. Reuse of a project from a previous course edition is not permitted. See [open items](docs/OPEN_ITEMS.md) and the [AI-use record](docs/AI_USAGE.md); provenance and allowed reuse must be resolved before the old sketch or mechanical assets are presented as this team's contribution.

## 📦 Reproduction and release

Commands, tool versions, wiring, print settings, and analysis steps will be added when the actual hardware and software configuration is confirmed. The course requires a public repository at final hand-in; publication and licensing decisions remain open. No participant data or third-party asset will be published without documented permission.

