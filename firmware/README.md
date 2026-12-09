# Firmware candidates

The firmware that produced the included CSV files is [`../adquisicion/arduino/emg_grabar/emg_grabar.ino`](../adquisicion/arduino/emg_grabar/emg_grabar.ino), used with the Python capture interface under `adquisicion/python/`. It streams two AD8232 channels at a nominal 1 kHz over serial.

The hand-control sketch requested for this repository is [`../control/arduino/mano_abrir_cerrar/mano_abrir_cerrar.ino`](../control/arduino/mano_abrir_cerrar/mano_abrir_cerrar.ino). It applies calibration thresholds to open and close five servos; it does not load the LDA JSON. The separate [`Mano_EMG_Original_LEDS.ino`](esp32/hand_control/Mano_EMG_Original_LEDS.ino) is an alternative historical candidate. The D3/V3 acquisition sketch in `esp32/acquisition/` uses a different serial protocol and was not used to produce the included CSVs.

No sketch has been compiled, uploaded, or tested on a connected device in this repository. The hand-control sketch's BOOT routine detaches servo signals; it does not disconnect servo power and is not a verified emergency stop. Check all pins, supply separation, ground topology, and electrical safety against the actual hardware before any use.
