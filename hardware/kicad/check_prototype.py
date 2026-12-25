"""Check the P0.5 prototype schematic via KiCad 10 ERC and the actual exported nets."""

from collections import Counter
from itertools import product
import re

from check_schematic import HERE, export, read_rows, require


ROOT = HERE / "AMIR-Prototype" / "AMIR-Prototype.kicad_sch"


def check_wheel_stops():
    """Offline DRV8411A command contract, not STM32 code or a timing proof."""
    # A released gate means both inputs pulled down. While armed, IN1 is
    # the only timer pin per wheel. The off phase therefore depends on IN2.
    def bridge(duty, on_phase, permitted):
        if not permitted or not duty:
            return "00"
        if duty > 0:
            return "10" if on_phase else "00"
        return "01" if on_phase else "11"

    def step(duty, requested, at_rest, permitted):
        # Unit steps are ordering examples only. The caller supplies a fresh
        # request each tick. Never save an opposite command for later.
        if not permitted:
            return 0
        if duty * requested < 0 or (not duty and not at_rest):
            requested = 0
        return duty + (requested > duty) - (requested < duty)

    for sign in (-1, 1):
        for on in (False, True):
            require(bridge(sign, on, True) == (
                ("10" if on else "00") if sign > 0 else ("01" if on else "11")
            ), "PWM phase")
            for request in (0, -3*sign):
                duty = 3*sign
                for remaining in (2, 1, 0, 0):
                    require(bridge(duty, on, False) == "00", "Veto must force coast")
                    require(step(duty, request, False, False) == 0, "Veto must abort ramp")
                    duty = step(duty, request, False, True)
                    require(duty == sign*remaining, "Ramp crossed zero or skipped coast")
                    if not remaining:
                        require(bridge(duty, on, True) == "00", "No terminal brake pulse")
                require(step(duty, 0, True, True) == 0, "No queued reversal")
                require(step(duty, -3*sign, True, True) == -sign, "Fresh reversal at rest")

        # A falling permit clears the latch. A high request held through
        # recovery must not restart the wheels even if commands remain high.
        armed = previous = True
        # A fresh zero is a control requirement upstream of the latch.
        for permit, request, fresh_zero, expected in (
            (False, True, False, False), (True, True, True, False),
            (True, False, False, False), (True, True, False, False),
            (True, False, True, False), (True, True, True, True),
        ):
            armed = permit and (armed or (fresh_zero and request and not previous))
            require(armed == expected, "Wheel rearm")
            previous = request


def check_spin_recovery():
    """Ideal U602 and U603 after the pin checks. No propagation or rail model."""
    for ready, supply, session, watchdog in product((False, True), repeat=4):
        link = ready and supply and session
        clear_n = link and watchdog
        # Start with a running scanner, PWM and clock held high through
        # the inhibit. Restoring the four enables alone must never rearm.
        q = previous = True
        for release, clock, expected in [(clear_n, True, clear_n),
                                         (True, True, clear_n),
                                         (True, False, clear_n),
                                         (True, True, True)]:
            q = release and (q or (clock and not previous))
            require(q == expected, "Scanner latch recovery")
            previous = clock


def check_power_nets(tree, nets, parts):
    """Match the entire power path, including passives, against exported pins."""
    nodes = {pin: net for net, pins in nets.items() for pin in pins}
    values = {p.get("ref"): p.findtext("value") for p in tree.findall("components/comp")}
    checked = set()

    def verify(ref, code, pins, value=None):
        checked.add(ref)
        if code:
            require(parts.get(ref) == code, f"{ref} should be {code}")
        if value:
            require(values.get(ref) == value, f"Wrong marked value on {ref}")
        for i, net in enumerate(pins.split(), 1):
            found = nodes.get(f"{ref}.{i}", "")
            require(found.startswith("unconnected-") if net == "-" else found == net,
                    f"{ref}.{i} expected {net}, got {found}")

    def probe(number, net):
        verify(f"TP{number}", None, net)

    verify("J701", "C8465", "PACK_PROT SYS_IN")
    verify("J702", "C8465", "SYS_IN MOT_IN")
    verify("R701", "C4184", "SYS_IN VBAT_SENSE", "20k")
    verify("R702", "C25804", "VBAT_SENSE GND", "10k")
    verify("C701", "C57112", "VBAT_SENSE GND", "10n")
    for i, net in enumerate(("PACK_PROT", "SYS_IN", "SYS_IN", "MOT_IN", "GND"), 701):
        probe(i, net)

    for base, prefix, vin, raw, load in (
        (800, "LG", "SYS_IN", "LG_RAW", "V5_PROT"),
        (900, "LS", "SYS_IN", "LS_RAW", "A1_VCC"),
        (1000, "WH", "MOT_IN", "VM", None),
    ):
        def part(kind, number, code, pins, value=None):
            verify(f"{kind}{base+number}", code, pins.replace("@", prefix), value)

        def resistor(number, pins, code="C25804", value="10k"):
            part("R", number, code, pins, value)

        part("U", 1, "C22428366", f"@_EN @_FB GND @_PG @_SS @_SW @_BST {vin} GND @_MODE")
        part("L", 1, "C408484", f"@_SW {raw}", "4u7")
        for i, supply in [(1, vin), (2, vin), (6, raw), (7, raw)]:
            part("C", i, "C21397", f"{supply} GND", "22u")
        part("C", 3, "C14663", f"{vin} GND", "100n")
        part("C", 4, "C14663", "@_BST @_SW", "100n")
        part("C", 5, "C1622" if load else "C21120", "@_SS GND", "47n" if load else "220n")
        part("C", 8, "C14858", f"{raw} @_FB", "100p")
        resistor(2, "@_EN GND")
        resistor(3, "@_MODE GND")
        logic = base == 800
        resistor(4, f"{raw} @_TR", "C53280140" if logic else "C723587",
                 "75k 0.02%" if logic else "75k 0.1%")
        probe(base+1, prefix+"_PG")
        probe(base+2, prefix+"_EN")
        for i, net in enumerate((raw if load else vin, load or raw, "GND", "GND"), 3):
            probe(base+i, net)
        if not load:
            resistor(5, "@_TR @_TR2", "C328421", "10k 0.1%")
            resistor(6, "@_TR2 @_FB", "C22978", "3k3")
            resistor(7, "@_FB GND", "C328421", "10k 0.1%")
            continue

        resistor(1, f"{vin} @_EN", "C4184", "20k")
        resistor(5, "@_TR @_FB", "C22808" if logic else "C4177", "150" if logic else "1k8")
        resistor(6, "@_FB GND", "C51822132" if logic else "C328421",
                 "10k 0.02%" if logic else "10k 0.1%")
        part("U", 2, "C35020830",
             f"@_UV @_OV - - {raw} {load} @_DVDT GND @_ILM - {load} {raw}")
        resistor(8, f"{raw} @_UV")
        resistor(9, "@_UV GND")
        if logic:
            resistor(10, "LG_RAW LG_OV", "C855814", "34k8 0.1%")
            resistor(11, "LG_OV GND", "C328421", "10k 0.1%")
        else:
            resistor(10, "LS_RAW LS_OV", "C723587", "75k 0.1%")
            resistor(11, "LS_OV LS_B", "C723637", "20k 0.1%")
            resistor(13, "LS_B GND", "C22764", "1k1")
        resistor(14, "@_ILM GND", "C22764" if logic else "C22940", "1k1" if logic else "2k4")
        part("C", 9, "C57112", "@_DVDT GND", "10n")
        part("C", 10, "C15849", f"{raw} GND", "1u")
        part("C", 11, "C21397", f"{load} GND", "22u")

    verify("R1008", "C375690", "VM VM_BANK", "50m / 2W")
    verify("R1009", "C21190", "VM GND", "1k")
    for cap in ("C1009", "C1010", "C1011"):
        verify(cap, "C236289", "VM_BANK GND", "1000u / 16V")
    probe(1007, "VM_BANK")
    verify("U1101", "C404005", "- SYS_IN - GND - REF5 - -")
    verify("U1102", "C2870937", "LG_UV LG_SENSE TRIP_REF GND TRIP_REF LS_SENSE LS_UV SYS_IN")
    verify("C1101", "C15849", "SYS_IN GND", "1u")
    verify("C1102", "C14663", "SYS_IN GND", "100n")
    verify("C1103", "C15849", "REF5 GND", "1u")
    verify("C1104", "C14663", "SYS_IN GND", "100n")
    verify("R1101", "C21190", "REF5 TRIP_REF", "1k")
    verify("R1102", "C22996", "LG_RAW LG_SENSE", "3k48")
    verify("R1103", "C53280140", "LG_SENSE GND", "75k 0.02%")
    verify("R1104", "C4260", "LS_RAW LS_SENSE", "6k2")
    verify("R1105", "C53280140", "LS_SENSE GND", "75k 0.02%")
    for i, net in enumerate(("TRIP_REF", "LG_UV", "LS_UV", "GND"), 1101):
        probe(i, net)

    require(checked == {ref for ref in values if int(re.search(r"\d+$", ref)[0]) >= 700},
            "Review new power components or test pads")


def check(tree):
    require(len(tree.findall("design/sheet")) == 12, "Missing prototype sheet")
    catalog = read_rows("controller-candidates.csv")
    mpns = {r["JLCPCB"]: r["MPN"] for r in catalog}
    expected = Counter()
    for row in catalog:
        if row["Scope"] in ("Core", "Drive trial", "Motion support", "Interface", "Power trial") or (
            row["Function"] in ("Arm latch", "Veto inputs")
        ):
            expected[row["JLCPCB"]] += int(row["Qty_in_scope"])

    actual = Counter()
    parts = {}
    pads = set()
    for comp in tree.findall("components/comp"):
        ref = comp.get("ref")
        if ref.startswith("TP"):
            require(comp.find("property[@name='exclude_from_bom']") is not None, ref)
            pads.add(ref)
            continue
        code = comp.findtext("fields/field[@name='JLCPCB']")
        require(code in mpns and mpns[code] == comp.findtext("fields/field[@name='MPN']"),
                f"{ref} has inconsistent supplier fields")
        actual[code] += 1
        parts[ref] = code
    require(actual == expected, f"Missing {expected - actual}, extra {actual - expected}")

    # Local net names have a KiCad sheet prefix. Never merge equal names across sheets.
    nets = {}
    for net in tree.findall("nets/net"):
        label = net.get("name").split("/")[-1]
        require(label not in nets, f"Separate nets share name {label}")
        nets[label] = {f"{p.get('ref')}.{p.get('pin')}" for p in net.findall("node")}

    def connected(label, *pins, exact=False):
        nodes = nets.get(label, set())
        require(set(pins) == nodes if exact else set(pins) <= nodes,
                f"{label} expected {pins}, found {sorted(nodes)}")

    for ref, code in {"U101": "C94355", "U102": "C404027", "U201": "C113281",
                      "U202": "C2655100", "U301": "C2868022", "U302": "C840104",
                      "U303": "C113281", "U401": "C22428260", "U402": "C22428260"}.items():
        require(parts[ref] == code, ref)
    connected("3V3", "U102.5", "J101.1", "U202.5", "U202.8", "U202.12", "U301.14",
              "U302.2", "U302.7", "U302.8", "U201.20", "U303.20", "R201.1", "R304.1",
              "R202.1", "R203.1", "R403.1", "R406.1",
              *(f"U101.{i}" for i in (1, 13, 19, 32, 48, 64)))
    connected("GND", "U102.2", "U201.10", "U202.1", "U202.2", "U202.3", "U202.6",
              "U202.7", "U301.7", "U302.4", "U303.10", "J101.4", "R101.2", "R408.2",
              "C405.2", "C112.2", *(f"U101.{i}" for i in (12, 18, 31, 47, 63)),
              *(f"R{i}.2" for i in range(301, 313) if i != 304))
    check_power_nets(tree, nets, parts)
    connected("PACK_PROT", "J701.1", "TP701.1", exact=True)
    connected("VM_BANK", "TP1007.1", "R1008.2", "C1009.1", "C1010.1", "C1011.1", exact=True)
    connected("TRIP_REF", "R1101.2", "U1102.3", "U1102.5", "TP1101.1", exact=True)
    connected("LG_OV", "U802.2", "R810.2", "R811.1", exact=True)
    connected("LS_OV", "U902.2", "R910.2", "R911.1", exact=True)
    connected("LS_B", "R911.2", "R913.1", exact=True)
    connected("LG_UV", "U1102.1", "R808.2", "R809.1", "U802.1", "TP1102.1", exact=True)
    connected("LS_UV", "U1102.7", "R908.2", "R909.1", "U902.1", "TP1103.1", exact=True)
    connected("SYS_IN", "C1101.1", "C1102.1", "C1104.1", "U1101.2", "U1102.8",
              "J701.2", "J702.1", "TP702.1", "TP703.1", "R701.1",
              *(f"{ref}{i}.1" for ref in ("R", "C") for i in (801, 901)),
              "C802.1", "C803.1", "C902.1", "C903.1", "U801.8", "U901.8", exact=True)
    connected("MOT_IN", "J702.2", "TP704.1", "C1001.1", "C1002.1", "C1003.1",
              "TP1003.1", "U1001.8", exact=True)
    connected("WH_EN", "R1002.1", "TP1002.1", "U1001.1", exact=True)
    connected("VBAT_SENSE", "TP107.1", "U101.24", "R701.2", "R702.1", "C701.1", exact=True)
    connected("V5_PROT", "J501.2", "J501.4", "TP501.1", "U802.6", "U802.11", "TP804.1",
              "C811.1", "U102.1", "U102.3", "C101.1", *(f"J{i}.1" for i in range(201, 205)), exact=True)
    connected("VCAP1", "U101.30", "C112.1", exact=True)
    connected("BOOT0", "U101.60", "R101.1", exact=True)
    connected("SWDIO", "U101.46", "J101.2")
    connected("SWCLK", "U101.49", "J101.3")
    connected("IMU_SDA", "U101.62", "U202.14", "R203.2")
    connected("IMU_SCL", "U101.61", "U202.13", "R202.2")
    connected("IMU_INT", "U101.20", "U202.4")
    connected("ENC_ENABLE_N", "U101.57", "U201.1", "U201.19", "R201.2")

    # SAFE_OK has no positive source until the external interlocks are drawn.
    connected("SAFE_OK", "R301.1", "TP301.1", "U301.13", exact=True)
    connected("NRST", "U101.7", "U301.5", "C111.1")
    connected("MCU_PERMIT", "U101.25", "U301.4", "R302.1")
    connected("PAIRS_OK", "U301.3", "U301.9")
    connected("CPU_OK", "U301.6", "U301.10")
    connected("LOCAL_OK", "U301.8", "U301.12")
    connected("CLEAR_N", "U301.11", "U302.6", "TP302.1")
    connected("ARM_REQUEST", "U101.53", "R303.1", "U302.1")
    connected("DRIVE_ENABLED", "U302.5", "U101.17")
    connected("DRIVE_OFF", "U302.3", "U303.1", "U303.19", "R304.2", "TP304.1", exact=True)
    connected("FRONT_nFAULT", "U401.8", "U101.39", "U301.1", "R403.2", "TP405.1", exact=True)
    connected("REAR_nFAULT", "U402.8", "U101.40", "U301.2", "R406.2", "TP406.1", exact=True)
    connected("VM", "R1008.1", "R1009.1", "C1006.1", "C1007.1", "C1008.1", "L1001.2", "R1004.1", "TP1004.1",
              "U401.12", "U402.12", "R407.1", "C401.1", "C402.1", "C403.1", "C404.1", "TP409.1", exact=True)
    connected("VREF", "U401.1", "U402.1", "R407.2", "R408.1", "C405.1", "TP407.1", exact=True)
    require(parts["R407"] == "C25804" and parts["R408"] == "C22975", "VREF divider")
    for driver in ("U401", "U402"):
        connected("GND", *(f"{driver}.{pin}" for pin in (3, 6, 13, 17)))

    for i, corner in enumerate(("FL", "FR", "RL", "RR")):
        driver = f"U{401 + i // 2}"
        enc = [(21, 55), (22, 23), (58, 59), (14, 15)][i]
        inputs, outputs, sense = [((16, 15), (2, 4), 14), ((9, 10), (7, 5), 11)][i % 2]
        shunt = f"R{(401, 402, 404, 405)[i]}"
        require(parts[shunt] == "C25981", shunt)
        connected("GND", f"{shunt}.2", f"J{201+i}.2")
        connected(f"{corner}_IPROPI", f"{driver}.{sense}", f"U101.{8+i}", f"{shunt}.1")
        for j, signal in enumerate("AB"):
            ch = 2*i + j
            connected(f"{corner}_{signal}_RAW", f"J{201+i}.{3+j}", f"U201.{2+ch}")
            connected(f"{corner}_{signal}", f"U201.{18-ch}", f"U101.{enc[j]}")
            command = ("PWM", "IN2_CMD")[j]
            connected(f"{corner}_{command}", f"U101.{(41,33)[j]+i}", f"R{305+ch}.1", f"U303.{2+ch}")
            connected(f"{corner}_IN{j+1}", f"U303.{18-ch}", f"{driver}.{inputs[j]}")
            connected(f"{corner}_M{j+1}", f"{driver}.{outputs[j]}", f"J{401+i}.{1+j}", exact=True)

    # J8 physical numbering. Each buffer has two independent active-high OEs.
    for ref, code in {"J501": "C7500803", "J601": "C157981", "U501": "C2652104",
                      "U601": "C2652104", "U602": "C465737", "U603": "C840104",
                      "FB601": "C85840"}.items():
        require(parts[ref] == code, f"Wrong interface part at {ref}")
    connected("PI_REF", "J501.1", "R502.1", "R503.1", "R504.1", "TP508.1", exact=True)
    connected("PI_READY", "J501.11", "R501.1", "U501.1", "U501.7", "U602.1", "TP507.1", exact=True)
    connected("GND", *(f"J501.{i}" for i in (6, 9, 14, 20, 25, 30, 34, 39)),
              "J601.3", "J601.7", "R501.2", "R502.2", "U501.4", "U601.4", "U602.7", "U603.4",
              *(f"R{i}.2" for i in range(601, 608)), "C501.2", *(f"C{i}.2" for i in range(601, 606)))
    connected("3V3", "U501.8", "U601.8", "U602.14", "U603.8", "U603.7", "U603.2",
              "R505.1", "R506.1", "C501.1", "C601.1", "C602.1", "C603.1")
    connected("PI_TX3", "J501.7", "R503.2", "U501.2", "TP503.1", exact=True)
    connected("PI_TO_MCU", "U501.6", "R506.2", "U101.38", "TP104.1", exact=True)
    connected("MCU_TO_PI", "U101.37", "R505.2", "U501.5", "TP103.1", exact=True)
    connected("PI_RX3", "U501.3", "J501.29", "TP504.1", exact=True)
    connected("PI_TX5", "J501.32", "R504.2", "U601.2", "TP505.1", exact=True)
    connected("A1_RX", "U601.6", "J601.6", "TP608.1", exact=True)
    connected("A1_TX", "U601.5", "R607.1", "J601.5", "TP607.1", exact=True)
    connected("PI_RX5", "U601.3", "J501.33", "TP506.1", exact=True)

    # Scanner motor and filtered core share one protected rail.
    connected("A1_VCC", "U902.6", "U902.11", "TP904.1", "C911.1",
              "J601.1", "FB601.1", "TP605.1", exact=True)
    connected("A1_CORE", "J601.4", "FB601.2", "C604.1", "C605.1", "TP606.1", exact=True)
    connected("SCAN_OK", "U602.2", "R601.1", exact=True)
    connected("SPIN_OK", "U602.10", "R602.1", exact=True)
    connected("SCAN_LIVE", "U602.3", "U602.4", exact=True)
    connected("A1_SESSION", "U101.51", "R603.1", "U602.5", exact=True)
    connected("A1_LINK", "U602.6", "U602.9", "U601.1", "U601.7", "TP601.1", exact=True)
    connected("RUN_CLR_N", "U602.8", "U603.6", "TP602.1", exact=True)
    connected("A1_START", "U101.52", "R604.1", "U603.1", exact=True)
    connected("SPIN_ARMED", "U603.5", "U602.13", "TP603.1", exact=True)
    connected("A1_SPIN", "U101.16", "U602.12", "R605.1", "TP105.1", exact=True)
    connected("A1_CTRL", "U602.11", "J601.2", "R606.1", "TP604.1", exact=True)

    check_wheel_stops()
    check_spin_recovery()
    print(f"P0.5: {len(parts)} placements, {len(pads)} bare pads, {len(actual)} supplier codes.")
    print("Power, wheels, Pi and scanner checked. WH_EN, SAFE_OK, SCAN_OK and SPIN_OK held low. No power or fabrication.")


if __name__ == "__main__":
    check(export(ROOT))
