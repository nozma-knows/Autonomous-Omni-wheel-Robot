"""Read-only Rev A.0 design review. Report margins, never certify hardware."""

from collections import Counter
from itertools import product
from math import log
import re

from check_schematic import check, export, read_rows, require


def value(text):
    """KiCad engineering notation used by this project, e.g. 73k2 or 22u / 25V."""
    raw = text.split()[0]
    match = re.fullmatch(r"(\d+)([Mkmunp])(\d*)", raw)
    if not match:
        return float(raw)
    units = dict(M=1e6, k=1e3, m=1e-3, u=1e-6, n=1e-9, p=1e-12)
    whole, unit, fraction = match.groups()
    return float(whole + "." + fraction) * units[unit]


def parts_review(tree):
    codes = Counter()
    for c in tree.findall("components/comp"):
        code = c.findtext("fields/field[@name='JLCPCB']")
        if code:
            codes[code] += 1
    delta = []
    cost = 0
    for r in read_rows("rev-a-pcba.csv"):
        key = r["JLCPCB"]
        cost += codes[key] * float(r["USD_each_at_5_boards"])
        if codes[key] != int(r["Per_board"]):
            delta.append(f"{key} {r['Per_board']} -> {codes[key]}")
    print(f"Snapshot quantities vs schematic ({len(delta)} differences)")
    print(", ".join(delta))
    print(f"Constant snapshot prices, materials only: ${cost:.2f}/board")


def interlocks(net, values):
    # Derive the AND tree from physical pin pairs, independent of intermediate labels.
    gates = {}
    for ref in ("U703", "U704", "U705"):
        require(values[ref] == "SN74LVC08APWR", f"Review pin model for {ref}")
        for a, b, y in ((1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11)):
            gates[net[ref, str(y)]] = (net[ref, str(a)], net[ref, str(b)])

    def evaluate(signal, levels):
        if signal in levels:
            return levels[signal]
        a, b = gates[signal]
        return evaluate(a, levels) and evaluate(b, levels)

    groups = (("FL_nFAULT", "FR_nFAULT", "RL_nFAULT", "RR_nFAULT"),
              ("NRST", "WD_OK", "BAT_OK", "CUTOFF_OK"),
              ("DRV_PG", "LOG_PG", "USB_ABSENT", "BRIDGE_nSLEEP"))
    signals = sum(groups, ())
    for bits in product((False, True), repeat=len(signals)):
        levels = dict(zip(signals, bits))
        # Two dual four-input ANDs, three groups and one final gate with fourth input high.
        proposal = all(all(levels[s] for s in group) for group in groups)
        actual = evaluate(net["U706", "6"], levels)
        require(actual == proposal == all(bits), f"Failed at {levels}")
    print("CLEAR_N and proposed grouping agree on all 4096 static combinations")
    print("No latch timing, voltage levels, startup or fault coverage inferred")


def margins(tree):
    net = {(p.get("ref"), p.get("pin")): n.get("name").rsplit("/", 1)[-1]
           for n in tree.findall("nets/net") for p in n}
    values = {c.get("ref"): c.findtext("value") for c in tree.findall("components/comp")}
    interlocks(net, values)

    def component(ref, first, second):
        require((net[ref, "1"], net[ref, "2"]) == (first, second),
                f"{ref} changed, review equations")
        return value(values[ref])

    def bounds(top, bottom, low, high):
        # Independent 1% resistor extremes. Excludes pin currents, ripple and transients.
        return (low * (1 + top * .99 / (bottom * 1.01)),
                high * (1 + top * 1.01 / (bottom * .99)))

    fb = component("R301", "V5", "LOG_FB")
    lower = component("R302", "LOG_FB", "GND")
    vlo, vhi = bounds(fb, lower, .591, .609)
    ov = component("R310", "V5", "OV_TOP") + component("R311", "OV_TOP", "PI_OV")
    olo, ohi = bounds(ov, component("R312", "PI_OV", "GND"), 1.183, 1.223)
    print(f"V5 screen {vlo:.3f}..{vhi:.3f} V, U304 rising OVLO {olo:.3f}..{ohi:.3f} V")
    print(f"High rail minus earliest trip {(vhi-olo)*1000:+.0f} mV")
    print(f"Low rail at 3 A after 45 mOhm {vlo-3*.045:.3f} V before contacts")
    print(f"Margin to upper Pi warning threshold {(vlo-3*.045-4.63*1.05)*1000:+.0f} mV")
    upper = component("R111", "SYS_IN", "LOW_MID") + component("R112", "LOW_MID", "LOW_DIV")
    lo, hi = bounds(upper, component("R113", "LOW_DIV", "GND"), .405*.98, .405*1.02)
    print(f"U102 falling threshold {lo:.3f}..{hi:.3f} V vs 7.200 V warning")

    vm = sum(value(v) for r, v in values.items() if r.startswith("C")
             and {net[r, "1"], net[r, "2"]} == {"VM", "GND"})
    print(f"VM total nominal shunt capacitance {vm*1e6:.1f} uF, including local bypass")
    for ref in ("C308", "C316"):
        t = component(ref, "LOG_SS" if ref == "C308" else "DRV_SS", "GND") * .6 / 6e-6
        print(f"{ref} external ramp {t*1000:.2f} ms vs 1.8 ms internal typical")

    require(net["U703", "9"] == "NRST", "Revisit reset path")
    pull = component("R401", "3V3", "NRST")
    cap = component("C410", "NRST", "GND")
    # 30k models the strongest nominal-range MCU pull, neglect probe / external drivers.
    crossing = cap / (1/pull + 1/30000) * log((3.3-.8)/(3.3-2))
    print(f"NRST 0.8 to 2.0 V model {crossing*1e6:.1f} us vs 9.6 ns at 8 ns/V")

    # BQ25886 T1/T5 outer suspend thresholds. A parallel resistor can only
    # compress the NTC resistance ratio. Use check_rev_a.py's planning envelope.
    needed = (1/.33875 - 1) / (1/.7375 - 1)
    available = (.95 * 27280) / (1.05 * (5827 + 4160) / 2)
    print(f"TS-only cold/hot resistance ratio needs {needed:.2f}, "
          f"worst planning pair offers {available:.2f} before the shunt")

    for i, corner in enumerate(("FL", "FR", "RL", "RR")):
        raw, adc = corner + "_IS", corner + "_IPROPI"
        sense = component(f"R{507+11*i}", raw, "GND")
        tap = component(f"R{508+11*i}", raw, adc)
        require(component(f"R{509+11*i}", adc, "GND") == tap and sense == 3900,
                f"Update model for {corner}")
        for t in (tap, 47000):
            # Current-source model, below clamp. RAIN sees both the upper tap and sense.
            rain = 1/(1/t + 1/(t+sense))
            load = 1/(1/sense + 1/(2*t))
            nominal = 1.18*3070/load
            high = 1.30*3070/(load*.99*.95)  # same screen as check_rev_a.py
            print(f"{corner} {t/1000:g}k pair: RAIN {rain/1000:.2f} kOhm, "
                  f"trip {nominal:.3f} A, high static estimate {high:.3f} A")


if __name__ == "__main__":
    design = export()
    check(design)
    parts_review(design)
    margins(design)
