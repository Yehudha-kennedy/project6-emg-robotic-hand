# Firmware

Two candidate sources are now stored under `esp32/`: the D3/V3 two-channel acquisition sketch and the `Mano_EMG_Original_LEDS` hand-control sketch. They are separate functions and have not been integrated into one validated system. Each final version must identify its board, dependencies, pin map, sampling configuration, signal-processing steps, control states, home behavior, emergency-stop behavior, and build command.

The hand-control sketch uses its own calibration-based discrete gesture classifier. It does not load the Python LDA model, and the sketch alone does not demonstrate proportional grip aperture, MVC normalization, or physical safety. See the candidate READMEs and [asset inventory](../docs/ASSET_INVENTORY.md). The copied source has not been compiled or validated on hardware in this repository.

