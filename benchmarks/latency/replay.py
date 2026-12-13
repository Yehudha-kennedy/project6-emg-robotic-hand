"""Execute with g++ and Python 3 on Linux. Raw traces never enter output CSVs."""

from pathlib import Path
import os, sys, json, subprocess, shutil, tempfile, concurrent.futures
import pandas as pd
from io import StringIO

root = Path.cwd()
out = root / "results/metrics"
driver = root / "control/pruebas"
source = root / "control/arduino/mano_emg_control"
bench = root / "benchmarks/latency"


def run(*cmd, **kw):
    return subprocess.check_output(cmd, text=True, **kw)


def save(key, rows):
    pd.DataFrame(rows).to_csv(out / (key + ".csv"), index=False)


def execute(job):
    r, path, case = job
    flags = {
        "MAV": ["--mav"],
        "win50": ["ventana_ms=50"],
        "win200": ["ventana_ms=200"],
        "free": ["--sin_forzar"],
        "proportional": ["--modo", "prop"],
    }.get(case, [])
    env = dict(os.environ, R4_CASE=case)
    y = json.loads(run(tmp / "stress", path, *flags, env=env))
    del y["grabacion"]
    if case == "control":
        base = json.loads(run(driver / "compilado/reproducir", path))
        del base["grabacion"]
        assert y == base
    return dict(recording=r, scenario=case, **y)


def main():
    report = run(
        sys.executable,
        driver / "evaluar_control.py",
        "--markdown",
        "--extra",
        "datos/excluidas/participante2/*.csv",
    )
    rows = [
        dict(result=line[:5].strip(), check=line[5:].strip())
        for line in report.splitlines()
        if line.startswith(("PASA", "FALLA"))
    ]
    assert len(rows) == 28 and all(x["result"] == "PASA" for x in rows)
    save("controller_tests", rows)
    save(
        "failure_modes",
        [
            x
            for x in rows
            if any(
                s in x["check"]
                for s in [
                    "Timeout",
                    "Parada",
                    "parada",
                    "electrodo",
                    "senal",
                    "atrasado",
                    "cocontraccion",
                    "refractario",
                    "Refractario",
                    "valida ->",
                ]
            )
        ],
    )
    cpp = (
        (driver / "reproducir.cpp")
        .read_text()
        .replace(
            "  // ---------- intentos,",
            (bench / "stress.inc").read_text() + "\n  // ---------- intentos,",
        )
    )
    extra = """if (getenv("R4_EVENTS") && (t.clase=="puno" || t.clase=="extension")){
      FILE *fe=fopen(getenv("R4_EVENTS"),"a");
      fprintf(fe,"%d,%s,%d,%d,%d,%d,%d,%d,%d\\n",kv.first,t.clase.c_str(),t.k0*10,hay_c,hay_a,primera<0?-1:10*(primera-t.k0),cc,*std::max_element(usados.begin(),usados.end()),intento_cal+1);
      fclose(fe);
    }"""
    cpp = cpp.replace("    if (cc) cc_trials++;", extra + "\n    if (cc) cc_trials++;")
    (tmp / "stress.cpp").write_text("#include <random>\n" + cpp)
    for name, src in [("stress", tmp / "stress.cpp"), ("tick", bench / "timing.cpp")]:
        run("g++", "-O2", "-std=c++17", "-I" + str(source), src, "-o", tmp / name)
    (out / "controller_timing.csv").write_text(run(tmp / "tick"))
    (out / "controller_host.txt").write_text(
        run("g++", "--version").splitlines()[0]
        + "\n"
        + sys.version.split()[0]
        + " Linux x86_64, g++ -O2 -std=c++17, one thread\n"
    )
    jobs = []
    events = []
    for i, stamp in enumerate("170911 173318 174924 213845 215027 221121 211708 174114".split(), 1):
        path = next(Path("datos/archivo_completo").rglob("*_" + stamp + ".csv"))
        r = f"R{i:02}" if i <= 6 else ["lowSNR", "D05"][i - 7]
        local = tmp / (r + ".csv")
        shutil.copyfile(path, local)
        cases = (
            "control free proportional MAV win50 win200 noise5 noise20 drift gain70 mismatch clip missing1 jitter swap".split()
            if i <= 6
            else ["control"]
        )
        jobs.extend((r, local, c) for c in cases)
        ep = tmp / (r + ".txt")
        val = json.loads(run(tmp / "stress", local, env=dict(os.environ, R4_EVENTS=str(ep))))
        e = pd.read_csv(
            ep,
            names=[
                "repetition",
                "cue",
                "cue_ms",
                "closed",
                "opened",
                "first_ms",
                "coactivation",
                "last_cal_rep",
                "attempts",
            ],
        )
        e["recording"] = r
        e["valid"] = val["calibracion_valida"]
        e["hit"] = ((e.cue == "puno") & (e.closed == 1) & (e.opened == 0)) | (
            (e.cue == "extension") & (e.opened == 1) & (e.closed == 0)
        )
        e["no_command"] = (e.closed + e.opened) == 0
        e["latency_ms"] = e.first_ms.where(e.hit)
        e["after_calibration"] = e.repetition > e.last_cal_rep
        assert e.hit.sum() == val["punos_ok"] + val["aperturas_ok"]
        events.append(e)
    save("controller_latency", pd.concat(events))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        allrows = list(pool.map(execute, jobs))
    d = pd.DataFrame(allrows)
    save("controller_reliability", d[d.scenario.isin(["control", "free", "proportional"])])
    save("robustness_analysis", d)
    summary = []
    for case, group in d[d.recording.str.startswith("R")].groupby("scenario"):
        if case == "proportional":
            continue
        ok = group[group.calibracion_valida]
        n = (ok.punos + ok.aperturas).sum()
        hit = (ok.punos_ok + ok.aperturas_ok).sum()
        summary.append(
            dict(
                scenario=case,
                valid=len(ok),
                total=len(group),
                n=n,
                hits=hit,
                hit_fraction=hit / n if n else None,
                non_successes=n - hit,
                rest_per_min=ok.ordenes_en_reposo.sum() / ok.minutos_reposo.sum() if n else None,
                stops=ok.paradas.sum(),
                timeouts=ok.timeouts.sum(),
                cocontraction_trials=ok.intentos_con_cocontraccion.sum(),
            )
        )
    save("robustness_metrics", summary)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        main()
