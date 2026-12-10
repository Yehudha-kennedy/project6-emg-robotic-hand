# evaluar_control.py
# Compila y corre las pruebas del control (control_emg.h) y lo evalua con las grabaciones reales:
#   1) pruebas_unitarias.cpp: cada requisito con senales sinteticas
#   2) simulador_esp32/prueba_sketch.cpp: el sketch completo con un ESP32 simulado
#   3) reproducir.cpp: cada grabacion pasa por el mismo control del ESP32, en los dos modos
# Escribe las tablas (texto o Markdown) y las figuras docs/figuras/control_*.png.
#
# Uso (desde la raiz del repositorio; hace falta g++ o clang++):
#   python control/pruebas/evaluar_control.py                  -> tablas en pantalla y figuras
#   python control/pruebas/evaluar_control.py --markdown       -> tablas en Markdown (para GitHub Actions)
#   python control/pruebas/evaluar_control.py --extra ruta/*.csv   -> evalua tambien otras grabaciones
import glob, json, os, shutil, subprocess, sys
import numpy as np
import pandas as pd

RAIZ = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PRUEBAS = os.path.join(RAIZ, "control", "pruebas")
SKETCH = os.path.join(RAIZ, "control", "arduino", "mano_emg_control")
BIN = os.path.join(PRUEBAS, "compilado")
FIG = os.path.join(RAIZ, "docs", "figuras")
MD = "--markdown" in sys.argv


def compilar():
    cxx = shutil.which("g++") or shutil.which("clang++")
    if not cxx:
        sys.exit("Falta un compilador de C++ (g++ o clang++).")
    os.makedirs(BIN, exist_ok=True)
    trabajos = [("pruebas_unitarias.cpp", "pruebas", [f"-I{SKETCH}"]),
                ("reproducir.cpp", "reproducir", [f"-I{SKETCH}"]),
                (os.path.join("simulador_esp32", "prueba_sketch.cpp"), "prueba_sketch",
                 [f"-I{os.path.join(PRUEBAS, 'simulador_esp32')}", f"-I{SKETCH}", "-Wno-misleading-indentation"])]
    for fuente, salida, extra in trabajos:
        subprocess.run([cxx, "-O2", "-std=c++17", *extra, os.path.join(PRUEBAS, fuente), "-o", os.path.join(BIN, salida)], check=True)


def correr(nombre):
    r = subprocess.run([os.path.join(BIN, nombre)], capture_output=True, text=True)
    lineas = [l for l in r.stdout.splitlines() if l.startswith(("PASA", "FALLA"))]
    return r.returncode, lineas


def reproducir(archivo, *args):
    r = subprocess.run([os.path.join(BIN, "reproducir"), archivo, *args], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def tabla(df):
    if MD:
        cols = list(df.columns)
        return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] +
                         ["| " + " | ".join(str(v) for v in fila) + " |" for fila in df.itertuples(index=False)])
    return df.to_string(index=False)


def etiqueta(nombre):
    import re
    coincidencia = re.fullmatch(r"(M\d+)_(R\d+)", nombre)
    if coincidencia:
        return f"{coincidencia.group(2)} · {coincidencia.group(1)}"
    hora = nombre.split("_")[-1][:4]
    return f"{hora[:2]}:{hora[2:]}"


def figuras(archivo_p1):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(FIG, exist_ok=True)
    traza = os.path.join(BIN, "traza.csv")
    # --- Figura 1: senal cruda, envolvente normalizada con umbrales y estado de la mano (dos canales)
    subprocess.run([os.path.join(BIN, "reproducir"), archivo_p1, "--sin_forzar", "--traza", traza], capture_output=True, check=True)
    t = pd.read_csv(traza)
    crudo = pd.read_csv(archivo_p1, usecols=["flexores_mV", "extensores_mV", "etiqueta", "fase"])
    t0, t1 = 160.0, 200.0
    w = t[(t.t_s >= t0) & (t.t_s <= t1)]
    i0, i1 = int(t0 * 1000), int(t1 * 1000)
    tc = np.arange(i0, i1) / 1000
    fig, ax = plt.subplots(3, 1, figsize=(12, 8), sharex=True, gridspec_kw=dict(height_ratios=[1.2, 1.4, 1]))
    ax[0].plot(tc, crudo.flexores_mV.to_numpy()[i0:i1], lw=0.4, color="#1f5fbf", label="flexores (GPIO34)")
    ax[0].plot(tc, crudo.extensores_mV.to_numpy()[i0:i1] - 900, lw=0.4, color="#d9822b", label="extensores (GPIO35), desplazada -900 mV")
    ax[0].set_ylabel("Señal cruda (mV)")
    ax[0].legend(loc="upper right", fontsize=8, frameon=False)
    mov = crudo.iloc[i0:i1]
    for c, color in (("puno", "#1f5fbf"), ("extension", "#d9822b"), ("dedo", "0.5")):
        m = ((mov.fase == "movimiento") & ((mov.etiqueta == c) if c != "dedo" else ~mov.etiqueta.isin(["puno", "extension"]))).to_numpy()
        for a in ax:
            a.fill_between(tc, 0, 1, where=m, transform=a.get_xaxis_transform(), color=color, alpha=0.08, lw=0)
    ax[1].plot(w.t_s, w.act_flex, color="#1f5fbf", lw=1, label="flexor (puño)")
    ax[1].plot(w.t_s, w.act_ext, color="#d9822b", lw=1, label="extensor (abrir)")
    ax[1].plot(w.t_s, w.umbral_cierre, color="#1f5fbf", ls="--", lw=1, label="umbral de cierre")
    ax[1].plot(w.t_s, w.umbral_apertura, color="#d9822b", ls="--", lw=1, label="umbral de apertura")
    ax[1].plot(w.t_s, w.umbral_flex, color="0.4", ls=":", lw=1, label="umbral de actividad (adaptativo)")
    ax[1].set_ylabel("Envolvente RMS 100 ms\n(fracción de la MVC)")
    ax[1].set_ylim(-0.1, 2.0)
    ax[1].legend(loc="upper right", fontsize=8, ncol=3, frameon=False)
    ax[2].plot(w.t_s, w.cierre, color="0.15", lw=1.5, label="posición de la mano (1 = cerrada)")
    for o, mk, col, txt in ((1, "v", "#1f5fbf", "orden de cerrar"), (-1, "^", "#d9822b", "orden de abrir")):
        e = w[w.orden == o]
        ax[2].scatter(e.t_s, np.full(len(e), 1.12 if o == 1 else -0.12), marker=mk, color=col, s=40, label=txt, zorder=3)
    cc = w.estado == 4
    ax[2].fill_between(w.t_s, -0.2, 1.2, where=cc, color="#8e44ad", alpha=0.25, lw=0, label="cocontracción (no da órdenes)")
    ax[2].set_ylim(-0.25, 1.3)
    ax[2].set_ylabel("Mano")
    ax[2].set_xlabel("Tiempo (s) — participante 1, grabación de las 17:09; franjas: puño (azul), apertura (naranja) y un dedo (gris) pedidos")
    ax[2].legend(loc="center right", fontsize=8, frameon=False)
    fig.suptitle("Control con dos canales: la señal cruda se filtra, su envolvente se normaliza a la MVC y se compara con los umbrales",
                 fontsize=11, x=0.01, ha="left", fontweight="bold")
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "control_senal_envolvente_umbral.png"), dpi=150)
    plt.close(fig)
    # --- Figura 2: modo proporcional (un canal)
    subprocess.run([os.path.join(BIN, "reproducir"), archivo_p1, "--modo", "prop", "--traza", traza], capture_output=True, check=True)
    t = pd.read_csv(traza)
    w = t[(t.t_s >= t0) & (t.t_s <= t1)]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4), gridspec_kw=dict(width_ratios=[2.2, 1]))
    ax[0].plot(w.t_s, w.act_flex, color="#1f5fbf", lw=1, label="actividad del flexor (fracción de la MVC)")
    ax[0].plot(w.t_s, w.cierre, color="0.15", lw=1.5, label="cierre de la mano (0 abierta, 1 cerrada)")
    ax[0].axhline(w.umbral_flex.iloc[0], color="0.4", ls=":", lw=1, label="umbral (cierre = 0)")
    ax[0].axhline(0.6, color="0.4", ls="--", lw=1, label="60 % de la MVC (cierre = 1)")
    ax[0].set_xlabel("Tiempo (s) — participante 1, 17:09")
    ax[0].set_ylim(-0.1, 1.6)
    ax[0].legend(fontsize=8, frameon=False, loc="upper right")
    todo = t[(t.estado == 2)]
    ax[1].scatter(todo.act_flex, todo.cierre, s=3, alpha=0.3, color="#1f5fbf")
    x = np.linspace(0, 1, 50); on = t.umbral_flex.median()
    ax[1].plot(x, np.clip((x - on) / (0.6 - on), 0, 1), color="0.15", lw=1.5, label="relación programada")
    ax[1].set_xlabel("Actividad del flexor (fracción de la MVC)")
    ax[1].set_ylabel("Cierre de la mano")
    ax[1].set_xlim(0, 1.2)
    ax[1].legend(fontsize=8, frameon=False, loc="lower right")
    fig.suptitle("Modo proporcional con un canal: el cierre sigue la fuerza del puño (con retardo por el límite de velocidad)",
                 fontsize=11, x=0.01, ha="left", fontweight="bold")
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "control_proporcional.png"), dpi=150)
    plt.close(fig)


def main():
    compilar()
    carpeta_fuentes = os.path.join(RAIZ, "datos", "archivo_completo", "2026-12-07_dos_sensores")
    nombres_fuentes = (
        "emg_dual_20261207_170911.csv", "emg_dual_20261207_173318.csv", "emg_dual_20261207_174924.csv",
        "emg_dual_20261207_213845.csv", "emg_dual_20261207_215027.csv", "emg_dual_20261207_221121.csv",
    )
    archivos = [os.path.join(carpeta_fuentes, "participante1" if n[18:20] < "20" else "participante2", n) for n in nombres_fuentes]
    if "--extra" in sys.argv:
        for patron in sys.argv[sys.argv.index("--extra") + 1:]:
            if patron.startswith("--"):
                break
            archivos += sorted(glob.glob(patron))
    salida = []
    cod_u, lin_u = correr("pruebas")
    cod_s, lin_s = correr("prueba_sketch")
    salida.append(("## Pruebas del control" if MD else "== Pruebas del control"))
    salida.append(f"\n- Requisitos con señales sintéticas: {sum(l.startswith('PASA') for l in lin_u)} de {len(lin_u)} pasan"
                  f"\n- Sketch completo con un ESP32 simulado: {sum(l.startswith('PASA') for l in lin_s)} de {len(lin_s)} pasan\n")
    if MD:
        salida.append("<details><summary>Detalle de cada prueba</summary>\n\n```text\n" + "\n".join(lin_u + lin_s) + "\n```\n</details>\n")
    else:
        salida.append("\n".join(lin_u + lin_s) + "\n")
    filas, filas_p = [], []
    for f in archivos:
        d = reproducir(f)
        p = reproducir(f, "--modo", "prop")
        carpeta = os.path.basename(os.path.dirname(f))
        if carpeta.startswith("participante"):
            part = carpeta.replace("participante", "P").replace("_excluida", "")
            if "excluida" in f:
                part += " (excluida)"
        else:
            fecha = d["grabacion"].split("_")[-2]
            part = f"{int(fecha[6:])}/{int(fecha[4:6])}"
        nombre = f"{part} {etiqueta(d['grabacion'][:-4])}"
        if not d["calibracion_valida"]:
            filas.append({"Grabación": nombre, "Calibración": f"no válida: {d['problema']}", "Puños que cierran": "-", "Aperturas que abren": "-",
                          "Órdenes en reposo": "-", "Cambios de la mano en reposo": "-", "Latencia puño / apertura (s)": "-", "Paradas": d["paradas"]})
            continue
        filas.append({"Grabación": nombre, "Calibración": "válida" if d["calibraciones"] == 1 else f"válida al {d['calibraciones']}.º intento",
                      "Puños que cierran": f"{d['punos_ok']}/{d['punos']}", "Aperturas que abren": f"{d['aperturas_ok']}/{d['aperturas']}",
                      "Órdenes en reposo": f"{d['ordenes_en_reposo']} en {d['minutos_reposo']:.1f} min",
                      "Cambios de la mano en reposo": d["cambios_en_reposo"],
                      "Latencia puño / apertura (s)": f"{d['latencia_puno_ms'] / 1000:.2f} / {d['latencia_apertura_ms'] / 1000:.2f}",
                      "Paradas": d["paradas"]})
        filas_p.append({"Grabación": nombre, "Puños que cierran del todo": f"{p['prop_punos_cierran']}/{p['punos']}",
                        "Aperturas que cierran (≥ 30 %)": f"{p['prop_aperturas_cierran']}/{p['aperturas']}",
                        "Cierres en reposo (≥ 30 %)": f"{p['prop_episodios_reposo']} en {p['minutos_reposo']:.1f} min"})
        filas[-1]["_d"] = d
        filas_p[-1]["_p"] = p
    validas = [r.pop("_d") for r in filas if "_d" in r]
    df = pd.DataFrame(filas)
    salida.append(("### " if MD else "== ") + "Modo dos canales (abrir/cerrar), con las grabaciones reales")
    salida.append("\nMismo código del ESP32, muestra por muestra. Se calibra con los 2 primeros puños y aperturas; se evalúan los demás.\n")
    salida.append(tabla(df))
    if validas:
        v = pd.DataFrame(validas)
        tot = (f"\nTotal ({len(v)} grabaciones válidas): puños {v.punos_ok.sum()}/{v.punos.sum()}, aperturas {v.aperturas_ok.sum()}/{v.aperturas.sum()}, "
               f"órdenes en reposo {v.ordenes_en_reposo.sum()} en {v.minutos_reposo.sum():.1f} min "
               f"({v.ordenes_en_reposo.sum() / v.minutos_reposo.sum():.2f} por minuto), cambios de la mano en reposo {v.cambios_en_reposo.sum()}, "
               f"paradas {v.paradas.sum()}, timeouts {v.timeouts.sum()}.\n")
        salida.append(tot)
    dp = pd.DataFrame([{k: v for k, v in r.items() if k != "_p"} for r in filas_p])
    salida.append(("### " if MD else "== ") + "Modo proporcional (un canal, con veto del extensor)\n")
    salida.append(tabla(dp))
    print("\n".join(salida))
    if not MD:
        p1 = [f for f in archivos if f.endswith("emg_dual_20261207_170911.csv")]
        if p1:
            figuras(p1[0])
            print(f"\nFiguras en {FIG}: control_senal_envolvente_umbral.png y control_proporcional.png")
    sys.exit(1 if (cod_u or cod_s) else 0)


if __name__ == "__main__":
    main()
