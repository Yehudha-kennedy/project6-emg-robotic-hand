# D3/V3 two-channel acquisition candidate

_Source: D3/V3 firmware in the previous `EMG-Robotic-Hand-ESP32` repository. Copied byte-for-byte; SHA-256: `36a4d3e2fdb2641807e8a18ac8cf8e91e3c6237d14d9f149614e033738db641e`._

---

## 📋 Declared configuration

The sketch targets an ESP32-S Dev Module / ESP32-D0WD-V3, reads flexor and extensor AD8232 outputs on GPIO34 and GPIO35, and emits D3 frames containing sequence, device timestamp, raw ADC values, millivolts, channel skew, deadline misses, and CRC-16. The source configures 12-bit ADC conversion, a 1 kHz paired-sample target, and 921600 baud.

These are source configuration values, not measurements from a connected board. The previous repository documents compilation but no firmware upload or live sample-rate verification. This acquisition sketch does not control servos or read lead-off pins.

## 🔧 Reproduction record to complete

- [ ] Confirm exact board and ESP32 core version
- [ ] Record compile command and output for this path
- [ ] Record upload result and board identity
- [ ] Measure paired-channel sample rate, skew, dropped frames, ADC range, and clipping
- [ ] Document the wiring diagram after checking the physical connections

