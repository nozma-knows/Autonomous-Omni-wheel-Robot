"""Offline controller shortlist screen. No hardware access or charging approval."""

import csv
from collections import Counter
from pathlib import Path

# TI DRV8411A §6.5, Eq. 3. Its ±6% mirror spec is at 1 A only.
# Use a -10% sensitivity case at the lower trial current, not a guarantee.
TRIAL_TOP, TRIAL_BOTTOM = 10000, 2000
MIRROR = 200e-6
R_TOL = .01 + 60 * 100e-6  # initial tolerance and 60 K of resistor drift
VM_NOMINAL = 5.898
LOGIC_V, MOTOR_V = 5.2199, 6.0162
LOGIC_A, SCANNER_A = 3.5, 1.0
MIN_V = 6.6  # loaded at converter inputs, after path drop
TRIAL_A = 8.0  # proposed steady design budget, not a fuse or trip rating
PACK_MAX_A = 5.0 * 5  # GNB50002S5A, Ah × continuous C rating


def check_shortlist(rows):
    """Two mutually exclusive drive options. Count only the listed parts."""
    required = {
        'Core': {'C94355': 1, 'C404027': 1, 'C2655100': 1, 'C113281': 1},
        'Power trial': {'C22428366': 3, 'C408484': 3},
        'Drive fallback': {'C3040833': 4},
        'Drive trial': {'C22428260': 2, 'C113281': 1},
    }
    common = ('Core', 'Interface', 'Power trial', 'Stop trial', 'LiPo protection', 'LiPo interface')
    groups, catalog = {}, {}
    for row in rows:
        scope, code = row['Scope'], row['JLCPCB']
        if scope not in (*common, 'Motion support', 'Drive fallback', 'Drive trial'):
            continue
        record = (row['MPN'], row['Assembly'], row['Service'], int(row['Listed_stock']))
        qty = int(row['Qty_in_scope'])
        if (catalog.setdefault(code, record) != record or 'Standard' not in record[2]
                or not record[1] or qty < 1):
            raise ValueError(f'Recheck catalog listing for {code}')
        groups.setdefault(scope, Counter())[code] += qty
    for scope, expected in required.items():
        if any(groups.get(scope, {}).get(c) != n for c, n in expected.items()):
            raise ValueError(f'Recheck {scope} parts')
    if sum(groups['Core'].values()) != 24:
        raise ValueError('Recheck core placements')
    for choice in ('Drive trial', 'Drive fallback'):
        demand = sum((groups[group] for group in common), groups[choice])
        if choice == "Drive trial":
            demand += groups["Motion support"]
        for code, qty in demand.items():
            if qty > catalog[code][-1]:
                raise ValueError(f'Insufficient listed stock for {code} in {choice}')


def drive_parts():
    with Path(__file__).with_name('controller-candidates.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    check_shortlist(rows)
    rows = [row for row in rows if row['Scope'] == 'Drive trial']
    parts = {r['Function']: r for r in rows}
    if len(rows) != len(parts) or sum(int(r['Qty_in_scope']) for r in rows) != 18:
        raise ValueError('Recheck the drive trial placements')
    for name, code, qty in [('Dual bridges', 'C22428260', 2), ('Reference bottom', 'C22975', 1),
                            ('Bias', 'C25804', 4), ('Current', 'C25981', 4),
                            ('Bypass', 'C14663', 4), ('Bulk', 'C21397', 2),
                            ('Disable', 'C113281', 1)]:
        row = parts[name]
        if row['JLCPCB'] != code or int(row['Qty_in_scope']) != qty:
            raise ValueError(f'Recheck {name} before using these calculations')
    print('Snapshot covers listed non-charging groups for one robot per option. '
          'Core: 24 placements. Dual trial adds 18. Neither is a complete BOM.')


def reference(vm, high=False):
    """Steady divider voltage. Excludes pin loading and capacitor discharge."""
    tol = R_TOL if high else 0
    bottom = TRIAL_BOTTOM * (1 + tol)
    return vm * bottom / (TRIAL_TOP * (1 - tol) + bottom)


def trip(vm, high=False):
    """Approximate DC chopping threshold before ADC loading."""
    tol = R_TOL if high else 0
    return reference(vm, high) / (8200 * (1 - tol) * MIRROR * (.90 if high else 1))


def input_amps(wheel_a, volts=MIN_V, efficiency=.80):
    """Simultaneous rail load, assigning the scanner budget once at the higher rail."""
    watts = LOGIC_A * LOGIC_V + (4 * wheel_a + SCANNER_A) * MOTOR_V
    return watts / (volts * efficiency)


def check_rails():
    """P0.5 static sensitivity screen. Excludes faults, switching and actual loads."""
    # Opposing resistor drift over 60 K, as in the A.2 study. The buck
    # reference interval is specified for 5 V CCM. Recheck at our operating points.
    precision = .001 + 60 * 25e-6
    ripple = .015  # illustrative one-sided allowance
    for name, upper, trim, ov_trim, nominal in (
        ("Logic", 75000, 150, 0, 5.109),
        ("Scanner", 75000, 1800, 1100, 5.208),
        ("Wheels", 85000, 3300, None, VM_NOMINAL),
    ):
        if abs(.6 * (1 + (upper + trim) / 10000) - nominal) > 1e-6:
            raise ValueError(f"Review {name} feedback")
        tight = .0002 + 60 * 10e-6
        fb_tol = tight if name == "Logic" else precision
        low, high = [
            ref * (1 + (upper * (1+s*fb_tol) + trim * (1+s*R_TOL))
                   / (10000 * (1-s*fb_tol)))
            for s, ref in ((-1, .591), (1, .609))
        ]
        print(f"{name} raw DC {low:.4f}–{high:.4f} V, nominal {nominal:.4f} V")
        if ov_trim is None:
            if high > MOTOR_V:
                raise ValueError("Wheel budget below DC screen")
            print("HOLD: check dropout and returned energy with cutoff open.")
            continue

        # TPS259481A OVLO leakage ±100 nA, opposing upper/lower arm errors.
        trips = []
        for s, ref in ((-1, 1.18), (1, 1.23)):
            top = (34800 if name == "Logic" else 75000) * (1+s*precision)
            bottom = (10000 if name == "Logic" else 20000) * (1-s*precision)
            bottom += ov_trim * (1-s*R_TOL)
            trips.append(ref * (1 + top / bottom) + s * 1e-7 * top)
        print(f"  Backup OVLO rising {trips[0]:.4f}–{trips[1]:.4f} V")
        if high + ripple >= trips[0]:
            raise ValueError(f"{name} regulation could overlap OVLO")
        if name == "Logic":
            # All logic passes through U802. Only Pi current sees the J8 path.
            pi = low - LOGIC_A*.020 - 3*.010 - ripple
            print(f"  Pi minimum {pi:.4f} V, margin {(pi-4.9)*1000:.1f} mV")
            if pi < 4.90 or high > LOGIC_V or high + ripple > 5.25:
                raise ValueError("Review Pi budget")
            ceiling = 5.25
        else:
            shared = low - SCANNER_A*.020 - ripple
            core = shared - .6*(.100 + .045)
            spin = shared - .4*.100
            print(f"  Scanner minima: core {core:.4f} V, motor {spin:.4f} V")
            if core < 4.9 or spin < 5 or high + ripple > 5.5:
                raise ValueError("Review A1 budget")
            ceiling = 5.5
        # A fixed passive divider scales both eFuse threshold corners.
        # Even ideal resistors cannot span the required range here.
        if (high + ripple) * 1.23 / 1.18 <= ceiling:
            raise ValueError("Re-evaluate whether the comparator is needed")
        # ADR4550B screening allowance: 4 mV total (initial, temperature,
        # line, load and residual error). Check after reflow. TLV1702: 5.5 mV
        # offset, 20 nA per input. Both negative inputs have separate dividers.
        sense_r = 3480 if name == "Logic" else 6200
        uncertainty = .004 + .0055 + 2 * 20e-9 * 1016
        sense = []
        for s in (-1, 1):
            upper_r = sense_r * (1 + s*R_TOL)
            lower_r = 75000 * (1 - s*tight)
            sense.append((5+s*uncertainty)*(1 + upper_r/lower_r) + s*20e-9*upper_r)
        if not high+ripple < sense[0] < sense[1] < ceiling:
            raise ValueError(f"{name} static inhibit margin")
        print(f"  EN inhibit {sense[0]:.4f}–{sense[1]:.4f} V, "
              f"{1000*(sense[0]-high-ripple):.1f} mV above normal, "
              f"{1000*(ceiling-sense[1]):.1f} mV below ceiling")
        # Illustrative rising ramp at the high threshold. No claim of
        # maximum delay at low overdrive, low VIN or during power loss.
        delay_us = 20
        print(f"  HOLD: at {delay_us} us delay, allowable residual rise "
              f"{1000*(ceiling-sense[1])/delay_us:.2f} mV/us. Measure overshoot and retry.")


def check_return_pulse():
    """One short current pulse on VM with no buck absorption or load credit."""
    from math import log

    # Ignore local MLCC energy storage. Assume a settled bank, equal sharing,
    # 20% negative capacitor tolerance and 12 mΩ per can at 100 kHz.
    # 10 mΩ extra is a test assumption for the common path. Excludes ESL.
    v0 = MOTOR_V + .015
    amps, width = 4.6, .0004  # Same stress example as brake-a2.cir
    limit = 7.2  # Engineering target below 7.5 V motor operating ceiling
    resistance = .05 * (1 + .01 + 60*50e-6) + .010

    def peak(count, duration):
        return v0 + amps * (resistance + .012 / count + duration / (.0008 * count))

    for count in (2, 3):
        print(f"{count} x 1000 uF, {amps:g} A / 400 us: {peak(count, width):.3f} V")
    if not peak(2, width) > limit > peak(3, width):
        raise ValueError("Review wheel bank count")
    longest = ((limit - v0)/amps - resistance - .012/3) * .0024
    if peak(3, .001) <= 7.5:
        raise ValueError("Review the sustained-return counterexample")
    print(f"VM reaches {limit:g} V at {longest*1e6:.0f} us in this model. "
          f"1 ms would reach {peak(3, .001):.3f} V. No sustained clamp.")
    # For the recovery estimate take high capacitance, a high R1009,
    # no other loads and no source. Regulation can keep VM live indefinitely.
    c_max = 1.2 * (3*.001 + 4*22e-6 + 2*.1e-6)
    tau = (1000*(1+R_TOL) + resistance + .012/3) * c_max
    print(f"Bleed only, source absent, 7.2 to 0.5 V: {tau*log(7.2/.5):.2f} s. "
          f"At 22 ms nominal ramp: {c_max*MOTOR_V/.022:.2f} A capacitor load.")
    print("HOLD: verify loop stability, cutoff, repeated pulses and actual decay.")


def check_midpoint():
    """Open HY2120 discharge switch, persistent P+ to P- short, USB absent."""
    # B- is the reference. P+ = B+, so the short pulls charger ground to B+.
    # No current through the balance resistor in this open-circuit model.
    # Any internal clamp current would itself need a path around the cutoff.
    mid_min = -.3  # MP2672 absolute rating, p. 7
    for lower, upper in [(3.7, 3.7), (4.2, 4.2), (3.4, 4.1)]:
        charger_ground = lower + upper
        mid = lower - charger_ground
        if mid >= mid_min:
            raise ValueError('Recheck the direct MID fault model')
        print(f'Cells {lower:.1f}/{upper:.1f} V: open-circuit MID {mid:.1f} V '
              f'vs {mid_min:g} V minimum. Reject direct tap to protected charger.')


def check_protection():
    """Screen the HY2120-CB path. No live pack tests."""
    expected = {
        'C116509': ('HY2120-CB', 1), 'C157569': ('CSD17576Q5B', 2),
        'C23138': ('0603WAF3300T5E', 2), 'C22975': ('0603WAF2001T5E', 1),
        'C14663': ('CC0603KRX7R9BB104', 2), 'C723413': ('PA2512FKF7T0R01E', 1),
    }
    with Path(__file__).with_name('controller-candidates.csv').open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['Scope'] == 'LiPo protection']
    actual = {r['JLCPCB']: (r['MPN'], int(r['Qty_in_scope'])) for r in rows}
    if len(rows) != len(expected) or actual != expected:
        raise ValueError('Recheck the protection circuit against the shortlist')

    # HYCON §§6, 9–11. Sense the added resistor and BOTH switches.
    # TI RDS(on) at 4.5 V gate bias. No guaranteed minimum, so use
    # zero switch resistance for the upper current sensitivity bound.
    shunt = .010
    typ = shunt + 2 * .0024
    print(f'At {TRIAL_A:g} A: {TRIAL_A * typ * 1000:.1f} mV typical path drop, '
          f'{TRIAL_A**2 * shunt:.2f} W nominal shunt loss.')
    print(f'Overcurrent detection at 25 C: {.200 / typ:.2f} A typical. '
          f'At 170 mV and {TRIAL_A:g} A, total path must be below '
          f'{.170 / TRIAL_A * 1000:.2f} milliohms.')
    # TI CSD17576Q5B Fig. 8 typical multipliers applied to 25 C maximum.
    # Model the shunt at the same temperature with ±100 ppm/K drift.
    # HYCON specifies 170–230 mV at 25 C. Hold these values fixed to
    # isolate resistance effects, without extrapolating a detector guarantee.
    print('Sensitivity only, before delay. Extra R is the remaining sensed '
          'resistance budget at the low threshold. No PCB losses included.')
    for temp, factor in [(0, .92), (25, 1), (50, 1.12), (75, 1.25),
                         (100, 1.42), (125, 1.60)]:
        drift = abs(temp - 25) * 100e-6
        high = shunt * 1.01 * (1 + drift) + 2 * .0029 * factor
        low = shunt * .99 * (1 - drift)
        extra = .170 / TRIAL_A - high
        print(f'{temp:3} C parts: {.170 / high:.2f}–{.230 / low:.2f} A, '
              f'extra R < {extra * 1000:.2f} milliohms')
        if extra <= 0 or PACK_MAX_A * low <= .230:
            raise SystemExit('Revisit protection thresholds before testing')
        if temp == 100:
            print(f'  With 3 additional milliohms: {.170 / (high + .003):.2f} A '
                  'at 170 mV. Measure hot trip and actual peak loads.')


def main():
    drive_parts()
    check_rails()
    check_return_pulse()
    # Apply the same load assumptions to both bridge choices. This is the
    # equal share of the proposed budget before any transient reserve.
    available = TRIAL_A * MIN_V * .80 - LOGIC_A * LOGIC_V - SCANNER_A * MOTOR_V
    print(f'At {MIN_V} V and 80%, equal wheel share of {TRIAL_A:g} A input: '
          f'{available / (4 * MOTOR_V):.3f} A per wheel before margin. '
          f'Old 1.133 A high case on this basis: {input_amps(1.133):.2f} A input.')
    # TI DRV8411A §8.4.2. VREF must follow VM below 3.6 V. The old
    # 3.3 V source stays on after wheel cutoff. Evaluate the switched rail.
    print(f'Old divider after cutoff: {3.3 * 10000 / 32000:.3f} V at VM = 0 V. '
          'Reject always-on reference.')
    for vm in (0, 1.65, 3.6, VM_NOMINAL, MOTOR_V, 7.5):
        if not 0 <= reference(vm, high=True) <= min(vm, 3.6):
            raise ValueError('Recheck switched reference range')
    tau_us = TRIAL_TOP * TRIAL_BOTTOM / (TRIAL_TOP + TRIAL_BOTTOM) * 100e-9 * 1e6
    print(f'Switched VM divider: {reference(VM_NOMINAL):.3f} V nominal, '
          f'{tau_us:.0f} us RC time constant. Check fast rail collapse on fixture.')
    wheel = trip(MOTOR_V, high=True)
    print(f'Dual trial: {trip(VM_NOMINAL):.3f} A nominal per wheel, '
          f'{wheel:.3f} A sensitivity case. Input at {MIN_V} V: '
          f'{input_amps(wheel, efficiency=.85):.2f} A at 85%, '
          f'{input_amps(wheel):.2f} A at 80%')
    load = input_amps(wheel)
    if load > min(TRIAL_A, PACK_MAX_A):
        raise SystemExit('Trial exceeds the steady budget')
    print(f'GNB50002S5A: {PACK_MAX_A:g} A pack rating only. '
          'Peak current and installed charging unverified.')
    check_protection()
    check_midpoint()
    print(f'At 6.3 V and 80%: {input_amps(wheel, volts=6.3):.2f} A. '
          'Regulation, torque and transient peaks require measurement.')

    # LG MJ1 §§2.4, 5.3.5 and BQ25886 §7.5. This is a counterexample,
    # not a prediction of actual mismatch or an acceptable operating threshold.
    pack_high, cell_high = 8.241, 4.25
    delta = .30
    print(f'At {pack_high} V total with {delta:.2f} V cell difference, '
          f'the higher cell would be {(pack_high + delta) / 2:.4f} V '
          f'(MJ1 upper tolerance {cell_high:.2f} V).')
    print('2s1pmj1 charging: HOLD. No verified balancing or pack temperature control.')


if __name__ == '__main__':
    main()
