# Project asset inventory

_Local repository inventory. Copied sources, reproduced computations, and unverified claims are kept distinct._

## Scope

The user requested repository work only. No physical redesign, upload, or hardware operation was performed. The contents below came from the user-provided archives or local files identified as the same session; file-level hashes are recorded in `SOURCE_ARCHIVE_MANIFEST.csv` and `DATA_MANIFEST.csv`.

## Included sources and data

| Asset | Repository path | What is verified here | Remaining limit |
| --- | --- | --- | --- |
| KiCad | `hardware/kicad/` | Two editable `.kicad_sch` files and one `.kicad_pro`, copied byte-for-byte with source hashes | The original repository reports 31 ERC errors and 7 warnings; not rerun. No PCB or wiring export. Physical connection and safety unverified. |
| Bill of materials | `hardware/BOM.csv` | Team-reported cash outlay of USD 0; dated Ecuadorian replacement-price references are recorded separately from actual spend | Actual component models, electrode/cable quantities, lab service costs, and the exact servo-supply current rating remain unconfirmed. |
| Main STL set and print | `cad_stl/` | 23 curated STL meshes and the package manifest; their SHA-256 hashes match the 23 meshes in EthanGL1 revision `77aea8f`. The team confirms the prototype has been printed. | Photo evidence and the actual printer/material/slicer settings, fit/assembly validation, parametric CAD, and provenance of any redesign remain pending. |
| Alternate STL variants | `cad_stl/variants/Mano_stl/` | Two content-distinct meshes from `Mano_stl.zip`; 13 other entries match the curated set by hash and the duplicate pulley was omitted | Treat both as alternatives; dimensions, source revision, licence, and fit require review. |
| Training recordings | `datos/grabaciones/` | Six CSV sessions, three per pseudonymous participant; 336 movement attempts, 2,437,707 rows, approximately 40.6 min at the nominal 1 kHz | Consent, ethics, ownership, course-edition provenance, and public-release permissions are not established by file presence. |
| Historical recording archive | `datos/archivo_completo/` | The 19-row annotated index and source `LEEME.md`; 14 non-empty source CSVs are retained, with the five empty CSVs omitted from this repository copy. All 19 source MD5 values were checked against the preserved source folder. The six training files and 21:17 exclusion match their archive copies. | Team-provided mapping assigns the early single-sensor tests to P3 and the 17:41 dual-sensor test to P1. These tests do not enter the current pipeline; consent and mapping confirmation remain pending. |
| Excluded recording | `datos/excluidas/participante2/` | The 21:17 source file reproduces the reported quality row: median SNR 3.6 dB, 2/8 fist attempts ≥8 dB, and 0.6 s sustained fist | It is excluded from model training and block generation; exclusion was decided after inspecting the data. |
| Recording blocks | `datos/bloques/` | 18 consecutive partitions plus `indice_bloques.csv`; regenerating from the six included sessions reproduced all 18 CSVs and the index byte-for-byte | These are repeated partitions of the same two participants, not independent subjects or validation sessions. |
| LDA models | `modelos/` | Two participant-specific JSON models and the earlier frozen P2 model used for external validation | Derived participant data; repository must remain private until data permissions are confirmed. |
| Analysis pipeline | `src/` | Feature extraction, training, validation, quality, block splitting, figure generation, and offline firmware simulation | Classifier comparison and learning-curve source scripts were absent; their two supplied figures are not regenerated. No live device validation. |
| Acquisition and historical LED control | `adquisicion/`, `firmware/esp32/hand_control/` | The team confirms that the LED-control sketch was operating and the fingers moved while EMG was recorded. The six included CSVs contain two measured EMG channels and movement labels. | CSVs contain no synchronized servo state/angle, so physical actuation success is not countable from them. The claimed shared live run is recorded as team-confirmed; it is distinct from the new controller. |
| New criterion-3 firmware | `control/arduino/mano_emg_control/` | Full controller documented and verified in offline simulation | Not compiled/uploaded or tested on the physical hand; optional BOOT/Serial stop is software only and does not cut servo power. |
| GitHub Actions | `.github/workflows/modelo.yml` | Workflow retrains, compares model coefficients, evaluates frozen external validation, evaluates the controller simulation, writes result tables to the Actions summary, and stores tables/figures as an artifact | An earlier run passed on commit `4126bbd`; the new controller step has not had a hosted run. Confirm consent/data-use permission for GitHub-hosted processing before triggering it; keep the repository private. |
| Report and figures | `REPORTE.md`, `docs/figuras/` | Eight numbered tables, eight figures, and eleven scholarly references are present. Core metrics and four generated figures were reproduced locally; the STL cross-section figure was supplied by the team; photo slots for the prototype remain reserved. | Report remains a draft with author, consent, safety, and team placeholders; two exploratory figures lack source code, and measured joint DoF/ROM, moment arms, and grasp force remain missing. |
| Image prompts | `docs/prompts_chatgpt.md` | Prompts for a banner and a graphical summary are included | They are prompts only; no generated banner/infographic is claimed. |

## Local reproduction performed

- The two participant LDA model coefficient sets reproduced the committed JSON values within the pipeline's comparison tolerance.
- The frozen P2 validation reproduced 57.1% balanced accuracy for seven movements and 87.5% for fist versus opening on the third P2 session.
- The six-session quality table and the excluded 21:17 session's quality row reproduce the report values.
- The 18 block files and their index reproduce byte-for-byte from the six training recordings.
- Offline threshold-controller simulation reproduces the reported counts; it is not a physical hand-actuation result.
- The team reports that the historical LED controller moved the fingers during EMG recording; this confirms qualitative operation, not a scored physical success rate.

## Release boundary

The private GitHub repository contains the raw EMG archive and participant-specific model JSON files at the user's request. Do not make it public without documented participant permission and asset/license review. This inventory does not establish consent, ethics approval, ownership, or de-identification.

## Superseded candidate

The earlier `Modelo_IA_EMG_entrenado.zip` feature/training scripts were superseded in the working tree by the integrated `src/` pipeline from `mano-robotica-emg_1.zip`; they are not a second active training path. The older acquisition D3/V3 sketch remains a separately documented firmware candidate because it uses a different serial protocol.
