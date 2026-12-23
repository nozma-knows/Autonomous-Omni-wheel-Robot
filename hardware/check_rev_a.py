"""Reproduce the five-board planning case offline. No hardware or vendor access."""
import csv
from decimal import Decimal as D
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent
N = 5  # Unit prices in the snapshot are specific to this lot.


def rows(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        data = list(csv.DictReader(stream, strict=True))
    assert data and all(None not in r and None not in r.values() for r in data)
    return data


def sourcing():
    parts = rows("rev-a-pcba.csv")
    by_code = {r["JLCPCB"]: r for r in parts}
    assert len(parts) == len(by_code)
    for code, r in by_code.items():
        assert r["Source"] == "https://jlcpcb.com/partdetail/" + code
        assert r["Assembly"] in ("SMT", "Manual") and "Standard" in r["Service"]
        assert r["Class"] in ("Basic", "Extended") and r["MPN"]
        assert int(r["Per_board"]) > 0 and D(r["USD_each_at_5_boards"]) > 0
        assert int(r["Stock_2026_12_22"]) >= N * int(r["Per_board"]), code
    for code, mpn, qty in [("C3040833", "DRV8243HQRXYRQ1", 4),
                           ("C1852782", "STWD100NXWY3F", 1),
                           ("C2870148", "TPS259472LRPWR", 1),
                           ("C22428366", "TPS56837RPAR", 2)]:
        r = by_code[code]
        assert (r["MPN"], int(r["Per_board"])) == (mpn, qty)
    units = sum(int(r["Per_board"]) for r in parts)
    material = sum(int(r["Per_board"]) * D(r["USD_each_at_5_boards"]) for r in parts)
    feeders = sum(r["Assembly"] == "SMT" for r in parts)
    joints = {mode: N * sum(int(r["Per_board"]) * int(r["Joints_est"])
                            for r in parts if r["Assembly"] == mode)
              for mode in ("Manual", "SMT")}
    xray = N * sum(int(r["Per_board"]) * int(r["Xray_est"]) for r in parts)
    assert 51 <= xray <= 200, "reselect X-ray price tier"
    # Standard single-sided PCBA, JLCPCB fee schedule. No minimum-lot extras.
    assembly = (D("25.56") + D("8.21") + D("3.58") + D("1.53") * feeders
                + D("0.0016") * joints["SMT"] + D("0.0164") * joints["Manual"]
                + D("0.49") * xray)
    print(f"{len(parts)} SKUs, {units} parts/board, {feeders} SMT feeders, "
          f"{joints} lot joints, {xray} estimated X-rays")
    print(f"Components ${material:.2f}/board, ${N*material:.2f}/lot. "
          f"Assembly ${assembly:.2f}/lot. Combined ${N*material+assembly:.2f}/lot, "
          f"${material+assembly/N:.2f}/board before exclusions.")


def control():
    pins = rows("rev-a-pins.csv")
    for field in ("Pin", "GPIO", "Signal"):
        assert len({(r["Device"], r[field]) for r in pins}) == len(pins)
    mcu = {r["Signal"]: r for r in pins if r["Device"] == "STM32F411RET6"}
    assert mcu["BRIDGE_nSLEEP"]["GPIO"] == "PC5"
    assert mcu["ARM_REQUEST"]["GPIO"] == "PC12"
    for i, wheel in enumerate(("FL", "FR", "RL", "RR")):
        for suffix, func in (("A", f"TIM{i+2}_CH1"), ("B", f"TIM{i+2}_CH2"),
                             ("EN", f"TIM1_CH{i+1}"), ("PH", "Output"),
                             ("IPROPI", f"ADC1_IN{i+10}"), ("nFAULT", "Input")):
            assert mcu[f"{wheel}_{suffix}"]["Function"].split()[0] == func
    print(f"{len(pins)} signal pins checked. Hardware and firmware tests outstanding.")


def power():
    # 3.9k in parallel with the ADC's two 100k resistors. Datasheet Eq. 2.
    sense = 1 / (1 / 3900 + 1 / 200000)
    trip = 1.18 * 3070 / sense
    high = 1.30 * 3070 / (sense * .99 * .95)
    assert 4 * high < 7.2 and 5.5 * .505 < 3.3
    print(f"Nominal {trip:.3f} A/wheel, high static estimate {high:.3f} A/wheel")
    # 6.6 V is the loaded bus at the converters, after harness losses.
    worst = (4 * high * 6.06 + 4.5 * 5.0) / (.85 * 6.6)
    assert worst < 10
    print(f"Simultaneous start sizing case {worst:.2f} A before transient allowance")
    for state, logic, wheel in [("idle", 1.5, 0), ("mapping", 2.2, .35),
                                ("heavy", 3, .7)]:
        watts = (5 * logic + 6 * 4 * wheel) / .90
        print(f"{state}: {watts:.1f} W, {watts/7.2:.2f} A nominal, "
              f"{50.4*.60/watts:.2f}–{50.4*.80/watts:.2f} h")
    charge = 3900 / 3810
    print(f"Charge {charge:.2f} A, USB {8.4*charge/(5*.9):.2f} A, "
          f"full-cycle model {7/charge*1.15:.1f}–{7/charge*1.30:.1f} h")
    # Semitec 103AT, kOhm. Use the midpoint of the 40/50 C values as
    # a high resistance estimate at 45 C. Sweep a planning error envelope.
    for temp, ntc, permit in [("short", 0, False), ("0 C", 27.28, False),
                              ("25 C", 10, True), ("45 C", (5.827 + 4.16)/2, False),
                              ("open", float("inf"), False)]:
        for a, b, c, d, e, f in product((.99, 1.01), repeat=6):
            for sensor, offset in product((.95, 1.05), (-.005, .005)):
                ratio = 0 if ntc == 0 else 1 / (1 + 5.23*a * (1/(ntc*sensor) + 1/(30.1*b)))
                # Opposite-signed offsets widen or narrow the permitted window.
                assert (c/(c+d) - offset < ratio < 2*e/(2*e+f) + offset) == permit, temp
    print("TS window model checked at short, 0, 25, 45 C and open.")


if __name__ == "__main__":
    sourcing()
    control()
    power()
