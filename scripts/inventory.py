from shared import *
from scipy import signal
from rasgos_emg import filtrar
from scipy.stats import entropy


def flat(x):
    return np.diff(np.r_[0, np.flatnonzero(np.diff(x) != 0) + 1, len(x)])


def quality(x):
    v = flat(x)
    return dict(
        min_mV=x.min(),
        max_mV=x.max(),
        peak_to_peak_mV=np.ptp(x),
        outside_200_3000=int(((x < 200) | (x > 3000)).sum()),
        flat_max_samples=v.max(),
        flat_runs_ge100=(v >= 100).sum(),
        nonfinite=(~np.isfinite(x)).sum(),
    )


def features(y):
    d = np.diff(y)
    dd = np.diff(d)
    f, s = signal.welch(y, 1000, nperseg=256)
    band = (f >= 20) & (f <= 150)
    a = s[band]
    m = np.std(d) / np.std(y)
    return dict(
        rms_mV=np.sqrt(np.mean(y * y)),
        mav_mV=np.mean(abs(y)),
        sd_mV=y.std(),
        variance_mV2=y.var(),
        iemg_mVs=abs(y).sum() / 1000,
        wl_mV=abs(d).sum(),
        zc=((y[:-1] * y[1:]) < 0).sum(),
        ssc=((d[1:] * d[:-1]) < 0).sum(),
        mnf_Hz=np.average(f[band], weights=a),
        mdf_Hz=f[band][np.searchsorted(a.cumsum(), a.sum() / 2)],
        psd_integral_mV2=s.sum() * f[1],
        band_mV2=a.sum() * f[1],
        entropy_bits=entropy(a, base=2),
        mobility=m,
        complexity=np.std(dd) / np.std(d) / m,
        peak_mV=max(abs(y)),
        range_mV=np.ptp(y),
    )


def main():
    index = pd.read_csv(D / "indice_todos_los_csv.csv")
    names = {p.stem: r for r, p in {**sources, **old}.items()}
    names.update(
        {raw(t).stem: k for t, k in [("142307", "pilot"), ("211708", "lowSNR"), ("213732", "short")]}
    )
    reason = {
        "pilot": "outside November 24 and December study sets",
        "short": "incomplete start",
        "lowSNR": "previously excluded for weak fist activation, stress replay retained",
        "D01": "constant 3155 mV",
        "D03": "short final rest only",
    }
    blocks = pd.read_csv("datos/bloques/indice_bloques.csv").set_index("archivo")
    links = pd.read_csv("datos/submuestras_equilibradas/manifest_ensayos.csv")
    origin = pd.read_csv("datos/submuestras_equilibradas/registros_origen.csv").set_index(
        "registro_origen"
    )
    inv = []
    dist = []
    quality_rows = []
    cuts = []
    trials = []
    seen = {}
    signals = set()
    manifest = []
    for path in sorted(Path("datos").rglob("*.csv")) + sorted(Path("modelos").rglob("*.json")):
        h = sha(path)
        manifest.append(
            dict(path=path.as_posix(), bytes=path.stat().st_size, sha256=h, duplicate_of=seen.get(h, ""))
        )
        seen.setdefault(h, path.as_posix())
        if path.suffix != ".csv" or not path.name.startswith(("emg_", "M", "participante")):
            continue
        typ = path.parts[1]
        base = path.stem
        if base.startswith("M"):
            src = base.split("_")[1]
        elif typ == "bloques":
            src = names[Path(blocks.loc[path.name, "origen"]).stem]
        else:
            src = names[base]
        meta = index[index.archivo == next(k for k, v in names.items() if v == src) + ".csv"].iloc[0]
        d = pd.read_csv(path)
        c = channels if "flexores_mV" in d else ["mV"]
        dur = (d.t_ms.iloc[-1] - d.t_ms.iloc[0]) / 1000
        dt = np.diff(d.t_ms)
        active = d[(d.etiqueta != "reposo") & (d.repeticion > 0)]
        info = dict(dataset=typ, file=base, recording=src, participant="P" + meta.participante[-1])
        key = pd.util.hash_pandas_object(d[c], index=False).to_numpy().tobytes()
        key = hashlib.sha256(key).hexdigest()
        inv.append(
            dict(
                **info,
                samples=len(d),
                channels=len(c),
                span_s=dur,
                observed_Hz=(len(d) - 1) / dur if dur else np.nan,
                nonunit_steps=(dt != 1).sum(),
                repeated_ms=(dt == 0).sum(),
                backsteps=(dt < 0).sum(),
                gap_indicators_ms=np.maximum(dt - 1, 0).sum(),
                step_sd_ms=dt.std(),
                missing_cells=d.isna().sum().sum(),
                duplicate_rows=d.duplicated().sum(),
                trials=active.repeticion.nunique(),
                repetitions=d[d.repeticion > 0].repeticion.nunique(),
                signal_sha256=key,
                same_signal_seen=key in signals
            )
        )
        signals.add(key)
        for col in c:
            quality_rows.append(dict(**info, channel=col, **quality(d[col].to_numpy(float))))
        for label, x in d[d.repeticion > 0].groupby("etiqueta"):
            dist.append(dict(**info, label=label, n=len(x), pairs=x.repeticion.nunique()))
        if typ != "archivo_completo" or src not in sources:
            continue
        used = np.zeros(len(d), bool)
        for sid, part in links[links.registro_origen == src].groupby("muestra"):
            cut = pd.read_csv(next(p for p in samples if p.stem.startswith(sid)))
            assert np.array_equal(
                cut.to_numpy(),
                pd.read_csv(
                    "datos/submuestras_equilibradas/muestras/" + sid + "_" + src + ".csv"
                ).to_numpy(),
            )
            for x in part.itertuples():
                a, b = x.fila_inicio_origen - 1, x.fila_fin_origen
                y, z = x.fila_inicio_muestra - 1, x.fila_fin_muestra
                assert not used[a:b].any() and d.iloc[a:b].reset_index(drop=True).equals(
                    cut.iloc[y:z].reset_index(drop=True)
                )
                used[a:b] = True
        assert used.sum() == 392000
        cuts.append(
            dict(
                recording=src,
                samples=used.sum(),
                unique_rows=used.sum(),
                intervals=(links.registro_origen == src).sum(),
                original_sha_match=h == origin.loc[src, "sha256"],
                lf_sha_match=hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                == origin.loc[src, "sha256"],
            )
        )
        Y = np.array([filtrar(d[col].to_numpy(float)) for col in c])
        for r, g in d[d.repeticion > 0].groupby("repeticion"):
            w = g[g.fase == "movimiento"].index[500:3000]
            b = g[g.fase == "reposo"].index[500:]
            for j, col in enumerate(c):
                y = Y[j, w]
                base_rms = np.mean(Y[j, b] ** 2) ** 0.5
                f, s = signal.welch(d[col].to_numpy(float)[w], 1000, nperseg=1000)
                trials.append(
                    dict(
                        recording=src,
                        participant=participant(src),
                        repetition=r,
                        label=d.etiqueta.iloc[w[0]],
                        channel=col,
                        rest_rms_mV=base_rms,
                        active_rest_dB=10 * np.log10(np.mean(y * y) / base_rms),
                        cross_r=np.corrcoef(Y[:, w])[0, 1],
                        raw_59_61_mV2=s[59:62].sum(),
                        raw_119_121_mV2=s[119:122].sum(),
                        **features(y)
                    )
                )
    save("dataset_manifest", manifest, Path("data/manifests"))
    save("dataset_inventory", inv)
    save("dataset_quality", quality_rows)
    save("class_distribution", dist)
    save("signal_quality_metrics", trials)
    save("source_alignment", cuts)
    save(
        "exclusion_log",
        [dict(recording=k, reason=v) for k, v in reason.items()]
        + [
            dict(recording=x, reason="empty in historical index, absent")
            for x in index[index.filas == 0].archivo
        ],
    )
    print(len(inv), cuts)


if __name__ == "__main__":
    main()
