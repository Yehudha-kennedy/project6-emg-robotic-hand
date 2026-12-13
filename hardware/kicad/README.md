# KiCad source schematics

_Editable source files copied from the team's existing `EMG-Robotic-Hand-ESP32` repository on 8 December 2026 at the user's request._

---

## 📋 Included files

| Variant | File | SHA-256 | Role |
| --- | --- | --- | --- |
| Main hand-control schematic | `baseline/hand_control.kicad_sch` | `7c9b3740c02a50d9370e7e7d3318095371910bc564da085cfdac3c2fc6647b95` | Main recorded variant |
| KiCad project settings | `baseline/hand_control.kicad_pro` | `969b3a1ca2541d079ca1c9adcd73d752287c581eb466b2a1e41ca7b85f26c5a4` | Paired with the main schematic |
| Alternate without LO labels | `alternate_no_lo/hand_control_no_lo.kicad_sch` | `c2b6e3f29e7b67f166e9390dca217d015e2bec7764f629648761b27f7d946924` | Historical alternative; not selected as the baseline |

The SHA-256 values were recalculated after copying and match the source files. The files are editable KiCad text sources. No `.kicad_pcb` board file or rendered wiring diagram was present in the source directory.

## R4 documentation

The [REV 03 diagram and pin review](../wiring/README.md) describes the historical LED program. The KiCad baseline instead labels four lead-off signals and places EXT_LO− on GPIO27. Both binary sketches expect GPIO26 for that input. See the [trace](../wiring/kicad_pin_trace.csv).

## ⚠️ Validation and release status

The source repository's README records 31 electrical-rule-check (ERC) errors and 7 warnings. That result has not been independently rerun in this new repository. The schematics have not been checked against the physical hardware, and the current license/provenance for reuse in this course project has not been confirmed.

Do not use these files as verified wiring instructions or as evidence of electrical safety. Before final release, confirm course-edition provenance, resolve and document ERC findings, verify each net against the actual components and wiring, create a readable wiring diagram, and record the resulting validation evidence.

