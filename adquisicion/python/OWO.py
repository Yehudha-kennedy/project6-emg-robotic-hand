
import csv
import os
import sys
import time
import random
import serial
import numpy as np
import matplotlib.pyplot as plt

from collections import deque
from threading import Thread, Lock, Event
from serial.tools import list_ports
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button
from scipy.signal import (
    butter, sosfilt, sosfilt_zi,
    iirnotch, tf2sos
)

# ==========================================
# CONFIGURACION
# ==========================================

BAUD = 921600
FS = 1000

SEGUNDOS = 5
N = FS * SEGUNDOS

VENTANA_RMS = 150

REPETICIONES = 8

T_CALIBRACION = 10
T_REPOSO = 4
T_MOVIMIENTO = 3
T_FINAL = 2

K_ON = 3.0
K_OFF = 1.5

USAR_NOTCH = True

CLASES = [
    "pulgar",
    "indice",
    "medio",
    "anular",
    "menique",
    "puno",
    "extension"
]

ETIQUETAS = {
    "reposo": 0,
    "pulgar": 1,
    "indice": 2,
    "medio": 3,
    "anular": 4,
    "menique": 5,
    "puno": 6,
    "extension": 7
}

INSTRUCCIONES = {
    "reposo": "RELAJA LA MANO",
    "pulgar": "FLEXIONA EL PULGAR",
    "indice": "FLEXIONA EL INDICE",
    "medio": "FLEXIONA EL DEDO MEDIO",
    "anular": "FLEXIONA EL ANULAR",
    "menique": "FLEXIONA EL MENIQUE",
    "puno": "CIERRA EL PUNO",
    "extension": "EXTIENDE TODOS LOS DEDOS"
}

# ==========================================
# ORDEN ALEATORIO
# ==========================================

orden = CLASES * REPETICIONES
random.shuffle(orden)

TOTAL = len(orden)

# ==========================================
# PROTOCOLO EXPERIMENTAL
# ==========================================

protocolo = [
    ("reposo", 0, T_CALIBRACION, "calibracion")
]

for i, clase in enumerate(orden, 1):

    protocolo.append(
        ("reposo", i, T_REPOSO, "reposo")
    )

    protocolo.append(
        (clase, i, T_MOVIMIENTO, "movimiento")
    )

protocolo.append(
    ("reposo", 0, T_FINAL, "final")
)

DURACION_TOTAL = sum(p[2] for p in protocolo)

# ==========================================
# BUSCAR ESP32
# ==========================================

def buscar_puerto():

    if len(sys.argv) > 1:
        return sys.argv[1]

    # Windows (COM3, COM5...) y Mac: chips CP210x, CH340/CH9102, FTDI o USB nativo de Espressif
    for p in list_ports.comports():
        texto = f"{p.device} {p.description} {p.hwid}".lower()
        if p.vid in (0x10C4, 0x1A86, 0x0403, 0x303A) or any(k in texto for k in (
            "usbserial", "usbmodem", "slab_usbtouart", "wchusbserial",
            "cp210", "ch340", "ch910", "usb-serial", "usb serial"
        )):
            return p.device

    raise RuntimeError("No encuentro el ESP32. Puertos que veo: "
                       + (", ".join(p.device for p in list_ports.comports()) or "ninguno")
                       + ". Indica el puerto a mano, por ejemplo: py OWO.py COM5")


PUERTO = buscar_puerto()

ser = serial.Serial()

ser.port = PUERTO
ser.baudrate = BAUD
ser.timeout = 0.1

ser.dtr = False
ser.rts = False

ser.open()

time.sleep(1)
ser.reset_input_buffer()

print("Puerto:", PUERTO)

# ==========================================
# ARCHIVO CSV
# ==========================================

carpeta = os.path.dirname(
    os.path.abspath(__file__)
)

archivo = os.path.join(
    carpeta,
    time.strftime("emg_dual_%Y%m%d_%H%M%S.csv")
)

f_csv = open(archivo, "w", newline="")

writer = csv.writer(f_csv)

writer.writerow([
    "t_ms",
    "flexores_mV",
    "extensores_mV",
    "etiqueta",
    "clase_id",
    "repeticion",
    "fase",
    "tiempo_fase_ms"
])

# ==========================================
# FILTROS DIGITALES
# ==========================================

sos = butter(
    2,
    [20, 450],
    btype="bandpass",
    fs=FS,
    output="sos"
)

if USAR_NOTCH:

    b, a = iirnotch(60, 30, fs=FS)

    sos = np.vstack([
        tf2sos(b, a),
        sos
    ])

# ==========================================
# CLASE EMG
# ==========================================

class CanalEMG:

    def __init__(self):

        self.raw = deque(maxlen=N)
        self.rms = deque(maxlen=N)

        self.ventana = deque(
            maxlen=VENTANA_RMS
        )

        self.suma = 0.0
        self.zi = None

        self.calibracion = []

        self.umbral_on = None
        self.umbral_off = None

    def procesar(self, valor):

        if self.zi is None:
            self.zi = sosfilt_zi(sos) * valor

        y, self.zi = sosfilt(
            sos,
            [valor],
            zi=self.zi
        )

        cuadrado = float(y[0]) ** 2

        if len(self.ventana) == VENTANA_RMS:
            self.suma -= self.ventana[0]

        self.ventana.append(cuadrado)

        self.suma += cuadrado

        rms = np.sqrt(
            max(self.suma, 0)
            / len(self.ventana)
        )

        self.raw.append(valor)
        self.rms.append(rms)

        return rms

    def calcular_umbral(self):

        if not self.calibracion:
            return

        media = np.mean(self.calibracion)

        std = max(
            np.std(self.calibracion),
            1.0
        )

        self.umbral_on = media + K_ON * std
        self.umbral_off = media + K_OFF * std


flex = CanalEMG()
ext = CanalEMG()

tiempos = deque(maxlen=N)

lock = Lock()
detener = Event()

# ==========================================
# ESTADO DEL EXPERIMENTO
# ==========================================

grabando = False
terminado = False

fase_actual = 0

inicio_fase = 0
inicio_total = 0

filas = 0
perdidas = 0

ultimo_t = None

error_serial = None

# ==========================================
# ADQUISICION SERIAL
# ==========================================

def leer_serial():

    global filas, perdidas
    global ultimo_t, error_serial

    while not detener.is_set():

        try:

            linea = ser.readline().decode(
                errors="ignore"
            ).strip()

            partes = linea.split(",")

            if len(partes) != 3:
                continue

            t, f, e = map(int, partes)

            with lock:

                tiempos.append(t)

                rf = flex.procesar(f)
                re = ext.procesar(e)

                if not grabando:
                    continue

                if ultimo_t is not None:

                    diferencia = t - ultimo_t

                    if diferencia > 1:
                        perdidas += diferencia - 1

                ultimo_t = t

                etiqueta, rep, duracion, fase = (
                    protocolo[fase_actual]
                )

                tiempo_fase = (
                    time.monotonic() - inicio_fase
                )

                # Calibracion durante el reposo

                if fase == "calibracion":

                    if tiempo_fase >= 1:

                        flex.calibracion.append(rf)
                        ext.calibracion.append(re)

                # Guardar datos originales

                writer.writerow([
                    t,
                    f,
                    e,
                    etiqueta,
                    ETIQUETAS[etiqueta],
                    rep,
                    fase,
                    int(tiempo_fase * 1000)
                ])

                filas += 1

                if filas % 1000 == 0:
                    f_csv.flush()

        except ValueError:
            continue

        except serial.SerialException as error:

            with lock:
                error_serial = str(error)

            print("Error serial:", error)
            break

# ==========================================
# INTERFAZ GRAFICA
# ==========================================

fig, ax = plt.subplots(
    4, 1,
    figsize=(13, 10),
    sharex=True
)

fig.canvas.manager.set_window_title(
    "EMG Data Acquisition"
)

fig.subplots_adjust(
    top=0.77,
    bottom=0.16,
    hspace=0.65
)

titulo = fig.text(
    0.5, 0.97,
    "EMG DATA ACQUISITION",
    ha="center",
    fontsize=20,
    fontweight="bold"
)

instruccion = fig.text(
    0.5, 0.91,
    "PRESIONA INICIAR",
    ha="center",
    fontsize=23,
    fontweight="bold"
)

contador = fig.text(
    0.5, 0.855,
    "Preparado",
    ha="center",
    fontsize=20
)

progreso = fig.text(
    0.5, 0.81,
    f"Movimientos: 0 / {TOTAL}",
    ha="center",
    fontsize=12
)

titulos = [
    "CH1 - Flexores | Original",
    "CH1 - Flexores | RMS",
    "CH2 - Extensores | Original",
    "CH2 - Extensores | RMS"
]

colores = [
    "tab:blue",
    "tab:blue",
    "tab:orange",
    "tab:orange"
]

lineas = []

for i in range(4):

    linea, = ax[i].plot(
        [], [],
        color=colores[i],
        linewidth=0.9
    )

    lineas.append(linea)

    ax[i].set_title(titulos[i])
    ax[i].set_ylabel("mV")
    ax[i].set_xlim(-SEGUNDOS, 0)
    ax[i].grid(alpha=0.25)

ax[0].set_ylim(0, 3300)
ax[2].set_ylim(0, 3300)

ax[1].set_ylim(0, 200)
ax[3].set_ylim(0, 200)

ax[3].set_xlabel("Tiempo (s)")

# ==========================================
# UMBRALES
# ==========================================

umbrales = []

for eje in [ax[1], ax[3]]:

    on = eje.axhline(
        0,
        color="red",
        linestyle="--",
        visible=False
    )

    off = eje.axhline(
        0,
        color="orange",
        linestyle="--",
        visible=False
    )

    umbrales.append((on, off))

# ==========================================
# ESTADISTICAS
# ==========================================

estadisticas = fig.text(
    0.5, 0.105,
    "Esperando datos...",
    ha="center",
    fontsize=11
)

# ==========================================
# BOTONES
# ==========================================

ax_inicio = fig.add_axes(
    [0.20, 0.025, 0.25, 0.05]
)

ax_stop = fig.add_axes(
    [0.55, 0.025, 0.25, 0.05]
)

btn_inicio = Button(
    ax_inicio,
    "INICIAR GRABACION"
)

btn_stop = Button(
    ax_stop,
    "DETENER Y GUARDAR"
)

# ==========================================
# INICIAR GRABACION
# ==========================================

def iniciar(event):

    global grabando, terminado
    global inicio_fase, inicio_total
    global fase_actual, ultimo_t

    with lock:

        if grabando or terminado:
            return

        if not tiempos:

            instruccion.set_text(
                "NO SE RECIBEN DATOS"
            )

            return

        fase_actual = 0

        flex.calibracion.clear()
        ext.calibracion.clear()

        inicio_total = time.monotonic()
        inicio_fase = inicio_total

        ultimo_t = None
        grabando = True

    print("Grabacion iniciada")


btn_inicio.on_clicked(iniciar)

# ==========================================
# DETENER GRABACION
# ==========================================

def finalizar(event=None):

    global grabando, terminado

    with lock:

        grabando = False
        terminado = True

        f_csv.flush()

    instruccion.set_text(
        "GRABACION FINALIZADA"
    )

    instruccion.set_color("green")

    contador.set_text(
        f"{filas:,} muestras guardadas"
    )

    print("\nArchivo guardado:")
    print(archivo)


btn_stop.on_clicked(finalizar)

# ==========================================
# ACTUALIZACION GRAFICA
# ==========================================

def actualizar(frame):

    global fase_actual, inicio_fase
    global grabando, terminado

    with lock:

        ahora = time.monotonic()

        if error_serial is not None:

            grabando = False
            terminado = True

            instruccion.set_text(
                "ERROR DE CONEXION SERIAL"
            )

            instruccion.set_color("red")

        if grabando:

            etiqueta, rep, duracion, fase = (
                protocolo[fase_actual]
            )

            transcurrido = ahora - inicio_fase

            if transcurrido >= duracion:

                if fase == "calibracion":

                    flex.calcular_umbral()
                    ext.calcular_umbral()

                fase_actual += 1

                if fase_actual >= len(protocolo):

                    grabando = False
                    terminado = True

                    f_csv.flush()

                    instruccion.set_text(
                        "GRABACION COMPLETADA"
                    )

                    instruccion.set_color("green")

                    contador.set_text(
                        f"{filas:,} muestras"
                    )

                    print("Dataset guardado:", archivo)

                else:

                    inicio_fase = ahora

                    etiqueta, rep, duracion, fase = (
                        protocolo[fase_actual]
                    )

                    transcurrido = 0

                    print(
                        f"[{rep}/{TOTAL}] "
                        f"{etiqueta.upper()}"
                    )

            if grabando:

                restante = max(
                    0,
                    duracion - transcurrido
                )

                if fase == "calibracion":

                    instruccion.set_text(
                        "CALIBRACION: RELAJA EL BRAZO"
                    )

                    instruccion.set_color("purple")

                else:

                    instruccion.set_text(
                        INSTRUCCIONES[etiqueta]
                    )

                    instruccion.set_color(
                        "green" if etiqueta == "reposo"
                        else "tab:blue"
                    )

                contador.set_text(
                    f"{restante:.1f} segundos"
                )

                porcentaje = min(
                    100,
                    100 * (ahora - inicio_total)
                    / DURACION_TOTAL
                )

                progreso.set_text(
                    f"Movimiento {rep}/{TOTAL} | "
                    f"Progreso: {porcentaje:.1f}%"
                )

        t = np.array(tiempos, dtype=float)

        datos = [
            np.array(flex.raw),
            np.array(flex.rms),
            np.array(ext.raw),
            np.array(ext.rms)
        ]

        valores_umbral = [
            (flex.umbral_on, flex.umbral_off),
            (ext.umbral_on, ext.umbral_off)
        ]

        muestras = filas
        faltantes = perdidas

    if len(t):

        x = (t - t[-1]) / 1000

        for i, y in enumerate(datos):

            lineas[i].set_data(x, y)

            if i in (1, 3) and len(y):

                ax[i].set_ylim(
                    0,
                    max(200, np.max(y) * 1.15)
                )

    for i, (on, off) in enumerate(valores_umbral):

        if on is not None:

            l_on, l_off = umbrales[i]

            l_on.set_visible(True)
            l_off.set_visible(True)

            l_on.set_ydata([on, on])
            l_off.set_ydata([off, off])

    estadisticas.set_text(
        f"Muestras guardadas: {muestras:,} | "
        f"Intervalos faltantes estimados: {faltantes:,} | "
        "Canales: 2"
    )

# ==========================================
# EJECUCION
# ==========================================

hilo = Thread(
    target=leer_serial,
    daemon=True
)

hilo.start()

animacion = FuncAnimation(
    fig,
    actualizar,
    interval=30,
    cache_frame_data=False
)

try:

    plt.show()

finally:

    detener.set()

    hilo.join()

    ser.close()

    f_csv.flush()
    f_csv.close()

    print("\n==============================")
    print("GRABACION FINALIZADA")
    print("Muestras:", filas)
    print("Intervalos faltantes:", perdidas)
    print("Archivo:", archivo)
    print("==============================")
