"""Local R4 acceptance checks. These tests must not be run on participant data by public CI."""

import sys, re, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from shared import M, P, L, R3, read, sha, sos, gestures, channels, ROOT
from publication import PAPER, SUP, verify
from scipy.signal import sos2zpk


def test_input_bytes():
    d = pd.read_csv("data/manifests/dataset_manifest.csv")
    for v in d.itertuples():
        path = Path(v.path)
        b = path.read_bytes()
        alternatives = [b, b.replace(b"\r\n", b"\n"), b.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")]
        assert any(hashlib.sha256(x).hexdigest() == v.sha256 for x in alternatives), v.path


def test_sources():
    d = read("source_alignment")
    assert len(d) == 6 and d.intervals.sum() == 672 and d.unique_rows.sum() == 2352000
    q = read("dataset_inventory").query("dataset=='archivo_completo'")
    assert len(q) == 14 and q.signal_sha256.is_unique
    assert q[q.recording.str.startswith("D")].samples.sum() == 1081463
    assert q[q.recording.str.startswith("R")].samples.sum() == 2437707


def test_repetition_disjointness():
    d = pd.read_csv(P / "lda_grouped_predictions.csv")
    assert not d.duplicated(["task", "recording", "repetition"]).any()
    assert d[d.task == "seven"].groupby(["recording", "label"]).size().eq(8).all()
    folds = read("fold_metrics")
    for r in folds.itertuples():
        assert r.holdout not in r.train.split()
        if r.protocol == "transfer":
            assert r.train == "R04 R05 R06" if r.participant == "P1" else r.train == "R01 R02 R03"
        else:
            assert len(r.train.split()) == 2


def test_full_historical_matrix():
    # Original manuscript, Figure 9. Reference values are confined to tests.
    expected = np.array(
        [
            [33, 12, 4, 10, 31, 10, 37, 26],
            [0, 11, 0, 0, 2, 4, 2, 7],
            [0, 0, 6, 1, 0, 1, 0, 0],
            [2, 1, 0, 3, 3, 4, 9, 6],
            [3, 2, 0, 2, 4, 1, 7, 5],
            [1, 3, 0, 3, 0, 8, 7, 5],
            [0, 2, 0, 6, 5, 2, 5, 6],
            [2, 4, 0, 3, 8, 1, 5, 1],
        ]
    )
    d = pd.read_csv(P / "historical_baseline_predictions.csv")
    labels = ["reposo"] + gestures
    cm = pd.crosstab(d.label, d.prediction).loc[labels, labels]
    np.testing.assert_array_equal(cm.values, expected)
    assert d.groupby(["recording", "repetition"]).size().eq(2).all()


def test_r3_predictions():
    old = pd.read_csv(R3 / "reproducibilidad/predictions.csv")
    new = pd.read_csv(P / "r3_recheck_predictions.csv")
    np.testing.assert_array_equal(old[new.columns].values, new.values)


def test_estimators():
    data = read("classification_metrics")
    v = data.query("protocol=='source' and variant=='full' and model=='LDA'")
    assert v.correct.tolist() == [47, 90, 72, 104, 42, 69, 71, 85]
    assert data.query("task=='seven' and protocol=='frozen_R06'").correct.item() == 30
    assert data.query("variant=='full' and protocol=='source'").model.nunique() == 10
    assert data.query("model in ['random','majority','centroid']").roc_auc_ovr.isna().all()
    assert data.query("model in ['linearSVM','RBF']").brier.isna().all()
    assert np.allclose(data.micro_f1, data.accuracy)
    assert np.allclose(data.macro_recall, data.balanced_accuracy)


def test_confusions_independently():
    key = ["participant", "model", "task", "protocol", "variant"]
    x = read("classification_metrics").set_index(key)
    for group, d in read("confusion_matrices").groupby(key):
        c = d.pivot(index="label", columns="prediction", values="count").to_numpy()
        tp = c.diagonal()
        s = x.loc[group]
        assert s.n == c.sum() and s.correct == tp.sum()
        assert np.isclose(s.macro_f1, (2 * tp / (c.sum(1) + c.sum(0))).mean())
        assert np.isclose(s.balanced_accuracy, (tp / c.sum(1)).mean())
        assert np.allclose(d.groupby("label").row_fraction.sum(), 1)


def test_unlabeled():
    d = read("independent_session_metrics")
    assert len(d) == 5 and d.n.sum() == 9841
    assert d.comparable_rows.sum() == 0 and (d.enabled_s == 0).sum() == 4
    assert np.allclose(d.disabled_s + d.enabled_s, d.duration_s)
    assert not {"accuracy", "label", "timestamp", "filename"} & set(d.columns)
    for k, g in read("telemetry_state_statistics").groupby(["recording", "field"]):
        assert np.isclose(g.fraction.sum(), 1)
    assert read("telemetry_transitions").groupby(["recording", "field"])["count"].sum().sum() == 7 * (
        d.n.sum() - len(d)
    )


def test_embedded():
    m = read("flash_ram_benchmarks")
    assert len(m) == 5 and m.lda_weights_B.eq(0).all()
    assert (m.data_B + m.bss_B == m.static_RAM_B).all()
    assert (m.binary_B < m.partition_B).all()
    assert read("firmware_builds").set_index("variant").loc[
        ["updated", "updated_compat"], "exit"
    ].tolist() == [1, 0]
    assert set(m.variant) == set(read("stack_frames").variant)


def test_filters_and_goniometry():
    assert max(abs(sos2zpk(sos())[1])) < 1
    t = read("illustrative_trace")
    assert t.n.sum() == 16002
    p = read("photo_bends")
    assert p.recomputed_deg.round().tolist() == [37, 22, 13, 3]
    assert read("mesh_geometry").primary.sum() == 23
    assert read("command_geometry").LED_rank.eq(3).all()


def test_replay():
    a = read("controller_tests")
    assert len(a) == 28 and a.result.eq("PASA").all()
    d = read("controller_latency")
    d = d[d.recording.str.startswith("R")]
    assert d[d.hit].latency_ms.median() == 1315
    assert len(d) == 72 and d.hit.sum() == 60
    assert d.after_calibration.sum() == 67 and d[d.after_calibration].hit.sum() == 57
    x = read("robustness_metrics")
    assert x.valid.eq(6).all() and x.n.eq(72).all()


def test_energy():
    d = read("energy_estimates").query("scenario=='processing240'")
    assert np.allclose(d.logic_W, 3.3 * (d.controller_mA + 0.34) / 1000)
    assert np.allclose(d.logic_W * 60, d.rail_J_per_min)
    assert d.comparator_servo_W.eq(0).all()
    s = read("energy_sensitivity")
    assert np.allclose(s.ideal_hours * s.supply_W, s.capacity_Wh)


def test_compact_storage():
    m = read("model_memory").query("model=='LDA' and task=='seven' and variant=='full'")
    assert m.export_float32_B.eq(748).all()
    assert (read("host_latency").query("stage=='predict'").n == 150).all()


def test_figures():
    a = L / "figures/original"
    q = pd.read_csv(a / "figure_manifest.csv")
    for v in q.itertuples():
        if v.figure == "BG":
            continue
        assert sha(a / v.asset) == v.sha256 == sha(Path(v.source))
    pdf = {p.stem for p in (L / "figures/generated").glob("*.pdf")}
    assert len(pdf) == 22
    for ext in ["png", "svg"]:
        assert pdf == {p.stem for p in Path("results/figures").rglob("*." + ext)}


def test_master():
    d = read("R4_MASTER_METRICS")
    j = json.loads((M / "R4_MASTER_METRICS.json").read_text(encoding="utf8"))
    assert d.metric_id.is_unique and d.metric_id.tolist() == [r["metric_id"] for r in j]
    assert np.allclose(d.value, [r["value"] for r in j])
    assert all(Path(k).is_file() for k in set(d.source_file) | set(d.source_script))
    assert all(Path(k).is_file() for k in pd.read_csv("docs/R4_EVIDENCE_REGISTER.csv").source_file)
    assert not d.git_commit.isna().any()


def test_published_values():
    md = Path("README.md").read_text(encoding="utf8")
    t = (L / "tables/lda.tex").read_text(encoding="utf8")
    d = read("classification_metrics").query("model=='LDA' and variant=='full' and protocol=='source'")
    for x in d.itertuples():
        assert f"{x.accuracy*100:.1f} | {x.balanced_accuracy*100:.1f} | {x.macro_f1*100:.1f}" in md
        assert f"{x.balanced_accuracy*100:.1f} & {x.macro_precision*100:.1f} & {x.macro_f1*100:.1f}" in t
    macros = dict(
        re.findall(r"\\newcommand\{\\res(\w+)\}\{([^}]+)\}", (L / "tables/metrics.tex").read_text())
    )
    m = read("R4_MASTER_METRICS").query("source_script=='scripts/report.py'").set_index("metric_name")
    for k, v in macros.items():
        assert np.isclose(m.loc[k, "value"], float(v))
    for p in re.findall(r"\]\(([^)]+)\)", md):
        if not p.startswith("https"):
            assert Path(p).exists(), p


def test_pdfs():
    assert verify(L / (PAPER + ".pdf")) >= 8 and verify(L / (SUP + ".pdf"), False) >= 6


def test_citations():
    refs = (L / "references.bib").read_text(encoding="utf8")
    keys = re.findall(r"@\w+\{([^,]+),", refs)
    text = "\n".join(p.read_text(encoding="utf8") for p in (L / "sections").glob("*.tex"))
    cited = {k for group in re.findall(r"\\cite\{([^}]+)\}", text) for k in group.split(",")}
    assert set(keys) == cited and len(keys) == 23
    audit = Path("docs/REFERENCE_AUDIT_R4.md").read_text(encoding="utf8")
    for doi in re.findall(r"doi = \{([^}]+)", refs):
        assert doi in audit


def test_wiring_documentation():
    from trace_kicad import trace

    a = Path("hardware/wiring")
    src = a / "fig03_electronic_architecture.jpeg"
    assert (
        sha(src)
        == "6e63c9a6e5904ee5274c9cf446a86764d20490bb49c9e07d8698219b82b8ce55"
        == sha(L / "figures/original" / src.name)
    )
    q = pd.read_csv(a / "kicad_pin_trace.csv", keep_default_na=False, dtype={"pin_number": str})
    rows = sorted(row for f in Path("hardware/kicad").glob("*/*.kicad_sch") for row in trace(f))
    assert rows == q.values.tolist()
    for variant, g in q.query("symbol=='U2'").groupby("variant"):
        pins = {x.global_label: x.pin_name for x in g.itertuples()}
        for label, pin in [("OUT_FLX", 34), ("OUT_EXT", 35)] + [
            (f"GPIO{i}", i) for i in [23, 22, 21, 19, 18]
        ]:
            assert f"GPIO{pin}" in pins[label]
        if variant == "baseline":
            assert "GPIO27" in pins["EXT_LO-"]
        else:
            assert not any("_LO" in x for x in pins)
    for p in [
        *Path("control/arduino").glob("*/*.ino"),
        *Path("firmware/esp32/hand_control").glob("*.ino"),
    ]:
        src = re.sub(r"\s+", "", p.read_text(encoding="utf8"))
        assert "{34,35}" in src and "{23,22,21,19,18}" in src
        assert (
            "PIN_BOTON=0" in src
            and "setPeriodHertz(50)" in src
            and "attach(PIN_SERVO[i],500,2400)" in src
        )
        if "LEDS" in p.name:
            assert "PIN_LEDS[5]={32,33,26,27,14}" in src
        else:
            assert "PIN_LOM[2]={33,26}" in src and "PIN_LOP[2]={32,25}" in src


def test_diagram_caption():
    f = (L / "sections/original3.tex").read_text(encoding="utf8")
    assert (
        r"\caption{Electronic architecture and documented module interconnections of the two-channel sEMG-controlled robotic hand, including the ESP32 controller, dual AD8232 analog front ends, five SG90-series servo actuators, gesture-state LED indicators, power supply connections, and GPIO assignments. The diagram represents the documented prototype configuration and includes electrical design and safety considerations.}"
        in f
    )
    assert r"\begin{figure*}" in f and "width=\\textwidth" in f
    assert "fig03_electronic_architecture.jpeg" in f and "fig03_kicad" not in f
    assert "hardware/wiring/fig03_electronic_architecture.jpeg" in Path("README.md").read_text(
        encoding="utf8"
    )
