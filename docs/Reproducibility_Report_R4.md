# Reproduction record

R4 started from public commit 9bc2d076c7a7643e276cfe58736b4f31a69ca6d2. The branch research/manuscript-r4 preserves original sources. All analysis and compilation ran locally. No firmware upload took place. Python package versions, CPU, platform and thread counts appear in results/metrics/host_environment.json. ESP32 parameters and CLI commands are in build_environment.json and firmware_builds.csv. The source snapshots and metrics commits are recorded in the change report and master register. Use seed 4107 for fixed comparisons and replay perturbations. The R3 comparator retains its own fold-index seeds.

## Installation

Use Python 3.12.10 and the root requirements file. Install CPU torch 2.9.1 from the PyTorch CPU index as described in the README. The TeX environment needs IEEEtran, BibTeX and the packages listed in the editable project. For the default Windows run, configure Ubuntu 22.04 under WSL2 with g++ and a Python 3.10 environment at ~/emg-r4/venv. The Linux commands are also usable in a native Linux session.

```bash
python3 -m venv ~/emg-r4/venv
~/emg-r4/venv/bin/pip install pandas==2.3.3 numpy==2.2.6 matplotlib==3.10.8
```

The Arduino CLI and core setup is in benchmarks/memory/README.md. Use the dedicated tool directory for isolated copies. The CLI binary and Arduino packages are external dependencies. The Linux toolchain is also used for the sketch tests. The Windows application control policy rejected the newly built native test executable and Windows CLI. Local WSL2 builds and tests succeeded without changing that policy.

## Execution

Run `python scripts/reproduce_r4.py all` or `.\scripts\reproduce_r4.ps1 all` from the repository root. Stages are also selectable by name. The wrapper uses .venv when present. All intermediate caches, re-fits and the copy of R3 used for PDF-log validation go into ignored build/r4.

| Stage | What executes |
|---|---|
| inventory | Hash originals and derivatives, verify all mapped intervals and generate quality and signal summaries. |
| historical | Recreate the PDF centroid. Run the original LDA trainer, frozen validator, quality report, binary simulation, and a copied R3 analysis and verification. The mirror rebuild supplies the missing legacy TeX logs. |
| features | Create local feature matrices, partitions for sensitivity analysis and descriptive PCA. |
| classify | Fixed model and source splits, per-class scores, aggregate matrices and held-out predictions. |
| telemetry | Pass --archive with the private archive path for local recomputation. Without it, all uses the aggregate files and identifies the skipped private step. |
| engineering | Recompute frequency response, mesh geometry, pivot angles and power calculations. |
| trace_kicad | Trace both flat source drawings to global labels and export the pin audit in hardware/wiring. |\n| firmware | Execute benchmarks/memory/build.py using the configured local toolchain. |
| replay | Execute original C++ and Python control driver and additional replay cases. |
| latency | Repeat local timing, model storage and two-objective comparisons. Timing will vary. |
| plots | Export vector PDFs to the manuscript tree and PNG/SVG to results/figures. |
| report | Generate the CSV and JSON register, evidence index, README, tables and macros. |
| paper | Compile institutional.tex and supplement.tex through the local publication script. |
| test | Run pytest against the delivered data, predictions, manuscript sources, figures and builds. |
| package | Create the two primary files and independent clean-directory compilation proof under build/r4. |

The separate recovery command is `python scripts/originals.py PATH_TO_REFERENCE_PDF`. It verifies the source image objects against R3. The command also checks the SHA-256 of the supplied R4 diagram in hardware/wiring and copies its bytes into the paper. The previous KiCad PNG stays archived. Original figures are already tracked. The standard run needs neither private input. A raw archive must remain outside the checkout. Timing, compiler timestamps, rendered files and operating-system-specific line endings may vary. Stable checks concern the scientific results, numeric agreement and grouping integrity.

The legacy scripts' archived term “external” denotes a same-code source holdout here. Inference costs belong to the host. Model weights are excluded from the new release. The article and supplement can compile without the experimental pipeline.
