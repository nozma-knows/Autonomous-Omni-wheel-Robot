"""P0.5 alternative parts, offline. No power-up or stability qualification."""
from cmath import phase
from itertools import product
from math import degrees, pi


def protection():
    # Independent ideal dividers, no leakage, delay, resistor error or noise.
    # Best possible late cutoff if the early corner just admits normal ripple.
    for name, low, high in [
        ("TPS259481A", 1.18, 1.23),
        ("TPS259470L", 1.183, 1.223),
        ("TPS25970A", 1.183, 1.228),
        ("MAX14699", 1.193, 1.215),
    ]:
        print(name)
        for rail, normal, limit in (("Pi", 5.2081, 5.25), ("A1", 5.3261, 5.5)):
            latest = normal * high / low
            print(f"  {rail}: {latest:.4f} V, {1000*(limit-latest):+.1f} mV left")
    # P0.5 low logic corner, ripple and Pi connector loss from check_power.py.
    print(f"Pi path R allowance: {1000*(5.0251-.015-.030-4.90)/3.5:.1f} mOhm")


def loop(f, bank, local, load, gm, factor):
    """TPS54620 Figure 20, negative feedback sign excluded from return ratio."""
    s = 2j*pi*f
    # Type 2A network. Approximate the common series path as in the pulse study.
    comp = 1/(1/2.38e6 + s*(20.7e-12+10e-9) + 1/(10000 + 1/(s*1e-6)))
    bulk = .06065 + .012/bank + 1/(s*bank*.001*factor)
    out = 1/(1/load + 1/1000 + 1/86800 + s*local + 1/bulk)
    return .0013 * comp * gm * out * (11800/86800)


def crossover(*case):
    # Each of the two modeled parallel RC impedances rolls off monotonically.
    lo, hi = 1., 200e3
    if not abs(loop(lo, *case)) > 1 > abs(loop(hi, *case)):
        raise ValueError("Crossover outside interval")
    for _ in range(40):
        f = (lo+hi)/2
        if abs(loop(f, *case)) > 1:
            lo = f
        else:
            hi = f
    return f, 180+degrees(phase(loop(f, *case)))


def motor():
    # Section 6 and Figure 20 use 16 A/V, the Eq. 9 notes list 12 A/V.
    # Check both. These are not guaranteed extrema.
    for bank in (1, 2, 3):
        cases = product((22e-6, 44e-6, 88.2e-6), (2, 3, 30), (12, 16), (.8, 1, 1.2))
        hz, pm = zip(*(crossover(bank, *case) for case in cases))
        print(f"{bank} x 1 mF: {len(pm)} cases, {min(hz):.0f}-{max(hz):.0f} Hz, "
              f"{min(pm):.1f}-{max(pm):.1f} deg in linear model")
    v = .8*(1+75000/11800)
    ramp = 47e-9*.8/2.3e-6
    print(f"{v:.3f} V nominal, ideal duty at 6.6 V {v/6.6:.1%}, "
          f"SS estimate {1000*ramp:.2f} ms")
    # Linear 0-100% ramp approximation, unloaded, high capacitor tolerance.
    print(f"Capacitor current: {1.2*(.003+88.2e-6)*v/ramp:.2f} A")


if __name__ == "__main__":
    protection()
    motor()
