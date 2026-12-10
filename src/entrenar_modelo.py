# entrenar_modelo.py
# Entrena modelos LDA con las Muestras 1–24. Las cuatro muestras Mxx asociadas con cada R se validan juntas.
# Despues se prueban en grabaciones nuevas con validar_modelo.py, sin volver a entrenar.
#
# Uso (desde la carpeta raiz del repositorio; en Windows, py en vez de python):
#   python src/entrenar_modelo.py "datos/grabaciones/participante1/*.csv" \
#          --extra "datos/grabaciones/participante2/*.csv" --salida modelos/modelo_lda_participante1.json
#   --extra: grabaciones de OTRO participante; solo se suman en la variante "crudo + otra persona" de puno vs apertura
# Requisitos: python3 -m pip install numpy pandas scipy scikit-learn
#
# Para cada tarea guarda dos variantes:
#   crudo        -> rasgos tal cual (es la variante principal: funciona en vivo)
#   normalizado  -> cada sesion se normaliza con sus propios datos (necesita la sesion completa; mas optimista)
# y estima el acierto dejando fuera una grabacion fuente (las cuatro muestras asociadas).

import sys, os, glob, json, datetime, warnings
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.metrics import balanced_accuracy_score
from rasgos_emg import leer, normalizar_por_sesion, COLUMNAS, RASGOS, FILTRO, VENTANA, FS
warnings.filterwarnings("ignore")

TAREAS = {
    "7 movimientos": None,
    "5 dedos": ["pulgar", "indice", "medio", "anular", "menique"],
    "puno vs apertura": ["puno", "extension"],
    "4 gestos": ["puno", "extension", "pulgar", "anular"],
}
crear = lambda: make_pipeline(StandardScaler(), LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto"))

carpeta = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
salida = os.path.join(carpeta, "..", "modelos", "modelo_lda.json")
if "--salida" in args:
    i = args.index("--salida"); salida = args[i + 1]; del args[i:i + 2]
extra = []
if "--extra" in args:
    i = args.index("--extra"); extra = args[i + 1:]; args = args[:i]
expandir = lambda lista: [p for a in lista for p in (sorted(glob.glob(a)) or [a])]   # "*.csv" tambien en Windows
extra = expandir(extra)
propias = expandir(args)
if not propias:
    print(__doc__ or "Uso: python src/entrenar_modelo.py \"datos/grabaciones/participante1/*.csv\" --salida modelos/modelo.json")
    sys.exit(1)

D = pd.concat([leer(a) for a in propias], ignore_index=True)
E = pd.concat([leer(a) for a in extra], ignore_index=True) if extra else None
SES = list(dict.fromkeys(D.sesion))
print("Grupos fuente de entrenamiento:", ", ".join(f"{s} ({(D.sesion == s).sum()} intentos)" for s in SES))
if E is not None:
    print("Otra persona (solo variante extra):", ", ".join(dict.fromkeys(E.sesion)))


def exportar(modelo):
    """Pesos en forma 'una fila por clase' para que siempre valga: clase = la de mayor puntaje."""
    esc, lda = modelo.named_steps["standardscaler"], modelo.named_steps["lineardiscriminantanalysis"]
    W, b = lda.coef_, lda.intercept_
    if len(lda.classes_) == 2:                       # binario: fila 0 en cero, fila 1 = w (puntaje > 0 -> clase 1)
        W = np.vstack([np.zeros_like(W[0]), W[0]]); b = np.array([0.0, b[0]])
    return {"clases": lda.classes_.tolist(), "media": esc.mean_.tolist(), "escala": esc.scale_.tolist(),
            "pesos": W.tolist(), "sesgo": b.tolist()}


def predecir(m, X):
    z = (X - np.array(m["media"])) / np.array(m["escala"])
    return np.array(m["clases"])[np.argmax(z @ np.array(m["pesos"]).T + np.array(m["sesgo"]), axis=1)]


modelos, esperado = {}, {}
variantes = [("crudo", D, E), ("normalizado", normalizar_por_sesion(D), normalizar_por_sesion(E) if E is not None else None)]
for tarea, cl in TAREAS.items():
    modelos[tarea], esperado[tarea] = {}, {}
    sub = lambda T: T if cl is None else T[T.clase.isin(cl)]
    for var, DD, EE in variantes:
        Dt = sub(DD)
        m = crear().fit(Dt[COLUMNAS], Dt.clase)
        modelos[tarea][var] = exportar(m)
        assert (predecir(modelos[tarea][var], Dt[COLUMNAS].to_numpy()) == m.predict(Dt[COLUMNAS])).all()
        if len(SES) >= 2:                            # acierto esperado: dejar una sesion fuera
            acc = []
            for s in SES:
                tr, te = Dt[Dt.sesion != s], Dt[Dt.sesion == s]
                acc.append(100 * balanced_accuracy_score(te.clase, crear().fit(tr[COLUMNAS], tr.clase).predict(te[COLUMNAS])))
            esperado[tarea][var] = round(float(np.mean(acc)), 1)
    if tarea == "puno vs apertura" and E is not None:   # variante extra: suma las grabaciones de la otra persona
        var = "crudo + otra persona"
        Dt = pd.concat([sub(D), sub(E)])
        m = crear().fit(Dt[COLUMNAS], Dt.clase)
        modelos[tarea][var] = exportar(m)
        assert (predecir(modelos[tarea][var], Dt[COLUMNAS].to_numpy()) == m.predict(Dt[COLUMNAS])).all()
        acc = []
        for s in SES:
            tr = pd.concat([sub(D)[sub(D).sesion != s], sub(E)]); te = sub(D)[sub(D).sesion == s]
            acc.append(100 * balanced_accuracy_score(te.clase, crear().fit(tr[COLUMNAS], tr.clase).predict(te[COLUMNAS])))
        esperado[tarea][var] = round(float(np.mean(acc)), 1)

resultado = {
    "descripcion": "Modelos LDA (shrinkage Ledoit-Wolf) de una persona. Para cada intento: z = (x - media) / escala; "
                   "puntaje[k] = suma(pesos[k][j] * z[j]) + sesgo[k]; clase = la de mayor puntaje. "
                   "En la variante normalizado, x se normaliza antes con la media y la desviacion de su propia sesion.",
    "congelado": datetime.date.today().isoformat(),
    "nota": "Las muestras Mxx del mismo R se agrupan como una sola grabacion fuente en la validacion cruzada.",
    "entrenamiento": [os.path.basename(a) for a in propias],
    "otra_persona": [os.path.basename(a) for a in extra],
    "esperado_pct": esperado,
    "grupos_fuente": SES,
    "esperado_como": "media de validacion dejando fuera un registro fuente R; las cuatro muestras asociadas con un mismo R quedan juntas en prueba",
    "rasgos": COLUMNAS, "filtro": FILTRO, "ventana_s": list(VENTANA), "fs": FS,
    "modelos": modelos,
}
os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
with open(salida, "w", encoding="utf-8") as f:
    json.dump(resultado, f, indent=1, ensure_ascii=False)
print("\nAcierto esperado en una sesion nueva (%):")
for tarea, v in esperado.items():
    print(f"  {tarea:18s} " + "   ".join(f"{k}: {x:.1f}" for k, x in v.items()))
print("\nGuardado:", salida)
