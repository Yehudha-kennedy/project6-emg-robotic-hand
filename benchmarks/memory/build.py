"""Arduino CLI 1.6.0. Run from repository root on Linux/WSL. Never uploads."""

import os, re, json, shutil, csv, subprocess, hashlib
from pathlib import Path

root = Path(os.environ.get("R4_ARDUINO", Path.home() / "emg-r4"))
cli = root / "arduino-cli"
os.environ.update(
    ARDUINO_DIRECTORIES_DATA=str(root / "data"),
    ARDUINO_DIRECTORIES_USER=str(root / "user"),
    LANG="C.UTF-8",
)
tools = root / "data/packages/esp32/tools/esp-x32/2411/bin/xtensa-esp-elf-"
board = "esp32:esp32:esp32"
metrics = Path("results/metrics")
metrics.mkdir(exist_ok=True, parents=True)
logs = Path("benchmarks/memory/reports")
logs.mkdir(exist_ok=True)
inputs = dict(
    acquisition="adquisicion/arduino/emg_grabar/emg_grabar.ino",
    D3="firmware/esp32/acquisition/emg_grabar_v3.ino",
    LED="firmware/esp32/hand_control/Mano_EMG_Original_LEDS.ino",
    binary="control/arduino/mano_abrir_cerrar/mano_abrir_cerrar.ino",
    updated="control/arduino/mano_emg_control/mano_emg_control.ino",
)


def call(*args):
    return subprocess.check_output(args, text=True, errors="replace")


def clean(s):
    return (
        s.replace(str(root), "$R4_ARDUINO")
        .replace(str(Path.cwd()), "$ROOT")
        .replace(str(Path.home()), "$HOME")
    )


def write(name, items):
    with (metrics / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, list(dict.fromkeys(k for i in items for k in i)), lineterminator="\n")
        w.writeheader()
        w.writerows(items)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


env = dict(
    board=board,
    cli=call(cli, "version").strip(),
    core=call(cli, "core", "list").splitlines()[1].split()[1],
    servo=call(cli, "lib", "list").split("ESP32Servo")[-1].split()[0],
    compiler=call(str(tools) + "g++", "--version").splitlines()[0],
    source_base="9bc2d076c7a7643e276cfe58736b4f31a69ca6d2",
    os="Linux x86_64",
    build="default partition, 240 MHz, 4 MB, compiler.cpp.extra_flags=-fstack-usage",
)
print(env, flush=True)
assert env["core"] == "3.2.1" and env["servo"] == "3.0.8"
(metrics / "build_environment.json").write_text(json.dumps(env, indent=2))
sections = []
builds = []
records = []
stack = []
for tag, path in [*inputs.items(), ("updated_compat", inputs["updated"])]:
    src = Path(path)
    sketch = root / "source" / src.stem
    target = root / "builds" / tag
    sketch.mkdir(exist_ok=True, parents=True)
    for file in [src, *src.parent.glob("*.h")]:
        shutil.copyfile(file, sketch / file.name)
    if tag == "updated_compat":
        h = sketch / "control_emg.h"
        h.write_text(re.sub(r"\bEPS\b", "EMG_RATIO_EPS", h.read_text()))
    command = [
        str(cli),
        "compile",
        "-v",
        "--fqbn",
        board,
        "--jobs",
        "5",
        "--build-property",
        "compiler.cpp.extra_flags=-fstack-usage",
        "--build-path",
        str(target),
        str(sketch),
    ]
    proc = subprocess.run(
        command, text=True, errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    log = proc.stdout
    (root / (tag + ".log")).write_text(log)
    builds.append(
        dict(
            variant=tag,
            source=path,
            sha256=sha(src),
            header_sha256=" ".join(sha(x) for x in src.parent.glob("*.h")),
            exit=proc.returncode,
            command=clean(" ".join(command)),
        )
    )
    print(tag, proc.returncode, clean(log[-640:]), flush=True)
    if proc.returncode:
        errors = [line for line in log.splitlines() if "error:" in line or "macro 'EPS'" in line]
        (logs / (tag + "_error.txt")).write_text(clean("\n".join(errors)) + "\n")
        assert tag == "updated" and "macro 'EPS'" in log
        continue
    builds[-1]["compiled_header_sha256"] = " ".join(sha(x) for x in sketch.glob("*.h"))
    elf = target / (src.name + ".elf")
    binary = target / (src.name + ".bin")
    size = call(str(tools) + "size", "-A", elf)
    sym = call(str(tools) + "nm", "-S", "-C", "--size-sort", elf)
    obj = call(str(tools) + "objdump", "-h", elf)
    (target / "nm.txt").write_text(sym)
    (logs / (tag + ".txt")).write_text(
        clean(
            log.splitlines()[0]
            + "\n"
            + "\n".join(log.splitlines()[-12:])
            + "\n"
            + size
            + obj
            + "\n"
            + "\n".join(sym.splitlines()[-25:])
        ).rstrip()
        + "\n"
    )
    assert list(target.glob("*.map"))
    s = {k: int(v) for k, v in re.findall(r"^(\.\S+)\s+(\d+)", size, re.M)}
    for k, v in s.items():
        sections.append(dict(variant=tag, section=k, bytes=v))
    for report in (target / "sketch").glob("*.su"):
        for line in report.read_text().splitlines():
            if not line:
                continue
            func, nb, kind = line.rsplit("\t", 2)
            stack.append(dict(variant=tag, function=clean(func), frame_bytes=nb, allocation=kind))
    flash, cap = map(int, re.search(r"Sketch uses (\d+).*?Maximum is (\d+)", log).groups())
    ram, dcap = map(int, re.search(r"Global variables use (\d+).*?Maximum is (\d+)", log).groups())

    def add(*keys):
        return sum(s.get("." + k, 0) for k in keys)

    assert ram == add("dram0.data", "dram0.bss", "dram1.data", "dram1.bss", "noinit")
    assert flash == add(
        "iram0.text",
        "iram0.vectors",
        "dram0.data",
        "dram1.data",
        "flash.text",
        "flash.rodata",
        "flash.appdesc",
        "flash.init_array",
        "eh_frame",
    )
    n = binary.stat().st_size
    records.append(
        dict(
            variant=tag,
            binary_B=n,
            binary_KiB=n / 1024,
            flash_B=flash,
            partition_B=cap,
            flash_pct=100 * flash / cap,
            delta_vs_acquisition_B=flash - records[0]["flash_B"] if records else 0,
            static_RAM_B=ram,
            build_DRAM_B=dcap,
            ram_pct=100 * ram / dcap,
            data_B=add("dram0.data", "dram1.data"),
            bss_B=add("dram0.bss", "dram1.bss"),
            iram_code_B=add("iram0.text", "iram0.vectors"),
            flash_text_B=add("flash.text"),
            rodata_B=add("flash.rodata"),
            filter_state_B=64 if tag in ["binary", "LED", "updated_compat"] else 0,
            envelope_ring_B=2400 if tag == "updated_compat" else 0,
            calibration_arrays_B=6000 if tag == "updated_compat" else "",
            lda_weights_B=0,
            sha256_bin=sha(binary),
            sha256_elf=sha(elf),
        )
    )
write("firmware_builds", builds)
write("memory_sections", sections)
write("flash_ram_benchmarks", records)
write("stack_frames", stack)
assert len(records) == len(inputs)
