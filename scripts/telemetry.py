"""Read private logs in memory. Write aggregates only, without identifiers or wall-clock metadata."""

from shared import *
import zipfile, io


def analyze(path):
    stats = []
    states = []
    edges = []
    epochs = []
    qc = []
    by_phase = []
    private = []
    with zipfile.ZipFile(path) as z:
        files = [
            n
            for n in z.namelist()
            if n.lower().endswith(".csv")
            and not Path(n).name.startswith("._")
            and not n.startswith("__MACOSX")
        ]
        for i, name in enumerate(files, 1):
            raw = z.read(name)
            key = f"T{i:02}"
            private.append(dict(recording=key, sha256=hashlib.sha256(raw).hexdigest()))
            d = pd.read_csv(io.BytesIO(raw))
            assert not {"repeticion", "flexores_mV", "etiqueta"}.intersection(d.columns)
            t = d.t_s.to_numpy()
            dt = np.diff(t)
            assert np.all(dt >= 0)
            w = np.r_[dt, 0]
            span = w.sum()
            phase = d.fase_calibracion.fillna("outside")
            pred = d.prediccion_EMG.fillna("unreported")
            cmd = d.orden_robot
            cal = phase.ne("outside")
            ready = d.LISTO.gt(0)
            abort = d.ABORTO.gt(0)
            enabled = d.mano_robot.ge(0)

            def duration(mask):
                return w[np.array(mask)].sum()

            def events(mask):
                return int((mask & ~mask.shift(1, fill_value=False)).sum())

            active = pred.isin(["PUNO", "ABRIR", "MEDIO", "PULGAR"])
            agree = d.estado_EMG == d.mano_robot
            stats.append(
                dict(
                    recording=key,
                    n=len(d),
                    duration_s=span,
                    effective_Hz=(len(d) - 1) / span,
                    dt_median_ms=np.median(dt) * 1000,
                    dt_sd_ms=np.std(dt) * 1000,
                    dt_max_ms=dt.max() * 1000,
                    gaps_gt100ms=(dt > 0.1).sum(),
                    duplicate_t=(dt == 0).sum(),
                    duplicate_rows=d.duplicated().sum(),
                    missing_numeric=d.select_dtypes("number").isna().sum().sum(),
                    calibration_s=duration(cal),
                    calibration_blocks=events(cal),
                    ready_s=duration(ready),
                    ready_rises=int((ready & ~ready.shift(1, fill_value=ready.iloc[0])).sum()),
                    starts_ready=bool(ready.iloc[0]),
                    ends_in_cal=bool(cal.iloc[-1]),
                    abort_s=duration(abort),
                    abort_high_runs=events(abort),
                    abort_rises=int((abort & ~abort.shift(1, fill_value=abort.iloc[0])).sum()),
                    active_prediction_rows=active.sum(),
                    active_prediction_s=duration(active),
                    disabled_s=duration(~enabled),
                    enabled_s=duration(enabled),
                    enabled_rows=enabled.sum(),
                    disabled_fraction=duration(~enabled) / span,
                    active_while_disabled_s=duration(active & ~enabled),
                    comparable_rows=(active & enabled).sum(),
                    active_disagreement_s=duration(active & enabled & ~agree),
                    reject_rows=(d.estado_EMG == 5).sum(),
                    command_changes=cmd.ne(cmd.shift()).sum() - 1,
                    stable_command_fraction=(cmd.to_numpy()[1:] == cmd.to_numpy()[:-1]).mean(),
                    prediction_changes=pred.ne(pred.shift()).sum() - 1,
                    interchannel_r=d.GPIO34.corr(d.GPIO35),
                )
            )
            for field in [
                "GPIO34",
                "GPIO35",
                "umbral34",
                "umbral35",
                "QC",
                "QA",
                "QM",
                "MODO",
                "segundos",
            ]:
                x = d[field]
                qc.append(
                    dict(
                        recording=key,
                        field=field,
                        minimum=x.min(),
                        maximum=x.max(),
                        mean=x.mean(),
                        sd=x.std(),
                        first=x.iloc[0],
                        last=x.iloc[-1],
                        distinct=x.nunique(),
                        changes=x.diff().ne(0).sum() - 1,
                    )
                )
            for field, x in dict(
                phase=phase,
                prediction=pred,
                command=cmd,
                abort=abort,
                ready=ready,
                emg_code=d.estado_EMG,
                hand_code=d.mano_robot,
            ).items():
                for k in x.unique():
                    b = x == k
                    states.append(
                        dict(
                            recording=key,
                            field=field,
                            state=k,
                            rows=b.sum(),
                            duration_s=duration(b),
                            fraction=duration(b) / span,
                            runs=events(b),
                        )
                    )
                for (a, b), n in (
                    pd.DataFrame({"a": x.iloc[:-1].values, "b": x.iloc[1:].values})
                    .value_counts()
                    .items()
                ):
                    edges.append(dict(recording=key, field=field, previous=a, following=b, count=n))
                if field == "phase":
                    for n, part in d.groupby(x.ne(x.shift()).cumsum()):
                        epochs.append(
                            dict(
                                recording=key,
                                episode=n,
                                phase=x.iloc[part.index[0]],
                                seconds=w[part.index].sum(),
                                rows=len(part),
                            )
                        )
            for ph, part in d.groupby(phase):
                for field in ["GPIO34", "GPIO35", "umbral34", "umbral35"]:
                    by_phase.append(
                        dict(
                            recording=key,
                            phase=ph,
                            field=field,
                            n=len(part),
                            mean=part[field].mean(),
                            sd=part[field].std(),
                            median=part[field].median(),
                            p95=part[field].quantile(0.95),
                        )
                    )
    assert len({r["sha256"] for r in private}) == len(files)
    save("private_hashes", private, TMP)
    (TMP / "private_schema.txt").write_text(",".join(d.columns))
    save("telemetry_phase_statistics", by_phase)
    save("telemetry_state_statistics", states)
    save("telemetry_transitions", edges)
    save("telemetry_calibration", epochs)
    save("telemetry_fields", qc)
    s = save("independent_session_metrics", stats)
    print(
        s[
            [
                "recording",
                "n",
                "duration_s",
                "effective_Hz",
                "calibration_s",
                "enabled_s",
                "enabled_rows",
                "abort_s",
                "active_prediction_rows",
                "ready_rises",
                "comparable_rows",
            ]
        ].to_string(index=False)
    )
    print(s[["n", "duration_s", "enabled_s", "active_prediction_s", "disabled_s"]].sum())


if __name__ == "__main__":
    analyze(sys.argv[1])
