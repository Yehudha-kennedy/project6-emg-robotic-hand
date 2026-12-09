# LDA EMG analysis candidate

_Scripts copied from `Modelo_IA_EMG_entrenado.zip`; participant recordings and model JSON weights are not included._

SHA-256: `entrenar_persona.py` — `c3a78e2f5e6f16a4e58f6a23b2e12751e0d41b8a3f8b6ef4d6a97f22861c3c74`; `rasgos_emg.py` — `37cc66ae4a4a6f11a15db102a21e3c99b1edc88dd3038a5f32be073f77cfe2b3`; `validar_modelo.py` — `487f48d7b96b0d0c3f68ece714f49d099ad648691d3a1c558931cb4a842ad616`; `requirements.txt` — `97eac9781c1b5355098a0c8dcf8b156c2ca425cb5f6d92432f19e46578ee5045`.

---

## 📋 Pipeline

`rasgos_emg.py` reads the OWO dual-channel CSV schema, filters both channels, extracts 20 time/frequency-domain features per attempt, and defines both raw and per-session-normalized features. `entrenar_persona.py` trains subject-specific LDA models and estimates performance by leaving one recording session out. `validar_modelo.py` applies a frozen JSON model to new recordings and produces a confusion-matrix plot.

The source bundle README describes two subjects, six recordings, and 336 attempts. It also says the four-gesture set was selected using one subject's data from ten combinations, making that subject's four-gesture result exploratory and optimistic. These are source-bundle claims; they have not been independently reproduced here.

## ⚠️ Evidence boundary

The scripts evaluate EMG gesture classification. They do not measure the course's five-minute rest false-activation outcome or physical hand-actuation success. Their output does not establish that the ESP32 control sketch uses the trained LDA weights. The per-session-normalized variant uses statistics from the evaluation recording and must be reported separately from the raw, frozen model.

Run only after the approved data are placed in a local, ignored data directory and the team has confirmed the method, permissions, and expected split. See `requirements.txt` for declared direct dependencies. No scripts have been run from this copy.

