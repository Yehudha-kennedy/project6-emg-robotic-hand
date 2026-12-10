# AI use and student verification

_Working disclosure log for the course requirement in Annex B. Update this record before submission._

---

## 📋 Usage log

| Date | Tool | Purpose | Affected artifacts | Student verification | Final disclosure |
| --- | --- | --- | --- | --- | --- |
| 2026-12-08 | Codex assistant (exact model identifier to confirm in the app) | Parsed the provided course catalogue and drafted the repository scaffold, rubric/milestone traceability, report outline, validation plan, and empty evidence templates | `README.md`, `docs/RUBRIC_TRACEABILITY.md`, `docs/MILESTONE_PLAN.md`, `docs/FINAL_REPORT_OUTLINE.md`, `docs/OPEN_ITEMS.md`, `docs/VALIDATION_PROTOCOL.md`, `docs/ASSET_INVENTORY.md`, and empty CSV templates | Pending: students must review, correct, understand, and be able to modify every submitted line | Pending |
| 2026-12-08 | Codex assistant (exact model identifier to confirm in the app) | Organized user-supplied KiCad and STL source assets into the new repository and recorded their provenance and limitations; source geometry and schematic files were copied without modification | `hardware/kicad/`, `cad_stl/`, `docs/THIRD_PARTY_NOTICES.md`, and `docs/ASSET_INVENTORY.md` | Pending: students must review the source, licence, file hashes, and course-edition eligibility | Pending |
| 2026-12-08 | Codex assistant (exact model identifier to confirm in the app) | Copied the D3/V3 acquisition sketch, the user-provided hand-control sketch, and an initial LDA script set; the initial analysis folder was later superseded by the integrated `src/` pipeline from the supplied project archive | `firmware/esp32/`, `adquisicion/`, `control/`, and `src/` | Pending: students must understand, review, and be able to modify every submitted line; firmware/model integration remains unverified | Pending |
| 2026-12-08 | OpenAI Codex (exact model identifier to confirm in the app) | Integrated the user-provided project ZIP, organized recordings/models/firmware, reproduced LDA and quality summaries locally, added private-repository CI gating, corrected reference metadata/APA formatting, and updated the report/inventory/README | `README.md`, `REPORTE.md`, `.github/`, `datos/`, `modelos/`, `src/`, `docs/`, and `results/` | Pending: students must check data permissions, reproduce and explain every result, review code/report, and confirm bibliography | Pending |
| 2026-12-08 | OpenAI Codex (exact model identifier to confirm in the app) | Added the 19-recording raw EMG archive and supplied index; checked ZIP/folder equality, all index MD5 values, and duplicates against the six training files and excluded recording; updated repository documentation and private GitHub copy | `datos/archivo_completo/`, `docs/DATA_MANIFEST.csv`, `README.md`, `REPORTE.md`, `docs/ASSET_INVENTORY.md`, `docs/OPEN_ITEMS.md`, and `docs/RUBRIC_TRACEABILITY.md` | Pending: students must confirm participant mapping, verify permissions, and review archived-recording descriptions | Pending |
| 2026-12-09 | OpenAI Codex (exact model identifier to confirm in the app) | Recorded the team-provided mapping of the early one-sensor tests to P3 and the 17:41 dual-sensor test to P1; omitted five empty CSVs from the repository copy while retaining their index metadata and source hashes; updated documentation and manifests | `datos/archivo_completo/`, `docs/DATA_MANIFEST.csv`, `docs/SOURCE_ARCHIVE_MANIFEST.csv`, `README.md`, `REPORTE.md`, `docs/ASSET_INVENTORY.md`, `docs/OPEN_ITEMS.md`, and `docs/RUBRIC_TRACEABILITY.md` | Pending: students must confirm the assignments, consent, and release permissions | Pending |
| 2026-12-09 | Claude (Anthropic) in Cowork | Wrote and verified the criterion-3 hand controller: shared C++ control logic, ESP32 sketch, synthetic requirement tests, simulated-ESP32 sketch test, offline replay of the six sessions, figures, `docs/CONTROL.md`, and the related README/report/CI updates | `control/arduino/mano_emg_control/`, `control/pruebas/`, `docs/CONTROL.md`, `docs/figuras/control_*.png`, `README.md`, `REPORTE.md`, `.github/workflows/modelo.yml`, `.gitignore`, `docs/RUBRIC_TRACEABILITY.md`, `docs/OPEN_ITEMS.md` | Pending: students must review and be able to explain/modify the controller, compile it in the Arduino IDE, and test it on the hand; the replay figures come from offline simulation, not the device | Pending |
| 2026-12-09 | OpenAI Codex | Cross-checked the team's 23 primary STL hashes against the supplied EthanGL1 repository, integrated an attributed literature-only finger-ROM comparator into the report, updated biomechanical rubric gaps, and added the user-provided controller simulation evaluation step to private GitHub Actions | `.github/workflows/modelo.yml`, `REPORTE.md`, `docs/RUBRIC_TRACEABILITY.md`, `docs/OPEN_ITEMS.md`, `docs/THIRD_PARTY_NOTICES.md`, and `docs/AI_USAGE.md` | Pending: students must verify the citation, distinguish human-reference values from local hand measurements, review the CI step, and confirm permissions/licences | Pending |
| 2026-12-09 | OpenAI Codex | Incorporated the team's clarifications that the historical LED controller starts without a start button, the two-channel CSVs were acquired while the fingers moved, the prototype is printed, wiring follows the historical sketch pins, and the servos used a reported 5 V supply; added dated Ecuadorian replacement-price references while keeping actual team outlay separate | `README.md`, `REPORTE.md`, `hardware/BOM.csv`, `firmware/README.md`, `firmware/esp32/hand_control/Mano_EMG_Original_LEDS.ino`, `control/arduino/mano_emg_control/mano_emg_control.ino`, `docs/ASSET_INVENTORY.md`, `docs/THIRD_PARTY_NOTICES.md`, `docs/OPEN_ITEMS.md`, and `docs/RUBRIC_TRACEABILITY.md` | Pending: students must review team-reported facts and price references, verify the physical pin/power arrangement and source isolation, add photos, and measure local biomechanics | Pending |

## Procedural resource consulted

The report-evidence review used a procedural writing guide; its source paper is cited here as AI-workflow documentation, not as biomedical evidence for the project:

Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). *Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents*. arXiv:2609.00065. https://doi.org/10.48550/arXiv.2609.00065

## ✅ Before submission

- [ ] Confirm the tool/model label and dates from the chat history
- [ ] Review the record against actual AI assistance used by every team member
- [ ] Verify every generated statement against the course catalogue, source code, or original measurements
- [ ] Rewrite or edit the disclosure so it accurately describes the team's use
- [ ] Confirm that each student can explain and modify the code they submit

The log records AI-assisted organization, analysis reproduction, and drafting. It does not establish student authorship, technical correctness, human-subject permissions, or validation of device behavior.
