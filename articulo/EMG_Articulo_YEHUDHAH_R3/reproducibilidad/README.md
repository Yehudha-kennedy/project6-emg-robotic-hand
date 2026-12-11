# Reproducibilidad de la evaluación R2

Fuente congelada: https://github.com/EthanGL1/EMG-Robotic-Hand-ESP32/tree/9383902f0d92ef17e91b25da7b54088ea905fe59

Los 24 archivos se ubican en `datos/muestras_equilibradas/muestras/`. No se redistribuyen los CSV fisiológicos. `participant_mapping_provisional.csv` es una hipótesis cronológica; no es una clave confirmada de participantes. `audit_rows.csv` registra la inspección remota completa de cada CSV. `rasgos_extraidos.txt` contiene los cuatro rasgos por ensayo calculados sobre los CSV remotos, redondeados a tres decimales, transferidos al entorno local. Cada línea contiene ID de submuestra y ensayos separados por punto y coma: repetición, clase (0–6), cuatro rasgos multiplicados por 1000. El orden de clases se define en `evaluate.py`.

## Ejecución

Con Python y las dependencias de `environment.txt`:

```sh
python evaluate.py
python filter_response.py
python geometry.py
```

Para regenerar los rasgos directamente desde una copia local del repositorio congelado:

```sh
python evaluate.py --csv-dir /ruta/al/repositorio/datos/muestras_equilibradas/muestras
```

La segunda vía está implementada pero no se ejecutó aquí contra una copia local de los 24 CSV. La primera sí se ejecutó, y reproduce las métricas de la revisión desde los rasgos extraídos. El extractor de 30 rasgos del repositorio **no** forma parte de esta evaluación de cuatro rasgos. No confundir estos resultados con el algoritmo embebido ni con éxito físico de movimiento. Las matrices `_counts.csv` conservan los recuentos, `_normalized.csv` porcentajes por fila y `_class_metrics.csv` resultados por clase. `predictions.csv` conserva cada predicción retenida para los tres protocolos. Se deben confirmar los bloques con los autores antes de interpretar los resultados como evaluación por persona.

`ENSAYOS_REPETIBILIDAD.xlsx` es una plantilla de registro experimental, no resultados. `geometry.py` reproduce ángulos proyectados a partir de fotografías existentes, no rangos articulares tridimensionales. `filter_response.py` verifica coeficientes y reconstruye la respuesta digital teórica; no mide la latencia física.
