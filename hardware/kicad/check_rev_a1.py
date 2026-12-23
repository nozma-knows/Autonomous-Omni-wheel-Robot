"""Offline checks of the AMIR A.1 KiCad netlist and sourcing snapshot."""

from decimal import Decimal
from itertools import product
from math import isclose

from check_schematic import HERE, export, read_rows, require
from review_rev_a import value

ROOT = HERE / "AMIR-Rev-A1" / "AMIR-Rev-A1.kicad_sch"


def inventory(tree, filename, omissions):
    actual = {}
    for part in tree.findall("components/comp"):
        ref = part.get("ref")
        if ref.startswith("TP"):
            continue
        fields = {f.get("name"): f.text for f in part.findall("fields/field")}
        dnp = part.find("property[@name='dnp']") is not None
        actual[ref] = (fields["JLCPCB"], fields["MPN"], dnp, part.findtext("value"))
    seen, codes = set(), set()
    total = Decimal(0)
    for row in read_rows(filename):
        code = row["JLCPCB"]
        require(code not in codes, f"Repeated supplier row {code}")
        codes.add(code)
        n = len(row["Fit_refs"].split())
        require(int(row["Per_board"]) == n and int(row["Qty_5"]) == 5*n,
                f"Quantity mismatch for {code}")
        require(int(row["Stock_2026_12_22"]) >= 5*n, f"Snapshot short for {code}")
        total += n * Decimal(row["USD_each_at_5_boards"])
        values = set()
        for field, dnp in (("Fit_refs", False), ("DNP_refs", True)):
            for ref in row[field].split():
                require(ref not in seen and actual[ref][:3] == (code, row["MPN"], dnp),
                        f"Check {ref} population, supplier ID or MPN")
                seen.add(ref)
                values.add(actual[ref][3])
        require(" | ".join(sorted(values)) == row["Value"], f"Check values for {code}")
    require(seen == set(actual), f"Unlisted parts {set(actual) - seen}")
    require({r for r, p in actual.items() if p[2]} == set(omissions), "Review assembly lockout")
    print(f"{len(seen)-len(omissions)} fitted, {', '.join(omissions)} DNP, {len(codes)} codes, "
          f"${total:.2f}/board at five-board snapshot tiers")
    return {ref: p[3] for ref, p in actual.items()}


class Circuit:
    def __init__(self, tree, sheets=9, filename="rev-a1-pcba.csv", omissions=("R803",)):
        require(len(tree.findall("design/sheet")) == sheets, "Missing sheet")
        self.values = inventory(tree, filename, omissions)
        self.nodes = {}
        names = {}
        for net in tree.findall("nets/net"):
            full = net.get("name")
            short = full.rsplit("/", 1)[-1]
            # Never join two different sheet-local nets by their suffix.
            if not full.startswith("unconnected-"):
                require(names.setdefault(short, full) == full, f"Ambiguous net {short}")
            for node in net:
                self.nodes[node.get("ref"), node.get("pin")] = short

    def net(self, ref, pin):
        return self.nodes[ref, str(pin)]

    def pins(self, ref, signals):
        for i, target in enumerate(signals.split(), 1):
            actual = self.net(ref, i)
            ok = actual.startswith("unconnected-") if target == "-" else actual == target
            require(ok, f"{ref}.{i} is {actual}, expected {target}")

    def passive(self, ref, signals, nominal):
        self.pins(ref, signals)
        require(isclose(value(self.values[ref]), nominal), f"Recalculate for {ref}")


def interfaces(c, enable="3V3", rail="V5"):
    plan = read_rows("rev-a1-pins.csv")
    require(len(plan) == 46, "Pin plan changed")
    for row in plan:
        ref = {"STM32F411RET6": "U401", "Pi 4B J8": "J601"}[row["Device"]]
        require(c.net(ref, row["Pin"]) == row["Signal"], f"Check {row}")
    c.pins("J601", "PI_REF PI_5V - PI_5V")
    c.pins("U603", "LINK_OFF PI_TX3 PI_RX3 GND MCU_TO_PI PI_TO_MCU LINK_OFF 3V3")
    c.pins("Q601", "PI_REF GND LINK_OFF")
    c.passive("R604", "3V3 LINK_OFF", 10000)
    c.pins("U601", f"{enable} PI_TO_A1 A1_TO_PI GND A1_TX A1_RX {enable} 3V3")
    c.pins("FB601", f"{rail} A1_CORE")
    c.passive("C604", "A1_CORE GND", 4.7e-6)
    c.passive("C605", "A1_CORE GND", 100e-9)
    c.pins("U602", "GND GND GND IMU_INT 3V3 GND GND 3V3 - - - 3V3 IMU_SCL IMU_SDA")
    for i, bus in enumerate(("IMU_SCL", "IMU_SDA")):
        c.passive(f"R{602+i}", f"3V3 {bus}", 4700)
        c.passive(f"C{602+i}", "3V3 GND", 100e-9)
    for i, w in enumerate(("FL", "FR", "RL", "RR")):
        c.pins(f"U{501+i}", f"{w}_nFAULT {w}_IS BRIDGE_nSLEEP VM {w}_M2 GND "
               f"{w}_M1 DRVOFF {w}_EN {w}_PH {w}_DIAG {w}_SR {w}_TRIP GND")
        for j, phase in enumerate("AB"):
            k = 2*i+j
            signal = w + "_" + phase
            require(c.net("U505", 2+k) == signal + "_IN" and c.net("U505", 18-k) == signal,
                    f"Encoder routing for {signal}")
        c.passive(f"R{503+11*i}", f"{w}_TRIP GND", 8200)
        c.passive(f"R{507+11*i}", f"{w}_IS GND", 3900)
        c.passive(f"R{508+11*i}", f"{w}_IS {w}_IPROPI", 47000)
        c.passive(f"R{509+11*i}", f"{w}_IPROPI GND", 47000)
    require(c.net("U505", 1) == c.net("U505", 19) == "ENC_ENABLE_N", "Encoder enable")
    print("46 assigned pins, IMU, A1 buffer, Pi UART isolation and four wheel interfaces checked")


def permissions(c, *, development=False):
    arm_data = "LOAD_OK" if development else "3V3"
    gate = "CHG_GATE" if development else "CHG_ALLOWED"
    bat = "CHG_BAT" if development else "BAT_BUS"
    vset = "GND" if development else "-"
    c.pins("Q701", "VBUS GND USB_ABSENT")
    c.pins("Q702", "DRIVE_ENABLED GND DRVOFF")
    c.pins("U701", "WD_OK GND GND WDI 3V3")
    c.pins("U706", f"ARM_REQUEST {arm_data} DRIVE_N GND DRIVE_ENABLED CLEAR_N 3V3 3V3")
    c.passive("R703", "BR_3V3 DRVOFF", 10000)
    c.passive("R403", "ARM_REQUEST GND", 10000)
    c.passive("R404", "BRIDGE_nSLEEP GND", 10000)
    gates = {}
    packages = ["U703", "U704", "U705", "U803", "U806"]
    if development:
        packages.append("U904")
    for ref in packages:
        supply = "USB_3V3" if ref.startswith("U8") else "3V3"
        require(c.values[ref] == "SN74HCS08PWR" and c.net(ref, 14) == supply
                and c.net(ref, 7) == "GND", f"Check Schmitt gate {ref}")
        for a, b, y in ((1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11)):
            gates[c.net(ref, y)] = (c.net(ref, a), c.net(ref, b))

    def high(net, state):
        if net in state:
            return state[net]
        require(net in gates, f"Unexpected gate input {net}")
        a, b = gates[net]
        return high(a, state) and high(b, state)

    inputs = ("FL_nFAULT FR_nFAULT RL_nFAULT RR_nFAULT NRST WD_OK BAT_OK CUTOFF_OK "
              "DRV_PG LOG_PG USB_ABSENT BRIDGE_nSLEEP").split()
    if development:
        inputs.append("ARM_KEY")
        for key, load in product((False, True), repeat=2):
            require(high("LOAD_OK", dict(ARM_KEY=key, LOAD_SENSE=load)) == (key and load),
                    "Brake continuity and physical key required on arm edge")
        for bits in product((False, True), repeat=6):
            state = dict(zip("PI_ALIVE CORE_OK SCAN_PG NRST WD_OK A1_SPIN".split(), bits))
            require(high("COMM_OK", state) == all(bits[:3])
                    and high("SPIN_PWM", state) == all(bits[3:]), "Scanner permission")
    for levels in product((False, True), repeat=len(inputs)):
        state = dict(zip(inputs, levels))
        require(high("CLEAR_N", state) == all(levels), f"Drive clear error {state}")
    print(f"{2**len(inputs)} static drive combinations passed")

    c.pins("U101", "PACK_IN UV_DIV OV_DIV GND SHDN PATH_nFAULT BAT_BUS PASS_GATE")
    c.pins("U203", "CC1 CC2 GND VDET - - CC_OUT1 CC_OUT2 - GND GND USB_3V3")
    c.pins("U204", "- CC_OUT1 GND CC1_LOW USB_3V3")
    c.pins("U208", "- CC_OUT2 GND CC2_LOW USB_3V3")
    c.pins("U205", "USB_EN - USB_PG PG_TH VBUS CHG_IN USB_SLEW GND USB_ILM -")
    c.pins("U206", f"DM STAT CHG_nCE GND GND {vset} TS ILIM CHG_nPG ISET REGN BTST {bat} "
           f"{bat} CHG_SYS CHG_SYS CHG_SW CHG_SW GND GND PMID PMID CHG_IN DP GND")
    c.pins("U207", "TEMP_OK TS_MIN TS GND TS_MAX TS TEMP_OK REGN")
    c.pins("J801", "USB_3V3 KEY_RETURN")
    c.pins("Q801", "SYS_IN GND MASTER_OFF")
    c.pins("Q802", f"{gate} GND CHG_nCE")
    c.pins("U801", "CC_READY GND CC_3A CC_CT USB_3V3 USB_3V3")
    c.pins("U802", "PATH_nFAULT GND USB_3V3 - PACK_DIV USB_3V3")
    c.pins("U804", "REGN_OK GND USB_3V3 - BIAS_DIV USB_3V3")
    c.pins("U805", "- CHG_nPG GND INPUT_OK USB_3V3")
    c.pins("U807", "- STAT GND CHARGING USB_3V3")
    c.pins("U808", f"CHARGING USB_3V3 - GND SEEN_LOW {gate} USB_3V3 USB_3V3")
    c.pins("U809", "DONE_OK GND SEEN_LOW DONE_CT STAT USB_3V3")
    c.pins("Q803", "DONE_OK GND GREEN_K")
    c.pins("D801", "PACK_POS PACK_IN")
    c.pins("D802", "CE_BIAS USB_3V3")
    c.pins("D803", "CE_BIAS REGN")
    c.passive("C801", "CC_CT GND", 100e-9)
    c.passive("C810", "DONE_CT GND", 1e-6)
    c.passive("R801", "USB_3V3 CC_READY", 10000)
    c.passive("R802", "USB_3V3 MASTER_OFF", 10000)
    c.passive("R805", "PACK_POS PACK_DIV", 100000)
    c.passive("R806", "PACK_DIV GND", 10000)
    c.passive("R807", "USB_3V3 PATH_nFAULT", 10000)
    c.passive("R808", "REGN BIAS_DIV", 90900)
    c.passive("R809", "BIAS_DIV GND", 10000)
    c.passive("R810", "USB_3V3 REGN_OK", 10000)
    c.passive("R219", "USB_3V3 TEMP_OK", 10000)
    c.passive("R222", "USB_3V3 CHG_nPG", 10000)
    c.passive("R803", "KEY_RETURN KEY_OK", 1000)
    c.passive("R804", "KEY_OK GND", 10000)
    c.passive("R205", "USB_EN GND", 10000)
    c.passive("R212", "CE_BIAS CHG_nCE", 10000)
    c.passive("R811", f"{gate} GND", 47000)
    for signal, refs in (("KEY_OK", {"R803", "R804", "U803"}),
                         ("CHG_nCE", {"Q802", "R212", "U206"}),
                         ("USB_EN", {"U803", "R205", "U205", "U806"})):
        require({r for (r, p), n in c.nodes.items() if n == signal and not r.startswith("TP")}
                == refs, f"Review extra path on {signal}")

    # Ideal steady-state supervisors, open drains and inverters. Also exercise a
    # hypothetical commissioned fixture, with each physical contact independent.
    count = 15 if development else 14
    for bits in product((False, True), repeat=count):
        (cc1, cc2, stable, link, seated, aux, master, pack, path, bias,
         regn, pg, temp, npg) = bits[:14]
        populated = bits[14] if development else True
        state = dict(CC1_LOW=not cc1, CC2_LOW=not cc2, KEY_OK=link and seated and aux,
                     MASTER_OFF=not master, PATH_nFAULT=pack and path, REGN_OK=regn,
                     USB_PG=pg, TEMP_OK=temp, INPUT_OK=not npg)
        state["CC_READY"] = high("CC_3A", state) and stable and bias
        upstream = (not cc1 and not cc2 and stable and link and seated and aux
                    and not master and pack and path and bias)
        downstream = upstream and regn and pg and temp and not npg
        require(high("USB_EN", state) == upstream
                and (high("CHG_ALLOWED", state) and populated) == (downstream and populated),
                f"Charge permission error {bits}")
    print(f"{2**count} static charge combinations passed, including assembly holds")


def divider(c, start, nodes, nominal, reference, leakage=0, delta_t=0):
    # Bound each series element separately. The last part is the lower arm.
    labels = nodes.split()
    require(len(labels) == len(nominal)+1, "Incomplete divider")
    low, high = [], []
    for i, spec in enumerate(nominal):
        ref = f"R{start+i}"
        c.pins(ref, " ".join(labels[i:i+2]))
        require(c.values[ref] == spec, f"Check tolerance and value of {ref}")
        tol = .001 + 25e-6*delta_t if "0.1%" in spec else .01 + 100e-6*delta_t
        low.append(value(spec)*(1-tol))
        high.append(value(spec)*(1+tol))
    a, b = sum(low[:-1]), sum(high[:-1])
    return (reference[0]*(1+a/high[-1])-leakage*a,
            reference[1]*(1+b/low[-1])+leakage*b)


def power(c):
    c.pins("U301", "- LOG_FB GND LOG_PG LOG_SS LOG_SW LOG_BOOT SYS_IN GND LOG_MODE")
    c.pins("U302", "- DRV_FB GND DRV_PG DRV_SS DRV_SW DRV_BOOT MOT_IN GND DRV_MODE")
    c.pins("L301", "LOG_SW V5")
    c.pins("L302", "DRV_SW VM")
    c.pins("U304", "PI_EN PI_OV - PI_nFLT V5 PI_5V PI_SLEW GND PI_ILM -")
    c.pins("U102", "BAT_OK GND 3V3 - LOW_DIV 3V3")
    c.pins("U103", "CUTOFF_OK GND 3V3 - CUT_DIV 3V3")
    c.pins("U305", "VM GND - - BR_3V3")
    c.pins("U306", "BR_CMD GND BR_DIV BR_REF BR_REF BR_3V3")
    c.pins("J301", "VM BR_LOAD")
    c.pins("Q301", "GND GND GND BR_GATE BR_LOAD BR_LOAD BR_LOAD BR_LOAD")
    c.passive("C308", "LOG_SS GND", 47e-9)
    c.passive("C316", "DRV_SS GND", 47e-9)
    c.passive("C307", "V5 LOG_FB", 150e-12)
    c.passive("C315", "VM DRV_FB", 100e-12)
    c.passive("R320", "BR_CMD BR_DIV", 1e6)
    c.passive("R322", "VM BR_DIV", 43000)
    c.passive("R323", "BR_DIV GND", 10000)
    vm_caps = [value(v) for r, v in c.values.items() if r.startswith("C")
               and {c.net(r, 1), c.net(r, 2)} == {"VM", "GND"}]
    cap = sum(vm_caps)
    require(isclose(cap, 221.4e-6) and sum(isclose(x, 22e-6) for x in vm_caps) == 10,
            "Update braking sensitivity model for VM capacitance")
    # A late trip with reference, offset and divider errors stacked in one direction.
    late = (1.276 + .015)*(1 + 43000*1.01/.99*(1/10000 + 1/1e6))
    peak = late + 3*30e-6/(.5*cap)
    print(f"VM {cap*1e6:.1f} uF nominal, illustrative late trip {late:.3f} V, "
          f"3 A for 30 us at half C reaches {peak:.3f} V. Brake HOLD.")

    for dt in (0, 60):
        lo, hi = divider(c, 301, "V5 FB_TRIM LOG_FB GND", ["75k 0.1%", "499", "10k 0.1%"],
                         (.591, .609), delta_t=dt)
        ovlo, ovhi = divider(c, 311, "V5 OV_1 OV_2 OV_3 PI_OV GND",
                             ["10k 0.1%"]*3 + ["4k7", "10k 0.1%"], (1.183, 1.223), 1e-7, dt)
        pi = lo-3*(.045+.005)-.015
        core = lo-.6*(.045+.050)-.015
        motor = lo-.015-.015
        print(f"Temperature shift {dt} C, V5 {lo:.4f}..{hi:.4f} V, OVLO {ovlo:.4f}..{ovhi:.4f} V")
        print(f"Budgeted minima in V: Pi {pi:.4f}, A1 core {core:.4f}, A1 motor {motor:.4f}")
        require(hi+.015 < min(ovlo, 5.25) and pi > 4.63*1.05 and core > 4.9 and motor > 5,
                "No static margin under assumed losses")
    low, high = divider(c, 111, "SYS_IN LOW_MID LOW_TAP LOW_DIV GND",
                        ["100k", "47k", "10k", "10k"], (.405*.98, .405*1.02), 25e-9)
    _, vm_high = divider(c, 306, "VM DRV_FB GND", ["90k9", "10k"], (.591, .609))
    print(f"U102 falling {low:.3f}..{high:.3f} V, "
          f"ideal headroom at 98% duty {low-vm_high/.98:.3f} V before losses")
    require(high < 7.2, "Warning may follow drive inhibit")
    rain = 1/(1/47000 + 1/(47000+3900))
    load = 1/(1/3900 + 1/94000)
    trip, max_trip = 1.18*3070/load, 1.30*3070/(load*.99*.95)
    require(rain*1.01 < 50000, "ADC source impedance too high")
    stress = (4*max_trip*vm_high + 4.5*hi)/(.85*6.6)
    print(f"ADC {rain/1000:.2f} kOhm, trip {trip:.3f} A, static high {max_trip:.3f} A, "
          f"pack stress estimate {stress:.2f} A")


def temperature(c):
    for i, (net, r) in enumerate([("REGN TS", 5230), ("TS GND", 30100),
                                  ("REGN TS_MIN", 10000), ("TS_MIN GND", 10000),
                                  ("REGN TS_MAX", 10000), ("TS_MAX GND", 20000)]):
        c.passive(f"R{213+i}", net, r)
    # Planning curve with 45 C interpolated. Independent errors on six resistors,
    # the NTC and both comparator input offsets. Excludes tracking and self-heating.
    cases = [("short", 0, False), ("0 C", 27280, False), ("25 C", 10000, True),
             ("45 C", (5827+4160)/2, False), ("open", float("inf"), False)]
    for label, ntc, expected in cases:
        for signs in product((-1, 1), repeat=9):
            a, b, d, e, f, g = [r*(1+s*.01) for r, s in
                                zip((5230, 30100, 10000, 10000, 10000, 20000), signs)]
            r = ntc*(1+.05*signs[6])
            ts = 0 if r == 0 else 1/(1+a/b+a/r)
            low = e/(d+e)+signs[7]*.003/4
            high = g/(f+g)+signs[8]*.003/4
            require((low < ts < high) == expected, f"NTC window at {label}, {signs}")
    print("2560 temperature-window corners passed under planning assumptions")


def check(tree):
    c = Circuit(tree)
    interfaces(c)
    permissions(c)
    power(c)
    temperature(c)
    print("Static checks only. No release for layout, fabrication, battery or motor use.")


if __name__ == "__main__":
    check(export(ROOT))
