# Bloques de las grabaciones

Estos 18 archivos son las **6 grabaciones de 2 participantes** partidas en 3 bloques consecutivos: intentos 1–19, 20–38 y 39–56. El bloque 1 incluye la calibración y el bloque 3, el reposo final. [`indice_bloques.csv`](indice_bloques.csv) dice de qué grabación sale cada bloque y cuántos intentos de cada movimiento tiene.

> [!WARNING]
> **No son 18 personas.** Cada bloque pertenece al participante 1 o al participante 2, como indica su nombre. Para evaluar un modelo, no usen bloques de una misma grabación como si fueran independientes: entrenen con unas grabaciones y prueben en otra.

Se regeneran desde `datos/grabaciones/` con `python src/partir_en_bloques.py`.
