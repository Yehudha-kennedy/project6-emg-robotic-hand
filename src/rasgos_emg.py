# rasgos_emg.py
# Lee grabaciones emg_dual_*.csv (OWO.py) y calcula los rasgos de cada intento.
# Son los mismos 10 rasgos por sensor que usan entrenar_modelo.py y validar_modelo.py, para que entrenamiento y validacion coincidan.
import os
import re
import numpy as np
import pandas as pd
from scipy import signal

FS = 1000                      # muestras por segundo
VENTANA = (0.5, 3.0)           # segundos despues del aviso que se usan de cada intento
SENSORES = {"flexores_mV": "flex", "extensores_mV": "ext"}
RASGOS = ["log_rms", "log_rms_rel", "log_wl", "cruces_cero", "movilidad", "complejidad",
          "frec_media", "frec_mediana", "log_alta_baja", "log_pico_env"]
COLUMNAS = [f"{p}_{k}" for p in SENSORES.values() for k in RASGOS]
FILTRO = "pasabanda 20-150 Hz (Butterworth orden 4, filtfilt) + notch 60 y 120 Hz (Q 30)"


def filtrar(x):
    b, a = signal.butter(4, [20, 150], btype="band", fs=FS)
    y = signal.filtfilt(b, a, x)
    for f0 in (60, 120):                           # red electrica (60 Hz en Ecuador) y su armonico
        bn, an = signal.iirnotch(f0, 30, fs=FS)
        y = signal.filtfilt(bn, an, y)
    return y


def rasgos(seg, env, rms_reposo):
    d1 = np.diff(seg); d2 = np.diff(d1); umbral = 0.1 * np.std(seg)
    rms = np.sqrt(np.mean(seg ** 2))
    movilidad = np.sqrt(np.var(d1) / np.var(seg))
    f, p = signal.welch(seg, fs=FS, nperseg=256)
    m = (f >= 20) & (f <= 150); acum = np.cumsum(p[m])
    return [np.log(rms),                                                  # amplitud (log del RMS)
            np.log(rms / rms_reposo),                                     # amplitud relativa al reposo previo
            np.log(np.mean(np.abs(d1))),                                  # longitud de onda
            np.mean((seg[:-1] * seg[1:] < 0) & (np.abs(seg[:-1] - seg[1:]) > umbral)),   # cruces por cero
            movilidad,                                                    # Hjorth: frecuencia "promedio"
            np.sqrt(np.var(d2) / np.var(d1)) / movilidad,                 # Hjorth: complejidad
            np.sum(f[m] * p[m]) / np.sum(p[m]),                           # frecuencia media
            f[m][np.searchsorted(acum, acum[-1] / 2)],                    # frecuencia mediana
            np.log(np.sum(p[m & (f >= 85)]) / np.sum(p[m & (f < 85)])),   # potencia sobre / bajo 85 Hz
            np.log(np.max(env) / rms_reposo)]                             # pico de la envolvente


def leer(archivo):
    """Una fila por intento; las cuatro muestras de un mismo origen comparten sesion."""
    df = pd.read_csv(archivo)
    faltan = set(SENSORES) | {"repeticion", "fase", "etiqueta"}
    faltan -= set(df.columns)
    if faltan:
        raise ValueError(f"{os.path.basename(archivo)}: faltan las columnas {sorted(faltan)} (se espera el formato de OWO.py)")
    rep, fase, et = df.repeticion.to_numpy(), df.fase.to_numpy(), df.etiqueta.to_numpy()
    Y = {c: filtrar(df[c].to_numpy(float)) for c in SENSORES}
    ENV = {c: np.sqrt(signal.filtfilt(np.ones(100) / 100, [1], Y[c] ** 2)) for c in SENSORES}   # RMS movil de 100 ms
    filas = []
    for r in sorted(set(rep[fase == "movimiento"])):
        mi = np.where((rep == r) & (fase == "movimiento"))[0]
        qi = np.where((rep == r) & (fase == "reposo"))[0]
        if len(qi) < 1000 or len(mi) < int(VENTANA[1] * FS):
            continue
        w = slice(mi[0] + int(VENTANA[0] * FS), mi[0] + int(VENTANA[1] * FS))
        base = os.path.basename(archivo)
        coincidencia = re.fullmatch(r"M\d+_(R\d+)\.csv", base)
        sesion = coincidencia.group(1) if coincidencia else base
        fila = {"sesion": sesion, "intento": int(r), "clase": et[mi[0]]}
        for c, pref in SENSORES.items():
            rr = np.sqrt(np.mean(Y[c][qi[0] + 500:qi[-1] + 1] ** 2))
            for k, v in zip(RASGOS, rasgos(Y[c][w], ENV[c][w], rr)):
                fila[f"{pref}_{k}"] = v
        filas.append(fila)
    return pd.DataFrame(filas)


def normalizar_por_sesion(D):
    """z-score de cada rasgo con la media y la desviacion de su propia sesion (todos sus intentos, sin etiquetas)."""
    D = D.copy()
    for s in D.sesion.unique():
        i = D.sesion == s
        D.loc[i, COLUMNAS] = (D.loc[i, COLUMNAS] - D.loc[i, COLUMNAS].mean()) / D.loc[i, COLUMNAS].std()
    return D
