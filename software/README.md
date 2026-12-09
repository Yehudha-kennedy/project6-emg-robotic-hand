# Adquisición y análisis

El flujo de adquisición que generó los CSV está en [`../adquisicion/`](../adquisicion/): firmware ESP32, `OWO.py`, visualización en vivo y revisión de calidad. El pipeline canónico de datos está en [`../src/`](../src/) e incluye extracción de rasgos, calidad, entrenamiento LDA, validación congelada, división de bloques, figuras y simulación offline del firmware.

Los comandos, dependencias fijadas y límites de cada análisis están en el [README raíz](../README.md) y en el [reporte](../REPORTE.md). La comparación exploratoria de clasificadores y la curva de aprendizaje no tienen scripts fuente en los archivos recibidos; sus dos figuras se conservan como resultados exploratorios sin regeneración automática.
