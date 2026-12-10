# validar_modelo.py
# Prueba un modelo CONGELADO (el JSON de entrenar_modelo.py) en grabaciones nuevas, sin volver a entrenar.
#
# Uso (desde la carpeta raiz del repositorio; en Windows, py en vez de python):
#   python src/validar_modelo.py modelos/modelo_lda_participante2.json ruta/emg_dual_NUEVA.csv [otra.csv ...]
#   --figura ruta/salida.png  (opcional; una figura por grabacion si se omite)
# Requisitos: python3 -m pip install numpy pandas scipy matplotlib   (no hace falta scikit-learn)
#
# Para cada grabacion nueva: acierto (exactitud balanceada) de cada tarea y variante frente al esperado,
# y una figura validacion_<grabacion>.png con la matriz de confusion de 7 movimientos y el resumen.

import sys, os, glob, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rasgos_emg import leer, normalizar_por_sesion, COLUMNAS

if len(sys.argv) < 3:
    print("Uso: python3 validar_modelo.py modelo.json grabacion_nueva.csv [otra.csv ...]"); sys.exit(1)
modelo = json.load(open(sys.argv[1], encoding="utf-8"))
args = list(sys.argv[2:])
figura_personalizada = None
if "--figura" in args:
    i = args.index("--figura")
    if i + 1 >= len(args):
        print("Falta la ruta después de --figura."); sys.exit(1)
    figura_personalizada = args[i + 1]
    del args[i:i + 2]
if not args:
    print("Indica al menos una grabación para validar."); sys.exit(1)
if modelo["rasgos"] != COLUMNAS:
    print("El modelo se entreno con otros rasgos; usa el rasgos_emg.py que vino con el modelo."); sys.exit(1)
ORD = ["pulgar", "indice", "medio", "anular", "menique", "puno", "extension"]
NOM = dict(zip(ORD, ["Pulgar", "Índice", "Medio", "Anular", "Meñique", "Puño", "Abrir"]))
TAREA = {"puno vs apertura": "Puño vs apertura"}


def predecir(m, X):
    z = (X - np.array(m["media"])) / np.array(m["escala"])
    return np.array(m["clases"])[np.argmax(z @ np.array(m["pesos"]).T + np.array(m["sesgo"]), axis=1)]


def exactitud_balanceada(real, pred):
    return 100 * np.mean([np.mean(pred[real == c] == c) for c in np.unique(real)])


ya_usadas = set(modelo["entrenamiento"]) | set(modelo.get("otra_persona", []))
todas = []
for archivo in [p for a in args for p in (sorted(glob.glob(a)) or [a])]:   # acepta "*.csv" tambien en Windows
    nombre = os.path.basename(archivo)
    if nombre in ya_usadas:
        print(f"\nAVISO: {nombre} se uso para entrenar el modelo; su resultado NO es una validacion externa.")
    D = leer(archivo)
    N = normalizar_por_sesion(D)
    filas, pred7 = [], None
    for tarea, variantes in modelo["modelos"].items():
        for var, m in variantes.items():
            T = N if var == "normalizado" else D
            T = T[T.clase.isin(m["clases"])]
            if T.clase.nunique() < len(m["clases"]):
                print(f"{nombre}: faltan clases para '{tarea}'; se salta."); break
            p = predecir(m, T[COLUMNAS].to_numpy())
            filas.append({"tarea": tarea, "variante": var, "intentos": len(T),
                          "acierto": exactitud_balanceada(T.clase.to_numpy(), p),
                          "esperado": modelo["esperado_pct"].get(tarea, {}).get(var, np.nan),
                          "azar": 100 / len(m["clases"])})
            if tarea == "7 movimientos" and var == "crudo":
                pred7 = (T.clase.to_numpy(), p)
    R = pd.DataFrame(filas); R.insert(0, "grabacion", nombre)
    if nombre not in ya_usadas:
        todas.append(R)
    print(f"\n=== {nombre}: {len(D)} intentos ===")
    print(R.drop(columns="grabacion").round(1).to_string(index=False))

    # Figura: matriz de confusion de 7 movimientos (crudo) y acierto obtenido frente al esperado
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.2), gridspec_kw={"width_ratios": [1, 1.1]})
    if pred7 is not None:
        real, p = pred7
        cl = [c for c in ORD if c in set(real)]
        M = np.array([[np.mean(p[real == r] == q) * 100 for q in cl] for r in cl])
        a1.imshow(M, cmap="Blues", vmin=0, vmax=100)
        a1.set_xticks(range(len(cl)), [NOM.get(c, c) for c in cl], rotation=30, ha="right")
        a1.set_yticks(range(len(cl)), [NOM.get(c, c) for c in cl])
        for i in range(len(cl)):
            for j in range(len(cl)):
                if M[i, j] >= 0.5:
                    a1.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=9,
                            color="white" if M[i, j] >= 55 else "#1b1b1b", fontweight="bold" if i == j else "normal")
        a1.set_title(f"7 movimientos, variante cruda: {exactitud_balanceada(real, p):.0f} %", loc="left", fontsize=11, pad=18)
        a1.set_xlabel("Predicho"); a1.set_ylabel("Real (% de cada fila)")
    S = R[R.variante != "crudo + otra persona"].copy()
    y = np.arange(len(S))[::-1]
    colores = ["#2a78d6" if v == "crudo" else "#9fc3ee" for v in S.variante]
    a2.barh(y, S.acierto, color=colores, height=0.62)
    a2.scatter(S.esperado, y, marker="|", s=260, color="#1b1b1b", zorder=3, label="esperado")
    a2.scatter(S.azar, y, marker="|", s=160, color="#898781", zorder=3, label="azar")
    for yi, v in zip(y, S.acierto):
        if v >= 14:
            a2.text(v - 1.5, yi, f"{v:.0f} %", va="center", ha="right", fontsize=9, color="white", fontweight="bold")
        else:
            a2.text(v + 1.5, yi, f"{v:.0f} %", va="center", fontsize=9)
    a2.set_yticks(y, [f"{TAREA.get(t, t)} ({v})" for t, v in zip(S.tarea, S.variante)], fontsize=9)
    a2.set_xlim(0, 110); a2.set_xlabel("Acierto en la grabación nueva (%)")
    for sp in ("top", "right"):
        a2.spines[sp].set_visible(False)
    a2.set_title("Obtenido (barra), esperado (raya negra) y azar (raya gris)", loc="left", fontsize=11, pad=18)
    fuentes = "–".join(modelo.get("grupos_fuente", [])) or "origen no registrado"
    fig.suptitle(f"Validación externa · modelo congelado ({fuentes}): {nombre}", x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    ruta_figura = figura_personalizada or f"validacion_{os.path.splitext(nombre)[0]}.png"
    os.makedirs(os.path.dirname(os.path.abspath(ruta_figura)), exist_ok=True)
    fig.savefig(ruta_figura, dpi=150)
    plt.close(fig)
    print(f"Guardado: {ruta_figura}")

if len(todas) > 1:
    T = pd.concat(todas)
    print("\n=== Media de las grabaciones nuevas ===")
    print(T.groupby(["tarea", "variante"], sort=False)[["acierto", "esperado"]].mean().round(1).to_string())
