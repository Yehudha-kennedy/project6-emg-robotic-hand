# Manifiestos de las 24 submuestras EMG equilibradas

Conjunto derivado del archivo entregado por el equipo EMG_24_submuestras_equilibradas.zip. Se conserva su LEEME.txt y sus tres manifiestos originales.

## Qué contiene

Son **24 submuestras**, no 24 pacientes: cuatro recortes de cada una de seis grabaciones fuente. Cada CSV tiene 98 000 filas, 14 ensayos (dos repeticiones de cada uno de siete gestos) y el mismo esquema de ocho columnas que las grabaciones completas. No se añadieron sujetos ni señales nuevas.

Los 24 CSV son las entradas principales de entrenamiento y están organizados en `datos/grabaciones/participante1/` y `datos/grabaciones/participante2/`. Esta carpeta conserva el paquete original y sus manifiestos. Los hashes SHA-256 de los seis archivos fuente coinciden con los CSV completos preservados en `datos/archivo_completo/2026-12-07_dos_sensores/`. El cruce de origen con las asignaciones actuales del proyecto es:

| Registro | Archivo fuente del proyecto | Asignación actual |
| --- | --- | --- |
| R01 | emg_dual_20261207_170911.csv | P1 |
| R02 | emg_dual_20261207_173318.csv | P1 |
| R03 | emg_dual_20261207_174924.csv | P1 |
| R04 | emg_dual_20261207_213845.csv | P2 |
| R05 | emg_dual_20261207_215027.csv | P2 |
| R06 | emg_dual_20261207_221121.csv | P2 |

Esta asignación se deriva de los hashes contra las grabaciones completas del repositorio; los manifiestos recibidos se preservan sin alterar y dejan participante_id como no confirmado.

## Uso y límites

Las filas de cada submuestra proceden de segmentos de las grabaciones originales y conservan sus tiempos, etiquetas, repeticiones y fases. Consulta manifest_ensayos.csv para los límites de cada segmento. Las partes de una misma grabación pueden no ser contiguas; no generes ventanas que crucen sus límites.

Las muestras se incorporaron como conjunto principal y los modelos se volvieron a entrenar. Cada archivo Mxx aporta 14 intentos; los cuatro cortes de un R se agrupan como una unidad en validación. No dividas M01–M24 al azar ni los describas como 24 personas. Los 18 bloques se siguen derivando de las seis fuentes completas archivadas y se reservan para compatibilidad, no para validación independiente.
