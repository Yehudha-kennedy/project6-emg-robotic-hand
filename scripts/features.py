"""Trial-level feature matrices. All derivatives remain local."""

from shared import *
import rasgos_emg as re
from scipy import signal
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.covariance import LedoitWolf
from sklearn.metrics import silhouette_score
from scipy.spatial.distance import pdist, squareform
from itertools import combinations

subsets = {
    "full": range(10),
    "time": [0, 1, 2, 3, 4, 5, 9],
    "frequency": [6, 7, 8],
    "amplitude": [0, 1, 9],
    "hjorth": [4, 5],
    "reduced": [0, 2, 3, 6],
}


def columns(variant):
    parts = ["flex", "ext"] if variant not in ["flex", "ext"] else [variant]
    return [f"{p}_{re.RASGOS[k]}" for p in parts for k in subsets.get(variant, subsets["full"])]


def compute():
    ds = pd.concat([re.leer(p) for p in samples], ignore_index=True)
    assert len(ds) == 336 and not ds.duplicated(["sesion", "intento"]).any()
    assert ds.groupby(["sesion", "clase"]).size().eq(8).all()
    ds["participant"] = ds.sesion.map(participant)
    ds.to_pickle(TMP / "full.pkl")
    variants = {
        k: []
        for k in [
            "short500",
            "short1000",
            "mean500",
            "overlap50",
            "causal65",
            "env50",
            "env200",
            "rest8",
        ]
    }
    for p in samples:
        d = pd.read_csv(p)
        r = p.stem.split("_")[1]
        x = d[channels].to_numpy(float).T
        y = np.array([re.filtrar(i) for i in x])
        z = signal.sosfilt(sos(), x - 1650)

        def envelope(sig, L):
            return np.sqrt(np.maximum(0, signal.filtfilt(np.ones(L) / L, [1], sig**2)))

        e = {l: envelope(y, l) for l in (50, 100, 200)}
        ez = np.sqrt(np.maximum(0, signal.lfilter(np.ones(100) / 100, [1], z**2)))
        for rep, g in d.groupby("repeticion"):
            a = g[g.fase == "movimiento"].index
            q = g[g.fase == "reposo"].index
            meta = dict(sesion=r, intento=rep, clase=d.etiqueta.iloc[a[0]], participant=participant(r))
            for variant in variants:
                Y = z if variant == "causal65" else y
                E = ez if variant == "causal65" else e[{"env50": 50, "env200": 200}.get(variant, 100)]
                length = {"short500": 500, "short1000": 1000, "overlap50": 500, "mean500": 500}.get(
                    variant, 2500
                )
                starts = (
                    range(500, 3001 - length, 250 if variant == "overlap50" else 500)
                    if variant in ("mean500", "overlap50")
                    else [500]
                )
                for ids in ([a, q] if variant == "rest8" else [a]):
                    row = meta.copy()
                    if ids is q:
                        row["clase"] = "reposo"
                    for i, pref in enumerate(["flex", "ext"]):
                        base = 1 if variant == "rest8" else np.sqrt(np.mean(Y[i, q[500:]] ** 2))
                        parts = [
                            re.rasgos(Y[i, ids[k : k + length]], E[i, ids[k : k + length]], base)
                            for k in starts
                        ]
                        for j, v in enumerate(np.mean(parts, 0)):
                            if variant == "rest8" and j in [1, 9]:
                                continue
                            row[pref + "_" + re.RASGOS[j]] = v
                    variants[variant].append(row)
    for k, v in variants.items():
        pd.DataFrame(v).to_pickle(TMP / (k + ".pkl"))
    return ds


def describe(ds):
    out = []
    pairs = []
    cor = []
    activation = []
    effect = []
    for who, d in ds.groupby("participant"):
        for task, classes in tasks.items():
            a = d[d.clase.isin(classes)]
            x = StandardScaler().fit_transform(a[re.COLUMNAS])
            y = a.clase.to_numpy()
            C = np.array([x[y == k].mean(0) for k in classes])
            err = x - np.array([C[classes.index(k)] for k in y])
            W = np.mean(np.sum(err**2, 1))
            B = np.mean(np.sum(C**2, 1))
            pca = PCA().fit(x)
            pc = pca.transform(x)
            pd.DataFrame(dict(u=pc[:, 0], v=pc[:, 1], label=y)).to_pickle(TMP / f"pca_{who}_{task}.pkl")
            out.append(
                dict(
                    participant=who,
                    task=task,
                    n=len(y),
                    between=B,
                    within=W,
                    fisher=B / W,
                    silhouette=silhouette_score(x, y),
                    pc1=pca.explained_variance_ratio_[0],
                    pc2=pca.explained_variance_ratio_[1],
                )
            )
            precision = LedoitWolf().fit(err).precision_
            for i, j in combinations(range(len(C)), 2):
                delta = C[i] - C[j]
                v = delta @ precision @ delta
                w = delta @ precision
                proj = (x - (C[i] + C[j]) / 2) @ w
                pairs.append(
                    dict(
                        participant=who,
                        task=task,
                        left=classes[i],
                        right=classes[j],
                        euclidean=np.linalg.norm(delta),
                        mahalanobis=np.sqrt(v),
                        projected_overlap=(
                            (proj[y == classes[i]] < 0).mean() + (proj[y == classes[j]] >= 0).mean()
                        )
                        / 2,
                    )
                )
            if task != "seven":
                continue
            for i, k in enumerate(classes):
                part = a[a.clase == k]
                for col in re.COLUMNAS:
                    c = a.clase == k
                    pooled = np.sqrt((a.loc[c, col].var() + a.loc[~c, col].var()) / 2)
                    effect.append(
                        dict(
                            participant=who,
                            label=k,
                            feature=col,
                            one_vs_rest_sd=(a.loc[c, col].mean() - a.loc[~c, col].mean()) / pooled,
                        )
                    )
                activation.append(
                    dict(
                        participant=who,
                        label=k,
                        flex_median=np.exp(part.flex_log_rms.median()),
                        ext_median=np.exp(part.ext_log_rms.median()),
                        log_rms_r=part.flex_log_rms.corr(part.ext_log_rms),
                    )
                )
            for i, j in combinations(re.COLUMNAS, 2):
                cor.append(dict(participant=who, x=i, y=j, r=a[i].corr(a[j])))
    save("separability", out)
    save("class_distances", pairs)
    save("feature_correlations", cor)
    save("activation", activation)
    ef = save("feature_effects", effect)
    v = ef.pivot(
        index=["label", "feature"], columns="participant", values="one_vs_rest_sd"
    ).reset_index()
    save("feature_shift", v.assign(delta=v.P2 - v.P1))


if __name__ == "__main__":
    describe(compute())
