# simular_firmware.py
# Simula offline la logica de umbrales de control/arduino/mano_abrir_cerrar/mano_abrir_cerrar.ino sobre una grabacion emg_dual_*.csv:
# filtro 65-150 Hz + notch 60/120 Hz, envolvente cada 10 ms, calibracion con los 2 primeros punos y aperturas,
# umbral de cierre y de apertura, antirrebote y prioridad al cierre.
# Uso: python src/simular_firmware.py datos/archivo_completo/2026-12-07_dos_sensores/participante1/emg_dual_20261207_170911.csv 0.5 0.6
#      (los dos numeros son FRAC_CIERRE y FRAC_APERTURA; 0.5 y 0.6 son los del firmware actual)
import sys, numpy as np, pandas as pd
from scipy import signal
SOS = np.array([[0.051199793, 0.102399586, 0.051199793, 1, -1.061389644, 0.619519613],
                [1.0, -2.0, 1.0, 1, -1.581030677, 0.759694979],
                [0.963653884, -1.791965444, 0.963653884, 1, -1.791965444, 0.927307768],
                [0.963653884, -1.404946898, 0.963653884, 1, -1.404946898, 0.927307768]])
df = pd.read_csv(sys.argv[1]); lab = df.etiqueta.to_numpy(); rep = df.repeticion.to_numpy(); fase = df.fase.to_numpy()
K_REPOSO, FRAC_CIERRE, FRAC_APERTURA = 4.0, float(sys.argv[2]), float(sys.argv[3])
DEB_C, DEB_A, REFRACT = 10, 25, 100         # en ticks de 10 ms
def envolvente(x):
    y = signal.sosfilt(SOS, x - 1650.0)
    return signal.lfilter([0.01], [1, -0.99], np.abs(y))[::10]       # un valor cada 10 ms (como el control)
E = [envolvente(df.flexores_mV.to_numpy(float)), envolvente(df.extensores_mV.to_numpy(float))]
nombres = ["flexores (GPIO34)", "extensores (GPIO35)"]
ens = [(lab[i[0]], i[0] // 10) for r in sorted(set(rep[fase == "movimiento"])) for i in [np.where((rep == r) & (fase == "movimiento"))[0]]]
cal = np.where(fase == "calibracion")[0] // 10
rest = [(e[cal[200]:cal[700]].mean(), e[cal[200]:cal[700]].std()) for e in E]
cal_p = [i0 for c, i0 in ens if c == "puno"][:2]; cal_a = [i0 for c, i0 in ens if c == "extension"][:2]
nivel = lambda e, idx: np.mean([e[i0 + 50:i0 + 300].mean() for i0 in idx])
puno = [nivel(e, cal_p) for e in E]; abre = [nivel(e, cal_a) for e in E]
sel = [(puno[c] - rest[c][0]) / max(abre[c] - rest[c][0], 1e-3) for c in range(2)]
ic = int(np.argmax(sel)); io = 1 - ic
uc = max(abre[ic] + FRAC_CIERRE * (puno[ic] - abre[ic]), rest[ic][0] + K_REPOSO * rest[ic][1])
uo = max(rest[io][0] + FRAC_APERTURA * (abre[io] - rest[io][0]), rest[io][0] + K_REPOSO * rest[io][1])
print(f"Calibración: puño -> {nombres[ic]} (selectividad {sel[ic]:.1f} vs {sel[io]:.1f}); abrir -> {nombres[io]}")
print(f"   cierre: reposo {rest[ic][0]:.1f}±{rest[ic][1]:.1f}, al abrir {abre[ic]:.1f}, puño {puno[ic]:.1f} -> umbral {uc:.1f}")
print(f"   apertura: reposo {rest[io][0]:.1f}±{rest[io][1]:.1f}, puño {puno[io]:.1f}, al abrir {abre[io]:.1f} -> umbral {uo:.1f}")
ec, eo = E[ic], E[io]; n = len(ec)
cmd = np.zeros(n, int); dedo = np.zeros(n, int); cc = ca = 0; ult_c = -10**9; d = 0      # cmd: 1 cerrar, -1 abrir
for k in range(n):
    c_act = ec[k] > uc; o_act = eo[k] > uo
    cc = cc + 1 if c_act else 0
    ca = ca + 1 if (o_act and not c_act) else 0
    if c_act: ult_c = k
    if cc >= DEB_C: cmd[k] = 1; d = 1
    elif ca >= DEB_A and k - ult_c > REFRACT: cmd[k] = -1; d = 0
    dedo[k] = d
usados = set(cal_p + cal_a)
R = []
for c, i0 in ens:
    if i0 in usados: continue
    w = cmd[i0:i0 + 350]
    R.append(dict(clase=c, cierra=(w == 1).any(), abre=(w == -1).any()))
R = pd.DataFrame(R)
p = R[R.clase == "puno"]; a = R[R.clase == "extension"]; dd = R[~R.clase.isin(["puno", "extension"])]
print(f"Puños: cierra el dedo {p.cierra.sum()}/{len(p)} (abre por error {p.abre.sum()}) | Aperturas: abre {a.abre.sum()}/{len(a)} (cierra por error {a.cierra.sum()})")
print(f"Movimientos de un dedo ({len(dd)}): cierran el dedo robot {dd.cierra.sum()}, lo abren {dd.abre.sum()}")
mov_rep, t_rep = 0, 0
for r in sorted(set(rep[fase == "reposo"])):
    q = np.where((rep == r) & (fase == "reposo"))[0] // 10
    s = cmd[q[0] + 100:q[-1]]; t_rep += len(s); mov_rep += int(((s != 0) & (np.r_[0, s[:-1]] == 0)).sum())
q = np.where(fase == "calibracion")[0] // 10; s = cmd[q[0]:q[-1]]
print(f"Órdenes en los reposos (desde 1 s tras relajar): {mov_rep} en {t_rep/6000:.1f} min | en los 10 s de calibración: {int((s != 0).sum())} ticks")
fin_p = [dedo[min(i0 + 350, n - 1)] == 1 for c, i0 in ens if c == "puno" and i0 not in usados]
fin_a = [dedo[min(i0 + 350, n - 1)] == 0 for c, i0 in ens if c == "extension" and i0 not in usados]
print(f"Posición del dedo 0.5 s después de terminar el movimiento: cerrado tras el puño {sum(fin_p)}/{len(fin_p)} | abierto tras abrir {sum(fin_a)}/{len(fin_a)}")
