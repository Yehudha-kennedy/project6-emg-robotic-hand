# Archivo histórico de grabaciones EMG

Esta copia del repositorio conserva el índice de los **19 registros fuente** y 14 CSV que contienen datos. Los cinco CSV vacíos se omitieron de esta copia porque no contienen señal; sus filas, tamaños originales y MD5 permanecen en `indice_todos_los_csv.csv`. El paquete fuente íntegro se conserva fuera de este repositorio.

El índice conserva los nombres y los hashes MD5 de los CSV fuente y añade las columnas `participante` y `uso` con las asignaciones comunicadas por el equipo. Las primeras cinco filas cronológicas se asignan a P3, aunque dos correspondan a archivos vacíos. Las otras grabaciones históricas con un sensor también se asignan a P3 como pruebas iniciales; la grabación de dos sensores de las 17:41 del 24 de noviembre se asigna a P1 como prueba inicial. Ninguna de estas grabaciones entra en entrenamiento ni en los resultados reportados.

Los archivos fuente históricos de un sensor usan un formato distinto del pipeline principal. Las seis grabaciones completas de dos sensores del 7 de diciembre de 2026 se conservan aquí como originales para reproducir calidad, bloques y simulación del firmware. El entrenamiento principal usa 24 recortes equilibrados en `datos/grabaciones/`, cuatro por cada fuente R. La asignación de participantes, el consentimiento y los permisos de publicación deben confirmarse antes de cualquier divulgación.
