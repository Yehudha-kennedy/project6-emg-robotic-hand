from shared import *
from features import columns, subsets
from sklearn import metrics as sk
from sklearn.preprocessing import StandardScaler
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.dummy import DummyClassifier
from sklearn.neighbors import NearestCentroid, KNeighborsClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC, LinearSVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from itertools import product
import pickle, time
from threadpoolctl import threadpool_limits


def models():
    return {
        "majority": DummyClassifier(strategy="most_frequent"),
        "random": DummyClassifier(strategy="stratified", random_state=SEED),
        "centroid": NearestCentroid(),
        "LDA": LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto"),
        "logistic": LogisticRegression(C=1, max_iter=2000),
        "KNN": KNeighborsClassifier(5),
        "linearSVM": LinearSVC(C=1, random_state=SEED, max_iter=5000),
        "RBF": SVC(C=1, gamma="scale"),
        "forest": RandomForestClassifier(n_estimators=100, max_depth=6, n_jobs=1, random_state=SEED),
        "MLP": MLPClassifier((16,), solver="lbfgs", alpha=0.1, max_iter=5000, random_state=SEED),
    }


def counts(y, p, labels):
    a = sk.confusion_matrix(y, p, labels=labels)
    tp = a.diagonal()
    fn = a.sum(1) - tp
    fp = a.sum(0) - tp
    tn = a.sum() - tp - fn - fp

    def ratio(x, y):
        return np.divide(x, y, out=np.zeros(len(x)), where=y > 0)

    pr = ratio(tp, tp + fp)
    rc = ratio(tp, tp + fn)
    sp = ratio(tn, tn + fp)
    f = ratio(2 * tp, 2 * tp + fn + fp)
    result = dict(
        n=len(y),
        correct=tp.sum(),
        accuracy=tp.sum() / len(y),
        balanced_accuracy=rc.mean(),
        macro_precision=pr.mean(),
        macro_recall=rc.mean(),
        macro_f1=f.mean(),
        micro_f1=tp.sum() / len(y),
        weighted_f1=np.average(f, weights=a.sum(1)),
        mcc=sk.matthews_corrcoef(y, p),
        kappa=sk.cohen_kappa_score(y, p),
        error_rate=1 - tp.sum() / len(y),
    )
    each = dict(
        label=labels,
        support=tp + fn,
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        precision=pr,
        recall=rc,
        sensitivity=rc,
        specificity=sp,
        f1=f,
        fpr=1 - sp,
        fnr=1 - rc,
        tpr=rc,
        tnr=sp,
        npv=ratio(tn, tn + fn),
    )
    return result, pd.DataFrame(each), a


def scored(meta, df, labels, conf=None, proba=False):
    y = df.label.to_numpy()
    p = df.prediction.to_numpy()
    vals, per, cm = counts(y, p, labels)
    if conf is not None:
        Y = (y[:, None] == np.array(labels)).astype(int)
        per["auc"] = [sk.roc_auc_score(r, s) for r, s in zip(Y.T, conf.T)]
        per["average_precision"] = [sk.average_precision_score(r, s) for r, s in zip(Y.T, conf.T)]
        vals.update(roc_auc_ovr=per.auc.mean(), ap_macro=per.average_precision.mean())
        if proba:
            vals.update(
                log_loss=sk.log_loss(y, conf, labels=labels), brier=np.mean(((Y - conf) ** 2).sum(1))
            )
            for cut in [0, 0.5, 0.7, 0.9, 0.95]:
                take = conf.max(1) >= cut
                coverage.append(
                    dict(
                        **meta,
                        threshold=cut,
                        coverage=take.mean(),
                        rejection_rate=1 - take.mean(),
                        n=take.sum(),
                        accuracy=np.mean(y[take] == p[take]) if take.any() else np.nan,
                    )
                )
    results.append({**meta, **vals})
    classes.append(per.assign(**meta))
    for i, k in enumerate(labels):
        for j, l in enumerate(labels):
            matrices.append(
                dict(**meta, label=k, prediction=l, count=cm[i, j], row_fraction=cm[i, j] / cm[i].sum())
            )
    return vals


def start():
    hist = pd.read_csv(P / "historical_baseline_predictions.csv")
    scored(
        dict(
            model="centroid",
            participant="mixed",
            task="november",
            variant="historical",
            protocol="within_file",
        ),
        hist,
        ["reposo"] + gestures,
    )
    checks = []
    for who in ["P1", "P2"]:
        pre = json.loads(
            Path(f"modelos/modelo_lda_participante{who[1]}.json").read_text(encoding="utf8")
        )
        regen = json.loads((TMP / f"p{who[1]}.json").read_text(encoding="utf8"))
        for task, orig in zip(tasks, ["puno vs apertura", "4 gestos", "5 dedos", "7 movimientos"]):
            delta = max(
                np.max(
                    np.abs(
                        np.array(pre["modelos"][orig]["crudo"][k]) - regen["modelos"][orig]["crudo"][k]
                    )
                )
                for k in ["media", "escala", "pesos", "sesgo"]
            )
            checks.append(
                dict(
                    participant=who,
                    task=task,
                    reference_pct=pre["esperado_pct"][orig]["crudo"],
                    rerun_pct=regen["esperado_pct"][orig]["crudo"],
                    max_abs_parameter_difference=delta,
                )
            )
    return checks


def experiment(data, task, labels, variant, who, model, protocol):
    names = sorted(labels)
    d = data[data.clase.isin(labels)].reset_index(drop=True)
    cols = [v for v in columns(variant) if v in d]
    X = d[cols].to_numpy()
    y = d.clase.to_numpy()
    target = d.participant == who
    groups = sorted(d.loc[target, "sesion"].unique())
    meta = dict(participant=who, model=model, task=task, variant=variant, protocol=protocol)
    allp = []
    s = []
    fold_cm = []
    sizes = []
    for hold in groups if protocol == "source" else [who]:
        tr = (target & (d.sesion != hold)) if protocol == "source" else ~target
        te = (target & (d.sesion == hold)) if protocol == "source" else target
        assert not set(d.sesion[tr]) & set(d.sesion[te]) and np.isfinite(X).all()
        clf = make_pipeline(StandardScaler(), models()[model])
        clf.fit(X[tr], y[tr])
        assert np.allclose(clf[0].mean_, X[tr].mean(0))
        pred = clf.predict(X[te])
        sizes.append(len(pickle.dumps(clf, protocol=5)))
        row = pd.DataFrame(
            dict(recording=d.sesion[te], repetition=d.intento[te], label=y[te], prediction=pred)
        ).assign(**meta)
        vals, _, cm = counts(y[te], pred, names)
        folds.append(
            dict(
                **meta,
                holdout=hold,
                train=" ".join(sorted(d.sesion[tr].unique())),
                n_train=tr.sum(),
                **vals,
            )
        )
        fold_cm.append(cm)
        valid = model not in ["majority", "random", "centroid"]
        prob = hasattr(clf, "predict_proba") and valid
        if valid:
            a = clf.predict_proba(X[te]) if prob else clf.decision_function(X[te])
            if a.ndim == 1:
                a = np.c_[-a, a]
            assert list(clf.classes_) == names
            s.append(a)
            row["confidence"] = a.max(1) if prob else np.nan
        allp.append(row)
    frame = pd.concat(allp)
    assert not frame.duplicated(["recording", "repetition", "label"]).any()
    predictions.append(frame)
    vals = scored(meta, frame, names, np.vstack(s) if s else None, prob)
    results[-1].update(features=len(cols), median_fold_pickle_bytes=np.median(sizes))
    if len(fold_cm) > 1:
        stats = []
        for k in product(range(3), repeat=3):
            c = np.array(fold_cm)[list(k)].sum(0)
            stats.append(
                [
                    c.trace() / c.sum(),
                    np.mean(c.diagonal() / c.sum(1)),
                    np.mean(2 * c.diagonal() / (c.sum(1) + c.sum(0))),
                ]
            )
        for j, key in enumerate(["accuracy", "balanced_accuracy", "macro_f1"]):
            lo, hi = np.percentile(np.array(stats)[:, j], [2.5, 97.5])
            ci.append(
                dict(
                    **meta,
                    metric=key,
                    estimate=vals[key],
                    lo=lo,
                    hi=hi,
                    groups=3,
                    resamples=27,
                    method="source bootstrap conditional on OOF predictions",
                )
            )


def frozen():
    m = json.loads(Path("modelos/historial/modelo_lda_participante2_v2.json").read_text(encoding="utf8"))
    assert not any("R06" in s for s in m["entrenamiento"])
    from rasgos_emg import leer

    d = leer(sources["R06"])
    for t, orig in zip(tasks, ["puno vs apertura", "4 gestos", "5 dedos", "7 movimientos"]):
        a = m["modelos"][orig]["crudo"]
        cl = np.array(a["clases"])
        v = d[d.clase.isin(cl)]
        z = (v[columns("full")].to_numpy() - a["media"]) / a["escala"]
        score = z @ np.array(a["pesos"]).T + a["sesgo"]
        meta = dict(participant="P2", model="LDAv2", task=t, variant="full", protocol="frozen_R06")
        f = pd.DataFrame(
            dict(recording="R06", repetition=v.intento, label=v.clase, prediction=cl[score.argmax(1)])
        ).assign(**meta)
        predictions.append(f)
        scored(meta, f, list(cl), score)


def main():
    checks = start()
    ds = pd.read_pickle(TMP / "full.pkl")
    for who in ["P1", "P2"]:
        for task, labels in tasks.items():
            for m in models():
                for protocol in ["source", "transfer"]:
                    experiment(ds, task, labels, "full", who, m, protocol)
            for var in [
                "flex",
                "ext",
                *list(subsets)[1:],
                "short500",
                "short1000",
                "mean500",
                "overlap50",
                "causal65",
                "env50",
                "env200",
            ]:
                experiment(
                    ds if var in [*subsets, "flex", "ext"] else pd.read_pickle(TMP / (var + ".pkl")),
                    task,
                    labels,
                    var,
                    who,
                    "LDA",
                    "source",
                )
        for m in models():
            experiment(
                pd.read_pickle(TMP / "rest8.pkl"),
                "rest8",
                gestures + ["reposo"],
                "rest8",
                who,
                m,
                "source",
            )
    frozen()
    f = save("classification_metrics", results)
    save("per_class_metrics", pd.concat(classes))
    save("confusion_matrices", matrices)
    save("fold_metrics", folds)
    save("coverage_accuracy", coverage)
    save("confidence_intervals", ci)
    save("model_comparison", f[(f.variant == "full") & (f.protocol == "source")])
    save("ablation", f[(f.model == "LDA") & (f.protocol == "source")])
    p = save("out_of_fold_predictions", pd.concat(predictions), P)
    key = "model=='LDA' and protocol=='source' and variant=='full'"
    save("lda_grouped_predictions", p.query(key), P)
    c = pd.DataFrame(checks).merge(f.query(key), on=["participant", "task"])
    c["matches"] = (c.rerun_pct == c.reference_pct) & (
        np.abs(c.reference_pct - c.balanced_accuracy * 100) <= 0.050001
    )
    save("reproduction_results", pd.concat([f[f.task == "november"], c, f[f.protocol == "frozen_R06"]]))
    dump(
        "reproduction_checks",
        dict(
            historical_support=int(f.iloc[0].n),
            historical_correct=int(f.iloc[0].correct),
            lda_reproduced=int(c.matches.sum()),
            max_parameter_difference=float(c.max_abs_parameter_difference.max()),
            source_splits=len(folds),
            group_intersection=0,
            seed=SEED,
        ),
    )
    print(
        c[
            ["participant", "task", "accuracy", "macro_f1", "weighted_f1", "macro_precision", "matches"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    results = []
    classes = []
    matrices = []
    folds = []
    coverage = []
    ci = []
    predictions = []
    with threadpool_limits(1):
        main()
