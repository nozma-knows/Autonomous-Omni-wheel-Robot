"""Offline Rev A.2 ERC, netlist, assembly, probe and design-budget checks."""

from math import isclose

from check_schematic import HERE, export, read_rows, require
from check_rev_a1 import Circuit, divider, interfaces, permissions, temperature
from review_rev_a import value

ROOT = HERE / "AMIR-Rev-A2" / "AMIR-Rev-A2.kicad_sch"


def service(c, tree):
    rows = read_rows("rev-a2-probes.csv")
    pads = {p.get("ref"): (p.find("property[@name='Sheetfile']").get("value"),
                           c.net(p.get("ref"), 1))
            for p in tree.findall("components/comp") if p.get("ref").startswith("TP")}
    require(len(pads) == len(rows) == 118 and pads == {
        row["Pad"]: (row["Sheet"].lower()+".kicad_sch", row["Net"]) for row in rows
    }, "Probe directory does not match schematic")
    c.pins("J102", "BAT_BUS SYS_IN")
    c.pins("J103", "SYS_IN MOT_IN")
    c.pins("J902", "V5 PI_LINK")
    c.passive("R320", "PI_LINK PI_EN", 10000)
    c.passive("R321", "PI_EN GND", 10000)
    for j, r, source, bias, en, resistance in (
            (901, 901, "SYS_IN", "LOG_BIAS", "LOG_EN", 20000),
            (903, 903, "3V3", "DRV_BIAS", "DRV_EN", 4700),
            (904, 905, "3V3", "SCAN_BIAS", "A1_EN", 4700),
            (905, 907, "3V3", "ARM_BIAS", "ARM_KEY", 1000)):
        c.pins(f"J{j}", f"{bias} {en}")
        c.passive(f"R{r}", f"{source} {bias}", resistance)
        c.passive(f"R{r+1}", f"{en} GND", 10000)
    # An extra pull-up or alternate connection could defeat an open service link.
    for signal, allowed in {
        "LOG_EN": {"J901", "R902", "U301"},
        "PI_LINK": {"J902", "R320"},
        "PI_EN": {"U304", "R320", "R321"},
        "DRV_EN": {"J903", "R904", "U302"},
        "A1_EN": {"J904", "R906", "U901"},
        "ARM_KEY": {"J905", "R908", "U705", "U904"},
    }.items():
        require({r for (r, pin), n in c.nodes.items() if n == signal and not r.startswith("TP")}
                == allowed, f"Review service link bypass on {signal}")
    c.pins("J907", "3V3 SWDIO SWCLK GND")
    c.pins("J908", "MCU_TO_PI PI_TO_MCU GND")
    c.pins("Q103", "ADC_GATE SYS_IN ADC_FEED")
    c.pins("Q104", "NRST GND ADC_LOW")
    c.passive("R109", "ADC_FEED VBAT_SENSE", 20000)
    c.passive("R110", "VBAT_SENSE GND", 10000)
    print("118 probes, five enable links, switched ADC and service headers checked")


def charge(c):
    c.pins("J202", "TS GND")
    c.passive("R814", "CHG_ALLOWED CHG_GATE", 100)
    c.passive("R223", "CHG_BAT BAT_BUS", .010)
    c.passive("R211", "ISET GND", 3900)
    for net, expected in (
            ("CHG_GATE", {"R814", "R811", "Q802", "U808"}),
            ("CHG_ALLOWED", {"U806", "R814"})):
        require({r for (r, pin), n in c.nodes.items() if n == net and not r.startswith("TP")}
                == expected, f"Unexpected connection to {net}")
    require(c.net("TP921", 1) == "CHG_BAT" and c.net("TP922", 1) == "BAT_BUS",
            "Charge shunt polarity")
    print(f"VSET grounded, 8.2 V option, {3900/3810:.3f} A target. Charging locked out.")


def scanner(c):
    c.pins("J906", "A1_V A1_CTRL GND A1_CORE A1_TX A1_RX GND")
    c.pins("U604", "L_EN L_OV - L_nFLT SCAN_RAW A1_V L_SLEW GND L_ILM -")
    c.pins("U902", "CORE_OK GND 3V3 - SCAN_DIV 3V3")
    c.pins("U903", "- LINK_OFF GND PI_ALIVE 3V3")
    c.pins("Q901", "COMM_OK GND A1_OFF")
    c.pins("U905", "A1_OFF SPIN_PWM - GND GND SPIN_OUT 3V3 3V3")
    for i, (signals, resistance) in enumerate([
            ("SCAN_RAW L_EN", 10000), ("L_EN GND", 10000),
            ("L_ILM L_ILM_MID", 1500), ("L_ILM_MID GND", 150)], 608):
        c.passive(f"R{i}", signals, resistance)
    for i, (signals, resistance) in enumerate([
            ("A1_CORE MON_MID", 100000), ("MON_MID SCAN_DIV", 10000),
            ("SCAN_DIV GND", 10000), ("3V3 CORE_OK", 10000), ("3V3 A1_OFF", 10000),
            ("SPIN_OUT A1_CTRL", 150), ("A1_CTRL GND", 10000)], 914):
        c.passive(f"R{i}", signals, resistance)


def brake(c):
    c.pins("U305", "VM GND - - BR_3V3")
    c.pins("U306", "BR_N GND BR_REF BR_DIV BR_3V3")
    c.pins("U307", "BR_REF BR_REF GND")
    c.pins("U308", "- BR_N GND BR_CMD BR_3V3")
    c.pins("U309", "LOAD_SENSE GND 3V3 - LOAD_DIV 3V3")
    c.pins("J301", "VM BR_LOAD")
    c.pins("D301", "VM BR_LOAD")
    c.pins("Q301", "GND GND GND BR_GATE BR_LOAD BR_LOAD BR_LOAD BR_LOAD")
    for i, (nets, ohms) in enumerate([
            ("BR_3V3 BR_REF", 270), ("BR_CMD BR_DIV", 1e6), ("BR_CMD BR_GATE", 150),
            ("VM BR_DIV", 43000), ("BR_DIV GND", 10000), ("BR_GATE GND", 47000),
            ("BR_LOAD LOAD_DIV", 1000), ("LOAD_DIV GND", 100), ("3V3 LOAD_SENSE", 10000)
    ] + [("BR_LOAD GND", 1000)]*3, 322):
        c.passive(f"R{i}", nets, ohms)
    caps = [value(v) for r, v in c.values.items() if r.startswith("C")
            and {c.net(r, 1), c.net(r, 2)} == {"VM", "GND"}]
    require(isclose(sum(caps), 221.4e-6) and sum(isclose(x, 22e-6) for x in caps) == 10,
            "Update brake simulation capacitance")
    trip = 1.24*(1+43000/10000+43000/1e6)
    print(f"Brake nominal on {trip:.3f} V, off {trip-3.3*.043:.3f} V. "
          "External 1 ohm load mandatory. Measure actual response.")


def power(c):
    for n, en, prefix, source, out, inductance in (
            (301, "LOG_EN", "LOG", "SYS_IN", "V5", 3.3e-6),
            (302, "DRV_EN", "DRV", "MOT_IN", "VM", 4.7e-6),
            (901, "A1_EN", "SCAN", "SYS_IN", "SCAN_RAW", 4.7e-6)):
        c.pins(f"U{n}", f"{en} {prefix}_FB GND {prefix}_PG {prefix}_SS {prefix}_SW "
               f"{prefix}_BOOT {source} GND {prefix}_MODE")
        c.passive(f"L{n}", f"{prefix}_SW {out}", inductance)
    c.pins("U304", "PI_EN PI_OV PI_nGOOD - V5 PI_5V PI_SLEW GND PI_ILM - PI_5V V5")
    c.passive("R318", "PI_ILM ILM_MID", 1000)
    c.passive("R319", "ILM_MID GND", 100)
    c.pins("U102", "BAT_OK GND 3V3 - LOW_DIV 3V3")
    c.pins("U103", "CUTOFF_OK GND 3V3 - CUT_DIV 3V3")
    precision = "10k 0.1%"
    for dt in (0, 60):
        lo, hi = divider(c, 301, "V5 FB_TRIM LOG_FB GND", ["75k 0.1%", "150", precision],
                         (.591, .609), delta_t=dt)
        ovlo, ovhi = divider(c, 313, "V5 OV_1 OV_2 OV_3 PI_OV GND",
                             [precision]*3 + ["4k7", precision], (1.18, 1.23), 1e-7, dt)
        sl, sh = divider(c, 909, "SCAN_RAW SCAN_TAP SCAN_FB GND",
                         ["75k 0.1%", "3k3", precision], (.591, .609), delta_t=dt)
        ol, oh = divider(c, 612, "SCAN_RAW L_OV1 L_OV2 L_OV3 L_OV4 L_OV GND",
                         [precision]*3 + ["3k3", "3k3", precision], (1.183, 1.223), 1e-7, dt)
        vm_lo, vm_hi = divider(c, 306, "VM DRV_TRIM DRV_TAP DRV_FB GND",
                               ["75k 0.1%", precision, "3k3", precision],
                               (.591, .609), delta_t=dt)
        pi = lo-3*(.020+.010)-.015
        core = sl-.045-.6*(.100+.045)-.015
        motor = sl-.045-.4*.100-.015
        print(f"Drift {dt} C, V5 {lo:.4f}..{hi:.4f}, OV {ovlo:.4f}..{ovhi:.4f}, "
              f"scan {sl:.4f}..{sh:.4f}, OV {ol:.4f}..{oh:.4f}, VM {vm_lo:.4f}..{vm_hi:.4f}")
        print(f"Budgeted minimum volts at Pi {pi:.4f}, core {core:.4f}, motor {motor:.4f}")
        require(hi+.015 < min(ovlo, 5.25) and pi > 4.63*1.05 and sh+.015 < min(ol, 5.5)
                and core > 4.9 and motor > 5, "Review static budgets")
    low, high = divider(c, 111, "SYS_IN LOW_MID LOW_TAP LOW_DIV GND",
                        ["100k", "47k", "10k", "10k"], (.405*.98, .405*1.02), 25e-9)
    trip = 1.30*3070*(1/3900 + 1/94000)/(.99*.95)
    pack = (4*trip*vm_hi + 3.5*hi + sh)/(.85*6.6)
    print(f"U102 {low:.3f}..{high:.3f} V, ideal headroom {low-vm_hi/.98:.3f} V. "
          f"Pack demand estimate {pack:.2f} A before inrush.")


def check(tree):
    c = Circuit(tree, 10, "rev-a2-pcba.csv", ("R803", "R814"))
    service(c, tree)
    interfaces(c, "A1_OFF", "A1_V")
    permissions(c, development=True)
    charge(c)
    temperature(c)
    scanner(c)
    brake(c)
    power(c)
    print("Static checks only. Layout, assembly and powered operation remain on hold.")


if __name__ == "__main__":
    check(export(ROOT))
