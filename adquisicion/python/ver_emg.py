# ver_emg.py - VISUALIZADOR en vivo de 1 o 2 sensores AD8232 con el ESP32 (no graba nada)
# Sirve para colocar los electrodos y revisar la senal antes de grabar.
#
# Uso en Mac:     python3 ver_emg.py                           (busca solo el ESP32)
#                 python3 ver_emg.py /dev/cu.usbserial-0001    (puerto a mano; para verlos: ls /dev/cu.*)
# Uso en Windows: py ver_emg.py     o     py ver_emg.py COM5
#
# Antes: carga emg_grabar.ino en el ESP32 (921600 baudios) y CIERRA el Monitor y el Serial Plotter de Arduino.
# Laptop SIN cargador mientras tengas electrodos puestos.
#
# Por cada sensor ves:
#   - izquierda: la senal cruda de los ultimos 3 s (si toca 0 o 3300 mV, esta saturando)
#   - derecha: la actividad muscular de los ultimos 10 s (65-150 Hz, sin 60/120 Hz) y la linea de reposo
#   - arriba: un semaforo en vivo con los mismos limites que revisar_calidad.py: saturacion, zumbido de 60 Hz,
#     nivel de reposo (ruido; verde < 6 mV) y SNR = cuanto sube la actividad al contraer (verde >= 8 dB;
#     solo vale si cerraste el puno o abriste la mano en los ultimos 10 s)
# Haz punos y aperturas: la actividad del sensor correcto debe subir claramente sobre la linea de reposo.
# Cierra la ventana (o Ctrl+C en la terminal) para salir.
import collections, sys, threading, time
import numpy as np
from scipy import signal
import serial                     # instalar: python3 -m pip install pyserial numpy scipy matplotlib
from serial.tools import list_ports
import matplotlib.pyplot as plt

BAUD = 921600
FS = 1000                         # muestras por segundo y sensor (emg_grabar.ino)
VENTANA_S = 10                    # segundos de actividad en pantalla
CRUDA_S = 3                       # segundos de senal cruda en pantalla
BLOQUE = 50                       # muestras por punto de actividad (50 ms)

# Chips USB-serie de las placas ESP32: Silicon Labs CP210x, WCH CH340/CH9102, FTDI y USB nativo de Espressif
VID_ESP32 = (0x10C4, 0x1A86, 0x0403, 0x303A)
PISTAS = ("usbserial", "slab_usbtouart", "wchusbserial", "usbmodem", "cp210", "ch340", "ch910", "usb-serial", "usb serial")

NOMBRES = ("Sensor 1 · flexores (GPIO34)", "Sensor 2 · extensores (GPIO35)")
COLORES = ("#2a78d6", "#eb6834")
VERDE, AMARILLO, ROJO = "#2e7d32", "#b26a00", "#c62828"
# Limites iguales a revisar_calidad.py: (verde hasta, rojo desde)
LIM_SAT, LIM_60, LIM_RUIDO = (0.1, 0.5), (50, 150), (6, 10)
SNR_DB = (8, 5)                   # verde desde 8 dB, rojo por debajo de 5 dB

# Filtro para la actividad: pasa banda 65-150 Hz + notch en 60 y 120 Hz (la banda con mejor senal/ruido del montaje)
SOS = np.vstack([signal.butter(2, [65, 150], btype="band", fs=FS, output="sos")] +
                [signal.tf2sos(*signal.iirnotch(f0, q, fs=FS)) for f0, q in ((60, 5), (120, 10))])
REF60 = np.exp(-2j * np.pi * 60 * np.arange(FS) / FS)


def buscar_puerto():
    if len(sys.argv) > 1:
        return sys.argv[1]
    for p in list_ports.comports():
        texto = f"{p.device} {p.description} {p.hwid}".lower()
        if p.vid in VID_ESP32 or any(k in texto for k in PISTAS):
            return p.device
    print("No encuentro el ESP32. Revisa que el cable USB sea de datos (no solo de carga).")
    print("Puertos que veo:", ", ".join(p.device for p in list_ports.comports()) or "ninguno")
    print("Mac: en la Terminal, ls /dev/cu.*  y luego  python3 ver_emg.py /dev/cu.usbserial-XXXX")
    print("Windows: Administrador de dispositivos > Puertos (COM y LPT)  y luego  py ver_emg.py COM5")
    sys.exit(1)


def contar_canales(ser):          # 't_ms,mV' = 1 sensor; 't_ms,mV,mV_ext' = 2 sensores
    ser.reset_input_buffer()
    fin = time.time() + 3
    while time.time() < fin:
        p = ser.readline().decode(errors="ignore").strip().split(",")
        if len(p) in (2, 3) and all(s.isdigit() for s in p):
            return len(p) - 1
    return 0


def semaforo(valor, limites, mayor_es_mejor=False):
    verde, rojo = limites
    if mayor_es_mejor:
        return VERDE if valor >= verde else (ROJO if valor < rojo else AMARILLO)
    return VERDE if valor < verde else (ROJO if valor > rojo else AMARILLO)


def red60(x):                     # amplitud (mV) del zumbido de 60 Hz en bloques de 1 s
    amps = [2 * abs(np.mean((x[k:k + FS] - x[k:k + FS].mean()) * REF60)) for k in range(0, len(x) - FS + 1, FS)]
    return float(np.median(amps)) if amps else 0.0


def medir(x):
    """x = senal cruda (mV) de un sensor, hasta 10 s. Devuelve la actividad por bloques y el semaforo."""
    y = signal.sosfiltfilt(SOS, x - x.mean())
    nb = len(y) // BLOQUE
    act = np.sqrt(np.mean(y[-nb * BLOQUE:].reshape(nb, BLOQUE) ** 2, axis=1))
    reposo, pico = np.percentile(act, 20), np.percentile(act, 95)
    return {"act": act,
            "reposo": float(reposo),
            "snr": float(20 * np.log10(max(pico, 1e-6) / max(reposo, 1e-6))),
            "sat": 100 * float(np.mean((x[-CRUDA_S * FS:] < 200) | (x[-CRUDA_S * FS:] > 3000))),
            "red60": red60(x[-2 * FS:])}


def main():
    puerto = buscar_puerto()
    print("Usando el puerto:", puerto, flush=True)
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout = puerto, BAUD, 1
    ser.dtr = False               # evita reiniciar o bloquear el ESP32 al abrir el puerto
    ser.rts = False
    try:
        ser.open()
    except serial.SerialException as e:
        print("No pude abrir el puerto:", e)
        print("Cierra el Monitor Serie / Serial Plotter de Arduino u otro script que lo este usando.")
        sys.exit(1)
    time.sleep(1)
    canales = contar_canales(ser)
    if canales == 0:
        print("No llegan datos. Carga emg_grabar.ino en el ESP32 (921600 baudios) y vuelve a intentar.")
        ser.close()
        sys.exit(1)
    print("Sensores:", "flexores y extensores" if canales == 2 else "solo flexores")
    print("Cierra la ventana o pulsa Ctrl+C aqui para salir.", flush=True)

    datos = collections.deque(maxlen=VENTANA_S * FS)
    candado = threading.Lock()
    estado = {"seguir": True, "lineas": 0}

    def lector():
        while estado["seguir"]:
            try:
                p = ser.readline().decode(errors="ignore").strip().split(",")
            except serial.SerialException:
                print("Se perdio la conexion con el ESP32.")
                estado["seguir"] = False
                break
            if len(p) == canales + 1 and all(s.isdigit() for s in p):
                with candado:
                    datos.append([int(v) for v in p[1:]])
                    estado["lineas"] += 1

    hilo = threading.Thread(target=lector, daemon=True)
    hilo.start()

    plt.ion()
    fig, axs = plt.subplots(canales, 2, figsize=(11, 3.3 * canales), squeeze=False,
                            gridspec_kw={"width_ratios": [1, 2]})
    graf = []
    for c in range(canales):
        ax_c, ax_a = axs[c]
        cruda, = ax_c.plot([], [], lw=0.8, color=COLORES[c])
        ax_c.set_xlim(-CRUDA_S, 0)
        ax_c.set_title(f"{NOMBRES[c]} · señal cruda", loc="left", fontsize=10)
        ax_c.set_ylabel("mV")
        act, = ax_a.plot([], [], lw=2, color=COLORES[c])
        base = ax_a.axhline(0, color="#777777", lw=1, ls="--")
        ax_a.set_xlim(-VENTANA_S, 0)
        ax_a.set_ylabel("actividad (mV)")
        textos = [ax_a.text(x0, 1.04, "", transform=ax_a.transAxes, fontsize=9.5, fontweight="bold")
                  for x0 in (0.0, 0.25, 0.5, 0.75)]
        for ax in (ax_c, ax_a):
            ax.grid(color="#e6e6e6")
            ax.spines[["top", "right"]].set_visible(False)
        graf.append((ax_c, ax_a, cruda, act, base, textos))
    axs[-1][0].set_xlabel("segundos")
    axs[-1][1].set_xlabel("segundos")
    fig.text(0.01, 0.01, "Línea punteada = nivel de reposo (ruido).  SNR = cuánto sube la actividad al contraer: "
             "cierra el puño o abre la mano en los últimos 10 s para medirlo.", fontsize=9, color="#555555")
    fig.tight_layout(rect=(0, 0.035, 1, 0.94))
    plt.show(block=False)

    t_tasa, n_tasa, tasa = time.time(), 0, 0.0
    try:
        while estado["seguir"] and plt.fignum_exists(fig.number):
            with candado:
                arr = np.array(datos, dtype=float)
                n_total = estado["lineas"]
            ahora = time.time()
            if ahora - t_tasa >= 1:
                tasa = (n_total - n_tasa) / (ahora - t_tasa)
                t_tasa, n_tasa = ahora, n_total
            aviso = "" if tasa == 0 or tasa > 900 else "  ·  OJO: llegan menos de 1000 por segundo"
            fig.suptitle(f"ESP32 en {puerto}  ·  {tasa:.0f} muestras por segundo{aviso}", fontsize=11,
                         color=ROJO if aviso else "#222222")
            if len(arr) >= 2 * FS:
                for c, (ax_c, ax_a, cruda, act, base, textos) in enumerate(graf):
                    x = arr[:, c]
                    xc = x[-CRUDA_S * FS:]
                    cruda.set_data((np.arange(len(xc)) - len(xc)) / FS, xc)
                    centro = float(np.median(xc))
                    medio = max(100.0, 1.15 * float(np.max(np.abs(xc - centro))))
                    ax_c.set_ylim(centro - medio, centro + medio)
                    m = medir(x)
                    t = (np.arange(len(m["act"])) - len(m["act"]) + 1) * BLOQUE / FS
                    act.set_data(t, m["act"])
                    ax_a.set_ylim(0, max(20.0, 1.25 * float(m["act"].max())))
                    base.set_ydata([m["reposo"], m["reposo"]])
                    valores = ((f"Saturación {m['sat']:.1f} %", semaforo(m["sat"], LIM_SAT)),
                               (f"60 Hz {m['red60']:.0f} mV", semaforo(m["red60"], LIM_60)),
                               (f"Reposo {m['reposo']:.1f} mV", semaforo(m["reposo"], LIM_RUIDO)),
                               (f"SNR {m['snr']:.0f} dB", semaforo(m["snr"], SNR_DB, mayor_es_mejor=True)))
                    for txt, (palabras, color) in zip(textos, valores):
                        txt.set_text(palabras)
                        txt.set_color(color)
            plt.pause(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        estado["seguir"] = False
        hilo.join(timeout=2)
        ser.close()
        plt.close("all")
        print("Listo, puerto cerrado.")


if __name__ == "__main__":
    main()
