"""P1.0 KiCad 10 electrical, sourcing and isolation checks. No hardware access."""

from collections import Counter
import csv

from check_schematic import HERE, export, read_rows, require

PROJECT = HERE / "AMIR-P1"


def check_parts(tree):
    with (PROJECT / "parts.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    suppliers = {}
    for row in rows:
        refs = row["References"].split()
        require(len(refs) == int(row["Qty"]) <= int(row["Listed_stock"]), row["MPN"])
        require("Standard" in row["Service"] and row["Assembly"] in
                ("SMT Assembly", "Wave Soldering"), row["MPN"])
        for ref in refs:
            require(ref not in suppliers, f"Duplicate BOM entry for {ref}")
            suppliers[ref] = row["JLCPCB"], row["MPN"]

    sheet_parts = Counter()
    probes = 0
    for comp in tree.findall("components/comp"):
        ref = comp.get("ref")
        if ref.startswith("TP"):
            require(comp.find("property[@name='exclude_from_bom']") is not None, ref)
            probes += 1
            continue
        code = comp.findtext("fields/field[@name='JLCPCB']")
        mpn = comp.findtext("fields/field[@name='MPN']")
        require(suppliers.pop(ref, None) == (code, mpn), f"Check {ref} against parts.csv")
        sheet = comp.find("sheetpath").get("names").strip("/").split()[0]
        sheet_parts[sheet, code] += 1
    require(not suppliers, f"Extra parts in CSV: {suppliers}")
    catalog = read_rows("controller-candidates.csv")
    for sheet, group in (("08", "Shared buck"), ("10", "USB-C target")):
        expected = Counter()
        for row in catalog:
            if row["Scope"] == group:
                expected[row["JLCPCB"]] += int(row["Qty_in_scope"])
        got = Counter({c: n for (s, c), n in sheet_parts.items() if s == sheet})
        require(got == expected, f"{group}: missing {expected - got}, extra {got - expected}")
    print(f"P1.0: {sum(sheet_parts.values())} placements, {probes} probe pads, {len(rows)} codes.")


def check(tree):
    sheets = tree.findall("design/sheet")
    require(len(sheets) == 11 and all(s.findtext("title_block/rev") == "P1.0" for s in sheets),
            "Check P1.0 hierarchy and revisions")
    check_parts(tree)
    nets, pins = {}, {}
    for net in tree.findall("nets/net"):
        label = net.get("name").split("/")[-1]
        require(label not in nets, f"Separate nets share {label}")
        nets[label] = set()
        for node in net.findall("node"):
            pin = node.get("ref") + "." + node.get("pin")
            nets[label].add(pin)
            pins[pin] = "-" if label.startswith("unconnected-") else label

    def device(ref, spec):
        for i, name in enumerate(spec.split(), 1):
            pin = f"{ref}.{i}"
            require(pins.get(pin) == name, f"{pin} expected {name}, got {pins.get(pin)}")

    def exact(name, spec):
        expected = set(spec.split())
        require(nets.get(name) == expected, f"{name} expected {expected}, got {nets.get(name)}")

    # Keep all three positive ends separate. Neither the charger nor the
    # switched input may reach an unqualified pack through another sheet.
    exact("PACK_IN", "J704.1 TP706.1")
    exact("PACK_PROT", "J701.1 TP701.1")
    exact("CHG_BAT", "U1204.13 U1204.14 C1213.1 C1214.1 TP1205.1")
    exact("CHG_SYS", "U1204.15 U1204.16 C1208.1 C1209.1 C1210.1 C1211.1 C1212.1")
    device("J704", "PACK_IN GND")
    device("J701", "PACK_PROT SYS_IN")
    device("J702", "MAIN_5V VM")
    device("R701", "SYS_IN VBAT_SENSE")
    device("R702", "VBAT_SENSE GND")
    device("C701", "VBAT_SENSE GND")

    # TPS568215 Table 5-1, both switching pins, no connection to EN or PGOOD.
    device("U801", "BST SYS_IN GND GND GND SW SW GND GND GND SYS_IN GND FB SS - - VREG5 MODE")
    device("L801", "SW MAIN_5V")
    exact("SW", "U801.6 U801.7 C807.2 L801.1")
    for i in range(801, 807):
        device(f"C{i}", "SYS_IN GND")
    for i in range(821, 825):
        device(f"C{i}", "MAIN_5V GND")
    for ref, spec in {"C807": "BST SW", "C808": "VREG5 GND", "C820": "SS GND",
                      "R801": "VREG5 MODE", "R802": "MODE GND", "C814": "MAIN_5V FB",
                      "R803": "MAIN_5V FB_TAP", "R804": "FB_TAP FB", "R805": "FB GND"}.items():
        device(ref, spec)
    for base, prefix, load in [(800, "LG", "V5_PROT"), (900, "LS", "A1_VCC")]:
        device(f"U{base+2}", f"{prefix}_UV {prefix}_OV - - MAIN_5V {load} "
               f"{prefix}_DVDT GND {prefix}_ILM - {load} MAIN_5V")
        device(f"R{base+8}", f"MAIN_5V {prefix}_UV")
        device(f"R{base+9}", f"{prefix}_UV GND")
        device(f"R{base+10}", f"MAIN_5V {prefix}_OV")
        device(f"R{base+14}", f"{prefix}_ILM GND")
        device(f"C{base+9}", f"{prefix}_DVDT GND")
        device(f"C{base+10}", "MAIN_5V GND")
        device(f"C{base+11}", f"{load} GND")
    device("R811", "LG_OV GND")
    device("R911", "LS_OV LS_B")
    device("R912", "LS_B GND")
    exact("VM", "J702.2 TP704.1 TP409.1 U401.12 U402.12 R407.1 C401.1 C402.1 C403.1 C404.1")
    device("R407", "VM VREF")
    device("R408", "VREF GND")
    device("C405", "VREF GND")

    device("U101", "3V3 - - - - - NRST FL_IPROPI FR_IPROPI RL_IPROPI RR_IPROPI GND 3V3 "
           "RR_A RR_B A1_CTRL OE_READ GND 3V3 IMU_INT FL_A FR_A FR_B VBAT_SENSE DRIVE_nREQ "
           "- - - - VCAP1 GND 3V3 FL_IN2_CMD FR_IN2_CMD RL_IN2_CMD RR_IN2_CMD MCU_TO_PI "
           "PI_TO_MCU FRONT_nFAULT REAR_nFAULT FL_PWM FR_PWM RL_PWM RR_PWM - SWDIO GND "
           "3V3 SWCLK - A1_LINK USB_READ PI_READY - FL_B - ENC_ENABLE_N RL_A RL_B BOOT0 "
           "IMU_SCL IMU_SDA GND 3V3")
    device("U102", "V5_PROT GND V5_PROT - 3V3")
    device("J101", "3V3 SWDIO SWCLK GND")
    device("U201", "ENC_ENABLE_N FL_A_RAW FL_B_RAW FR_A_RAW FR_B_RAW RL_A_RAW RL_B_RAW "
           "RR_A_RAW RR_B_RAW GND RR_B RR_A RL_B RL_A FR_B FR_A FL_B FL_A ENC_ENABLE_N 3V3")
    device("U202", "GND GND GND IMU_INT 3V3 GND GND 3V3 - - - 3V3 IMU_SCL IMU_SDA")
    device("J703", "DRIVE_nREQ OFF_RAW")
    device("U304", "OFF_RAW GND USB_RAW USB_VETO 3V3 DRIVE_OFF")
    exact("OFF_RAW", "J703.2 R304.2 U304.1")
    exact("USB_RAW", "R301.2 R302.1 U304.3")
    exact("DRIVE_OFF", "U304.6 U303.1 R314.2 R303.1 TP303.1")
    exact("USB_VETO", "U304.4 U303.19 R313.1 TP301.1")
    device("R301", "VBUS USB_RAW")
    device("R302", "USB_RAW GND")
    device("R303", "DRIVE_OFF OE_READ")
    device("R304", "3V3 OFF_RAW")
    device("R313", "USB_VETO USB_READ")
    device("R314", "3V3 DRIVE_OFF")
    device("U303", "DRIVE_OFF FL_PWM FL_IN2_CMD FR_PWM FR_IN2_CMD RL_PWM RL_IN2_CMD "
           "RR_PWM RR_IN2_CMD GND RR_IN2 RR_IN1 RL_IN2 RL_IN1 FR_IN2 FR_IN1 FL_IN2 FL_IN1 USB_VETO 3V3")
    for i, wheel in enumerate(("FL", "FR", "RL", "RR")):
        device(f"J{201+i}", f"V5_PROT GND {wheel}_A_RAW {wheel}_B_RAW")
        device(f"J{401+i}", f"{wheel}_M1 {wheel}_M2")
        device(f"R{305+2*i}", f"{wheel}_PWM GND")
        device(f"R{306+2*i}", f"{wheel}_IN2_CMD GND")
        device(f"R{401+i+i//2}", f"{wheel}_IPROPI GND")
    for ref, side, a, b in [("U401", "FRONT", "FL", "FR"), ("U402", "REAR", "RL", "RR")]:
        device(ref, f"VREF {a}_M1 GND {a}_M2 {b}_M2 GND {b}_M1 {side}_nFAULT "
               f"{b}_IN1 {b}_IN2 {b}_IPROPI VM GND {a}_IPROPI {a}_IN2 {a}_IN1 GND")

    device("J501", "PI_REF V5_PROT - V5_PROT - GND PI_TX3 - GND - PI_READY - - GND - - - - "
           "- GND - - - - GND - - - PI_RX3 GND - PI_TX5 PI_RX5 GND - - - - GND -")
    device("U501", "PI_READY PI_TX3 PI_RX3 GND MCU_TO_PI PI_TO_MCU PI_READY 3V3")
    device("U601", "A1_LINK PI_TX5 PI_RX5 GND A1_TX A1_RX A1_LINK 3V3")
    device("J601", "A1_VCC A1_CTRL GND A1_CORE A1_TX A1_RX GND")
    device("FB601", "A1_VCC A1_CORE")
    device("R601", "A1_LINK GND")
    device("R602", "A1_CTRL GND")

    for side, cc in (("A", "CC1"), ("B", "CC2")):
        for i, net in [(1, "GND"), (4, "VBUS"), (5, cc), (6, "USB_DP"), (7, "USB_DM"),
                       (8, "-"), (9, "VBUS"), (12, "GND")]:
            require(pins[f"J1201.{side}{i}"] == net, f"USB {side}{i}")
    require(pins["J1201.SH"] == "GND", "USB shield")
    device("U1201", "USB_DP USB_DM GND CC1 CC2 - - GND - -")
    device("U1203", "CC1 CC2 PORT VBUS - - CC_OK_N - - GND GND VBUS")
    device("U1204", "USB_DM STAT CHG_nCE GND GND GND TS ILIM CHG_nPG ISET REGN BTST "
           "CHG_BAT CHG_BAT CHG_SYS CHG_SYS CHG_SW CHG_SW GND GND PMID PMID VBUS USB_DP GND")
    device("J1202", "TS GND")
    device("J1203", "CC_OK_N CHG_nCE")
    exact("CC_OK_N", "U1203.7 J1203.1 TP1202.1")
    exact("CHG_nCE", "U1204.3 J1203.2 R1207.2 R1202.1 TP1204.1")
    device("L1201", "PMID CHG_SW")
    for ref, spec in {"R1201": "PORT GND", "R1202": "CHG_nCE GND", "R1205": "ILIM GND",
                      "R1206": "ISET GND", "R1207": "VBUS CHG_nCE", "R1208": "REGN TS",
                      "R1209": "TS GND", "R1210": "REGN STAT", "R1211": "REGN CHG_nPG",
                      "R1212": "REGN LED_A", "D1201": "STAT LED_A", "C1205": "CHG_SW BTST",
                      "C1206": "REGN GND", "C1207": "PMID GND"}.items():
        device(ref, spec)
    print("Positive paths separate. Leave switches open. No power or fabrication.")


if __name__ == "__main__":
    check(export(PROJECT / "AMIR-P1.kicad_sch"))
