# Control EMG de la mano: diseño y verificación

Este documento describe el control de la mano robótica y cómo se verificó. Cubre todos los requisitos del criterio 3 de la rúbrica: envolvente RMS o MAV con ventana documentada, línea base, normalización a la MVC, umbral adaptativo, apertura proporcional con un canal, abrir y cerrar con dos canales, anti-cocontracción, reposo, timeout y parada segura.

Toda la lógica está en un solo archivo de C++, [`control_emg.h`](../control/arduino/mano_emg_control/control_emg.h), sin dependencias de Arduino. El firmware [`mano_emg_control.ino`](../control/arduino/mano_emg_control/mano_emg_control.ino) usa ese archivo en el ESP32, y las pruebas de [`control/pruebas`](../control/pruebas) usan exactamente el mismo en la PC. Así, lo que se verifica es el código que corre en la mano.

> [!IMPORTANT]
> El controlador nuevo de esta carpeta se verificó en simulación: con señales sintéticas, con un ESP32 simulado y con las grabaciones reales pasadas muestra por muestra por el control. El equipo confirma que el firmware LED histórico sí movió los dedos durante la adquisición; esa operación no es una prueba del controlador nuevo. Falta compilar este sketch en el Arduino IDE y probarlo con la mano real y el protocolo de la rúbrica (5 min de reposo y 20 intentos por persona).

## 🔗 Cadena de procesamiento

```mermaid
flowchart LR
    accTitle: Cadena de procesamiento del control EMG
    accDescr: Cada sensor se muestrea a 1000 Hz, se filtra entre 65 y 150 Hz con muescas en 60 y 120 Hz, se calcula su envolvente RMS en una ventana de 100 ms y se normaliza con la línea base y la MVC de la calibración. Cada 10 ms se compara con umbrales adaptativos y una máquina de estados decide la posición de la mano, con timeout y parada segura.

    adc["🔌 ADC del ESP32<br/>1000 Hz por sensor<br/>12 bits, 0–3.1 V"] --> filtro["Filtro digital<br/>pasabanda 65–150 Hz<br/>+ notch 60 y 120 Hz"]
    filtro --> env["Envolvente RMS<br/>(o MAV) en ventana<br/>deslizante de 100 ms"]
    env --> norm["Normalización<br/>a = (env − línea base)<br/>/ (MVC − línea base)"]
    norm --> umbral["Umbral adaptativo<br/>base + 4 DE del reposo<br/>≥ 15 % de la MVC"]
    umbral --> estados["🧠 Máquina de estados<br/>cada 10 ms"]
    estados --> mano["🤖 5 servos<br/>con límite de velocidad"]
    seguridad["🛑 Vigilancia: Serial 's' / BOOT opcional,<br/>electrodo suelto, señal no válida o muestreo atrasado"] --> estados
```

| Etapa | Valor por defecto | Por qué |
|---|---|---|
| Muestreo | 1000 Hz por sensor, ADC de 12 bits, atenuación de 11 dB | Igual que las grabaciones con las que se diseñó y probó |
| Filtro | Pasabanda de 65 a 150 Hz y muescas en 60 y 120 Hz | Con el AD8232, la contracción tiene la mejor relación señal-ruido en esa banda; 60 Hz es la red eléctrica de Ecuador |
| Envolvente | RMS en ventana deslizante de 100 ms, recalculada cada 10 ms (MAV disponible con `usar_rms = false`) | Con MAV, la réplica con grabaciones reales dio 27 de 36 puños en lugar de 30 |
| Línea base | Mediana de la envolvente en 5 s de reposo | Ignora picos sueltos durante la calibración |
| Desviación del reposo | 1.4826 × MAD | Versión robusta de la desviación estándar |
| MVC | Percentil 90 de la envolvente entre 0.5 y 3 s de cada contracción máxima, promedio de 3 | El 90 % evita que un pico aislado fije la MVC |
| Decisión | Cada 10 ms (100 Hz) | Respuesta fluida sin cargar al ESP32 |

## 🧭 Estados y reglas

```mermaid
flowchart TB
    accTitle: Máquina de estados del control
    accDescr: Tras una calibración válida el control queda en reposo. Desde reposo pasa a cerrar, abrir o cocontracción según las envolventes, y vuelve al relajar. Quince segundos de actividad continua llevan a timeout, del que se sale relajando un segundo. Cualquier condición insegura lleva a parada segura, de la que solo se sale reanudando cuando las condiciones son seguras.

    cal(["Calibrando"]) -->|"válida"| rep(["Reposo<br/>la mano se queda quieta"])
    cal -->|"no válida"| par
    rep -->|"puño 0.1 s"| cer(["Cerrando"])
    rep -->|"apertura 0.2 s"| abr(["Abriendo"])
    rep -->|"patrón ambiguo"| coc(["Cocontracción<br/>no da órdenes"])
    rep -->|"15 s activo"| tim(["Timeout<br/>mano congelada"])
    rep -->|"condición insegura"| par(["🛑 Parada segura<br/>abre y suelta los servos"])
    cer -.-> rep
    abr -.-> rep
    coc -.-> rep
    tim -.-> rep
    par -.-> rep

    classDef parada fill:#fde2e1,stroke:#c0392b,color:#7b241c
    class par parada
```

Las flechas punteadas vuelven a Reposo: al relajar, tras 1 s de reposo (timeout) o al reanudar si es seguro (parada). A la parada segura se llega desde cualquier estado.

| Requisito | Cómo lo resuelve el control |
|---|---|
| Abrir y cerrar con dos canales | **Cerrar:** el flexor supera el umbral de cierre (mitad entre su nivel al abrir y su MVC) y el patrón entre los dos sensores se parece al del puño calibrado. **Abrir:** el extensor supera el 40 % de su MVC, el flexor está bajo el umbral de cierre y el patrón se parece al de la apertura calibrada. Cada orden lleva la mano a cerrada o abierta del todo, a 2 recorridos por segundo como máximo |
| Fiabilidad | El puño debe durar 0.1 s y la apertura 0.2 s. Durante 1 s tras el puño no se acepta «abrir», porque al relajar rebotan los extensores. Se da una orden por contracción: repetir la misma orden exige 0.3 s de reposo |
| Anti-cocontracción | El patrón es el logaritmo del cociente flexor/extensor normalizados. En el puño los extensores también se activan, porque estabilizan la muñeca, así que la cocontracción se define respecto de los patrones calibrados de cada persona. Si los dos sensores están activos y el patrón cae en la zona ambigua (±30 % alrededor del punto medio entre puño y apertura), no se da ninguna orden |
| Reposo | Si los dos sensores están bajo el umbral (con histéresis de 0.7), la mano se queda quieta. Tras 1 s de reposo, la línea base y su desviación se actualizan solas (τ = 20 s): ese es el umbral adaptativo |
| Apertura proporcional con un canal | Modo `PROPORCIONAL` (orden `m`): el cierre sigue al flexor, de 0 en el umbral a 1 con el 60 % de la MVC. Si hay segundo sensor, el extensor solo veta: con patrón de apertura la mano no se cierra, y con cocontracción se congela |
| Timeout | 15 s de actividad continua congelan la mano. Se sale relajando 1 s |
| Parada segura | Orden Serial `s`; también entrada BOOT por GPIO0 si la placa incluye pulsador. No hace falta ningún botón para iniciar: el `setup()` comienza la calibración automáticamente. Electrodo suelto 0.3 s, señal en el tope 1.5 s (neto), señal plana (unos 5 s), muestreo atrasado más de 50 ms o calibración no válida también detienen. La mano se abre (≤ 0.5 s) y a 1 s se sueltan los servos. Solo se reanuda si las condiciones son seguras, y la primera orden exige reposo. Es una parada por software: deja de mandar señal a los servos, pero no corta su alimentación, así que no reemplaza un interruptor de emergencia en la batería de los servos |
| Sensores cruzados | La calibración decide sola qué sensor cierra: el que más sube con el puño que con la apertura |

Todos los valores están en `struct Config` de `control_emg.h`, con un comentario cada uno.

## ✅ Verificación

### 1. Requisitos con señales sintéticas: 21 de 21 pasan

[`pruebas_unitarias.cpp`](../control/pruebas/pruebas_unitarias.cpp) simula una persona con ruido gaussiano: reposo, puño con extensores co-activados y apertura con algo de flexor. La calibra igual que el firmware y comprueba cada requisito:

| Prueba | Resultado |
|---|---|
| Envolvente RMS y MAV en ventana deslizante | Error máximo de 6 × 10⁻⁸ frente al cálculo directo |
| RMS y MAV frente a la teoría | Cociente RMS/MAV con un seno de 100 Hz de 1.121 (teórico 1.111) |
| Filtro | −92 dB a 60 y 120 Hz y −41 dB a 10 Hz, respecto de 100 Hz |
| Normalización | Reposo en 0.00; percentil 90 del puño en 0.91 y de la apertura en 1.01 |
| Umbral adaptativo | Sigue al ruido de reposo cuando este se duplica (línea base × 1.90), sin dar órdenes; no se adapta durante 5 s de puño |
| Abrir y cerrar | El puño cierra, la apertura abre y el reposo mantiene la posición; 2 órdenes en total |
| Reposo | 5 min de reposo: 0 órdenes y la mano no se mueve |
| Anti-cocontracción | 3 s con patrón ambiguo: 298 de 300 pasos en cocontracción, 0 órdenes |
| Refractario | El rebote del extensor a los 0.2 s del puño no abre la mano; una apertura 1.5 s después sí |
| Una orden por contracción | Un puño de 2.8 s con 6 caídas breves da 1 orden |
| Timeout | Entra a los 15.01 s; la mano queda quieta; sale tras 1 s de reposo y vuelve a obedecer |
| Parada por entrada BOOT en el simulador | Abre en 0.50 s, suelta los servos a 0.99 s, ignora puños, se reanuda y exige reposo antes de obedecer. Esto verifica la lógica del pin simulado, no confirma que la mano real tenga un pulsador accesible |
| Parada por electrodo suelto | Un intervalo de 0.2 s sin señal no la activa; uno de 0.4 s sí; no se reanuda con el electrodo suelto |
| Parada por señal en el tope | Cinco toques de 0.3 s no la activan; con la señal fija en el tope se activa a los 1.49 s |
| Parada por señal plana | Con la señal fija (sensor apagado) se activa a los 5.6 s |
| Watchdog | Un atraso de 30 ms se tolera; uno de 80 ms para la mano |
| Calibración no válida | Si el puño casi no se distingue del reposo, la mano no arranca |
| Apertura proporcional | Cierre de 0.24, 0.42, 0.58, 0.96 y 1.00 con 26, 34, 43, 59 y 76 % de la MVC (error ≤ 0.06); 0 en reposo y con la apertura |
| Calibración robusta | Con 5 % de picos, la mediana y la DE robusta quedan cerca de los valores reales (10.1 y 1.1 frente a 10 y 1) |
| Sensores cruzados | Con los cables al revés, la calibración asigna sola el sensor 2 al cierre |

### 2. El sketch completo con un ESP32 simulado: 7 de 7 pasan

[`simulador_esp32/prueba_sketch.cpp`](../control/pruebas/simulador_esp32/prueba_sketch.cpp) compila `mano_emg_control.ino` en la PC con un Arduino falso: reloj simulado, ADC, entrada BOOT simulada, pines LO y servos que registran cada ángulo. Una persona sintética lee lo que imprime el sketch y obedece. Así se comprobó la calibración guiada (62 s), que el puño cierra los 5 dedos y abrir los abre, la parada a través de la entrada BOOT simulada (abre, suelta y reanuda), el aviso de electrodo suelto, el cambio al modo proporcional con `m` y que se mueve un dedo por ciclo de 10 ms. El equipo confirma que el prototipo histórico iniciaba la lectura EMG y el control LED sin un botón de inicio; eso no es una prueba física del nuevo firmware.

### 3. Las grabaciones reales pasadas por el mismo control

[`reproducir.cpp`](../control/pruebas/reproducir.cpp) pasa las seis grabaciones completas de `datos/archivo_completo/2026-12-07_dos_sensores/` por el control, muestra por muestra, como si el ESP32 las estuviera leyendo. La calibración usa el reposo inicial y los 2 primeros puños y aperturas de cada grabación. Se evalúan los otros 6 puños y 6 aperturas: un intento cuenta como éxito si da la orden correcta en los 3.5 s siguientes al aviso y ninguna contraria. Las órdenes en reposo se cuentan desde 1 s después de relajar.

| Grabación | Calibración | Puños que cierran | Aperturas que abren | Órdenes en reposo | Cambios de la mano en reposo | Latencia mediana puño / apertura |
|---|---|---|---|---|---|---|
| P1 17:09 | válida | 5/6 | 5/6 | 1 en 2.8 min | 0 | 1.15 / 1.33 s |
| P1 17:33 | válida | 5/6 | 6/6 | 3 en 2.8 min | 1 | 1.18 / 1.14 s |
| P1 17:49 | válida | 6/6 | 5/6 | 1 en 2.8 min | 0 | 1.36 / 1.20 s |
| P2 21:38 | válida | 5/6 | 4/6 | 1 en 2.8 min | 1 | 0.96 / 1.53 s |
| P2 21:50 | válida | 4/6 | 5/6 | 0 en 2.8 min | 0 | 1.78 / 1.12 s |
| P2 22:11 | válida al 2.º intento | 5/6 | 5/6 | 0 en 2.8 min | 0 | 2.22 / 1.30 s |
| **Total** | | **30/36 (83 %)** | **30/36 (83 %)** | **6 en 17.0 min (0.35/min)** | **2** | |

En las 6 grabaciones no hubo paradas ni timeouts falsos. Dos casos más muestran cómo responde a datos fuera de lo normal:

- **Grabación excluida (P2, 21:17):** la calibración se rechaza las tres veces («el puño casi no se distingue del reposo»), así que la mano no se habría movido.
- **Grabación del 24 de noviembre (sensores cruzados):** 6/6 puños y 6/6 aperturas, porque la calibración asignó sola el sensor que cierra.

En la grabación de las 22:11, el primer puño salió mal y la primera calibración se rechazó. El firmware habría pedido repetirla, y con la segunda pareja de intentos funcionó.

**Comparación con la regla anterior.** Con la regla de umbrales anterior (`mano_abrir_cerrar.ino`, simulada con `src/simular_firmware.py`), las mismas 6 grabaciones dieron 36/36 puños, 20/36 aperturas y 70 órdenes en reposo. El control nuevo cambia 6 puños por 10 aperturas más y reduce mucho las órdenes en reposo. La comparación es aproximada, porque la regla anterior contaba como orden cada vez que se cruzaba el umbral y el control nuevo cuenta una orden por contracción.

**Latencia.** La mayor parte es de la persona: en este protocolo, la actividad suele empezar entre 0.7 y 1.4 s después del aviso en pantalla. El control añade unos 0.2 a 0.3 s (antirrebote y cruce del umbral).

**Modo proporcional (un canal, con veto del extensor).** Los puños cerraron la mano del todo en 29 de 36 intentos. Ninguna apertura la cerró más de un 30 %, salvo 1 de 36. En reposo hubo 9 cierres de al menos 30 % en 17.0 min, 7 de ellos en la grabación de las 21:50. Sin el veto del extensor, 20 de 36 aperturas cerraban la mano al menos un 30 %, porque al abrir también se activa el flexor.

![Señal cruda, envolvente normalizada con umbrales y posición de la mano](figuras/control_senal_envolvente_umbral.png)

*Figura 1.* Participante 1, 17:09. Arriba, la señal cruda de los dos sensores. Al medio, la envolvente RMS normalizada a la MVC con los umbrales de cierre, de apertura y de actividad (adaptativo). Abajo, la posición de la mano, las órdenes y los momentos de cocontracción. Los movimientos de un solo dedo (franjas grises) activan los extensores y pueden abrir la mano.

![Modo proporcional](figuras/control_proporcional.png)

*Figura 2.* Modo proporcional: el cierre sigue la actividad del flexor según la relación programada, con algo de retardo por el límite de velocidad de los servos.

## ⚠️ Limitaciones

- **Protocolo distinto al de la rúbrica.** Las grabaciones usan el protocolo de OWO.py: movimientos de 3 s y reposos de 4 s. La rúbrica pide 5 min seguidos de reposo y 20 intentos por persona con la mano real. Las cifras de arriba son una aproximación.
- **Calibración submáxima en la réplica.** Se calibró con puños y aperturas del propio protocolo, que no eran contracciones máximas. El firmware pide 3 contracciones máximas.
- **Parámetros elegidos con los mismos datos.** El umbral de apertura (40 % frente a 50 %) y la regla de dirección se eligieron comparando unas pocas opciones con estas 6 grabaciones, así que las cifras son algo optimistas.
- **Movimientos de un dedo.** Usan los mismos músculos, así que pueden dar órdenes: en la réplica, de 240 movimientos de un dedo, 13 dieron «cerrar» y 86 «abrir». No forman parte del protocolo de abrir y cerrar.
- **Compilación real pendiente.** No se pudo compilar para el ESP32 en este entorno, porque las descargas del núcleo del ESP32 están bloqueadas. El sketch se compiló en la PC con un Arduino simulado; falta compilarlo y cargarlo con el Arduino IDE.
- **Fatiga.** La línea base se adapta, pero la MVC no. Si la fuerza baja mucho durante la sesión, conviene recalibrar con `c`.
- **No es una parada de emergencia.** La parada segura es de software: suelta la señal de los servos, pero no corta su alimentación. Hace falta un interruptor físico en la batería de los servos.

## 🚀 Cómo usarlo

**En la mano:**

1. Copia la carpeta `control/arduino/mano_emg_control` completa, con sus dos archivos.
2. Ábrela en el Arduino IDE (librería ESP32Servo) y carga el sketch.
3. Al iniciar, el sketch comienza la calibración automáticamente; no requiere un botón de inicio. Sigue la calibración en el Monitor Serie a 115200 baudios.
4. Órdenes: `c` recalibra, `m` cambia de modo, `s` para, `r` reanuda, `p` muestra la calibración y `g` activa o desactiva las líneas para el Serial Plotter. GPIO0/BOOT es una entrada opcional si tu placa tiene pulsador.

**En la PC (hace falta g++ o clang++):**

```bash
python control/pruebas/evaluar_control.py          # pruebas, réplica con las grabaciones y figuras
python control/pruebas/evaluar_control.py --extra "otra/carpeta/*.csv"
```

Para evaluar el protocolo de la rúbrica cuando se grabe, `reproducir.cpp` acepta cualquier CSV con el formato de OWO.py.
