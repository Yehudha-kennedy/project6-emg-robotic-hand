# resumen_actions.py
# Resumen en Markdown para GitHub Actions: compara los modelos recien entrenados con los guardados en el repositorio,
# muestra la validacion agrupada por origen y repite la validacion externa congelada P2 v2.
# Sale con codigo 1 si algun modelo no se reproduce (asi el workflow queda en rojo).
#
# Uso (desde la raiz del repositorio):  python src/resumen_actions.py salida modelos >> "$GITHUB_STEP_SUMMARY"

import os, sys, glob, json
import numpy as np
from rasgos_emg import leer, COLUMNAS

nuevos, guardados = sys.argv[1], sys.argv[2]
RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TAREAS = ["7 movimientos", "5 dedos", "puno vs apertura", "4 gestos"]
NOMBRE = {"7 movimientos": "7 movimientos", "5 dedos": "5 dedos", "puno vs apertura": "Puño vs apertura", "4 gestos": "4 gestos"}
AZAR = {"7 movimientos": 14, "5 dedos": 20, "puno vs apertura": 50, "4 gestos": 25}


def predecir(m, X):
    z = (X - np.array(m["media"])) / np.array(m["escala"])
    return np.array(m["clases"])[np.argmax(z @ np.array(m["pesos"]).T + np.array(m["sesgo"]), axis=1)]


def exactitud_balanceada(real, pred):
    return 100 * np.mean([np.mean(pred[real == c] == c) for c in np.unique(real)])


ok = True
print("\n## Reproducibilidad de los modelos\n")
print("| Modelo | Tareas y variantes | ¿Igual al guardado? |\n|---|---|---|")
modelos = {}
for ruta in sorted(glob.glob(os.path.join(nuevos, "modelo_lda_*.json"))):
    nombre = os.path.basename(ruta)
    a = json.load(open(ruta, encoding="utf-8")); modelos[nombre] = a
    ref = (os.path.join(guardados, "historial", nombre)
           if nombre == "modelo_lda_participante2_v2.json" else os.path.join(guardados, nombre))
    if not os.path.exists(ref):
        print(f"| `{nombre}` | — | sin modelo guardado para comparar |"); continue
    b = json.load(open(ref, encoding="utf-8"))
    iguales = all(np.allclose(a["modelos"][t][v][k], b["modelos"][t][v][k], rtol=1e-5, atol=1e-6)
                  for t in a["modelos"] for v in a["modelos"][t] for k in ("media", "escala", "pesos", "sesgo"))
    n = sum(len(a["modelos"][t]) for t in a["modelos"])
    print(f"| `{nombre}` | {n} | {'✅ sí' if iguales else '❌ no'} |")
    ok &= iguales

print("\n## Acierto esperado por fuente R\n")
print("Validación agrupada: las cuatro muestras asociadas con cada R quedan juntas en el pliegue de prueba (variante cruda; entre paréntesis, normalizada).\n")
principales = {n:m for n,m in modelos.items() if n in ("modelo_lda_participante1.json", "modelo_lda_participante2.json")}
cab = [n.replace("modelo_lda_", "").replace(".json", "").replace("participante", "Participante ") for n in principales]
print("| Tarea (azar) | " + " | ".join(cab) + " |\n|---|" + "---|" * len(cab))
for t in TAREAS:
    celdas = [f"{m['esperado_pct'][t]['crudo']:.1f} % ({m['esperado_pct'][t]['normalizado']:.1f} %)" for m in principales.values()]
    print(f"| {NOMBRE[t]} ({AZAR[t]} %) | " + " | ".join(celdas) + " |")

v2 = modelos.get("modelo_lda_participante2_v2.json")
fuente_r06 = os.path.join(RAIZ, "datos", "archivo_completo", "2026-12-07_dos_sensores", "participante2", "emg_dual_20261207_221121.csv")
if v2 and os.path.exists(fuente_r06):
    D = leer(fuente_r06)
    print("\n## Validación externa congelada P2 v2\n")
    print(f"Entrenado con {', '.join(v2['entrenamiento'])}; probado una vez en la fuente completa R06 (`{os.path.basename(fuente_r06)}`). Las Muestras 21–24 no entraron en entrenamiento.\n")
    print("| Tarea (azar) | Obtenido | Esperado |\n|---|---|---|")
    for t in TAREAS:
        m = v2["modelos"][t]["crudo"]; T = D[D.clase.isin(m["clases"])]
        acc = exactitud_balanceada(T.clase.to_numpy(), predecir(m, T[COLUMNAS].to_numpy()))
        print(f"| {NOMBRE[t]} ({AZAR[t]} %) | {acc:.1f} % | {v2['esperado_pct'][t]['crudo']:.1f} % |")

if not ok:
    print("\n> ❌ Algún modelo entrenado aquí no coincide con el guardado en `modelos/`. Revisa los datos o el código.")
sys.exit(0 if ok else 1)
