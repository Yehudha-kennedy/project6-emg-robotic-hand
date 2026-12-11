# Mano robótica controlada por EMG (Proyecto 6)

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![ESP32 con dos AD8232](https://img.shields.io/badge/ESP32-2%20%C3%97%20AD8232-E7352C?logo=espressif&logoColor=white)
![Modelo LDA](https://img.shields.io/badge/modelo-LDA-6f42c1)
![Datos](https://img.shields.io/badge/datos-2%20participantes%20analizados%20%C2%B7%20336%20intentos-0a7d5a)

Una mano robótica de cinco servos que se mueve con la actividad eléctrica de los músculos del antebrazo. Un ESP32 lee dos sensores AD8232 (flexores y extensores) a 1000 Hz. Un modelo LDA entrenado para cada persona reconoce el movimiento: puño, apertura o cada uno de los cinco dedos.

Este repositorio reúne los datos de entrenamiento, el código, los modelos ya entrenados y un [reporte de resultados](REPORTE.md). La persona responsable confirmó el 10 de diciembre de 2026 el consentimiento escrito y la autorización institucional o del curso para publicar en GitHub las señales EMG, sus metadatos y los parámetros LDA derivados. La declaración de alcance y sus límites están en [docs/DATA_RELEASE.md](docs/DATA_RELEASE.md). En repositorios privados, GitHub Actions puede ejecutar el entrenamiento; en este repositorio público, el workflow omite el análisis con datos.

> [!IMPORTANT]
> El repositorio incluye señales EMG de P1, P2 y pruebas históricas asignadas a P3. La persona responsable confirma consentimiento escrito de todas las personas representadas y permiso institucional o del curso para esta publicación. Las asignaciones históricas siguen identificadas como comunicadas por el equipo, no como una verificación independiente de identidad.

## 🎯 Lo que se ha conseguido

| Tarea (azar) | Participante 1 | Participante 2 |
|---|---|---|
| Puño vs apertura (50 %) | **97.9 %** | **87.5 %** |
| 4 gestos (25 %) | 93.8 %\* | 71.9 % |
| 7 movimientos (14 %) | 61.9 % | 50.6 % |
| 5 dedos (20 %) | 60.0 % | 59.2 % |

Las cifras son exactitudes balanceadas de validación cruzada agrupada por registro fuente R: en cada pliegue se dejan juntas las cuatro muestras Mxx asociadas con una misma grabación (56 intentos). Cada participante aporta tres fuentes, no doce sesiones independientes. \*Optimista, porque los 4 gestos se eligieron con datos del participante 1.

- **Validación externa:** el modelo P2 v2 se entrenó solo con las muestras de R04 y R05 y se probó en la grabación completa R06, no vista: 87.5 % en puño vs apertura y 53.6 % en los 7 movimientos.
- **Transferencia entre personas:** aplicado a los tres grupos fuente de P2, el modelo P1 logra 25.0–26.8 % en los 7 movimientos y 56.2–81.2 % en puño vs apertura; los modelos siguen siendo específicos por participante.
- **Control de la mano completo** ([`mano_emg_control.ino`](control/arduino/mano_emg_control/mano_emg_control.ino)): envolvente RMS de 100 ms, línea base y MVC, umbral adaptativo, apertura proporcional con un canal, abrir/cerrar con dos canales, anti-cocontracción, reposo, timeout y parada segura. Pasa 21/21 pruebas de requisitos y 7/7 del sketch con un ESP32 simulado. En reproducción offline de las seis fuentes completas archivadas, 30/36 puños cierran, 30/36 aperturas abren y hay 0.35 órdenes por minuto en reposo. Detalle en [docs/CONTROL.md](docs/CONTROL.md).
- **Movimiento físico anterior:** el equipo confirma que el control EMG con LEDs movió los dedos mientras se grababa la señal. Esa evidencia es cualitativa y corresponde al firmware LED histórico; los CSV no registran la posición del servo. El controlador nuevo de criterio 3 sigue pendiente de compilarlo y probarlo en la mano.
- **Rúbrica:** se analizaron datos de dos personas (mínimo pedido: 2); la tarea LDA de 4 gestos obtuvo 71.9–93.8 % en validación agrupada por fuente.

El detalle, con métodos, tablas, figuras, limitaciones y referencias en APA 7, está en **[REPORTE.md](REPORTE.md)**.

## Artículo actualizado

El artículo R3 incorpora los resultados del LDA específico por participante, la validación externa en R06 y la evaluación offline del controlador nuevo. Está disponible en [PDF IEEE](articulo/EMG_Articulo_YEHUDHAH_R3/manuscrito/main.pdf), [PDF institucional](articulo/EMG_Articulo_YEHUDHAH_R3/manuscrito/institutional.pdf) y con sus [fuentes editables y trazabilidad](articulo/EMG_Articulo_YEHUDHAH_R3/README.md). Es una versión de trabajo para revisión de autores; el LDA no está desplegado en el ESP32 y el controlador nuevo se ha evaluado en simulación.

## Licencia

El código fuente del proyecto que pertenece al titular del repositorio y los dos STL alternativos indicados en [`LICENSE`](LICENSE) se distribuyen bajo MIT. Esta licencia no cubre los datos EMG ni los parámetros de modelos derivados de participantes. Los STL derivados de InMoov conservan la licencia CC BY-NC 3.0, y los demás materiales de terceros mantienen sus avisos y condiciones propios.

El apartado 3.9 añade un análisis biomecánico parcial: documenta la procedencia y los cortes geométricos de los STL, las longitudes de dedos/tendón reportadas, y el desplazamiento y tensión ideales bajo supuestos explícitos. También compara el prototipo con rangos articulares humanos publicados. La nueva Figura 8 muestra las secciones del STL. Los grados de libertad, recorridos articulares, brazos de momento y fuerzas de prensión siguen pendientes de medición física. Los apartados 3.10–3.11 registran costos de reposición, gasto reportado por el equipo y espacios reservados para fotos de la mano impresa.

La [trazabilidad de la rúbrica](docs/RUBRIC_TRACEABILITY.md), el [inventario de activos](docs/ASSET_INVENTORY.md), la [BOM con precios de referencia](hardware/BOM.csv), los [esquemáticos KiCad](hardware/kicad/README.md), la [procedencia de los STL](cad_stl/README.md) y la [auditoría bibliográfica](docs/REFERENCE_AUDIT.md) documentan el alcance y lo que aún falta validar.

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
        q -->|"verde"| ok["✅ 6 fuentes completas<br/>336 intentos"]
        q -->|"rojo"| fuera["⛔ 21:17 excluida"]
        muestras["📂 Muestras 1–24 · M01–M24<br/>4 por fuente R"]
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
        loso["Dejar R fuera<br/>(4 muestras del mismo R juntas)"] ~~~ externa["Validación externa<br/>R04–R05 → fuente R06"] ~~~ firmware["Simulación del firmware<br/>con fuente completa"]
    end

    json["📦 modelos/*.json<br/>media · escala · pesos · sesgo"]
    mano["🤖 ESP32 + 5 servos<br/>movimiento con firmware LED histórico<br/>control criterio 3 aún en simulación"]

    owo --> q
    ok --> muestras --> ras
    ras --> lda
    lda --> val
    lda --> json --> mano

    classDef excluida fill:#fde2e1,stroke:#c0392b,color:#7b241c
    classDef pendiente stroke-dasharray: 5 5
    class fuera excluida
    class mano pendiente
```

## 🤖 Entrenamiento automático con GitHub Actions

En cada `push` a cualquier rama de un repositorio **privado**, el workflow [`modelo.yml`](.github/workflows/modelo.yml) evalúa la calidad en las seis fuentes completas archivadas, reentrena los dos modelos con las 24 muestras de `datos/grabaciones/` agrupadas por R, comprueba sus JSON, crea el modelo externo P2 con R04–R05 y lo valida en la fuente completa R06, prueba el control sobre las seis fuentes y publica tablas en **Actions**. También se puede lanzar a mano con **Run workflow**. No se ejecuta en pull requests. Si el repo es público, omite el análisis y deja una nota. Antes de habilitar procesamiento alojado, falta confirmar que el consentimiento cubre GitHub Actions.

```mermaid
flowchart LR
    accTitle: Pasos del workflow de GitHub Actions
    accDescr: Ante un push a cualquier rama en un repositorio privado o una ejecución manual, el workflow instala Python, revisa la calidad, reentrena los modelos de los dos participantes y comprueba que coinciden con los guardados. Si coinciden, publica tablas, regenera las figuras principales y guarda el resumen y las figuras como artefacto; en un repositorio público omite el análisis.

    push["⬆️ push a cualquier rama<br/>o ejecución manual"] --> privado{"¿Repo privado?"}
    privado -->|"sí"| py["🐍 Python 3.12<br/>requirements.txt"]
    privado -->|"no"| omitido["🔒 Análisis omitido"]
    py --> calidad["🩺 Tabla de calidad"]
    calidad --> p1["🧠 Entrenar P1"] --> p2["🧠 Entrenar P2"]
    p2 --> v2["🧪 Congelar P2 v2<br/>R04–R05"] --> validar["Validar en R06 completa"] --> igual{"¿Modelos iguales<br/>a los JSON guardados?"}
    igual -->|"sí"| resumen["📋 Resumen: validación agrupada<br/>y externa"]
    igual -->|"no"| rojo["❌ Workflow en rojo"]
    resumen --> control["🦾 Probar el control<br/>pruebas y grabaciones"] --> figuras["📊 Figuras"] --> artefacto["📦 Artefacto<br/>resumen-y-figuras"]

    classDef error fill:#fde2e1,stroke:#c0392b,color:#7b241c
    class rojo error
```

El resumen de tablas queda visible en cada ejecución; `CI_RESULTS.md` y las figuras quedan como artefacto descargable. El workflow no sube los CSV como artefactos.

## 📂 Datos

Los datos primarios de entrenamiento son las Muestras 1–24 del paquete equilibrado del equipo. Cada muestra tiene 98 000 filas y 14 intentos (dos por cada uno de siete movimientos). En conjunto son 336 intentos, 2 352 000 filas y 39.2 min nominales a 1000 Hz. Las muestras se asocian con seis grabaciones completas (tres por participante); cada fuente R aporta cuatro muestras y 56 intentos.

| Participante | Muestras principales | Fuentes originales | Intentos | Filas | Duración nominal |
|---|---|---|---:|---:|---:|
| P1 | `M01–M12` | `R01–R03` | 168 | 1 176 000 | 19.6 min |
| P2 | `M13–M24` | `R04–R06` | 168 | 1 176 000 | 19.6 min |
| **Total** | **24 muestras de 6 fuentes** | **2 participantes** | **336** | **2 352 000** | **39.2 min** |

| Fuente | Participante | Muestras asociadas | Grabación original completa |
|---|---|---|---|
| R01 | P1 | M01–M04 | 17:09 |
| R02 | P1 | M05–M08 | 17:33 |
| R03 | P1 | M09–M12 | 17:49 |
| R04 | P2 | M13–M16 | 21:38 |
| R05 | P2 | M17–M20 | 21:50 |
| R06 | P2 | M21–M24 | 22:11 |

**Identificación de las Muestras 1–24** (el identificador Mxx coincide con el nombre del archivo):

| Muestra | Archivo | Participante | Fuente |
|---|---|---|---|
| Muestra 1 | [M01_R01.csv](datos/grabaciones/participante1/M01_R01.csv) | P1 | R01 |
| Muestra 2 | [M02_R01.csv](datos/grabaciones/participante1/M02_R01.csv) | P1 | R01 |
| Muestra 3 | [M03_R01.csv](datos/grabaciones/participante1/M03_R01.csv) | P1 | R01 |
| Muestra 4 | [M04_R01.csv](datos/grabaciones/participante1/M04_R01.csv) | P1 | R01 |
| Muestra 5 | [M05_R02.csv](datos/grabaciones/participante1/M05_R02.csv) | P1 | R02 |
| Muestra 6 | [M06_R02.csv](datos/grabaciones/participante1/M06_R02.csv) | P1 | R02 |
| Muestra 7 | [M07_R02.csv](datos/grabaciones/participante1/M07_R02.csv) | P1 | R02 |
| Muestra 8 | [M08_R02.csv](datos/grabaciones/participante1/M08_R02.csv) | P1 | R02 |
| Muestra 9 | [M09_R03.csv](datos/grabaciones/participante1/M09_R03.csv) | P1 | R03 |
| Muestra 10 | [M10_R03.csv](datos/grabaciones/participante1/M10_R03.csv) | P1 | R03 |
| Muestra 11 | [M11_R03.csv](datos/grabaciones/participante1/M11_R03.csv) | P1 | R03 |
| Muestra 12 | [M12_R03.csv](datos/grabaciones/participante1/M12_R03.csv) | P1 | R03 |
| Muestra 13 | [M13_R04.csv](datos/grabaciones/participante2/M13_R04.csv) | P2 | R04 |
| Muestra 14 | [M14_R04.csv](datos/grabaciones/participante2/M14_R04.csv) | P2 | R04 |
| Muestra 15 | [M15_R04.csv](datos/grabaciones/participante2/M15_R04.csv) | P2 | R04 |
| Muestra 16 | [M16_R04.csv](datos/grabaciones/participante2/M16_R04.csv) | P2 | R04 |
| Muestra 17 | [M17_R05.csv](datos/grabaciones/participante2/M17_R05.csv) | P2 | R05 |
| Muestra 18 | [M18_R05.csv](datos/grabaciones/participante2/M18_R05.csv) | P2 | R05 |
| Muestra 19 | [M19_R05.csv](datos/grabaciones/participante2/M19_R05.csv) | P2 | R05 |
| Muestra 20 | [M20_R05.csv](datos/grabaciones/participante2/M20_R05.csv) | P2 | R05 |
| Muestra 21 | [M21_R06.csv](datos/grabaciones/participante2/M21_R06.csv) | P2 | R06 |
| Muestra 22 | [M22_R06.csv](datos/grabaciones/participante2/M22_R06.csv) | P2 | R06 |
| Muestra 23 | [M23_R06.csv](datos/grabaciones/participante2/M23_R06.csv) | P2 | R06 |
| Muestra 24 | [M24_R06.csv](datos/grabaciones/participante2/M24_R06.csv) | P2 | R06 |

Las grabaciones completas originales permanecen en [`datos/archivo_completo/2026-12-07_dos_sensores/`](datos/archivo_completo/2026-12-07_dos_sensores/). Se usan para las tablas de calidad y la reproducción offline del firmware; no son entradas principales de entrenamiento.

La grabación de las 21:17 del participante 2 no se incluye: su puño quedó en rojo (SNR 3.6 dB) y se sostuvo solo 0.6 s de 3.

La grabación de P2 de las 21:17 se excluye por baja calidad (SNR mediano de puño 3.6 dB; puño sostenido 0.6 s). Se conserva en [`datos/excluidas/participante2/`](datos/excluidas/participante2/) para reproducir la auditoría; no se usa para entrenamiento.

### Archivo histórico y pruebas iniciales

En [`datos/archivo_completo/`](datos/archivo_completo/) el índice conserva los **19 registros originales** y sus hashes. Esta copia del repositorio incluye los 14 CSV con datos; los cinco archivos vacíos se omitieron porque no contienen señal. El paquete fuente completo se conserva fuera de esta copia.

Según la asignación comunicada por el equipo, las primeras cinco filas cronológicas corresponden a P3; las vacías quedan solo como metadatos. Las grabaciones históricas con señal de un sensor se marcan como pruebas iniciales de P3. La primera sesión con dos sensores, a las 17:41 del 24 de noviembre, se asigna a P1 como prueba inicial. Ninguna entra en los modelos ni en los resultados principales.

### Los 18 bloques

En [`datos/bloques/`](datos/bloques) cada grabación está partida en 3 archivos más chicos: intentos 1–19, 20–38 y 39–56. El bloque 1 lleva además la calibración y el bloque 3, el reposo final. Así salen 18 archivos con nombres como `participante1_grabacion2_bloque3.csv`, y [`indice_bloques.csv`](datos/bloques/indice_bloques.csv) dice de qué grabación sale cada uno y cuántos intentos de cada movimiento tiene. Los bloques se regeneran con `python src/partir_en_bloques.py`.

> [!WARNING]
> **Los 18 bloques no son 18 personas.** Son particiones de seis fuentes completas archivadas. Tampoco son pruebas independientes: los bloques de una misma grabación se parecen mucho entre sí. La evaluación principal deja juntas las cuatro muestras asociadas con cada R.

### Identificación y validación de las muestras

En [`datos/grabaciones/`](datos/grabaciones/) están las **Muestras 1–24**: cuatro archivos asociados con cada uno de los seis registros fuente R01–R06. Las muestras no representan 24 pacientes. Cada archivo tiene 98 000 filas y 14 ensayos. El paquete recibido, sus manifiestos y el índice de muestras se conservan en [`datos/submuestras_equilibradas/`](datos/submuestras_equilibradas/); los seis hashes fuente coinciden con las grabaciones completas del archivo.

Los ensayos asociados con un mismo R pueden no ser contiguos en el tiempo; las ventanas de análisis no cruzan límites entre muestras. En entrenamiento y validación se agrupan por R. Las cuatro muestras asociadas con un mismo R quedan en el mismo pliegue de prueba. El [README del conjunto](datos/submuestras_equilibradas/README.md) documenta el cruce de origen y sus límites.

### Columnas de los CSV

| Columna | Qué es |
|---|---|
| `t_ms` | Tiempo del ESP32 en milisegundos (una muestra por ms) |
| `flexores_mV` | Señal del AD8232 de flexores (GPIO34), en mV |
| `extensores_mV` | Señal del AD8232 de extensores (GPIO35), en mV |
| `etiqueta` | Movimiento pedido: `reposo`, `pulgar`, `indice`, `medio`, `anular`, `menique`, `puno`, `extension` |
| `clase_id` | Número de la etiqueta, del 0 (`reposo`) al 7 (`extension`) en ese mismo orden |
| `repeticion` | Número de intento dentro de la muestra, de 1 a 14 |
| `fase` | `calibracion`, `reposo`, `movimiento` o `final` |
| `tiempo_fase_ms` | Milisegundos transcurridos dentro de la fase |

## 🧠 Modelo

- **Rasgos** ([`src/rasgos_emg.py`](src/rasgos_emg.py)): filtro pasabanda de 20–150 Hz y notch en 60 y 120 Hz. Se usa la ventana de 0.5 a 3 s tras el aviso, y de cada sensor se sacan 10 rasgos: log RMS, RMS relativo al reposo, longitud de onda, cruces por cero, movilidad y complejidad de Hjorth, frecuencia media y mediana, potencia alta/baja y pico de la envolvente.
- **Clasificador** ([`src/entrenar_modelo.py`](src/entrenar_modelo.py)): LDA con contracción Ledoit–Wolf (scikit-learn), un modelo por participante y por tarea.
- **Variantes:** `crudo` es la principal y la única usable en vivo. `normalizado` usa la grabación de prueba completa y solo sirve de referencia. `crudo + otra persona` existe solo para puño vs apertura.
- **Validación:** deja fuera un registro fuente R cada vez; sus cuatro muestras se agrupan como una unidad.
- **Modelos guardados:** [`modelos/modelo_lda_participante1.json`](modelos/modelo_lda_participante1.json), [`modelos/modelo_lda_participante2.json`](modelos/modelo_lda_participante2.json) y el modelo P2 v2 congelado en `modelos/historial/`, usado para evaluar R06 completa.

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

## 🦾 Control de la mano

El firmware [`mano_emg_control.ino`](control/arduino/mano_emg_control/mano_emg_control.ino) usa la lógica de [`control_emg.h`](control/arduino/mano_emg_control/control_emg.h), que es C++ puro: el mismo archivo se prueba en la PC con señales sintéticas, con un ESP32 simulado y con las grabaciones reales.

| Requisito de la rúbrica | Cómo se cumple |
|---|---|
| Envolvente con ventana documentada | RMS (o MAV) en ventana deslizante de 100 ms, cada 10 ms, tras un filtro de 65–150 Hz con notch en 60 y 120 Hz |
| Línea base y MVC | Mediana del reposo y percentil 90 de 3 contracciones máximas, por canal |
| Umbral adaptativo | Base + 4 DE del reposo (mínimo 15 % de la MVC); se actualiza solo en reposo (τ = 20 s) |
| Proporcional con un canal | Modo `m`: el cierre sigue al flexor, de 0 en el umbral a 1 con el 60 % de la MVC |
| Abrir/cerrar con dos canales | Puño cierra y apertura abre según el patrón entre los dos sensores, con antirrebote, refractario y una orden por contracción |
| Anti-cocontracción y reposo | Patrón ambiguo con los dos sensores activos: no da órdenes. En reposo, la mano se queda quieta |
| Timeout y parada segura | 15 s de actividad continua congelan la mano. En el controlador nuevo, la parada se activa por Serial (`s`), por GPIO0/BOOT si la placa tiene pulsador, electrodo suelto, señal en el tope o plana y muestreo atrasado. No hace falta pulsar nada para iniciar: el sketch calibra al arrancar. La parada por software no corta la alimentación de los servos. |

![Señal cruda, envolvente con umbrales y posición de la mano](docs/figuras/control_senal_envolvente_umbral.png)

El controlador nuevo se verificó en simulación. El equipo confirma que el firmware histórico de LEDs movió los dedos durante la adquisición; falta compilar y probar el controlador nuevo con la mano y el protocolo de la rúbrica (5 min de reposo y 20 intentos por persona). Diseño, pruebas y limitaciones en **[docs/CONTROL.md](docs/CONTROL.md)**.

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

# 2. Revisar la calidad de las seis grabaciones fuente completas
python src/calidad_grabaciones.py \
  datos/archivo_completo/2026-12-07_dos_sensores/participante1/emg_dual_20261207_170911.csv \
  datos/archivo_completo/2026-12-07_dos_sensores/participante1/emg_dual_20261207_173318.csv \
  datos/archivo_completo/2026-12-07_dos_sensores/participante1/emg_dual_20261207_174924.csv \
  datos/archivo_completo/2026-12-07_dos_sensores/participante2/emg_dual_20261207_213845.csv \
  datos/archivo_completo/2026-12-07_dos_sensores/participante2/emg_dual_20261207_215027.csv \
  datos/archivo_completo/2026-12-07_dos_sensores/participante2/emg_dual_20261207_221121.csv

# 3. Entrenar y congelar el modelo de un participante
# Entrenar con las 12 muestras principales de P1; los grupos R se mantienen al validar
python src/entrenar_modelo.py "datos/grabaciones/participante1/*.csv" \
       --extra "datos/grabaciones/participante2/*.csv" \
       --salida modelos/modelo_lda_participante1.json

# 4. Probar un modelo congelado en una grabación nueva (no reentrena)
python src/validar_modelo.py modelos/historial/modelo_lda_participante2_v2.json \
  datos/archivo_completo/2026-12-07_dos_sensores/participante2/emg_dual_20261207_221121.csv \
  --figura docs/figuras/validacion_externa_p2.png

# 5. Simular el firmware de umbrales (FRAC_CIERRE y FRAC_APERTURA)
python src/simular_firmware.py datos/archivo_completo/2026-12-07_dos_sensores/participante1/emg_dual_20261207_170911.csv 0.5 0.6

# 6. Regenerar las figuras y los 18 bloques
python src/figuras.py
python src/partir_en_bloques.py

# 7. Probar el control con las seis fuentes completas (hace falta g++ o clang++)
python control/pruebas/evaluar_control.py
```

Para grabar a una persona nueva: carguen [`emg_grabar.ino`](adquisicion/arduino/emg_grabar/emg_grabar.ino) en el ESP32, instalen [`adquisicion/python/requirements.txt`](adquisicion/python/requirements.txt) y ejecuten `python adquisicion/python/OWO.py`. Con `ver_emg.py` se ve la señal en vivo y con `revisar_calidad.py` se revisa una grabación apenas termina. Conserven la grabación completa fuera de `datos/grabaciones/` hasta asignarle un R y preparar sus muestras equilibradas; mantengan juntas las muestras de un mismo R durante la validación.

Para mover la mano, carguen la carpeta [`control/arduino/mano_emg_control`](control/arduino/mano_emg_control) completa (`.ino` y `control_emg.h`) y sigan la calibración en el Monitor Serie. Las órdenes son `c` (recalibrar), `m` (modo), `s` (parada), `r` (reanudar), `p` (calibración) y `g` (Serial Plotter).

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
├── control/
│   ├── arduino/
│   │   ├── mano_emg_control/  control completo de la mano (el que se usa)
│   │   └── mano_abrir_cerrar/ versión anterior, con umbrales fijos
│   └── pruebas/               pruebas del control: sintéticas, ESP32 simulado y grabaciones
├── datos/
│   ├── grabaciones/           24 muestras principales (12 por participante)
│   ├── bloques/               18 particiones de las 6 fuentes completas + índice
│   ├── submuestras_equilibradas/ manifiestos del paquete y trazabilidad de las muestras
│   ├── excluidas/             sesión fuera del entrenamiento, solo auditoría
│   └── archivo_completo/      19 fuentes EMG originales + índice; no se entrena
├── docs/
│   ├── CONTROL.md             diseño y verificación del control de la mano
│   ├── figuras/               figuras del README y del reporte
│   └── prompts_chatgpt.md     prompts para hacer el banner y el resumen gráfico
├── modelos/                   modelos LDA congelados (JSON) e historial
├── hardware/kicad/            dos esquemáticos editables sin PCB
├── cad_stl/                   STL seleccionados y variantes con procedencia
└── src/                       rasgos, entrenamiento, validación, calidad, figuras
```

## ⚠️ Limitaciones

- Los modelos se evaluaron en P1 y P2, con tres grabaciones fuente por persona. Las Muestras 1–24 se asocian con seis fuentes y no representan 24 pacientes ni observaciones independientes; la validación mantiene juntas las cuatro muestras de cada fuente. Falta evaluar la generalización a otras jornadas y con electrodos recolocados.
- Los rasgos, el modelo y los 4 gestos se eligieron mirando los datos del participante 1, así que sus cifras son algo optimistas.
- El LDA se evaluó sobre intentos ya segmentados; falta probarlo en vivo con ventanas deslizantes en el ESP32.
- El control EMG con LEDs del firmware histórico movió los dedos durante las grabaciones, según confirma el equipo. El controlador nuevo se verificó en simulación; falta compilarlo en el Arduino IDE y probarlo con la mano real.
- Con 2 sensores, los dedos vecinos se confunden. La curva de aprendizaje previa sugirió poco beneficio al aumentar los intentos, pero es un análisis exploratorio sobre las grabaciones completas y no se regeneró con el conjunto principal nuevo.

## 🔒 Seguridad

Solo pueden tocar a la persona equipos a batería: laptop **sin cargador** y nada conectado a la red eléctrica. El equipo informa una fuente de 5 V para los servos, pero su tipo/corriente y el aislamiento eléctrico no se han verificado. Las condiciones del protocolo no prueban que el montaje actual haya pasado una revisión eléctrica. GPIO0/BOOT es una entrada opcional de parada por software en el sketch nuevo; no es requisito de inicio ni corta la alimentación de los servos.

