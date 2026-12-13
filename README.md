# Two-channel surface EMG control of a printed robotic hand

**Isaac M. Gavilanes-Chavez · Ethan Aaron Guevara Lopez · Yehudhah Kennedy Rodriguez Moran**

Yachay Tech University, Ecuador · Biomechanics of Gait

[Institutional paper](articulo/EMG_Articulo_R4/manuscrito/EMG_Robotic_Hand_Manuscript_R4.pdf) · [Supplement](articulo/EMG_Articulo_R4/manuscrito/Supplementary_Material_R4.pdf) · [Metrics](results/metrics/R4_MASTER_METRICS.csv) · [Reproduction guide](docs/Reproducibility_Report_R4.md) · [Validation](docs/FINAL_QA_REPORT.md)

![Original palm and servo-side photographs](articulo/EMG_Articulo_R4/manuscrito/figures/original/fig05_assembled_prototype.png)

## Research question

Which actions can two forearm recording sites distinguish when the recording changes? This course prototype links surface electromyography (sEMG) to five tendon-driven digits. R4 traces the original data to individual cues, compares classifiers on identical held-out recordings, tests command logic in software, and measures compiled firmware resources. The physical evidence consists of the documented assembly, projected postures and team-reported demonstrations.

## Hardware and signal path

Two AD8232 front ends feed GPIO34 and GPIO35 of a classic ESP32. Five servo signals target the thumb through little finger. Nylon tendons couple printed segments. The mechanical inventory covers 23 primary meshes and two alternatives. The original USD 70.84 bill of materials and the partial replacement estimate in [REPORTE.md](REPORTE.md) use different baskets.

![Historical LED controller architecture with calibration and programmed poses](articulo/EMG_Articulo_R4/manuscrito/figures/original/fig02_system_architecture.png)

The diagram describes the LED implementation with four active gestures. The later binary controller uses different inputs for lead-off detection and a different thumb mapping. Both use a nominal 1 kHz digital path with a 65–150 Hz band-pass and 60/120 Hz rejection. The LED program smooths rectified samples. The updated controller uses an adaptive RMS threshold by default. Its 10 ms decision interval is distinct from the time between a cue and an accepted order. See the [firmware audit](docs/R4_AUDIT.md) and [original control notes](docs/CONTROL.md).

### Documented module connections

[![Historical ESP32, two AD8232 modules, servo outputs and LED assignments](hardware/wiring/fig03_electronic_architecture.jpeg)](hardware/wiring/fig03_electronic_architecture.jpeg)

Figure 3 shows the historical calibration indicators. The two binary sketches reuse GPIO32, GPIO33 and GPIO26 for lead-off inputs. The [pin comparison](hardware/wiring/README.md) also documents the extensor lead-off discrepancy between the firmware and the [editable KiCad records](hardware/kicad/README.md). Review the full-size image for its electrical warnings. Treat it as a historical record only. LED protection and patient isolation have not been established.

## Data and validation

- Of 19 historical index entries, 14 contain data. Five files from 24 November enter a within-file historical analysis. One constant file contributes no predictions.
- Six selected December sources (three per reported participant) produced 24 cuts with **336 active trials**. Each cut has 14 trials. File hashes and all 672 source intervals were checked. An incomplete file and a low-amplitude file were excluded from training. See [selection details](results/metrics/exclusion_log.csv).
- Each personalized fold holds out all cuts from one source. The 20-feature offline pipeline filters forward and backward at 20–150 Hz with two notches and uses a 2.5 s active window plus preceding rest. Training folds alone determine scaling. Ten classifiers, two transfer directions, channel and feature ablations, window choices and an additional rest task are documented in [the evaluation protocol](docs/Experimental_Protocol_and_Metrics.md).
- The historical baseline reached **71/326** correct, 21.8% accuracy and 27.2% balanced accuracy. The archived frozen P2 v2 achieved 53.6% on R06. R06 belongs to the same participant code and later entered the full model.

## Personalized LDA results

Source-held-out trial metrics are percentages. Size counts a hypothetical float32 export including the scaler and one affine row per class. Host times are separate, batch-one median Python calls on full-task fits. These weights are absent from the controller firmware.

| Code | Task | Trials | Accuracy | BA | Macro F1 | Export B | Host µs |
|---|---|---:|---:|---:|---:|---:|---:|
| P1 | Fist/open | 48 | 97.9 | 97.9 | 97.9 | 328 | 238.70 |
| P1 | Four gestures | 96 | 93.8 | 93.8 | 93.7 | 496 | 232.45 |
| P1 | Five digits | 120 | 60.0 | 60.0 | 59.2 | 580 | 240.10 |
| P1 | Seven actions | 168 | 61.9 | 61.9 | 61.7 | 748 | 234.80 |
| P2 | Fist/open | 48 | 87.5 | 87.5 | 87.5 | 328 | 240.50 |
| P2 | Four gestures | 96 | 71.9 | 71.9 | 71.2 | 496 | 231.20 |
| P2 | Five digits | 120 | 59.2 | 59.2 | 58.7 | 580 | 233.30 |
| P2 | Seven actions | 168 | 50.6 | 50.6 | 50.3 | 748 | 230.25 |

With the other participant as the sole training source, seven-action BA was 35.7% for P1 and 25.6% for P2. Dependence within recordings and the small number of people limit generalization. Shared recruitment, deep sources, electrode displacement, co-contraction and tendon coupling can contribute to overlap. Electrical crosstalk was not measured.

![Source-held-out seven-class model and representation comparisons](results/figures/classification/models.png)

## Firmware resources and controller events

Cross-compilation used Arduino CLI 1.6.0, ESP32 core 3.2.1 and ESP32Servo 3.0.8. Values are bytes for a generic ESP32 build with a 1,310,720-byte application partition. Static data excludes runtime heap and peak stack.

| Image | Application Flash | Static RAM | BIN length |
|---|---:|---:|---:|
| Acquisition | 303610 | 20784 | 303760 |
| D3 | 302890 | 20744 | 303040 |
| LED | 328510 | 21880 | 328656 |
| Binary | 326574 | 21640 | 326720 |
| Updated* | 331582 | 30424 | 331728 |

The asterisk identifies a separate build with the local constant EPS renamed to resolve a macro conflict. The unchanged sketch fails on this toolchain. [Build evidence](benchmarks/memory/README.md) includes the unsuccessful attempt.

The updated controller issued a matching order without a contrary order in 60/72 cued windows during [offline replay](benchmarks/latency/README.md). Restricting scoring to cues after the final calibration example gave 57/67. Median cue-to-order time was 1.315 s among successful cues. The rest rate was 0.35 orders/min. No servo motion, grip force or on-device execution delay was measured by replay.

## Separate sessions and energy

Five [private controller logs](docs/INDEPENDENT_SESSION_EVALUATION.md) contain 9841 rows spanning 493.75 s at approximately 20 Hz. Enabled commands occupy 3.50 s. There are no independent intention labels or compatible raw inputs for a frozen LDA test.

The [power model](benchmarks/energy/README.md) gives 0.100–0.226 W and 6.01–13.53 J/min for the powered 240 MHz chip and two front-end ICs under the stated reference conditions. Motors and board auxiliaries are excluded. A separate comparative servo scenario illustrates load sensitivity. Prototype energy per gesture, battery life and target inference time remain unknown.

## Repository map

| Directory | Contents |
|---|---|
| [articulo](articulo) | R3 archive, R4 institutional source, figures, article and supplement |
| [datos](datos) and [manifests](data/manifests) | Existing waveforms, source-to-cut maps, inclusion criteria and hashes |
| [src](src) and [modelos](modelos) | Original estimators, feature definitions and published snapshots |
| [adquisicion](adquisicion), [firmware](firmware), [control](control) | Acquisition, LED, binary and adaptive implementations and test harnesses |
| [hardware](hardware), [cad_stl](cad_stl) | KiCad and mechanical design records |
| [scripts](scripts), [benchmarks](benchmarks), [tests](tests) | Local R4 entry points and checks |
| [results](results), [docs](docs) | Held-out predictions, aggregate metrics, figures, protocols and evidence register |

## Local installation and reproduction

Use Python 3.12 for the analysis environment. The historical R3 cross-check requires CPU PyTorch. The C++ replay uses a separate Linux environment. No board connection is needed.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.\scripts\reproduce_r4.ps1 test
.\scripts\reproduce_r4.ps1 all
```

On Linux, run `python scripts/reproduce_r4.py all` in the configured environment. The default workflow uses the released aggregate telemetry when the private archive is absent. For a narrower run use a stage such as `python scripts/reproduce_r4.py classify`. The stage runner creates local feature caches as needed. Run all stages only after configuring [Linux build tools](benchmarks/memory/README.md), [replay](benchmarks/latency/README.md) and [TeX](articulo/EMG_Articulo_R4/manuscrito/README_COMPILE.md).

```bash
python scripts/reproduce_r4.py firmware
python scripts/reproduce_r4.py paper
python scripts/reproduce_r4.py package
```

The first command compiles only. The second builds both publications locally. The third creates the editable ZIP under build/r4, extracts it, recompiles both documents and compares all rendered pages. The original Spanish [training and acquisition guide](https://github.com/Yehudha-kennedy/project6-emg-robotic-hand/blob/9bc2d076c7a7643e276cfe58736b4f31a69ca6d2/README.md) remains available.

## Availability, citation and attribution

Cite the three authors in the order above, the R4 paper title and the exact repository revision used. See [CITATION.cff](CITATION.cff). This is a course research prototype. Clinical use and human electrical safety have not been validated.

[Owner-reported permissions](docs/DATA_RELEASE.md) concern the existing public recordings, metadata and supplied model parameters. They grant no blanket data-reuse license. Private telemetry and new participant-specific fits stay local. Public CI skips signal processing. The [MIT license](LICENSE) covers owner-held code and the specified alternate meshes. The 23 primary InMoov-derived designs retain Gaël Langevin's CC BY-NC 3.0 attribution. See [third-party notices](docs/THIRD_PARTY_NOTICES.md) and [figure provenance](articulo/EMG_Articulo_R4/manuscrito/figures/original/FIGURE_PROVENANCE.md).
