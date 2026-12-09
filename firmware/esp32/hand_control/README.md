# Alternative hand-control candidate: Mano_EMG_Original_LEDS

_Source: `Mano_EMG_Original_LEDS.zip`, supplied by the user. The `.ino` file was copied byte-for-byte; SHA-256: `d28c9c476f9070bd906665fd7ec45edb6613674b817f6b1bdae92ee1d356d34f`._

---

## 📋 Source behavior

The sketch reads two configured AD8232 outputs, applies digital filtering and an envelope update, calibrates discrete gestures, and commands five servo outputs and five LEDs. Its classifier uses calibration samples and prototype-distance rules on the ESP32. It does not load the separate Python LDA JSON model.

## ⚠️ Course-fit and verification gaps

- It commands discrete poses; proportional grip-aperture control is not established.
- Its envelope is an exponentially smoothed rectified signal; a documented windowed RMS/MAV implementation is not established in this sketch.
- The source does not document MVC normalization using the course's required definition.
- The source does not prove physical latency, measured gesture accuracy, independent finger control, or actuator success.
- The stop routine detaches servo signals; it does not disconnect actuator power or establish a verified electrical emergency stop.
- This copied sketch has not been compiled or tested on hardware in the new repository.

Review its pin assignments against the actual board and approved wiring before any build. Do not treat the source as a validated safety design.

The current repository's named hand-control source is [`control/arduino/mano_abrir_cerrar/mano_abrir_cerrar.ino`](../../../control/arduino/mano_abrir_cerrar/mano_abrir_cerrar.ino). This LED sketch remains an alternative and does not load the participant-specific LDA models either.

