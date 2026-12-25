"""Read-only Rev A.3 architecture screen. No programming or fabrication outputs."""

from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from check_rev_a3 import ROOT, inventory, regression
import check_rev_a2 as a2
from check_schematic import export, require


def span(letter, first, last):
    return {f"{letter}{n}" for n in range(first, last + 1)}


def scope(parts, pins):
    fitted = {r for r, p in parts.items() if not r.startswith("TP") and not p[3]}
    charge = {r for r in fitted if r[1] in "28"}
    detect = ({"J201", "U201", "U202", "U203", "C201", "C202", "C203"}
              | span("R", 201, 204))
    omitted = charge - detect
    remaining = fitted - omitted
    require(detect <= charge and len(charge) == 80 and len(remaining) == 302, "Recount USB")
    require({"R803", "R814", "R223", "D801", "U205", "U206", "Q801"}.isdisjoint(remaining),
            "Review pack and input isolation")
    # Confirm the entire boundary, ignoring test pads and already absent resistors.
    endpoints = defaultdict(set)
    for ref in fitted:
        for signal in pins[ref].values():
            if signal not in {"-", "GND"}:
                endpoints[signal].add(ref)
    boundary = {n: refs & remaining for n, refs in endpoints.items()
                if refs & omitted and refs & remaining}
    require(set(boundary) == {"VBUS", "USB_3V3", "CC_OUT1", "CC_OUT2", "DM", "DP",
                              "BAT_BUS", "PACK_IN", "PATH_nFAULT", "SYS_IN"},
            f"Recheck omission boundary {boundary}")
    require(boundary["PATH_nFAULT"] == {"U101"} and pins["Q701"]["1"] == "VBUS"
            and {"Q701", "J201", "U202"} <= boundary["VBUS"], "Check veto and fault path")
    for signal in sorted(boundary):
        print(f"  {signal} retained:", *sorted(boundary[signal]))
    for label, group in (("USB total", charge), ("USB detection", detect),
                         ("Bench omissions", omitted), ("Bench remainder", remaining)):
        print(label, len(group), "fitted,", sum(r.startswith("U") for r in group), "ICs")
    print("Bench omissions by reference (study only):", *sorted(omitted))
    for name, group in (
        ("Logic buck", {"U301", "L301"} | span("R", 301, 305) | span("C", 301, 308)),
        ("Scanner buck", {"U901", "L901"} | span("R", 909, 913) | span("C", 901, 908)),
        ("Drive buck", {"U302", "L302"} | span("R", 306, 311) | span("C", 309, 316)),
        ("Brake and load check excluding shared bias", {"U306", "U307", "U308", "D301",
            "Q301", "J301", "C324", "C325"} | span("R", 322, 333)),
    ):
        require(group <= fitted, f"Recount {name}")
        print(name, len(group), "positions in scope, before replacements")
    require(pins["R703"]["1"] == "BR_3V3" and pins["U305"]["5"] == "BR_3V3"
            and pins["U706"]["2"] == "LOAD_OK", "Brake dependencies")


def rails():
    # A.2 budget retained by A.3. Voltage before ripple and downstream losses.
    ripple = .015
    pi = 4.90 + 3*(.020 + .010)
    core = 4.90 + 1*.045 + .6*(.100 + .045)
    release = 4.994 + 1*.045 + .6*.045
    spin = 5.00 + 1*.045 + .4*.100
    low = max(pi, core, release, spin) + ripple
    high = min(5.25, 5.2433) - ripple
    print(f"Shared rail DC window {low:.4f}..{high:.4f} V, max symmetric error "
          f"{100*(high-low)/(high+low):.3f}%")
    for label, vmin, vmax in (("A.3 logic", 5.0101, 5.2087),
                              ("A.3 scanner", 5.1928, 5.4041),
                              ("D36V50F5", 5*.96, 5*1.04)):
        print(f"{label}: motor min {vmin-ripple-(spin-5):.4f} V, "
              f"Pi min {vmin-ripple-(pi-4.9):.4f} V, no-load max {vmax+ripple:.4f} V")
        require(vmin < low or vmax > high, "Revisit shared option")
    # Perfectly centered hypothetical supply. Margin is for all additional
    # effects combined; it is not a selected or guaranteed regulator.
    center = (low + high)/2
    print(f"At {center:.4f} V +/-1% total, unused margin {(high-center*1.01)*1000:.1f} mV")
    # Exact range of nominal resistor ratios allowing BOTH limits, ignoring
    # input leakage and transients. Empty interval rules out the whole family.
    for part, vmin, vmax, error in (
            ("TPS56837", .591, .609, 0),
            ("TPSM843620", .495, .505, .001 + 60*25e-6)):
        rmin = (low/vmin - 1)*(1+error)/(1-error)
        rmax = (high/vmax - 1)*(1-error)/(1+error)
        print(f"{part}: nominal Rtop/Rbottom must be >= {rmin:.4f} and <= {rmax:.4f}")
        require(rmin > rmax, "A shared divider now fits. Repeat dynamic review.")


def temperature():
    # Vts/Vregn = 1/(1 + Rtop/Rbottom + Rtop/Rntc).
    # Most favorable cold constraint assumes infinite Rbottom. Finite shunt
    # helps reach hot cutoff but hurts cold by the same additive ratio.
    cold = 27280*.95
    hot = ((5827+4160)/2)*1.05
    limit = (1/.7375-1)*cold
    needed = (1/.33875-1/.7375)/(1/hot-1/cold)
    print(f"TS-only trial: Rtop <= {limit:.0f} ohm cold, >= {needed:.0f} ohm span")
    require(needed > limit, "Revisit TS-only screen")


def brake():
    # Rectangular stress pulse, no energy sink, neglect wiring inductance.
    start, peak, esr, pulse = 5.898, 7.2, .020, 400e-6
    for current in (1, 4.6):
        cap = current*pulse/(peak-start-current*esr)
        print(f"{current:g} A: need {1e6*cap:.1f} uF effective to stay at or below {peak} V")
    print(f"At 110.7 uF the 400 us current ceiling is {(peak-start)/(pulse/110.7e-6+esr):.3f} A")
    print(f"1.50 ohm module: {6.625/1.5:.3f} A at clamp, {peak/1.5:.3f} A at ceiling")


if __name__ == "__main__":
    tree = export(ROOT)
    previous = export(a2.ROOT)
    a2.check(previous)
    parts, pins = regression(previous, tree)
    inventory(tree, parts, pins)
    scope(parts, pins)
    rails()
    temperature()
    brake()
    print("Review only. No footprint, transient, thermal or hardware qualification.")
