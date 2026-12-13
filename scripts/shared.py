"""Common paths, fixed source map and local output helpers."""

import os, sys, hashlib, json
from pathlib import Path

for k in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"]:
    os.environ[k] = "1"
os.environ["MPLBACKEND"] = "Agg"
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src"))
M = Path("results/metrics")
P = Path("results/predictions")
L = Path("articulo/EMG_Articulo_R4/manuscrito")
R3 = Path("articulo/EMG_Articulo_YEHUDHAH_R3")
D = Path("datos/archivo_completo")
TMP = Path("build/r4")
for f in (M, P, L / "tables", TMP):
    f.mkdir(parents=True, exist_ok=True)
BASE = "9bc2d076c7a7643e276cfe58736b4f31a69ca6d2"
SEED = 4107


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(name, obj):
    (M / (name + ".json")).write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False, default=str) + "\n",
        encoding="utf8",
    )


def save(name, items, dest=M):
    df = items if isinstance(items, pd.DataFrame) else pd.DataFrame(items)
    assert len(df), name
    df.to_csv(dest / (name + ".csv"), index=False, float_format="%.10g", lineterminator="\n")
    return df


def read(name):
    return pd.read_csv(M / (name + ".csv"))


def raw(stamp):
    return next(D.rglob("*_" + stamp + ".csv"))


sources = {
    f"R{i:02}": raw(v) for i, v in enumerate("170911 173318 174924 213845 215027 221121".split(), 1)
}
old = {f"D{i:02}": raw(v) for i, v in enumerate("095357 095444 134402 163514 174114".split(), 1)}
samples = sorted(Path("datos/grabaciones").glob("*/*.csv"))
channels = ["flexores_mV", "extensores_mV"]
gestures = ["puno", "extension", "pulgar", "indice", "medio", "anular", "menique"]
tasks = {
    "pair": gestures[:2],
    "four": gestures[:3] + ["anular"],
    "fingers": gestures[2:],
    "seven": gestures,
}


def participant(r):
    return "P1" if r <= "R03" else "P2"


def sos():
    import re

    s = (
        Path("control/arduino/mano_emg_control/control_emg.h")
        .read_text(encoding="utf8")
        .split("SOS[4][5] = {")[1]
        .split("};")[0]
    )
    a = np.array(re.findall(r"[-0-9.]+(?=f)", s), float).reshape(4, 5)
    return np.insert(a, 3, 1.0, axis=1)
