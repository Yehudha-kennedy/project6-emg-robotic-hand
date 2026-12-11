# Trazabilidad de evidencia — R3

Fuente congelada para resultados del repositorio: [`Yehudha-kennedy/project6-emg-robotic-hand`](https://github.com/Yehudha-kennedy/project6-emg-robotic-hand/tree/741fa5b35f1cae4c0c613275cef32f9393934eb2). La revisión no vuelve a entrenar el LDA ni reejecuta el control; transcribe métricas publicadas y vinculadas con sus fuentes.

| Afirmación del artículo | Evidencia del repositorio | Alcance |
|---|---|---|
| 20 rasgos, filtros, ventana de 0.5–3 s | `src/rasgos_emg.py` | Descripción del extractor: 10 por canal; no es resultado de ablación. |
| LDA con escalado y shrinkage `auto`; validación dejando fuera fuente R | `src/entrenar_modelo.py`; `modelos/README.md` | Tres grupos fuente por código participante; los cuatro M asociados con cada R se agrupan. |
| 7 movimientos: 61.9 % / 50.6 %; 5 dedos: 60.0 % / 59.2 %; binario: 97.9 % / 87.5 %; 4 gestos: 93.8 % / 71.9 % | `REPORTE.md`, Tabla 2; `README.md` | Exactitud balanceada media por participante; subconjunto de cuatro gestos elegido después de examinar P1. |
| Prueba externa congelada P2: 53.6 % siete movimientos; 55.0 % cinco dedos; 87.5 % binario; 68.8 % cuatro gestos | `REPORTE.md`, Tabla 3; `src/validar_modelo.py` | R04–R05 para entrenamiento; una única fuente R06 para prueba; mismo código de participante P2 reportado. |
| Transferencia P1 a tres fuentes P2: 25.0–26.8 % siete movimientos; 56.2–81.2 % binario | `REPORTE.md`, sección 3.4 | Transferencia descriptiva entre códigos de participante; no prueba generalización de una población. |
| 21/21 requisitos sintéticos, 7/7 sketch en ESP32 simulado; 30/36 cierres, 30/36 aperturas; 6 órdenes de reposo / 17.0 min | `docs/CONTROL.md`; `control/pruebas/` | El replay usa formas de onda grabadas; el actuador/ESP32 son simulados. No es una evaluación física. |
| 38.69 % de exactitud agrupada y 22.92 % entre bloques | `reproducibilidad/metrics.csv`, `metrics.json`, `predictions.csv`, `evaluate.py` | Modelo exploratorio de cuatro rasgos proveniente de R2; separarlo del LDA de 20 rasgos. |

Los datos y JSON de participantes no tienen una licencia independiente para reutilización. En el repositorio público, GitHub Actions omite el procesamiento de datos. El permiso de publicación registrado por el titular no constituye por sí solo una aprobación ética ni autorización para entrenamiento alojado.
