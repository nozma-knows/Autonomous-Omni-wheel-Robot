"""Check the Rev A.3 schematic against the validated A.2 circuit and power changes."""

from collections import Counter
from itertools import product
from math import ceil, log

import check_rev_a2 as a2
from check_schematic import HERE, export, read_rows, require
from review_rev_a import value

ROOT = HERE / "AMIR-Rev-A3" / "AMIR-Rev-A3.kicad_sch"
REMOVED = set("""
    U807 U808 U809 Q803 D804 R812 R813 C808 C809 C810 C811
    U208 U805 C205 C807
    U103 U309 U902 C105 C330 C909 R112 R113 R915
    R319 R611
""".split())
CHANGES = {
    "U102": ("TPS386000RGPR", "C702221"),
    "U204": ("SN74LVC14APWR", "C7663"),
    "R111": ("160k", "C22813"),
    "R318": ("1k10", "C22764"),
    "R610": ("1k65", "C22845"),
    "R914": ("110k 0.1%", "C667151"),
    "R916": ("10k 0.1%", "C328421"),
}


def extract(tree):
    require(len(tree.findall("design/sheet")) == 10, "Sheet count")
    parts, pins, labels = {}, {}, {}
    for p in tree.findall("components/comp"):
        ref = p.get("ref")
        fields = {f.get("name"): f.text for f in p.findall("fields/field")}
        require(ref not in parts, f"Duplicate {ref}")
        parts[ref] = (p.findtext("value"), fields.get("JLCPCB"), fields.get("MPN"),
                      p.find("property[@name='dnp']") is not None)
        pins[ref] = {}
    for net in tree.findall("nets/net"):
        name = net.get("name")
        label = "-" if name.startswith("unconnected-") else name.split("/")[-1]
        if label != "-":
            require(labels.setdefault(label, name) == name, f"Split net {label}")
        for node in net:
            entry = pins[node.get("ref")]
            require(node.get("pin") not in entry, "Duplicate pin")
            entry[node.get("pin")] = label
    return parts, pins


def regression(old, tree):
    original, expected = extract(old)
    parts, pins = extract(tree)
    require(set(parts) == set(original) - REMOVED, "Unexpected added or removed parts")
    for ref, data in parts.items():
        if ref in CHANGES:
            require(data[:2] == CHANGES[ref], f"Review {ref} specification")
        else:
            require(data == original[ref], f"Unexpected substitution at {ref}")
    # Each list follows physical pin order, including unconnected pins and EP.
    for ref, signals in {
        "U102": "3V3 - - - - GND SCAN_DIV LOAD_DIV CUT_DIV LOW_DIV GND GND - "
                "3V3 BAT_OK CUTOFF_OK LOAD_SENSE CORE_OK - GND GND",
        "U204": "CC_OUT1 CC1_LOW CC_OUT2 CC2_LOW CHG_nPG INPUT_OK GND - GND - GND - GND USB_3V3",
        "R111": "SYS_IN LOW_DIV", "R914": "A1_CORE SCAN_DIV",
        "R318": "PI_ILM GND", "R610": "L_ILM GND", "TP805": "REGN_OK",
    }.items():
        expected[ref] = {str(i): n for i, n in enumerate(signals.split(), 1)}
    for ref in pins:
        require(pins[ref] == expected[ref], f"Review pin change at {ref}: {pins[ref]}")
    print(f"A.3 pin comparison passed for {sum(map(len, pins.values()))} pins")
    return parts, pins


def inventory(tree, parts, pins):
    rows = read_rows("rev-a3-pcba.csv")
    seen, codes, shortages = set(), set(), []
    for row in rows:
        code = row["JLCPCB"]
        require(code not in codes, f"Repeated {code}")
        codes.add(code)
        n = len(row["Fit_refs"].split())
        require(n == int(row["Per_board"]) and n*5 == int(row["Qty_5"]), code)
        if n*5 > int(row["Listed_stock_2026_12_23"]):
            shortages.append(code)
        values = set()
        for column, dnp in (("Fit_refs", False), ("DNP_refs", True)):
            for ref in row[column].split():
                require(ref not in seen and parts[ref][1:] == (code, row["MPN"], dnp), ref)
                seen.add(ref)
                values.add(parts[ref][0])
        require(" | ".join(sorted(values)) == row["Value"], code)
    require(seen == {r for r in parts if not r.startswith("TP")}, "Assembly list mismatch")
    require({r for r in parts if parts[r][3]} == {"R803", "R814"}, "Charge holds")
    pads = {p.get("ref"): (p.find("property[@name='Sheetfile']").get("value"),
                            pins[p.get("ref")]["1"])
            for p in tree.findall("components/comp") if p.get("ref").startswith("TP")}
    directory = read_rows("rev-a3-probes.csv")
    require(len(pads) == len(directory) == 118 and pads == {
        r["Pad"]: (r["Sheet"].lower()+".kicad_sch", r["Net"]) for r in directory
    }, "Probe map mismatch")
    groups = Counter(r[1] for r in seen if r.startswith("U"))
    print(f"A.3: {len(seen)-2} fitted, {sum(groups.values())} ICs, "
          f"{sum(groups[n] for n in '1238')} on sheets 01/02/03/08, {len(pads)} probes")
    print("Five-board snapshot shortages:", sorted(shortages))


def battery(parts, pins):
    """Check the Rev A.3 harness and nominal profile independently of A.2."""
    for ref, mpn, signals in (
            ("J101", "XT30PW-M30.G.Y", "PACK_IN GND"),
            ("J202", "B2B-PH-K-S(LF)(SN)", "TS GND"),
            ("J801", "WJ500V-5.08-2P", "USB_3V3 KEY_RETURN")):
        require(parts[ref][2] == mpn and pins[ref] == dict(zip("12", signals.split())),
                f"Review battery harness at {ref}")
    require(parts["U206"][2] == "BQ25886RGER", "Review charger profile")
    for pin, signal in {
        "1": "DM", "24": "DP", "3": "CHG_nCE", "5": "GND", "6": "GND",
        "7": "TS", "8": "ILIM", "10": "ISET", "13": "CHG_BAT", "14": "CHG_BAT",
    }.items():
        require(pins["U206"][pin] == signal, f"Review charger pin {pin}")
    for ref, signal, ohms in (("R210", "ILIM", 499), ("R211", "ISET", 3900)):
        require(pins[ref] == {"1": signal, "2": "GND"} and value(parts[ref][0]) == ohms,
                f"Review {ref} charge setting")
    # Account for both probes and BAT capacitors. No load may bypass the shunt.
    terminals = {(ref, pin) for ref, nodes in pins.items()
                 for pin, net in nodes.items() if net == "CHG_BAT"}
    require(terminals == {("U206", "13"), ("U206", "14"), ("C218", "1"), ("C219", "1"),
                          ("R223", "1"), ("TP209", "1"), ("TP921", "1")}
            and pins["R223"]["2"] == pins["TP922"]["1"] == "BAT_BUS"
            and value(parts["R223"][0]) == .010, "Review charge current measurement")
    # BQ25886 electrical characteristics. These ratios are nominal only.
    cc = value(parts["R211"][0]) / 3810
    ilim = 1110 / value(parts["R210"][0])
    print(f"A.3 VSET 8.20 V, CC {cc:.3f} A, precharge/termination {cc/10*1000:.0f} mA, "
          f"ILIM {ilim:.2f} A nominal. Physical polarity and pack compatibility unverified.")


def motion_review(parts, pins):
    """Check reset defaults and the interfaces used in the motion traces."""
    def check(ref, signals, spec=None):
        expected = {str(i): s for i, s in enumerate(signals.split(), 1)}
        require(pins[ref] == expected and not parts[ref][3], f"Review {ref} connections")
        if spec is not None:
            require(parts[ref][0] == spec, f"Review {ref} value")

    for net, numbers in (("3V3", (1, 13, 19, 32, 48, 64)), ("GND", (12, 18, 31, 47, 63)),
                         ("VCAP1", (30,)), ("BOOT0", (60,)), ("NRST", (7,))):
        require(all(pins["U401"][str(n)] == net for n in numbers), f"Review MCU {net}")
    check("U402", "NRST GND 3V3 - 3V3 3V3", "TPS3808G33DBVR")
    check("C408", "VCAP1 GND", "4u7")
    check("C410", "NRST GND", "100n")
    for n, pair in enumerate(("3V3 NRST", "BOOT0 GND", "ARM_REQUEST GND",
                              "BRIDGE_nSLEEP GND", "ENC_ENABLE_N 3V3",
                              "A1_SPIN GND", "WDI GND"), 401):
        check(f"R{n}", pair, "10k")
    for i, w in enumerate(("FL", "FR", "RL", "RR")):
        check(f"J{501+2*i}", f"{w}_M1 {w}_M2")
        check(f"J{502+2*i}", f"V5 GND {w}_A_RAW {w}_B_RAW")
        for j, (signal, spec) in enumerate((("DIAG", "100k"), ("SR", "22k"),
                                             ("TRIP", "8k2"), ("EN", "10k"), ("PH", "10k"))):
            check(f"R{501+11*i+j}", f"{w}_{signal} GND", spec)
        check(f"R{506+11*i}", f"{w}_nFAULT 3V3", "10k")
        for j, phase in enumerate("AB"):
            check(f"R{510+11*i+j}", f"{w}_{phase}_RAW {w}_{phase}_IN", "100")

    # STM32F411 DS10314 Table 65 and Eq. 1, ideal IPROPI current source.
    # All four networks are checked by the inherited A.2 interface test.
    r, top, bottom = (value(parts[f"R{n}"][0]) for n in (507, 508, 509))
    sense = 1 / (1/r + 1/(top + bottom))
    source = 1 / (1/bottom + 1/(top + r))
    cycles = ceil(.5 + 30e6 * (source + 6000) * 7e-12 * 14 * log(2))
    print(f"A.3 wheel: {1.18*3070/sense:.3f} A nominal, ADC source {source/1000:.2f} kOhm, "
          f"12-bit acquisition screen >= {cycles} cycles at 30 MHz.")
    check("U701", "WD_OK GND GND WDI 3V3", "STWD100NXWY3F")
    check("R701", "3V3 WD_OK", "10k")
    check("Q702", "DRIVE_ENABLED GND DRVOFF")
    check("R704", "DRIVE_ENABLED GND", "47k")
    check("U706", "ARM_REQUEST LOAD_OK DRIVE_N GND DRIVE_ENABLED CLEAR_N 3V3 3V3")
    check("U903", "- LINK_OFF GND PI_ALIVE 3V3")
    check("Q901", "COMM_OK GND A1_OFF")
    check("U905", "A1_OFF SPIN_PWM - GND GND SPIN_OUT 3V3 3V3")
    check("R918", "3V3 A1_OFF", "10k")
    check("R919", "SPIN_OUT A1_CTRL", "150")
    check("R920", "A1_CTRL GND", "10k")


def motion_traces(high, drive):
    """Ideal U706 edge sampling and U904/U905 scanner control. No timing model."""
    for veto in drive:
        state = dict.fromkeys(drive, True)
        armed = previous = False
        # Apply each veto, try arming during it, then release with clock high.
        # A low LOAD_SENSE blocks a fresh arm but is not an asynchronous clear.
        for healthy, request, load, expected in (
                (1,1,1,1), (0,0,1,0), (0,1,1,0), (1,1,1,0),
                (1,0,0,0), (1,1,0,0), (1,0,1,0), (1,1,1,1), (1,0,0,1)):
            state[veto] = healthy
            state["LOAD_SENSE"] = load
            if not high("CLEAR_N", state):
                armed = False
            elif request and not previous:
                armed = high("LOAD_OK", state)
            previous = request
            require(armed == expected, f"Review {veto} release and rearm")

    def scanner(state):
        # Q901 pulls U905's active-low enable low. R920 biases disabled output low.
        return high("COMM_OK", state) and high("SPIN_PWM", state)

    controls = "PI_ALIVE CORE_OK SCAN_PG NRST WD_OK A1_SPIN".split()
    for bits in product((False, True), repeat=len(controls)):
        require(scanner(dict(zip(controls, bits))) == all(bits), "Scanner gate")
    # STWD100xX Fig. 8: WDO releases again even with WDI stuck. Test a
    # stalled MCU with a live PWM timer. Report the hazard separately from ERC.
    state = dict.fromkeys(controls, True)
    trace = [scanner(dict(state, WD_OK=ok)) for ok in (True, False, True)]
    print(f"A.3: {len(drive)} veto/rearm traces and 64 scanner states checked.")
    if trace == [True, False, True]:
        print("HOLD: frozen WDI with continuing PWM can reassert A1_CTRL after watchdog release.")
    state = dict.fromkeys(drive, True)
    if high("CLEAR_N", dict(state, PI_ALIVE=False)):
        print("HOLD: Pi loss alone does not clear an armed drive. Verify MCU command timeout.")


def permissions(pins):
    # Extract the Schmitt gates from the actual pins. Ideal static levels only.
    gates = {}
    for ref in ("U703", "U704", "U705", "U803", "U806", "U904"):
        p = pins[ref]
        for a, b, y in (("1","2","3"), ("4","5","6"), ("9","10","8"), ("12","13","11")):
            gates[p[y]] = p[a], p[b]

    def high(net, state):
        if net in state:
            return state[net]
        a, b = gates[net]
        return high(a, state) and high(b, state)

    drive = ("FL_nFAULT FR_nFAULT RL_nFAULT RR_nFAULT NRST WD_OK BAT_OK CUTOFF_OK "
             "DRV_PG LOG_PG USB_ABSENT BRIDGE_nSLEEP ARM_KEY").split()
    for bits in product((False, True), repeat=len(drive)):
        require(high("CLEAR_N", dict(zip(drive, bits))) == all(bits), "Drive veto")
    motion_traces(high, drive)

    p = pins["U204"]
    # Check the actual fitted paths before treating the two omissions as vetoes.
    for net, link, source, pull, receiver in (
            ("KEY_OK", "R803", "KEY_RETURN", "R804", ("U803", "4")),
            ("CHG_GATE", "R814", "CHG_ALLOWED", "R811", ("Q802", "1"))):
        terminals = {(r, k) for r, nodes in pins.items() if not r.startswith("TP")
                     for k, signal in nodes.items() if signal == net}
        require(terminals == {(link, "2"), (pull, "1"), receiver} and
                pins[link]["1"] == source and pins[pull]["2"] == "GND",
                f"Review {net} isolation")
    for bits in product((False, True), repeat=15):
        (cc1, cc2, stable, r803, seated, aux, master, pack, path, bias,
         regn, pg, temp, npg, r814) = bits
        state = dict(CC_OUT1=cc1, CC_OUT2=cc2, CHG_nPG=npg, KEY_OK=r803 and seated and aux,
                     MASTER_OFF=not master, PATH_nFAULT=pack and path, REGN_OK=regn,
                     USB_PG=pg, TEMP_OK=temp)
        for a, y in (("1","2"), ("3","4"), ("5","6")):
            state[p[y]] = not state[p[a]]
        state["CC_READY"] = high("CC_3A", state) and stable and bias
        source = all((not cc1, not cc2, stable, r803, seated, aux, not master, pack, path, bias))
        charge = source and regn and pg and temp and not npg
        state["GND"] = False
        gate_source = pins["R814"]["1"] if r814 else pins["R811"]["2"]
        require(high("USB_EN", state) == source and high("CHG_ALLOWED", state) == charge
                and high(gate_source, state) == (r814 and charge), "Charge veto")
    print("A.3: 8192 drive states, USB removal trace and 32768 charge states passed")


def limits(parts):
    # TI TPS386000, +/-25 nA sense current, 60 C resistor drift.
    for rail, top, bottom in (("SYS_IN", 111, 114), ("MOT_IN", 116, 117),
                              ("BR_LOAD", 328, 329), ("A1_CORE", 914, 916)):
        def resistor(n, sign):
            spec = parts[f"R{n}"][0]
            error = .001 + 60*25e-6 if "0.1%" in spec else .01 + 60*100e-6
            return value(spec) * (1 + sign*error)

        def trip(v, sign):
            upper = resistor(top, sign)
            return v*(1 + upper/resistor(bottom, -sign)) + sign*25e-9*upper

        low, high, rising = trip(.396, -1), trip(.404, 1), trip(.414, 1)
        print(f"{rail} falling {low:.3f}..{high:.3f} V, rising max {rising:.3f} V")
        if rail == "A1_CORE":
            require(rising < 5.106, "Release exceeds the planned board-side minimum")


def power_review(parts, pins):
    """Nominal screens from the A.3 netlist. See power-review.md for limitations."""
    def v(ref):
        return value(parts[ref][0])

    def capacitance(rail):
        return sum(v(r) for r, p in pins.items() if r.startswith("C") and
                   not parts[r][3] and set(p.values()) == {rail, "GND"})

    # P2: neither voltage monitor measures the mechanical contact directly.
    require(pins["J103"] == {"1": "SYS_IN", "2": "MOT_IN"} and
            pins["U102"]["9"] == "CUT_DIV" and pins["U102"]["16"] == "CUTOFF_OK"
            and pins["U302"]["8"] == "MOT_IN", "Review cutoff feedback")
    cut = .4 * (1 + v("R116") / v("R117"))
    cap = capacitance("MOT_IN")
    # Illustrative constant total input current, no backfeed or switch bounce.
    residual = 7.4 - .05 * .0005 / cap
    print(f"J103: {cap*1e6:.1f} uF nominal, 50 mA for 0.5 ms leaves "
          f"{residual:.2f} V vs {cut:.2f} V cutoff sense. Check short interruptions.")

    def ratio(rail, refs, target):
        net, total = rail, 0
        for number in refs:
            r = f"R{number}"
            require(pins[r]["1"] == net, f"Review {r} on {rail}")
            total += v(r)
            net = pins[r]["2"]
        require(pins[r] == {"1": target, "2": "GND"}, f"Check {target} divider")
        return total / v(r)

    # P4/P7: TI TPS25948 and TPS25947 typical OVLO thresholds.
    require(pins["U303"]["1"] == pins["U303"]["3"] == "V5", "Review LDO input")
    for rail, stage, fb, ov, switch, sense, falling in (
            ("V5", "U301", (301, 302, 303), range(313, 318), "U304", "PI_OV", 1.10),
            ("SCAN_RAW", "U901", (909, 910, 911), range(612, 618), "U604", "L_OV", 1.09)):
        require(pins[switch]["5"] == rail and pins[switch]["2"] == sense,
                f"Check {switch} protection boundary")
        nominal = .6 * ratio(rail, fb, pins[stage]["2"])
        gain = ratio(rail, ov, sense)
        print(f"{rail}: nominal {nominal:.3f} V, {switch} OV trip {1.2*gain:.3f} V, "
              f"recovery below {falling*gain:.3f} V typical. Check restart.")
        if rail == "V5":
            print(f"U301 125% feedback OVP screen: {1.25*nominal:.3f} V "
                  "vs U303 6.0 V absolute maximum. U304 protects only the Pi branch.")

    # P8: with Q301 off, J301 and the pull-down network form a divider.
    require(pins["J301"] == {"1": "VM", "2": "BR_LOAD"} and
            pins["U706"]["2"] == "LOAD_OK", "Review arm sampling")
    vm = .6 * ratio("VM", range(306, 310), "DRV_FB")
    conductance = sum(1/v(r) for r in ("R331", "R332", "R333"))
    conductance += 1 / (v("R328") + v("R329"))
    wrong_load = vm / (1 + 47 * conductance)
    threshold = .414 * (1 + v("R328") / v("R329"))
    print(f"VM: {capacitance('VM')*1e6:.1f} uF nominal. 47 ohm example gives "
          f"{wrong_load:.3f} V at BR_LOAD vs {threshold:.3f} V "
          "at nominal divider and high rising threshold. Verify load separately.")


if __name__ == "__main__":
    baseline = export(a2.ROOT)
    a2.check(baseline)
    current = export(ROOT)
    parts, pins = regression(baseline, current)
    inventory(current, parts, pins)
    battery(parts, pins)
    motion_review(parts, pins)
    permissions(pins)
    limits(parts)
    power_review(parts, pins)
    print("Static checks only. Hold layout, assembly, charging and powered use.")
