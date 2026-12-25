"""Run with Python 3. Checks the review snapshot and proposed logic, without editing CAD."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def rows(file):
    with (HERE / file).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory():
    refs = rows("references.csv")
    parts = rows("sourcing.csv")
    require(len({r["Reference"] for r in refs}) == len(refs) == 517, "Reference coverage")
    require(len({r["JLCPCB"] for r in parts}) == len(parts), "Repeated catalog code")
    original = {ref: row["JLCPCB"] for row in rows("../../../rev-a2-pcba.csv")
                for ref in row["Fit_refs"].split()}
    require(original == {r["Reference"]: r["A2_code"] for r in refs if r["Population"] == "Fitted"},
            "Baseline population changed")
    require({r["Reference"] for r in refs if r["Population"] == "DNP"} == {"R803", "R814"},
            "Charge holds")
    require(sum(r["Population"] == "Pad" for r in refs) == 118, "Probe count")
    missing = {r["JLCPCB"] for r in parts if int(r["Listed_stock_2026_12_23"]) <
               5 * max(int(r["A2_qty"]), int(r["Trial_qty"]))}
    print("Snapshot shortages at five boards", sorted(missing))
    trial = Counter(original.values())
    for r in refs:
        if r["Trial_action"] == "Regroup":
            trial[r["A2_code"]] -= 1
    trial.update({"C22764": 1, "C22845": 1, "C37361": 3, "C4471174": 3, "C136838": 2,
                  "C702221": 1, "C22813": 1, "C667151": 1, "C328421": 1})
    for key, counts in (("A2", Counter(original.values())), ("Trial", trial)):
        actual = {r["JLCPCB"]: int(r[key+"_qty"]) for r in parts if int(r[key+"_qty"])}
        require(+counts == actual, key + " supplier counts")
        total = sum(int(r[key+"_qty"]) * Decimal(r[key+"_unit_USD"])
                    for r in parts if int(r[key+"_qty"]))
        print(key, sum(actual.values()), "placements,", len(actual), "codes, USD", total)
    return {r["Reference"]: dict(s.split("=", 1) for s in r["A2_pin_nets"].split()) for r in refs}


def check_kicad(pins):
    # Use the same CLI resolution and ERC as the project's A.2 checks.
    kicad = HERE.parents[1]
    sys.path.insert(0, str(kicad))
    from check_schematic import export
    tree = export(kicad / "AMIR-Rev-A2" / "AMIR-Rev-A2.kicad_sch")
    live = {part.get("ref"): {} for part in tree.findall("components/comp")}
    for net in tree.findall("nets/net"):
        if not net.get("name").startswith("unconnected-"):
            for node in net:
                live[node.get("ref")][node.get("pin")] = net.get("name").split("/")[-1]
    require(live == pins, "Rev A.2 connectivity changed since the review")
    print("KiCad ERC passed and all connected pin labels match the review")


def logic(pins):
    # Bit i stores the result for state i. Compare the extracted A.2 logic
    # directly against nine proposed 3-input gates and the intended behavior.
    inputs = ("FL_nFAULT FR_nFAULT RL_nFAULT RR_nFAULT NRST WD_OK BAT_OK CUTOFF_OK "
              "DRV_PG LOG_PG USB_ABSENT BRIDGE_nSLEEP ARM_KEY LOAD_SENSE "
              "PI_ALIVE CORE_OK SCAN_PG A1_SPIN").split()
    states = 1 << len(inputs)
    ones = (1 << states) - 1
    # For bit j the input pattern is alternating runs of 2**j zeros and ones.
    v = {n: (ones // ((1 << (1 << j)) + 1)) << (1 << j) for j, n in enumerate(inputs)}
    v["3V3"] = ones
    old = {}
    for ref in ("U703", "U704", "U705", "U904"):
        p = pins[ref]
        for a, b, y in (("1","2","3"), ("4","5","6"), ("9","10","8"), ("12","13","11")):
            old[p[y]] = (p[a], p[b])
    gates = {
        "g1": "FL_nFAULT FR_nFAULT RL_nFAULT",
        "g2": "RR_nFAULT BAT_OK CUTOFF_OK",
        "g3": "NRST WD_OK BRIDGE_nSLEEP",
        "g4": "DRV_PG LOG_PG USB_ABSENT",
        "g5": "g1 g2 g3",
        "CLEAR_N": "g4 g5 ARM_KEY",
        "LOAD_OK": "ARM_KEY LOAD_SENSE 3V3",
        "COMM_OK": "PI_ALIVE CORE_OK SCAN_PG",
        "SPIN_PWM": "NRST WD_OK A1_SPIN",
    }
    new = {name: terms.split() for name, terms in gates.items()}

    def evaluate(name, network):
        if name in v:
            return v[name]
        result = ones
        for signal in network[name]:
            result &= evaluate(signal, network)
        return result

    outputs = {"CLEAR_N": inputs[:13], "LOAD_OK": inputs[12:14],
               "COMM_OK": inputs[14:17], "SPIN_PWM": ["NRST","WD_OK","A1_SPIN"]}
    for name, terms in outputs.items():
        require(evaluate(name, old) == evaluate(name, new) == evaluate(name, {name: terms}),
                name + " differs")
    internal = set(old) - set(outputs)
    for ref, p in pins.items():
        if ref not in ("U703", "U704", "U705", "U904"):
            require(not internal.intersection(p.values()), "Other user of internal gate at "+ref)
    print(states, "ideal input states match on all four outputs")


def limits():
    # Conservative design screen. Independent resistor limits, absolute sense
    # current, 60 deg C drift, no PCB leakage, ripple, transients or ground offsets.
    for label, upper, lower in [
            ("SYS_IN",157000,10000), ("MOT_IN",100000,10000),
            ("BR_LOAD",1000,100), ("A1_CORE",110000,10000)]:
        for quad in (False, True):
            top = 160000 if label == "SYS_IN" and quad else upper
            precision = quad and label == "A1_CORE"
            error = .001 + 60*25e-6 if precision else .01 + 60*100e-6
            # TPS3808G01 worst-case threshold ±2%, hysteresis up to 3%.
            # TPS386000 worst-case 396..404 mV, hysteresis up to 10 mV.
            nominal = .400 if quad else .405
            bounds = (.396,.404) if quad else (.405*.98,.405*1.02)
            rising = .414 if quad else .405*1.02*1.03
            def trip(v, sign):
                hi = top * (1 + sign*error)
                lo = lower * (1 - sign*error)
                return v * (1 + hi/lo) + sign * 25e-9 * hi
            print(label, "quad" if quad else "A.2", "fall nominal, min, max and rise max",
                  *(f"{x:.4f}" for x in (trip(nominal,0),trip(bounds[0],-1),
                                         trip(bounds[1],1),trip(rising,1))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad", action="store_true", help="Check the live A.2 schematic with KiCad 10")
    args = parser.parse_args()
    pins = inventory()
    if args.kicad:
        check_kicad(pins)
    logic(pins)
    limits()
