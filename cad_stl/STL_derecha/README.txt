i2Hand DERECHA + ANTEBRAZO INMOOV V4 + SG90
VERSIÓN FINAL ÚNICA | Rev. 2026-12-08 | PLA / relleno 20 %
=====================================================

1. EMPEZAR AQUÍ
Conjunto de mano derecha i2Hand, mecanismo i2 de muñeca, carcasa V4 y RotaWrist3 reforzada. Incluye las cinco poleas adaptadas a SG90 y el engranaje principal i2 individual de 29 mm. Se han unido los archivos proporcionados, no se han añadido piezas de la mano antigua S.A.R.R.A. ni se ha escalado la mano. El alcance es el conjunto de STL aportado, no un kit de hardware certificado.

IMPRIMIR las carpetas 01 a 04 una vez por archivo. Son 23 STL de producción, con 48 cuerpos geométricos (algunos son pre-soportes o conjuntos). No equivale a 48 componentes funcionales. Las cinco poleas están en un único archivo. Los siete cuerpos del archivo i2_WristGearV1 se han separado en siete STL para facilitar impresión selectiva: NO imprimir también el original de siete cuerpos. Si ya imprimiste alguna parte, no repetirla.

La selección fabricable consta de 23 archivos STL; `Documentacion/` y este README son materiales de apoyo, no piezas imprimibles. No hay versiones alternativas, bandejas duplicadas ni piezas de prueba en la selección. Imprimir una vez cada archivo (los conjuntos multicuerpo ya incluyen todas sus unidades).

2. ORGANIZACIÓN
01_Mano_i2Hand: palma estructural i2_WristLargeV2, adaptador 1109MG, dedos, puntas, cubiertas, poleas SG90.
02_Transmision_i2: engranaje principal individual y seis cuerpos restantes del juego original. Nombres por dimensiones en los seis cuerpos para no inventar funciones no verificadas. Consultar guía de i2 para su identificación.
03_Antebrazo_V4: RobPart2, 3, 4, 5 y RobCap3.
04_Muneca_Refuerzo: RotaWrist1V4, RotaWrist2V3 y RotaWrist3V3_i2_Reforzado de la Fase III.
Documentacion: guía de impresión, inventario CSV, estimación de material, render de las mallas y reglas de validación incorporadas a este README. No se incluye electrónica, servos ni tornillería como STL.

3. POLEAS DE SERVOMOTOR SG90: Ø 5,1 mm
Interpretación de la medida indicada por el usuario: diámetro INTERIOR del alojamiento del eje, no diámetro exterior de la rueda. Se conserva su envolvente de aproximadamente 16,994 × 17,000 × 10,004 mm. Se modificaron localmente solo los vértices del alojamiento inferior, en las cinco poleas del STL SG90_4p8mm aportado, entre z=0 y z≈4,254 mm. El resto de la geometría y la posición de los agujeros de tornillo permanecen sin cambio. No reescalar el STL.
- Versión final incluida en 01: circular nominal 5,10 mm; diámetro libre medido ~5,099 mm y máximo ~5,106 mm a z=1 mm. El perfil dentado de esa cavidad se sustituye por círculo. Una unión circular NO garantiza transmisión de par: utilizar una fijación mecánica adecuada (p. ej. un adaptador de eje/horn compatible y su tornillo, si el diseño lo permite) y probar que no patina.
- Probar primero UNA polea del juego final: en el laminador, dividir el STL de cinco poleas en objetos y seleccionar una. Si el ensayo es correcto, imprimir las cuatro restantes, no repetir la primera. Medir el eje real del SG90 y su perfil, profundidad, tornillo, juego axial y radio de giro. No forzar el montaje ni confiar en un ajuste de fricción. Si el eje mide 5,10 mm reales, una cavidad nominal de 5,10 mm puede quedar apretada por contracción y resolución FDM; calibrar compensación de agujeros en el laminador con una prueba, no escalar toda la rueda. El adaptador i2_Adapter1109MG es original y no está certificado para SG90.

4. ENGRANAJE Y UNIÓN CON EL ANTEBRAZO
El engranaje principal i2_Engranaje_Principal_29mm.stl se extrajo del cuerpo de 29,040 × 29,040 × 21,000 mm del archivo i2_WristGearV1. No se alteraron las dimensiones ni el dentado. Sólo se trasladó al origen de impresión. Cuello nominal ~20,999 mm, alojamiento RotaWrist2 ~21,605 mm y RotaWrist3 ~21,628 mm según la auditoría de Fase III (holguras diametrales nominales 0,606 y 0,629 mm). Confirmar ajuste axial y fijación física. No sustituir el engranaje i2 por WristGearsV5 antiguo.
La muñeca reforzada tiene altura nominal 43,606 mm. Su modificación previa se conserva byte por byte. No se ha vuelto a ejecutar la simulación de Fase III; los resultados previos documentados no son una certificación de resistencia ni de la transmisión montada.

5. CONSUMO TOTAL DE PLA — PERFIL 20 %
Datos del usuario: 380 + 170 + 30 = 580 g (no se indicó qué grupo corresponde a cada cantidad).
Material: PLA, densidad asumida 1,24 g/cm³ (0,00124 g/mm³), filamento nominal 1,75 mm. Ajustar a marca real.
Volumen sólido total de las mallas de producción: 664.02 cm³. Masa a 100 % sólido, sin soportes añadidos: 823.38 g.
Estimación del perfil solicitado: 632.25 g de PLA (20 % de relleno en todas las piezas, con 4–5 perímetros y tapas de al menos 0,8 mm). Diferencia frente a los 580 g del usuario: +52.25 g (+9.0 %).

Grupo | STL | PLA estimado al 20 % (g) | PLA sólido (g)
Mano i2Hand | 7 | 241.70 | 353.71
Poleas SG90 | 1 | 9.18 | 10.94
Transmisión i2 | 7 | 40.22 | 46.18
Antebrazo V4 | 5 | 260.06 | 316.50
Muñeca RotaWrist | 3 | 81.09 | 96.06
TOTAL | 23 | 632.25 | 823.38
Mano completa con poleas y transmisión (01+02): 291.09 g estimados.
Antebrazo y muñeca reforzada (03+04): 341.15 g estimados.
Reserva de 10–15 %: 695.47–727.08 g totales. Disponer de una bobina de 1 kg de PLA es prudente.
Método: masa sólida exacta de malla × [1 − (1 − 0,20) × fracción de núcleo]. La fracción de núcleo procede de cortes transversales (paso máximo aproximado 2 mm), erosión de contornos por perímetros × 0,42 mm y verificación de tapas a ±0,8 mm. Se reutilizaron las fracciones ya calculadas para las piezas que tenían relleno parcial y se recalcularon las de las ocho piezas previamente macizas. El 20 % se aplica al interior, no a todo el volumen de las mallas; las paredes y tapas cuentan como material sólido. Se incluyen pre-soportes integrados, no soportes añadidos, brim, purga ni fallos. La estimación NO procede de G-code ni de laminado real. El render es visual, no una medición de filamento. Confirmar gramos en Cura/OrcaSlicer/PrusaSlicer con todas las placas. Se cuenta únicamente el conjunto final de 23 STL.

PERFIL DE IMPRESIÓN DEFINITIVO DEL PROYECTO
PLA; 20 % de relleno giroide para TODAS las piezas; escala XYZ 100 %; boquilla 0,4 mm; ancho de línea 0,42 mm; filamento 1,75 mm; boquilla 200–215 °C y cama 50–60 °C como punto inicial; capas 0,20 mm en mano/carcasa y 0,16 mm en poleas/transmisión/muñeca; 4 perímetros en mano y carcasa, 5 en adaptadores, poleas, transmisión y muñeca; tapas superior/inferior ≥0,8 mm. Consultar Documentacion/Guia_impresion_y_montaje.md.
El 20 % solicitado es un perfil de prototipo, NO un aval de resistencia. En particular engranajes, poleas, pernos impresos y orejetas deben probarse sin carga. Si fallan, utilizar refuerzo localizado o relleno más alto y recalcular consumo; no usar bajo carga hasta validar. Las reglas de seguridad y los resultados geométricos de la Fase III se resumen a continuación; el único perfil de impresión de este paquete es 20 %.

6. REFERENCIAS Y VALIDACIÓN
Origen: cuatro ZIP y un STL adjuntados por el usuario. Los duplicados de nombre y SHA-256 idéntico se han eliminado de la selección de impresión. Revisiones geométricas previas del proyecto reportaron mallas legibles, cerradas y con volumen; en este cierre se volvieron a comprobar la cantidad, longitud, triángulos binarios y SHA-256, sin repetir el análisis topológico ni modificar las mallas. El control de topología no certifica autointersecciones, resistencia, tolerancias de impresión ni funcionamiento cinemático. Las medidas están en milímetros nominales y el STL no guarda unidad interna. Mantener escala 100 %.
Autoría original atribuida a Gaël Langevin / InMoov; se conserva CC BY-NC 3.0 para las mallas InMoov. Seis archivos (robpart2V4, robpart3V4, robpart4V4, robpart5V4, RotaWrist1V4 y RotaWrist2V3) tienen SHA de Git blob idéntico a archivos del repositorio público fiifidawson/S.A.R.R.A en el commit e7af02821fb1813cdce1e0e7c977571ef15ef1dc. Su README también identifica la mecánica como InMoov. Esto acredita copias idénticas disponibles en ese repositorio, no la ruta de origen de esta selección ni autoría S.A.R.R.A; su licencia MIT raíz no sustituye los términos de los diseños InMoov. Se reconoce a Fiifi Dawson / S.A.R.R.A como ubicación secundaria de esos archivos. Modificaciones: RotaWrist3 Fase III y alojamiento de poleas SG90 a 5,1 mm. Fuentes de montaje: https://inmoov.fr/hand-i2/ ; https://inmoov.fr/rotational-wrist/ ; https://inmoov.fr/hand-and-forarm/ . Consultar las reglas de ensamblaje y validación de este README y la guía incluida.

7. REGLAS DE ENSAMBLAJE Y VALIDACIÓN
- Configuración: mano derecha i2Hand con SG90 en la palma; sin motor adicional de giro longitudinal de la muñeca. No incluye hardware, electrónica, tornillería ni certificación de bloqueo o retención axial. Algunos cuerpos del juego i2 pueden no requerirse en una muñeca pasiva.
- RotaWrist3 reforzada: 47,200 × 44,331 × 43,606 mm. Ligamento mínimo local medido previamente en 26 cortes: 3,143 mm. En la auditoría de Fase III se registraron 91 posiciones de flexión entre −45° y +45° (1° por paso) sin contacto superficial detectado palma/R3; no es prueba de movimiento continuo ni resistencia. No se repitió esa simulación para este ZIP; se conserva la malla auditada.
- R3: abertura nominal del perno de 8,039 mm, palma ~8,000 mm. Medir el perno M8 real y sus orejetas; la diferencia de ancho no certifica holgura. Probar primero el conector reforzado a escala real sin carga ni alimentación; no perforar ni forzar la mano.
- Presentar el engranaje i2 en RotaWrist2 y fijarlo a RotaWrist3 según guía i2 (M3 × 12 mm de referencia). Confirmar longitud, profundidad y coincidencia de fijaciones; verificar piñón, retención, bloqueo pasivo y paso de cables. No se certifica la transmisión ensamblada. No dejar el engranaje libre bajo carga.
- Retirar los pre-soportes originales conforme al manual (RotaWrist1 incluye un cuerpo de pre-soporte). Unir RobPart2 + RobPart5 y RobPart3 + RobPart4; presentar RobCap3 y RotaWrist1/2 antes de fijar. Utilizar adhesivo compatible con PLA solo en uniones permanentes previstas; no en engranajes ni tapas de mantenimiento. Medir fijaciones periféricas antes de comprar tornillos (el manual original utiliza tres).
- Enrutar cables SG90 y tendones sin pinzamientos, tracción, aristas ni torsión. Comprobar el paso de conectores y el movimiento sin alimentación antes del cierre. Calibrar límites de cada servo; detener alimentación ante calentamiento o atasco.
- Validar resistencia, orientación de capas y retención en banco con carga gradual después de comprobar el ajuste. No usar en personas ni bajo carga sin ensayos. No se ha realizado FEA ni validación física integral. El perfil del 20 % es de prototipo, no certificación estructural.

8. DOCUMENTACIÓN FINAL
Documentacion/Guia_impresion_y_montaje.txt: instrucciones de impresión, ensamblaje, calibración y pruebas.
Documentacion/Inventario_STL.csv: dimensiones, cantidades, huellas SHA-256 y consumo estimado de cada uno de los 23 STL.
Documentacion/Consumo_PLA_por_grupo.csv: resumen al 20 %.
Documentacion/Inventario_visual_STL.png: render de las mallas definitivas y pesos estimados actualizados al 20 %. No representa un montaje dimensional validado.
Los únicos STL que deben imprimirse están en las carpetas 01 a 04. No contiene archivos históricos ni complementarios de impresión.
