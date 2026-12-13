# Working with the EMG hand repository

Keep R3, source recordings, original weights, KiCad and historical firmware intact. Use isolated build copies for toolchain compatibility. Consult docs/DATA_RELEASE.md and docs/THIRD_PARTY_NOTICES.md before changing publication scope. No participant processing in public CI. Private telemetry and derived weights belong outside version control.

Run python scripts/reproduce_r4.py test for local checks. Use the stages in docs/Reproducibility_Report_R4.md to regenerate results. Edit scripts/README.template.md before regenerating the report. Use institutional.tex for the R4 article. Keep all cuts and paired windows of a source together. Distinguish recording, replay, host timing, static builds, analytical estimates and physical observations in any result.
