# Datos

- [`grabaciones/`](grabaciones): Muestras 1–24 del conjunto principal, 12 por participante y cuatro por cada una de seis fuentes (336 intentos en total).
- [`bloques/`](bloques): las seis fuentes completas archivadas, partidas en 18 bloques. No son 18 personas ni se usan para la validación principal.
- [`excluidas/`](excluidas): CSV de la sesión de las 21:17 del participante 2, separada del entrenamiento para poder reproducir la decisión de exclusión.
- [`archivo_completo/`](archivo_completo): índice de los 19 registros originales, 14 CSV con datos, hashes y el `LEEME.md` de la fuente. Los cinco CSV vacíos se omitieron de la copia del repo; sus metadatos siguen en el índice. Las pruebas iniciales asignadas a P3 y la sesión de 17:41 asignada a P1 no entran en el entrenamiento.
- [`submuestras_equilibradas/`](submuestras_equilibradas): paquete entregado, manifiestos originales e índice que enlaza cada muestra con las filas de su fuente.

El protocolo, las columnas de los CSV y la calidad de cada grabación están en el [README principal](../README.md#-datos) y en el [reporte](../REPORTE.md).

> [!IMPORTANT]
> Son señales de personas reales. La persona responsable del repositorio confirmó el 10 de diciembre de 2026 consentimiento escrito y autorización institucional o del curso para publicarlas junto con sus metadatos y los parámetros LDA derivados. Los datos no reciben una licencia MIT ni otra licencia de reutilización. La sesión excluida no se usa para entrenamiento ni se parte en bloques. Véase [el registro de publicación](../docs/DATA_RELEASE.md).
