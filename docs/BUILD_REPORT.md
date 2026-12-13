# Build and publication report

## ESP32

The build used Arduino CLI 1.6.0, esp32:esp32:esp32 core 3.2.1, ESP32Servo 3.0.8 and Xtensa GCC 14.2.0 under Ubuntu 22.04 in WSL2. The target is the generic 240 MHz ESP32, with the default 4 MB flash layout, a 1,310,720-byte application partition and a 327,680-byte static data budget. [Build commands](../benchmarks/memory/README.md) and the [machine record](../results/metrics/firmware_builds.csv) preserve parameters and individual outcomes.

| Variant | Outcome | Application Flash, B | Static RAM, B | BIN, B |
|---|---|---:|---:|---:|
| Acquisition | Success | 303610 | 20784 | 303760 |
| D3 | Success | 302890 | 20744 | 303040 |
| Historical LED | Success | 328510 | 21880 | 328656 |
| Binary | Success | 326574 | 21640 | 326720 |
| Updated, unchanged | Failed on EPS macro conflict | — | — | — |
| Updated, isolated compatibility copy | Success | 331582 | 30424 | 331728 |

The Xtensa header defines EPS. The build script only replaces the conflicting identifier with EMG_RATIO_EPS in a staging copy. Firmware in the repository was left intact. Application and static RAM values were checked against the toolchain section recipe. BIN lengths include container overhead. Stack-usage files report individual functions. No dynamic high-water mark, worst-case interrupt bound, measured power, calibrated servo travel, physical timing or deployability is implied. Firmware carries no offline LDA parameters. The target binaries were not uploaded.

The native Windows executables were blocked by application control. Local WSL2 provided the C++ test environment and Arduino toolchain. No protection settings were changed. The local C++ replay used g++ 11.4.0 at -O2. See [timing and stress tests](../benchmarks/latency/README.md).

## Publications

MiKTeX-pdfTeX 4.27 (MiKTeX 26.5) built the 12-page institutional paper and the eight-page supplement. The wrapper and page artwork are from R3. Run the following in a checkout with the documented dependencies.

```bash
python scripts/reproduce_r4.py paper
python scripts/reproduce_r4.py test
python scripts/reproduce_r4.py package
```

The publication stage copies sources into a new directory, runs pdfLaTeX, BibTeX and two more pdfLaTeX passes on institutional.tex, then two passes on supplement.tex. The package stage repeats that sequence from an isolated extraction. No private data files, build cache or research Python environment are needed to typeset the extracted project. Its README_COMPILE.md provides the exact TeX commands.

The clean build checked the archive CRC, TeX and BibTeX diagnostics, 23 bibliography entries, A4 page geometry, all captions, original image objects, raw Figure 3 JPEG hash, complete page artwork and text bounds. Each rendered RGB page matched the corresponding delivered one. Equality is measured on rendered output, since dates and PDF identifiers can change.

| Delivered file | SHA-256 of this release |
|---|---|
| EMG_Robotic_Hand_Manuscript_R4.pdf | `2ee1a0531ab1f833b6d84c642c40939a49c922ed1496c2fbdd3f36c979bbf248` |
| Supplementary_Material_R4.pdf | `e7dcf2a69e814b542116c33665594541b91679e244c75670b22263d0e3f28ab7` |
| EMG_Robotic_Hand_Manuscript_R4_LaTeX.zip | `bd6a5c2e8dcc29ce845160bd1e251ed3b931923bc7f4bf46679e0d1d519801c6` |
| Figure 3 JPEG | `6e63c9a6e5904ee5274c9cf446a86764d20490bb49c9e07d8698219b82b8ce55` |

The archive digest identifies the delivered copy. Recreating the ZIP changes timestamps. The source image digest is also checked against the embedded DCT stream.
