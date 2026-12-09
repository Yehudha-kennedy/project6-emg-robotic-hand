#!/usr/bin/env python3
"""Verify the released STL inventory and regenerate cad_stl/MANIFEST.csv.

Uses only the Python standard library. Run from any working directory:
    python cad_stl/tools/verify_meshes.py
"""
from __future__ import annotations

import csv
import hashlib
import struct
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MESH_ROOT = ROOT / "cad_stl" / "STL_derecha"
SOURCE_INVENTORY = MESH_ROOT / "Documentacion" / "Inventario_STL.csv"
GROUP_SUMMARY = MESH_ROOT / "Documentacion" / "Consumo_PLA_por_grupo.csv"
MANIFEST = ROOT / "cad_stl" / "MANIFEST.csv"
EXPECTED_FILES = 23
EXPECTED_BODIES = 48


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def binary_stl_triangle_count(data: bytes, path: Path) -> int:
    if len(data) < 84:
        raise ValueError(f"{path}: too short to be a binary STL")
    count = struct.unpack_from("<I", data, 80)[0]
    expected_size = 84 + count * 50
    if len(data) != expected_size:
        raise ValueError(
            f"{path}: binary STL size mismatch; got {len(data)}, "
            f"expected {expected_size} for {count} triangles"
        )
    return count


def main() -> int:
    rows: list[dict[str, str]] = []
    listed: set[str] = set()
    with SOURCE_INVENTORY.open(encoding="utf-8-sig", newline="") as handle:
        source_rows = csv.DictReader(handle, delimiter=";")
        required = {"Ruta_STL", "Grupo", "Cuerpos", "X_mm", "Y_mm", "Z_mm",
                    "Volumen_cm3", "Masa_solida_g", "PLA_estimado_g",
                    "Perimetros", "Relleno_pct", "Capa_mm", "SHA256", "Nota"}
        if not source_rows.fieldnames or not required.issubset(source_rows.fieldnames):
            raise ValueError("Source inventory is missing required columns")
        for source in source_rows:
            relative = source["Ruta_STL"].replace("\\", "/")
            if relative in listed:
                raise ValueError(f"Duplicate inventory path: {relative}")
            listed.add(relative)
            path = MESH_ROOT.joinpath(*relative.split("/"))
            data = path.read_bytes()
            digest = sha256_bytes(data)
            expected_digest = source["SHA256"].strip().lower()
            if digest != expected_digest:
                raise ValueError(
                    f"SHA-256 mismatch for {relative}: {digest} != {expected_digest}"
                )
            triangles = binary_stl_triangle_count(data, path)
            bodies = int(source["Cuerpos"])
            rows.append({
                "path": "cad_stl/STL_derecha/" + relative,
                "group": source["Grupo"],
                "geometric_bodies": str(bodies),
                "binary_stl_triangles": str(triangles),
                "file_bytes": str(len(data)),
                "inventory_extent_x_mm_assumed": source["X_mm"],
                "inventory_extent_y_mm_assumed": source["Y_mm"],
                "inventory_extent_z_mm_assumed": source["Z_mm"],
                "volume_cm3_estimate": source["Volumen_cm3"],
                "solid_mass_g_estimate": source["Masa_solida_g"],
                "pla_mass_g_estimate": source["PLA_estimado_g"],
                "perimeters_reference": source["Perimetros"],
                "infill_percent_reference": source["Relleno_pct"],
                "layer_height_mm_reference": source["Capa_mm"],
                "sha256": digest,
                "source_inventory_note": source["Nota"],
            })

    actual = {
        p.relative_to(MESH_ROOT).as_posix()
        for p in MESH_ROOT.rglob("*.stl")
    }
    if actual != listed:
        missing = sorted(listed - actual)
        unlisted = sorted(actual - listed)
        raise ValueError(f"Inventory mismatch; missing={missing}; unlisted={unlisted}")
    body_total = sum(int(row["geometric_bodies"]) for row in rows)
    if len(rows) != EXPECTED_FILES or body_total != EXPECTED_BODIES:
        raise ValueError(
            f"Unexpected inventory size: {len(rows)} files, {body_total} bodies"
        )

    fieldnames = list(rows[0])
    with MANIFEST.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    summary_rows: list[dict[str, str]] = []
    with GROUP_SUMMARY.open(encoding="utf-8-sig", newline="") as handle:
        summary_rows = list(csv.DictReader(handle, delimiter=";"))
    total_rows = [row for row in summary_rows if row.get("Grupo") == "TOTAL"]
    if len(total_rows) != 1:
        raise ValueError("Group summary must contain exactly one TOTAL row")
    aggregate = total_rows[0]
    if int(aggregate["Archivos"]) != len(rows) or int(aggregate["Cuerpos"]) != body_total:
        raise ValueError("Group summary totals do not match the mesh inventory")
    triangle_total = sum(int(row["binary_stl_triangles"]) for row in rows)
    bytes_total = sum(int(row["file_bytes"]) for row in rows)
    rounded_file_estimate = sum(float(row["pla_mass_g_estimate"]) for row in rows)
    pla_total = float(aggregate["PLA_estimado_20pct_g"])
    print(
        f"Verified {len(rows)} STL files, {body_total} geometric bodies, "
        f"{triangle_total} binary triangles, {bytes_total} bytes; "
        f"aggregate PLA estimate {pla_total:.3f} g "
        f"(per-file rounded rows sum to {rounded_file_estimate:.3f} g)."
    )
    print(f"Wrote {MANIFEST.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
