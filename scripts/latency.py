"""Local measurements, including Python API cost. No target latency extrapolation."""

from shared import *
from classify import models
from features import columns
import platform, time, pickle, subprocess, importlib.metadata as md
import rasgos_emg as re
from threadpoolctl import threadpool_limits
from scipy import signal
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def summarize(a):
    q = np.percentile(a, [5, 25, 50, 75, 95, 99])
    return dict(
        mean_us=np.mean(a),
        sd_us=np.std(a, ddof=1),
        median_us=q[2],
        min_us=np.min(a),
        max_us=np.max(a),
        p5_us=q[0],
        p95_us=q[4],
        p99_us=q[5] if len(a) >= 100 else None,
        iqr_us=q[3] - q[1],
    )


def measure(name, fn, meta, n=150, warm=12, batch=1):
    for _ in range(warm):
        fn()
    a = []
    c = time.process_time_ns()
    for _ in range(n):
        t = time.perf_counter_ns()
        fn()
        a.append((time.perf_counter_ns() - t) / 1000)
    cpu_us = (time.process_time_ns() - c) / 1000 / n
    return record(name, a, meta, warm, batch, cpu_us)


def record(name, a, meta, warm, batch, cpu):
    st = summarize(a)
    rows.append(dict(stage=name, **meta, n=len(a), warmup=warm, batch=batch, cpu_mean_us=cpu, **st))
    through.append(dict(stage=name, **meta, items_s=1e6 * batch / st["mean_us"]))
    return st["median_us"]


def nondominated(u):
    a = u.to_numpy()
    return [not np.any(np.all(a <= x, 1) & np.any(a < x, 1)) for x in a]


def main():
    cpu = (
        subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"],
            text=True,
        ).strip()
        if os.name == "nt"
        else platform.processor()
    )
    dump(
        "host_environment",
        dict(
            cpu=cpu,
            platform=platform.platform(),
            python=sys.version,
            threads=1,
            seed=SEED,
            revision=BASE,
            packages={
                p: md.version(p)
                for p in [
                    "numpy",
                    "pandas",
                    "scipy",
                    "scikit-learn",
                    "matplotlib",
                    "PyMuPDF",
                    "trimesh",
                    "torch",
                    "threadpoolctl",
                ]
            },
            clock="perf_counter_ns plus process_time_ns across loop",
            controller="g++ -O2, WSL2 Ubuntu 22.04, 300 blocks of 1000 ticks, 20 warmup blocks",
        ),
    )
    ds = pd.read_pickle(TMP / "full.pkl")
    trace = pd.read_csv(samples[0])[channels].to_numpy(float)[:7000].T
    process = lambda: np.array([re.filtrar(q) for q in trace])
    measure("filter_two_channels", process, {}, batch=7000)
    out = process()

    def pre():
        return np.sqrt(np.maximum(signal.filtfilt(np.ones(100) / 100, [1], out * out), 0))

    env = pre()
    measure("envelope_two_channels", pre, {}, batch=7000)
    for tag, ix in [("flex", [0]), ("ext", [1]), ("full", [0, 1])]:

        def get():
            return [
                re.rasgos(out[i, 4500:], env[i, 4500:], np.mean(out[i, 500:4000] ** 2) ** 0.5)
                for i in ix
            ]

        measure("feature_vector", get, dict(variant=tag))
    tick = read("controller_timing")
    record("cpp_tick_10_pairs", tick.wall_us_per_tick.to_numpy(), {}, 20, 1, tick.cpu_us_per_tick.mean())
    for who in ["P1", "P2"]:
        for task, labels in tasks.items():
            d = ds[(ds.participant == who) & ds.clase.isin(labels)]
            for name, model in models().items():
                for var in (
                    ["full", "flex", "ext", "time", "frequency", "amplitude", "hjorth", "reduced"]
                    if name == "LDA"
                    else ["full"]
                ):
                    X = d[columns(var)].to_numpy()
                    y = d.clase.to_numpy()
                    k = len(labels)
                    f = X.shape[1]
                    n = len(X)
                    meta = dict(model=name, participant=who, task=task, variant=var)
                    fit = lambda: make_pipeline(StandardScaler(), model).fit(X, y)
                    pipe = fit()
                    a = pipe[-1]
                    t = measure("predict", lambda: pipe.predict(X[:1]), meta)
                    if name == "LDA":
                        measure("scale", lambda: pipe[0].transform(X[:1]), meta)
                        measure("train", fit, meta, n=30, warm=3, batch=n)
                    elif task == "seven":
                        measure("train", fit, meta, n=6, warm=1, batch=n)
                    size = len(pickle.dumps(pipe, protocol=5))
                    floats = mac = comp = state = scratch = None
                    if name in ["LDA", "linearSVM", "logistic"]:
                        floats = 2 * f + a.coef_.size + a.intercept_.size
                        mac = a.coef_.size
                        comp = max(1, k - 1)
                        state = "O(KF)"
                        scratch = 4 * (f + k)
                    elif name == "KNN":
                        floats = n * f
                        mac = n * f
                        state = "O(NF) direct distances"
                    elif name == "centroid":
                        floats = k * f
                        mac = k * f
                        state = "O(KF)"
                    elif name == "RBF":
                        floats = a.support_vectors_.size + a.dual_coef_.size + a.intercept_.size
                        mac = a.support_vectors_.size
                        state = "O(SF + SK) plus exp and voting"
                    elif name == "MLP":
                        mac = sum(v.size for v in a.coefs_)
                        floats = mac + sum(v.size for v in a.intercepts_)
                        state = "O(H(F+K))"
                    elif name == "forest":
                        comp = sum(v.tree_.max_depth for v in a.estimators_)
                        state = "O(trees x depth)"
                    else:
                        state = "O(K) or constant"
                    complexity.append(
                        dict(
                            **meta,
                            features=f,
                            classes=k,
                            n_train=n,
                            dominant_product_count=mac,
                            comparison_bound=comp,
                            scaling=state,
                            standardization_subtractions=f,
                            standardization_divisions=f,
                            affine_flops=2 * mac if name in ["LDA", "linearSVM", "logistic"] else None,
                            support_vectors=len(a.support_vectors_) if name == "RBF" else None,
                            tree_nodes=(
                                sum(e.tree_.node_count for e in a.estimators_)
                                if name == "forest"
                                else None
                            )
                        )
                    )
                    mem.append(
                        dict(
                            **meta,
                            features=f,
                            pickle_bytes=size,
                            selected_numeric_entries=floats,
                            scratch_float32_B=scratch,
                            compact_float32_B=4 * floats if name == "LDA" else None,
                            export_float32_B=4 * (2 * f + k * (f + 1)) if name == "LDA" else None,
                            inference_us=t
                        )
                    )
    lat = save("host_latency", rows)
    save("latency_benchmarks", lat)
    save("throughput", through)
    mm = save("model_memory", mem)
    cm = save("computational_complexity", complexity)
    key = ["participant", "model", "task", "variant"]
    a = read("classification_metrics").query("protocol=='source'").merge(mm, on=key).merge(cm, on=key)
    a["front_f1_size"] = False
    a["front_ba_time"] = False
    a["front_f1_mac"] = False
    for _, g in a.groupby(["participant", "task"]):
        a.loc[g.index, "front_f1_size"] = nondominated(
            pd.DataFrame(dict(x=-g.macro_f1, y=g.pickle_bytes))
        )
        a.loc[g.index, "front_ba_time"] = nondominated(
            pd.DataFrame(dict(x=-g.balanced_accuracy, y=g.inference_us))
        )
        v = g[g.model == "LDA"]
        a.loc[v.index, "front_f1_mac"] = nondominated(
            pd.DataFrame(dict(x=-v.macro_f1, y=v.dominant_product_count))
        )
    save("pareto", a)


if __name__ == "__main__":
    rows = []
    through = []
    mem = []
    complexity = []
    with threadpool_limits(1):
        main()
