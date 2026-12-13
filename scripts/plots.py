"""Reproducible R4 figures. All statistical panels use measured or computed arrays."""

from shared import *
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
from scipy import signal
from rasgos_emg import COLUMNAS

N, T, V, G, A = "#193d65", "#057e78", "#795ba9", "#63798a", "#b45828"
cm = LinearSegmentedColormap.from_list("sea", ["#f5f9fa", "#9bd5cf", "#147c84", "#15385d"])
mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.5,
        "axes.titlesize": 9.5,
        "axes.titleweight": "bold",
        "axes.labelcolor": N,
        "axes.titlecolor": N,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#9dabb4",
        "axes.linewidth": 0.6,
        "xtick.color": N,
        "ytick.color": N,
        "xtick.major.size": 2,
        "ytick.major.size": 2,
        "legend.frameon": False,
        "legend.fontsize": 8,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "r4",
        "text.color": N,
        "lines.linewidth": 1.4,
        "axes.prop_cycle": mpl.cycler(color=[N, T, V, A, G, "#8b4565", "#56813b"]),
    }
)
figs = L / "figures/generated"
figs.mkdir(exist_ok=True, parents=True)


def done(f, stem, kind="classification"):
    other = Path("results/figures") / kind
    other.mkdir(exist_ok=True, parents=True)
    for suffix, target in [("pdf", figs), ("svg", other), ("png", other)]:
        f.savefig(
            target / (stem + "." + suffix),
            dpi=360,
            bbox_inches="tight",
            pad_inches=0.055,
            facecolor="white",
            metadata=(
                {"CreationDate": None}
                if suffix == "pdf"
                else ({"Date": None} if suffix == "svg" else {})
            ),
        )
    plt.close(f)


def pair(size=(7.1, 2.85), **kw):
    return plt.subplots(1, 2, figsize=size, layout="constrained", **kw)


def grid(a, axis="y"):
    a.grid(axis=axis, lw=0.5, color="#dfe7ea")
    a.set_axisbelow(True)


def title(a, s):
    a.set_title(s, loc="left", pad=7)


who = ["P1", "P2"]
letters = ["Th", "In", "Mi", "Ri", "Li"]
allnames = ["Fist", "Open", "Thumb", "Index", "Middle", "Ring", "Little"]
df = read("classification_metrics")
base = df.query("protocol=='source' and model=='LDA'")


def flow():
    inv = read("dataset_inventory").query("dataset=='archivo_completo'")
    historical = inv.recording.str.startswith("D")
    t = read("independent_session_metrics")
    f, a = plt.subplots(figsize=(7.1, 2.45))
    a.axis("off")
    a.set(xlim=(0, 3), ylim=(0, 3.7))

    def node(x, y, text, c, shade=False):
        a.add_patch(
            FancyBboxPatch(
                (x + 0.045, y),
                0.91,
                0.78,
                boxstyle="round,pad=.018,rounding_size=.05",
                lw=0.85,
                ec=c,
                fc=c if shade else "white",
            )
        )
        a.text(
            x + 0.5,
            y + 0.39,
            text,
            ha="center",
            va="center",
            color="white" if shade else c,
            fontweight="bold" if shade else "regular",
            fontsize=8.4,
        )

    for i, (head, mid, foot, col) in enumerate(
        [
            (
                f"24 November\n{historical.sum()} source files",
                "1 flat trace excluded\n1 short rest discarded",
                f'{len(pd.read_csv(P/"historical_baseline_predictions.csv"))} segments\nWithin-file centroid',
                N,
            ),
            (
                "7 December\n8 source files",
                "1 incomplete, 1 low SNR\n6 sources retained",
                f'24 cuts, {read("source_alignment").intervals.sum()//2} trials\nGroup by source',
                T,
            ),
            (
                f"Separate telemetry\n{len(t)} logs",
                "No raw waveform\nNo intent labels",
                f"{t.n.sum():,} rows\nState occupancy only",
                V,
            ),
        ]
    ):
        node(i, 2.82, head, col, True)
        node(i, 1.65, mid, col)
        node(i, 0.48, foot, col)
        for y in [2.82, 1.65]:
            a.annotate(
                "", (i + 0.5, y - 0.39), (i + 0.5, y), arrowprops=dict(arrowstyle="->", lw=1, color=col)
            )
    a.text(
        1.5,
        0.02,
        "The 16 November pilot is outside both waveform cohorts. Five empty index entries contain no data.",
        ha="center",
        va="bottom",
        fontsize=7.8,
    )
    done(f, "flow", "provenance")


def heat(a, m, names, t, annot=True, scale=100):
    im = a.imshow(m, cmap=cm, vmin=0, vmax=scale)
    a.set_xticks(range(len(names)), names, rotation=40, ha="right", fontsize=8)
    a.set_yticks(range(len(names)), names, fontsize=8)
    if annot:
        for (i, j), v in np.ndenumerate(m):
            a.text(
                j,
                i,
                f"{v:.0f}" if scale == 100 else f"{v:.1f}",
                color="white" if v > scale * 0.53 else N,
                ha="center",
                va="center",
                fontsize=7.7,
            )
    title(a, t)
    return im


def matrices():
    d = read("confusion_matrices")
    for task, labels, names in [
        ("seven", gestures, allnames),
        ("fingers", gestures[2:], allnames[2:]),
        ("november", ["reposo"] + gestures, ["Rest"] + allnames),
    ]:
        if task == "november":
            f, a = plt.subplots(figsize=(3.68, 3.4), layout="constrained")
            aa = [a]
            rows = [d[d.task == task]]
        else:
            f, aa = pair((7.1, 3.0 if task == "fingers" else 3.35))
            rows = [
                d.query(
                    "task==@task & participant==@p & model=='LDA' & variant=='full' & protocol=='source'"
                )
                for p in who
            ]
        for a, r in zip(aa, rows):
            m = (
                r.pivot(index="label", columns="prediction", values="row_fraction")
                .loc[labels, labels]
                .values
            )
            heat(
                a,
                m * 100,
                names,
                (
                    "Within-file centroid (%)"
                    if task == "november"
                    else r.participant.iloc[0] + "   /   row recall (%)"
                ),
            )
            a.set(xlabel="Predicted class", ylabel="Cued class")
        done(f, "confusion_" + task)
    f, aa = pair((7.1, 3))
    for p, a in zip(who, aa):
        r = read("class_distances").query("task=='fingers' & participant==@p")
        v = pd.DataFrame(0.0, columns=gestures[2:], index=gestures[2:])
        for t in r.itertuples():
            v.loc[t.left, t.right] = v.loc[t.right, t.left] = t.mahalanobis
        heat(a, v.values, allnames[2:], p + "   /   regularized distance", True, 6)
    done(f, "distances")


def physiology():
    f, aa = pair((7.1, 3.15))
    for a, p in zip(aa, who):
        d = pd.read_pickle(TMP / f"pca_{p}_fingers.pkl")
        r = read("separability").query("task=='fingers' and participant==@p").iloc[0]
        for name, label, mark in zip(gestures[2:], allnames[2:], "o^sDP"):
            g = d[d.label == name]
            a.scatter(g.u, g.v, s=21, marker=mark, label=label, alpha=0.78, linewidth=0)
        a.set(xlabel=f"PC1 ({100*r.pc1:.1f}%)", ylabel=f"PC2 ({100*r.pc2:.1f}%)")
        title(a, p + "   /   standardized finger features")
        grid(a, "both")
    aa[0].legend(
        loc="upper center", bbox_to_anchor=(1.08, -0.21), ncols=5, handletextpad=0.12, columnspacing=1.6
    )
    done(f, "pca", "physiology")
    f, aa = pair((7.1, 3.05))
    data = pd.read_pickle(TMP / "full.pkl")
    for p, a in zip(who, aa):
        for i, col in enumerate(["flex_log_rms", "ext_log_rms"]):
            r = data[data.participant == p]
            b = a.boxplot(
                [np.exp(r[r.clase == k][col]) for k in gestures],
                positions=np.arange(7) + i * 0.35 - 0.175,
                widths=0.30,
                patch_artist=True,
                showfliers=False,
                medianprops=dict(color="white"),
                boxprops=dict(facecolor=[N, T][i], lw=0),
                whiskerprops=dict(color=G),
                capprops=dict(color=G),
            )
            b["boxes"][0].set_label(["Volar", "Dorsal"][i])
        a.set_xticks(range(7), allnames, rotation=40, ha="right")
        a.set_yscale("log")
        a.set_ylabel("Filtered RMS (mV)")
        title(a, p + "   /   trial amplitude")
        a.legend(ncol=2, loc="lower left", bbox_to_anchor=(0, 1.09))
        grid(a)
    done(f, "activation", "physiology")
    f, aa = pair((7.1, 3.25))
    for p, a in zip(who, aa):
        m = data[data.participant == p][COLUMNAS].corr()
        im = a.imshow(m, cmap="PuOr", vmin=-1, vmax=1)
        for fn in [a.set_xticks, a.set_yticks]:
            fn([0, 4, 9, 10, 14, 19], ["V1", "V5", "V10", "D1", "D5", "D10"])
        a.tick_params(axis="x", labelrotation=60, labelsize=7.5)
        a.tick_params(axis="y", labelsize=7.5)
        a.axhline(9.5, lw=0.7, color="white")
        a.axvline(9.5, lw=0.7, color="white")
        title(a, p + "   /   Pearson correlations")
    f.colorbar(im, ax=aa, shrink=0.85, label="Pearson r")
    done(f, "correlations", "physiology")


def comparisons():
    f, aa = pair((7.1, 3.1))
    for ax, col, names, sub, t in [
        (
            aa[0],
            "model",
            [
                "majority",
                "random",
                "centroid",
                "KNN",
                "forest",
                "MLP",
                "RBF",
                "linearSVM",
                "logistic",
                "LDA",
            ],
            df.query("variant=='full' and protocol=='source'"),
            "(a)  Model, all features",
        ),
        (
            aa[1],
            "variant",
            ["ext", "flex", "hjorth", "frequency", "amplitude", "reduced", "full", "time", "causal65"],
            base,
            "(b)  LDA representation",
        ),
    ]:
        for i, p in enumerate(who):
            m = sub.query("task=='seven' & participant==@p").set_index(col).loc[names]
            ax.scatter(
                100 * m.macro_f1,
                np.arange(len(names)) + i * 0.22 - 0.11,
                s=28,
                label=p,
                marker=["o", "^"][i],
            )
        ax.set_yticks(
            range(len(names)),
            [
                {
                    "flex": "Volar",
                    "ext": "Dorsal",
                    "causal65": "Causal filter",
                    "time": "Time domain",
                    "linearSVM": "Linear SVM",
                    "RBF": "RBF SVM",
                    "full": "Both, all",
                    "KNN": "5-NN",
                }.get(n, n.title() if n.islower() else n)
                for n in names
            ],
        )
        ax.set(xlabel="Seven-class macro F1 (%)", xlim=(0, 75))
        title(ax, t)
        grid(ax, "x")
    aa[0].legend(loc="lower right")
    done(f, "models")
    f, aa = pair((7.1, 2.65))
    for a, p in zip(aa, who):
        v = df.query("participant==@p & model=='LDA' & variant=='full'")
        for i, k in enumerate(["source", "transfer"]):
            m = v[v.protocol == k].set_index("task").loc[list(tasks)]
            a.bar(
                np.arange(4) + 0.17 * (2 * i - 1),
                100 * m.accuracy,
                width=0.32,
                label=["Personalized", "Transfer"][i],
            )
        a.set_xticks(range(4), ["Pair", "Four", "Fingers", "Seven"])
        a.set(ylim=(0, 105), ylabel="Balanced accuracy (%)")
        title(a, p + "   /   target code")
        grid(a)
    aa[1].legend(ncol=2, bbox_to_anchor=(1, 1.3), loc="upper right")
    done(f, "transfer")
    f, aa = pair((7.1, 2.85))
    for a, p in zip(aa, who):
        per = (
            read("per_class_metrics")
            .query(
                "participant==@p & model=='LDA' & variant=='full' & protocol=='source' & task=='seven'"
            )
            .set_index("label")
            .loc[gestures]
        )
        for i, (key, txt) in enumerate([("precision", "Precision"), ("recall", "Recall"), ("f1", "F1")]):
            a.scatter(
                100 * per[key], np.arange(7) + 0.18 * (i - 1), marker=["o", "s", "^"][i], s=22, label=txt
            )
        a.set_yticks(range(7), allnames)
        a.set(xlim=(0, 105), xlabel="Score (%)")
        grid(a, "x")
        title(a, p + "   /   held-out classes")
    aa[1].legend(ncol=3, loc="upper right", bbox_to_anchor=(1, 1.27), columnspacing=0.8)
    done(f, "per_class")


def dsp():
    r = read("filter_response")
    f, aa = pair((7.1, 2.6))
    for k, c, l in [("controller", N, "Embedded"), ("offline", T, "Offline")]:
        m = r[(r.pipeline == k) & (r.f_Hz <= 225)]
        aa[0].plot(m.f_Hz, m.gain_dB, color=c, label=l)
        aa[1].plot(m.f_Hz, m.group_delay_ms, color=c)
    for a, l, y, u in zip(
        aa, ["(a)  Magnitude", "(b)  Group delay"], ["Gain (dB)", "Delay (ms)"], [(-60, 3), (-1, 40)]
    ):
        title(a, l)
        grid(a)
        a.set(xlabel="Frequency (Hz)", ylabel=y, xlim=(0, 225), ylim=u)
    aa[0].legend(loc="lower center")
    done(f, "filters", "signal_processing")
    f, aa = pair((7.1, 2.5))
    for k in ["controller", "offline"]:
        m = read("filter_transients").query("pipeline==@k and -50<=t_ms<=150")
        for a, v in zip(aa, ["impulse", "step"]):
            a.plot(m.t_ms, m[v], label=k)
    for a, s in zip(aa, ["(a)  Unit impulse", "(b)  Unit step"]):
        title(a, s)
        a.set(xlabel="Time (ms)", ylabel="Output (relative)")
        grid(a)
    aa[0].legend()
    done(f, "transients", "signal_processing")
    d = pd.read_csv(old["D05"]).query("14504<=t_ms<=23000")
    f, aa = plt.subplots(3, 1, figsize=(7.05, 4.35), layout="constrained", sharex=True)
    for i, (name, col) in enumerate(zip(["Volar", "Dorsal"], channels)):
        x = d[col].values - 1650
        y = signal.sosfilt(sos(), x)
        e = signal.lfilter([0.01], [1, -0.99], abs(y))
        aa[i].plot(d.t_ms / 1e3, x, color=[N, T][i], lw=0.35, rasterized=True)
        aa[i].set_ylabel(name + " (mV)")
        aa[2].plot(d.t_ms / 1e3, e, lw=1.4, label=name)
    title(aa[0], "(a–b)  ADC-derived voltage relative to 1650 mV")
    title(aa[2], "(c)  Causal, rectified EMA")
    for a in aa:
        a.axvspan(18.04, 21.04, color=V, alpha=0.10)
        a.set(xlim=(15, 23))
        grid(a)
    aa[2].set(xlabel="Recording time (s)", ylabel="Envelope (mV)")
    aa[2].legend(ncol=2, loc="upper left")
    done(f, "waveform", "signal_processing")
    f, aa = pair((7.1, 2.62))
    for k, v in zip(["Volar", "Dorsal"], channels):
        freq, power = signal.welch(d[d.t_ms.between(18040, 21040)][v].to_numpy(float), 1000, nperseg=512)
        aa[0].semilogy(freq, power, label=k, lw=1.05)
    aa[0].set(xlabel="Frequency (Hz)", ylabel="PSD (mV²/Hz)", xlim=(0, 400))
    title(aa[0], "(a)  D05 fist interval")
    aa[0].legend()
    s = read("signal_quality_metrics")
    for i, v in enumerate(channels):
        m = s[s.channel == v].groupby("recording").active_rest_dB.quantile([0.25, 0.50, 0.75]).unstack()
        aa[1].errorbar(
            np.arange(6) + i * 0.16,
            m[0.50],
            yerr=[m[0.50] - m[0.25], m[0.75] - m[0.50]],
            fmt=["o", "^"][i],
            capsize=2,
        )
    aa[1].set_xticks(np.arange(6) + 0.08, m.index)
    aa[1].set_ylabel("Active / rest (dB)")
    title(aa[1], "(b)  Trial median and IQR")
    grid(aa[1])
    done(f, "spectra", "signal_processing")


def system():
    q = read("independent_session_metrics")
    a = read("telemetry_calibration")
    f, aa = pair((7.1, 2.55), gridspec_kw={"width_ratios": [1.5, 1]})
    colors = {"RELAX": G, "PUNO": N, "ABRIR": T, "MEDIO": V, "outside": "#dfe8ec"}
    for i, (r, g) in enumerate(a.groupby("recording")):
        start = 0
        for row in g.itertuples():
            aa[0].barh(i, row.seconds, left=start, height=0.65, color=colors[row.phase])
            start += row.seconds
    aa[0].legend(
        handles=[
            mpl.patches.Patch(color=c, label=l)
            for c, l in zip(colors.values(), ["Rest", "Fist", "Open", "Middle", "Outside"])
        ],
        ncol=3,
        columnspacing=0.7,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.27),
    )
    aa[1].barh(np.arange(len(q)), q.enabled_s, color=T, height=0.55)
    for ax, t in zip(aa, ["(a)  Calibration labels", "(b)  Enabled command"]):
        ax.set_yticks(np.arange(len(q)), q.recording)
        title(ax, t)
        ax.set_xlabel("Time (s)")
        ax.invert_yaxis()
        grid(ax, "x")
    done(f, "telemetry", "control")
    e = read("controller_latency")
    e = e[e.recording.str.startswith("R")]
    m = read("robustness_metrics").sort_values("hits")
    f, aa = pair((7.1, 3.65), gridspec_kw={"width_ratios": [1.15, 1]})
    for i, k in enumerate(["puno", "extension"]):
        g = e[(e.cue == k) & e.hit]
        x = g.latency_ms / 1e3
        y = g.recording.str[1:].astype(int) - 1 + 0.24 * (i - 0.5)
        aa[0].scatter(x, y, s=20, marker=["o", "^"][i], alpha=0.68, label=["Close", "Open"][i])
    aa[0].set_yticks(range(6), sorted(e.recording.unique()))
    aa[0].set(xlabel="Cue to order (s)", xlim=(0, 3.55))
    aa[0].invert_yaxis()
    aa[0].legend(ncol=2, loc="lower right", bbox_to_anchor=(1, 1.09))
    labels = {
        "control": "Reference",
        "jitter": "Jitter",
        "noise5": "Noise 5 mV",
        "noise20": "Noise 20 mV",
        "gain70": "Gain 0.7",
        "missing1": "1% held",
        "mismatch": "Unequal gain",
        "MAV": "MAV",
        "free": "Unforced",
        "win200": "200 ms",
        "win50": "50 ms",
        "clip": "Clip",
        "swap": "Swap",
        "drift": "Drift",
    }
    aa[1].barh(
        [labels[k] for k in m.scenario], m.hits, color=[N if k == "control" else T for k in m.scenario]
    )
    aa[1].set(xlabel="Successful cues (of 72)", xlim=(0, 72))
    for a, s in zip(aa, ["(a)  Successful orders only", "(b)  Replay sensitivity"]):
        title(a, s)
        grid(a, "x")
    done(f, "replay", "control")
    m = read("flash_ram_benchmarks")
    f, aa = pair((7.1, 2.3))
    for a, key, txt in zip(
        aa, ["flash_B", "static_RAM_B"], ["(a)  Application Flash", "(b)  Static RAM"]
    ):
        a.barh(["Acquisition", "D3", "LED", "Binary", "Updated*"], m[key] / 1024, color=[G, G, N, N, T])
        title(a, txt)
        grid(a, "x")
        a.set_xlabel("KiB")
        a.invert_yaxis()
    done(f, "memory", "embedded")
    p = read("pareto").query("task=='seven'")
    f, aa = pair((7.1, 2.7))
    for a, x, y, front, unit, txt in [
        (
            aa[0],
            "pickle_bytes",
            "macro_f1",
            "front_f1_size",
            "Serialized pipeline (KiB)",
            "(a)  Macro F1 (%)",
        ),
        (
            aa[1],
            "inference_us",
            "balanced_accuracy",
            "front_ba_time",
            "Median host inference (µs)",
            "(b)  Balanced accuracy (%)",
        ),
    ]:
        for i, code in enumerate(who):
            v = p[p.participant == code].sort_values(x)
            xx = v[x] / (1024 if x == "pickle_bytes" else 1)
            a.scatter(xx, 100 * v[y], marker=["o", "^"][i], label=code, alpha=0.78, s=21)
            a.plot(xx[v[front]], 100 * v[y][v[front]], color=[N, T][i], lw=1, ls="--")
        a.set(xlabel=unit, xscale="log", ylim=(0, 78))
        title(a, txt)
        grid(a)
    aa[0].legend(loc="lower right")
    done(f, "pareto", "embedded")
    f, aa = pair((7.1, 2.6))
    q = read("host_latency").query("stage=='predict' and variant=='full' and task=='seven'")
    for i, p in enumerate(who):
        m = q[q.participant == p].sort_values("model")
        aa[0].errorbar(
            m.median_us,
            np.arange(len(m)) + i * 0.22,
            xerr=[m.median_us - m.p5_us, m.p95_us - m.median_us],
            fmt=["o", "^"][i],
            ms=3,
            capsize=1.5,
            label=p,
        )
    aa[0].set_yticks(np.arange(len(m)) + 0.11, m.model, fontsize=7)
    aa[0].set(xscale="log", xlabel="Host prediction (µs)")
    grid(aa[0], "x")
    title(aa[0], "(a)  Median and P5–P95")
    m = read("model_memory").query("variant=='full' and model=='LDA' and participant=='P1'")
    aa[1].bar(np.arange(4), m.export_float32_B, color=T)
    aa[1].set_xticks(np.arange(4), ["Pair", "Four", "Fingers", "Seven"])
    aa[1].set_ylabel("Float32 storage (bytes)")
    grid(aa[1])
    title(aa[1], "(b)  Scaler and LDA scores")
    done(f, "timing", "embedded")
    f, aa = pair((7.1, 2.62))
    m = read("power_scenarios")
    m = m[m.bound == "lower"]
    pos = np.arange(4)
    sub = m.iloc[[1, 4, 5, 6]]
    aa[0].bar(pos, sub.logic_W, label="Logic, lower")
    aa[0].bar(pos, sub.comparator_servo_W, bottom=sub.logic_W, label="FS90-C example")
    aa[0].set_xticks(pos, ["Logic", "Idle ×5", "Run ×1", "Run ×5"])
    aa[0].set_ylabel("Rail sum (W)")
    aa[0].legend(loc="upper left")
    grid(aa[0])
    q = read("energy_sensitivity").query(
        "supply_V==4.8 & cpu_mA==30 & active_count==5 & efficiency==0.9 & burst_s==0.24 & capacity_Wh==5"
    )
    for v, g in q.groupby("duty"):
        aa[1].plot(g.active_A_each, g.supply_W, marker="o", ms=3, label=f"{v*100:.0f}% duty")
    aa[1].set(xlabel="Assumed current per active servo (A)", ylabel="Supply power (W)")
    grid(aa[1])
    aa[1].legend(loc="upper left")
    title(aa[0], "(a)  4.8 V comparison rail")
    title(aa[1], "(b)  Five channels, 90% efficiency")
    done(f, "energy", "energy")
    f, aa = pair((7.1, 2.5))
    xy = np.load(TMP / "pulley.npy")
    xy -= xy.min(0)
    aa[0].scatter(*xy.T, s=0.15, color=T)
    aa[0].set_aspect("equal")
    aa[0].set(xlabel="x (mm)", ylabel="y (mm)")
    title(aa[0], "(a)  Pulley mesh")
    q = read("photo_bends")
    aa[1].bar(q.chain, q.recomputed_deg, color=N, width=0.55)
    aa[1].set(xlabel="Projected chain", ylabel="Bend (degrees)")
    grid(aa[1])
    title(aa[1], "(b)  Image-plane angles")
    done(f, "mechanics", "mechanics")


if __name__ == "__main__":
    flow()
    matrices()
    physiology()
    comparisons()
    dsp()
    system()
