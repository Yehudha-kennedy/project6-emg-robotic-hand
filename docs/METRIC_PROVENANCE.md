# Metric provenance

The [CSV register](../results/metrics/R4_MASTER_METRICS.csv) and [JSON register](../results/metrics/R4_MASTER_METRICS.json) contain 11,271 aligned values. The [evidence register](R4_EVIDENCE_REGISTER.csv) links numerical series and supporting records to their scope. Results in the register use the recorded units. Classification fractions use a 0 to 1 scale. Display values use percentage units when indicated. Missing denominators and inapplicable uncertainty fields remain empty.

The git_commit field points to **9767fdd71efd5c469ef70a24cb5b9edd7ba202a1**, the R4 scientific measurement snapshot. Its inputs derive from **9bc2d076c7a7643e276cfe58736b4f31a69ca6d2**. The reporting code in **97083f3** creates the publication tables, rounded macros, README and both registers from that snapshot. Commit names describe provenance of the released data. They are not automatic attestations for a changed run. For a new study preserve its own code and input revision before issuing a new register.

| Question | Primary result files under results/metrics | Interpretation |
|---|---|---|
| Which observations were eligible? | dataset_inventory, source_alignment, exclusion_log, dataset_quality | Source hashes, signal time base, dropped sources and disjoint cut ranges. See data/manifests/dataset_manifest.csv. |
| What was reproduced? | reproduction_results, reproduction_checks.json, r3_recheck, historical_screen | Within-file centroid, LDA grouped by recording, P2 v2 frozen on R06 and R3 linear model are separate protocols. |
| How well do gestures separate? | classification_metrics, per_class_metrics, fold_metrics, confusion_matrices, confidence_intervals, separability, feature_effects, class_distances | Match model, participant code, task, protocol and variant. Seven actions evaluated on P1 and P2 yield 104/168 and 85/168 correct. Macro recall equals balanced accuracy. Equal per-class support also makes weighted and macro F1 equal. |
| What affects performance? | ablation, processing_sensitivity, model_comparison, coverage_accuracy, pareto | Controlled pipeline changes with fixed source grouping. Time-dependent Pareto membership can change with the host. |
| What was observed in separate sessions? | independent_session_metrics, telemetry_calibration, telemetry_fields, telemetry_state_statistics, telemetry_phase_statistics, telemetry_transitions | Aggregate coded states, never a new supervised test. Time is attributed to a state until the next timestamp. |
| What could the controller do in replay? | controller_tests, controller_latency, controller_reliability, robustness_metrics, failure_modes | Reference replay R01–R06 uses cue windows with correct and no contrary commands. Latency is conditional on a successful cue. Software perturbations use seed 4107. Low-SNR and early challenges are separate. |
| How large is the compiled application? | firmware_builds, flash_ram_benchmarks, memory_sections, stack_frames | Cross-compilation and static sections. Compiler records are in benchmarks/memory. |
| How costly is prediction? | model_memory, computational_complexity, latency_benchmarks, controller_timing, throughput | Hypothetical numeric export, serialized host objects, operation counts and measured host timing are different metrics. |
| How was energy estimated? | power_model_parameters, power_scenarios, energy_estimates, energy_sensitivity | A 3.3 V logic subtotal uses reference IC current. Servo scenarios use a different 4.8 V comparator. Motor idle, travel under load, losses and actual battery life remain unmeasured. |
| What does the mechanical evidence permit? | mesh_geometry, photo_bends, command_geometry | Mesh dimensions assume millimeters. Angles are planar projections. Neither commanded positions nor geometric scenarios measure force. |

## Consistency checks

The report stage emits seven data tables and a macro file. It separates transfer accuracy by target code, the frozen same-code holdout, the two-class personalized task and the historical rest-inclusive benchmark. Figures use the corresponding source exports. The claims concerning earlier costs, design choices, reference parts and original photographs are documented separately. Raw values have more precision than printed tables.

The R4 test suite recomputes held-out counts, checks hashes and grouped splits, verifies publication macros against the metric register and checks key README values. A repeat run reproduced all scientific predictions. Absolute wall and CPU times are host observations. Every replay rate uses its specified denominator. Neurophysiological interpretation, ecological validity and between-person generalization remain distinct from computational reproducibility.
