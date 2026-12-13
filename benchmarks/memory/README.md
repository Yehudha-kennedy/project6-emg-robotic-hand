# ESP32 application images

Use Linux or WSL2. Install Arduino CLI 1.6.0 as ~/emg-r4/arduino-cli, or set R4_ARDUINO to a clean tool directory. The following setup downloads tools only.

```bash
export R4_ARDUINO="$HOME/emg-r4"
export ARDUINO_DIRECTORIES_DATA="$R4_ARDUINO/data"
export ARDUINO_DIRECTORIES_USER="$R4_ARDUINO/user"
export ARDUINO_BOARD_MANAGER_ADDITIONAL_URLS=https://espressif.github.io/arduino-esp32/package_esp32_index.json
"$R4_ARDUINO/arduino-cli" core update-index
"$R4_ARDUINO/arduino-cli" core install esp32:esp32@3.2.1
"$R4_ARDUINO/arduino-cli" lib install ESP32Servo@3.0.8
python3 benchmarks/memory/build.py
```

The verified Linux x86_64 CLI tarball SHA-256 is 321ee249f44c78053234fec0f36101092bc6021bf24939e15e0cc2449c5ed250. The build uses the generic classic ESP32, default 4 MB partition table and 240 MHz setting. This is a compatible target. A historical binary or physical board variant cannot be identified. Source SHA values describe the checked-out files. A copied header in updated_compat substitutes EMG_RATIO_EPS for EPS because the Xtensa special register header defines EPS. Its 0.05 constant, arithmetic and control flow are unchanged. The failed original build is retained. No upload command runs.

The log excerpts, ELF sections, symbol listing extracts and stack frames accompany the script. Full logs, ELF, BIN, MAP, nm and compiler .su files stay under the local tool directory. Binary hashes refer to this run. Build dates, paths, caching and toolchains can affect binaries. Code plus rodata alone is not the CLI app statistic. The script independently sums the core recipe sections and checks the reported bytes. Stack frames exclude callees, nested calls, interrupt frames and heap usage. Subtractions from acquisition compare entire images. No flash delta isolates LDA, which is absent from every image.
