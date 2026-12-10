# Reconocimiento de movimientos de la mano con dos sensores EMG de bajo costo y LDA: reporte de avance del Proyecto 6

> [!NOTE]
> Borrador del 8 de diciembre de 2026, preparado para revisión del equipo. Los resultados principales se reprodujeron localmente desde los CSV y los scripts de este repo; dos figuras exploratorias conservadas del paquete fuente no tienen su script de generación aquí. Lo marcado como **[PENDIENTE]** debe completarlo el equipo antes de entregar.

## Resumen ejecutivo

Este reporte documenta lo conseguido hasta el 9 de diciembre de 2026 en el Proyecto 6, una mano robótica controlada por electromiografía de superficie (EMG). El sistema usa un ESP32 que lee dos módulos AD8232 a 1000 muestras por segundo: uno sobre los flexores del antebrazo (GPIO34) y otro sobre los extensores (GPIO35). El 7 de diciembre se grabaron dos participantes con el mismo protocolo de siete movimientos (puño, extensión o apertura de la mano y flexión de cada uno de los cinco dedos), con ocho repeticiones de cada movimiento por grabación. Se usaron seis grabaciones, tres por participante, que suman 336 intentos y 40.6 minutos de señal. Una séptima grabación se excluyó por mala calidad.

Con un clasificador lineal (LDA con contracción de Ledoit–Wolf) entrenado por separado para cada persona y probado en una grabación que el modelo no había visto, distinguir el puño de la apertura acertó el 97.9 % de las veces en el participante 1 y el 87.5 % en el participante 2 (azar: 50 %). Reconocer los siete movimientos acertó el 64.3 % y el 50.0 % (azar: 14.3 %), y los cinco dedos, el 61.7 % y el 56.7 % (azar: 20 %). En una validación externa, un modelo del participante 2 que se congeló antes de recibir su tercera grabación acertó en ella el 87.5 % en puño contra apertura y el 57.1 % en los siete movimientos.

El modelo no se transfiere entre personas: el del participante 1 aplicado a las grabaciones del participante 2 acierta entre 23 % y 30 % en los siete movimientos. Cada usuario necesita entonces su propio entrenamiento. La regla de umbrales del firmware anterior cerraba la mano con todos los puños, pero abría de forma poco fiable (entre 1 y 6 de 6 aperturas según la grabación) y generaba órdenes falsas en reposo. Por eso se completó un controlador nuevo con toda la cadena que pide la rúbrica: envolvente RMS de 100 ms, línea base y MVC, umbral adaptativo, apertura proporcional con un canal, abrir y cerrar con dos canales, anti-cocontracción, reposo, timeout y parada segura. Pasado muestra por muestra por las seis grabaciones, cerró la mano con 30 de 36 puños, la abrió con 30 de 36 aperturas y dio 0.35 órdenes por minuto en reposo. Ese resultado es una reproducción offline; falta compilar y evaluar este controlador nuevo con la mano.

La evidencia es preliminar: hay dos participantes, todo se grabó el mismo día, cada persona aporta 24 intentos por movimiento y el subconjunto de cuatro gestos se eligió mirando los datos del participante 1. Este último resultado es, por eso, optimista.

## 1. Contexto y objetivo

El Proyecto 6 busca controlar una mano robótica de cinco servomotores con la actividad eléctrica de los músculos del antebrazo. La rúbrica del curso exige evaluar el sistema en al menos dos personas y propone como extensión opcional reconocer cuatro gestos con rasgos temporales y un clasificador LDA o KNN. El reconocimiento de patrones mioeléctricos con rasgos del dominio del tiempo es un enfoque establecido para controlar prótesis de varias funciones (Hudgins et al., 1993), y el LDA es uno de los clasificadores más usados para ello (Englehart y Hudgins, 2003; Scheme y Englehart, 2011). Su principal dificultad fuera del laboratorio es la falta de robustez cuando la señal cambia, por ejemplo con el paso del tiempo o al desplazarse los electrodos (Scheme y Englehart, 2011).

El objetivo de este reporte es dejar por escrito qué datos se tienen, cómo se procesaron, qué tan bien se reconocen los movimientos en grabaciones nuevas de la misma persona y de otra persona, y qué decisiones se desprenden para la siguiente etapa del proyecto.

## 2. Métodos

### 2.1 Participantes y seguridad

El análisis principal corresponde a dos personas identificadas como participante 1 (P1) y participante 2 (P2), con seis grabaciones completas de dos sensores del 7 de diciembre. [PENDIENTE: describir la relación de P1 con el equipo; P2 es una persona externa.] [PENDIENTE: edad, sexo, mano dominante y brazo registrado de cada participante.] [PENDIENTE: confirmar el consentimiento informado y el permiso para publicar las señales de P1, P2 y P3, y si el curso requiere aprobación de un comité de ética.] Según la asignación comunicada por el equipo, las grabaciones históricas con señal de un sensor corresponden a P3 para pruebas iniciales, y la primera sesión de dos sensores del 24 de noviembre (17:41) corresponde a P1 como prueba inicial. Estas sesiones no se usan ni se cuentan en la evaluación. Las cinco entradas vacías del índice no representan grabaciones con datos.

Por seguridad, el protocolo del proyecto exige que solo toquen a la persona equipos alimentados con baterías y que la laptop trabaje sin su cargador conectado. El equipo informa que los servos recibían 5 V, pero todavía no se identifica la fuente ni se ha verificado su aislamiento respecto de la adquisición EMG. [PENDIENTE: confirmar que se cumplió el protocolo en todas las grabaciones.]

### 2.2 Adquisición

Dos módulos AD8232 entregan la señal a las entradas analógicas GPIO34 (flexores) y GPIO35 (extensores) de un ESP32. El firmware `emg_grabar.ino` configura una frecuencia nominal de 1000 Hz, ADC de 12 bits (atenuación de 11 dB, lectura en milivoltios) y salida USB a 921 600 baudios. El programa `OWO.py` guía el protocolo en pantalla y guarda un CSV por grabación. Cada fila contiene el tiempo en milisegundos enteros, las dos señales en milivoltios, la etiqueta del movimiento, el número de repetición y la fase del protocolo. En las seis sesiones incluidas, el intervalo temporal medio estimado a partir de `t_ms` fue aproximadamente 1 ms; la resolución de 1 ms no permite caracterizar el jitter submilisegundo. [PENDIENTE: describir la ubicación exacta de los electrodos, con foto, y si se movieron entre grabaciones.]

### 2.3 Protocolo

Cada grabación dura 6.8 minutos. Empieza con 10 s de reposo para calibrar y sigue con 56 intentos: siete movimientos por ocho repeticiones, en orden aleatorio. Cada intento tiene 4 s de reposo y luego 3 s de movimiento sostenido, marcados por un aviso en pantalla, y la grabación termina con 2 s de reposo. El diagrama resume la secuencia.

```mermaid
flowchart LR
    accTitle: Protocolo de una grabación
    accDescr: Diez segundos de calibración en reposo, luego 56 intentos en orden aleatorio, cada uno con 4 segundos de reposo y 3 segundos de movimiento, y 2 segundos finales de reposo.
    cal["Calibración<br/>10 s en reposo"] --> rep["Reposo<br/>4 s"]
    rep --> mov["Movimiento sostenido<br/>3 s"]
    mov -->|"56 intentos<br/>7 movimientos × 8"| rep
    mov --> fin["Final<br/>2 s en reposo"]
```

P1 grabó a las 17:09, 17:33 y 17:49, y P2 a las 21:17, 21:38, 21:50 y 22:11, todas el 7 de diciembre de 2026. Cada participante aporta 24 intentos de cada movimiento en sus tres grabaciones útiles.

### 2.4 Control de calidad y exclusión

Cada grabación se revisó con los mismos criterios del script `revisar_calidad.py` que se usa al grabar, implementados en `src/calidad_grabaciones.py`. Se midieron la saturación del convertidor, el zumbido de 60 Hz de la red eléctrica, el ruido en reposo entre 65 y 150 Hz, la relación señal-ruido (SNR) del puño en GPIO34 y de la apertura en GPIO35 respecto del reposo previo, y cuánto tiempo se sostuvo el puño de los 3 s pedidos. Los límites verde y rojo son, en ese orden: saturación menor de 0.1 % y mayor de 0.5 %; zumbido menor de 50 mV y mayor de 150 mV; ruido menor de 6 mV y mayor de 10 mV; SNR de al menos 8 dB y menor de 5 dB.

La grabación de las 21:17 se excluyó después de revisarla, porque su puño quedó en rojo (SNR mediano 3.6 dB, solo 2 de 8 puños con al menos 8 dB) y el puño se sostuvo apenas 0.6 s de los 3 s. Esa grabación también tuvo 2.99 % de saturación en GPIO35. Su CSV está en `datos/excluidas/participante2/` para auditar la exclusión, pero no entra al entrenamiento ni a los 18 bloques. La exclusión no estaba definida antes de grabar.

El índice registra 19 archivos fuente; la copia del repositorio conserva los 14 CSV con señal y omite los cinco CSV vacíos. Los seis archivos de entrenamiento y el archivo de las 21:17 son copias idénticas a sus equivalentes del archivo fuente, y sus hashes MD5 se mantienen en el índice anotado. Las 12 entradas que no forman parte del análisis comprenden seis pruebas históricas con señal asignadas a P3 o P1, cinco registros vacíos y la sesión incompleta de P2 de las 21:37. El pipeline se limita a las seis sesiones completas de P1 y P2; las asignaciones históricas no añaden personas a la muestra evaluada.

### 2.5 Procesamiento y rasgos

Cada canal se filtró con un pasabanda Butterworth de orden 4 entre 20 y 150 Hz, aplicado en ambos sentidos para no desfasar la señal, y con filtros de muesca en 60 y 120 Hz (Q = 30). La frecuencia de corte inferior de 20 Hz sigue la recomendación de De Luca et al. (2010) para atenuar los artefactos de movimiento. De cada intento se usó la ventana de 0.5 a 3.0 s después del aviso, para dejar fuera el arranque del movimiento.

En cada canal se calcularon diez rasgos, en total veinte por intento. Los rasgos son el logaritmo del valor eficaz (RMS), ese mismo RMS relativo al reposo previo, la longitud de onda y los cruces por cero con umbral (Hudgins et al., 1993), la movilidad y la complejidad de Hjorth (Hjorth, 1970), la frecuencia media y la mediana del espectro de Welch entre 20 y 150 Hz (Phinyomark et al., 2012), el logaritmo del cociente de potencia por encima y por debajo de 85 Hz, y el pico de la envolvente RMS de 100 ms relativo al reposo.

### 2.6 Clasificador

Se entrenó un análisis discriminante lineal (LDA) por participante, con la covarianza regularizada por contracción de Ledoit–Wolf (Ledoit y Wolf, 2004) mediante scikit-learn (Pedregosa et al., 2011; `solver="lsqr"`, `shrinkage="auto"`). Antes de clasificar, cada rasgo se estandariza con la media y la escala del entrenamiento. El LDA es un clasificador habitual en el control mioeléctrico por su sencillez y su bajo costo de cálculo (Englehart y Hudgins, 2003; Scheme y Englehart, 2011). Además, al ser lineal, se lleva fácilmente a un microcontrolador.

Hay un modelo para cada una de cuatro tareas: los siete movimientos, los cinco dedos, puño contra apertura y cuatro gestos (puño, apertura, pulgar y anular). El subconjunto de cuatro gestos se eligió con los resultados de P1, así que su acierto en P1 es optimista.

Se reportan tres variantes. La variante «cruda» usa los rasgos tal cual y es la principal, porque puede funcionar en vivo. La variante «normalizada» estandariza los rasgos con la media y la desviación de toda la grabación de prueba. Como usa la grabación completa antes de clasificarla, es transductiva, no se puede usar en vivo y solo sirve de referencia. La variante «cruda + otra persona» se calculó solo para puño contra apertura y suma al entrenamiento las grabaciones del otro participante.

Cada modelo se exporta a JSON con su media, escala, pesos `W` y sesgos `b`. Una predicción es la clase con mayor puntaje en `W·z + b`, donde `z = (x − media) / escala`. El script de entrenamiento comprueba que esta fórmula da las mismas predicciones que scikit-learn.

### 2.7 Validación

La métrica es la exactitud balanceada, es decir, el promedio del acierto de cada clase (Brodersen et al., 2010). El acierto esperado en una grabación nueva se estimó dejando una grabación fuera: se entrena con dos grabaciones del participante, se prueba en la tercera, se rota y se promedia.

La validación externa de P2 usó un modelo congelado. Con sus grabaciones de las 21:38 y las 21:50 se entrenó y guardó la versión 1, y solo después se recibió la de las 22:11, que se usó únicamente para probar. Luego se reentrenó la versión 2 con las tres grabaciones.

La significancia del acierto dentro de cada grabación se evaluó con pruebas de permutación de etiquetas (Ojala y Garriga, 2010). Con 200 permutaciones, el menor valor p posible es 0.005. Como análisis exploratorios, en P1 se comparó el LDA con regresión logística, KNN, SVM y random forest, y se estimó una curva de aprendizaje. La diferencia entre LDA y regresión logística se acotó con bootstrap pareado sobre los 168 intentos.

Por último, la lógica de umbrales del firmware `mano_abrir_cerrar.ino` se simuló sin conexión sobre cada grabación con `src/simular_firmware.py`. La simulación usa un filtro de 65 a 150 Hz con muescas, una envolvente cada 10 ms y una calibración con los dos primeros puños y las dos primeras aperturas. Los umbrales son FRAC_CIERRE = 0.5 y FRAC_APERTURA = 0.6, los valores actuales. En cada grabación se contó cuántos de los seis puños restantes cierran la mano, cuántas de las seis aperturas la abren y cuántas órdenes aparecen durante 2.8 minutos de reposo.

### 2.8 Controlador de la mano

El controlador nuevo (`control/arduino/mano_emg_control`) procesa cada sensor a 1000 Hz con un filtro de 65 a 150 Hz y muescas en 60 y 120 Hz. Calcula una envolvente RMS en una ventana deslizante de 100 ms, que se recalcula cada 10 ms. La envolvente se normaliza con la línea base del reposo (mediana de 5 s) y la MVC (percentil 90 de tres contracciones máximas). El umbral de actividad es la línea base más cuatro desviaciones robustas del reposo, con un mínimo de 15 % de la MVC, y se adapta durante el reposo con una constante de tiempo de 20 s.

Con dos canales, el puño cierra la mano cuando el flexor supera la mitad entre su nivel al abrir y su MVC y el patrón entre los dos sensores se parece al del puño calibrado. La apertura abre la mano cuando el extensor supera el 40 % de su MVC con un patrón de apertura. Si los dos sensores están activos con un patrón ambiguo, se considera cocontracción y no se da ninguna orden. El controlador incluye además antirrebote, un periodo refractario de 1 s tras el puño, una orden por contracción, un timeout de 15 s de actividad continua y una parada segura por software que abre la mano y suelta los servos, sin cortar su alimentación. Esa parada se activa con el botón, un electrodo suelto, la señal en el tope o plana, un muestreo atrasado o una calibración no válida. En modo proporcional, el cierre sigue al flexor desde el umbral hasta el 60 % de la MVC, y el extensor solo veta.

La lógica está en un archivo de C++ sin dependencias de Arduino, que se verificó de tres formas: con 21 pruebas con señales sintéticas, con el sketch completo en un ESP32 simulado y pasando cada grabación muestra por muestra por el mismo código. En esta réplica se calibró con el reposo inicial y los dos primeros puños y aperturas de cada grabación, y se evaluaron los demás intentos con los mismos criterios de la sección anterior. El diseño y las pruebas se detallan en `docs/CONTROL.md`.

### 2.9 Reproducibilidad

El workflow de GitHub Actions usa Python 3.12 y corre en cada `push` a cualquier rama solo si el repositorio es privado; no procesa pull requests. Reentrena los dos modelos desde `datos/grabaciones/`, compara sus coeficientes con `modelos/` (tolerancia relativa 10⁻⁵), repite la validación externa, publica tablas en el resumen de Actions y regenera cuatro figuras: calidad, acierto por tarea, matrices de confusión y validación externa. La primera ejecución alojada en GitHub terminó correctamente en 1 min 33 s para el commit `4126bbd`; el artefacto `emg-results` contiene las tablas y figuras. La reproducción local con Python 3.11.9 también coincidió con los JSON versionados. La comparación de clasificadores y la curva de aprendizaje se hicieron con scripts que no venían en el paquete, por lo que esas dos figuras se conservan como resultados exploratorios sin regeneración automática. También corre las pruebas del controlador de la mano con señales sintéticas, con el ESP32 simulado y con las grabaciones (`control/pruebas/evaluar_control.py`), y publica sus tablas en el mismo resumen.

## 3. Resultados

### 3.1 Datos y calidad de señal

Las seis grabaciones usadas tienen sus 56 intentos completos, 406 199 a 406 360 filas cada una (2 437 707 en total) y un SNR mediano de al menos 8 dB en el puño y en la apertura (Tabla 1, Figura 1). El zumbido de 60 Hz quedó muy por debajo del límite en todas (como máximo 14.2 mV). Las grabaciones de P2 saturaron más, sobre todo la de las 22:11 (0.91 % en GPIO35, en rojo), lo que sugiere cables o electrodos que se movían. En P2 la apertura tuvo menos SNR que el puño: solo 4 o 5 de 8 aperturas superaron 8 dB en dos de sus tres grabaciones. En P1, la envolvente mediana del puño bajó de 54.6 a 40.6 y a 27.2 mV a lo largo de la tarde, un descenso compatible con cansancio.

**Tabla 1.** Calidad de las grabaciones (GPIO34 = flexores, GPIO35 = extensores). La última fila es la grabación excluida.

| Participante | Grabación | Saturación GPIO34 / GPIO35 (%) | 60 Hz GPIO34 / GPIO35 (mV) | Ruido en reposo GPIO34 / GPIO35 (mV) | SNR puño (dB) | Puños ≥ 8 dB | SNR apertura (dB) | Aperturas ≥ 8 dB | Puño sostenido (s de 3) |
|---|---|---|---|---|---|---|---|---|---|
| P1 | 17:09 | 0.00 / 0.01 | 1.6 / 3.3 | 2.4 / 6.7 | 25.1 | 7/8 | 11.3 | 6/8 | 2.3 |
| P1 | 17:33 | 0.00 / 0.10 | 2.7 / 2.8 | 6.1 / 6.3 | 16.6 | 7/8 | 11.8 | 6/8 | 2.2 |
| P1 | 17:49 | 0.02 / 0.00 | 1.5 / 2.5 | 2.0 / 5.9 | 21.6 | 8/8 | 10.5 | 5/8 | 2.0 |
| P2 | 21:38 | 0.14 / 0.23 | 8.8 / 8.6 | 1.6 / 5.2 | 13.3 | 8/8 | 8.1 | 4/8 | 1.8 |
| P2 | 21:50 | 0.19 / 0.46 | 5.3 / 11.5 | 2.1 / 5.9 | 13.7 | 6/8 | 10.3 | 7/8 | 1.5 |
| P2 | 22:11 | 0.42 / 0.91 | 5.3 / 14.2 | 1.5 / 5.2 | 17.6 | 7/8 | 13.7 | 5/8 | 2.2 |
| P2 (excluida) | 21:17 | 0.24 / 2.99 | 15.2 / 44.3 | 4.9 / 5.5 | 3.6 | 2/8 | 6.3 | 3/8 | 0.6 |

![Figura 1. SNR por intento del puño (GPIO34) y de la apertura (GPIO35) en cada grabación, incluida la excluida](docs/figuras/calidad_snr_por_grabacion.png)

*Figura 1.* SNR de cada intento de puño y de apertura por grabación. La raya negra es la mediana y las líneas discontinuas marcan los límites verde (8 dB) y rojo (5 dB).

### 3.2 Reconocimiento en una grabación nueva de la misma persona

La Tabla 2 resume el acierto esperado al probar en una grabación que el modelo no vio. Puño contra apertura se reconoce bien en ambos participantes. Los siete movimientos y los cinco dedos quedan muy por encima del azar, pero lejos de lo necesario para controlar cada dedo con fiabilidad. P2 acierta menos que P1 en todas las tareas. La normalización transductiva sube el resultado de P2 (por ejemplo, de 50.0 % a 57.1 % en los siete movimientos) y casi no cambia el de P1, pero no puede usarse en vivo.

**Tabla 2.** Exactitud balanceada al dejar una grabación fuera (media de las tres rotaciones). Entre paréntesis, la variante normalizada, que no se puede usar en vivo.

| Tarea (azar) | P1 | P2 |
|---|---|---|
| 7 movimientos (14.3 %) | 64.3 % (64.9 %) | 50.0 % (57.1 %) |
| 5 dedos (20 %) | 61.7 % (60.0 %) | 56.7 % (57.5 %) |
| Puño contra apertura (50 %) | 97.9 % (97.9 %) | 87.5 % (91.7 %) |
| 4 gestos (25 %) | 93.8 % (90.6 %)* | 74.0 % (82.3 %) |

\* Optimista: los cuatro gestos se eligieron con los datos de P1.

![Figura 2. Acierto esperado por tarea y participante, con la validación externa de P2](docs/figuras/acierto_por_tarea.png)

*Figura 2.* Acierto esperado por tarea y participante. Los rombos marcan la validación externa de P2 y la línea punteada, el azar.

Las matrices de confusión (Figura 3) muestran que P1 reconoce siempre el puño y confunde sobre todo dedos vecinos, como el medio y el anular. En P2 los errores se reparten más y el puño se reconoce el 71 % de las veces. En la grabación de las 21:50, los dedos de P2 activaron GPIO34 casi tanto como el puño, lo que ayuda a explicar esas confusiones.

![Figura 3. Matrices de confusión del LDA para los siete movimientos](docs/figuras/matriz_confusion_lda.png)

*Figura 3.* Matrices de confusión del LDA (siete movimientos) probando en la grabación que el modelo no vio; 24 intentos por fila.

Dentro de cada grabación, con validación cruzada, el acierto de los siete movimientos fue de 54.1 % a 61.9 % en P1 con regresión logística, y de 59.3 % (21:38) y 42.3 % (21:50) en P2 con LDA. Todas las tareas superaron al azar en las pruebas de permutación de las grabaciones de P1 y en las de P2 de las 21:38 y 21:50 (p = 0.005, salvo puño contra apertura a las 21:38, p = 0.01). En la grabación excluida de las 21:17, puño contra apertura no superó al azar (65.0 %, p = 0.19).

### 3.3 Validación externa del participante 2

El modelo congelado de P2 (versión 1) se probó en la grabación de las 22:11, que no había visto. Superó el acierto que se esperaba con dos grabaciones en tres de las cuatro tareas y quedó tres puntos por debajo en puño contra apertura, donde 87.5 % equivale a 14 de 16 intentos (Tabla 3, Figura 4). Con tan pocos intentos por tarea, estas diferencias son orientativas. La grabación de las 22:11 fue la de movimientos mejor sostenidos de P2 (puño 2.2 s de 3), lo que puede explicar parte de la mejora. Como control, el modelo de P1 aplicado a esa misma grabación acertó el 30.4 % de los siete movimientos, en línea con lo que logra en las otras grabaciones de P2.

**Tabla 3.** Validación externa del modelo congelado de P2 en la grabación de las 22:11.

| Tarea (azar) | Intentos | Obtenido | Esperado con dos grabaciones |
|---|---|---|---|
| 7 movimientos (14.3 %) | 56 | 57.1 % | 35.7 % |
| 5 dedos (20 %) | 40 | 57.5 % | 41.2 % |
| Puño contra apertura (50 %) | 16 | 87.5 % | 90.6 % |
| 4 gestos (25 %) | 32 | 75.0 % | 67.2 % |

![Figura 4. Validación externa del modelo congelado de P2](docs/figuras/validacion_externa_p2.png)

*Figura 4.* Validación externa: matriz de confusión de los siete movimientos y acierto por tarea frente al esperado.

### 3.4 Transferencia entre personas

El modelo de P1 aplicado a P2 acertó el 28.6 %, 23.2 % y 30.4 % de los siete movimientos en las grabaciones de las 21:38, 21:50 y 22:11, y el 62.5 %, 56.2 % y 81.2 % en puño contra apertura. Sumar una grabación de P2 al entrenamiento de P1 bajó el acierto de P1 en los siete movimientos de 64.3 % a 56.5 % (con la de las 21:38) o a 61.9 % (con la de las 21:50). En puño contra apertura, sumar al otro participante no cambió el resultado de P1 (97.9 %) y subió el esperado de P2 de 87.5 % a 95.8 %. Sin embargo, en la validación externa la variante con la otra persona dio lo mismo que la cruda (87.5 %), así que esa mejora no se confirmó.

### 3.5 Comparación de clasificadores en P1 (exploratoria)

Con el mismo esquema de dejar una grabación fuera, el LDA fue el mejor clasificador para los siete movimientos (Tabla 4, Figura 5). Su ventaja sobre la regresión logística fue de 4.8 puntos, con un intervalo de confianza del 95 % de 0.0 a 10.1 puntos, así que no es concluyente. Sin etiquetas, K-means agrupó los siete movimientos con 54 % de acierto en el mejor emparejamiento por grabación, lo que no reemplaza al entrenamiento supervisado. Aumentar los datos con copias de fuerza variada empeoró el LDA crudo (de 64.3 % a 61.5 %).

**Tabla 4.** Comparación de clasificadores en P1 (exactitud balanceada al dejar una grabación fuera).

| Clasificador | 7 movimientos | 5 dedos | Puño contra apertura |
|---|---|---|---|
| LDA con contracción | 64.3 % | 61.7 % | 97.9 % |
| Regresión logística | 59.5 % | 62.5 % | 97.9 % |
| KNN, k = 9, con ventanas de 500 ms | 58.3 % | 56.7 % | 100 % |
| SVM (RBF) con ventanas de 500 ms | 58.3 % | 55.0 % | 97.9 % |
| Random forest | 56.0 % | 55.0 % | 95.8 % |
| KNN, k = 9 | 55.4 % | 54.2 % | 91.7–95.8 %† |
| KNN, k = 1 | 53.0 % | 50.0 % | 91.7–95.8 %† |

† Rango para k entre 1 y 15.

![Figura 5. Comparación de clasificadores en P1](docs/figuras/comparacion_clasificadores_p1.png)

*Figura 5.* Comparación exploratoria de clasificadores en P1.

### 3.6 Curva de aprendizaje en P1 (exploratoria)

Con regresión logística, el acierto de los siete movimientos subió de 42 % con 2 intentos por movimiento a 56 % con 8 y a 60 % con 16. Extrapolando, rondaría el 65 % con 64 intentos por movimiento (Figura 6). La calidad pesó más que la cantidad: con 16 intentos por movimiento, probar en las grabaciones de las 17:09 o 17:49 dio 64–66 %, y en la de las 17:33, cuyos reposos fueron ruidosos, 48 %.

![Figura 6. Curva de aprendizaje en P1](docs/figuras/curva_aprendizaje_p1.png)

*Figura 6.* Curva de aprendizaje de P1 (siete movimientos) con su extrapolación.

### 3.7 Simulación de la regla de umbrales anterior

La regla de umbrales cerró la mano con los seis puños evaluados en las seis grabaciones, pero abrió de forma irregular y dio órdenes falsas en reposo (Tabla 5). En P1 las aperturas fallaron en la última grabación, cuando el puño era más débil. En P2 fallaron en las tres grabaciones (abrieron entre 1 y 4 de 6), y muchas aperturas también cerraban la mano. En la grabación de las 22:11, el primer puño (intento 4) y la primera apertura (intento 7) salieron mal, y esa calibración arruinó los umbrales.

**Tabla 5.** Simulación del firmware con FRAC_CIERRE = 0.5 y FRAC_APERTURA = 0.6.

| Participante | Grabación | Puños que cierran | Aperturas que abren | Órdenes falsas en 2.8 min de reposo |
|---|---|---|---|---|
| P1 | 17:09 | 6/6 | 6/6 | 14 |
| P1 | 17:33 | 6/6 | 5/6 | 15 |
| P1 | 17:49 | 6/6 | 1/6 (5 cierran) | 3 |
| P2 | 21:38 | 6/6 | 1/6 (4 cierran) | 11 |
| P2 | 21:50 | 6/6 | 3/6 (5 cierran) | 6 |
| P2 | 22:11 | 6/6 (1 abre por error) | 4/6 (las 6 también cierran) | 21 |

### 3.8 Controlador completo

El controlador nuevo pasó las 21 pruebas de requisitos con señales sintéticas y las 7 del sketch en un ESP32 simulado. Entre ellas: 5 min de reposo sin ninguna orden, ninguna orden ante un patrón de cocontracción, timeout a los 15.01 s y parada por comando Serial/entrada BOOT simulada, electrodo suelto, señal en el tope o plana y muestreo atrasado. Con las grabaciones reales reproducidas offline (Tabla 6), cerró la mano con 30 de 36 puños y la abrió con 30 de 36 aperturas. En reposo dio 6 órdenes en 17.0 min (0.35 por minuto), y solo 2 cambiaron la posición simulada de la mano. No hubo paradas ni timeouts falsos.

El equipo confirma que, durante las grabaciones, el control EMG con indicadores LED estaba en marcha y los dedos de la mano se movían en respuesta a la señal. La lectura EMG comienza con la inicialización del sketch LED histórico `Mano_EMG_Original_LEDS.ino`; este inicia automáticamente después de su espera y no requiere botón de inicio. Según el equipo, el cableado sigue el mapa de ese sketch: salidas de los sensores flexor/extensor en GPIO34/35, señales de los servos pulgar/índice/medio/anular/meñique en GPIO23/22/21/19/18 y LEDs en GPIO32/33/26/27/14. El equipo informa que los servos se alimentaban desde una fuente de 5 V; el modelo, la corriente disponible, la topología y el aislamiento no se han verificado. Esta observación corresponde al firmware LED histórico, no al controlador nuevo de esta sección. Los CSV guardan EMG y etiquetas, pero no incluyen ángulo ni estado sincronizado de los servos, así que no permiten calcular un porcentaje de éxito físico por intento ni sustituir el protocolo de 20 pruebas.

En la grabación de las 22:11, el primer puño salió mal y la primera calibración se rechazó; con la segunda pareja de intentos funcionó, como habría pasado al repetir la calibración en el firmware. La grabación excluida de las 21:17 se rechazó en los tres intentos de calibración, así que la mano no se habría movido.

El 83 % de éxito en puños es menor que el 100 % de la regla anterior, pero las aperturas pasaron de 20 a 30 de 36 y las órdenes en reposo bajaron de 70 a 6. Estas cantidades no se contaron igual: la regla anterior contaba cada cruce del umbral y el controlador cuenta una orden por contracción.

**Tabla 6.** Reproducción offline del controlador completo con las grabaciones reales (dos canales).

| Participante | Grabación | Puños que cierran | Aperturas que abren | Órdenes en 2.8 min de reposo | Cambios de la mano en reposo |
|---|---|---|---|---|---|
| P1 | 17:09 | 5/6 | 5/6 | 1 | 0 |
| P1 | 17:33 | 5/6 | 6/6 | 3 | 1 |
| P1 | 17:49 | 6/6 | 5/6 | 1 | 0 |
| P2 | 21:38 | 5/6 | 4/6 | 1 | 1 |
| P2 | 21:50 | 4/6 | 5/6 | 0 | 0 |
| P2 | 22:11 (2.ª calibración) | 5/6 | 5/6 | 0 | 0 |

En modo proporcional con un canal, los puños cerraron la mano del todo en 29 de 36 intentos. Con el veto del extensor, solo 1 de 36 aperturas la cerró al menos un 30 %; sin el veto lo hicieron 20 de 36, porque al abrir también se activa el flexor. Los movimientos de un dedo, que no forman parte del protocolo de abrir y cerrar, dieron 13 órdenes de cerrar y 86 de abrir en 240 intentos, porque usan los mismos músculos.

![Figura 7. Señal cruda, envolvente normalizada con umbrales y posición simulada de la mano](docs/figuras/control_senal_envolvente_umbral.png)

*Figura 7.* Reproducción offline del controlador nuevo con la grabación de P1 de las 17:09: señal cruda, envolvente normalizada a la MVC con los umbrales y posición simulada de la mano con sus órdenes.

### 3.9 Análisis biomecánico y geometría del prototipo

Los 23 STL del conjunto principal tienen hashes SHA-256 idénticos a los 23 STL de la revisión consultada del [repositorio de EthanGL1](https://github.com/EthanGL1/EMG-Robotic-Hand-ESP32/tree/77aea8fb8432b895d8aaeba9d59a5145c8784bc6). Su documentación registra cinco cavidades circulares nominales de 5.10 mm para poleas SG90, la extracción y traslación al origen de un engranaje de 29 mm, la separación de seis cuerpos del conjunto de transmisión y una variante reforzada de muñeca. El equipo confirma que el prototipo sí está impreso; el cotejo de hashes por sí solo documenta geometría, no impresión, ajuste local ni recorrido articular.

Según la descripción del equipo, la mano tiene cinco dedos articulados accionados por servomotores SG90 y tendones de nylon alojados en canales internos de las falanges. La finalidad de esa ruta es proteger los tendones de interferencias externas y mantener el conjunto compacto; esa ventaja funcional no se ha medido. Las longitudes físicas reportadas para pulgar, índice, medio, anular y meñique son 65, 80, 78, 75 y 70 mm, respectivamente. También se reportó una longitud de tendón de 100 mm y un recorrido nominal del actuador de 180°; no se han medido el recorrido efectivo del cable ni la rotación de las articulaciones.

El análisis de cortes a mitad de longitud de los STL estima canales estrechos de aproximadamente 2.1 mm. Las separaciones verticales proyectadas entre la altura de los ejes articulares y la del conducto quedan entre 3.46 y 5.45 mm en los cortes revisados. Son distancias geométricas en una sección 2D: no son brazos de momento ni distancias perpendiculares verificadas entre la línea de tracción y el eje durante el movimiento. La Figura 8 ilustra dos cortes: la familia larga (50.14 mm) con una separación dibujada de 4.44 mm y la familia corta (39.10 mm) con 3.46 mm. Estas etiquetas describen los grupos geométricos de la figura, no las longitudes totales de los dedos reportadas arriba.

Con un radio de enrollamiento **supuesto** de 5 mm y media vuelta nominal (π rad), el desplazamiento lineal ideal es Δx = rθ = 5 mm × π = **15.71 mm**. Para la tensión diferencial ideal de bloqueo se reportó **35.30 N**, lo que implica un par de bloqueo de eje de τ = Fr = 0.1765 N·m (aprox. 1.8 kgf·cm). El radio efectivo, el par del servo instalado y la tensión no se midieron; por tanto, 35.30 N es una estimación condicional, no una fuerza de prensión ni una carga observada. El [SG90 usado como referencia comercial de costo](https://bowtech-ecuador.com/producto/micro-servo-sg90/) publica cifras de torque que no verifican el par asumido; el equipo identifica los servos como SG90, pero la variante y su torque efectivo siguen sin comprobarse.

![Figura 8. Cortes transversales de STL y separaciones geométricas proyectadas a la altura de los ejes](docs/figuras/cortes_transversales_stl.png)

*Figura 8.* Imagen del análisis de cortes transversales aportada por el equipo. El área verde indica el conducto estrecho del tendón (aprox. 2.1 mm); las bandas naranjas representan alturas proyectadas de los ejes articulares. Las flechas ilustran separaciones geométricas, no brazos de momento reales.

Como referencia anatómica, la Tabla 7 resume la extensión (o hiperextensión del pulgar) y flexión medias ± desviación estándar reportadas por Ngeo et al. (2014, Tabla 2) para diez personas sanas. Sirven para contextualizar una futura comparación, no como límites universales ni como objetivos que el prototipo ya haya alcanzado.

**Tabla 7.** Rango articular humano de referencia y estado de medición de la mano robótica.

| Articulación humana | Extensión/hiperextensión (°), media ± DE | Flexión (°), media ± DE | Ángulo medido en el prototipo |
|---|---:|---:|---|
| Pulgar CMC | 9.86 ± 21.17 | 50.06 ± 11.39 | No medido |
| Pulgar MCP | −3.05 ± 4.94 | 56.51 ± 8.34 | No medido |
| Pulgar IP | −4.52 ± 8.40 | 57.27 ± 18.01 | No medido |
| Índice MCP | −39.97 ± 15.00 | 62.29 ± 14.27 | No medido |
| Índice PIP | −14.95 ± 12.42 | 72.55 ± 16.87 | No medido |
| Índice DIP | −16.96 ± 13.97 | 45.51 ± 22.25 | No medido |
| Medio MCP | −34.07 ± 10.29 | 69.39 ± 11.61 | No medido |
| Medio PIP | −16.87 ± 12.88 | 80.07 ± 16.52 | No medido |
| Medio DIP | −15.15 ± 11.77 | 57.07 ± 22.42 | No medido |
| Anular MCP | −26.35 ± 10.71 | 62.51 ± 11.04 | No medido |
| Anular PIP | −15.34 ± 11.44 | 88.58 ± 14.21 | No medido |
| Anular DIP | −14.52 ± 11.36 | 58.94 ± 19.99 | No medido |
| Meñique MCP | −14.31 ± 12.59 | 69.27 ± 6.07 | No medido |
| Meñique PIP | −14.66 ± 12.59 | 72.94 ± 14.27 | No medido |
| Meñique DIP | −10.09 ± 8.45 | 84.54 ± 12.60 | No medido |

CMC: carpometacarpiana; MCP: metacarpofalángica; PIP: interfalángica proximal; DIP: interfalángica distal. La publicación midió el movimiento de cada dedo en el plano de flexión-extensión; no mide esta mano robótica.

En el prototipo todavía no se han medido los grados de libertad mecánicos, el recorrido angular de cada articulación, los brazos de momento efectivos ni las fuerzas de prensión. Los ángulos enviados por `Servo.write` son órdenes del servo, no ángulos de las falanges. Los cinco canales de servo tampoco demuestran cinco grados de libertad independientes. Falta caracterizar el recorrido real del tendón y su radio de enrollamiento bajo carga. Sin el modelo exacto del servo, una curva de torque verificable, la geometría efectiva de poleas/tendones, la fricción y la carga objetivo no se puede estimar el torque articular ni validar una fuerza de prensión.

### 3.10 Costos del prototipo

El equipo reporta un gasto desembolsado de **USD 0**, porque los materiales y el uso del laboratorio de Biomecánica fueron proporcionados por la universidad. Para dejar una referencia de reposición, la Tabla 8 usa precios publicados por tiendas ecuatorianas consultados el 9 de diciembre de 2026. No son comprobantes de compra ni confirman la marca/modelo exacto instalado. La cantidad de PLA es una estimación del inventario geométrico, no una masa pesada después de imprimir.

**Tabla 8.** Gasto reportado por el equipo y precios comerciales de referencia.

| Componente | Cantidad | Precio unitario de referencia (USD) | Subtotal de referencia (USD) | Fuente y límite |
|---|---:|---:|---:|---|
| Placa ESP32 DevKit V1 | 1 | 7.00 | 7.00 | [Iztronics](https://iztronics.vp6s.com/brand/esp32/); la placa física no está identificada. |
| Módulo AD8232 | 2 | 10.75–14.50 | 21.50–29.00 | [Robotics Ecuador](https://roboticsec.com/producto/ad8232-modulo-ecg); el precio cambia entre oferta y regular, y no cotiza electrodos/accesorios por separado. |
| Microservo SG90 | 5 | 2.79 | 13.95 | [Bowtech](https://bowtech-ecuador.com/producto/micro-servo-sg90/); verificar el modelo real de cada servo. |
| Fuente de referencia 5 V, 5 A | 1 | 12.00 | 12.00 | [Pro Electronics](https://electronicsecuador.com/product/fuente-de-poder-5v-5a/); comparador, no identificación de la fuente utilizada ni validación de seguridad. |
| LED indicador de 5 mm | 5 | 0.10 | 0.50 | [Multimport Macas](https://multimportmacas.ec/tienda/Capacitores%20-%20Diodos%20-%20Leds%20-%20Resistencias/LEDBB/); cantidad deducida de los cinco pines LED del sketch. |
| PLA para la mano | 0.632246 kg (estimado) | 25.00/kg | 15.81 | [Agetrónica](https://agetronica.com/producto/filamento-pla-1-75mm-1kg/); material, masa real y ajustes del laminador por confirmar. |
| **Subtotal de los componentes con precio** |  |  | **70.76–78.26** | Excluye envío, electrodos/cables, conectores, resistencias, energía, horas de impresora y mano de obra. No es el costo total del proyecto. |

La BOM ampliada en [`hardware/BOM.csv`](hardware/BOM.csv) separa el desembolso informado por el equipo del precio de reposición y deja sin precio los consumibles o servicios que no se pudieron identificar. La cotización de una fuente 5 V/5 A es solo un comparador: falta confirmar la corriente y topología de la fuente real, y esta cifra no demuestra aislamiento para conectar electrodos.

### 3.11 Evidencia del prototipo impreso

El equipo confirma que la mano ya está impresa. Se reservan estos espacios para insertar fotografías del prototipo antes de la entrega; las imágenes no se han proporcionado todavía.

**Vista frontal del prototipo:** espacio reservado para fotografía.

**Vista lateral con tendones y servos:** espacio reservado para fotografía.

**Montaje de sensores, ESP32 y fuente de 5 V:** espacio reservado para fotografía.

## 4. Discusión

Los resultados muestran que dos canales de EMG de bajo costo bastan para distinguir con fiabilidad dos acciones, cerrar y abrir la mano, cuando el modelo se entrena con datos de la misma persona. Esto es coherente con el uso extendido de rasgos del dominio del tiempo y LDA en el control mioeléctrico (Englehart y Hudgins, 2003; Scheme y Englehart, 2011). Para los dedos, en cambio, el acierto se estanca alrededor del 60 %. La curva de aprendizaje de P1 sugiere que más intentos aportarían pocos puntos, de modo que la limitación principal parece ser la cantidad de canales: dos sensores sobre grupos musculares grandes no separan bien dedos vecinos. Esta conclusión es una hipótesis, porque no se probó con más canales.

La caída del modelo al pasar de P1 a P2, y el aumento de los errores cuando se mezclan personas, muestran que los patrones de activación son propios de cada usuario. En la práctica, cada usuario debe pasar por una sesión de entrenamiento propia, como en los sistemas de reconocimiento de patrones que aprenden los patrones musculares de cada persona (Englehart y Hudgins, 2003). El menor acierto de P2 puede deberse a movimientos menos sostenidos (1.5 a 2.2 s frente a 2.0 a 2.3 s en P1), a aperturas más débiles y a más saturación por movimiento de cables. Con dos personas no es posible separar estas causas.

La comparación con el firmware no es directa. El LDA clasifica intentos ya segmentados, de 0.5 a 3 s después del aviso, mientras que el firmware decide de forma continua sin saber cuándo empieza un movimiento. Aun así, en P1 una sola ventana de 500 ms bastó para acertar puño contra apertura el 92–95 % de las veces, lo que sugiere que un LDA con ventanas deslizantes en el ESP32 abriría la mano mejor que los umbrales. El controlador nuevo, que decide de forma continua con el patrón entre los dos sensores, ya abrió 30 de 36 aperturas en la réplica offline. El equipo confirma movimiento físico con el firmware LED histórico; falta evaluar el controlador nuevo y el LDA en vivo, con estados de servo registrados.

### 4.1 Limitaciones

La principal limitación es el tamaño de la muestra: dos participantes, cada uno grabado en una sola tarde, con 24 intentos por movimiento. Ninguna estimación incluye la variación entre días ni la recolocación de electrodos, dos fuentes conocidas de pérdida de robustez (Scheme y Englehart, 2011). Los rasgos, el clasificador y el subconjunto de cuatro gestos se eligieron mirando los datos de P1, que también se usan para evaluar, lo que introduce un sesgo optimista en sus cifras. La exclusión de la grabación de las 21:17 se decidió después de verla. Las comparaciones de clasificadores son exploratorias y no se corrigieron por comparaciones múltiples. El equipo informa que el firmware LED histórico movía los dedos durante la adquisición, pero ese funcionamiento no se registró con estados sincronizados de los servos ni con el protocolo de la rúbrica (5 min de reposo y 20 intentos). La simulación offline de la regla de umbrales y del controlador nuevo usa el protocolo de OWO.py; además, el umbral de apertura del controlador nuevo se eligió comparando unas pocas opciones con estas mismas grabaciones. Falta compilar y evaluar el controlador nuevo en la mano. Por último, P1 mostró signos de cansancio durante la tarde, y no se normalizó la señal a una contracción voluntaria máxima.

## 5. Conclusiones y próximos pasos

El sistema ya reconoce puño contra apertura en grabaciones nuevas de la misma persona con 88 % a 98 % de acierto, y cumple el requisito de la rúbrica de evaluar a dos personas. Los siete movimientos y los dedos superan con claridad al azar, pero todavía no permiten un control fiable de cada dedo, y los modelos deben entrenarse por persona.

Para la siguiente etapa se proponen cinco pasos:

1. Compilar y cargar `mano_emg_control.ino` en el ESP32 y evaluarlo con la mano real usando el protocolo de la rúbrica (SNR, falsas activaciones en 5 min de reposo y éxito en 20 intentos, en dos personas). Después, probar el LDA de puño contra apertura con los pesos del JSON y una ventana deslizante.
2. Grabar a P1 y P2 en otro día con el mismo protocolo, sosteniendo cada movimiento los 3 s, para medir la validez entre días con los modelos congelados.
3. Fijar mejor cables y electrodos para reducir la saturación y la deriva.
4. Evaluar un tercer canal si el objetivo sigue siendo mover dedos individuales.
5. Dejar por escrito, antes de la próxima validación, los rasgos, el modelo y los criterios de exclusión, para que esa prueba no dependa de decisiones tomadas después de ver los datos.

## Declaraciones

**Autoría y contribuciones.** [PENDIENTE: integrantes del equipo y qué hizo cada uno.]

**Ética y consentimiento.** [PENDIENTE: consentimiento informado de las personas representadas en las grabaciones de P1, P2 y P3, permiso para publicar sus datos y, si corresponde, aprobación del comité de ética.]

**Financiamiento y conflictos de interés.** [PENDIENTE.]

**Uso de inteligencia artificial.** El análisis, el código y el borrador fuente se prepararon con ayuda de Claude (Anthropic). La integración del repositorio, la reproducción local de resultados y la revisión de metadatos bibliográficos recibieron ayuda de OpenAI Codex. El equipo debe revisar cada cifra, línea de código y texto, y es responsable del contenido final; el registro está en `docs/AI_USAGE.md`.

**Disponibilidad de datos y código.** Las grabaciones, los modelos y el código están en el repositorio privado de GitHub (`datos/`, `modelos/` y `src/`). El índice conserva los 19 registros fuente; la copia del repositorio contiene 14 CSV con señal y omite cinco archivos vacíos. El paquete fuente completo se mantiene fuera de esta copia. La apertura pública depende del consentimiento de P1, P2 y P3 y de los permisos correspondientes.

## Referencias

Brodersen, K. H., Ong, C. S., Stephan, K. E., & Buhmann, J. M. (2010). The balanced accuracy and its posterior distribution. En *2010 20th International Conference on Pattern Recognition* (pp. 3121–3124). IEEE. https://doi.org/10.1109/ICPR.2010.764

De Luca, C. J., Gilmore, L. D., Kuznetsov, M., & Roy, S. H. (2010). Filtering the surface EMG signal: Movement artifact and baseline noise contamination. *Journal of Biomechanics, 43*(8), 1573–1579. https://doi.org/10.1016/j.jbiomech.2010.01.027

Englehart, K., & Hudgins, B. (2003). A robust, real-time control scheme for multifunction myoelectric control. *IEEE Transactions on Biomedical Engineering, 50*(7), 848–854. https://doi.org/10.1109/TBME.2003.813539

Hjorth, B. (1970). EEG analysis based on time domain properties. *Electroencephalography and Clinical Neurophysiology, 29*(3), 306–310. https://doi.org/10.1016/0013-4694(70)90143-4

Hudgins, B., Parker, P., & Scott, R. N. (1993). A new strategy for multifunction myoelectric control. *IEEE Transactions on Biomedical Engineering, 40*(1), 82–94. https://doi.org/10.1109/10.204774

Ledoit, O., & Wolf, M. (2004). A well-conditioned estimator for large-dimensional covariance matrices. *Journal of Multivariate Analysis, 88*(2), 365–411. https://doi.org/10.1016/S0047-259X(03)00096-4

Ngeo, J. G., Tamei, T., & Shibata, T. (2014). Continuous and simultaneous estimation of finger kinematics using inputs from an EMG-to-muscle activation model. *Journal of NeuroEngineering and Rehabilitation, 11*, Article 122. https://doi.org/10.1186/1743-0003-11-122

Ojala, M., & Garriga, G. C. (2010). Permutation tests for studying classifier performance. *Journal of Machine Learning Research, 11*(62), 1833–1863. https://www.jmlr.org/papers/v11/ojala10a.html

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*(85), 2825–2830. https://www.jmlr.org/papers/v12/pedregosa11a.html

Phinyomark, A., Phukpattaranont, P., & Limsakul, C. (2012). Feature reduction and selection for EMG signal classification. *Expert Systems with Applications, 39*(8), 7420–7431. https://doi.org/10.1016/j.eswa.2012.01.102

Scheme, E., & Englehart, K. (2011). Electromyogram pattern recognition for control of powered upper-limb prostheses: State of the art and challenges for clinical use. *Journal of Rehabilitation Research and Development, 48*(6), 643–659. https://doi.org/10.1682/JRRD.2010.09.0177
