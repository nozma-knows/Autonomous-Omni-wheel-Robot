"""Check the A.2 placement study. This is not a fabrication check."""

import csv
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from check_schematic import HERE, MAC_CLI, export, require
from check_rev_a2 import ROOT, check

NAME = "AMIR-Rev-A2-Layout"
PROJECT = HERE / NAME
BOARD = PROJECT / (NAME + ".kicad_pcb")


def connections(tree):
    return sorted((net.get("name"), node.get("ref"), node.get("pin"))
                  for net in tree.findall("nets/net") for node in net.findall("node"))


def assignments(rows):
    original = export(ROOT)
    assigned = export(PROJECT / (NAME + ".kicad_sch"))
    check(assigned)
    require(connections(original) == connections(assigned), "A.2 connectivity changed")
    parts = {c.get("ref"): c for c in assigned.findall("components/comp")}
    require(len(parts) == 517 and set(rows) == set(parts) | {"H1", "H2", "H3", "H4"},
            "Review placement inventory")
    signals = {ref: name.split("/")[-1] for name, ref, pin in connections(assigned)
               if ref.startswith("TP")}
    for ref, part in parts.items():
        row = rows[ref]
        fp = part.findtext("footprint")
        require(fp and row["Footprint"] == fp, f"Check footprint for {ref}")
        if fp.startswith("AMIR_Study:"):
            path = PROJECT / "AMIR_Study.pretty" / (fp.split(":")[1] + ".kicad_mod")
            require(path.is_file(), f"Missing {path}")
        population = "Pad" if ref in signals else "DNP" if ref in {"R803", "R814"} else "Fit"
        require(row["Population"] == population and row["Probe_net"] == signals.get(ref, "")
                and row["Value"] == part.findtext("value")
                and row["MPN"] == part.findtext("fields/field[@name='MPN']", ""),
                f"Review directory entry for {ref}")


def placement(rows, tmp):
    cli = os.getenv("KICAD_CLI") or shutil.which("kicad-cli") or MAC_CLI
    pos = tmp / "positions.csv"
    subprocess.run([cli, "pcb", "export", "pos", "--format", "csv", "--units", "mm",
                    "--exclude-dnp", "-o", pos, BOARD], check=True)
    with pos.open(encoding="utf-8", newline="") as stream:
        placed = list(csv.DictReader(stream))
    fitted = {r for r in rows if rows[r]["Population"] == "Fit"}
    require(len(placed) == 397 and {p["Ref"] for p in placed} == fitted,
            "Check board population and DNP flags")
    for item in placed:
        ref = item["Ref"]
        row = rows[ref]
        # KiCad position export has +Y up. The directory measures down from (80, 55).
        require(item["Side"] == row["Side"].lower() == ("bottom" if ref == "J601" else "top")
                and abs(float(item["PosX"]) - 80 - float(row["Anchor_X_mm"])) < .00001
                and abs(-float(item["PosY"]) - 55 - float(row["Anchor_Y_mm"])) < .00001
                and float(item["Rot"]) == float(row["Angle_deg"])
                and item["Package"] == row["Footprint"].split(":")[1],
                f"Refresh placement.csv for {ref}")

    report = tmp / "drc.json"
    subprocess.run([cli, "pcb", "drc", "--schematic-parity", "--format", "json",
                    "-o", report, BOARD], check=True)
    drc = json.loads(report.read_text(encoding="utf-8"))
    require(not drc["schematic_parity"], "Board and assigned schematic differ")
    print("517 assignments, fitted positions and board parity checked.")
    for issue in drc["violations"]:
        print(issue["description"], [item["description"] for item in issue["items"]])
    print("HOLD. Unrouted study. DRC reports", len(drc["unconnected_items"]),
          "unconnected items and", len(drc["violations"]), "other violations.")
    require(all(issue["type"] == "hole_clearance" and len(issue["items"]) == 2
                and all("of J201" in item["description"] for item in issue["items"])
                for issue in drc["violations"]), "New placement violation")


if __name__ == "__main__":
    with (PROJECT / "placement.csv").open(encoding="utf-8", newline="") as source:
        directory = {row["Reference"]: row for row in csv.DictReader(source)}
    assignments(directory)
    with tempfile.TemporaryDirectory() as folder:
        placement(directory, Path(folder))
