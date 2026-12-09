# Archivo completo de grabaciones EMG

Este directorio conserva **19 grabaciones EMG originales**, sin editar, junto con el índice y el `LEEME.md` entregados. El ZIP y la carpeta original coincidían byte por byte; los 19 hashes MD5 del índice también coinciden con sus archivos.

El archivo reúne 1 grabación del 16 de noviembre, 10 del 24 de noviembre y 8 del 7 de diciembre de 2026. El índice indica cuáles se usaron para entrenar, se excluyeron, quedaron incompletas o vacías, y sus filas, intentos y duración.

Solo las seis grabaciones completas de dos sensores del 7 de diciembre se usan en el entrenamiento de este repositorio. La sesión de P2 de las 21:17 está archivada aquí y también en [`../excluidas/participante2/`](../excluidas/participante2/). Las otras doce grabaciones no se añaden al entrenamiento; entre ellas hay datos de un sensor, archivos vacíos o incompletos y la primera sesión de dos sensores.

Las grabaciones históricas de noviembre tienen `participante = no indicado` en el índice. No se cuentan como sujetos adicionales ni se usan para afirmar que la evaluación abarcó más de dos personas. Los CSV de un sensor tienen un formato distinto que el pipeline actual no procesa.

El workflow de Actions y los modelos siguen usando exclusivamente `datos/grabaciones/`; este archivo sirve para conservar la procedencia y el inventario completo. Los datos son señales de personas reales: el repositorio debe permanecer privado hasta confirmar los permisos correspondientes.
