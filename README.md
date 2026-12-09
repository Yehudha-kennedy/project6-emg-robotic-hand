# Mano robótica controlada por EMG (Proyecto 6)

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![ESP32 con dos AD8232](https://img.shields.io/badge/ESP32-2%20%C3%97%20AD8232-E7352C?logo=espressif&logoColor=white)
![Modelo LDA](https://img.shields.io/badge/modelo-LDA-6f42c1)
![Datos](https://img.shields.io/badge/datos-2%20participantes%20analizados%20%C2%B7%20336%20intentos-0a7d5a)

Una mano robótica de cinco servos que se mueve con la actividad eléctrica de los músculos del antebrazo. Un ESP32 lee dos sensores AD8232 (flexores y extensores) a 1000 Hz. Un modelo LDA entrenado para cada persona reconoce el movimiento: puño, apertura o cada uno de los cinco dedos.

Este repositorio reúne los datos de entrenamiento, el código, los modelos ya entrenados y un [reporte de resultados](REPORTE.md). El repo contiene señales EMG de participantes y debe mantenerse privado hasta que exista consentimiento escrito para compartirlas. En un repo privado, GitHub Actions reentrena y valida los modelos en cada `push` y muestra las tablas en el resumen de cada ejecución.

> [!IMPORTANT]
> Los CSV son señales de personas reales. Antes de hacer público este repositorio, confirmen que los dos participantes dieron su consentimiento por escrito para publicar sus datos. Hasta entonces, déjenlo **privado**.

## 🎯 Lo que se ha conseguido

| Tarea (azar) | Participante 1 | Participante 2 |
|---|---|---|
| Puño vs apertura (50 %) | **97.9 %** | **87.5 %** |
| 4 gestos (25 %) | 93.8 %\* | 74.0 % |
| 7 movimientos (14 %) | 64.3 % | 50.0 % |
| 5 dedos (20 %) | 61.7 % | 56.7 % |

Las cifras son la exactitud balanceada al probar cada modelo en una grabación que no vio: se entrena con dos grabaciones de la persona y se prueba en la tercera, rotando. \*Optimista, porque los 4 gestos se eligieron con datos del participante 1.

- **Validación externa:** el modelo del participante 2, congelado antes de su tercera grabación, acertó en ella 87.5 % en puño vs apertura y 57.1 % en los 7 movimientos.
- **Entre personas no funciona:** el modelo del participante 1 acierta 23–30 % en los 7 movimientos del participante 2. Cada usuario necesita su propio entrenamiento.
- **Firmware de umbrales:** cierra la mano con todos los puños, pero abre poco (1 a 6 de 6 aperturas) y da órdenes falsas en reposo. El siguiente paso es llevar el LDA de puño vs apertura al ESP32.
- **Rúbrica:** se evaluaron dos personas (mínimo pedido: 2), y la extensión de 4 gestos con LDA ya tiene resultados offline (74–94 %).

El detalle, con métodos, tablas, figuras, limitaciones y referencias en APA 7, está en **[REPORTE.md](REPORTE.md)**.

La [trazabilidad de la rúbrica](docs/RUBRIC_TRACEABILITY.md), el [inventario de activos](docs/ASSET_INVENTORY.md), los [esquemáticos KiCad](hardware/kicad/README.md), la [procedencia de los STL](cad_stl/README.md) y la [auditoría bibliográfica](docs/REFERENCE_AUDIT.md) documentan el alcance y lo que aún falta validar.

## 🔄 Flujo del modelo

```mermaid
flowchart TB
    accTitle: Flujo del modelo EMG
    accDescr: Dos sensores AD8232 leídos por un ESP32 se graban con OWO.py. Cada grabación pasa un control de calidad, se convierte en 20 rasgos por intento y entrena un LDA por participante. El modelo se valida en grabaciones no vistas y se exporta a JSON para llevarlo al ESP32.

    subgraph adq["1 · Adquisición"]
        direction LR
        sensores["💪 2 × AD8232<br/>flexores → GPIO34<br/>extensores → GPIO35"] --> esp["🔌 ESP32<br/>emg_grabar.ino · 1000 Hz"]
        esp --> owo["🐍 OWO.py<br/>7 movimientos × 8<br/>en orden aleatorio"]
    end

    subgraph cal["2 · Control de calidad"]
        q["🩺 calidad_grabaciones.py<br/>saturación · 60 Hz · ruido · SNR"]
        q -->|"verde"| ok["✅ 6 grabaciones<br/>336 intentos"]
        q -->|"rojo"| fuera["⛔ 21:17 excluida"]
    end

    subgraph ras["3 · Rasgos (rasgos_emg.py)"]
        direction LR
        filtro["Filtro 20–150 Hz<br/>+ notch 60 y 120 Hz"] --> ventana["Ventana 0.5–3 s<br/>tras el aviso"]
        ventana --> rasgos["10 rasgos × 2 sensores<br/>RMS · WL · ZC · Hjorth · frecuencias"]
    end

    subgraph mod["4 · Modelo (entrenar_modelo.py)"]
        lda["🧠 LDA con contracción Ledoit–Wolf<br/>un modelo por participante<br/>7 movimientos · 5 dedos · puño vs apertura · 4 gestos"]
    end

    subgraph val["5 · Validación"]
        direction LR
        loso["Dejar una grabación fuera<br/>(acierto esperado)"] ~~~ externa["Validación externa<br/>validar_modelo.py"] ~~~ firmware["Simulación del firmware<br/>simular_firmware.py"]
    end

    json["📦 modelos/*.json<br/>media · escala · pesos · sesgo"]
    mano["🤖 ESP32 + 5 servos<br/>(siguiente paso)"]

    owo --> q
    ok --> ras
    ras --> lda
    lda --> val
    lda --> json --> mano

    classDef excluida fill:#fde2e1,stroke:#c0392b,color:#7b241c
    classDef pendiente stroke-dasharray: 5 5
    class fuera excluida
    class mano pendiente
```

## 🤖 Entrenamiento automático con GitHub Actions

En cada `push` a cualquier rama de un repositorio **privado**, el workflow [`modelo.yml`](.github/workflows/modelo.yml) revisa la calidad de las seis sesiones y la sesión excluida, reentrena los dos modelos desde `datos/grabaciones/`, comprueba que coinciden con los JSON versionados, repite la validación externa y publica tablas en el resumen de **Actions**. También se puede lanzar a mano con **Run workflow**. No se ejecuta en pull requests, para no entregar señales de participantes a código no revisado. Si el repo es público, el workflow omite el análisis y deja una nota.

```mermaid
flowchart LR
    accTitle: Pasos del workflow de GitHub Actions
    accDescr: Ante un push a cualquier rama en un repositorio privado o una ejecución manual, el workflow instala Python, revisa la calidad, reentrena los modelos de los dos participantes y comprueba que coinciden con los guardados. Si coinciden, publica tablas, regenera las figuras principales y guarda el resumen y las figuras como artefacto; en un repositorio público omite el análisis.

    push["⬆️ push a cualquier rama<br/>o ejecución manual"] --> privado{"¿Repo privado?"}
    privado -->|"sí"| py["🐍 Python 3.12<br/>requirements.txt"]
    privado -->|"no"| omitido["🔒 Análisis omitido"]
    py --> calidad["🩺 Tabla de calidad"]
    calidad --> p1["🧠 Entrenar P1"] --> p2["🧠 Entrenar P2"]
    p2 --> igual{"¿Igual a<br/>modelos/*.json?"}
    igual -->|"sí"| resumen["📋 Resumen: acierto esperado<br/>y validación externa"]
    igual -->|"no"| rojo["❌ Workflow en rojo"]
    resumen --> figuras["📊 Figuras"] --> artefacto["📦 Artefacto<br/>resumen-y-figuras"]

    classDef error fill:#fde2e1,stroke:#c0392b,color:#7b241c
    class rojo error
```

El resumen de tablas queda visible en cada ejecución; `CI_RESULTS.md` y las figuras quedan como artefacto descargable. El workflow no sube los CSV como artefactos.

## 📂 Datos

Todo se grabó el 7 de diciembre de 2026 con el mismo protocolo (`OWO.py`). Cada grabación tiene 10 s de calibración en reposo y 56 intentos en orden aleatorio, cada uno con 4 s de reposo y 3 s de movimiento sostenido, y termina con 2 s de reposo. Son 7 movimientos × 8 repeticiones.

| Participante | Archivo (`datos/grabaciones/`) | Hora | Intentos | Filas | SNR mediano puño / apertura |
|---|---|---|---|---|---|
| 1 | `participante1/emg_dual_20261207_170911.csv` | 17:09 | 56 | 406 360 | 25.1 / 11.3 dB |
| 1 | `participante1/emg_dual_20261207_173318.csv` | 17:33 | 56 | 406 338 | 16.6 / 11.8 dB |
| 1 | `participante1/emg_dual_20261207_174924.csv` | 17:49 | 56 | 406 199 | 21.6 / 10.5 dB |
| 2 | `participante2/emg_dual_20261207_213845.csv` | 21:38 | 56 | 406 231 | 13.3 / 8.1 dB |
| 2 | `participante2/emg_dual_20261207_215027.csv` | 21:50 | 56 | 406 310 | 13.7 / 10.3 dB |
| 2 | `participante2/emg_dual_20261207_221121.csv` | 22:11 | 56 | 406 269 | 17.6 / 13.7 dB |
| **Total** | **6 grabaciones, 2 participantes** | | **336** | **2 437 707 (40.6 min)** | |

La grabación de las 21:17 del participante 2 no se incluye: su puño quedó en rojo (SNR 3.6 dB) y se sostuvo solo 0.6 s de 3.

El archivo de esa sesión excluida se conserva en [`datos/excluidas/participante2/`](datos/excluidas/participante2/) para reproducir la tabla y figura de calidad. No se usa para entrenamiento ni se divide en bloques.

### Archivo completo: 19 grabaciones

En [`datos/archivo_completo/`](datos/archivo_completo/) se conservan las **19 grabaciones originales**, sin editar, más [`indice_todos_los_csv.csv`](datos/archivo_completo/indice_todos_los_csv.csv) y el `LEEME.md` recibido. Son 1 grabación del 16 de noviembre, 10 del 24 de noviembre y 8 del 7 de diciembre. El índice distingue las seis usadas para entrenar, la excluida por calidad, las incompletas, las vacías y las grabaciones antiguas de un sensor.

Las seis sesiones de entrenamiento y la de las 21:17 coinciden byte por byte con las copias en `datos/grabaciones/` y `datos/excluidas/`. Las grabaciones históricas de noviembre tienen `participante = no indicado`; no las contamos como sujetos adicionales. Los CSV de un sensor tienen columnas distintas y el pipeline actual no los lee. El workflow sigue usando solo las seis sesiones de entrenamiento y la sesión excluida.

### Los 18 bloques

En [`datos/bloques/`](datos/bloques) cada grabación está partida en 3 archivos más chicos: intentos 1–19, 20–38 y 39–56. El bloque 1 lleva además la calibración y el bloque 3, el reposo final. Así salen 18 archivos con nombres como `participante1_grabacion2_bloque3.csv`, y [`indice_bloques.csv`](datos/bloques/indice_bloques.csv) dice de qué grabación sale cada uno y cuántos intentos de cada movimiento tiene. Los bloques se regeneran con `python src/partir_en_bloques.py`.

> [!WARNING]
> **Los 18 bloques no son 18 personas.** Son particiones de las grabaciones de P1 y P2, así que no se deben presentar como 18 sujetos. Tampoco sirven como pruebas independientes: los bloques de una misma grabación se parecen mucho entre sí, y usarlos para entrenar y probar inflaría el acierto. La prueba honesta es entrenar con unas grabaciones y probar en otra, como hace `entrenar_modelo.py`.

### Columnas de los CSV

| Columna | Qué es |
|---|---|
| `t_ms` | Tiempo del ESP32 en milisegundos (una muestra por ms) |
| `flexores_mV` | Señal del AD8232 de flexores (GPIO34), en mV |
| `extensores_mV` | Señal del AD8232 de extensores (GPIO35), en mV |
| `etiqueta` | Movimiento pedido: `reposo`, `pulgar`, `indice`, `medio`, `anular`, `menique`, `puno`, `extension` |
| `clase_id` | Número de la etiqueta, del 0 (`reposo`) al 7 (`extension`) en ese mismo orden |
| `repeticion` | Número de intento, de 1 a 56 (0 en la calibración y el final) |
| `fase` | `calibracion`, `reposo`, `movimiento` o `final` |
| `tiempo_fase_ms` | Milisegundos transcurridos dentro de la fase |

## 🧠 Modelo

- **Rasgos** ([`src/rasgos_emg.py`](src/rasgos_emg.py)): filtro pasabanda de 20–150 Hz y notch en 60 y 120 Hz. Se usa la ventana de 0.5 a 3 s tras el aviso, y de cada sensor se sacan 10 rasgos: log RMS, RMS relativo al reposo, longitud de onda, cruces por cero, movilidad y complejidad de Hjorth, frecuencia media y mediana, potencia alta/baja y pico de la envolvente.
- **Clasificador** ([`src/entrenar_modelo.py`](src/entrenar_modelo.py)): LDA con contracción Ledoit–Wolf (scikit-learn), un modelo por participante y por tarea.
- **Variantes:** `crudo` es la principal y la única usable en vivo. `normalizado` usa la grabación de prueba completa y solo sirve de referencia. `crudo + otra persona` existe solo para puño vs apertura.
- **Modelos guardados:** [`modelos/modelo_lda_participante1.json`](modelos/modelo_lda_participante1.json), [`modelos/modelo_lda_participante2.json`](modelos/modelo_lda_participante2.json) y, en `modelos/historial/`, la versión 1 del participante 2 que se usó en la validación externa.

Cada JSON trae todo lo necesario para predecir sin scikit-learn, también en el ESP32:

```python
import json, sys
import numpy as np
sys.path.insert(0, "src")
from rasgos_emg import leer

m = json.load(open("modelos/modelo_lda_participante1.json"))
t = m["modelos"]["puno vs apertura"]["crudo"]               # tarea y variante
intentos = leer("ruta/emg_dual_NUEVA.csv")                   # una fila por intento, con los 20 rasgos
z = (intentos[m["rasgos"]].to_numpy() - t["media"]) / t["escala"]
puntaje = z @ np.array(t["pesos"]).T + t["sesgo"]
intentos["prediccion"] = np.array(t["clases"])[puntaje.argmax(axis=1)]
```

## 📊 Resultados

![Acierto por tarea y participante](docs/figuras/acierto_por_tarea.png)

![Matrices de confusión del LDA](docs/figuras/matriz_confusion_lda.png)

<details>
<summary>Más figuras: calidad de señal, validación externa, comparación de clasificadores y curva de aprendizaje</summary>

![Calidad de señal por grabación](docs/figuras/calidad_snr_por_grabacion.png)

![Validación externa del participante 2](docs/figuras/validacion_externa_p2.png)

![Comparación de clasificadores en el participante 1](docs/figuras/comparacion_clasificadores_p1.png)

![Curva de aprendizaje del participante 1](docs/figuras/curva_aprendizaje_p1.png)

Las dos últimas figuras vienen de análisis exploratorios cuyos scripts todavía no están en el repositorio, así que Actions no las regenera.

</details>

## 🚀 Cómo usarlo

Desde la carpeta raíz del repositorio (en Windows, `py` en vez de `python`):

```bash
# 1. Instalar las librerías
python -m pip install -r requirements.txt

# 2. Revisar la calidad de las grabaciones
python src/calidad_grabaciones.py "datos/grabaciones/*/*.csv"

# 3. Entrenar y congelar el modelo de un participante
python src/entrenar_modelo.py "datos/grabaciones/participante1/*.csv" \
       --extra "datos/grabaciones/participante2/*.csv" \
       --salida modelos/modelo_lda_participante1.json

# 4. Probar un modelo congelado en una grabación nueva (no reentrena)
python src/validar_modelo.py modelos/modelo_lda_participante2.json ruta/emg_dual_NUEVA.csv

# 5. Simular el firmware de umbrales (FRAC_CIERRE y FRAC_APERTURA)
python src/simular_firmware.py datos/grabaciones/participante1/emg_dual_20261207_170911.csv 0.5 0.6

# 6. Regenerar las figuras y los 18 bloques
python src/figuras.py
python src/partir_en_bloques.py
```

Para grabar a una persona nueva: carguen [`emg_grabar.ino`](adquisicion/arduino/emg_grabar/emg_grabar.ino) en el ESP32, instalen [`adquisicion/python/requirements.txt`](adquisicion/python/requirements.txt) y ejecuten `python adquisicion/python/OWO.py`. Con `ver_emg.py` se ve la señal en vivo y con `revisar_calidad.py` se revisa una grabación apenas termina. Guarden cada grabación nueva en `datos/grabaciones/participanteN/`.

## 🗂️ Estructura del repositorio

```text
mano-robotica-emg/
├── README.md                  este archivo
├── REPORTE.md                 reporte de resultados (APA 7)
├── requirements.txt           librerías para entrenar y validar
├── .github/workflows/
│   └── modelo.yml             entrena y valida en cada push
├── adquisicion/
│   ├── arduino/emg_grabar/    firmware de grabación (ESP32, 1000 Hz)
│   └── python/                OWO.py, ver_emg.py, revisar_calidad.py
├── control/arduino/
│   └── mano_abrir_cerrar/     firmware de la mano con umbrales (5 servos)
├── datos/
│   ├── grabaciones/           6 grabaciones completas, por participante
│   ├── bloques/               las mismas grabaciones en 18 bloques + índice
│   ├── excluidas/             sesión fuera del entrenamiento, solo auditoría
│   └── archivo_completo/      19 fuentes EMG originales + índice; no se entrena
├── docs/
│   ├── figuras/               figuras del README y del reporte
│   └── prompts_chatgpt.md     prompts para hacer el banner y el resumen gráfico
├── modelos/                   modelos LDA congelados (JSON) e historial
├── hardware/kicad/            dos esquemáticos editables sin PCB
├── cad_stl/                   STL seleccionados y variantes con procedencia
└── src/                       rasgos, entrenamiento, validación, calidad, figuras
```

## ⚠️ Limitaciones

- Los modelos se evaluaron en 2 participantes grabados en una sola tarde, con 24 intentos por movimiento cada uno. Las 11 grabaciones históricas de noviembre no tienen participante indicado y no se cuentan como sujetos adicionales. Falta validar entre días y con electrodos recolocados.
- Los rasgos, el modelo y los 4 gestos se eligieron mirando los datos del participante 1, así que sus cifras son algo optimistas.
- El LDA se evaluó sobre intentos ya segmentados; falta probarlo en vivo con ventanas deslizantes en el ESP32.
- Con 2 sensores, los dedos vecinos se confunden, y más datos ayudarían poco: según la curva de aprendizaje del participante 1, unos 65 % en los 7 movimientos con 64 intentos por movimiento.

## 🔒 Seguridad

Solo pueden tocar a la persona equipos a batería: laptop **sin cargador** y nada conectado a la red eléctrica. Los servos van con su propia batería de 5–6 V, nunca alimentados desde el ESP32. Estas son condiciones del protocolo, no evidencia de que el montaje actual haya pasado una revisión eléctrica. El botón BOOT del firmware solo desactiva las señales de servo; no corta su alimentación y no se considera una parada de emergencia.

## 👥 Equipo, licencia y uso de IA

- **Equipo:** [PENDIENTE: nombres de los integrantes].
- **Licencia:** [PENDIENTE: elegir licencia para el código y otra para los datos, según el consentimiento de los participantes].
- **Uso de IA:** el análisis y la primera versión del reporte/código se prepararon con ayuda de Claude (Anthropic); la organización, verificación de consistencia y revisión bibliográfica del repo también recibió ayuda de OpenAI Codex. El equipo debe revisar cada archivo y es responsable del contenido final; el registro está en [`docs/AI_USAGE.md`](docs/AI_USAGE.md).
