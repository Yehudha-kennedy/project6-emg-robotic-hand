# R4 source audit

Base `9bc2d076c7a7643e276cfe58736b4f31a69ca6d2` was a clean checkout of public main. Earlier commits 662a797 (balanced cuts), ae7201b (numbering), 741fa5b (release boundaries) and 9bc2d07 (R3) remain intact. The new branch is research/manuscript-r4. The supplied PDF and master request define this revision. No separate proposal was identified.

| Evidence | Scope and reconciliation |
|---|---|
| Supplied PDF pp. 6–9 | Five November 24 files include one flat trace. Classification is nearest centroid within each source, two features per channel, rest included. The November 16 file falls outside this defined set. |
| datos/archivo_completo, bloques, grabaciones and submuestras_equilibradas | 19 index entries include five empty records already absent. December has six selected sources, one short file and a quality exclusion. The copies, 18 blocks and 24 cuts do not create additional recordings. Participant assignments follow current folders and index. The earlier export says no_confirmado. Neither source authenticates identity. |
| src/rasgos_emg.py, entrenar_modelo.py, validar_modelo.py | Offline zero-phase 20–150 Hz with 60/120 Hz notches, 20 features. The crudo branch standardizes within each training fold. The alternative full-session normalization observes held-out covariates and is excluded from the benchmark. R06 already appears in the final model. Only the older P2 v2 snapshot can treat it as unseen. |
| R3 reproducibilidad/evaluate.py | Four rounded features and a linear Torch model with three split protocols. Separate from the PDF centroid and the LDA JSON weights. The blank repeatability worksheet provides no outcomes. |
| adquisicion/arduino and firmware/esp32/acquisition | Original analog millivolts versus later D3 frame with raw codes, skew, CRC and deadlines. Columns in saved waveforms cannot substantiate D3 diagnostics. |
| firmware/esp32/hand_control | Four active poses plus rest and ambiguity, 65–150 Hz, rectified EMA, three cycles plus three thumb contractions. Nominal 109 s after initial wait. Figure 2 belongs to this design. |
| control/arduino | Earlier binary EMA sketch and new RMS or MAV adaptive controller. New firmware has lead-off inputs, different thumb polarity and three contractions per direction. Replay uses two each with retries. GPIO32, 33 and 26 have different functions across variants. KiCad baseline and alternate_no_lo are design records, not as-built verification. |
| Supplied PDF and REPORTE.md sec. 3 | USD 70.84 historical BOM, USD 69.82 conditional on electrodes. USD 70.76–78.26 partial replacement range versus USD 0 out of pocket. Different baskets. 120 degree firmware excursion differs from the 180 degree hypothetical calculation. The shaft cavity does not fix the winding radius. |
| cad_stl, mechanical, hardware | Inspect 23 primary and two alternate meshes. Inventory estimates and planar photographs cannot establish actual load, grasp force or range. Historical docs requesting photos predate manuscript evidence. |
| docs/DATA_RELEASE.md, LICENSE, docs/THIRD_PARTY_NOTICES.md | Owner reports consent for existing published signals, metadata and LDA parameters. No additional data licence or ethics determination follows. Preserve InMoov attribution and CC BY-NC 3.0 scope. Private telemetry stays outside Git, published results use coded summaries. |
| .github/workflows/modelo.yml | Public branch skips checkout and training. No new hosted signal processing. Independent local environments isolate the original workflow, host tests and Arduino builds. |

The [Figure 3 review](../hardware/wiring/README.md) separates the historical LED state prompts from the two binary programs and documents the GPIO27 versus GPIO26 extensor lead-off conflict. Both KiCad sources and the R3 schematic image are unchanged.

Quantitative checks are in results/metrics and data/manifests. R3, trained files, source CSVs, schematics, firmware and CAD are read-only inputs throughout.
