from shared import *
from scipy import signal
from itertools import product
import trimesh


def filters():
    fs = 1000
    offline = np.vstack(
        [
            signal.butter(4, [20, 150], btype="bandpass", fs=fs, output="sos"),
            *[signal.tf2sos(*signal.iirnotch(v, 30, fs)) for v in [60, 120]],
        ]
    )
    resp = []
    props = []
    coeff = []
    pulse = []
    for name, sections, passes in [("controller", sos(), 1), ("offline", offline, 2)]:
        f = np.arange(0, 500.01, 0.1)
        _, h = signal.freqz_sos(sections, worN=f, fs=fs)
        ph = np.unwrap(np.angle(h)) if passes == 1 else np.zeros_like(f)
        gain = 20 * np.log10(np.maximum(np.abs(h) ** passes, 1e-16))
        gd = -np.gradient(ph, 2 * np.pi * f / fs)
        gd[(gain < -45) | (f == 0) | (f == 500)] = np.nan
        resp.append(
            pd.DataFrame(dict(pipeline=name, f_Hz=f, gain_dB=gain, phase_rad=ph, group_delay_ms=gd))
        )
        good = f[gain >= -3]
        bands = " ".join(
            f"{q[0]:.1f}-{q[-1]:.1f}" for q in np.split(good, np.flatnonzero(np.diff(good) > 0.11) + 1)
        )
        z, p, _ = signal.sos2zpk(sections)
        props.append(
            dict(
                pipeline=name,
                passes=passes,
                one_way_order=len(p),
                max_pole_radius=max(abs(p)),
                max_zero_radius=max(abs(z)),
                stable=bool(max(abs(p)) < 1),
                gain60_dB=gain[600],
                gain120_dB=gain[1200],
                delay100_ms=gd[1000],
                passband_Hz=bands,
            )
        )
        for idx, r in enumerate(sections):
            coeff.append(dict(pipeline=name, index=idx + 1, **dict(zip("b0 b1 b2 a0 a1 a2".split(), r))))
        t = np.arange(-500, 501)
        fn = signal.sosfilt if passes == 1 else signal.sosfiltfilt
        pulse.append(
            pd.DataFrame(
                dict(
                    pipeline=name,
                    t_ms=t,
                    impulse=fn(sections, (t == 0).astype(float)),
                    step=fn(sections, (t >= 0).astype(float)),
                )
            )
        )
    save("filter_characterization", props)
    save("filter_response", pd.concat(resp))
    save("filter_coefficients", coeff)
    save("filter_transients", pd.concat(pulse))
    save(
        "envelope_response",
        [
            dict(ms=i, EMA=1 - 0.99**i, RMS=min(1, np.sqrt(i / 100)), MAV=min(1, i / 100))
            for i in range(501)
        ],
    )
    d = pd.read_csv(old["D05"]).query("14504<=t_ms<=23000")
    assert np.all(np.diff(d.t_ms) == 1)
    traces = []
    for col in channels:
        raw = d[col].to_numpy(float)
        filt = signal.sosfilt(sos(), raw - 1650)
        env = signal.lfilter([0.01], [1, -0.99], abs(filt))
        for phase, a, b in [("pre", 15000, 18039), ("fist", 18040, 21040), ("post", 21041, 23000)]:
            mask = d.t_ms.between(a, b)
            traces.append(
                dict(
                    channel=col,
                    phase=phase,
                    n=mask.sum(),
                    sd_mV=raw[mask].std(),
                    mean_mV=raw[mask].mean(),
                    rms_filt_mV=np.mean(filt[mask] ** 2) ** 0.5,
                    mean_env_mV=env[mask].mean(),
                )
            )
    save("illustrative_trace", traces)


def geometry():
    meshes = []
    for path in sorted(Path("cad_stl").rglob("*.stl")):
        mesh = trimesh.load_mesh(path)
        primary = "STL_derecha" in path.parts
        if "Pulley" in path.name and primary:
            parts = mesh.split(only_watertight=False)
            part = max(parts, key=lambda body: body.area)
            xy = part.vertices[:, :2]
            np.save(TMP / "pulley.npy", xy)
        meshes.append(
            dict(
                part=path.name,
                primary=primary,
                sha256=sha(path),
                faces=len(mesh.faces),
                vertices=len(mesh.vertices),
                assumed_x_mm=mesh.extents[0],
                assumed_y_mm=mesh.extents[1],
                assumed_z_mm=mesh.extents[2],
                watertight=mesh.is_watertight,
                closed_volume_cm3=mesh.volume / 1000 if mesh.is_volume else None,
                surface_cm2=mesh.area / 100,
            )
        )
    save("mesh_geometry", meshes)
    b = pd.read_csv(R3 / "reproducibilidad/geometry.csv")
    u = b[["Bx_px", "By_px"]].values - b[["Ax_px", "Ay_px"]].values
    v = b[["Cx_px", "Cy_px"]].values - b[["Bx_px", "By_px"]].values
    b["recomputed_deg"] = np.rad2deg(
        np.arctan2(abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]), (u * v).sum(1))
    )
    assert np.allclose(b.recomputed_deg, b.projected_bend_deg, atol=0.006)
    save("photo_bends", b.drop(columns="image"))
    op = np.array([150, 30, 30, 30, 30])
    cl = 180 - op
    post = np.stack([op, cl, np.where(np.arange(5) == 2, cl, op), np.where(np.arange(5) == 0, cl, op)])
    save(
        "command_geometry",
        [
            dict(
                digit=name,
                reported_mm=length,
                LED_open_deg=op[i],
                LED_closed_deg=cl[i],
                LED_middle_deg=post[2, i],
                LED_thumb_deg=post[3, i],
                updated_open_deg=30,
                updated_closed_deg=150,
                travel_per_radius_rad=abs(np.deg2rad(cl[i] - op[i])),
                LED_rank=np.linalg.matrix_rank(post - op),
                updated_rank=1,
                reference_only_Nm=1.8 * 9.80665 / 100,
            )
            for i, (name, length) in enumerate(
                zip(["Thumb", "Index", "Middle", "Ring", "Little"], [65, 80, 78, 75, 70])
            )
        ],
    )


def energy():
    pars = [
        ("ESP32_240_lower", 30, "mA", "Espressif 4-2"),
        ("ESP32_240_upper", 68, "mA", "Espressif 4-2"),
        ("ESP32_80_lower", 20, "mA", "Espressif 4-2"),
        ("ESP32_80_upper", 31, "mA", "Espressif 4-2"),
        ("AD8232_typ", 0.17, "mA", "Analog Devices rev D per IC"),
        ("logic", 3.3, "V", "reference rail"),
        ("FS90C_idle", 5, "mA", "FEETECH 4.8 V comparator"),
        ("FS90C_no_load", 100, "mA", "FEETECH 4.8 V comparator"),
        ("FS90C_stall", 700, "mA", "FEETECH 4.8 V comparator"),
        ("FS90C_120deg", 0.24, "s", "2 x catalog 60 deg no load"),
    ]
    save("power_model_parameters", pd.DataFrame(pars, columns=["quantity", "value", "unit", "basis"]))
    rows = []
    for name, n, I in [
        ("idle80", 0, 0),
        ("acquisition240", 0, 0),
        ("processing240", 0, 0),
        ("classification240", 0, 0),
        ("comparator_stopped", 0, 0.005),
        ("comparator_one", 1, 0.1),
        ("comparator_five", 5, 0.1),
        ("comparator_stall", 5, 0.7),
    ]:
        for level, cpu in zip(["lower", "upper"], [20, 31] if name == "idle80" else [30, 68]):
            motor = 4.8 * (n * I + (5 - n) * 0.005) if I else 0
            logic = 3.3 * (cpu + 0.34) / 1000
            rows.append(
                dict(
                    scenario=name,
                    bound=level,
                    controller_mA=cpu,
                    sensors_mW=1.122,
                    logic_W=logic,
                    comparator_servo_W=motor,
                    rail_sum_W=logic + motor,
                    rail_J_per_min=(logic + motor) * 60 if "stall" not in name else None,
                    comparator_no_load_J_per_move=(logic + motor) * 0.24 if I == 0.1 else None,
                    comparator_back_to_back_J=(logic + motor) * 0.48 if I == 0.1 else None,
                )
            )
    save("power_scenarios", rows)
    save("energy_estimates", rows)
    runs = []
    for voltage, idle, active, stall in [(4.8, 0.005, 0.1, 0.7), (6, 0.006, 0.12, 0.8)]:
        for n, load, t, eta, wh, duty, cpu in product(
            [1, 5], [0, 0.5, 1], [0.24, 0.50], [0.75, 0.9, 1], [1, 5, 10], [0.05, 0.25, 1], [30, 68]
        ):
            current = active + load * (stall - active)
            servo = voltage * (5 * idle + n * duty * (current - idle))
            base = 3.3 * (cpu + 0.34) / 1000
            power = (servo + base) / eta
            runs.append(
                dict(
                    supply_V=voltage,
                    active_count=n,
                    current_fraction_to_stall=load,
                    active_A_each=current,
                    burst_s=t,
                    efficiency=eta,
                    capacity_Wh=wh,
                    duty=duty,
                    cpu_mA=cpu,
                    supply_W=power,
                    ideal_hours=wh / power,
                    burst_J=(voltage * ((5 - n) * idle + n * current) + base) * t / eta,
                )
            )
    save("energy_sensitivity", runs)
    save(
        "processing_sensitivity",
        [
            dict(assumed_ms=ms, controller_mA=i, logic_uJ=3.3 * (i + 0.34) * ms)
            for ms, i in product([0.1, 1, 10, 100], [30, 68])
        ],
    )


if __name__ == "__main__":
    filters()
    geometry()
    energy()
