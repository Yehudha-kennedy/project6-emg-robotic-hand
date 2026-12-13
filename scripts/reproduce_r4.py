"""R4 local stage runner. Existing raw inputs are never edited."""

from shared import *
import argparse, subprocess, shutil

stages = "inventory historical features classify telemetry engineering trace_kicad firmware replay latency plots report paper test package".split()


def run(*args):
    print("Running", args[1] if len(args) > 1 else args[0], flush=True)
    subprocess.run(args, check=True)


def py(stage):
    run(sys.executable, "scripts/" + stage + ".py")


def execute(stage, archive):
    if stage in ["classify", "latency", "plots"] and not (TMP / "full.pkl").exists():
        py("features")
    if stage == "classify" and not (TMP / "p2.json").exists():
        py("historical")
    if stage == "plots" and not (TMP / "pulley.npy").exists():
        py("engineering")
    if stage == "telemetry":
        if archive:
            run(sys.executable, "scripts/telemetry.py", str(archive))
        else:
            assert (M / "independent_session_metrics.csv").is_file()
            print("Private input omitted. Retaining the supplied aggregate summaries.")
    elif stage == "test":
        run(sys.executable, "-m", "pytest", "-q", "tests")
    elif stage in ["paper", "package"]:
        run(sys.executable, "scripts/publication.py", stage)
    elif stage in ["firmware", "replay"]:
        script = "benchmarks/memory/build.py" if stage == "firmware" else "benchmarks/latency/replay.py"
        if os.name == "nt":
            command = ("python3 " if stage == "firmware" else "~/emg-r4/venv/bin/python ") + script
            run("wsl.exe", "--", "bash", "-lc", command)
        else:
            run("python3", script)
    else:
        py(stage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=stages + ["all"], default="all", nargs="?")
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    if args.stage == "telemetry" and not args.archive:
        parser.error("Pass --archive with the private ZIP to recompute telemetry.")
    for stage in stages if args.stage == "all" else [args.stage]:
        execute(stage, args.archive)
