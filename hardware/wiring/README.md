# Figure 3 · Historical module connections

[Open the complete 1448 × 1086 diagram](fig03_electronic_architecture.jpeg)

![Author-supplied REV 03 diagram of the historical LED controller](fig03_electronic_architecture.jpeg)

**Document review only.** The image is the submitted LYOUT.jpeg, SHA-256 `6e63c9a6e5904ee5274c9cf446a86764d20490bb49c9e07d8698219b82b8ce55`. Its module drawings and reference designators are illustrative. No electrical certification, physical continuity test, PCB release or clearance for human connection follows from this review. Retain both warnings. Bare LEDs require verified current limiting. Do not energize the depicted circuit or connect it to a person on the basis of this diagram.

## What the records establish

Sources include the [historical LED sketch](../../firmware/esp32/hand_control/Mano_EMG_Original_LEDS.ino), [binary sketch](../../control/arduino/mano_abrir_cerrar/mano_abrir_cerrar.ino), [updated controller](../../control/arduino/mano_emg_control/mano_emg_control.ino), [acquisition sketch](../../adquisicion/arduino/emg_grabar/emg_grabar.ino), [D3](../../firmware/esp32/acquisition/emg_grabar_v3.ino), [team account](../../REPORTE.md), [BOM](../BOM.csv) and [two KiCad variants](../kicad/README.md).

| Diagram feature | Comparison and limits |
|---|---|
| U1, U2 and U3 | REV 03 uses U1 for the controller and U2/U3 for the sensors. Both KiCad files call the controller U2 and model the front ends as generic connectors. The 38-pin drawing fits a classic DevKitC reference pinout. The board revision and module variants remain unconfirmed. |
| Sensor paths | Nominal flexor/volar OUT → GPIO34 (ADC1 channel 6), extensor/dorsal OUT → GPIO35 (channel 7). Acquisition order, controller arrays, both KiCad OUT nets and the team report agree. Calibration can assign functional roles by measured response. Historical electrode placement cannot be inferred from pin order. See the [Espressif header tables](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html). |
| M1 through M5 | Thumb 23, index 22, middle 21, ring 19 and little 18 match all three sketches and both design records. Generic KiCad first-pin identifiers include PWC, PWD and PWM. The net labels establish the GPIO correspondence. The family is reported as SG90, with SG90N in the earlier manuscript. The fitted suffix and performance are unverified. |
| PWM | All three control sketches request 50 Hz and pass 500 and 2400 µs as attachment bounds. These parameters do not measure delivered pulse widths, shaft range or response time. The updated controller changes thumb target polarity relative to the LED program. |
| D1 through D5 | Rest 32, fist 33, open 26, middle 27 and thumb 14 agree with PIN_LEDS and state indices 0 through 4. These are calibration prompts. All illuminate on successful completion. The code does not continuously display the classification on the LEDs. Neither KiCad variant contains this LED network. LED color, count as installed and the stated absence of resistors are unverified. |
| LO and SDN | The supplied diagram marks LO± and SDN unused. The LED firmware does not sample LO. The alternate schematic omits LO labels. Both binary sketches assign LO inputs. The variant table below records the conflict. |
| BOOT | The historical program starts automatically and reads GPIO0 with an internal pull-up for a stop or abort. The external pad can be unused in the illustration while an onboard button acts on the pin. The board's boot function at reset differs from the software input at runtime. Presence and operation on the actual assembly remain unverified. Software stop does not disconnect the motor rail. |
| Rails and ground | Both drawings carry VCC_3V3 to sensor headers, VCC_5V to five servo headers and GND_COMUN across the controller, sensors and actuator supply. The source is a 5 V simulation symbol in KiCad. The team reports 5 V for the servos. J1, regulation, separate USB power, actual common return, current capacity and isolation are not confirmed by measurements. Common ground provides no evidence of protective isolation. |
| Electrode leads | Each module shows RA, LA and RL. RA and LA denote the differential sensing pair. RL denotes a driven reference, separate from circuit ground. The [AD8232 data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ad8232.pdf) describes the right-leg drive amplifier. The generic KiCad connectors do not establish patient-side cable polarity, color, placement or reference implementation. |
| Warnings | The original design notes and red warnings remain visible. Current limiting, isolation, leakage and institutional review require independent assessment. An illustration or firmware check cannot resolve them. |

## Why these configurations must remain separate

| GPIO | Historical LED / Figure 3 | Baseline KiCad | Alternate no LO | Both binary sketches |
|---|---|---|---|---|
| 32 | Rest | FLX_LO+ | No LO label | Flexor LO+ |
| 33 | Fist | FLX_LO− | No LO label | Flexor LO− |
| 25 | Unused | EXT_LO+ | No LO label | Extensor LO+ |
| 26 | Open | No LO label | No LO label | Extensor LO− |
| 27 | Middle | **EXT_LO−** | No LO label | No LO input |
| 14 | Thumb | No LED label | No LED label | No LO input |

The baseline routes EXT_LO− to **GPIO27**. Both binary programs read **GPIO26**. The diagram documents the LED configuration and does not resolve this difference. Do not combine the assignments. The R3 [archived schematic](../../articulo/EMG_Articulo_R4/manuscrito/figures/original/fig03_kicad_schematic.png) and both editable source drawings remain unchanged.

## Reproduce the pin trace

Run `python scripts/trace_kicad.py` from the repository root. The [pin trace](kicad_pin_trace.csv) walks wire endpoints from the embedded library pins, including mirrored connectors, to all 40 and 32 global labels in the two flat drawings. Three coincident controller ground pins give 42 and 34 pin rows respectively. The script is specific to these drawings and checks its orientation assumptions. It does not perform ERC. The prior report of 31 ERC errors and seven warnings has not been independently reproduced. No PCB file was present.
