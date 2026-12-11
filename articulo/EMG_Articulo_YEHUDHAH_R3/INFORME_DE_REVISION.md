# Informe de revisión — R3

## Alcance de la revisión

Se actualizó el manuscrito IEEE R2 con métodos y resultados contenidos en el repositorio público de Yehudha-kennedy `project6-emg-robotic-hand`, fijado en el commit `741fa5b35f1cae4c0c613275cef32f9393934eb2`. No se alteraron los CSV ni los modelos. El paquete R2 original se conserva en otra carpeta.

## Cambios en el artículo

- Se reorganizaron título, resumen, objetivo y discusión para reflejar el trabajo que ahora está en el repositorio propio.
- Se describió el pipeline LDA de 20 rasgos (10 por canal), con estandarización de entrenamiento y contracción automática, además de sus filtros y ventana.
- Se añadieron los resultados agrupados por grabación fuente, la prueba congelada de P2 en R06, la transferencia entre códigos P1/P2 y la evaluación offline del nuevo controlador.
- Se conservaron los resultados del modelo exploratorio de cuatro rasgos de R2, identificados como análisis diferente y no como comparación directa.
- Se reemplazó la referencia genérica al código de EthanGL1 por dos referencias separadas: el repositorio propio para el proyecto y el repositorio de EthanGL1 para la procedencia histórica de los STL.
- Se actualizó disponibilidad de datos/código y el alcance de las licencias: la autorización pública reportada por el titular no implica licencia general de reutilización para EMG/modelos ni autorización para análisis alojado en GitHub Actions.
- No se incorporaron las cifras de `evaluacion.json`: el archivo no identifica suficientemente el modelo/código, la partición por persona o grabación ni el protocolo de evaluación para respaldar una métrica central del artículo.

## Resultados principales incorporados

El LDA por participante obtuvo exactitud balanceada agrupada por grabación de 61.9 % y 50.6 % en siete movimientos (P1/P2), 60.0 % y 59.2 % en cinco dedos, 97.9 % y 87.5 % en puño contra apertura, y 93.8 % y 71.9 % en cuatro gestos. El resultado de P1 para cuatro gestos es optimista porque ese subconjunto se seleccionó después de examinar P1. El modelo P2 congelado, entrenado con R04–R05, obtuvo 53.6 % en siete movimientos al evaluarse en R06.

La transferencia del modelo P1 a las grabaciones P2 fue baja para siete movimientos (25.0–26.8 %). El controlador nuevo pasó 21/21 verificaciones sintéticas y 7/7 verificaciones con sketch de ESP32 simulado. La reproducción offline obtuvo 30/36 órdenes correctas de cierre, 30/36 de apertura y 0.35 órdenes durante cada minuto de reposo reproducido (6 órdenes en 17.0 min; 2 cambiaron la posición simulada). No se atribuyen esas métricas a una prueba física del controlador nuevo.

El modelo independiente de cuatro rasgos de R2 obtuvo 38.69 % de exactitud agrupada en seis fuentes y 22.92 % de exactitud al transferir entre dos bloques cronológicos provisionales. Sus características, particiones y resumen de métricas son distintos del pipeline LDA del repositorio; el artículo no afirma que la diferencia entre ambos sea una mejora causal del modelo.

## Límites y decisiones de autor

- Los seis registros corresponden a dos códigos de participante según la asignación comunicada por el equipo; la clave histórica no se verificó de forma independiente.
- Hay tres fuentes por código. La evaluación no demuestra generalización a nuevas personas.
- La prueba congelada R06 es una grabación nueva del mismo grupo P2 reportado, no un participante independiente.
- El LDA es offline y no está desplegado en el ESP32. El controlador nuevo está simulado y no ha sido compilado/cargado en el prototipo físico.
- El permiso escrito de publicación y la autorización institucional o del curso fueron confirmados por el titular del repositorio el 10 de diciembre de 2026; la situación de aprobación de comité de ética, la anonimización y la autorización para reutilización general deben describirse según los registros reales del equipo.
- Los nombres, contribuciones, declaraciones de autores y la interpretación de los resultados requieren revisión y aprobación de los autores antes de enviar el artículo.

## Revisión técnica de esta entrega

Tectonic 0.16.9 compiló `main.tex` y `institutional.tex` en PDF A4 de 14 páginas cada uno. No se observaron referencias sin resolver ni avisos `Overfull`; el motor sí reporta avisos no bloqueantes de espaciado `Underfull` y perfiles ICC de algunas imágenes. Se renderizaron e inspeccionaron todas las páginas de ambas versiones en hojas de contacto y se revisaron con mayor resolución las páginas del resumen, métricas, conclusión y referencias. No se observaron páginas en blanco inesperadas, cortes de figuras ni desbordamientos de tabla.

No se reentrenaron modelos ni se ejecutaron pruebas de hardware. Las métricas integradas proceden de los reportes y scripts del commit público indicado arriba; la reproducibilidad del artículo R2 de cuatro rasgos se conserva aparte. `evaluacion.json` no se usó como resultado principal porque no permite vincular las métricas de forma verificable con un modelo, código y protocolo de partición.
