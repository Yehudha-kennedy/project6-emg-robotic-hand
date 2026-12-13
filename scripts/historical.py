from shared import *
from sklearn.preprocessing import StandardScaler
import subprocess, shutil, sys


def centroid():
    rows = []
    screen = []
    for rid, path in old.items():
        d = pd.read_csv(path)
        cols = channels if "flexores_mV" in d else ["mV"]
        t = d.t_ms.to_numpy()
        rep = d.repeticion.to_numpy()
        label = d.etiqueta.to_numpy()
        cuts = np.flatnonzero((np.diff(t) != 1) | (np.diff(rep) != 0) | (label[:-1] != label[1:])) + 1
        keep = {}
        for a, b in zip(np.r_[0, cuts], np.r_[cuts, len(d)]):
            if rep[a] <= 0:
                continue
            k = (rep[a], label[a])
            if k not in keep or b - a > keep[k][1] - keep[k][0]:
                keep[k] = (a, b)
        rec = []
        for (r, y), (a, b) in keep.items():
            window = d[cols].iloc[a + 500 : min(b, a + 3000)].to_numpy(float)
            reason = (
                "flat file"
                if (d[cols].nunique() == 1).all()
                else ("short" if len(window) < 1000 else "included")
            )
            screen.append(
                dict(
                    recording=rid,
                    repetition=r,
                    label=y,
                    start=a,
                    stop=b,
                    retained=len(window),
                    status=reason,
                )
            )
            if reason == "included":
                x = np.log1p(np.r_[window.std(axis=0), np.abs(np.diff(window, axis=0)).mean(axis=0)])
                rec.append((r, y, x))
        if not rec:
            continue
        r, y, x = map(np.asarray, zip(*rec))
        for g in np.unique(r):
            tr = r != g
            z = StandardScaler().fit(x[tr]).transform(x)
            cl = np.unique(y[tr])
            centers = np.array([z[tr & (y == c)].mean(0) for c in cl])
            for i in np.where(~tr)[0]:
                pred = cl[np.argmin(((centers - z[i]) ** 2).sum(1))]
                rows.append(dict(recording=rid, repetition=g, label=y[i], prediction=pred))
    save("historical_screen", screen)
    p = save("historical_baseline_predictions", rows, P)
    print(pd.crosstab(p.label, p.prediction), len(p), (p.label == p.prediction).sum(), flush=True)


def run(s, *args):
    result = subprocess.run(
        [sys.executable, s, *args],
        capture_output=True,
        text=True,
        encoding="utf8",
        env=dict(os.environ, PYTHONUTF8="1"),
    )
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout.replace(str(ROOT), "$ROOT")


def original():
    report = []
    for p in ["1", "2"]:
        report.append(
            run(
                "src/entrenar_modelo.py",
                f"datos/grabaciones/participante{p}/*.csv",
                "--extra",
                f"datos/grabaciones/participante{3-int(p)}/*.csv",
                "--salida",
                str(TMP / f"p{p}.json"),
            )
        )
    frozen = "modelos/historial/modelo_lda_participante2_v2.json"
    report.append(
        run("src/validar_modelo.py", frozen, str(sources["R06"]), "--figura", str(TMP / "v2.png"))
    )
    for r, path in sources.items():
        report.append(r + "\n" + run("src/simular_firmware.py", str(path), "0.5", "0.6"))
    report.append(
        run(
            "src/calidad_grabaciones.py",
            *[str(i) for i in sources.values()],
            str(raw("211708")),
            "--markdown",
        )
    )
    mirror = TMP / "legacy"
    shutil.copytree(R3, mirror, dirs_exist_ok=True)
    for name in ["main", "institutional"]:
        for _ in range(3):
            subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", name + ".tex"],
                cwd=mirror / "manuscrito",
                check=True,
                stdout=subprocess.DEVNULL,
            )
    report.append(run(mirror / "reproducibilidad/verify_delivery.py"))
    (M / "legacy_execution.txt").write_text("\n".join(report).strip() + "\n", encoding="utf8")
    shutil.copyfile(R3 / "reproducibilidad/evaluate.py", TMP / "evaluate.py")
    folder = TMP / "allcuts"
    folder.mkdir(exist_ok=True)
    for p in samples:
        shutil.copyfile(p, folder / p.name)
    out = run(TMP / "evaluate.py", "--csv-dir", str(folder))
    prev = pd.read_csv(R3 / "reproducibilidad/predictions.csv")
    cur = pd.read_csv(TMP / "predictions.csv")
    print(len(cur), "R3 disagreements", (prev.prediction != cur.prediction).sum())
    save("r3_recheck", pd.read_csv(TMP / "metrics.csv"))
    save("r3_recheck_predictions", cur.drop(columns=[k for k in cur if k.startswith("log_")]), P)


if __name__ == "__main__":
    centroid()
    original()
