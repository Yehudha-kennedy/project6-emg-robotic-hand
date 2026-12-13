"""Trace global labels to pins in the two flat KiCad v10 source drawings. No ERC or board validation."""

from pathlib import Path
from collections import defaultdict
import csv
import sexpdata


def children(node, key):
    return [x for x in node if isinstance(x, list) and str(x[0]) == key]


def point(at):
    return tuple(round(float(n), 4) for n in at[1:3])


def trace(f):
    root = sexpdata.loads(f.read_text(encoding="utf8"))
    assert not children(root, "sheet") and not children(root, "bus")
    library = {x[1]: x for x in children(children(root, "lib_symbols")[0], "symbol")}
    graph = defaultdict(set)
    for w in children(root, "wire"):
        a, b = map(point, children(children(w, "pts")[0], "xy"))
        graph[a].add(b)
        graph[b].add(a)
    labels = {point(children(g, "at")[0]): g[1] for g in children(root, "global_label")}
    used = set()
    for node in children(root, "symbol"):
        x, y, rotation = children(node, "at")[0][1:]
        assert rotation == 0
        mirror = children(node, "mirror")
        if mirror:
            assert str(mirror[0][1]) == "y"
        name = children(node, "property")[0][2]
        key = (children(node, "lib_name") or children(node, "lib_id"))[0][1]
        for unit in children(library[key], "symbol"):
            for pin in children(unit, "pin"):
                dx, dy = point(children(pin, "at")[0])
                p = point([None, x - dx if mirror else x + dx, y - dy])
                found = set()
                queue = [p]
                while queue:
                    q = queue.pop()
                    if q in found:
                        continue
                    found.add(q)
                    queue.extend(graph[q] - found)
                for q in found & labels.keys():
                    used.add(q)
                    yield [
                        f.parent.name,
                        name,
                        children(pin, "number")[0][1],
                        children(pin, "name")[0][1],
                        *p,
                        labels[q],
                    ]
    assert used == labels.keys(), labels.keys() - used


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1] / "hardware"
    rows = sorted(row for f in (root / "kicad").glob("*/*.kicad_sch") for row in trace(f))
    assert len(rows) == 76  # three stacked ESP32 ground pins share one label in each variant
    with (root / "wiring" / "kicad_pin_trace.csv").open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["variant", "symbol", "pin_number", "pin_name", "x_mm", "y_mm", "global_label"])
        writer.writerows(rows)
