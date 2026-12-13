# Project asset inventory

_Local repository inventory. Copied sources, reproduced computations, and unverified claims are kept distinct._

## Scope

The user requested repository work only. No physical redesign, upload, or hardware operation was performed. The contents below came from the user-provided archives or local files identified as the same session; file-level hashes are recorded in `SOURCE_ARCHIVE_MANIFEST.csv` and `DATA_MANIFEST.csv`.

## Included sources and data

| Asset | Repository path | What is verified here | Remaining limit |
| --- | --- | --- | --- |
| KiCad | `hardware/kicad/` | Two editable `.kicad_sch` files and one `.kicad_pro`, copied byte-for-byte with source hashes | The original repository reports 31 ERC errors and 7 warnings; not rerun. No PCB. R4 adds an [author-supplied wiring diagram and pin review](../hardware/wiring/README.md). Physical connection and safety unverified. |
| Bill of materials | `hardware/BOM.csv` | Team-reported cash outlay of USD 0; dated Ecuadorian replacement-price references are recorded separately from actual spend | Actual component models, electrode/cable quantities, lab service costs, and the exact servo-supply current rating remain unconfirmed. |
| Main STL set and print | `cad_stl/` | 23 curated STL meshes and the package manifest; their SHA-256 hashes match the 23 meshes in EthanGL1 revision `77aea8f`. The team confirms the prototype has been printed. | Photo evidence and the actual printer/material/slicer settings, fit/assembly validation, parametric CAD, and provenance of any redesign remain pending. |
| Alternate STL variants | `cad_stl/variants/Mano_stl/` | Two content-distinct meshes from `Mano_stl.zip`; 13 other entries match the curated set by hash and the duplicate pulley was omitted | Repository owner confirms ownership and MIT licensing for the two retained variants; upstream revision remains unknown and physical fit is untested. |
| Primary training recordings | `datos/grabaciones/` | Muestras 1–24 equilibradas, 12 por participante seudonimizado; 336 attempts, 2,352,000 rows, approximately 39.2 min. Four M samples map to each of six source recordings R01–R06. | The 24 samples map to six source recordings; they do not represent 24 people or independent sessions. The owner confirms written consent and course/institutional authorization for public release (2026-12-10); the file itself does not document ethics-committee status, course-edition provenance, or de-identification. |
| Complete source recording archive | `datos/archivo_completo/` | The 19-row annotated index and source `LEEME.md`; 14 non-empty source CSVs retained, five empty files omitted. The six complete P1/P2 recordings and the 21:17 exclusion match archived copies. | Team-provided mapping assigns early single-sensor tests to P3 and the 17:41 dual-sensor test to P1. The owner confirms publication permission; these historical assignments have not been independently verified and do not enter current models. |
| Excluded recording | `datos/excluidas/participante2/` | The 21:17 source file reproduces the reported quality row: median SNR 3.6 dB, 2/8 fist attempts ≥8 dB, and 0.6 s sustained fist | It is excluded from model training and block generation; exclusion was decided after inspecting the data. |
| Recording blocks | `datos/bloques/` | 18 partitions regenerated from the six archived complete sources; `indice_bloques.csv` traces each to its source recording | These are repeated partitions of the same two participants, not independent subjects or validation sessions. |
| Balanced EMG sample manifests | `datos/submuestras_equilibradas/` | Three received package manifests retained; the project-facing README uses Muestra 1–Muestra 24 labels. All six source SHA-256 values match the archived complete sessions, and all 672 phase records match indexed original row ranges. | The source package labels participant IDs as unconfirmed; project P1/P2 mapping is by exact source-hash crosswalk. |
| LDA models | `modelos/` | Two final participant-specific JSON models trained on 12 samples per person, plus P2 v2 trained on R04–R05 and evaluated on archived R06 | Owner confirms permission to publish the derived parameters; they are participant-derived data and are excluded from the MIT licence. |
| Analysis pipeline | `src/` | Feature extraction, training, validation, quality, block splitting, figure generation, and offline firmware simulation | Classifier comparison and learning-curve source scripts were absent; their two supplied figures are not regenerated. No live device validation. |
| Acquisition and historical LED control | `adquisicion/`, `firmware/esp32/hand_control/` | The team confirms that the LED-control sketch was operating and the fingers moved while EMG was recorded. The six included CSVs contain two measured EMG channels and movement labels. | CSVs contain no synchronized servo state/angle, so physical actuation success is not countable from them. The claimed shared live run is recorded as team-confirmed; it is distinct from the new controller. |
| New criterion-3 firmware | `control/arduino/mano_emg_control/` | Full controller documented and verified in offline simulation | Not compiled/uploaded or tested on the physical hand; optional BOOT/Serial stop is software only and does not cut servo power. |
| GitHub Actions | `.github/workflows/modelo.yml` | Workflow retrains, compares model coefficients, evaluates frozen external validation, evaluates the controller simulation, writes result tables to the Actions summary, and stores tables/figures as an artifact | The public workflow skips all data-processing steps. A prior private run exists; separate authorization for future GitHub-hosted training remains unconfirmed. |
| Report and figures | `REPORTE.md`, `docs/figuras/` | Eight numbered tables, eight figures, and eleven scholarly references are present. Core metrics and four generated figures were reproduced locally; the STL cross-section figure was supplied by the team; photo slots for the prototype remain reserved. | Report remains a draft with authorship, formal ethics determination if applicable, safety, and team-verification items open; two exploratory figures lack source code, and measured joint DoF/ROM, moment arms, and grasp force remain missing. |
| Image prompts | `docs/prompts_chatgpt.md` | Prompts for a banner and a graphical summary are included | They are prompts only; no generated banner/infographic is claimed. |

## Local reproduction performed

- The two final participant LDA models were locally regenerated from Muestras 1–24, with the four samples associated with each source R grouped together. Current grouped cross-validation gives 61.9%/50.6% for seven movements and 97.9%/87.5% for fist versus opening (P1/P2).
- Frozen P2 v2, trained on the samples associated with R04–R05, yielded 53.6% balanced accuracy for seven movements and 87.5% for fist versus opening on the full archived R06 recording.
- The six-session quality table and the excluded 21:17 session's quality row reproduce the report values.
- The quality table and 18 block files continue to use the six full source recordings retained in the archive.
- Offline threshold-controller simulation reproduces the reported counts; it is not a physical hand-actuation result.
- The team reports that the historical LED controller moved the fingers during EMG recording; this confirms qualitative operation, not a scored physical success rate.

## Release boundary

The GitHub repository is public following the repository owner's confirmation of written consent and course/institutional authorization for signals, metadata, and model parameters on 2026-12-10. The inventory does not itself establish consent, ethics-committee approval, ownership, or de-identification; provenance limits for historical participant mappings remain documented above.

## Superseded candidate

The earlier `Modelo_IA_EMG_entrenado.zip` feature/training scripts were superseded in the working tree by the integrated `src/` pipeline from `mano-robotica-emg_1.zip`; they are not a second active training path. The older acquisition D3/V3 sketch remains a separately documented firmware candidate because it uses a different serial protocol.
