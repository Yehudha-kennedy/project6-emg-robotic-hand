# Model documentation

The canonical participant-specific LDA JSON models are in [`../modelos/`](../modelos/). The `modelos/` folder contains the two trained model files, the frozen P2 validation model, and a small `README.md` with an inference example. Model features, splitting, and limitations are documented in [`../REPORTE.md`](../REPORTE.md).

These are derived from human EMG data. The repository owner confirmed on 2026-12-10 that written participant consent and course/institutional authorization cover public sharing of the signals and trained parameters; see [`../docs/DATA_RELEASE.md`](../docs/DATA_RELEASE.md). The models are not covered by the root MIT license. In a public repository the GitHub Actions workflow skips data processing; hosted training remains a separate, unapproved use.
