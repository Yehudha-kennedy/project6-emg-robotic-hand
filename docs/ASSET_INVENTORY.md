# Project asset inventory

_Local source audit for the clean repository. User-reported assets and copied files are distinguished from independently verified results._

---

## 📋 Scope

The user confirmed that the requested work is repository organization only; no physical redesign or hardware operation is authorized by this scope. The user reports having STL files, EMG recordings, an AI model, and Arduino code. Candidate files were located locally, but each artifact still needs course-edition, provenance, and release review before it is presented as final project evidence.

## ✅ Copied into this repository

| Asset | Included path | What is confirmed | What remains open |
| --- | --- | --- | --- |
| KiCad schematics | `hardware/kicad/` | Two editable `.kicad_sch` sources and the paired `.kicad_pro` settings file were copied byte-for-byte; SHA-256 values are recorded in the folder README | Source record reports 31 ERC errors and 7 warnings; the result was not rerun here. No `.kicad_pcb` or rendered wiring diagram was present. Physical connectivity and safety remain unverified. |
| InMoov-derived mesh package | `cad_stl/` | The selected package contains 23 binary STL files plus its mesh manifest, print-reference notes, and attribution records | This is an incomplete non-parametric set. Actual printing, fit, assembly, tendon routing, and project originality still need evidence. Verify reuse eligibility for this course edition. |
| Arduino acquisition | `firmware/esp32/acquisition/emg_grabar_v3.ino` | The D3/V3 source was copied from the prior repository; its version note specifies two channels, GPIO34/35, a 1 kHz target, and a D3 frame with CRC | The target sample rate is not measured on a connected board. The previous repository documents compile results but no upload; this copy was not rebuilt here. |
| Arduino hand control | `firmware/esp32/hand_control/Mano_EMG_Original_LEDS.ino` | The sketch was copied byte-for-byte from the user-provided ZIP; it reads two channels and commands five servos with discrete poses | It contains a separate calibration-based classifier, not the Python LDA model. It is not physically validated and does not establish the complete rubric control chain. |
| LDA analysis code | `software/analysis/lda/` | Feature extraction, training, and frozen-model validation scripts were copied from the candidate model bundle; their hashes are recorded in the folder README | Raw CSV recordings and model JSON weights were not copied. No training or validation command was run in this repository. |

## 🗃️ Candidate source files not yet imported

| Asset | Local candidate source | Inventory finding | Next step |
| --- | --- | --- | --- |
| EMG recordings and LDA model | `Modelo_IA_EMG_entrenado.zip` | The archive README describes two participant-specific LDA JSON files and six CSV recordings. It reports 336 attempts and a held-out-recording validation design; those figures and results have not been independently reproduced. | Confirm the measurements are original to this course project and that permissions cover analysis and any public release. Keep the raw archive and participant-specific weights outside Git until reviewed. |
| Alternative model pipeline | `Modelo_EMG_mano.zip` / `MODELOIAMANO.zip` | These archives appear to contain the same project bundle and include an LDA pipeline, a PyTorch `.pt` artifact, plots, and three recordings. | Compare hashes and select one canonical pipeline. Do not combine model variants or report README metrics as verified results. |
| Additional Arduino sketches | Existing firmware repository, `MANO_GRABACION/`, and other Downloads archives | Multiple historical and candidate versions are available beyond the two sources copied above | Select only versions that belong to this course project. Keep superseded versions out of the main firmware path and retain their provenance separately if needed. |
| Additional STL archive | `Mano_stl.zip` | A separate archive contains a smaller, overlapping set of mesh files and duplicated pulley names. | Use the curated `cad_stl/` package as the current reference set unless the team identifies a required newer file; compare hashes before replacing anything. |

## 🔒 Data and model handling

The candidate recording archive contains subject-labeled directories and raw EMG data. The new repository ignores `data/raw/`; the archive and raw recordings have not been copied or committed. Trained participant-specific model files remain outside the repository until permissions and the intended release are reviewed. This inventory does not establish consent, ethics approval, ownership, or de-identification.

## 🧱 Missing mechanical source

The current STL package does not include a parametric CAD source. A targeted search of the available project and Downloads folders found no `.f3d`, `.step`, `.stp`, `.FCStd`, `.scad`, or `.3mf` source file. The search was limited to those locations and formats; the team may provide another CAD source location.

