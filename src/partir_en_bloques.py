# partir_en_bloques.py
# Parte cada grabacion en 3 bloques consecutivos (intentos 1-19, 20-38 y 39-56) para tener archivos mas chicos.
# Los bloques NO son personas distintas: siguen siendo los mismos 2 participantes. Por eso el nombre de cada
# archivo dice participante, grabacion y bloque, y el indice indica de que grabacion sale cada uno.
# Ojo: para evaluar un modelo, los bloques de una misma grabacion no son independientes entre si; la prueba
# honesta sigue siendo entrenar con unas grabaciones y probar en otra (ver entrenar_modelo.py).
#
# Uso (desde la raiz del repositorio):  python src/partir_en_bloques.py
#   lee datos/grabaciones/<participante>/*.csv y escribe datos/bloques/ + datos/bloques/indice_bloques.csv

import os, glob
import numpy as np
import pandas as pd

raiz = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
entrada = os.path.join(raiz, "datos", "grabaciones")
salida = os.path.join(raiz, "datos", "bloques")
os.makedirs(salida, exist_ok=True)
CORTES = (19, 38)                      # ultimo intento del bloque 1 y del bloque 2

indice = []
for carpeta in sorted(glob.glob(os.path.join(entrada, "participante*"))):
    participante = os.path.basename(carpeta)
    for g, archivo in enumerate(sorted(glob.glob(os.path.join(carpeta, "emg_dual_*.csv"))), start=1):
        d = pd.read_csv(archivo)
        r = d.repeticion.to_numpy()
        # la calibracion inicial (repeticion 0, fase calibracion) va al bloque 1; el reposo final, al bloque 3
        bloque = np.where(r == 0, np.where(d.fase.to_numpy() == "final", 3, 1),
                          np.where(r <= CORTES[0], 1, np.where(r <= CORTES[1], 2, 3)))
        for b in (1, 2, 3):
            parte = d[bloque == b]
            nombre = f"{participante}_grabacion{g}_bloque{b}.csv"
            parte.to_csv(os.path.join(salida, nombre), index=False)
            mov = parte[parte.fase == "movimiento"].groupby("repeticion").etiqueta.first()
            fila = {"archivo": nombre, "participante": participante, "grabacion": g, "bloque": b,
                    "origen": os.path.basename(archivo), "intentos": len(mov), "filas": len(parte)}
            fila.update({c: int((mov == c).sum()) for c in ["pulgar", "indice", "medio", "anular", "menique", "puno", "extension"]})
            indice.append(fila)
            print(f"{nombre}: {len(mov)} intentos, {len(parte)} filas")
pd.DataFrame(indice).to_csv(os.path.join(salida, "indice_bloques.csv"), index=False)
print(f"\n{len(indice)} bloques de {len({f['participante'] for f in indice})} participantes en {salida}")
