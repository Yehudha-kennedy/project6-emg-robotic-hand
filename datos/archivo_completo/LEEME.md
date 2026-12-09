# Todas las grabaciones EMG (CSV)

Aquí están las 19 grabaciones EMG en CSV que hay en Descargas, sirvan o no para entrenar, más la sesión del 16 de noviembre. Son copias: los archivos originales siguen en su lugar. El archivo `indice_todos_los_csv.csv` da los datos de cada grabación: fecha, hora, participante, sensores, filas, duración, intentos, movimientos, estado y md5.

| Carpeta | Archivos | Qué son |
|---|---|---|
| `2026-11-16_un_sensor` | 1 | Sesión 1 con un sensor: 6 movimientos × 8 |
| `2026-11-24_un_sensor` | 4 | Sesiones 2 y 3 con un sensor (poca señal muscular) y 2 grabaciones cortadas |
| `2026-11-24_un_sensor/vacios` | 5 | Archivos sin datos (solo encabezado o 0 bytes) |
| `2026-11-24_dos_sensores` | 1 | Primera grabación con dos sensores: 7 movimientos × 8 (los sensores parecen cruzados) |
| `2026-12-07_dos_sensores/participante1` | 3 | 17:09, 17:33 y 17:49: usadas para entrenar |
| `2026-12-07_dos_sensores/participante2` | 5 | 21:38, 21:50 y 22:11, usadas para entrenar; 21:17, excluida por calidad; 21:37, cortada a los 22 s |

Solo 6 de estas grabaciones se usan para entrenar el modelo. Las otras 13 se incluyen porque se pidieron todas.

## Nombres

Las tres grabaciones del participante 1 estaban en `Nueva carpeta con elementos 2/grabar_y_ver_mac/python` con otros nombres. Aquí llevan su nombre original por fecha y hora, y su contenido es idéntico (mismo md5):

- `emg_dual_paciente1.replica1csv.csv` → `emg_dual_20261207_170911.csv`
- `emg_duallpaciente1replica2.csv` → `emg_dual_20261207_173318.csv`
- `emg_dual_paciente1replic3.csv` → `emg_dual_20261207_174924.csv`

## Formatos

- **Dos sensores** (OWO.py, desde el 24 nov 17:41): `t_ms, flexores_mV, extensores_mV, etiqueta, clase_id, repeticion, fase, tiempo_fase_ms`.
- **Un sensor** (grabadores de noviembre): `t_ms, mV, etiqueta, repeticion`.

Los scripts del repositorio `mano-robotica-emg` solo leen el formato de dos sensores.

Son señales de personas reales: compártanlas solo con quien deba verlas.
