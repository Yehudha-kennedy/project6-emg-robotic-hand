# revisar_calidad.py - semaforo de calidad de la senal EMG ANTES de grabar (1 o 2 sensores AD8232)
# Uso: py revisar_calidad.py (Windows) o python3 revisar_calidad.py (Mac), con emg_grabar.ino cargado (921600 baudios)
# Relajas 8 s, cierras el puno fuerte 3 s y relajas 2 s. Con dos sensores, ademas abres y estiras
# los dedos fuerte 3 s y relajas 2 s. Para cada sensor mide:
#   - saturacion: muestras pegadas a los topes del ADC (electrodo seco, despegado o recien puesto)
#   - zumbido de 60 Hz en reposo (cargador conectado, cables cerca de la corriente, mala referencia)
#   - ruido en reposo dentro de 65-150 Hz, la banda donde tu montaje tiene mejor senal/ruido
#   - SNR: cuanto sube la senal con SU movimiento respecto al reposo (en dB):
#          flexores -> cerrar el puno, extensores -> abrir y estirar los dedos
# Repite hasta que todo salga VERDE. Los scripts de grabacion tambien la usan si esta en la misma carpeta.
import sys, time
import numpy as np
from scipy import signal

FS = 1000
# Limites sacados de tus sesiones (16 nov: buena; 24 nov: inservibles)
#                   (verde hasta, amarillo hasta)    sesion buena     sesiones malas
LIMITES = {"saturacion_pct": (0.1, 0.5),         #  0 %              0-47 %
           "red60_mV":       (50, 150),          #  17-24 mV         5-1112 mV
           "ruido_mV":       (6, 10)}            #  1.8-5.0 mV       8-71 mV
SNR_DB = (8, 5)                                  #  5-13 dB          -2 a 4 dB  (verde desde 8, rojo bajo 5)

NOMBRES = {"saturacion_pct": ("Saturacion del ADC", "%"), "red60_mV": ("Zumbido de 60 Hz (reposo)", "mV"),
           "ruido_mV": ("Ruido 65-150 Hz (reposo)", "mV"), "snr_dB": ("Movimiento vs reposo (SNR)", "dB")}
CONSEJOS = {
    "saturacion_pct": "La senal toca los topes del ADC. Si acabas de poner los electrodos espera 1-2 min; "
                      "revisa que ninguno este despegado o seco y no tires de los cables.",
    "red60_mV": "Mucho zumbido de la red: desconecta el cargador de la laptop, aleja el sensor de enchufes y cables "
                "de corriente, junta los 3 cables del sensor y revisa el electrodo de referencia (sobre hueso).",
    "ruido_mV": "Ruido alto: limpia la piel con alcohol, usa electrodos NUEVOS (el gel seco sube la impedancia), "
                "presionalos bien, pega los cables al brazo con cinta y apoya el brazo relajado.",
    "snr_dB": "El movimiento casi no se distingue del reposo: pon los dos electrodos de medida sobre el vientre del "
              "musculo (donde mas se endurece), a 2-3 cm, en la direccion del musculo, y haz el movimiento fuerte.",
}


def filtro_emg(x):
    """Pasa banda 65-150 Hz + notch en 60 y 120 Hz (sin desfase)."""
    x = np.asarray(x, float)
    sos = signal.butter(2, [65, 150], btype="band", fs=FS, output="sos")
    y = signal.sosfiltfilt(sos, x - np.mean(x))
    for f0, q in ((60, 5), (120, 10)):
        b, a = signal.iirnotch(f0, q, fs=FS)
        y = signal.filtfilt(b, a, y)
    return y


def red60(x):
    """Amplitud (mV) del zumbido de 60 Hz: mediana de bloques de 1 s (60 ciclos exactos por bloque)."""
    x = np.asarray(x, float)
    ref = np.exp(-2j * np.pi * 60 * np.arange(FS) / FS)
    amps = [2 * abs(np.mean((x[k:k + FS] - x[k:k + FS].mean()) * ref)) for k in range(0, len(x) - FS + 1, FS)]
    return float(np.median(amps))


def medir(x, reposo, activo=None):
    """x: senal continua en mV de UN sensor; reposo y activo: slices de x."""
    x = np.asarray(x, float)
    y = filtro_emg(x)
    m = {"saturacion_pct": 100 * float(np.mean((x < 200) | (x > 3000))),
         "red60_mV": red60(x[reposo]),
         "ruido_mV": float(np.sqrt(np.mean(y[reposo] ** 2)))}
    if activo is not None:
        m["snr_dB"] = float(20 * np.log10(np.sqrt(np.mean(y[activo] ** 2)) / m["ruido_mV"]))
    return m


def color(clave, v):
    if clave == "snr_dB":
        return "VERDE" if v >= SNR_DB[0] else "AMARILLO" if v >= SNR_DB[1] else "ROJO"
    verde, amarillo = LIMITES[clave]
    return "VERDE" if v <= verde else "AMARILLO" if v <= amarillo else "ROJO"


def informe(m, titulo="Sensor"):
    """Imprime el semaforo de un sensor y devuelve sus colores."""
    print(f"\n  {titulo}")
    colores = {}
    for k, v in m.items():
        nombre, unidad = NOMBRES[k]
        colores[k] = color(k, v)
        print(f"  {nombre:28s} {v:7.1f} {unidad:3s} {colores[k]}")
    for k, c in colores.items():
        if c != "VERDE":
            print(f"  - {CONSEJOS[k]}")
    return colores


def leer(ser, segundos):
    """Lee 't_ms,mV' o 't_ms,mV,mV_ext' del ESP32 y devuelve una lista de muestras (1 o 2 valores cada una)."""
    datos, fin = [], time.time() + segundos
    while time.time() < fin:
        p = ser.readline().decode(errors="ignore").strip().split(",")
        if len(p) in (2, 3) and all(s.isdigit() for s in p):
            datos.append([int(v) for v in p[1:]])
    return datos


def prueba(ser):
    """Relaja, cierra fuerte, relaja (y con 2 sensores: abre fuerte, relaja). Devuelve True si no hay nada en ROJO."""
    ser.reset_input_buffer()
    print("\nREVISION DE CALIDAD: brazo apoyado, mano relajada (8 s)...", flush=True)
    partes = [leer(ser, 8)]
    if len(partes[0]) < 6000:
        print(f"Llegan pocos datos ({len(partes[0])} en 8 s; lo normal son unos 8000). "
              "Carga emg_grabar.ino (921600 baudios) y cierra el Serial Monitor.")
        return False
    canales = len(partes[0][-1])
    print("\a>>> CIERRA EL PUNO FUERTE (3 s) <<<", flush=True)
    partes.append(leer(ser, 3))
    print("Relaja.", flush=True)
    partes.append(leer(ser, 2))
    if canales == 2:
        print("\a>>> ABRE Y ESTIRA LOS DEDOS FUERTE (3 s) <<<", flush=True)
        partes.append(leer(ser, 3))
        print("Relaja.", flush=True)
        partes.append(leer(ser, 2))
    partes = [[m for m in p if len(m) == canales] for p in partes]
    x = np.array([m for p in partes for m in p], dtype=float)
    n = np.cumsum([0] + [len(p) for p in partes])           # donde empieza cada parte
    reposo = slice(1000, n[1])
    colores = informe(medir(x[:, 0], reposo, slice(n[1] + 500, n[2])), "Sensor 1: FLEXORES (cerrar el puno)")
    if canales == 2:
        colores_ext = informe(medir(x[:, 1], reposo, slice(n[3] + 500, n[4])), "Sensor 2: EXTENSORES (abrir los dedos)")
        colores.update({k + "_ext": c for k, c in colores_ext.items()})
    if all(c == "VERDE" for c in colores.values()):
        print("\n  => Todo en VERDE: puedes grabar.")
    elif "ROJO" in colores.values():
        print("\n  => Hay algo en ROJO: corrigelo antes de grabar o los datos no serviran.")
    else:
        print("\n  => Aceptable, pero mejorable.")
    return "ROJO" not in colores.values()


if __name__ == "__main__":
    import serial                      # py -m pip install pyserial (Windows) / python3 -m pip install pyserial (Mac)
    from serial.tools import list_ports
    VID_ESP32 = (0x10C4, 0x1A86, 0x0403, 0x303A)   # CP210x, CH340/CH9102, FTDI, USB nativo de Espressif
    PISTAS = ("usbserial", "slab_usbtouart", "wchusbserial", "usbmodem", "cp210", "ch340", "ch910", "usb-serial", "usb serial")
    puerto = sys.argv[1] if len(sys.argv) > 1 else next(
        (p.device for p in list_ports.comports()
         if p.vid in VID_ESP32 or any(k in f"{p.device} {p.description} {p.hwid}".lower() for k in PISTAS)), None)
    if puerto is None:
        print("No encuentro el ESP32. Revisa que el cable USB sea de datos y que el driver (CP210x o CH340) este instalado.")
        print("Puertos que veo:", ", ".join(p.device for p in list_ports.comports()) or "ninguno")
        print("Windows: Administrador de dispositivos > Puertos (COM y LPT). Mac: en la Terminal, ls /dev/cu.*")
        sys.exit(1)
    print("Usando el puerto:", puerto, flush=True)
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout = puerto, 921600, 1
    ser.dtr = False                    # evita reiniciar o bloquear el ESP32 al abrir el puerto
    ser.rts = False
    ser.open()
    time.sleep(1)
    while True:
        prueba(ser)
        if input("\nEnter = repetir la revision, q = salir: ").strip().lower() == "q":
            break
    ser.close()
