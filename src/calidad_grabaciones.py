# calidad_grabaciones.py
# Mide la calidad de cada grabacion emg_dual_*.csv con los mismos criterios que revisar_calidad.py:
# saturacion del ADC, zumbido de 60 Hz, ruido en reposo (65-150 Hz), SNR del puno en GPIO34 y de la apertura en GPIO35,
# y cuanto tiempo se sostuvo el puno (de los 3 s que pide el protocolo).
#
# Uso (desde la raiz del repositorio):
#   python src/calidad_grabaciones.py "datos/grabaciones/*/*.csv"              -> tabla en pantalla
#   python src/calidad_grabaciones.py "datos/grabaciones/*/*.csv" --markdown   -> tabla en Markdown (para GitHub)
#   python src/calidad_grabaciones.py "datos/grabaciones/*/*.csv" --csv calidad.csv
# Limites (verde / rojo): saturacion < 0.1 % / > 0.5 %; 60 Hz < 50 / > 150 mV; ruido < 6 / > 10 mV; SNR >= 8 / < 5 dB.

import sys, os, glob
import numpy as np
import pandas as pd
from scipy import signal

FS = 1000


def filtro_emg(x):
    """Pasabanda 65-150 Hz + notch en 60 y 120 Hz, sin desfase (igual que revisar_calidad.py)."""
    sos = signal.butter(2, [65, 150], btype="band", fs=FS, output="sos")
    y = signal.sosfiltfilt(sos, x - np.mean(x))
    for f0, q in ((60, 5), (120, 10)):
        b, a = signal.iirnotch(f0, q, fs=FS)
        y = signal.filtfilt(b, a, y)
    return y


def red60(x):
    """Amplitud del zumbido de 60 Hz (mV): mediana de bloques de 1 s."""
    ref = np.exp(-2j * np.pi * 60 * np.arange(FS) / FS)
    amps = [2 * abs(np.mean((x[k:k + FS] - x[k:k + FS].mean()) * ref)) for k in range(0, len(x) - FS + 1, FS)]
    return float(np.median(amps))


def banda_20_150(x):
    y = signal.filtfilt(*signal.butter(4, [20, 150], btype="band", fs=FS), x)
    for f0 in (60, 120):
        y = signal.filtfilt(*signal.iirnotch(f0, 30, fs=FS), y)
    return y


def medir(archivo):
    d = pd.read_csv(archivo)
    rep, fase, lab = d.repeticion.to_numpy(), d.fase.to_numpy(), d.etiqueta.to_numpy()
    reps = sorted(set(rep[fase == "movimiento"]))
    fila = {"grabacion": os.path.basename(archivo), "participante": os.path.basename(os.path.dirname(archivo)),
            "intentos": len(reps)}
    for c, corto, mov in (("flexores_mV", "flex", "puno"), ("extensores_mV", "ext", "extension")):
        x = d[c].to_numpy(float); y = filtro_emg(x)
        sat = (x > 3000) | (x < 200)
        r60, ruido, snr = [], [], []
        for r in reps:
            m = np.where((rep == r) & (fase == "movimiento"))[0]; q = np.where((rep == r) & (fase == "reposo"))[0]
            r60.append(red60(x[q[0]:q[-1] + 1]))
            rr = np.sqrt(np.mean(y[q[0] + 500:q[-1] + 1] ** 2)); ruido.append(rr)
            if lab[m[0]] == mov:
                snr.append(20 * np.log10(np.sqrt(np.mean(y[m[0] + 500:m[0] + 3000] ** 2)) / rr))
        fila[f"saturacion_{corto}_%"] = round(100 * sat.mean(), 2)
        fila[f"red60_{corto}_mV"] = round(float(np.median(r60)), 1)
        fila[f"ruido_{corto}_mV"] = round(float(np.median(ruido)), 1)
        nombre = "snr_puno" if mov == "puno" else "snr_apertura"
        fila[f"{nombre}_dB"] = round(float(np.median(snr)), 1)
        fila[f"{nombre}_verdes"] = f"{int(np.sum(np.array(snr) >= 8))}/{len(snr)}"
    # tiempo activo del puno en GPIO34: envolvente (RMS 100 ms, 20-150 Hz) sobre mediana + 3 DE del reposo previo
    e = np.sqrt(signal.filtfilt(np.ones(100) / 100, [1], banda_20_150(d.flexores_mV.to_numpy(float)) ** 2))
    dur = []
    for r in sorted(set(rep[(fase == "movimiento") & (lab == "puno")])):
        m = np.where((rep == r) & (fase == "movimiento"))[0]; q = np.where((rep == r) & (fase == "reposo"))[0]
        base = e[q[0] + 500:q[-1]]
        dur.append(np.mean(e[m[0]:m[0] + 3000] > np.median(base) + 3 * np.std(base)) * 3)
    fila["puno_sostenido_s"] = round(float(np.median(dur)), 1)
    return fila


if __name__ == "__main__":
    args = sys.argv[1:]
    csv_salida = None
    if "--csv" in args:
        i = args.index("--csv"); csv_salida = args[i + 1]; del args[i:i + 2]
    archivos = [p for a in args if not a.startswith("--") for p in (sorted(glob.glob(a)) or [a])]
    if not archivos:
        print('Uso: python src/calidad_grabaciones.py "datos/grabaciones/*/*.csv" [--markdown] [--csv salida.csv]'); sys.exit(1)
    T = pd.DataFrame([medir(a) for a in archivos])
    if csv_salida:
        T.to_csv(csv_salida, index=False)
    if "--markdown" in sys.argv:
        cols = ["participante", "grabacion", "intentos", "saturacion_flex_%", "saturacion_ext_%", "red60_flex_mV", "red60_ext_mV",
                "ruido_flex_mV", "ruido_ext_mV", "snr_puno_dB", "snr_puno_verdes", "snr_apertura_dB", "snr_apertura_verdes", "puno_sostenido_s"]
        cab = ["Participante", "Grabación", "Intentos", "Saturación GPIO34 (%)", "Saturación GPIO35 (%)", "60 Hz GPIO34 (mV)",
               "60 Hz GPIO35 (mV)", "Ruido GPIO34 (mV)", "Ruido GPIO35 (mV)", "SNR puño (dB)", "Puños ≥ 8 dB", "SNR apertura (dB)",
               "Aperturas ≥ 8 dB", "Puño sostenido (s de 3)"]
        print("| " + " | ".join(cab) + " |"); print("|" + "---|" * len(cab))
        for _, r in T[cols].iterrows():
            print("| " + " | ".join(str(v) for v in r.values) + " |")
    else:
        pd.set_option("display.width", 250)
        print(T.to_string(index=False))
