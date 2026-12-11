# Artículo EMG — revisión R3

Esta versión incorpora al manuscrito los resultados verificables del repositorio público de Yehudha-kennedy y distingue el reconocimiento LDA del control por reglas. El paquete original R2 se conserva sin cambios en la carpeta de trabajo del proyecto.

## Archivos

- `manuscrito/main.tex` y `manuscrito/main.pdf`: artículo IEEE editable y compilado.
- `manuscrito/institutional.tex` y `manuscrito/institutional.pdf`: variante institucional.
- `manuscrito/references_ieee.tex` y `references.bib`: bibliografía y referencias versionadas.
- `reproducibilidad/`: exportaciones, métricas, predicciones y scripts del análisis exploratorio de cuatro rasgos de R2.
- `REPRODUCIBILITY_EVIDENCE_R3.md`: trazabilidad de las métricas incorporadas desde el repositorio.
- `INFORME_DE_REVISION.md`: alcance, cambios, limitaciones y revisión de esta versión.

## Compilar

Desde `manuscrito/`, ejecutar `tectonic main.tex` y `tectonic institutional.tex`. También se puede usar `pdflatex` dos veces en cada archivo si la distribución LaTeX tiene instalados los paquetes del artículo.

## Datos y resultados

Los resultados LDA y de reproducción de control se citan desde el repositorio público, congelado en el commit incluido en el artículo. Este paquete no duplica los CSV fisiológicos ni los JSON de modelos. El análisis de cuatro rasgos conserva su procedencia R2 y se presenta como exploratorio, sin compararlo directamente con el LDA del repositorio.
