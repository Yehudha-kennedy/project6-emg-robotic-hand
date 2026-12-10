# figuras.py
# Genera las figuras de docs/figuras a partir de los datos y los modelos del repositorio:
#   calidad_snr_por_grabacion.png  SNR por intento del puno (GPIO34) y de la apertura (GPIO35) en cada grabacion
#   acierto_por_tarea.png          acierto esperado por tarea y participante, y la validacion externa de P2
#   matriz_confusion_lda.png       matrices de confusion de LDA (7 movimientos) probando en una grabacion no vista
# Uso (desde la raiz del repositorio):  python src/figuras.py  [--excluida ruta/emg_dual_20261207_211708.csv]

import os, sys, glob, json, warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from rasgos_emg import leer, COLUMNAS
from calidad_grabaciones import filtro_emg
warnings.filterwarnings("ignore")

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FIG = os.path.join(RAIZ, "docs", "figuras"); os.makedirs(FIG, exist_ok=True)
GRAB = {p: sorted(glob.glob(os.path.join(RAIZ, "datos", "grabaciones", p, "*.csv"))) for p in ("participante1", "participante2")}
ARCH = os.path.join(RAIZ, "datos", "archivo_completo", "2026-12-07_dos_sensores")
FUENTES = {
    "participante1": [os.path.join(ARCH, "participante1", f"emg_dual_20261207_{h}.csv") for h in ("170911", "173318", "174924")],
    "participante2": [os.path.join(ARCH, "participante2", f"emg_dual_20261207_{h}.csv") for h in ("213845", "215027", "221121")],
}
INK, INK2, MUTED, GRID = "#1b1b1b", "#52514e", "#898781", "#e6e5df"
C1, C2, MALA = "#2a78d6", "#9fc3ee", "#d98c8c"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#c3c2b7", "xtick.color": INK2, "ytick.color": INK2})
hora = lambda f: f"{os.path.basename(f)[18:20]}:{os.path.basename(f)[20:22]}"


def snr_por_intento(archivo):
    d = pd.read_csv(archivo); rep, fase, lab = d.repeticion.to_numpy(), d.fase.to_numpy(), d.etiqueta.to_numpy()
    out = {}
    for c, mov in (("flexores_mV", "puno"), ("extensores_mV", "extension")):
        y = filtro_emg(d[c].to_numpy(float)); v = []
        for r in sorted(set(rep[(fase == "movimiento") & (lab == mov)])):
            m = np.where((rep == r) & (fase == "movimiento"))[0]; q = np.where((rep == r) & (fase == "reposo"))[0]
            v.append(20 * np.log10(np.sqrt(np.mean(y[m[0] + 500:m[0] + 3000] ** 2)) / np.sqrt(np.mean(y[q[0] + 500:q[-1] + 1] ** 2))))
        out[mov] = np.array(v)
    return out


# ---------- 1) Calidad: SNR por intento en cada grabacion ----------
filas = [("P1 " + hora(f), f, C1) for f in FUENTES["participante1"]]
if "--excluida" in sys.argv:
    f = sys.argv[sys.argv.index("--excluida") + 1]; filas.append(("P2 " + hora(f) + "\n(excluida)", f, MALA))
filas += [("P2 " + hora(f), f, C2) for f in FUENTES["participante2"]]
S = [(n, snr_por_intento(f), c) for n, f, c in filas]
fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.8), sharey=True)
for ax, mov, tit in ((axs[0], "puno", "Puño en GPIO34 (flexores)"), (axs[1], "extension", "Apertura en GPIO35 (extensores)")):
    for i, (n, s, c) in enumerate(S):
        v = s[mov]; x = i + np.random.default_rng(i).uniform(-0.12, 0.12, len(v))
        ax.scatter(x, v, s=22, color=c, lw=0, zorder=3)
        ax.plot([i - 0.25, i + 0.25], [np.median(v)] * 2, color=INK if c != MALA else "#a33", lw=2.2, zorder=4)
        ax.text(i + 0.3, np.median(v), f"{np.median(v):.0f}", va="center", fontsize=8.5, color=INK2)
    ax.axhline(8, color="#2e8b57", lw=1, ls="--"); ax.axhline(5, color="#c0392b", lw=1, ls="--")
    ax.text(len(S) - 0.45, 8.6, "verde ≥ 8 dB", ha="right", fontsize=8, color="#2e8b57")
    ax.text(len(S) - 0.45, 3.0, "rojo < 5 dB", ha="right", fontsize=8, color="#c0392b")
    ax.set_xticks(range(len(S)), [n for n, _, _ in S], fontsize=8.5); ax.set_xlim(-0.6, len(S) - 0.4)
    ax.set_title(tit, loc="left", fontsize=10.5, color=INK); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
axs[0].set_ylabel("SNR por intento, 65–150 Hz (dB)")
fig.suptitle("Calidad de las seis grabaciones fuente completas", x=0.01, ha="left",
             fontsize=12, fontweight="bold", color=INK)
fig.text(0.01, 0.01, "Cada punto es un intento (8 por movimiento y grabación); la raya es la mediana. Mismos cálculos y límites que revisar_calidad.py.",
         fontsize=8.5, color=MUTED)
fig.tight_layout(rect=(0, 0.04, 1, 0.93)); fig.savefig(os.path.join(FIG, "calidad_snr_por_grabacion.png"), dpi=180); plt.close(fig)

# ---------- 2) Acierto esperado por tarea y participante + validacion externa de P2 ----------
M1 = json.load(open(os.path.join(RAIZ, "modelos", "modelo_lda_participante1.json"), encoding="utf-8"))
M2 = json.load(open(os.path.join(RAIZ, "modelos", "modelo_lda_participante2.json"), encoding="utf-8"))
V2 = json.load(open(os.path.join(RAIZ, "modelos", "historial", "modelo_lda_participante2_v2.json"), encoding="utf-8"))
tercera = FUENTES["participante2"][2]  # R06 completa: no se usaron sus cuatro cortes M21-M24 al entrenar V2
Dval = leer(tercera)
def predecir(m, X):
    z = (X - np.array(m["media"])) / np.array(m["escala"])
    return np.array(m["clases"])[np.argmax(z @ np.array(m["pesos"]).T + np.array(m["sesgo"]), axis=1)]
TAREAS = ["7 movimientos", "5 dedos", "puno vs apertura", "4 gestos"]
NOMBRE = {"7 movimientos": "7 movimientos\n(azar 14 %)", "5 dedos": "5 dedos\n(azar 20 %)",
          "puno vs apertura": "Puño vs apertura\n(azar 50 %)", "4 gestos": "4 gestos\n(azar 25 %)"}
AZAR = {"7 movimientos": 100 / 7, "5 dedos": 20, "puno vs apertura": 50, "4 gestos": 25}
val = {}
for t in TAREAS:
    m = V2["modelos"][t]["crudo"]; T = Dval[Dval.clase.isin(m["clases"])]
    val[t] = 100 * balanced_accuracy_score(T.clase, predecir(m, T[COLUMNAS].to_numpy()))
fig, ax = plt.subplots(figsize=(11.5, 4.9))
x = np.arange(len(TAREAS))
b1 = [M1["esperado_pct"][t]["crudo"] for t in TAREAS]; b2 = [M2["esperado_pct"][t]["crudo"] for t in TAREAS]
ax.bar(x - 0.2, b1, width=0.38, color=C1, label="P1 (12 cortes; 3 fuentes)")
ax.bar(x + 0.2, b2, width=0.38, color=C2, label="P2 (12 cortes; 3 fuentes)")
for xi, v in zip(x - 0.2, b1): ax.text(xi, v + 1.5, f"{v:.0f} %", ha="center", fontsize=9.5, color=INK, fontweight="bold")
for xi, v in zip(x + 0.2, b2): ax.text(xi, v - 7, f"{v:.0f} %", ha="center", fontsize=9.5, color=INK, fontweight="bold")
ax.scatter(x + 0.45, [val[t] for t in TAREAS], marker="D", s=46, color=INK, zorder=4,
           label="Validación externa P2: R04–R05 → fuente completa R06")
for i, t in enumerate(TAREAS):
    ax.plot([i - 0.42, i + 0.42], [AZAR[t]] * 2, color=MUTED, lw=1, ls=":")
ax.set_xticks(x, [NOMBRE[t] for t in TAREAS]); ax.set_ylim(0, 112)
ax.set_ylabel("Acierto en una grabación no vista (%)"); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.legend(frameon=False, fontsize=8.8, loc="upper left", ncol=1)
fig.suptitle("Resultados del LDA con validación agrupada por grabación fuente",
             x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
fig.text(0.01, 0.01, "Barras: media de dejar fuera una fuente (los cuatro cortes se mantienen juntos). Rombo: R06 completa, nunca usada en V2. "
         "Línea punteada: azar. Los 4 gestos se eligieron con datos de P1.", fontsize=8.5, color=MUTED)
fig.tight_layout(rect=(0, 0.04, 1, 0.93)); fig.savefig(os.path.join(FIG, "acierto_por_tarea.png"), dpi=180); plt.close(fig)

# ---------- 3) Matrices de confusion (LDA, 7 movimientos, dejando una grabacion fuera) ----------
ORD = ["pulgar", "indice", "medio", "anular", "menique", "puno", "extension"]
NOM = ["Pulgar", "Índice", "Medio", "Anular", "Meñique", "Puño", "Abrir"]
crear = lambda: make_pipeline(StandardScaler(), LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto"))
fig, axs = plt.subplots(1, 2, figsize=(12.6, 5.9))
for ax, (p, etiqueta) in zip(axs, (("participante1", "Participante 1"), ("participante2", "Participante 2"))):
    D = pd.concat([leer(f) for f in GRAB[p]]); P, acc = [], []
    for s in D.sesion.unique():
        tr, te = D[D.sesion != s], D[D.sesion == s]; pr = crear().fit(tr[COLUMNAS], tr.clase).predict(te[COLUMNAS])
        P.append(pd.DataFrame({"real": te.clase.values, "pred": pr})); acc.append(100 * balanced_accuracy_score(te.clase, pr))
    P = pd.concat(P); Mx = confusion_matrix(P.real, P.pred, labels=ORD).astype(float); Mx = Mx / Mx.sum(1, keepdims=True) * 100
    ax.imshow(Mx, cmap="Blues", vmin=0, vmax=100)
    ax.set_xticks(range(7), NOM, rotation=30, ha="right"); ax.set_yticks(range(7), NOM)
    for i in range(7):
        for j in range(7):
            if Mx[i, j] >= 0.5:
                ax.text(j, i, f"{Mx[i, j]:.0f}", ha="center", va="center", fontsize=9.5,
                        color="white" if Mx[i, j] >= 55 else INK, fontweight="bold" if i == j else "normal")
    ax.set_title(f"{etiqueta}: {np.mean(acc):.1f} %", loc="left", fontsize=11.5, color=INK, fontweight="bold", pad=22)
    ax.text(0, 1.025, "Cuatro cortes del mismo R juntos; 56 intentos por fuente", transform=ax.transAxes, fontsize=8.0, color=MUTED)
    ax.set_xlabel("Lo que predijo el modelo"); ax.set_ylabel("Movimiento real (% de cada fila)")
    for sp in ax.spines.values(): sp.set_visible(False)
fig.suptitle("Matrices de confusión con validación cruzada por grabación fuente",
             x=0.02, ha="left", fontsize=12.5, fontweight="bold", color=INK, y=0.975)
fig.text(0.02, 0.015, "LDA con 10 rasgos por sensor, un modelo por participante. Diagonal = aciertos; celdas vacías = 0 %.", fontsize=8.6, color=MUTED)
fig.subplots_adjust(left=0.07, right=0.99, top=0.82, bottom=0.17, wspace=0.28)
fig.savefig(os.path.join(FIG, "matriz_confusion_lda.png"), dpi=180); plt.close(fig)
print("Validación externa P2 (modelo v2 en", os.path.basename(tercera) + "):", {t: round(v, 1) for t, v in val.items()})
print("Figuras en", FIG)
