"""Run KiCad ERC and check the exported Rev A circuit against the pin plan."""

import csv
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
SCHEMATIC = HERE / "AMIR-Rev-A" / "AMIR-Rev-A.kicad_sch"
MAC_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"


def read_rows(name):
    with (HERE.parent / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def export(schematic=SCHEMATIC):
    cli = os.getenv("KICAD_CLI") or shutil.which("kicad-cli") or MAC_CLI
    if not shutil.which(cli):
        raise SystemExit("Set KICAD_CLI to KiCad 10's kicad-cli executable.")
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "erc.rpt"
        result = subprocess.run([cli, "sch", "erc", "--exit-code-violations",
                                 "-o", report, schematic], check=False)
        if result.returncode:
            if report.exists():
                print(report.read_text(encoding="utf-8"))
            raise SystemExit(result.returncode)
        output = Path(tmp) / "circuit.xml"
        subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", output, schematic], check=True)
        return ET.parse(output)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(tree):
    require(len(tree.findall("design/sheet")) == 8, "Incomplete sheet hierarchy")
    catalog = {r["JLCPCB"]: r["MPN"] for r in read_rows("rev-a-pcba.csv")}
    parts = {}
    for comp in tree.findall("components/comp"):
        ref = comp.get("ref")
        if ref.startswith("TP"):
            continue
        fields = {f.get("name"): f.text for f in comp.findall("fields/field")}
        code = fields.get("JLCPCB")
        require(code in catalog and catalog[code] == fields.get("MPN"),
                f"{ref} supplier code / MPN mismatch")
        parts[ref] = code

    nets = {}
    for net in tree.findall("nets/net"):
        for node in net.findall("node"):
            nets[node.get("ref"), node.get("pin")] = net.get("name")

    def name(ref, pin):
        return nets[ref, str(pin)].rsplit("/", 1)[-1]

    def expect(ref, **pins):
        for key, target in pins.items():
            actual = name(ref, key[1:])
            require(actual == target, f"{ref}.{key[1:]} expected {target}, got {actual}")

    def resistor(a, b, code):
        require(any(c == code and {name(r, 1), name(r, 2)} == {a, b}
                    for r, c in parts.items()), f"Missing {code} between {a} and {b}")

    plan = read_rows("rev-a-pins.csv")
    for row in plan:
        ref = {"STM32F411RET6": "U401", "Pi 4B J8": "J601"}[row["Device"]]
        expect(ref, **{"p" + row["Pin"]: row["Signal"]})
    expect("J601", p2="PI_5V", p4="PI_5V")
    expect("U304", p5="V5", p6="PI_5V")
    for suffix, vin, rail in [("301", "SYS_IN", "V5"), ("302", "MOT_IN", "VM")]:
        buck, coil = "U" + suffix, "L" + suffix
        expect(buck, p8=vin)
        expect(coil, p2=rail)
        require(nets[buck, "6"] == nets[coil, "1"], f"{buck} SW disconnected")

    for idx, wheel in enumerate(("FL", "FR", "RL", "RR")):
        ref = f"U{501 + idx}"
        expect(ref, p1=wheel + "_nFAULT", p2=wheel + "_IS", p3="BRIDGE_nSLEEP",
               p4="VM", p8="DRVOFF", p9=wheel + "_EN", p10=wheel + "_PH", p14="GND")
        resistor(wheel + "_IS", wheel + "_IPROPI", "C25803")
        resistor(wheel + "_IPROPI", "GND", "C25803")
        for offset, phase in enumerate(("A", "B")):
            channel = 2 * idx + offset
            signal = wheel + "_" + phase
            require(name("U505", 2 + channel) == signal + "_IN" and
                    name("U505", 18 - channel) == signal, f"Encoder routing for {signal}")
    expect("U505", p1="ENC_ENABLE_N", p19="ENC_ENABLE_N", p20="3V3")

    # Trace the active-high permits backwards through the physical 74LVC08 gates.
    gates = {}
    for ref in ("U703", "U704", "U705"):
        for a, b, y in ((1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11)):
            gates[name(ref, y)] = (name(ref, a), name(ref, b))

    def inputs(signal, path=()):
        require(signal not in path, f"Interlock cycle at {signal}")
        if signal not in gates:
            return {signal}
        a, b = gates[signal]
        return inputs(a, path + (signal,)) | inputs(b, path + (signal,))

    permits = {"FL_nFAULT", "FR_nFAULT", "RL_nFAULT", "RR_nFAULT", "NRST", "WD_OK",
               "BAT_OK", "CUTOFF_OK", "DRV_PG", "LOG_PG", "USB_ABSENT", "BRIDGE_nSLEEP"}
    require(inputs("CLEAR_N") == permits, "Check all twelve drive permits")
    expect("U706", p1="ARM_REQUEST", p2="3V3", p5="DRIVE_ENABLED", p6="CLEAR_N", p7="3V3")
    expect("Q701", p1="VBUS", p2="GND", p3="USB_ABSENT")
    expect("Q702", p1="DRIVE_ENABLED", p2="GND", p3="DRVOFF")
    resistor("BR_3V3", "DRVOFF", "C25804")

    # A.0 review holds. Replace with qualification tests when these circuits change.
    expect("U601", p1="3V3", p7="3V3")
    expect("U205", p1="USB_EN", p5="VBUS", p6="CHG_IN")
    expect("U206", p3="CHG_nCE", p5="GND", p13="BAT_BUS", p14="BAT_BUS", p23="CHG_IN")
    for signal, bias in (("USB_EN", "GND"), ("CHG_nCE", "REGN")):
        resistor(signal, bias, "C25804")
        require(sum(net.rsplit("/", 1)[-1] == signal for net in nets.values()) == 3,
                f"Review new connection on {signal}")
    print(f"{len(plan)} planned pins, both buck paths, four wheels and 12 permits checked.")
    print(f"{len(parts)} candidate placements across {len(set(parts.values()))} supplier codes.")
    print("Charge and A1 holds still present. No hardware or footprint validation.")


if __name__ == "__main__":
    check(export())
