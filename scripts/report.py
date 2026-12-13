"""One numeric source for R4 tables, manuscript macros and README."""

from shared import *
import re, subprocess

tab = L / "tables"


def tex(name, s):
    (tab / (name + ".tex")).write_text(s.strip() + "\n", encoding="utf8", newline="\n")


def table(name, cols, header, rows):
    body = [" & ".join(str(x) for x in row) + r" \\" for row in rows]
    tex(
        name,
        r"\begin{tabular}{@{}"
        + cols
        + r"@{}}\toprule"
        + "\n"
        + header
        + r" \\\midrule"
        + "\n"
        + "\n".join(body)
        + "\n"
        + r"\bottomrule\end{tabular}",
    )


def pct(v):
    return f"{100*v:.1f}"


def val(df, **cond):
    for k, v in cond.items():
        df = df[df[k] == v]
    assert len(df) == 1, cond
    return df.iloc[0]


def render():
    names = {
        "pair": "Fist/open",
        "four": "Four gestures",
        "fingers": "Five digits",
        "seven": "Seven actions",
    }
    labels = ["P1", "P2"]
    allm = read("classification_metrics")
    lda = allm.query("model=='LDA' and variant=='full' and protocol=='source'")
    ci = read("confidence_intervals").query(
        "model=='LDA' and variant=='full' and metric=='balanced_accuracy'"
    )
    hw = read("flash_ram_benchmarks")
    tm = read("host_latency")
    mm = read("model_memory")
    rec = read("controller_latency")
    rec = rec[rec.recording.str.startswith("R")]
    r = read("controller_reliability").query("scenario=='control' and recording.str.startswith('R')")
    power = read("power_scenarios")
    logs = read("independent_session_metrics")
    results = []
    md = []
    mac = {}
    extra = []

    def macro(name, v, file, kind="retrospective_analysis", u="count", note=""):
        mac[name] = str(v)
        extra.append(
            dict(
                metric_name=name,
                system_component=file,
                model="",
                task="",
                participant="",
                recording="",
                validation_protocol="report summary",
                value=float(v),
                unit=u,
                uncertainty="",
                sample_size="",
                evidence_type=kind,
                source_file="results/metrics/" + file + ".csv",
                source_script="scripts/report.py",
                notes=note,
            )
        )

    for p, suf in zip(labels, ["A", "B"]):
        for k, name in names.items():
            x = val(lda, task=k, participant=p)
            b = val(ci, task=k, participant=p)
            t = val(tm, stage="predict", participant=p, task=k, model="LDA", variant="full")
            m = val(mm, participant=p, task=k, model="LDA", variant="full")
            results.append(
                [
                    p,
                    name,
                    int(x.n),
                    pct(x.accuracy),
                    pct(x.macro_precision),
                    pct(x.macro_f1),
                    f"{pct(b.lo)}--{pct(b.hi)}",
                ]
            )
            md.append(
                f"| {p} | {name} | {int(x.n)} | {pct(x.accuracy)} | {pct(x.balanced_accuracy)} | {pct(x.macro_f1)} | {int(m.export_float32_B)} | {t.median_us:.2f} |"
            )
            for key, col in [("BA", "balanced_accuracy"), ("F", "macro_f1")]:
                macro(
                    k + key + suf,
                    pct(x[col]),
                    "classification_metrics",
                    u="%",
                    note=p + " " + k + " source LDA " + col,
                )
            if k == "seven":
                macro(
                    "time" + suf,
                    f"{t.median_us:.2f}",
                    "host_latency",
                    "host_benchmark",
                    "us",
                    p + " seven LDA median predict",
                )
                macro(
                    "xfer" + suf,
                    pct(
                        val(
                            allm, participant=p, protocol="transfer", task=k, model="LDA"
                        ).balanced_accuracy
                    ),
                    "classification_metrics",
                    u="%",
                    note="transfer to " + p,
                )
                macro(
                    "sil" + suf,
                    f"{val(read('separability'),task='fingers',participant=p).silhouette:.3f}",
                    "separability",
                    u="ratio",
                    note=p + " fingers",
                )
    table("lda", "llrrrrr", r"ID & Task & $n$ & BA & Prec. & F1 & BA interval", results)
    hist = allm.iloc[0]
    for k, v in [
        ("histAcc", hist.accuracy),
        ("histBA", hist.balanced_accuracy),
        ("histF", hist.macro_f1),
        ("frozenBA", val(allm, model="LDAv2", task="seven").balanced_accuracy),
    ]:
        macro(k, pct(v), "classification_metrics", u="%")
    macro("histN", int(hist.n), "classification_metrics")
    macro("histHit", int(hist.correct), "classification_metrics")
    names_hw = ["Acquisition", "D3", "LED", "Binary", "Updated*"]
    table(
        "memory",
        "lrrrr",
        r"Build & BIN & Flash & RAM & Frame",
        [
            [
                n,
                x.binary_B,
                x.flash_B,
                x.static_RAM_B,
                read("stack_frames").query("variant==@x.variant").frame_bytes.max(),
            ]
            for n, x in zip(names_hw, hw.itertuples())
        ],
    )
    for k, v in [("flashApp", hw.flash_B.iloc[-1]), ("ramApp", hw.static_RAM_B.iloc[-1])]:
        macro(k, int(v), "flash_ram_benchmarks", "cross_compilation", "B")
    table(
        "telemetry",
        "lrrrrr",
        r"Log & Rows & Span & Hz & Cal. & Enabled",
        [
            [
                x.recording,
                x.n,
                f"{x.duration_s:.2f}",
                f"{x.effective_Hz:.2f}",
                f"{x.calibration_s:.2f}",
                f"{x.enabled_s:.2f}",
            ]
            for x in logs.itertuples()
        ],
    )
    for k, v, u in [
        ("logN", logs.n.sum(), "rows"),
        ("logT", f"{logs.duration_s.sum():.2f}", "s"),
        ("logOn", f"{logs.enabled_s.sum():.2f}", "s"),
        ("logOff", f"{100*logs.disabled_s.sum()/logs.duration_s.sum():.2f}", "%"),
        ("logActive", logs.active_prediction_rows.sum(), "rows"),
    ]:
        macro(k, v, "independent_session_metrics", "recorded_experimental_data", u)
    for key, v, u in [
        ("hits", rec.hit.sum(), "cues"),
        ("eventN", len(rec), "cues"),
        ("lateN", rec.after_calibration.sum(), "cues"),
        ("lateHits", rec[rec.after_calibration].hit.sum(), "cues"),
        ("missN", rec.no_command.sum(), "cues"),
        ("cueTime", f"{rec.latency_ms.median()/1000:.3f}", "s"),
        ("closeT", f"{rec[rec.cue=='puno'].latency_ms.median()/1000:.3f}", "s"),
        ("openT", f"{rec[rec.cue=='extension'].latency_ms.median()/1000:.3f}", "s"),
    ]:
        macro(key, v, "controller_latency", "offline_replay", u)
    macro(
        "restRate",
        f"{r.ordenes_en_reposo.sum()/r.minutos_reposo.sum():.2f}",
        "controller_reliability",
        "offline_replay",
        "orders/min",
    )
    table(
        "replay",
        "lrrrrrr",
        r"File & Cal. & Close & Open & Rest & D-C & D-O",
        [
            [
                x.recording,
                x.calibraciones,
                f"{x.punos_ok}/{x.punos}",
                f"{x.aperturas_ok}/{x.aperturas}",
                x.ordenes_en_reposo,
                x.dedos_cierran,
                x.dedos_abren,
            ]
            for x in r.itertuples()
        ],
    )
    for nm, which, unit, fmt in [
        ("logic", "rail_sum_W", "W", ".3f"),
        ("minute", "rail_J_per_min", "J/min", ".2f"),
    ]:
        for suf, x in zip(["Lo", "Hi"], power[power.scenario == "processing240"][which]):
            macro(nm + suf, format(x, fmt), "power_scenarios", "analytical_estimate", unit)
    rows = []
    for k, label in zip(
        [
            "acquisition240",
            "comparator_stopped",
            "comparator_one",
            "comparator_five",
            "comparator_stall",
        ],
        ["Logic only", "Stopped", "One moving", "Five moving", "Five stalled"],
    ):
        sub = power[power.scenario == k]
        rows.append(
            [label, f"{sub.comparator_servo_W.iloc[0]:.2f}", *[f"{x:.3f}" for x in sub.rail_sum_W]]
        )
    table("energy", "lrrr", r"Scenario & Motors & Sum, low & Sum, high", rows)
    rows = []
    for code, name in zip(
        [
            "full",
            "flex",
            "ext",
            "time",
            "frequency",
            "hjorth",
            "amplitude",
            "reduced",
            "short500",
            "short1000",
            "mean500",
            "overlap50",
            "causal65",
            "env50",
            "env200",
            "rest8",
        ],
        [
            "All features",
            "Volar only",
            "Dorsal only",
            "Time domain",
            "Spectral",
            "Hjorth",
            "Amplitude",
            "Reduced",
            "First 0.5 s",
            "First 1 s",
            "0.5 s disjoint",
            "50\\% overlap",
            "Causal cascade",
            "50 ms envelope",
            "200 ms envelope",
            "With rest",
        ],
    ):
        sub = allm.query("model=='LDA' and protocol=='source' and variant==@code")
        sub = sub[sub.task == ("rest8" if code == "rest8" else "seven")]
        rows.append(
            [
                name,
                int(sub.features.iloc[0]),
                *[
                    pct(v)
                    for p in labels
                    for v in val(sub, participant=p)[["balanced_accuracy", "macro_f1"]]
                ],
            ]
        )
    table("ablation", "lrrrrr", r"Features or change & $F$ & BA1 & F1$_1$ & BA2 & F1$_2$", rows)
    rows = []
    for k in [
        "majority",
        "random",
        "centroid",
        "KNN",
        "linearSVM",
        "RBF",
        "forest",
        "MLP",
        "logistic",
        "LDA",
    ]:
        v = allm.query("model==@k and task=='seven' and protocol=='source' and variant=='full'")
        rows.append(
            [
                k,
                *[
                    pct(j)
                    for p in labels
                    for j in val(v, participant=p)[["balanced_accuracy", "macro_f1"]]
                ],
            ]
        )
    table("models", "lrrrr", r"Model & BA1 & F1$_1$ & BA2 & F1$_2$", rows)
    tex("metrics", "\n".join(r"\newcommand{\res" + k + "}{" + v + "}" for k, v in mac.items()))
    readme = Path("scripts/README.template.md")
    if readme.exists():
        text = readme.read_text(encoding="utf8").replace("@LDA@", "\n".join(md))
        text = text.replace(
            "@MEMORY@",
            "\n".join(
                f"| {k} | {x.flash_B} | {x.static_RAM_B} | {x.binary_B} |"
                for k, x in zip(names_hw, hw.itertuples())
            ),
        )
        for k, v in mac.items():
            text = text.replace("@" + k + "@", v)
        assert not re.search("@[a-zA-Z]+@", text)
        Path("README.md").write_text(text, encoding="utf8", newline="\n")
    register(extra)


def register(extra):
    key = [
        "metric_id",
        "metric_name",
        "system_component",
        "model",
        "task",
        "participant",
        "recording",
        "validation_protocol",
        "value",
        "unit",
        "uncertainty",
        "sample_size",
        "evidence_type",
        "source_file",
        "source_script",
        "git_commit",
        "notes",
    ]
    entries = []
    paths = {
        "classification_metrics": ("scripts/classify.py", "retrospective_analysis"),
        "separability": ("scripts/features.py", "retrospective_analysis"),
        "independent_session_metrics": ("scripts/telemetry.py", "recorded_experimental_data"),
        "flash_ram_benchmarks": ("benchmarks/memory/build.py", "cross_compilation"),
        "host_latency": ("scripts/latency.py", "host_benchmark"),
        "controller_reliability": ("benchmarks/latency/replay.py", "offline_replay"),
        "robustness_metrics": ("benchmarks/latency/replay.py", "software_simulation"),
        "model_memory": ("scripts/latency.py", "static_analysis"),
        "filter_characterization": ("scripts/engineering.py", "static_analysis"),
        "power_scenarios": ("scripts/engineering.py", "analytical_estimate"),
        "photo_bends": ("scripts/engineering.py", "qualitative_prototype_evidence"),
        "command_geometry": ("scripts/engineering.py", "static_analysis"),
        "illustrative_trace": ("scripts/engineering.py", "retrospective_analysis"),
        "dataset_inventory": ("scripts/inventory.py", "recorded_experimental_data"),
        "mesh_geometry": ("scripts/engineering.py", "static_analysis"),
        "r3_recheck": ("scripts/historical.py", "retrospective_analysis"),
    }
    intervals = read("confidence_intervals")
    ci = {
        (
            v.participant,
            v.task,
            v.model,
            v.variant,
            v.metric,
        ): f"conditional 95% [{v.lo:.5g}, {v.hi:.5g}]"
        for v in intervals.itertuples()
    }
    for name, (script, kind) in paths.items():
        data = read(name)
        if name == "dataset_inventory":
            data = data[data.dataset == "archivo_completo"]
        for row in data.fillna("").to_dict("records"):
            get = lambda k: row.get(k, "")
            detail = " ".join(
                str(get(k))
                for k in [
                    "variant",
                    "scenario",
                    "stage",
                    "pipeline",
                    "phase",
                    "channel",
                    "digit",
                    "chain",
                    "part",
                    "bound",
                    "name",
                ]
                if get(k)
            )
            for k, v in row.items():
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    continue
                unit = next(
                    (
                        u
                        for u in [
                            "mV",
                            "mW",
                            "mA",
                            "ms",
                            "Hz",
                            "mm",
                            "KiB",
                            "B",
                            "us",
                            "W",
                            "deg",
                            "pct",
                            "s",
                            "dB",
                            "Nm",
                            "cm3",
                            "cm2",
                        ]
                        if k.endswith("_" + u)
                    ),
                    None,
                )
                if not unit:
                    if k.startswith(("rail_J", "comparator_no_load_J", "comparator_back_to_back_J")):
                        unit = "J"
                    elif k.endswith("bytes"):
                        unit = "B"
                    elif k == "rest_per_min":
                        unit = "orders/min"
                    elif k.startswith("travel_"):
                        unit = "rad"
                    elif isinstance(v, int):
                        unit = "count"
                    else:
                        unit = "dimensionless"
                if k in ["span_s", "duration_s"]:
                    unit = "s"
                if k in ["features", "selected_numeric_entries", "repeated_ms"]:
                    unit = "count"
                if k == "sensor_cierra":
                    unit = "index"
                if k == "rail_J_per_min":
                    unit = "J/min"
                if k in ["flash_pct", "ram_pct"]:
                    unit = "%"
                if k in ["minutos_reposo"]:
                    unit = "min"
                if k.startswith("umbral_"):
                    unit = "normalized"
                if k == "reference_only_Nm":
                    ev = "manufacturer_reference"
                elif k == "inference_us":
                    ev = "host_benchmark"
                elif k == "reported_mm":
                    ev = "qualitative_prototype_evidence"
                elif name == "robustness_metrics" and get("scenario") == "control":
                    ev = "offline_replay"
                else:
                    ev = kind
                entries.append(
                    dict(
                        metric_name=k,
                        system_component=name,
                        model=get("model"),
                        task=get("task"),
                        participant=get("participant"),
                        recording=get("recording"),
                        validation_protocol=get("protocol") or detail or name,
                        value=v,
                        unit=unit,
                        uncertainty=(
                            ci.get(
                                (get("participant"), get("task"), get("model"), get("variant"), k), ""
                            )
                            if get("protocol") == "source"
                            else ""
                        ),
                        sample_size=get("n") or get("samples"),
                        evidence_type=ev,
                        source_file="results/metrics/" + name + ".csv",
                        source_script=script,
                        notes=detail,
                    )
                )
    for i, x in enumerate(entries + extra):
        x.update(metric_id=f"R4-{i+1:05}", git_commit=subprocess_commit)
    master = pd.DataFrame(entries + extra)[key]
    save("R4_MASTER_METRICS", master)
    dump("R4_MASTER_METRICS", master.to_dict("records"))
    ev = master.groupby(
        ["system_component", "source_file", "source_script", "evidence_type"], as_index=False
    ).agg(numeric_entries=("metric_id", "size"))
    ev["claim_scope"] = ev.system_component.map(
        {
            "classification_metrics": "Trial performance conditional on the specified split",
            "r3_recheck": "Legacy four-feature replication",
            "separability": "PCA and within-sample dispersion",
            "dataset_inventory": "Source row counts and timestamp integrity",
            "controller_reliability": "Event rates under controller replay",
            "controller_latency": "Conditional cue timing and chronological sensitivity",
            "flash_ram_benchmarks": "Generic ESP32 application footprint",
            "host_latency": "Local latency only",
            "independent_session_metrics": "Coded log occupancy, no external accuracy",
            "power_scenarios": "Logic envelope and separate servo comparator",
            "robustness_metrics": "Replay sensitivity within the selected recordings",
            "illustrative_trace": "Early recorded activation example",
            "mesh_geometry": "File geometry assuming mm",
            "photo_bends": "Planar pivot-based angle",
            "model_memory": "Host objects and hypothetical numeric storage",
            "command_geometry": "Command-space rank and catalog comparison",
            "filter_characterization": "Calculated response, no analog measurements",
        }
    ).fillna("See metric row notes")
    claims = [
        (
            "Historical costs",
            "docs/R4_AUDIT.md",
            "Supplied PDF Table V and REPORTE.md, different baskets",
        ),
        (
            "Geometry and material budget",
            "cad_stl/PRINTING_GUIDE.md",
            "Preparation profile and estimated mass",
        ),
        (
            "Prototype and projected posture",
            "articulo/EMG_Articulo_R4/manuscrito/figures/original/figure_manifest.csv",
            "Documentary evidence and original provenance",
        ),
        ("Source identity and publication", "docs/DATA_RELEASE.md", "Owner statement only"),
        (
            "Filter constants and thresholds",
            "control/arduino/mano_emg_control/control_emg.h",
            "Adaptive RMS controller",
        ),
        (
            "Module interconnections",
            "hardware/wiring/kicad_pin_trace.csv",
            "Pin-to-label trace for both KiCad records. Figure 3 depicts historical LED roles.",
        ),
        (
            "LED calibration and mapping",
            "firmware/esp32/hand_control/Mano_EMG_Original_LEDS.ino",
            "Historical gesture program",
        ),
        (
            "Physiological interpretation",
            "docs/REFERENCE_AUDIT_R4.md",
            "Literature and local feature descriptions",
        ),
        ("Finger-specific errors", "results/metrics/confusion_matrices.csv", "Out-of-fold row counts"),
        (
            "Mesh properties",
            "results/metrics/mesh_geometry.csv",
            "STL file properties, no manufacturing inference",
        ),
        (
            "Distance and overlap",
            "results/metrics/class_distances.csv",
            "Within-sample descriptive contrasts",
        ),
        ("Control tests", "results/metrics/controller_tests.csv", "Software-only tests"),
        (
            "Source inclusion",
            "results/metrics/source_alignment.csv",
            "Exact row checks and source hashes",
        ),
        (
            "Energy sensitivity",
            "results/metrics/energy_sensitivity.csv",
            "Explicit hypothetical scenarios",
        ),
        ("Storage trade-offs", "results/metrics/pareto.csv", "Conditional two-objective comparison"),
    ]
    extras = pd.DataFrame(
        [
            dict(system_component=c, source_file=p, claim_scope=t, evidence_type="supporting record")
            for c, p, t in claims
        ]
    )
    save("R4_EVIDENCE_REGISTER", pd.concat([ev, extras]), Path("docs"))


if __name__ == "__main__":
    subprocess_commit = "9767fdd71efd5c469ef70a24cb5b9edd7ba202a1"
    render()
